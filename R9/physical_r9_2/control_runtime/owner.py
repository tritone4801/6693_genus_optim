"""One nonrestartable six-hour physical owner, following actual main quiescence."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import time
from . import config as cfg
from genus_random.closure_budget import ClosureBudget, phase_specs
from genus_random.ledger import FileLock, atomic_json


def load(path):
    return json.loads(Path(path).read_bytes())


def project_path(value):
    text = str(value)
    if text.startswith('/mnt/d/') and os.name == 'nt':
        text = 'D:/' + text[7:]
    if sys.platform == 'linux' and len(text) > 2 and text[1:3] in (':/', ':\\'):
        text = '/mnt/' + text[0].lower() + '/' + text[3:].replace('\\', '/')
    path = Path(text)
    path = (path if path.is_absolute() else cfg.PROJECT_ROOT/path).resolve(strict=True)
    if not path.is_relative_to(cfg.PROJECT_ROOT):
        raise ValueError('Physical authority must remain inside the R9 project')
    return path


def reference(path):
    path = project_path(path)
    raw = path.read_bytes()
    return {'path':path.relative_to(cfg.PROJECT_ROOT).as_posix(), 'bytes':len(raw),
            'sha256':hashlib.sha256(raw).hexdigest()}


def read_reference(ref):
    path = project_path(ref['path'])
    current = reference(path)
    if current['bytes'] != ref.get('bytes') or current['sha256'] != ref.get('sha256'):
        raise ValueError('Bound physical input changed: ' + str(ref['path']))
    return path.read_bytes()


def verify_handoff(path, contract):
    handoff = load(path)
    if (handoff.get('schema') != 'r9_physical_quiescent_handoff_v1'
        or handoff.get('main_quiescent') is not True
        or not isinstance(handoff.get('handoff_token'), str) or not handoff['handoff_token'].strip()):
        raise ValueError('Explicit main-quiescent handoff and token required')
    bound = {name:json.loads(read_reference(handoff[name])) for name in ('main_contract','owner_return')}
    ledger = [json.loads(line) for line in read_reference(handoff['ledger']).decode().splitlines() if line.strip()]
    if read_reference(handoff['main_contract']) != read_reference(contract['main_contract']):
        raise ValueError('Physical and handoff main contracts differ')
    terminal = bound['owner_return']
    if (terminal.get('status') not in {'closed','budget_exhausted'}
        or not isinstance(terminal.get('ended_utc'), (int,float))
        or terminal['ended_utc'] < terminal.get('started_utc', float('inf'))
        or any(p.get('status') == 'active' for p in terminal.get('phases', {}).values())):
        raise ValueError('Actual terminal main keeper return required')
    admitted = {e['operation_id'] for e in ledger if e.get('event') in {'native_admitted','mutation_admitted'}}
    resolved = {e['operation_id'] for e in ledger if e.get('event') in {'native_terminal','mutation_terminal'} and e.get('terminal') is True}
    if admitted - resolved:
        raise ValueError('Main operation remains unresolved; physical handoff denied')
    phases = {e['phase_id'] for e in ledger if e.get('event') == 'phase_started'}
    closed = {e['phase_id'] for e in ledger if e.get('event') == 'phase_finished'}
    if not phases or phases != closed:
        raise ValueError('Main budget ledger still has an open phase')
    verify_r9_2_main_boundary(handoff,bound,ledger,contract)
    return handoff


def main_paths():
    project=cfg.PROJECT_ROOT
    return {'contract':project/'control/frozen/r9_2_epoch1/contract.json',
            'owner':project/'control/owner_r9_2_epoch1',
            'results':project/'results/r9_2_epoch1',
            'control':project/'control/r9_2_epoch1'}

def verify_managed_roots(path):
    """Keep every actual main/historical root in the new resource scan."""
    inherited=main_paths()['owner']/'managed_roots.json'
    old=load(inherited);roots=load(path)
    for value in (old,roots):
        if (not isinstance(value,list) or not value or len(value)!=len(set(value))
            or any(not isinstance(x,str) or not x.startswith('/') or '..' in x.split('/') for x in value)):
            raise ValueError('Complete canonical managed-root lists required')
    required=set(old)|{cfg.NATIVE_ROOT,str(PurePosixPath(cfg.SHARED_LOCK).parent)}
    if not required.issubset(roots):
        raise ValueError('Managed roots omit actual main/historical workspaces')
    return reference(inherited)

def managed_roots_binding(budget):
    ref=verify_managed_roots(budget.root/'managed_roots.json')
    return {'schema':'r9_2_physical_managed_roots_v1','main_reference':ref,
        'main_source_utf8':read_reference(ref).decode('utf-8'),
        'prepared_reference':reference(budget.root/'managed_roots.json'),
        'prepared_source_utf8':(budget.root/'managed_roots.json').read_bytes().decode('utf-8')}


def verify_r9_2_main_boundary(handoff,bound,ledger,physical_contract):
    """Require actual current main termination, not an old status/close marker."""
    from genus_random.closure_budget import validate_budget_records
    expected=main_paths();main=bound['main_contract'];terminal=bound['owner_return']
    if not {'main_owner','exec_returns'}.issubset(handoff):
        raise ValueError('Actual finalized R9.2 main owner and exec-session return references required')
    if os.environ.get('R9_EXECUTION_PROFILE')!='r9_2':
        raise ValueError('Explicit R9_EXECUTION_PROFILE=r9_2 is required for physical handoff')
    if (project_path(handoff['main_contract']['path'])!=expected['contract']
        or project_path(handoff['owner_return']['path'])!=expected['owner']/'keeper_return.json'):
        raise ValueError('R9.2 handoff cannot substitute another main contract/owner')
    if (main.get('execution_profile')!='r9_2' or main.get('owner_id')!='R9_2_EPOCH1'
        or main.get('epoch_id')!='r9_2_epoch1' or main.get('synthetic') is not False):
        raise ValueError('Exact nonsynthetic R9.2 main identities required')
    binding=load(expected['owner']/'binding.json')
    if binding.get('protocol_id')!='SHA256_ASAP7_R9_2_EPOCH1_20261029':
        raise ValueError('R9.2 main protocol differs')
    if read_reference(binding['contract'])!=read_reference(handoff['main_contract']):
        raise ValueError('Main owner binding contract differs')
    for name in ('execution_policy','user_authorization'):read_reference(binding[name])
    raw=(expected['owner']/'envelope.json').read_bytes();envelope=json.loads(raw)
    digest=hashlib.sha256(raw).hexdigest()
    ref=main['inputs']['budget'];budget_path=(cfg.PROJECT_ROOT.parent/ref['path']).resolve()
    if (budget_path!=cfg.PROJECT_ROOT/'config/r9_2_budget.json' or budget_path.read_bytes()!=raw
        or digest!=ref['sha256'] or len(raw)!=ref['bytes']
        or envelope.get('protocol_id')!=binding['protocol_id'] or 'recovery_clock' in envelope
        or terminal.get('envelope_sha256')!=digest):
        raise ValueError('Exact independent R9.2 main budget binding differs')
    actual_ledger=(expected['owner']/'ledger.jsonl').read_bytes()
    publication=expected['owner']/'publication_ledger.jsonl'
    if publication.exists():actual_ledger+=publication.read_bytes()
    if read_reference(handoff['ledger'])!=actual_ledger:
        raise ValueError('Handoff omits or changes actual main budget ledger')
    phases=validate_budget_records(envelope,ledger,envelope_sha256=digest)
    canonical=lambda value:json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
    if (canonical(phases)!=canonical(terminal.get('phases'))
        or any(p.get('status')=='active' for p in phases.values())):
        raise ValueError('Main terminal phase/cost projection differs from actual ledger')
    main_owner=json.loads(read_reference(handoff['main_owner']))
    if project_path(handoff['main_owner']['path']) not in {
        expected['results']/'completion_owner.json',expected['results']/'partial_owner.json'}:
        raise ValueError('Actual normalized R9.2 main owner required')
    if (main_owner.get('status')!='closed' or main_owner.get('cost_final') is not True
        or main_owner.get('unresolved_rejections') != []
        or main_owner.get('owner_id')!=main['owner_id'] or main_owner.get('epoch_id')!=main['epoch_id']
        or main_owner.get('campaign_id')!=main['campaign_id']
        or main_owner.get('started_at')!=terminal.get('started_utc')
        or main_owner.get('ended_at')!=terminal.get('ended_utc')
        or abs(main_owner.get('complete_wall_s',-1)-(terminal['ended_utc']-terminal['started_utc']))>1e-6):
        raise ValueError('Main costs or normalized terminal owner remain unresolved')
    for marker in (expected['control']/'pending_operation.json',):
        if marker.exists():raise ValueError('Current R9.2 operation is still pending')
    active=cfg.PROJECT_ROOT/'runs/remote_control/active.json'
    if active.exists() and load(active).get('terminal') is not True:
        raise ValueError('Main SDK operation has no terminal return')
    admitted={e.get('bindings',{}).get('operation_id') for e in ledger if e.get('event')=='native_admitted'}
    receipts=[load(p) for p in (expected['results']/'trials').glob('*.json')]
    if {r.get('native',{}).get('operation_id') for r in receipts}!=admitted:
        raise ValueError('Main native attempts are missing their finalized receipts')
    if any(r.get('native',{}).get('terminal') is not True or r.get('timing',{}).get('cost_final') is not True
           or r.get('synthetic') is not False for r in receipts):
        raise ValueError('Main attempt costs/termination are not final')
    returns=json.loads(read_reference(handoff['exec_returns']))
    if (returns.get('schema')!='r9_2_main_exec_returns_v1' or returns.get('owner_id')!=main['owner_id']
        or returns.get('epoch_id')!=main['epoch_id'] or returns.get('protocol_id')!=binding['protocol_id']):
        raise ValueError('Actual R9.2 main exec-session return receipt required')
    handles=load(cfg.MAIN_EXEC_HANDLES)
    if (handles.get('schema')!='r9_2_main_exec_handles_v1' or handles.get('owner_id')!=main['owner_id']
        or handles.get('epoch_id')!=main['epoch_id'] or handles.get('protocol_id')!=binding['protocol_id']):
        raise ValueError('Exact current main exec-handle data differs')
    for name in ('keeper','controller'):
        item=returns.get(name,{})
        if (item.get('terminal') is not True or type(item.get('exec_session_id')) is not int
            or type(handles.get(name,{}).get('exec_session_id')) is not int
            or item.get('exec_session_id') != handles[name]['exec_session_id']
            or type(item.get('exit_code')) is not int):
            raise ValueError('Main '+name+' exec-session has not actually returned')
    if any(a.get('role')=='confirmed_winner' for a in physical_contract.get('attempts',[])):
        if any(returns[n]['exit_code']!=0 for n in ('keeper','controller')):
            raise ValueError('Qualified comparison requires both successful main exec returns')
        completion=json.loads(read_reference(handoff['completion']))
        if (project_path(handoff['completion']['path'])!=expected['results']/'completion.json'
            or completion.get('winner_confirmed') is not True
            or completion.get('status') not in {'complete_target_met','complete_below_target'}
            or completion.get('all_costs_final') is not True):
            raise ValueError('Physical comparison requires actual published confirmed R9.2 winner')
        from main_binding import confirmed_winner
        selected=confirmed_winner(expected['contract'],expected['control']/'selections',
            expected['results']/'trials',expected['results']/'lifecycle.jsonl',
            expected['results']/'completion_owner.json',expected['control']/'trials')
        if selected['receipt']['candidate']!=completion.get('winner',{}).get('candidate'):
            raise ValueError('Published R9.2 winner differs from bound lock and accepted receipt')


def verify_contract(value):
    if (value.get('schema') != 'r9_physical_contract_v1' or value.get('native_started') is not False
        or value.get('synthetic') is not False or value.get('protocol_id') != cfg.PROTOCOL):
        raise ValueError('Exact pre-native physical contract required')
    for key in ('baseline_bundle','baseline_main_receipt','main_contract','main_baseline_lock'):
        read_reference(value[key])
    if not isinstance(value.get('producer_sources'), list) or not value['producer_sources']:
        raise ValueError('Physical producer sources must be frozen')
    for ref in value['producer_sources']:
        read_reference(ref)
    if not value.get('golden_manifest'):
        raise ValueError('Independently bound original golden required')
    golden=value['golden_manifest']
    directory=project_path(golden['provenance_directory'])
    for item in golden['files']:
        path=directory/item['name']
        if path.parent!=directory:raise ValueError('Golden source name escaped directory')
        read_reference(dict(item,path=str(path)))
    return value


def prepare(contract, handoff, *, managed_roots=None, prestart_facts=None):
    if cfg.OWNER.exists():
        raise ValueError('Physical owner already prepared; never replace/reset it')
    value = verify_contract(load(contract))
    verify_handoff(handoff, value)
    raw = cfg.envelope_bytes()
    phase_specs(json.loads(raw))
    roots = project_path(managed_roots or cfg.MANAGED_ROOTS)
    facts = project_path(prestart_facts or cfg.PRESTART_FACTS)
    # These are planning identities. Setup must still observe fresh facts.
    inherited_roots=verify_managed_roots(roots)
    if load(facts).get('canonical_root') != cfg.NATIVE_ROOT:
        raise ValueError('Prestart observation belongs to another workspace')
    binding = {'schema':'r9_physical_owner_binding_v1','protocol_id':cfg.PROTOCOL,
        'created_utc':time.time(), 'execution_policy':reference(cfg.BUDGET_FILE),
        'resource_policy':reference(cfg.RESOURCE_POLICY), 'contract':reference(contract),
        'handoff':reference(handoff), 'native_clock_started':False,
        'managed_roots':reference(roots),'main_managed_roots':inherited_roots,'prestart_facts':reference(facts),
        'main_owner_reopened':False}
    (cfg.OWNER/'taskpack/config').mkdir(parents=True)
    (cfg.OWNER/'envelope.json').write_bytes(raw)
    (cfg.OWNER/'taskpack/config/recovery_budget.json').write_bytes(raw)
    shutil.copyfile(cfg.RESOURCE_POLICY,cfg.OWNER/'taskpack/config/resource_policy.json')
    shutil.copyfile(roots,cfg.OWNER/'managed_roots.json')
    shutil.copyfile(facts,cfg.OWNER/'prestart_facts.json')
    atomic_json(cfg.OWNER/'binding.json',binding)
    return {'prepared':True,'owner_started':False,'owner':str(cfg.OWNER)}


def verify_binding(budget):
    if budget.envelope_path.read_bytes() != cfg.envelope_bytes():
        raise ValueError('Physical owner budget changed')
    binding = load(budget.binding_path)
    for key in ('execution_policy','resource_policy','contract','handoff','managed_roots','main_managed_roots','prestart_facts'):
        read_reference(binding[key])
    if verify_managed_roots(budget.root/'managed_roots.json') != binding['main_managed_roots']:
        raise ValueError('Actual main managed-root authority changed')
    for key in ('managed_roots','prestart_facts'):
        if (budget.root/(key+'.json')).read_bytes()!=read_reference(binding[key]):
            raise ValueError('Prepared physical identity copy changed: '+key)
    contract = verify_contract(json.loads(read_reference(binding['contract'])))
    verify_handoff(project_path(binding['handoff']['path']),contract)
    return binding


def process_identity():
    if sys.platform != 'linux':
        raise ValueError('Physical execution requires established WSL boot-scoped control')
    stat = Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()
    return {'pid':os.getpid(),'birth':stat[19],
            'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}


def make_keeper_identity(budget, now, mono, process):
    cap = budget.envelope['total_wall_cap_s']
    if cap != 21600 or budget.envelope['owner_final_reserve_s'] != 600:
        raise ValueError('Independent physical 6h/600s bounds changed')
    return {'schema':'r9_physical_keeper_identity_v1',**process,
        'started_utc':now,'started_monotonic':mono,'deadline_utc':now+cap,
        'deadline_monotonic':mono+cap,'envelope_sha256':budget.envelope_sha256}


def owner_window(budget):
    identity = load(budget.root/'keeper_identity.json')
    process = process_identity()
    if identity['boot_id'] != process['boot_id']:
        raise ValueError('Physical owner boot changed; reconcile, never restart')
    keeper_stat=Path('/proc')/str(identity['pid'])/'stat'
    if not keeper_stat.is_file():raise ValueError('Original physical keeper disappeared; reconcile')
    keeper_fields=keeper_stat.read_text().rsplit(')',1)[1].split()
    if keeper_fields[0]=='Z' or keeper_fields[19]!=str(identity['birth']):
        raise ValueError('Original physical keeper process identity changed; reconcile')
    if (identity['envelope_sha256'] != budget.envelope_sha256
        or identity['deadline_utc'] != identity['started_utc']+21600
        or identity['deadline_monotonic'] != identity['started_monotonic']+21600):
        raise ValueError('Physical owner absolute clock binding changed')
    now, mono = time.time(), time.monotonic()
    if now < identity['started_utc'] or mono < identity['started_monotonic']:
        raise ValueError('Physical owner clock moved backwards')
    return {'identity':identity,'remaining_s':max(0,min(identity['deadline_utc']-now,
        identity['deadline_monotonic']-mono)), 'execution_deadline_utc':identity['deadline_utc']-600,
        'execution_deadline_monotonic':identity['deadline_monotonic']-600}


def keeper():
    process = process_identity()
    budget = ClosureBudget(cfg.OWNER)
    verify_binding(budget)
    with FileLock(cfg.OWNER/'.keeper.lock'):
        if budget.events() or (cfg.OWNER/'keeper_identity.json').exists():
            raise ValueError('Physical owner already started; clock may not restart')
        identity = make_keeper_identity(budget,time.time(),time.monotonic(),process)
        atomic_json(cfg.OWNER/'keeper_identity.json',identity)
        budget.start('setup',prestart_observed_utc=identity['started_utc'])
    print(json.dumps({'owner_started':True,'identity':identity}),flush=True)
    while True:
        phases = budget.phases()
        active = [(p,s) for p,s in phases.items() if s['status']=='active']
        window = owner_window(budget)
        expired = window['remaining_s'] <= 0
        if active:
            phase,state = active[0]
            expired = expired or time.time() >= state['original_deadline_utc'] or time.monotonic() >= state['original_deadline_monotonic']
        if expired:
            if active:
                budget.finish(phase,'budget_exhausted',{'keeper_deadline_observed':True})
            atomic_json(cfg.OWNER/'keeper_return.json',{**identity,'ended_utc':time.time(),
                'ended_monotonic':time.monotonic(),'status':'budget_exhausted','phases':budget.phases()})
            return
        if (cfg.OWNER/'close_keeper.json').exists():
            if active:
                raise ValueError('Cannot close physical owner with an active phase')
            atomic_json(cfg.OWNER/'keeper_return.json',{**identity,'ended_utc':time.time(),
                'ended_monotonic':time.monotonic(),'status':'closed','phases':phases})
            return
        time.sleep(.25)


def record_terminal(budget,event,phase='P'):
    """Settle one existing handle after closure without reopening any clock.

    The original phase terminal remains unchanged, including its then-unknown
    costs. A later actual observation is a separate append-only ledger event.
    """
    if event.get('event') not in {'native_terminal','mutation_terminal'}:
        raise ValueError('Only terminal observation may use reconciliation helper')
    rows=budget.events();admitted=[e for e in rows if e.get('event') in {'native_admitted','mutation_admitted'}
        and e.get('operation_id')==event.get('operation_id') and e.get('phase_id')==phase]
    if len(admitted)!=1:raise ValueError('Exact original admission required for reconciliation')
    state=budget.phases().get(phase)
    if not state:raise ValueError('Original owner phase absent')
    if state['status']=='active':return budget.record(phase,event)
    if event.get('terminal') is not True:raise ValueError('Closed owner accepts only actual terminal reconciliation')
    end=next(e for e in reversed(rows) if e.get('event')=='phase_finished' and e.get('phase_id')==phase)
    end_hash=hashlib.sha256(json.dumps(end,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return budget.record(phase,dict(event,late_reconciliation={
        'original_phase_finished_sha256':end_hash,'no_new_launch':True}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','keeper','status','start','finish','close'])
    for name in ('contract','handoff','managed_roots','prestart_facts'):
        parser.add_argument('--'+name.replace('_','-'),type=Path)
    parser.add_argument('--phase');parser.add_argument('--status')
    args=parser.parse_args()
    if args.action=='prepare':
        if not args.contract or not args.handoff:parser.error('prepare needs --contract and --handoff')
        result=prepare(args.contract,args.handoff,managed_roots=args.managed_roots,prestart_facts=args.prestart_facts)
    elif args.action=='keeper':return keeper()
    else:
        budget=ClosureBudget(cfg.OWNER);verify_binding(budget)
        if args.action=='status':result={'phases':budget.phases(),'window':owner_window(budget)}
        elif args.action=='start':
            if owner_window(budget)['remaining_s']<=1860:raise ValueError('Physical execution and reserves no longer fit')
            result=budget.start(args.phase)
        elif args.action=='finish':result=budget.finish(args.phase,args.status)
        else:
            if any(s['status']=='active' for s in budget.phases().values()):raise ValueError('Active physical phase remains')
            atomic_json(cfg.OWNER/'close_keeper.json',{'requested_utc':time.time()});result={'close_requested':True}
    print(json.dumps(result))


if __name__=='__main__':main()
