"""One-shot physical workspace setup; callers explicitly launch after freeze."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from . import config as cfg
from .context import build, observe, owner_binding
from .owner import load, project_path, reference, read_reference, verify_binding, owner_window, record_terminal
from .stage_package import write_new
from genus_random import remote
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json,FileLock
from genus_random.native_admission import AdmissionDenied,validate_context


def live_context(path,budget):
    verify_binding(budget)
    ctx=load(path);phase=budget.active('setup');binding,_=owner_binding(budget)
    if (ctx.get('owner_phase_id')!='setup' or ctx.get('owner_phase_start')!=phase['started_utc']
        or ctx.get('owner_envelope_sha256')!=budget.envelope_sha256
        or ctx.get('owner_binding_reference')!=binding or ctx.get('canonical_root')!=cfg.NATIVE_ROOT):
        raise AdmissionDenied('Setup context differs from exact independent physical owner')
    window=owner_window(budget)
    ctx.update(owner_checked_utc=time.time(),physical_owner_clock=window['identity'],
        owner_deadline_utc=min(phase['original_deadline_utc'],time.time()+budget.remaining('setup'),window['identity']['deadline_utc']))
    validate_context(ctx)
    return ctx


def mutate(context_path,manifest_path,owner=None,*,bootstrap=False):
    budget=ClosureBudget(owner or cfg.OWNER);ctx=live_context(context_path,budget)
    manifest=load(manifest_path);kind='workspace_bootstrap' if bootstrap else 'bounded_deployment'
    if ctx['operation_class']!=kind:raise AdmissionDenied('Different physical mutation class')
    op=manifest['operation_id']
    prior=[e for e in budget.events() if e.get('event')=='mutation_admitted' and e.get('operation_id')==op]
    if prior:raise ValueError('Physical mutation already consumed; reconcile exact existing handle')
    ensure_unconsumed(budget,manifest,kind)
    guard=budget.admit_mutation('setup',kind,op,120,
        bindings={'manifest':reference(manifest_path),'owner_binding':ctx['owner_binding_reference']})
    ctx['owner_deadline_utc']=min(ctx['owner_deadline_utc'],guard['effective_deadline_utc'])
    transport=remote.SSHTransport(ctx)
    try:
        if bootstrap:receipt=transport.bootstrap_workspace(manifest)
        else:
            contents={}
            for row in manifest['files']:
                raw=project_path(row['source_path']).read_bytes()
                if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:
                    raise AdmissionDenied('Physical deployment source bytes changed')
                contents[row['path']]=raw.decode('utf-8')
            receipt=transport.deploy_bundle(manifest,contents)
    except remote.RemoteObservationPending as error:receipt=error.receipt
    except AdmissionDenied as error:
        receipt=dict(error.receipt or {},error=str(error))
        receipt['controller_source_receipt']=dict(receipt)
        receipt.setdefault('terminal',True);receipt.setdefault('status','denied')
        if receipt['status'] in {'complete','completed'}:receipt['status']='denied'
        receipt.setdefault('remote_writes',0)
        receipt.setdefault('schema','r9_2_setup_admission_denial_v1')
        receipt.setdefault('operation_id',op);receipt.setdefault('canonical_root',manifest['canonical_root'])
        receipt.setdefault('bundle_sha256',manifest['bundle_sha256'])
    destination=budget.root/'resources'/kind/op/'receipt.json';atomic_json(destination,receipt)
    if receipt.get('terminal') is True:assert_receipt_binding(receipt,manifest)
    budget.record('setup',{'event':'mutation_terminal','operation_id':op,
        'terminal':receipt.get('terminal') is True,'status':receipt.get('status'),
        'remote_writes':receipt.get('remote_writes'),'native_executed':False,'native_EDA_launches':0,
        'receipt':str(destination.relative_to(budget.root)),'receipt_reference':reference(destination)})
    return receipt


STAGES={'bootstrap':('workspace_bootstrap','bootstrap_manifest.json'),
        'deploy':('bounded_deployment','deployment_manifest.json')}


def ensure_unconsumed(budget,manifest,kind):
    """Reject orphan/conflicting evidence before any fresh observation/admission."""
    op=manifest['operation_id'];control,active=remote.workspace_mutation_control_paths(op,kind)
    receipts=budget.root/'resources'/kind/op
    if control.exists() or control.is_symlink() or receipts.exists() or receipts.is_symlink():
        raise ValueError('SDK intent/receipt exists without an original matching admission; no new apply')
    if active.is_symlink():
        raise ValueError('Conflicting SDK active symlink; no fresh observation/admission/apply')
    if active.exists():
        value=load(active)
        if value.get('operation_id')==op or value.get('terminal') is not True or value.get('status')=='partial_failure':
            raise ValueError('Conflicting SDK mutation record; no fresh observation/admission/apply')


def assert_receipt_binding(value,manifest):
    op=manifest['operation_id']
    if value.get('operation_id')!=op:raise ValueError('Mutation receipt operation identity differs')
    proof=value
    while isinstance(proof.get('original_receipt'),dict):proof=proof['original_receipt']
    if (proof.get('operation_id')!=op or proof.get('canonical_root')!=manifest['canonical_root']
        or proof.get('bundle_sha256')!=manifest['bundle_sha256']):
        raise ValueError('Mutation receipt root/bundle identity differs')


def terminal_receipt(budget,event,manifest):
    if not event.get('receipt_reference'):raise ValueError('Terminal mutation lacks an exact receipt binding')
    read_reference(event['receipt_reference'])
    path=budget.root/event['receipt']
    if reference(path)!=event['receipt_reference']:raise ValueError('Terminal mutation receipt path differs')
    value=load(path)
    if value.get('terminal') is not True or value.get('status')!=event.get('status'):
        raise ValueError('Saved mutation receipt differs from terminal ledger')
    assert_receipt_binding(value,manifest)
    return value


def reconcile(action):
    """Read the saved SDK request only, then append an actual observation."""
    kind,name=STAGES[action];budget=ClosureBudget(cfg.OWNER);verify_binding(budget)
    with FileLock(cfg.OWNER/'.setup.lock'):
        manifest_path=cfg.OWNER/name;manifest=load(manifest_path);op=manifest['operation_id']
        guards=[e for e in budget.events() if e.get('event')=='mutation_admitted' and e.get('operation_id')==op]
        if len(guards)!=1 or guards[0].get('phase_id')!='setup' or guards[0].get('kind')!=kind:
            raise ValueError('One original setup mutation admission is required')
        guard=guards[0]
        if reference(manifest_path)!=guard['bindings']['manifest']:
            raise ValueError('Original admitted setup manifest changed')
        read_reference(guard['bindings']['manifest'])
        terminal=[e for e in budget.events() if e.get('event')=='mutation_terminal'
            and e.get('operation_id')==op and e.get('terminal') is True]
        if terminal:
            value=terminal_receipt(budget,terminal[-1],manifest)
            return dict(value,already_settled=True,read_only_reconciliation=True,reconciliation_remote_writes=0)
        ctx=load(cfg.OWNER/(action+'_context.json'))
        if (ctx.get('owner_binding_reference')!=guard['bindings']['owner_binding']
            or ctx.get('owner_binding_reference')!=reference(budget.binding_path)
            or ctx.get('owner_envelope_sha256')!=budget.envelope_sha256
            or ctx.get('owner_phase_id')!='setup'
            or ctx.get('owner_phase_start')!=guard['owner_phase_started_utc']):
            raise ValueError('Original setup context/admission identity differs')
        transport=remote.SSHTransport(ctx)
        result=transport.reconcile_workspace(op,kind,manifest=manifest,
            admission_deadline_utc=guard['effective_deadline_utc'])
        if result.get('operation_id')!=op or type(result.get('terminal')) is not bool:
            raise ValueError('Exact original mutation observation required')
        if result['terminal']:assert_receipt_binding(result,manifest)
        directory=budget.root/'resources'/kind/op;directory.mkdir(parents=True,exist_ok=True)
        index=1
        while (directory/('reconciliation_%04d.json'%index)).exists():index+=1
        destination=directory/('reconciliation_%04d.json'%index)
        write_new(destination,result)
        event={'event':'mutation_terminal','operation_id':op,'terminal':result['terminal'],
            'status':result.get('status'),'remote_writes':result.get('original_receipt',{}).get('remote_writes'),
            'reconciliation_remote_writes':0,'native_executed':False,'native_EDA_launches':0,
            'read_only_reconciliation':True,'receipt':str(destination.relative_to(budget.root)),
            'receipt_reference':reference(destination)}
        phase=budget.phases()['setup']
        if result['terminal']:record_terminal(budget,event,phase='setup')
        elif phase['status']=='active':budget.record('setup',event)
        return dict(result,setup_phase_status=budget.phases()['setup']['status'])


def _setup(managed_roots=None,*,resume=False):
    budget=ClosureBudget(cfg.OWNER);verify_binding(budget);budget.active('setup')
    names=('bootstrap_facts','bootstrap_context','deploy_facts','deploy_context')
    if not resume and any((cfg.OWNER/(name+'.json')).exists() for name in names):
        raise ValueError('Partial physical setup exists; reconcile without a new mutation')
    if resume and not any(e.get('event')=='mutation_admitted' and e.get('kind')=='workspace_bootstrap' for e in budget.events()):
        raise ValueError('Resume requires the original consumed bootstrap, not a fresh setup')
    if owner_window(budget)['remaining_s']<=0 or budget.remaining('setup')<=0:
        raise ValueError('Original setup/owner deadline expired; only read-only reconciliation is allowed')
    for action,kind in [('bootstrap','workspace_bootstrap'),('deploy','bounded_deployment')]:
        manifest=load(cfg.OWNER/STAGES[action][1]);op=manifest['operation_id']
        admitted=[e for e in budget.events() if e.get('event')=='mutation_admitted' and e.get('operation_id')==op]
        if admitted:
            if (len(admitted)!=1 or admitted[0].get('kind')!=kind
                or admitted[0]['bindings']['manifest']!=reference(cfg.OWNER/STAGES[action][1])):
                raise ValueError('Original setup mutation admission/manifest differs')
            terminal=[e for e in budget.events() if e.get('event')=='mutation_terminal'
                and e.get('operation_id')==op and e.get('terminal') is True]
            if not terminal:
                raise remote.RemoteObservationPending({'operation_id':op,'terminal':False,
                    'reason':'Use --reconcile '+action+' for the original consumed mutation; no apply repeated'})
            result=terminal_receipt(budget,terminal[-1],manifest)
            if result.get('status') in {'complete','completed'}:continue
            phase=budget.finish('setup','blocked',{'mutation':action,'receipt':result})
            return {'status':'blocked','mutation':action,'receipt':result,'phase':phase}
        if resume and action=='bootstrap':raise ValueError('Bootstrap cannot be applied by resume')
        ensure_unconsumed(budget,manifest,kind)
        if any((cfg.OWNER/(action+'_'+suffix+'.json')).exists() for suffix in ('facts','context')):
            raise ValueError('Pre-admission partial inputs exist; no safe automatic apply is available')
        facts=observe(managed_roots or cfg.OWNER/'managed_roots.json')
        fact_path=cfg.OWNER/(action+'_facts.json');write_new(fact_path,facts)
        context=build(fact_path,cfg.OWNER/'allocation.json',cfg.OWNER,'setup',kind)
        context_path=cfg.OWNER/(action+'_context.json');write_new(context_path,context)
        result=mutate(context_path,cfg.OWNER/('bootstrap_manifest.json' if action=='bootstrap' else 'deployment_manifest.json'),bootstrap=action=='bootstrap')
        if result.get('terminal') is not True:
            raise remote.RemoteObservationPending(dict(result,reason=result.get('reason','Physical setup outcome remains unresolved; attach the same handle')))
        if result.get('status') not in {'complete','completed'}:
            budget.finish('setup','blocked',{'mutation':action,'receipt':result})
            return {'status':'blocked','mutation':action,'receipt':result}
    terminal=budget.finish('setup','complete',{'physical_workspace_ready':True,'native_EDA_launches':0})
    return {'status':'complete','context':str(cfg.OWNER/'deploy_context.json'),'phase':terminal}


def setup(managed_roots=None):
    if not (cfg.OWNER/'binding.json').is_file():raise ValueError('An existing prepared physical owner is required')
    with FileLock(cfg.OWNER/'.setup.lock'):return _setup(managed_roots)


def resume_setup(managed_roots=None):
    """Skip settled operations; only first unconsumed deploy may apply."""
    if not (cfg.OWNER/'binding.json').is_file():raise ValueError('An existing prepared physical owner is required')
    with FileLock(cfg.OWNER/'.setup.lock'):return _setup(managed_roots,resume=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--managed-roots',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--reconcile',choices=tuple(STAGES),help='Observe the saved original mutation only; never apply')
    mode.add_argument('--resume-setup',action='store_true',help='Skip terminal original operations; first deploy only in original active setup')
    args=parser.parse_args()
    try:
        value=(reconcile(args.reconcile) if args.reconcile else resume_setup(args.managed_roots)
               if args.resume_setup else setup(args.managed_roots))
    except remote.RemoteObservationPending as error:value=error.receipt
    print(json.dumps(value))
    return 0 if value.get('status') in {'complete','completed'} and value.get('terminal') is not False else 2


if __name__=='__main__':raise SystemExit(main())
