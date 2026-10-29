"""Build a physical setup context from explicit fresh observations; never start an owner or SSH.

The facts file must be a real, bounded cadpc12 observation, not the test helper.
Its required fields are listed by ``--requirements``. Run after root has opened
the physical setup phase. The normal remote admission sampler still performs
the authoritative fresh check while holding the existing project lock.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import math
import sys
import time

from . import config as cfg
from .owner import (project_path, reference, read_reference, verify_binding,
                    owner_window, process_identity, verify_managed_roots, managed_roots_binding)
from genus_random.closure_budget import ClosureBudget
from genus_random.native_admission import AdmissionDenied, source_bindings, validate_context
ROOT=cfg.PROJECT_ROOT
NATIVE=cfg.PROTOCOL
NATIVE_ROOT=cfg.NATIVE_ROOT
PARENT=cfg.PARENT
SHARED_LOCK=cfg.SHARED_LOCK
FACT_FIELDS = ('host', 'user', 'uid', 'boot_id', 'canonical_root', 'mount_identity',
               'mount_namespace', 'quota_domain', 'managed_roots', 'shared_lock',
               'parent_identity', 'workspace_identity', 'workspace_exists')


def owner_binding(budget):
    verify_binding(budget)
    return reference(budget.binding_path), None


def _allocation(value, name):
    if (not isinstance(value, dict) or not value.get('basis')
            or any(type(value.get(k)) is not int or value[k] < 0 for k in ('bytes', 'inodes'))):
        raise AdmissionDenied(name + ' requires explicit bytes, inodes and basis')
    return value


def observe(managed_roots):
    """One read-only SSH call for actual context identities, never mkdir/touch."""
    from genus_random.remote import SSHTransport
    try:verify_managed_roots(managed_roots)
    except ValueError as exc:raise AdmissionDenied(str(exc)) from exc
    roots = json.loads(Path(managed_roots).read_bytes())
    if (not isinstance(roots, list) or NATIVE_ROOT not in roots
            or str(PurePosixPath(SHARED_LOCK).parent) not in roots
            or any(not isinstance(x, str) or not x.startswith('/') for x in roots)):
        raise AdmissionDenied('Explicit complete managed-root list including old and new roots required')
    sampler = (cfg.ROOT/'runtime/src/genus_random/resource_sampler.py').read_text(encoding='utf-8')
    observation = '''
import getpass,sys
parent,root,shared,roots=json.loads(sys.argv[1])
ctx={'resource_profile':'cadpc12_fixed_user','owner_protocol_id':'SHA256_ASAP7_R9_2_PHYSICAL_20261029',
     'host':socket.getfqdn(),'user':getpass.getuser(),'uid':os.getuid()}
def lock_identity(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode):raise ValueError('lock is not regular')
        return {'path':path,'dev':s.st_dev,'ino':s.st_ino,'uid':s.st_uid}
    finally:os.close(fd)
pfd,pid=open_directory(parent)
try:
    exists=os.path.lexists(root);wid=None;wlock=None;anchor=parent;afd=pfd
    if exists:
        afd,wid=open_directory(root);anchor=root;wlock=lock_identity(root+'/.expensive_job.lock')
    try:
        mount,ns,_=observe_mount(afd,anchor,deadline=time.monotonic()+20,context=ctx)
        fs=os.fstatvfs(afd)
        result=dict(ctx,schema='r7_resource_context_facts_v1',real_remote_observation=True,synthetic=False,
            observed_utc=time.time(),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            canonical_root=root,mount_identity=mount,mount_namespace=ns,quota_domain=mount['source'],
            managed_roots=roots,shared_lock=lock_identity(shared),parent_identity=pid,
            workspace_exists=exists,workspace_identity=wid,allowed_cpu_ids=sorted(os.sched_getaffinity(0)),
            parent_writable=os.access(parent,os.W_OK|os.X_OK),
            filesystem={'available_bytes':fs.f_bavail*fs.f_frsize,'available_inodes':fs.f_favail})
        if wlock:result['workspace_lock']=wlock
        print(json.dumps(result,sort_keys=True))
    finally:
        if afd!=pfd:os.close(afd)
finally:os.close(pfd)
'''
    # The SSH transport prepends its identity guard. Execute the sampler in a
    # module so its future import stays first and no __main__ hook can fire.
    source = ('import types\n'
              'm=types.ModuleType("r7_readonly_sampler")\n'
              'exec('+repr(sampler)+',m.__dict__)\n'
              'exec('+repr(observation)+',m.__dict__)\n')
    return json.loads(SSHTransport()._python(source, json.dumps([PARENT,NATIVE_ROOT,SHARED_LOCK,roots]), timeout=30))


def build(facts_path, allocation_path, owner, phase_id, kind):
    facts = json.loads(Path(facts_path).read_bytes())
    allocation = json.loads(Path(allocation_path).read_bytes())
    now = time.time()
    observed = facts.get('observed_utc')
    if (facts.get('schema') != 'r7_resource_context_facts_v1'
            or facts.get('real_remote_observation') is not True
            or facts.get('synthetic') is not False
            or isinstance(observed, bool) or not isinstance(observed, (int, float))
            or not math.isfinite(observed) or not 0 <= now-observed <= 60):
        raise AdmissionDenied('Explicit actual physical facts no older than 60 seconds required')
    if any(key not in facts for key in FACT_FIELDS):
        raise AdmissionDenied('Incomplete real resource facts')
    if (facts['host'] != 'cadpc12.ee.columbia.edu' or facts['user'] != 'sh4801'
            or facts['uid'] != 35234 or facts['canonical_root'] != NATIVE_ROOT
            or facts['shared_lock'].get('path') != SHARED_LOCK
            or facts['parent_identity'].get('uid') != 35234):
        raise AdmissionDenied('Fixed host, UID, intended leaf or existing NFS lock differs')
    if facts.get('allowed_cpu_ids') is None or not set(range(8)) <= set(facts['allowed_cpu_ids']):
        raise AdmissionDenied('Fresh CPU 0-7 availability required')
    allowed = {'setup': {'workspace_bootstrap', 'bounded_deployment'}}
    if kind not in allowed.get(phase_id, set()):
        raise AdmissionDenied('Unsupported physical setup phase/operation')
    if kind == 'workspace_bootstrap':
        if facts['workspace_exists'] is not False or facts['workspace_identity'] is not None:
            raise AdmissionDenied('Bootstrap requires observed absence of the exact new leaf')
    elif facts['workspace_exists'] is not True or not facts.get('workspace_lock'):
        raise AdmissionDenied('Deployment/probe requires actual existing leaf and lock identities')
    prediction = _allocation(allocation['prediction'], 'Prediction')
    retained = _allocation(allocation['retained_growth'], 'Retained growth')
    staging = _allocation(allocation['staging'], 'Staging')
    if staging.get('complete') is not True:
        raise AdmissionDenied('Outstanding staging must be measured; unknown is not zero')
    if any(prediction[k] < staging[k] for k in ('bytes', 'inodes')):
        raise AdmissionDenied('Prediction omits measured staging')
    if not all(isinstance(allocation.get(k), str) and allocation[k] for k in ('model_id', 'experiment_id')):
        raise AdmissionDenied('Explicit candidate model and experiment identities required')
    budget = ClosureBudget(owner)
    phase = budget.active(phase_id)
    parent_return, parent_cost = owner_binding(budget)
    if facts['managed_roots'] != json.loads((budget.root/'managed_roots.json').read_bytes()):
        raise AdmissionDenied('Fresh facts omit or change the complete bound managed-root list')
    policy_path = project_path(allocation['resource_policy_path'])
    policy_raw = policy_path.read_text(encoding='utf-8')
    envelope_raw = budget.envelope_path.read_bytes().decode('utf-8')
    addendum = json.loads(budget.binding_path.read_bytes())['handoff']
    window=owner_window(budget)
    ctx = {key: facts[key] for key in FACT_FIELDS
           if key not in ('parent_identity', 'workspace_exists')}
    ctx.update(schema='native_resource_admission_v3', resource_profile='cadpc12_fixed_user',
        policy=json.loads(policy_raw), policy_source_utf8=policy_raw,
        policy_sha256=hashlib.sha256(policy_raw.encode()).hexdigest(), **source_bindings(),
        owner_protocol_id=budget.envelope['protocol_id'], owner_envelope_sha256=budget.envelope_sha256,
        owner_budget_policy_source_utf8=envelope_raw,
        owner_budget_policy_sha256=budget.envelope_sha256, owner_status='active',
        owner_role=budget.spec(phase_id)['role'], owner_phase_id=phase_id,
        owner_phase_start=phase['started_utc'], owner_checked_utc=time.time(),
        owner_deadline_utc=min(phase['original_deadline_utc'], time.time()+budget.remaining(phase_id)-budget.reserve_s(phase_id)),
        physical_owner_clock=window['identity'],
        physical_managed_roots=managed_roots_binding(budget),
        operation_class=kind, tmp_root=NATIVE_ROOT+'/tmp', prediction=prediction,
        retained_growth=retained, model_id=allocation['model_id'], experiment_id=allocation['experiment_id'],
        owner_binding_reference=parent_return,
        preparation_sources={'facts': reference(facts_path), 'allocation': reference(allocation_path)},
        storage_risk_disposition={'source': addendum, 'working_copy_is_ephemeral': True,
            'persistence_through_experiment_proven': False,
            'terminal_outputs_require_local_return_and_readback': True,
            'loss_consumes_attempt_and_elapsed_no_automatic_retry': True},
        workspace_authority={'schema': 'workspace_authority_v3', 'host': facts['host'], 'uid': facts['uid'],
            'parent': PARENT, 'parent_identity': facts['parent_identity'], 'canonical_root': NATIVE_ROOT,
            'quota_domain': facts['quota_domain'],
            'source': dict(addendum, kind='user_project_authorization')})
    for key in ('workspace_lock', 'quota_applicability'):
        if key in facts:
            ctx[key] = facts[key]
    validate_context(ctx)
    return ctx


def refreshed_execution_context(context_path, budget, guard, run_id, op, plan_sha256):
    """Bind the already consumed complete trial to one actual worker process."""
    verify_binding(budget)
    phase = budget.active('P')
    window = owner_window(budget)
    if (guard.get('event') != 'native_admitted' or guard.get('phase_id') != 'P'
        or guard.get('kind') != 'physical_sha_trial' or guard.get('operation_id') != run_id
        or guard not in budget.events()):
        raise AdmissionDenied('A real consumed physical admission is required')
    plan = guard['bindings']
    if (plan.get('plan_sha256') != plan_sha256 or plan.get('reproduction_id') != run_id
        or not op.startswith(run_id+'_')):
        raise AdmissionDenied('Physical operation does not match its admitted plan')
    deadline = plan['execution_deadline_utc']
    if (plan['child_deadline_utc'] > guard['effective_deadline_utc']
        or deadline > plan['child_deadline_utc']-60
        or plan['child_deadline_utc'] > window['execution_deadline_utc']):
        raise AdmissionDenied('Physical child exceeds its original owner/reserve deadline')
    ctx = json.loads(Path(context_path).read_bytes())
    if ctx.get('managed_roots') != json.loads((budget.root/'managed_roots.json').read_bytes()):
        raise AdmissionDenied('Physical context omits bound main/historical managed roots')
    ctx['physical_managed_roots']=managed_roots_binding(budget)
    binding, _ = owner_binding(budget)
    if (ctx.get('canonical_root') != NATIVE_ROOT or ctx.get('owner_binding_reference') != binding
        or ctx.get('owner_envelope_sha256') != budget.envelope_sha256
        or not ctx.get('workspace_identity') or not ctx.get('workspace_lock')):
        raise AdmissionDenied('Physical setup context identity differs')
    identity = process_identity()
    raw = budget.envelope_path.read_text()
    ctx.update(source_bindings())
    ctx.update(owner_protocol_id=NATIVE,owner_envelope_sha256=budget.envelope_sha256,
        owner_budget_policy_source_utf8=raw,owner_budget_policy_sha256=budget.envelope_sha256,
        owner_phase_id='P',owner_phase_start=phase['started_utc'],owner_role='fixed_validation',
        owner_status='active',owner_checked_utc=time.time(),owner_deadline_utc=deadline,
        model_id=plan['model_id'],experiment_id=plan['experiment_id'],
        physical_owner_clock=window['identity'],operation_class='physical_trial')
    claim=dict(reproduction_id=run_id,plan_sha256=plan_sha256,owner_phase_id='P',
        owner_phase_start=phase['started_utc'],owner_envelope_sha256=budget.envelope_sha256,
        worker_identity=identity,status='claimed',operation_class='physical_sha_trial')
    old=[e for e in budget.events() if e.get('event')=='fixed_worker_claimed' and e.get('reproduction_id')==run_id]
    if old:
        raise AdmissionDenied('Physical worker was already claimed; reconcile its existing handle')
    ctx['parent_claim']=claim
    ctx['child_admission']=dict(operation_id=op,parent_plan_sha256=plan_sha256,
        parent_reproduction_id=run_id,worker_identity=identity,kind='physical_trial',status='admitted',
        stage_cap_s=guard['stage_cap_s'],effective_deadline_utc=deadline)
    validate_context(ctx)
    budget.record('P',dict(claim,event='fixed_worker_claimed'))
    return ctx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--requirements', action='store_true')
    parser.add_argument('--observe', action='store_true', help='Read actual identities through established SSH')
    parser.add_argument('--managed-roots', type=Path)
    for name in ('facts', 'allocation', 'owner', 'output'):
        parser.add_argument('--'+name, type=Path)
    parser.add_argument('--phase', choices=('setup',))
    parser.add_argument('--kind')
    args = parser.parse_args()
    if args.observe:
        if args.managed_roots is None or args.output is None:
            parser.error('--observe requires --managed-roots and new --output')
        result = observe(args.managed_roots)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write('\n')
        return
    if args.requirements:
        print(json.dumps({'facts_schema': 'r7_resource_context_facts_v1', 'facts_required': FACT_FIELDS,
            'facts_additional': ['observed_utc', 'real_remote_observation=true', 'synthetic=false',
                'allowed_cpu_ids', 'workspace_lock when root exists', 'quota_applicability if used'],
            'allocation_required': ['model_id', 'experiment_id', 'resource_policy_path',
                'prediction {bytes,inodes,basis}', 'retained_growth {bytes,inodes,basis}',
                'staging {bytes,inodes,basis,complete:true}'],
            'canonical_root': NATIVE_ROOT, 'shared_lock': SHARED_LOCK,
            'starts_owner': False, 'remote_calls': False}, indent=2))
        return
    if any(getattr(args, k) is None for k in ('facts', 'allocation', 'owner', 'output', 'phase', 'kind')):
        parser.error('Supply facts, allocation, existing owner, phase, kind and new output')
    context = build(args.facts, args.allocation, args.owner, args.phase, args.kind)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(context, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')


if __name__ == '__main__':
    main()
