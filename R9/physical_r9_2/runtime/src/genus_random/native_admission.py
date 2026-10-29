"""Content-bound v3 native admission and existing-inode project exclusion."""
from __future__ import annotations
from contextlib import contextmanager
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time

HOST = 'cadpc12.ee.columbia.edu'
USER = 'sh4801'
OWNER_POLICIES = {'SHA256_ASAP7_CONTINUE_20261025_R4': 'dad5385d74fc28d66e3a3666d7067bc029c5add3f0ae2f83f0156d42b2d789cc', 'SHA256_ASAP7_ADVANCE_20261025_R3': 'f046969c670cc890ee7ba7a59497d68bdadb5dca6db3c8a12b78c6a2aa425665', 'GENUS_ASAP7_SHA256_RANDOM_V2': '9247b4b136e1d2a1f3a03f589b1d9b36027578c11b48a4890472c2206cb48404'}
FIXED_OWNER_POLICIES = {
    'SHA256_ASAP7_R9_2_EPOCH1_20261029': '7f29bbcf1888e6434b295adfb4b7e16b73706981d52f359194f3224e050f6f26',
    'SHA256_ASAP7_R9_2_PHYSICAL_20261029': 'f6bf1a0ab4ed6bd8d71a47c3f41848b06b487e42b4e82a095ba55d4612b6134b',
    'SHA256_ASAP7_R9_1_EPOCH2_20261028': '40e4985e229b18b5788728f29a1dc07ad4a13ae7bec6ad8a7d71293608b7d538',
    'SHA256_ASAP7_R9_1_20261028': 'be7e8c14a813d606558b651345da29f5f9b55a4a900647685af3bd93372b82e0',
    'SHA256_ASAP7_THREE_METHOD_PILOT_R8': '99f6288d6dc5cca83761ee2f2c9b4e0464aec0a62ba0d829544a98f0cff2d8b5',
    'SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5': 'd9c6f7fb7fabf30286aa153c08b8ff93dd232c751fca3dcbc55a874c95318737',
    'GENUS_ASAP7_SHA256_RANDOM_V2_CADPC_R1': '58a0a74108b2775da725a315a5d24bae446988221b53a37eb06d566461d85b89'}
OWNER_POLICIES.update(FIXED_OWNER_POLICIES)
RESOURCE_POLICY_SHA256 = '20c4c7ff3386cbe2b5f1390edb8e8c7c412448319d0c193e71409e76c2c6ad24'
BOUND_FIELDS = ('host', 'uid', 'boot_id', 'canonical_root', 'mount_identity', 'quota_domain',
                'policy_sha256', 'implementation_sha256', 'owner_phase_id', 'owner_phase_start',
                'owner_envelope_sha256', 'owner_deadline_utc', 'operation_id', 'request_sha256',
                'owner_protocol_id', 'owner_budget_policy_sha256', 'mount_namespace')


def _fixed_profile(context):
    fixed = context.get('owner_protocol_id') in FIXED_OWNER_POLICIES
    if fixed != (context.get('resource_profile') == 'cadpc12_fixed_user'):
        raise AdmissionDenied('Fixed cadpc profile must match its exact protocol')
    if context.get('resource_profile') is not None and not fixed:
        raise AdmissionDenied('Unknown resource profile')
    if fixed and (context.get('uid') != 35234 or context.get('host') != HOST or context.get('user') != USER):
        raise AdmissionDenied('Fixed cadpc host/user/UID differs')
    return fixed


class AdmissionDenied(ValueError):
    def __init__(self, reason, receipt=None):
        self.receipt = receipt or {'admitted': False, 'status': 'admission_denied', 'reasons': [reason],
                                   'native_started': False, 'remote_workload_writes': 0}
        super().__init__(reason)


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def source_bindings():
    if '_EMBEDDED_SOURCE_BINDINGS' in globals():
        return dict(_EMBEDDED_SOURCE_BINDINGS)
    base = Path(__file__).resolve().parent
    root = base.parents[1]
    return {'implementation_sha256': _hash((base/'resource_gate.py').read_bytes()),
            'sampler_sha256': _hash((base/'resource_sampler.py').read_bytes()),
            'admission_implementation_sha256': _hash(Path(__file__).read_bytes()),
            'supervisor_sha256': _hash((root/'tools/remote_operation.py').read_bytes()),
            'workspace_implementation_sha256':_hash((base/'bounded_workspace.py').read_bytes())}


def request_sha256(request):
    """Hash every execution field; omit only the self hash and observed receipt."""
    value = copy.deepcopy(request)
    admission = value.get('resource_admission', {})
    admission.pop('early_receipt', None)
    admission.get('context', {}).pop('request_sha256', None)
    return _hash(canonical(value).encode('utf-8'))


def _finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def validate_context(context, *, now=None):
    try:
        return _validate_context(context,now=now)
    except AdmissionDenied:
        raise
    except (ValueError,TypeError,KeyError,OSError) as error:
        raise AdmissionDenied('Malformed or unavailable admission authority: '+str(error)) from error


def _validate_context(context, *, now=None):
    now = time.time() if now is None else now
    if not isinstance(context, dict) or context.get('schema') != 'native_resource_admission_v3':
        raise AdmissionDenied('A bound v3 resource admission context is required')
    fixed = _fixed_profile(context)
    required = set(BOUND_FIELDS) - {'operation_id', 'request_sha256'}
    required |= {'user', 'policy', 'policy_source_utf8', 'sampler_sha256', 'supervisor_sha256',
                 'admission_implementation_sha256', 'owner_status', 'owner_role', 'owner_checked_utc',
                 'model_id', 'experiment_id', 'managed_roots', 'shared_lock', 'prediction', 'tmp_root',
                 'workspace_identity','workspace_authority','mount_namespace','retained_growth',
                 'owner_protocol_id','owner_budget_policy_source_utf8','owner_budget_policy_sha256',
                 'workspace_implementation_sha256'}
    missing = sorted(required-set(context))
    if missing:
        raise AdmissionDenied('Missing admission context fields: '+', '.join(missing))
    if context['host'] != HOST or context['user'] != USER:
        raise AdmissionDenied('Native authority differs from fixed host/user')
    if type(context['uid']) is not int or context['uid'] < 0 or not context['boot_id']:
        raise AdmissionDenied('Missing fresh UID/boot authority')
    root = context['canonical_root']
    authority=context['workspace_authority']
    if (not isinstance(root,str) or not root.startswith('/') or not isinstance(authority,dict)
            or authority.get('schema')!='workspace_authority_v3' or authority.get('canonical_root')!=root
            or authority.get('host')!=context['host'] or authority.get('uid')!=context['uid']
            or authority.get('quota_domain')!=context['quota_domain']):
        raise AdmissionDenied('Workspace is not explicitly authorized and domain-bound')
    parent=authority.get('parent')
    if (not isinstance(parent,str) or not parent.startswith('/') or str(Path(root).parent)!=parent
            or root.rstrip('/').split('/')[-1] in {'GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1','SHA256_ASAP7_CLOSURE_20261024_R1','SHA256_ASAP7_RECOVERY_20261024_R2'}):
        raise AdmissionDenied('Workspace parent/leaf is outside current authority')
    original=authority.get('source',{})
    if original.get('kind') not in {'user_project_authorization','allocated_workspace'} or not re.fullmatch('[0-9a-f]{64}',str(original.get('sha256',''))):
        raise AdmissionDenied('Workspace authorization source is missing')
    if any(part in ('.', '..') for part in root.split('/')):
        raise AdmissionDenied('Native workspace must have a canonical absolute path')
    if not isinstance(context['managed_roots'], list) or root not in context['managed_roots']:
        raise AdmissionDenied('Managed roots must include this native workspace')
    identity = context['workspace_identity']
    if context.get('operation_class')!='workspace_bootstrap' and (not isinstance(identity,dict) or any(type(identity.get(k)) is not int for k in ('dev','ino','uid'))):
        raise AdmissionDenied('Prepared workspace requires its device/inode/UID identity')
    tmp = context['tmp_root']
    if not isinstance(tmp, str) or not tmp.startswith(root.rstrip('/')+'/') or '..' in tmp.split('/'):
        raise AdmissionDenied('Temporary outputs need an explicit bound project-local path')
    raw = context['policy_source_utf8']
    if not isinstance(raw, str) or _hash(raw.encode('utf-8')) != context['policy_sha256'] or context['policy_sha256']!=RESOURCE_POLICY_SHA256:
        raise AdmissionDenied('Resource policy exact source hash changed')
    if json.loads(raw) != context['policy'] or context['policy'].get('schema') != 'cadpc_resource_policy_v3':
        raise AdmissionDenied('Resource policy source/content differs')
    for key, observed in source_bindings().items():
        if context.get(key) != observed:
            raise AdmissionDenied('Loaded native admission implementation changed: '+key)
    phase = context['owner_phase_id']
    budget_raw=context['owner_budget_policy_source_utf8']
    if (not isinstance(budget_raw,str) or _hash(budget_raw.encode())!=context['owner_budget_policy_sha256']
            or OWNER_POLICIES.get(context['owner_protocol_id'])!=context['owner_budget_policy_sha256']):
        raise AdmissionDenied('Owner policy is not the exact frozen v3 budget')
    budget=json.loads(budget_raw)
    if context['owner_protocol_id']=='SHA256_ASAP7_R9_2_PHYSICAL_20261029':
        roots_binding=context.get('physical_managed_roots',{})
        if roots_binding.get('schema')!='r9_2_physical_managed_roots_v1':
            raise AdmissionDenied('Bound actual main/historical managed roots required')
        root_lists={}
        for label in ('main','prepared'):
            text=roots_binding[label+'_source_utf8'];ref=roots_binding[label+'_reference']
            if (not isinstance(text,str) or _hash(text.encode())!=ref.get('sha256')
                or len(text.encode())!=ref.get('bytes')):
                raise AdmissionDenied('Managed-root source binding changed')
            value=json.loads(text)
            if not isinstance(value,list) or not value or len(value)!=len(set(value)):
                raise AdmissionDenied('Complete managed-root source lists required')
            root_lists[label]=value
        if (context['managed_roots']!=root_lists['prepared']
            or not set(root_lists['main']).issubset(root_lists['prepared'])
            or root not in root_lists['prepared']):
            raise AdmissionDenied('Physical context omits bound main/historical managed roots')
        anchor=context.get('physical_owner_clock',{})
        if (anchor.get('envelope_sha256')!=context['owner_budget_policy_sha256']
            or not anchor.get('boot_id') or not _finite(anchor.get('started_utc'))
            or not _finite(anchor.get('started_monotonic'))
            or anchor.get('deadline_utc')!=anchor['started_utc']+21600
            or anchor.get('deadline_monotonic')!=anchor['started_monotonic']+21600):
            raise AdmissionDenied('Physical original owner clocks missing or changed')
        limit=anchor['deadline_utc']-(600 if phase=='P' else 0)
        if (not _finite(context.get('owner_deadline_utc')) or context['owner_deadline_utc']>limit
            or not _finite(context.get('owner_phase_start')) or context['owner_phase_start']<anchor['started_utc']):
            raise AdmissionDenied('Physical context resets clock or consumes final reserve')
    if context['owner_protocol_id']=='SHA256_ASAP7_R9_1_EPOCH2_20261028':
        inherited=budget['recovery_clock']
        bound=inherited['qualification_deadline'] if phase in {'Q_resources','Q_proof'} else inherited['owner_deadline']
        if (not _finite(context.get('owner_deadline_utc')) or context['owner_deadline_utc']>bound
            or not _finite(context.get('owner_phase_start')) or context['owner_phase_start']<inherited['original_started_at']):
            raise AdmissionDenied('Successor resource context extends or resets original absolute clocks')
    if fixed and budget.get('resource_profile') != context['resource_profile']:
        raise AdmissionDenied('Owner envelope resource profile differs')
    phases=[p for p in budget['phases'] if p['phase_id']==phase]
    if (len(phases)!=1 or context['owner_role']!=phases[0]['role'] or context['owner_status']!='active'
            or not (phases[0]['native_operations'] or phases[0]['remote_mutation_operations'] or
                    phase=='R0_freeze' and context.get('operation_class')=='resource_observation')):
        raise AdmissionDenied('Owner has no current native/mutation capability')
    for field in ('owner_phase_start', 'owner_deadline_utc', 'owner_checked_utc'):
        if not _finite(context[field]):
            raise AdmissionDenied('Invalid owner clock binding: '+field)
    if (context['owner_phase_start'] > now or context['owner_checked_utc'] > now
            or now-context['owner_checked_utc'] > 120 or context['owner_deadline_utc'] <= now):
        raise AdmissionDenied('Owner is expired, future-dated, or not freshly checked')
    for field in ('owner_envelope_sha256', 'policy_sha256', 'implementation_sha256',
                  'sampler_sha256', 'supervisor_sha256', 'admission_implementation_sha256','workspace_implementation_sha256'):
        if not re.fullmatch('[0-9a-f]{64}', str(context[field])):
            raise AdmissionDenied('Invalid source/owner digest: '+field)
    lock = context['shared_lock']
    if (not isinstance(lock, dict) or any(k not in lock for k in ('path', 'dev', 'ino', 'uid'))
            or not lock['path'].endswith('/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock')
            or lock['uid'] != context['uid']):
        raise AdmissionDenied('Missing stable existing shared project lock authority')
    if context['owner_role'] in {'fixed_validation','search','confirmation'}:
        claim = context.get('parent_claim')
        required_claim = ('reproduction_id', 'plan_sha256', 'owner_phase_id', 'owner_phase_start',
                          'owner_envelope_sha256', 'worker_identity', 'status')
        if not isinstance(claim, dict) or any(k not in claim for k in required_claim):
            raise AdmissionDenied('Full-trial child requires its exact claimed fixed worker admission')
        if claim['status'] != 'claimed' or not re.fullmatch('[0-9a-f]{64}', str(claim['plan_sha256'])):
            raise AdmissionDenied('Fixed parent admission is not an exact live claim')
        for field in ('owner_phase_id', 'owner_phase_start', 'owner_envelope_sha256'):
            if claim[field] != context[field]:
                raise AdmissionDenied('Fixed parent claim owner identity changed')
        identity = claim['worker_identity']
        if not isinstance(identity, dict) or any(identity.get(k) is None for k in ('pid', 'birth', 'boot_id')):
            raise AdmissionDenied('Fixed worker claim lacks PID/birth/boot identity')
    elif context.get('parent_claim') is not None:
        raise AdmissionDenied('Mapping probes cannot borrow a fixed trial parent claim')
    expected = {key: context[key] for key in BOUND_FIELDS if key in context}
    if fixed:
        expected['resource_profile'] = context['resource_profile']
    expected.update(prediction=copy.deepcopy(context['prediction']),shared_lock=copy.deepcopy(context['shared_lock']),
                    retained_growth=copy.deepcopy(context['retained_growth']),
                    workspace_identity=copy.deepcopy(context['workspace_identity']),
                    bootstrap_manifest=copy.deepcopy(context.get('bootstrap_manifest')))
    return expected


def bind_request(request, context, operation_class):
    value = copy.deepcopy(request);context = copy.deepcopy(context)
    context['operation_id'] = value['operation_id']
    context['operation_class'] = operation_class
    context.pop('request_sha256', None)
    value['resource_admission'] = {'context': context}
    context['request_sha256'] = request_sha256(value)
    return value


def validate_request(request, *, root=None, now=None, require_early=False):
    try:
        return _validate_request(request,root=root,now=now,require_early=require_early)
    except AdmissionDenied:
        raise
    except (ValueError,TypeError,KeyError,OSError) as error:
        raise AdmissionDenied('Malformed or unavailable native request: '+str(error)) from error


def _validate_request(request, *, root=None, now=None, require_early=False):
    now = time.time() if now is None else now
    if isinstance(request, dict) and request.get('observation_only'):
        raise AdmissionDenied('A read-only observation cannot authorize execution')
    if not isinstance(request, dict) or not isinstance(request.get('resource_admission'), dict):
        raise AdmissionDenied('Direct request lacks a bound resource admission')
    context = request['resource_admission'].get('context')
    expected = validate_context(context, now=now)
    if context.get('operation_id') != request.get('operation_id') or context.get('request_sha256') != request_sha256(request):
        raise AdmissionDenied('Operation/request content differs from admission binding')
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,100}', request['operation_id']):
        raise AdmissionDenied('Unsafe operation ID')
    if root is not None and str(Path(root).resolve()) != context['canonical_root']:
        raise AdmissionDenied('Request belongs to a different canonical workspace')
    kind = context.get('operation_class')
    if kind == 'physical_trial' and context['owner_protocol_id'] != 'SHA256_ASAP7_R9_2_PHYSICAL_20261029':
        raise AdmissionDenied('Physical trial requires exact independent physical envelope')
    if kind in {'r9_trial','r9_proof_fixture'} and context['owner_protocol_id'] not in {'SHA256_ASAP7_R9_1_20261028','SHA256_ASAP7_R9_1_EPOCH2_20261028','SHA256_ASAP7_R9_2_EPOCH1_20261029'}:
        raise AdmissionDenied('R9 operation requires the exact R9 policy')
    phase = context['owner_phase_id']
    budget=json.loads(context['owner_budget_policy_source_utf8'])
    spec=next(p for p in budget['phases'] if p['phase_id']==phase)
    native={p['operation_class']:p for p in spec['native_operations']}
    mutation=set(spec['remote_mutation_operations'])
    full=context['owner_role'] in {'fixed_validation','search','confirmation'}
    if full:
        parent_kind=context['parent_claim'].get('operation_class')
        if parent_kind not in native or kind not in {'synthesis','proof','r9_trial','physical_trial','input_deployment'}:
            raise AdmissionDenied('Stage not subordinate to a permitted consumed full trial')
    elif kind not in native and kind not in mutation and not (kind=='resource_observation' and phase=='R0_freeze'):
        raise AdmissionDenied('Operation class is not permitted by exact v3 owner')
    cap = request.get('timeout_seconds')
    deadline = request.get('deadline_utc')
    maxima = {'model_load_probe':300,'model_tiny_probe':600,'synthesis':1800,'proof':900,
              'workspace_bootstrap':120,'bounded_deployment':120,'input_deployment':120,'resource_observation':25,'r9_trial':3000,'r9_proof_fixture':900,'physical_trial':7200}
    if (not _finite(cap) or cap <= 0 or cap > maxima[kind] or not _finite(deadline)
            or deadline <= now or deadline > context['owner_deadline_utc']):
        raise AdmissionDenied('Operation cap/deadline exceeds its live owner or native class')
    if full:
        claim = context['parent_claim']
        if not request['operation_id'].startswith(claim['reproduction_id']+'_'):
            raise AdmissionDenied('Full-trial child ID is not bound to its claimed reproduction')
        if kind != 'input_deployment':
            try:
                job = json.loads(request['input_text_files']['job.json'])
            except (KeyError, TypeError, ValueError) as exc:
                raise AdmissionDenied('Full-trial stage lacks the actual fixed Engine job') from exc
            expected_kind = 'physical_trial' if kind == 'physical_trial' else 'trial' if kind == 'r9_trial' else 'proof' if kind == 'proof' else 'synthesis'
            if job.get('kind') != expected_kind:
                raise AdmissionDenied('Full-trial stage kind differs from immutable Engine job')
        child = context.get('child_admission')
        if not isinstance(child, dict) or child.get('status') != 'admitted':
            raise AdmissionDenied('Full-trial native stage requires its one-shot child admission')
        matches = {'operation_id': request['operation_id'],
                   'parent_plan_sha256': claim['plan_sha256'],
                   'parent_reproduction_id': claim['reproduction_id'],
                   'worker_identity': claim['worker_identity']}
        if any(child.get(key) != value for key, value in matches.items()):
            raise AdmissionDenied('Full-trial child admission differs from the claimed parent/stage')
        if child.get('kind') not in {'synthesis', 'proof', 'r9_trial', 'physical_trial'} or (kind != 'input_deployment' and child['kind'] != kind):
            raise AdmissionDenied('Full-trial child class is not the admitted synthesis/proof stage')
        if (not _finite(child.get('stage_cap_s')) or cap > child['stage_cap_s']
                or not _finite(child.get('effective_deadline_utc')) or deadline > child['effective_deadline_utc']):
            raise AdmissionDenied('Full-trial stage exceeds its consumed child allowance')
    if request.get('environment', {}).get('TMPDIR') != context['tmp_root']:
        raise AdmissionDenied('Request temporary directory is not explicitly bound')
    for key in ('TEMP', 'TMP'):
        if key in request.get('environment', {}) and request['environment'][key] != context['tmp_root']:
            raise AdmissionDenied('Alternate temporary environment escaped the bound project path')
    output = request.get('environment', {}).get('SHA_OUT')
    if output is not None and not output.startswith(context['canonical_root']+'/operations/'+request['operation_id']+'/'):
        raise AdmissionDenied('Native output path escaped the bound operation')
    prediction = context['prediction']
    if not isinstance(prediction, dict) or any(type(prediction.get(k)) is not int or prediction[k] < 0 for k in ('bytes','inodes')):
        raise AdmissionDenied('Incremental peak prediction is unknown')
    text = request.get('input_text_files', {})
    minimum_bytes = len(canonical(request).encode('utf-8')) + sum(len(value.encode('utf-8')) for value in text.values())
    minimum_inodes = len(text) + (8 if kind in {'synthesis','proof','r9_trial','physical_trial','r9_proof_fixture','model_load_probe','model_tiny_probe'} else 1)
    if kind in {'bounded_deployment','input_deployment'}:
        minimum_bytes += request.get('deployment', {}).get('bytes', 0)
    if prediction['bytes'] < minimum_bytes or prediction['inodes'] < minimum_inodes:
        raise AdmissionDenied('Declared prediction underestimates known input/control staging')
    if require_early:
        from .resource_gate import validate_receipt
        receipt = request['resource_admission'].get('early_receipt')
        try:
            outcome = validate_receipt(receipt, expected, now=now, policy=context['policy'])
        except (ValueError, TypeError, KeyError) as exc:
            raise AdmissionDenied('Early resource receipt is invalid: '+str(exc)) from exc
        if outcome is False or (isinstance(outcome, dict) and outcome.get('admitted') is not True):
            raise AdmissionDenied('Early resource receipt does not bind this live request', outcome if isinstance(outcome, dict) else None)
    return expected


def validate_observation_request(request, *, now=None):
    """Bind a denied read-only observation, including genuinely unknown facts.

    This is not execution admission: validate_request explicitly refuses this
    request shape. Missing resource facts remain None and must make evaluate
    deny. Only the immutable policy, source, owner and actual request are trusted.
    """
    now = time.time() if now is None else now
    if (not isinstance(request,dict) or request.get('observation_only') is not True
            or request.get('argv') != [] or request.get('input_text_files') != {}
            or any(key in request for key in ('deployment','workspace_manifest'))):
        raise AdmissionDenied('Only an explicit zero-command read-only observation is eligible')
    ctx=request.get('resource_admission',{}).get('context',{})
    fixed = _fixed_profile(ctx)
    if (ctx.get('schema')!='native_resource_admission_v3' or ctx.get('host')!=HOST or ctx.get('user')!=USER
            or ctx.get('operation_id')!=request.get('operation_id')
            or ctx.get('request_sha256')!=request_sha256(request)):
        raise AdmissionDenied('Observation request/authority binding changed')
    raw=ctx.get('policy_source_utf8');owner_raw=ctx.get('owner_budget_policy_source_utf8')
    if (not isinstance(raw,str) or _hash(raw.encode())!=RESOURCE_POLICY_SHA256
            or ctx.get('policy_sha256')!=RESOURCE_POLICY_SHA256 or json.loads(raw)!=ctx.get('policy')):
        raise AdmissionDenied('Observation resource policy changed')
    if (not isinstance(owner_raw,str) or _hash(owner_raw.encode())!=ctx.get('owner_budget_policy_sha256')
            or OWNER_POLICIES.get(ctx.get('owner_protocol_id'))!=ctx.get('owner_budget_policy_sha256')
            or ctx.get('owner_envelope_sha256')!=ctx.get('owner_budget_policy_sha256')):
        raise AdmissionDenied('Observation owner policy changed')
    owner=json.loads(owner_raw);phase=ctx.get('owner_phase_id')
    spec=next((p for p in owner['phases'] if p['phase_id']==phase),None)
    permitted={('P2_resources','workspace_bootstrap'),('R0_freeze','resource_observation')}
    if fixed:
        permitted.add(('B1_resources','workspace_bootstrap'))
    if (not spec or (phase,ctx.get('operation_class')) not in permitted
            or ctx.get('owner_role')!=spec['role'] or ctx.get('owner_status')!='active'
            or ctx.get('parent_claim') is not None or ctx.get('child_admission') is not None):
        raise AdmissionDenied('Observation owner/role is not an actual resource observer')
    for key,actual in source_bindings().items():
        if ctx.get(key)!=actual:raise AdmissionDenied('Observation implementation changed: '+key)
    for key in ('owner_phase_start','owner_checked_utc','owner_deadline_utc'):
        if not _finite(ctx.get(key)):raise AdmissionDenied('Observation owner clock is unknown')
    if (ctx['owner_phase_start']>now or ctx['owner_checked_utc']>now or now-ctx['owner_checked_utc']>120
            or ctx['owner_deadline_utc']<=now or request.get('deadline_utc',0)<=now
            or request['deadline_utc']>ctx['owner_deadline_utc']):
        raise AdmissionDenied('Observation owner is expired or changed')
    root=ctx.get('canonical_root');authority=ctx.get('workspace_authority',{})
    if (not isinstance(root,str) or not root.startswith('/') or '..' in root.split('/')
            or authority.get('canonical_root')!=root or authority.get('host')!=ctx['host']
            or authority.get('parent')!=str(Path(root).parent)
            or authority.get('source',{}).get('kind') not in {'user_project_authorization','allocated_workspace'}
            or not re.fullmatch('[0-9a-f]{64}',str(authority.get('source',{}).get('sha256','')))
            or root not in ctx.get('managed_roots',[]) or request.get('environment')!={'TMPDIR':ctx.get('tmp_root')}
            or not str(ctx.get('tmp_root','')).startswith(root+'/')):
        raise AdmissionDenied('Observation workspace scope changed')
    expected={key:ctx.get(key) for key in BOUND_FIELDS}
    if fixed:
        expected['resource_profile'] = ctx['resource_profile']
    expected.update({key:copy.deepcopy(ctx.get(key)) for key in
                     ('prediction','shared_lock','retained_growth','workspace_identity','bootstrap_manifest')})
    return expected


def evaluate_facts(request, facts, *, gate='client', now=None, require_early=False):
    from .resource_gate import evaluate
    now = time.time() if now is None else now
    expected = validate_request(request, now=now, require_early=require_early)
    context = request['resource_admission']['context']
    decision = evaluate(context['policy'], facts, context, now=now, expected_context=expected,
                        gate='remote_locked' if gate == 'final' else gate)
    if decision.get('admitted') is not True:
        raise AdmissionDenied('Fresh resource gate refused '+gate, decision)
    return decision


def sample_and_evaluate(request, *, lock=None, gate='final', require_early=True):
    from .resource_gate import parse_quota
    from .resource_sampler import collect_facts
    validate_request(request, require_early=require_early)
    facts = collect_facts(request['resource_admission']['context'], parse_quota, lock=lock)
    return facts, evaluate_facts(request, facts, gate=gate, require_early=require_early)


def _verify_lock(fd, binding):
    st = os.fstat(fd);path_st = os.lstat(binding['path'])
    if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
            or (st.st_dev, st.st_ino, st.st_uid) != (binding['dev'], binding['ino'], binding['uid'])
            or (path_st.st_dev, path_st.st_ino) != (st.st_dev, st.st_ino)):
        raise AdmissionDenied('Stable project lock inode/owner was replaced')
    return {'held': True, 'path': binding['path'], 'dev': st.st_dev, 'ino': st.st_ino, 'uid': st.st_uid}


@contextmanager
def existing_project_locks(context, *, inherited_fds=None):
    """Hold shared and per-workspace existing locks without create/truncate."""
    import fcntl
    bindings = [context['shared_lock']]+list(context.get('additional_locks',[]))
    local = context.get('workspace_lock')
    if local is not None and local['path'] != bindings[0]['path']:
        bindings.append(local)
    elif context.get('operation_class') not in {'workspace_bootstrap','bounded_deployment'}:
        raise AdmissionDenied('Prepared workspace lacks its existing legacy lock identity')
    unique={}
    for item in bindings:
        key=(item['dev'],item['ino'])
        if key not in unique:unique[key]=item
    bindings=sorted(unique.values(),key=lambda b:b['path'])
    opened = []
    try:
        if inherited_fds is not None and len(inherited_fds) != len(bindings):
            raise AdmissionDenied('Inherited lock set differs from the request authority')
        for index, binding in enumerate(bindings):
            fd = (int(inherited_fds[index]) if inherited_fds is not None else
                  os.open(binding['path'], os.O_RDWR | os.O_NOFOLLOW))
            opened.append(fd)
            _verify_lock(fd, binding)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _verify_lock(fd, binding)
        shared_index=next(i for i,b in enumerate(bindings) if (b['dev'],b['ino'])==(context['shared_lock']['dev'],context['shared_lock']['ino']))
        yield {'fds': opened, 'bindings':bindings, 'shared': _verify_lock(opened[shared_index],bindings[shared_index])}
    except (OSError, BlockingIOError) as exc:
        raise AdmissionDenied('Existing shared project exclusion is unavailable: '+str(exc)) from exc
    finally:
        # Close only. Inherited descriptors share their flock open-file
        # description; an explicit LOCK_UN in the launcher would unlock the
        # manager while it is running. Final holder close releases the lock.
        for fd in opened:
            os.close(fd)


def fresh_resource_check(budget, context, retained_growth, *, out, operation_id='R0_resource_001'):
    """Live R0 read-only observation; never grants native or mutation permission."""
    from .remote import SSHTransport
    from .ledger import atomic_json
    pid='R0_freeze';phase=budget.active(pid);start=time.time();ctx=copy.deepcopy(context)
    if budget.spec(pid)['role']!='readiness':raise AdmissionDenied('Readiness owner required')
    raw=budget.envelope_path.read_bytes().decode('utf-8')
    ctx.update(owner_protocol_id=budget.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=_hash(raw.encode()),owner_phase_id=pid,owner_role='readiness',
        owner_phase_start=phase['started_utc'],owner_envelope_sha256=budget.envelope_sha256,
        owner_deadline_utc=min(phase['original_deadline_utc'],start+budget.remaining(pid)),
        owner_status='active',owner_checked_utc=start,retained_growth=copy.deepcopy(retained_growth),
        operation_class='resource_observation',operation_id=operation_id)
    ctx.pop('parent_claim',None);ctx.pop('child_admission',None)
    request=bind_request({'operation_id':operation_id,'argv':[],'input_text_files':{},
        'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':25,
        'deadline_utc':min(start+25,ctx['owner_deadline_utc'])},ctx,'resource_observation')
    output=Path(out)
    output.resolve().relative_to(Path(budget.root).resolve())
    sidecars={name:output.with_name(output.stem+'.'+name+'.json') for name in ('decision','expected_context','policy')}
    if any(path.exists() for path in [output,*sidecars.values()]):raise AdmissionDenied('Readiness observation output already exists')
    expected=validate_request(request)
    try:receipt=SSHTransport(ctx).admit(request)
    except AdmissionDenied as error:receipt=dict(error.receipt,admitted=False,error=str(error))
    atomic_json(sidecars['decision'],receipt)
    atomic_json(sidecars['expected_context'],expected)
    sidecars['policy'].write_bytes(ctx['policy_source_utf8'].encode('utf-8'))
    refs={name:{'path':str(path),'sha256':_hash(path.read_bytes())} for name,path in sidecars.items()}
    value={'schema':'resource_readiness_observation_v3','admitted':receipt.get('admitted') is True,
        'request':request,**refs,'started_utc':start,'ended_utc':time.time(),
        'remote_writes':0,'native_EDA_launches':0,'owner_phase_id':pid}
    atomic_json(output,value)
    boundref={'path':str(output),'sha256':_hash(output.read_bytes())}
    budget.record(pid,{'event':'readiness_fresh_resource_observed','operation_id':operation_id,
        'admitted':value['admitted'],'controller_elapsed_s':value['ended_utc']-start,
        'receipt':boundref,'receipt_sha256':boundref['sha256'],'native_EDA_launches':0})
    return dict(value,receipt=boundref,receipt_path=str(output),receipt_sha256=boundref['sha256'])
