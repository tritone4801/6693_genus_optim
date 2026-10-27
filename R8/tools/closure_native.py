"""v3 bounded bootstrap/deployment and model probe controller adapters."""
from pathlib import Path
import argparse, hashlib, json, sys, time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random import remote
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json, canonical_json
from genus_random.native_admission import AdmissionDenied, validate_context
REPAIR=ROOT/'repair/advance_20261025_r3'


def live_context(path,budget,phase_id):
    context=json.loads(Path(path).read_bytes());phase=budget.active(phase_id)
    if (context['owner_phase_id']!=phase_id or context['owner_phase_start']!=phase['started_utc']
            or context['owner_envelope_sha256']!=budget.envelope_sha256):
        raise AdmissionDenied('Context differs from active exact v3 owner')
    raw=budget.envelope_path.read_bytes().decode('utf-8')
    context.update(owner_protocol_id=budget.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=hashlib.sha256(raw.encode()).hexdigest(),owner_status='active',
        owner_role=budget.spec(phase_id)['role'],owner_checked_utc=time.time(),
        owner_deadline_utc=min(phase['original_deadline_utc'],time.time()+budget.remaining(phase_id)-budget.reserve_s(phase_id)))
    # Bootstrap's parent identity is validated after binding its manifest.
    if context.get('operation_class')!='workspace_bootstrap':validate_context(context)
    return context


def mutate(context_path,manifest_path,repair=REPAIR,*,bootstrap=False):
    repair=Path(repair);budget=ClosureBudget(repair)
    context=live_context(context_path,budget,'P2_resources')
    manifest=json.loads(Path(manifest_path).read_bytes())
    kind='workspace_bootstrap' if bootstrap else 'bounded_deployment';op=manifest['operation_id']
    guard=budget.admit_mutation('P2_resources',kind,op,120,
        bindings={'manifest_sha256':hashlib.sha256(Path(manifest_path).read_bytes()).hexdigest()})
    context['owner_deadline_utc']=min(context['owner_deadline_utc'],guard['effective_deadline_utc'])
    transport=remote.SSHTransport(context)
    try:
        if bootstrap:receipt=transport.bootstrap_workspace(manifest)
        else:
            contents={}
            for row in manifest['files']:
                source=(ROOT/row['source_path']).resolve()
                if not source.is_relative_to(ROOT):raise AdmissionDenied('Deployment source escaped current controller project')
                contents[row['path']]=source.read_bytes().decode('utf-8')
            receipt=transport.deploy_bundle(manifest,contents)
    except remote.RemoteObservationPending as error:receipt=error.receipt
    except AdmissionDenied as error:
        receipt=dict(error.receipt,error=str(error))
        receipt.setdefault('terminal',True);receipt.setdefault('status','denied');receipt.setdefault('remote_writes',0)
    destination=repair/'resources'/('bootstrap' if bootstrap else 'deployment')/op/'receipt.json'
    atomic_json(destination,receipt)
    budget.record('P2_resources',{'event':'mutation_terminal','operation_id':op,'terminal':receipt.get('terminal') is True,
        'remote_writes':receipt.get('remote_writes'),'native_executed':False,'native_EDA_launches':0,
        'status':receipt.get('status'),'receipt':str(destination.relative_to(repair))})
    return receipt


def setup(context_path,repair=REPAIR,manifest_path=None):
    if manifest_path is None:raise AdmissionDenied('Existing-root deployment requires a frozen manifest')
    return mutate(context_path,manifest_path,repair,bootstrap=False)


def bootstrap(context_path,manifest_path,repair=REPAIR):
    return mutate(context_path,manifest_path,repair,bootstrap=True)


def run(spec_path,repair=REPAIR):
    repair=Path(repair)
    spec=json.loads(Path(spec_path).read_text(encoding='utf-8'));budget=ClosureBudget(repair)
    if spec.get('phase')!='P3_model' or spec.get('kind') not in {'model_load_probe','model_tiny_probe'}:
        raise AdmissionDenied('Adapter permits only v3 P3 mapping probes')
    context=live_context(ROOT/spec['resource_context'],budget,'P3_model')
    kind=spec['kind'];op=spec['operation_id'];cap=spec['stage_cap_s']
    count,upper={'model_load_probe':(2,300),'model_tiny_probe':(1,600)}[kind]
    if cap>upper:raise AdmissionDenied('Mapping stage exceeds frozen cap')
    # The proposal remains a separate immutable scientific authority.
    proposal=spec['proposal'];proposal_path=ROOT/proposal['path']
    if hashlib.sha256(proposal_path.read_bytes()).hexdigest()!=proposal['sha256']:
        raise AdmissionDenied('Frozen supported candidate proposal changed')
    guard=budget.admit_native('P3_model',kind,op,cap,count,bindings={'proposal':proposal,'spec_sha256':hashlib.sha256(Path(spec_path).read_bytes()).hexdigest()})
    context.update(operation_id=op,operation_class=kind,
        owner_deadline_utc=min(context['owner_deadline_utc'],guard['effective_deadline_utc']))
    remote.NATIVE_ROOT=context['canonical_root']
    runner=remote.RemoteRunner(ROOT,admission_context=context,poll_s=3,observe_timeout_s=45)
    inputs={name:(ROOT/path).read_text(encoding='utf-8') for name,path in spec['input_files'].items()}
    try:
        receipt=runner.run(op,spec['argv'],inputs,dict(spec.get('environment',{})),
            context['owner_deadline_utc']+60,cap,synthesis_launch=kind=='model_tiny_probe')
    except remote.RemoteObservationPending as error:
        atomic_json(repair/'qualification/native_probes'/op/'observation_pending.json',error.receipt)
        budget.record('P3_model',{'event':'native_terminal','operation_id':op,'terminal':False,
            'native_executed':None,'native_started':None,'execution_status':'observation_pending',
            'native_elapsed_s':None,'cpu_user_plus_system_s':None,'cost_nested_in_phase':True,
            'receipt':str(Path('qualification/native_probes')/op/'observation_pending.json')})
        return 3
    atomic_json(repair/'qualification/native_probes'/op/'execution.json',receipt)
    budget.record('P3_model',{'event':'native_terminal','operation_id':op,'terminal':receipt.get('terminal') is True,
        'native_executed':receipt.get('started'),'native_started':receipt.get('started'),'execution_status':receipt['execution_status'],
        'native_elapsed_s':0 if receipt.get('started') is False else receipt.get('elapsed_s'),
        'cpu_user_plus_system_s':0 if receipt.get('started') is False else receipt.get('cpu_seconds'),
        'cost_nested_in_phase':True,'receipt':str(Path('runs/remote_control')/op/'execution.json')})
    return 0 if receipt['execution_status']=='completed' else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--setup',action='store_true');parser.add_argument('--bootstrap',action='store_true')
    parser.add_argument('--context',type=Path);parser.add_argument('--manifest',type=Path);parser.add_argument('--spec',type=Path)
    parser.add_argument('--repair',type=Path,default=REPAIR);args=parser.parse_args()
    if args.setup or args.bootstrap:
        if args.context is None or args.manifest is None or args.setup and args.bootstrap:parser.error('Choose bootstrap/setup with --context and --manifest')
        receipt=mutate(args.context,args.manifest,args.repair,bootstrap=args.bootstrap);print(json.dumps(receipt))
        raise SystemExit(0 if receipt.get('status')=='complete' else 2)
    elif args.spec:raise SystemExit(run(args.spec,args.repair))
    else:parser.error('Choose --setup, --bootstrap or --spec')
