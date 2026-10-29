"""R3/RANDOM_V2 common raw-evidence rules; never launch or alter a receipt.

Model/resource/software/transport qualification are independent gates owned by
their respective consumers. This module cannot manufacture those conclusions.
"""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import json
import math
import statistics

from . import contracts as c
from .ledger import canonical_json, digest
from . import cadpc_protocol
from .technology_identity import technology_input_identity, model_setup_identity, verified_content

CONTEXT = 'sha256_science_context_v3'
R3 = 'SHA256_ASAP7_ADVANCE_20261025_R3'
RANDOM = 'GENUS_ASAP7_SHA256_RANDOM_V2'
EFFORTS = c.EFFORTS
MMM = dict(c.MEDIUM)
HHH = dict(c.HIGH)
HME = dict(zip(EFFORTS, ('high', 'medium', 'extreme')))
SLOTS = [('MMM_1', MMM), ('MMM_2', MMM), ('MMM_3', MMM), ('HHH', HHH), ('HME', HME)]
HME_SOURCE = '180f7ef63600cae6c3fb431ff7ac88e4e915059107e7df6979e473d2b6f1a2d2'
PROPOSAL_SHA256 = 'e87810413a52b2f5a7bcaacddeff707dca1fad65fe0730361c8312ae1fafb022'


class ScienceError(ValueError):
    pass


def validate_claim_semantics(claim):
    """Reject a structured statistical claim unsupported by this protocol."""
    if not isinstance(claim,dict):raise ScienceError('Scientific claim semantics must be a mapping')
    for key in ('is_confidence_interval','repeatability_is_confidence_interval','statistical_significance_established'):
        if key in claim and claim[key] is not False:
            raise ScienceError('Repeatability thresholds are not statistical confidence/significance')
    if claim.get('threshold_interpretation') not in (None,'repeatability_admission'):
        raise ScienceError('Only repeatability admission interpretation is supported')
    return {'threshold_interpretation':'repeatability_admission','is_confidence_interval':False,
            'statistical_significance_established':False}


def _load(root, value, mappings=None):
    return c._load(value, Path(root), mappings)


def _ref(root, value, mappings=None):
    return c._ref(value, Path(root), mappings)


def _finite(value, name, positive=False):
    try:
        return c._number(value, name, positive=positive)
    except ValueError as error:
        raise ScienceError(str(error)) from error


def _context(root, context, path_mappings=None):
    root = Path(root).resolve()
    ctx = _load(root, context, path_mappings)
    new_protocol = ctx.get('protocol_id') in (cadpc_protocol.NATIVE, cadpc_protocol.RANDOM)
    if ctx.get('schema') != CONTEXT or ctx.get('protocol_id') not in (R3, RANDOM, 'SHA256_ASAP7_CONTINUE_20261025_R4', cadpc_protocol.NATIVE, cadpc_protocol.RANDOM):
        raise ScienceError('Explicit R3/RANDOM science context required')
    if new_protocol:
        cadpc_protocol.validate_source_contracts(ctx.get('source_contract_bindings'))
    validate_claim_semantics(ctx.get('claim_semantics',{}))
    mappings = dict(ctx.get('path_mappings', {}), **(path_mappings or {}))
    physical = _load(root, ctx['physical_contract'], mappings)
    baseline = _load(root, ctx['baseline_contract'], mappings)
    if physical.get('schema') != 'fixed_physical_contract_v1' or physical.get('technology_status') not in ('qualified_equivalent', 'qualified_revised'):
        raise ScienceError('A qualified physical contract identity is required')
    if baseline.get('schema') != 'sha256_baseline_constraints_v3' or baseline['clock']['period_s'] != 1e-9:
        raise ScienceError('Fixed 1000ps baseline contract required; no clock ladder')
    if new_protocol and ctx['baseline_contract']['sha256'] != cadpc_protocol.SOURCE_CONTRACTS['baseline_contract']['sha256']:
        raise ScienceError('New owner must bind unchanged scientific source contract bytes')
    if physical.get('period_s') != 1e-9:
        raise ScienceError('Physical contract period differs from fixed baseline')
    for key in ('model_id', 'experiment_id', 'inputs', 'tools', 'qualification'):
        if not physical.get(key):
            raise ScienceError('Missing physical identity: '+key)
    qualification = _load(root, physical['qualification'], mappings)
    if (qualification.get('model_id') != physical['model_id']
            or qualification.get('physical_status') != physical['technology_status']):
        raise ScienceError('Physical qualification identity differs')
    refs = []
    for item in physical['inputs']:
        path = _ref(root, item, mappings)
        refs.append((item, path))
    semantic = [{'target': item['target'], 'sha256': item['sha256']} for item, _ in refs]
    if len({row['target'] for row in semantic}) != len(semantic):
        raise ScienceError('Duplicate full-trial input role')
    input_hash = digest(semantic)
    if not new_protocol and qualification.get('input_set_sha256') != input_hash:
        raise ScienceError('Qualified input set differs from actual source/model inputs')
    profile_refs = {item['target']:dict(path=str(path), sha256=item['sha256']) for item,path in refs
                    if item['target'].startswith('vendor/tutorial_genus/') and '/sources/' not in item['target']}
    load_order = physical.get('profile_load_order')
    if load_order is None:
        load_order = _load(root,root/'config/project_contract.json')['technology']['default_paths']
    if len(load_order) != 10 or set(load_order) != set(profile_refs):
        raise ScienceError('Exact ordered five libraries/four LEFs/one QRC required')
    profiles = [profile_refs[target] for target in load_order]
    qual = {'selected_profile_paths': profiles,
            'library_paths': [x['path'] for x in profiles if x['path'].endswith('.lib')],
            'lef_paths': [x['path'] for x in profiles if x['path'].endswith('.lef')],
            'output_load_F': physical['output_load_F'], 'path_mappings': mappings}
    if new_protocol:
        from .model_validation import validate_model_qualification, SCHEMA_V4
        resolve = lambda row: c._path(row['path'], root, mappings)
        deadline = ctx.get('validation_deadline_utc')
        derived = technology_input_identity(physical['inputs'], resolve=resolve,
            load_order=load_order, deadline=deadline)
        checked = validate_model_qualification(root, physical['qualification'],
            path_mappings=mappings, external_roots=ctx.get('external_evidence_roots', ()), deadline=deadline)
        if not checked.get('qualified') or checked.get('model_id') != physical['model_id']:
            raise ScienceError('Current raw model qualification did not establish this model')
        plan = _load(root, qualification['plan'], mappings)
        if physical['tools']['genus']['build'] != plan.get('tool_build'):
            raise ScienceError('Physical Genus build differs from qualified model plan')
        if qualification.get('schema') == SCHEMA_V4:
            if physical.get('model_setup', {}).get('tool_build') != plan['tool_build']:
                raise ScienceError('Model setup build differs from qualified model plan')
            setup = model_setup_identity(physical.get('model_setup'), resolve=resolve,
                technology_input_sha256=derived['technology_input_sha256'], deadline=deadline)
            for key, observed in (('technology_input_sha256', derived['technology_input_sha256']),
                                  ('model_setup_sha256', setup['model_setup_sha256'])):
                if checked.get(key) != observed or physical.get(key) != observed:
                    raise ScienceError('Physical/model actual-byte identity differs: '+key)
            qual['model_setup_sha256'] = setup['model_setup_sha256']
        else:
            # A legacy schema is reusable only through its complete same-schema
            # equivalent witness. No old sheet-R value is reinterpreted as R/length.
            if physical['technology_status'] != 'qualified_equivalent' or not checked.get('effective_model_equivalence'):
                raise ScienceError('New revised model requires the explicit per-length v4 schema')
            plan_identity = technology_input_identity(plan['inputs'], resolve=resolve,
                load_order=load_order, deadline=deadline)
            if plan_identity['technology_input_sha256'] != derived['technology_input_sha256']:
                raise ScienceError('Legacy equivalent plan/physical technology projection differs')
            for probe in qualification['probes']:
                request = _load(root, probe['request'], mappings)
                probe_identity = technology_input_identity(request.get('input_refs', request.get('inputs')),
                    resolve=resolve, load_order=load_order, deadline=deadline)
                if probe_identity['technology_input_sha256'] != derived['technology_input_sha256']:
                    raise ScienceError('Legacy equivalent actual probe technology differs')
        qual['technology_input_sha256'] = derived['technology_input_sha256']
    return root, ctx, physical, baseline, qual, input_hash, mappings


def science_binding(root, context, *, slot, role, index, seed=None, path_mappings=None):
    root, ctx, physical, _, qual, input_hash, _ = _context(root, context, path_mappings)
    return {'protocol_id': ctx['protocol_id'], 'model_id': physical['model_id'],
            'experiment_id': physical['experiment_id'], 'input_set_sha256': input_hash,
            'baseline_contract_sha256': ctx['baseline_contract']['sha256'],
            'plan_lock_sha256': ctx.get('plan_lock', {}).get('sha256'),
            'slot': slot, 'role': role, 'index': index, 'seed': seed,
            **{key: qual[key] for key in ('technology_input_sha256','model_setup_sha256') if key in qual}}


def validate_frozen_transformation_policy(root, measurement, context, baseline, qual, mappings):
    """Compare observed getters with the immutable parent policy, including both."""
    binding = context.get('fixed_policy_contract')
    expected_hash = baseline['historical_source']['experiment_lock_sha256']
    if not isinstance(binding, dict) or binding.get('sha256') != expected_hash:
        raise ScienceError('Exact immutable parent transformation policy contract is required')
    parent = _load(root, binding, mappings)
    source = parent.get('resolved_contract', parent.get('contract', parent))
    expected = source['technology']['actual_dont_use_policy']['values']
    directory = c._path(measurement['native_evidence']['directory'], root, mappings)
    facts = c.native_policy_facts(directory, qual['library_paths'])
    if baseline['transformations'].get('auto_ungroup') != 'both':
        raise ScienceError('Frozen auto-ungroup contract changed')
    if any(row.get('auto_ungroup') != 'both' for row in facts['effective_settings'].values()):
        raise ScienceError('Effective auto-ungroup differs from frozen both')
    if not expected or any(facts.get(key) != value for key, value in expected.items()):
        raise ScienceError('Effective dont_use policy differs from exact frozen parent semantics')
    return {'status':'matched_frozen_parent','source_contract_sha256':expected_hash,
            'auto_ungroup':'both','observed':facts}


def validate_trial_model_association(root, execution, physical, qual, mappings, *, deadline=None):
    """Join the submitted synthesis job and actual files to the qualified model."""
    import hashlib
    directory = c._path(execution['output_dir'], root, mappings)
    request = _load(root, directory/'request.json')
    job = _load(root, directory/'job.json')
    submitted = request.get('input_text_files', {})
    if json.loads(submitted.get('job.json', '{}')) != job or job.get('kind') != 'synthesis':
        raise ScienceError('Actual synthesis job differs from submitted request')
    refs = job.get('input_bindings')
    resolve = lambda row: c._path(row['path'], root, mappings)
    actual = technology_input_identity(refs, resolve=resolve, deadline=deadline)
    declared = technology_input_identity(refs, resolve=resolve,
        load_order=job.get('technology_load_order'), deadline=deadline)
    wanted = qual['technology_input_sha256']
    if (not isinstance(job.get('technology_load_order'), list)
            or actual['technology_input_sha256'] != declared['technology_input_sha256']
            or actual['technology_input_sha256'] != wanted
            or job.get('technology_input_sha256') != wanted):
        raise ScienceError('Actual synthesis technology order/content differs from qualified model')
    before = _load(root, directory/'input_before.json')
    after = _load(root, directory/'input_after.json')
    if before != after or before != [dict(row, actual_sha256=row['sha256']) for row in refs]:
        raise ScienceError('Actual synthesis input before/after differs from request manifest')
    script = job.get('native_script')
    if not isinstance(script, dict) or script not in refs or script.get('target') != 'flow/synthesize.tcl':
        raise ScienceError('Actual synthesis script absent from native input manifest')
    observed = verified_content(script, resolve=resolve, deadline=deadline)
    expected_scripts = [row for row in physical['inputs'] if row['target'] == 'flow/synthesize.tcl']
    if len(expected_scripts) != 1:
        raise ScienceError('Exactly one frozen full-worker synthesis script required')
    source = verified_content(expected_scripts[0], resolve=resolve, deadline=deadline)
    text = submitted.get('synthesize.tcl')
    if (not isinstance(text, str) or source != observed
            or hashlib.sha256(text.encode('utf-8')).hexdigest() != observed['sha256']
            or (directory/'synthesize.tcl').read_bytes() != text.encode('utf-8')):
        raise ScienceError('Actual rendered synthesis script differs from frozen/submitted bytes')
    command = _load(root, directory/'actual_command.json')
    argv = job.get('argv', [])
    if (command.get('argv') != argv or argv != [physical['tools']['genus']['executable'],
            '-no_gui', '-batch', '-files', script['path']]):
        raise ScienceError('Actual synthesis command did not execute the bound script/tool')
    result = {'technology_input_sha256': wanted, 'rendered_native_script_sha256': observed['sha256']}
    if 'model_setup_sha256' in qual:
        setup = job.get('model_setup')
        derived = model_setup_identity(setup, resolve=resolve,
            technology_input_sha256=wanted, deadline=deadline)
        if (derived['model_setup_sha256'] != qual['model_setup_sha256']
                or job.get('model_setup_sha256') != derived['model_setup_sha256']):
            raise ScienceError('Actual synthesis setup differs from qualified model')
        for key in ('loading_script', 'layer_map'):
            if setup[key] is not None and setup[key] not in refs:
                raise ScienceError('Actual synthesis setup dependency omitted from manifest')
        required_env = {'SHA_MODEL_SETUP_TCL': setup['loading_script']['path'],
            'SHA_MODEL_LAYER_MAP': '' if setup['layer_map'] is None else setup['layer_map']['path'],
            'SHA_MODEL_SETUP_SHA256': derived['model_setup_sha256'],
            'SHA_INTERCONNECT_MODE': setup['interconnect_mode']}
        if any(request.get('environment', {}).get(key) != value for key, value in required_env.items()):
            raise ScienceError('Actual synthesis environment did not select the bound model setup')
        result['model_setup_sha256'] = derived['model_setup_sha256']
    elif job.get('model_setup') is not None or physical['technology_status'] != 'qualified_equivalent':
        raise ScienceError('Unqualified synthesis setup cannot use the legacy-equivalent route')
    return result


def _stage_identity(root, execution, mappings, science=None):
    if not isinstance(execution, dict) or execution.get('terminal') is not True or execution.get('remaining_owned') != []:
        raise ScienceError('observation_pending: native ownership is not terminal')
    directory = c._path(execution['output_dir'], root, mappings)
    raw = _load(root, directory/'state.json')
    request = _load(root, directory/'request.json')
    job = _load(root, directory/'job.json')
    command = _load(root, directory/'actual_command.json')
    if (raw.get('operation_id') != execution.get('operation_id')
            or request.get('operation_id') != execution.get('operation_id')
            or raw.get('remaining_owned_after_termination') != []
            or raw.get('returncode') != execution.get('exit_code')):
        raise ScienceError('Actual native process/operation differs from stored execution')
    for field in ('boot_id', 'manager_pid', 'manager_birth', 'started_utc', 'ended_utc'):
        if raw.get(field) is None:
            raise ScienceError('Missing actual native execution identity: '+field)
    start = datetime.fromisoformat(raw['started_utc'].replace('Z', '+00:00')).timestamp()
    end = datetime.fromisoformat(raw['ended_utc'].replace('Z', '+00:00')).timestamp()
    if not start <= _finite(command['started_utc'], 'native child start') <= end:
        raise ScienceError('Actual child start is outside manager interval')
    deadline = _finite(request['deadline_utc'], 'native request deadline')
    if end > deadline or not (execution.get('accepted_before_deadline') is True or execution.get('committed_before_deadline') is True):
        raise ScienceError('Late actual native evidence')
    if science is not None and job.get('science_binding') != science:
        raise ScienceError('Native job did not bind this protocol/model/slot; old PPA cannot be relabeled')
    return {'operation_id': raw['operation_id'], 'native_directory': execution.get('native_output_dir', str(directory)),
            'boot_id': raw['boot_id'], 'manager_pid': raw['manager_pid'], 'manager_birth': raw['manager_birth'],
            'started_utc': start, 'ended_utc': end}


def _owner_evidence(root, ctx, raw, mappings):
    from .closure_budget import ClosureBudget
    if not ctx.get('budget_root'):
        raise ScienceError('Current trial requires an explicit actual v3 budget root')
    budget=ClosureBudget(c._path(ctx['budget_root'],root,mappings))
    if budget.envelope.get('protocol_id') != ctx['protocol_id']:
        raise ScienceError('Actual owner protocol differs')
    if ctx.get('budget_envelope_sha256') != budget.envelope_sha256:
        raise ScienceError('Current science context does not bind the exact owner envelope')
    events=budget.events();phases=budget.phases();run=raw['run_id']
    admitted=[e for e in events if e.get('event')=='native_admitted' and e.get('operation_id')==run]
    terminal=[e for e in events if e.get('event')=='native_terminal' and e.get('operation_id')==run and e.get('terminal') is True]
    claims=[e for e in events if e.get('event')=='fixed_worker_claimed' and e.get('reproduction_id')==run]
    if len(admitted)!=1 or not terminal or len(claims)!=1:
        raise ScienceError('Actual unique admission/worker claim/native terminal required')
    bound=admitted[0]['bindings']
    if (raw.get('owner_binding') != bound or bound.get('science_binding') != raw.get('science_binding')
            or any(claims[0].get(k)!=v for k,v in bound.items())):
        raise ScienceError('Raw trial/claim differs from immutable owner admission')
    phase=phases[admitted[0]['phase_id']]
    for execution in (raw.get('synthesis_execution'),raw.get('proof_execution')):
        if not execution:continue
        directory=c._path(execution['output_dir'],root,mappings)
        job=_load(root,directory/'job.json')
        if job.get('owner_binding')!=bound:
            raise ScienceError('Native executed job has no exact owner/plan admission binding')
        raw_state=_load(root,directory/'state.json')
        start=datetime.fromisoformat(raw_state['started_utc'].replace('Z','+00:00')).timestamp()
        end=datetime.fromisoformat(raw_state['ended_utc'].replace('Z','+00:00')).timestamp()
        if not phase['started_utc'] <= start <= end <= bound['execution_deadline_utc']:
            raise ScienceError('Native execution lies outside its actual admitted owner/child interval')
    return bound


def _complete_history(root,ctx,rows,mappings):
    from .closure_budget import ClosureBudget
    if not ctx.get('budget_root'):raise ScienceError('Explicit actual v3 budget root required')
    budget=ClosureBudget(c._path(ctx['budget_root'],root,mappings))
    events=budget.events()
    admitted={e['operation_id'] for e in events if e.get('event')=='native_admitted'
              and e.get('kind') in {'fixed_sha_trial','fresh_control_sha_trial','random_sha_trial','confirmation_sha_trial'}}
    terminal={e['operation_id'] for e in events if e.get('event')=='native_terminal' and e.get('terminal') is True}
    expected=admitted & terminal
    actual={r['run_id'] for r in rows}
    if len(actual)!=len(rows) or actual!=expected:
        raise ScienceError('Complete scientific history differs from actual admissions; failures cannot be deleted')
    return sorted(admitted-terminal)


def validate_trial_evidence(root, trial, context, *, path_mappings=None, historical=False):
    """Reparse a completed trial, retaining failures independently of PPA.

    ``historical`` is used only inside the equivalent-obligations consumer.
    The caller must not promote the returned facts to physical qualification.
    """
    root, ctx, physical, baseline, qual, input_hash, mappings = _context(root, context, path_mappings)
    outer = _load(root, trial, mappings)
    if outer.get('schema') in ('fixed_reproduction_v2','scientific_trial_receipt_v3') and not outer.get('outcome',{}).get('result'):
        raise ScienceError('Recorded incomplete trial: '+str(outer.get('reason',outer.get('observation_status','no native result'))))
    raw = deepcopy(outer.get('outcome', {}).get('result', outer))
    expected = raw.get('science_binding')
    if not historical:
        if not isinstance(expected, dict):
            raise ScienceError('New trial lacks source-bound science identity')
        identity = {k: v for k, v in science_binding(root, context, slot=expected.get('slot'), role=expected.get('role'),
                    index=expected.get('index'), seed=expected.get('seed'), path_mappings=mappings).items()}
        if expected != identity:
            raise ScienceError('Trial belongs to another model/experiment/protocol/input set')
        _owner_evidence(root,ctx,raw,mappings)
    syn = _stage_identity(root, raw.get('synthesis_execution'), mappings, None if historical else expected)
    if (not historical and ctx['protocol_id'] in (cadpc_protocol.NATIVE, cadpc_protocol.RANDOM)
            and raw.get('measurement') is not None):
        validate_trial_model_association(root, raw['synthesis_execution'], physical, qual, mappings,
            deadline=ctx.get('validation_deadline_utc'))
    if raw['synthesis_execution'].get('execution_status') in ('tool_error','trial_timeout') and not raw.get('measurement'):
        # Only a pre-frozen, source-bound diagnosis rule can establish that
        # a terminal error is local to a configuration. Unknown errors stop.
        rules = _load(root,ctx['configuration_local_failure_rules'],mappings) if ctx.get('configuration_local_failure_rules') else {}
        native = c._path(raw['synthesis_execution']['output_dir'],root,mappings)
        stdout = (native/'stdout.log').read_text()
        before = _load(root,native/'input_before.json'); after = _load(root,native/'input_after.json')
        if before != after or not before or any(r.get('actual_sha256') != r.get('sha256') for r in before):
            raise ScienceError('Failed synthesis input identity is incomplete or changed')
        if rules.get('schema') != 'sha256_configuration_local_failures_v1' or rules.get('frozen_before_first_trial_utc',math.inf) >= syn['started_utc']:
            raise ScienceError('Unclassified terminal tool failure; no shared-defect waiver')
        matches = [r for r in rules.get('rules',[]) if r.get('stage')=='synthesis' and r.get('scope')=='configuration_local'
                   and r.get('native_exact_line') and r['native_exact_line'] in stdout.splitlines()]
        if len(matches) != 1 or any(word.lower() in stdout.lower() for word in ('license checkout failed','no space left','quota exceeded','segmentation fault','internal error')):
            raise ScienceError('Terminal failure is unknown or shared; stop native')
        return {'run_id':raw['run_id'],'classification':'terminal_configuration_failure','eligible':False,
                'configuration':raw['configuration'],'science_binding':expected,'native_identities':[syn],
                'elapsed_seconds':_finite(raw['elapsed_seconds'],'trial elapsed',True),'raw':raw,
                'failure_diagnosis':matches[0]}
    if raw.get('proof_execution'):
        proof_id = _stage_identity(root, raw['proof_execution'], mappings, None if historical else expected)
        # Parse failure first; it must never be recategorized as infeasibility.
        parsed_proof = c._proof(root, raw['preservation'], raw['proof_execution'], mappings)
        if parsed_proof.get('credible_counterexample') or parsed_proof.get('preservation_status') == 'mismatch':
            return {'run_id':raw['run_id'],'configuration':raw.get('configuration'),
                    'science_binding':expected,'elapsed_seconds':raw.get('elapsed_seconds'),
                    'classification': 'preservation_failed', 'eligible': False, 'raw': raw,
                    'preservation': parsed_proof, 'native_identities': [syn, proof_id]}
    else:
        raise ScienceError('Every complete synthesis artifact requires full-top proof, including infeasible PPA')
    result = c._trial(root, raw, qual, top='sha256', period=1e-9, required_feasible=False, proof=True)
    if not historical:
        worker=outer.get('outcome',{}).get('execution')
        if worker is not None and (worker.get('execution_status')!='completed' or worker.get('exit_code')!=0 or worker.get('remaining_owned')!=[]):
            raise ScienceError('Complete local worker ownership/execution did not pass')
        complete_wall=_finite(outer.get('measured_elapsed_s',raw.get('complete_trial_wall_s')),'complete trial wall',True)
        if complete_wall+1e-6 < result['synthesis_s']+result['proof_s']:
            raise ScienceError('Complete child wall omits actual native stage cost')
        result['engine_elapsed_seconds']=result['elapsed_seconds']
        result['elapsed_seconds']=complete_wall
    measurement = result['measurement']
    if measurement.get('tool_build') != physical['tools']['genus']['build']:
        raise ScienceError('Actual Genus build differs from qualified model')
    if result['preservation']['binding']['tool']['build'] != physical['tools']['conformal']['build']:
        raise ScienceError('Actual Conformal build differs')
    load = baseline['constraints']['output_load']['nominal_output_load_F']
    if physical['output_load_F'] != load:
        raise ScienceError('Nominal output load changed')
    c.validate_output_load_policy(root, measurement, load, path_mappings=mappings)
    if ctx['protocol_id'] in (cadpc_protocol.NATIVE, cadpc_protocol.RANDOM):
        result['transformation_policy'] = validate_frozen_transformation_policy(
            root, measurement, ctx, baseline, qual, mappings)
    feasible = result['assessment']['ppa_feasible']
    result.update(classification='valid_feasible' if feasible else 'valid_infeasible', eligible=feasible,
                  configuration=measurement['configuration'], native_identities=[syn, proof_id],
                  science_binding=expected, input_set_sha256=input_hash, raw=raw,
                  model_id=physical['model_id'], experiment_id=physical['experiment_id'])
    return result


def _independent(rows):
    ids, native, run_ids = set(), set(), set()
    for row in rows:
        if row['run_id'] in run_ids:
            raise ScienceError('Same actual run was reused or renamed')
        run_ids.add(row['run_id'])
        for stage in row['native_identities']:
            key = (stage['boot_id'], stage['manager_pid'], stage['manager_birth'])
            if stage['operation_id'] in ids or stage['native_directory'] in native or key in ids:
                raise ScienceError('Same actual native operation/directory/execution was reused')
            ids.add(stage['operation_id']); ids.add(key); native.add(stage['native_directory'])


def validate_fixed_evidence(root, context, sequence, receipts, *, path_mappings=None):
    _, ctx, physical, _, _, input_hash, mappings = _context(root, context, path_mappings)
    seq = _load(root, sequence, mappings)
    expected_identity = {'model_id': physical['model_id'], 'experiment_id': physical['experiment_id'], 'input_set_sha256': input_hash}
    if any(seq.get(k) != v for k, v in expected_identity.items()) or seq.get('schema') != 'sha256_fixed_sequence_v3':
        raise ScienceError('Fixed sequence belongs to another model/input/experiment')
    if seq.get('branch') != physical['technology_status']:
        raise ScienceError('Fixed sequence qualification branch differs')
    if physical['technology_status'] == 'qualified_equivalent':
        if not seq.get('equivalent_obligations'):
            raise ScienceError('Equivalent branch requires complete historical reuse obligations')
        reused = validate_equivalent_reuse(root, context, seq['equivalent_obligations'], path_mappings=mappings)
        if not seq.get('missing_evidence_obligation'):
            if receipts:
                raise ScienceError('Equivalent defaults to zero new full trials')
            return dict(reused, action='complete', next_slot=None)
        slots = [('MMM_gap', MMM)]
    else:
        slots = SLOTS
        if seq.get('slots') != [{'slot': s, 'configuration': cfg} for s, cfg in slots]:
            raise ScienceError('Exact MMMx3/HHH/HME sequence required')
        if seq.get('historical_representative', {}).get('sha256') != HME_SOURCE:
            raise ScienceError('Wrong predeclared HME historical source')
        _ref(root, seq['historical_representative'], mappings)
    if len(receipts) > len(slots):
        raise ScienceError('Fixed sequence attempt allowance exceeded')
    rows = []
    repeat = None
    for index, receipt in enumerate(receipts):
        row = validate_trial_evidence(root, receipt, context, path_mappings=mappings)
        slot, config = slots[index]
        binding = row.get('science_binding') or {}
        role='baseline_reference' if index<3 else 'strong_control_observation' if index==3 else 'historical_representative_observation'
        if binding.get('slot') != slot or binding.get('index') != index or row.get('configuration') != config or binding.get('role') != role:
            raise ScienceError('Fixed slot/configuration/order differs')
        rows.append(row); _independent(rows)
        if row['classification'] != 'valid_feasible' and row['classification'] != 'valid_infeasible':
            return {'action': 'stop', 'reason': row['classification'], 'baseline_admission': 'incomplete', 'trials': rows}
        if index < (3 if len(slots) == 5 else 1) and not row['eligible']:
            return {'action': 'stop', 'reason': 'baseline_infeasible', 'baseline_admission': 'infeasible', 'trials': rows}
        if index == 2 and len(slots) == 5:
            repeat = c.reference_repeatability(rows[:3])
            if not repeat['passed']:
                return {'action': 'stop', 'reason': 'repeatability_failed', 'baseline_admission': 'repeatability_failed', 'repeatability': repeat, 'trials': rows}
    pending = _complete_history(root,ctx,rows,mappings) if physical['technology_status']=='qualified_revised' or receipts else []
    passed = len(rows) >= (3 if len(slots) == 5 else 1)
    return {'action': 'complete' if len(rows) == len(slots) else 'next',
            'next_slot': None if len(rows) == len(slots) else slots[len(rows)][0], 'next_index': len(rows),
            'baseline_admission': 'passed' if passed else 'provisional' if rows else 'not_run',
            'fixed_validation_status': 'complete' if len(rows) == len(slots) and passed and not pending else 'incomplete',
            'pending_parent_admissions':pending,'repeatability': repeat, 'trials': rows}


def validate_equivalent_reuse(root, context, obligations, *, path_mappings=None):
    _, ctx, physical, _, _, _, mappings = _context(root, context, path_mappings)
    value = _load(root, obligations, mappings)
    if physical['technology_status'] != 'qualified_equivalent' or value.get('schema') != 'sha256_equivalent_obligations_v3':
        raise ScienceError('Explicit equivalent-model reuse obligations required')
    qualification = _load(root, physical['qualification'], mappings)
    witness = value.get('model_equivalence_evidence')
    if not witness or qualification.get('equivalence_obligations') != witness:
        raise ScienceError('Equivalent route lacks the same source-bound effective-model witness')
    from .model_validation import validate_effective_model_equivalence
    equivalence = validate_effective_model_equivalence(root, witness,
        current_plan=qualification.get('plan'), current_probes=qualification.get('probes'),
        path_mappings=mappings, external_roots=ctx.get('external_evidence_roots', ()))
    for key in ('model_equivalence_evidence', 'instrumentation_semantics', 'functional_receipt'):
        _ref(root, value[key], mappings)
    c._functional(Path(root), value['functional_receipt'], mappings)
    refs = [validate_trial_evidence(root, x, context, path_mappings=mappings, historical=True) for x in value['MMM']]
    _independent(refs)
    if any(not x['eligible'] for x in refs):
        raise ScienceError('Equivalent MMM evidence is not valid feasible')
    repeat = c.reference_repeatability(refs)
    if not repeat['passed']:
        raise ScienceError('Equivalent MMM repeatability failed')
    controls = []
    for key, config in [('HHH', HHH), ('HME', HME)]:
        x = validate_trial_evidence(root, value[key], context, path_mappings=mappings, historical=True)
        if x.get('configuration') != config or x['classification'] not in ('valid_feasible', 'valid_infeasible'):
            raise ScienceError('Equivalent '+key+' obligation is missing/invalid')
        controls.append(x)
    _independent(refs+controls)
    operations = {row['native_identities'][0]['operation_id'] for row in refs+controls}
    if set(equivalence.get('historical_operation_ids', ())) != operations:
        raise ScienceError('Effective-model witness does not cover every reused native synthesis operation')
    exported = _load(root, witness, mappings)['historical_exports']
    for row in refs+controls:
        execution = row['raw']['synthesis_execution']
        native = c._path(execution['output_dir'], root, mappings)
        matches = [item for item in exported if _load(root, item['state'], mappings).get('operation_id') == execution['operation_id']]
        if len(matches) != 1 or any(matches[0][key]['sha256'] != c._sha(native/(key+'.json')) for key in ('state','request')):
            raise ScienceError('Historical model witness is not the reused actual request/state')
        if _load(root, matches[0]['execution'], mappings) != execution:
            raise ScienceError('Historical model witness substituted the actual native execution')
    if value.get('historical_representative', {}).get('sha256') != HME_SOURCE:
        raise ScienceError('Equivalent HME selection source differs')
    _ref(root, value['historical_representative'], mappings)
    return {'baseline_admission': 'passed', 'fixed_validation_status': 'complete',
            'reuse_mode': 'qualified_equivalent_raw_reparse', 'repeatability': repeat, 'trials': refs+controls,
            'effective_model_equivalence':equivalence}


def _rank(row):
    return (row['measurement']['mapped_standard_cell_area'], row['elapsed_seconds'], canonical_json(row['configuration']))


def validate_random_history(root, context, plan, trials, *, path_mappings=None):
    """Recompute prefix/controls/confirmation; zero random is never complete."""
    _, ctx, physical, _, _, _, mappings = _context(root, context, path_mappings)
    if ctx['protocol_id'] not in (RANDOM, cadpc_protocol.RANDOM):
        raise ScienceError('R3 cannot run random search')
    plan = _load(root, plan, mappings)
    orders = _load(root, plan['proposal_lock'], mappings)
    proposal_path = _ref(root,plan['proposal_lock'],mappings)
    if c._sha(proposal_path) != PROPOSAL_SHA256:
        raise ScienceError('Proposal bytes differ from the task precommit; no reshuffle')
    if orders.get('protocol_id') != RANDOM or len(orders.get('legal_configurations', [])) != 36:
        raise ScienceError('Exact precommitted 36-point domain required')
    for key in ('proposal_precommit_event', 'parent_readiness'):
        _ref(root, plan[key], mappings)
    event = _load(root,plan['proposal_precommit_event'],mappings)
    if event.get('event') != 'proposal_precommitted' or event.get('proposal_sha256') != PROPOSAL_SHA256:
        raise ScienceError('A real source-bound proposal precommit event is required')
    rows = [validate_trial_evidence(root, x, context, path_mappings=mappings) for x in trials]
    pending = _complete_history(root,ctx,rows,mappings)
    if rows and _finite(event.get('observed_utc'),'proposal precommit time') >= min(
            x['native_identities'][0]['started_utc'] for x in rows):
        raise ScienceError('Proposals were not precommitted before first full SHA')
    _independent(rows)
    seeds = {}; consumed = 0; campaign_stop = None
    for seed in (11, 29, 47):
        sr = []
        while consumed < len(rows) and (rows[consumed].get('science_binding') or {}).get('seed') == seed:
            sr.append(rows[consumed]);consumed += 1
        if campaign_stop and sr:
            raise ScienceError('New seed started after a campaign stop')
        controls = []; randoms = []; confirm = None; failures = 0; reason = None
        for position, row in enumerate(sr):
            b = row['science_binding']; role = b['role']
            if position < 2:
                cfg = MMM if position == 0 else HHH
                if role != 'fresh_control' or b['index'] != position or row.get('configuration') != cfg or b['slot'] != ('MMM' if position==0 else 'HHH'):
                    raise ScienceError('Fresh seed controls must run MMM then HHH')
                controls.append(row)
                if row['classification'] not in ('valid_feasible', 'valid_infeasible') or (position == 0 and not row['eligible']):
                    reason = 'baseline_control_infeasible' if position == 0 and row['classification'] == 'valid_infeasible' else row['classification']
            elif role == 'random':
                if reason or confirm is not None:
                    raise ScienceError('Random trial follows stop/confirmation')
                index = len(randoms)
                if index >= 12 or b['index'] != index or b['slot'] != 'random_%02d'%index or row.get('configuration') != orders['full_orders'][str(seed)][index]:
                    raise ScienceError('Trial differs from exact frozen random prefix')
                randoms.append(row)
                if row['classification'] in ('valid_feasible', 'valid_infeasible'):
                    failures = 0
                elif row['classification'] == 'terminal_configuration_failure':
                    failures += 1
                    if failures >= 2: reason = 'consecutive_terminal_tool_failures_stop=2'
                else:
                    reason = row['classification']
            elif role == 'confirmation':
                if reason or confirm is not None:
                    raise ScienceError('Confirmation repeated or follows failed evidence')
                eligible = [x for x in controls+randoms if x['eligible']]
                if not eligible:
                    raise ScienceError('No actually measured eligible selection to confirm')
                best = min(eligible, key=_rank)
                if row.get('configuration') != best['configuration'] or b['index'] != 0 or b['slot'] != 'confirmation':
                    raise ScienceError('Confirmation is not the frozen observed best')
                confirm = row
                row['confirmed_from']={'run_id':best['run_id'],'role':best['science_binding']['role'],
                    'configuration':best['configuration'],'artifact_sha256':best['measurement']['artifacts']['netlist']['sha256']}
                if not row['eligible']:
                    reason = 'winner_unconfirmed'
                else:
                    areas = [best['measurement']['mapped_standard_cell_area'], row['measurement']['mapped_standard_cell_area']]
                    spread = (max(areas)-min(areas))/statistics.median(areas)
                    delta = abs(best['measurement']['worst_setup_slack_s']-row['measurement']['worst_setup_slack_s'])
                    if spread > .001 or delta > 5e-12: reason = 'winner_unconfirmed'
                    row['confirmation_comparison'] = {'area_spread_fraction': spread, 'slack_abs_delta_s': delta}
            else:
                raise ScienceError('Unexpected role/order in random protocol')
            if reason and position != len(sr)-1:
                raise ScienceError('Native launched after terminal stopping reason')
        valid_controls = [x for x in controls if x['eligible']]
        best_control = min(valid_controls, key=_rank) if valid_controls else None
        eligible = [x for x in controls+randoms if x['eligible']]
        best = min(eligible, key=_rank) if eligible else None
        confirmed = confirm if confirm and not reason and confirm['eligible'] else None
        improved = bool(confirmed and best_control and confirmed['science_binding']['role'] == 'confirmation'
            and best and best['science_binding']['role'] == 'random'
            and confirmed['measurement']['mapped_standard_cell_area'] < best_control['measurement']['mapped_standard_cell_area'])
        status = (('completed_improvement' if improved else 'completed_no_improvement') if randoms and len(controls) == 2 and confirmed else
                  'controls_only' if len(controls) == 2 and not randoms else 'incomplete')
        random_eligible = [x for x in randoms if x['eligible']]
        random_best = min(random_eligible,key=_rank) if random_eligible else None
        returned = confirmed
        returned_status = 'confirmed_selection' if confirmed else 'fallback_verified_control' if best_control else 'not_available'
        if best_control and (not confirmed or best_control['measurement']['mapped_standard_cell_area'] <= confirmed['measurement']['mapped_standard_cell_area']):
            returned = best_control; returned_status = 'fallback_verified_control'
        def gain(result, control):
            return ((control['measurement']['mapped_standard_cell_area']-result['measurement']['mapped_standard_cell_area'])/
                control['measurement']['mapped_standard_cell_area']) if result and control else None
        seeds[str(seed)] = {'status': status, 'stop_reason': reason, 'controls': controls, 'random_trials': randoms,
            'observed_best': best, 'confirmed_selection': confirmed, 'fallback_control': best_control,
            'random_only_best':random_best,'random_attempts': len(randoms), 'consecutive_terminal_failures': failures,
            'returned_artifact':returned,'returned_status':returned_status,
            'raw_random_only_gain_vs_best_control':gain(random_best,best_control),
            'confirmed_selection_gain_vs_best_control':gain(confirmed,best_control),
            'confirmed_random_improvement':gain(confirmed,best_control) if improved else 0.0}
        if reason or (sr and not confirmed): campaign_stop = reason or 'seed_confirmation_incomplete'
    if consumed != len(rows):
        raise ScienceError('Seed order differs from 11/29/47')
    pool = [(v['confirmed_selection'], int(s)) for s,v in seeds.items() if v['confirmed_selection']]
    selected = min(pool, key=lambda pair: (*_rank(pair[0]), pair[1]))[0] if pool else None
    complete = not pending and all(v['status'].startswith('completed_') for v in seeds.values())
    selected_seed = next((v for v in seeds.values() if v['confirmed_selection'] is selected),None)
    returned = selected_seed['returned_artifact'] if selected_seed else min(
        [v['fallback_control'] for v in seeds.values() if v['fallback_control']],key=_rank,default=None)
    return {'random_campaign_status': 'complete' if complete else 'partial' if rows else 'not_run',
            'seeds': seeds, 'confirmed_selection': selected,'returned_artifact':returned,
            'stop_reason': campaign_stop,'pending_parent_admissions':pending,'trials': rows}


def next_random_action_from_state(state, orders, *, seed, phase_role,
                                  seeds=(11, 29, 47), random_cap=12):
    """Pure frozen-prefix choice after the caller validates actual evidence.

    ``orders=None`` leaves only a random action's configuration unresolved. The
    legacy caller uses this to retain its original lazy proposal-file read.
    This function neither validates receipts nor grants execution permission.
    """
    if seed not in seeds or phase_role not in ('search', 'confirmation'):
        raise ScienceError('Exact seed and search/confirmation owner required')
    if type(random_cap) is not int or not 0 < random_cap <= 12:
        raise ScienceError('Frozen random proposal cap must be in 1..12')
    for previous in seeds[:seeds.index(seed)]:
        if state['seeds'][str(previous)]['confirmed_selection'] is None:
            raise ScienceError('Previous seed confirmation is incomplete; no next-seed native')
    current = state['seeds'][str(seed)]
    if current['stop_reason']:
        return {'action': 'stop', 'reason': current['stop_reason']}
    if current['confirmed_selection'] is not None:
        return {'action': 'complete', 'reason': 'confirmation_complete'}
    if phase_role == 'confirmation':
        if len(current['controls']) != 2 or current['observed_best'] is None:
            return {'action': 'stop', 'reason': 'controls_incomplete'}
        return {'action': 'next', 'role': 'confirmation', 'slot': 'confirmation', 'index': 0,
                'seed': seed, 'configuration': current['observed_best']['configuration']}
    if len(current['controls']) < 2:
        index = len(current['controls'])
        return {'action': 'next', 'role': 'fresh_control', 'slot': 'MMM' if index == 0 else 'HHH',
                'index': index, 'seed': seed, 'configuration': MMM if index == 0 else HHH}
    index = len(current['random_trials'])
    if index >= random_cap:
        return {'action': 'complete', 'reason': 'random_trial_cap'}
    configuration = None if orders is None else orders['full_orders'][str(seed)][index]
    return {'action': 'next', 'role': 'random', 'slot': 'random_%02d' % index, 'index': index,
            'seed': seed, 'configuration': configuration}


def next_random_action(root, context, plan, trials, *, seed, phase_role, path_mappings=None):
    """Unique real execution choice; no RNG/cache and no native side effect."""
    if seed not in (11, 29, 47) or phase_role not in ('search', 'confirmation'):
        raise ScienceError('Exact seed and search/confirmation owner required')
    state = validate_random_history(root, context, plan, trials, path_mappings=path_mappings)
    action = next_random_action_from_state(state, None, seed=seed, phase_role=phase_role)
    if action.get('action') != 'next' or action.get('role') != 'random':
        return action
    _, _, _, _, _, _, mappings = _context(root, context, path_mappings)
    locked = _load(root, plan, mappings)
    orders = _load(root, locked['proposal_lock'], mappings)
    action['configuration'] = orders['full_orders'][str(seed)][action['index']]
    return action
