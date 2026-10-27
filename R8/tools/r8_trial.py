"""Real R8 full SHA trials with fresh owners and the immutable R7 model.

No owner creation, phase opening, bootstrap, native retry or PDK transfer.
The caller supplies an active registered v3 owner and an admitted R8 workspace.
Existing R7 worker and raw report consumers are reused with explicit R8 paths.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import types

ROOT=Path(__file__).resolve().parents[1]
R7=ROOT.parent/'SHA256_ASAP7_UNBLOCK_20261026_R7'
DEFAULT_PREPARATION=ROOT/'control/trial_preparation/preparation.json'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tools')]
import r7_fixed_recovery as proven
from genus_random import remote
from genus_random.closure_budget import ClosureBudget,validate_budget_records
from genus_random.ledger import FileLock,Ledger,atomic_json,canonical_json,digest
from genus_random.native_admission import validate_context

EFFORTS=('syn_generic_effort','syn_map_effort','syn_opt_effort')
CODE=('tools/r8_trial.py','tools/r8_trial_model.py','tools/r7_fixed_recovery.py','tools/r7_fixed_worker.py',
      'flow/synthesize.tcl','flow/prove_sha_state_mapping.do','src/genus_random/metrics.py',
      'src/genus_random/technology.py','src/genus_random/preservation_merge.py')
MODEL_RECEIPT='model_candidate/qualification_r7.json'


def load(path):return json.loads(Path(path).read_bytes())


def reference(path):
    path=Path(path).resolve();raw=path.read_bytes()
    for authority,base in (('R8',ROOT),('R7',R7)):
        if path.is_relative_to(base):
            return {'authority':authority,'path':path.relative_to(base).as_posix(),
                    'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    raise ValueError('Trial source must belong to R8 or its explicit immutable R7 dependency')


def read_reference(ref):
    if ref.get('authority') not in ('R8','R7'):raise ValueError('Explicit source authority required')
    base=ROOT if ref['authority']=='R8' else R7
    path=(base/ref['path']).resolve()
    if not path.is_relative_to(base) or reference(path)!=ref:raise ValueError('Bound trial source changed: '+ref['path'])
    return path.read_bytes()


def configuration(value):
    if isinstance(value,str):
        choices={'MMM':('medium',)*3,'HHH':('high',)*3,'HME':('high','medium','extreme')}
        if value not in choices:raise ValueError('Unknown named fixed configuration')
        value=dict(zip(EFFORTS,choices[value]))
    if not isinstance(value,dict) or set(value)!=set(EFFORTS):raise ValueError('Exactly three effort settings required')
    for key in EFFORTS:
        allowed={'low','medium','high','extreme'} if key=='syn_opt_effort' else {'low','medium','high'}
        if value[key] not in allowed:raise ValueError('Unsupported actual effort setting: '+key)
    return {key:value[key] for key in EFFORTS}


def model_qualification(deadline=None):
    # The original evaluator has absolute imports and edits its sys.path. Keep
    # the entire frozen R7 package in a separate -I process so R8 never changes.
    remaining=60 if deadline is None else min(60,deadline-time.time())
    if remaining<=0:raise ValueError('No remaining time for frozen model replay')
    argv=[sys.executable,'-I','-B',str(ROOT/'tools/r8_trial_model.py'),'--root',str(R7)]
    if deadline is not None:argv+=['--deadline',str(deadline)]
    reply=subprocess.run(argv,text=True,capture_output=True,check=False,timeout=remaining+2)
    if reply.returncode:raise ValueError('Frozen R7 qualification replay failed: '+reply.stderr[-2000:])
    return json.loads(reply.stdout)


def prepare_trial_inputs(output_path=DEFAULT_PREPARATION):
    old=load(R7/'control/fixed_recovery/preparation.json')
    # The copied, successful producers/parsers are exact dependencies. R8 may
    # register its new owner runtime separately, without changing these readers.
    for relative in (name for name in CODE if not name.startswith('tools/r8_')):
        if (ROOT/relative).read_bytes()!=(R7/relative).read_bytes():
            raise ValueError('Successful scientific producer/parser changed: '+relative)
    parent,functional=proven.verify_functional()
    selected_path=R7/'model_candidate/input_binding_r7/selected_inputs.json'
    selected=load(selected_path);qualified=model_qualification()
    selected_ref=reference(selected_path)
    if {k:selected_ref[k] for k in ('path','sha256','bytes')}!=qualified['selected_manifest']:
        raise ValueError('Selected manifest does not match the actual R7 qualification')
    value={'schema':'r8_actual_trial_preparation_v1','scientific_model_authority':'immutable R7 raw qualification',
        'model_receipt':reference(R7/MODEL_RECEIPT),'selected_manifest':selected_ref,
        'baseline':reference(R7/'model_candidate/predeclared_plan/sources/baseline_contract.json'),
        'prior_preparation':reference(R7/'control/fixed_recovery/preparation.json'),
        'model_validator':reference(R7/'src/genus_random/model_validation.py'),
        'code':[reference(ROOT/p) for p in CODE],
        'rtl':[reference(ROOT/'vendor/tutorial_genus/sources'/n) for n in proven.RTL_ORDER],
        'tools':old['tools'],'tool_snapshot':reference(R7/'control/fixed_preparation/tool_snapshot.json'),
        'functional_receipts':functional,'frozen_policy':parent['resolved_contract']['technology']['actual_dont_use_policy']['values'],
        'gzip_derivations':old['gzip_derivations'],'period_s':1e-9,'nominal_output_load_F':proven.NOMINAL_LOAD,
        'effective_output_load_F':2.573e-15,'stage_caps':{'complete':3000,'synthesis':1800,'proof':900,'cleanup':60},
        'model_id':qualified['model_id'],'technology_input_sha256':selected['technology_input_sha256'],
        'model_setup_sha256':selected['model_setup_sha256'],'area_unit':'library_area','local_PDK_copy':False,
        'scope':'New R8 continuation; does not reopen the closed R7 owner or claim original C closure.'}
    destination=Path(output_path).resolve()
    if not destination.is_relative_to(ROOT):raise ValueError('Preparation output must belong to R8')
    if destination.exists() and load(destination)!=value:raise ValueError('Existing R8 preparation is immutable')
    atomic_json(destination,value)
    return value


def qualify(preparation,deadline=None):
    for ref in preparation['code']+preparation['rtl']+[preparation[k] for k in
            ('model_receipt','selected_manifest','baseline','prior_preparation','model_validator','tool_snapshot')]:
        read_reference(ref)
    proven.verify_functional()
    result=model_qualification(deadline)
    selected=json.loads(read_reference(preparation['selected_manifest']))
    if not result.get('qualified') or result.get('physical_status')!='qualified_revised':raise ValueError('R7 model no longer qualifies')
    if {k:preparation['selected_manifest'][k] for k in ('path','sha256','bytes')}!=result['selected_manifest']:
        raise ValueError('Qualified selected manifest changed')
    if any(result[k]!=preparation[k] for k in ('model_id','technology_input_sha256','model_setup_sha256')):
        raise ValueError('Prepared actual scientific model identity changed')
    return result,selected


def consumers(native_root,*,local_root=ROOT,reader=read_reference):
    """Reuse the proven R7 function bodies with explicit workspace authorities.

    Only filesystem roots/reference resolution differ. No parser or verdict is
    replaced, and no global mutation affects another trial or the R7 module.
    """
    scope=dict(proven.__dict__,ROOT=local_root,NATIVE_ROOT=native_root,read_reference=reader)
    for name in ('normalized_native','validate_observation','replay_synthesis','replay_proof'):
        source=getattr(proven,name)
        function=types.FunctionType(source.__code__,scope,name,source.__defaults__,source.__closure__)
        function.__kwdefaults__=source.__kwdefaults__;scope[name]=function
    return {name:scope[name] for name in ('validate_observation','replay_synthesis','replay_proof')}


def payload(preparation,selected,run_id,config,kind,native_root,synthesis=None,trial_metadata=None):
    # The successful generator is reused unchanged. Configuration is supplied
    # explicitly by the caller; its former slot-name lookup is the sole hook.
    scope=dict(proven.__dict__,ROOT=ROOT,NATIVE_ROOT=native_root,configuration=lambda _:configuration(config))
    source=proven.payload
    function=types.FunctionType(source.__code__,scope,'payload',source.__defaults__)
    operation,files,environment,job=function(preparation,selected,run_id,kind,synthesis)
    if trial_metadata is not None:
        job['trial_metadata']=copy.deepcopy(trial_metadata)
        files['job.json']=canonical_json(job)
    return operation,files,environment,job


def make_plan(preparation,qualification,selected,run_id,config,role,seed,index,budget,phase_id,operation_class,context,preparation_path,method=None):
    phase=budget.active(phase_id);rule=budget.operation_policy(phase_id,operation_class)
    if budget.spec(phase_id)['role'] not in {'fixed_validation','search','confirmation'}:
        raise ValueError('Full trial requires an actual full-trial owner phase')
    cap=min(3000,rule['wall_cap_s'],budget.envelope['native_trial']['complete_child_cap_s'])
    reserve=budget.reserve_s(phase_id);remaining=budget.remaining(phase_id);now=budget.clock()
    child=min(now+cap,phase['original_deadline_utc']-reserve,now+remaining-reserve)-1
    inputs={'technology':selected['inputs'],'loading_script':selected['loading_script'],'layer_map':selected['layer_map'],
        'rtl':preparation['rtl'],'tools':preparation['tools'],'producer':preparation['code'],
        'baseline':preparation['baseline'],'functional_receipts':preparation['functional_receipts'],
        'R7_qualification':preparation['model_receipt']}
    plan={'schema':'r8_real_trial_plan_v1','reproduction_id':run_id,'configuration':configuration(config),
        'role':role,'method':method,'seed':seed,'index':index,'operation_class':operation_class,'requested_complete_cap_s':cap,
        'preparation':reference(preparation_path),'qualification':preparation['model_receipt'],
        'owner_phase_id':phase_id,'owner_phase_start':phase['started_utc'],'owner_envelope_sha256':budget.envelope_sha256,
        'model_id':qualification['model_id'],'experiment_id':context['experiment_id'],
        'input_set_sha256':digest(inputs),'input_bindings':inputs,'child_deadline_utc':child,
        'execution_deadline_utc':child-60,'native_root':context['canonical_root']}
    plan['plan_sha256']=digest(plan)
    return plan


def candidate_record(budget,plan):
    """Pure prospective validation against current records; never appends."""
    phase_id=plan['owner_phase_id'];phase=budget.active(phase_id)
    reserve=budget.reserve_s(phase_id);effective=min(plan['requested_complete_cap_s'],budget.remaining(phase_id)-reserve)
    now,mono=budget.clock(),budget.monotonic()
    row={'event':'native_admitted','kind':plan['operation_class'],'operation_id':plan['reproduction_id'],
        'stage_cap_s':plan['requested_complete_cap_s'],'original_phase_deadline_utc':phase['original_deadline_utc'],
        'owner_phase_started_utc':phase['started_utc'],'role':budget.spec(phase_id)['role'],
        'effective_deadline_utc':min(now+effective,phase['original_deadline_utc']-reserve),
        'effective_deadline_monotonic':min(mono+effective,phase['original_deadline_monotonic']-reserve),
        'launch_counts_even_if_observation_uncertain':True,'bindings':plan,'phase_id':phase_id,
        'observed_utc':now,'observed_monotonic':mono,'clock_domain':budget.domain,'envelope_sha256':budget.envelope_sha256}
    validate_budget_records(budget.envelope,budget.events()+[row],envelope_sha256=budget.envelope_sha256)
    return row


def normalized(result,source_path):
    measurement=result.get('measurement') or {};proof=result.get('preservation') or {}
    stages=[result[k] for k in ('synthesis_execution','proof_execution') if result.get(k)]
    pending=result.get('terminal') is not True
    def cost(key):
        if pending:return None
        values=[0 if s.get('started') is False else s.get(key) for s in stages]
        return sum(values) if all(v is not None for v in values) else None
    value=dict(result,source_result=str(source_path),area_unit='library_area',
        area_library_area=measurement.get('mapped_standard_cell_area'),worst_setup_slack_s=measurement.get('worst_setup_slack_s'),
        ppa_feasible=measurement.get('ppa_feasible'),native_wall_s=cost('elapsed_s'),native_cpu_s=cost('cpu_seconds'),
        complete_wall_s=result.get('elapsed_seconds'),elapsed_s=result.get('elapsed_seconds'),
        proof_status=result.get('preservation_status'),lec_qualified=proof.get('qualified',False))
    value['area']=value['area_library_area'];value['slack_s']=value['worst_setup_slack_s']
    return value


def run_trial(*,run_id,configuration,role,owner_root,phase_id,operation_class,context_path,
              seed=None,index=None,method=None,preparation_path=None):
    if sys.platform!='linux':raise ValueError('Actual native trials require the WSL owner clock')
    if not re.fullmatch(r'r8_[A-Za-z0-9_.-]{1,85}',run_id):raise ValueError('Unique R8 operation prefix required')
    if not isinstance(role,str) or not role or any(c.isspace() for c in role):raise ValueError('Explicit single-token role required')
    if any(v is not None and (type(v) is not int or v<0) for v in (seed,index)):raise ValueError('Seed/index must be nonnegative integers')
    if method is None:
        phase_method=re.fullmatch(r'R8_(random|bo|cost_aware)_(?:search|confirm)',phase_id)
        method='fixed' if operation_class=='fixed_sha_trial' else phase_method[1] if phase_method else None
    if not isinstance(method,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',method):raise ValueError('Explicit trial method metadata required')
    config=globals()['configuration'](configuration)
    owner=Path(owner_root).resolve()
    if not owner.is_relative_to(ROOT) or owner.is_relative_to(R7):raise ValueError('A fresh R8 owner is mandatory')
    context=load(context_path);native_root=context['canonical_root']
    if (native_root.endswith('/SHA256_ASAP7_MODEL_R7') or 'R8' not in Path(native_root).name
            or context.get('host')!='cadpc12.ee.columbia.edu' or context.get('user')!='sh4801' or context.get('uid')!=35234):
        raise ValueError('An explicit fresh R8 workspace on the fixed cadpc12 authority is required')
    preparation_path=Path(preparation_path or DEFAULT_PREPARATION).resolve()
    preparation=load(preparation_path)
    if preparation.get('schema')!='r8_actual_trial_preparation_v1':raise ValueError('R8 trial preparation is required')
    qualification,selected=qualify(preparation)
    consume=consumers(native_root)
    metadata={'run_id':run_id,'method':method,'role':role,'seed':seed,'index':index,'configuration':config}
    result_path=ROOT/'results/trials'/(run_id+'.json')
    if result_path.exists():
        saved=load(result_path)
        if any(saved.get(k)!=v for k,v in {'run_id':run_id,'configuration':config,'role':role,'method':method,'seed':seed,'index':index,
                'owner_root':str(owner),'owner_phase':phase_id,'operation_class':operation_class}.items()):
            raise ValueError('Existing immutable trial identity differs')
        if saved.get('terminal') is not True:return normalized(saved,result_path)
        if saved.get('evidence_status')=='valid' and saved.get('preservation_status')=='pass':
            _,_,_,job=payload(preparation,selected,run_id,config,'synthesis',native_root,trial_metadata=metadata)
            measured=consume['replay_synthesis'](saved['synthesis_execution'],job,preparation)
            _,_,_,job=payload(preparation,selected,run_id,config,'proof',native_root,saved['synthesis_execution'],metadata)
            proved=consume['replay_proof'](saved['proof_execution'],job)
            if measured['ppa_feasible']!=saved['measurement']['ppa_feasible'] or not proved.get('qualified'):
                raise ValueError('Saved trial no longer passes its actual raw report replay')
        return normalized(saved,result_path)
    budget=ClosureBudget(owner);phase=budget.active(phase_id)
    run_dir=ROOT/'control/trials'/run_id;run_dir.mkdir(parents=True,exist_ok=True)
    with FileLock(ROOT/'control/trials/.claim.lock'):
        if any(r.get('event')=='native_admitted' and r.get('operation_id')==run_id for r in budget.events()):
            raise ValueError('Trial already consumed; retain/reconcile the original operation, never retry')
        plan=make_plan(preparation,qualification,selected,run_id,config,role,seed,index,budget,phase_id,operation_class,context,preparation_path,method)
        candidate_record(budget,plan)
        guard=budget.admit_native(phase_id,operation_class,run_id,plan['requested_complete_cap_s'],bindings=plan)
        deadline=min(plan['execution_deadline_utc'],guard['effective_deadline_utc']-60)
        monotonic_deadline=min(guard['effective_deadline_monotonic']-60,budget.monotonic()+deadline-budget.clock())
        identity={'pid':os.getpid(),'birth':Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
                  'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
        claim={'reproduction_id':run_id,'plan_sha256':plan['plan_sha256'],'owner_phase_id':phase_id,
            'owner_phase_start':phase['started_utc'],'owner_envelope_sha256':budget.envelope_sha256,
            'worker_identity':identity,'status':'claimed','operation_class':operation_class}
        budget.record(phase_id,dict(claim,event='fixed_worker_claimed'))
        atomic_json(run_dir/'plan.json',plan)
    began=time.monotonic();ledger=Ledger(run_dir/'child_ledger.jsonl');stages=[]
    result={'schema':'r8_real_trial_result_v1','run_id':run_id,'configuration':config,'role':role,'method':method,'seed':seed,'index':index,
        'owner_root':str(owner),'owner_phase':phase_id,'operation_class':operation_class,'model_id':qualification['model_id'],
        'preparation':reference(preparation_path),'plan':reference(run_dir/'plan.json'),
        'terminal':True,'execution_status':'invalid','evidence_status':'invalid','preservation_status':'not_run',
        'eligible':False,'diagnostics':[],'started_utc':time.time()}
    def stage(kind,synthesis=None):
        budget.active(phase_id)
        if time.monotonic()>=monotonic_deadline or time.time()>=deadline:raise ValueError('Original complete-trial deadline expired')
        qualify(preparation,deadline)
        op,files,environment,job=payload(preparation,selected,run_id,config,kind,native_root,synthesis,metadata)
        cap=1800 if kind=='synthesis' else 900
        child={'event':'child_stage_admitted','operation_id':op,'kind':kind,'stage_cap_s':cap,
            'effective_deadline_utc':min(time.time()+cap,deadline),'parent_plan_sha256':plan['plan_sha256'],
            'parent_reproduction_id':run_id,'worker_identity':identity,'status':'admitted','nested_cost':True}
        if any(r.get('kind')==kind and r.get('event')=='child_stage_admitted' for r in ledger.events()):raise ValueError('Child stage already consumed')
        if kind=='proof' and not any(r.get('event')=='child_stage_terminal' and r.get('kind')=='synthesis' and r.get('terminal') is True for r in ledger.events()):
            raise ValueError('Proof requires confirmed terminal synthesis')
        ledger.append(child)
        ctx=copy.deepcopy(context);raw=budget.envelope_path.read_text()
        ctx.update(owner_phase_id=phase_id,owner_phase_start=phase['started_utc'],owner_role=budget.spec(phase_id)['role'],
            owner_envelope_sha256=budget.envelope_sha256,owner_deadline_utc=child['effective_deadline_utc'],owner_status='active',
            owner_checked_utc=time.time(),owner_protocol_id=budget.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
            owner_budget_policy_sha256=budget.envelope_sha256,parent_claim=claim,parent_operation_class=operation_class,
            child_admission=child,operation_class=kind,model_id=qualification['model_id'])
        decoded_bytes=sum(row['decoded']['bytes'] for row in preparation['gzip_derivations'])
        ctx['prediction']={'bytes':max(ctx['prediction']['bytes'],1073741824),
            'inodes':max(ctx['prediction']['inodes'],2000),
            'basis':'At least 1GiB/2000 inodes for the active full trial, including decoded Liberty, netlists and reports.'}
        ctx['retained_growth']={'bytes':max(ctx['retained_growth']['bytes'],46*(decoded_bytes+50*1024*1024)+1073741824),
            'inodes':max(ctx['retained_growth']['inodes'],50000),
            'basis':'Maximum 46 R8 full trials: each retains exact decoded Liberty bytes plus 50MiB reports/netlists, with 1GiB/50000-inode control margin; existing managed roots are sampled separately.'}
        validate_context(ctx)
        runner=remote.RemoteRunner(ROOT,admission_context=ctx,poll_s=3,observe_timeout_s=None)
        execution=runner.run(op,[remote.NATIVE_PYTHON,'-B','{run_dir}/worker.py','{run_dir}'],files,environment,
            child['effective_deadline_utc']+60,cap,synthesis_launch=kind=='synthesis')
        stages.append(execution)
        ledger.append({'event':'child_stage_terminal','operation_id':op,'kind':kind,'terminal':execution.get('terminal') is True,
                      'execution_status':execution['execution_status'],'nested_cost':True})
        if execution.get('terminal') is not True:
            result['synthesis_execution' if kind=='synthesis' else 'proof_execution']=execution
            raise remote.RemoteObservationPending(dict(execution,reason='Native stage returned without confirmed terminal ownership; reconcile original operation, never retry'))
        return execution,job
    try:
        synthesis,synjob=stage('synthesis');result['synthesis_execution']=synthesis
        synpath=consume['validate_observation'](synthesis,synjob)
        if ((synpath/'native/native_complete.txt').read_text().strip()!='SHA_NATIVE_MEASUREMENT_COMPLETE'
                or not (synpath/'native/final.v').is_file()):raise ValueError('No completed final netlist')
        try:
            result['measurement']=consume['replay_synthesis'](synthesis,synjob,preparation);result['evidence_status']='valid'
        except (ValueError,OSError,KeyError) as error:result['diagnostics'].append(str(error))
        proof,proofjob=stage('proof',synthesis);result['proof_execution']=proof
        result['preservation']=consume['replay_proof'](proof,proofjob)
        result['preservation_status']=result['preservation']['preservation_status']
        result['eligible']=bool(result['evidence_status']=='valid' and result['measurement']['ppa_feasible'] and result['preservation'].get('qualified'))
        result['execution_status']='completed' if result['evidence_status']=='valid' and result['preservation_status']=='pass' else 'invalid'
    except remote.RemoteObservationPending as error:
        result.update(terminal=False,execution_status='observation_pending',observation_pending=error.receipt)
        result['diagnostics'].append(str(error))
    except (ValueError,OSError,KeyError) as error:result['diagnostics'].append(str(error))
    result.update(ended_utc=time.time(),elapsed_seconds=time.monotonic()-began)
    output=normalized(result,result_path);atomic_json(result_path,output)
    budget.record(phase_id,{'event':'native_terminal','operation_id':run_id,'terminal':result['terminal'],
        'execution_status':result['execution_status'],'native_started':any(r.get('started') for r in stages) if result['terminal'] else None,
        'native_executed':any(r.get('started') for r in stages) if result['terminal'] else None,
        'native_elapsed_s':output['native_wall_s'],'cpu_user_plus_system_s':output['native_cpu_s'],
        'cost_nested_in_phase':True,'receipt':str(result_path)})
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true');parser.add_argument('--preparation',type=Path,default=DEFAULT_PREPARATION)
    parser.add_argument('--run-id');parser.add_argument('--slot',choices=('MMM','HHH','HME'));parser.add_argument('--configuration',type=Path)
    parser.add_argument('--role');parser.add_argument('--method');parser.add_argument('--seed',type=int);parser.add_argument('--index',type=int)
    parser.add_argument('--owner',type=Path);parser.add_argument('--phase');parser.add_argument('--operation-class');parser.add_argument('--context',type=Path)
    args=parser.parse_args()
    if args.prepare:
        result=prepare_trial_inputs(args.preparation)
        print(json.dumps({'preparation':str(args.preparation),'model_id':result['model_id'],'native_EDA_launches':0}));return 0
    if any(x is None for x in (args.run_id,args.role,args.owner,args.phase,args.operation_class,args.context)) or (args.slot is None)==(args.configuration is None):
        parser.error('Supply run identity, role, owner, phase, operation class, context and exactly one slot/configuration file')
    result=run_trial(run_id=args.run_id,configuration=args.slot or load(args.configuration),role=args.role,method=args.method,seed=args.seed,index=args.index,
        owner_root=args.owner,phase_id=args.phase,operation_class=args.operation_class,context_path=args.context,preparation_path=args.preparation)
    print(json.dumps({k:result.get(k) for k in ('run_id','terminal','execution_status','evidence_status','preservation_status','ppa_feasible','eligible',
        'area_library_area','area_unit','worst_setup_slack_s','complete_wall_s','native_wall_s','native_cpu_s','source_result','diagnostics')}))
    return 3 if not result['terminal'] else 0 if result['execution_status']=='completed' else 2


if __name__=='__main__':raise SystemExit(main())
