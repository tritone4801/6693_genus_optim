"""Execute or reconcile one predeclared physical attempt; never retry it."""
from pathlib import Path
import json
import sys
import time
from identity import digest,file_ref
from payload import make_payload,consume

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'runtime/src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json,FileLock,Ledger
from genus_random.remote import RemoteRunner,RemoteObservationPending

def load(p):return json.loads(Path(p).read_bytes())

def resolve_pending(run_id,operation_id):
    pending=ROOT/'control/pending_operation.json'
    if pending.exists():
        if load(pending)['operation_id']!=operation_id:raise ValueError('Another physical operation is pending')
        destination=ROOT/'control'/('reconciled_'+run_id+'.json')
        if destination.exists():raise ValueError('Pending identity already reconciled')
        pending.rename(destination)

def run(bundle,environment,contract_path,context_path,run_id):
    if sys.platform!='linux':raise ValueError('Use existing WSL control plane')
    from control_runtime.config import OWNER,NATIVE_ROOT
    from control_runtime.owner import owner_window,verify_binding,record_terminal
    from control_runtime.context import refreshed_execution_context
    contract=load(contract_path);budget=ClosureBudget(OWNER);binding=verify_binding(budget)
    if file_ref(contract_path)['sha256']!=binding['contract']['sha256']:raise ValueError('Physical contract differs')
    window=owner_window(budget);phase=budget.active('P')
    cap=min(7200,budget.remaining('P')-budget.reserve_s('P'),window['remaining_s']-600)
    if cap<=1260:raise ValueError('No finite physical execution+cleanup allowance')
    started=time.time();mono=time.monotonic()
    deadline=min(started+cap-60,window['execution_deadline_utc']-60,phase['original_deadline_utc']-60)
    op=run_id+'_physical';files,env,job=make_payload(bundle,load(environment),contract,op,NATIVE_ROOT,deadline)
    directory=ROOT/'control/trials'/run_id;ledger=Ledger(ROOT/'results/lifecycle.jsonl')
    def event(state,**extra):ledger.append(dict(run_id=run_id,operation_id=op,state=state,at=time.time(),**extra))
    with FileLock(ROOT/'control/.execute.lock'):
        if directory.exists() or any(r.get('operation_id')==op for r in ledger.events()):raise ValueError('Consumed attempt: reconcile exact handle, never retry')
        directory.mkdir(parents=True)
        atomic_json(directory/'job.json',job)
        event('planned',role=job['plan']['role'])
        plan={'run_id':run_id,'reproduction_id':run_id,'operation_id':op,'job_sha256':digest(job),
            'contract':file_ref(contract_path),'requested_cap_s':cap,'owner_phase_id':'P',
            'owner_phase_start':phase['started_utc'],'owner_envelope_sha256':budget.envelope_sha256,
            'model_id':'ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1','experiment_id':contract['campaign_id'],
            'input_set_sha256':digest(job['input_bindings']),'execution_deadline_utc':deadline,
            'child_deadline_utc':deadline+60,'full_started_at':started,'full_started_monotonic':mono}
        plan['plan_sha256']=digest(plan);atomic_json(directory/'plan.json',plan)
    guard=None;execution=None
    try:
        guard=budget.admit_native('P','physical_sha_trial',run_id,cap,bindings=plan);event('admitted')
        ctx=refreshed_execution_context(context_path,budget,guard,run_id,op,plan['plan_sha256'])
        # Peak includes opaque databases, decoded libraries and raw report export.
        ctx['prediction']={'bytes':4*2**30,'inodes':12000,'basis':'Bound four-GiB physical peak including databases, libraries and reports'}
        ctx['retained_growth']={'bytes':12*2**30,'inodes':36000,'basis':'Maximum three retained four-GiB physical attempts, no deletion'}
        atomic_json(directory/'context.json',ctx)
        env.update(TMPDIR=ctx['tmp_root'],TMP=ctx['tmp_root'],TEMP=ctx['tmp_root'])
        spec={'operation_id':op,'argv':['/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python','-B','{run_dir}/worker.py','{run_dir}'],
            'files':files,'environment':env,'phase_deadline':deadline+60,'stage_cap_s':cap}
        atomic_json(directory/'resume_spec.json',spec)
        atomic_json(ROOT/'control/pending_operation.json',{'run_id':run_id,'operation_id':op,'terminal':False,
            'reason':'one-shot admitted operation must reach terminal ledger before another attempt'})
        runner=RemoteRunner(ROOT,admission_context=ctx,poll_s=3,observe_timeout_s=None)
        execution=runner.run(op,spec['argv'],files,env,deadline+60,cap,synthesis_launch=False)
        return settle(directory,execution,budget,started,mono,event)
    except BaseException as error:
        if isinstance(error,RemoteObservationPending):execution=error.receipt
        launch=(ROOT/'runs/remote_control'/op/'launch_intent.json').exists()
        pending=isinstance(error,RemoteObservationPending) or (execution is None and launch) or (execution is not None and execution.get('terminal') is not True)
        failure={'schema':'r9_physical_attempt_failure_v1','run_id':run_id,'operation_id':op,'role':job['plan']['role'],
            'main':job['plan']['main'],'synthetic':False,
            'terminal':not pending,'cost_final':not pending,'qualified':False,'pending':pending,
            'error':str(error),'execution':execution,'complete_wall_s':time.monotonic()-mono,'automatic_retry':False}
        failure['native_wall_s']=execution.get('elapsed_seconds') if execution else None if launch else 0
        failure['native_cpu_s']=execution.get('cpu_seconds') if execution else None if launch else 0
        atomic_json(directory/'failure.json',failure)
        if pending:atomic_json(ROOT/'control/pending_operation.json',failure)
        else:
            atomic_json(ROOT/'results/trials'/(run_id+'.json'),failure);event('terminal',qualified=False,cost_final=True)
        if guard and (not pending or budget.phases()['P']['status']=='active'):
            record_terminal(budget,{'event':'native_terminal','operation_id':run_id,'terminal':not pending,
              'execution_status':'observation_pending' if pending else 'rejected_evidence','native_executed':None if pending else execution.get('started') if execution else False,
              'native_elapsed_s':execution.get('elapsed_seconds') if execution else None,'cost_nested_in_phase':True,
              'receipt':str(directory/'failure.json')})
        if not pending:resolve_pending(run_id,op)
        raise

def settle(directory,execution,budget,started,mono,event):
    from control_runtime.owner import record_terminal
    job=load(directory/'job.json');plan=load(directory/'plan.json');run_id=plan['run_id']
    atomic_json(directory/'execution.json',execution)
    if execution.get('terminal') is not True:raise RemoteObservationPending(execution)
    receipt=consume(execution,job,ROOT/'runs/remote_control'/job['operation_id'])
    receipt.update(run_id=run_id,complete_started_at=started,complete_ended_at=time.time(),complete_wall_s=time.monotonic()-mono)
    if receipt['complete_ended_at']>plan['child_deadline_utc']:
        receipt.update(qualified=False,execution_status='return_budget_exhausted')
    atomic_json(ROOT/'results/trials'/(run_id+'.json'),receipt)
    event('terminal',qualified=receipt['qualified'],cost_final=True);event('validated',qualified=receipt['qualified'])
    record_terminal(budget,{'event':'native_terminal','operation_id':run_id,'terminal':True,'execution_status':receipt['execution_status'],
         'native_executed':True,'native_elapsed_s':execution.get('elapsed_seconds'),
         'cpu_user_plus_system_s':execution.get('cpu_seconds'),'cost_nested_in_phase':True,
         'receipt':str(ROOT/'results/trials'/(run_id+'.json'))})
    resolve_pending(run_id,job['operation_id'])
    return receipt

def reconcile(run_id):
    """Attach to saved spec, never grant another attempt or extend its deadline."""
    from control_runtime.config import OWNER
    from control_runtime.owner import record_terminal
    directory=ROOT/'control/trials'/run_id;spec=load(directory/'resume_spec.json');plan=load(directory/'plan.json')
    ctx=load(directory/'context.json');budget=ClosureBudget(OWNER)
    if any(e.get('event')=='native_terminal' and e.get('operation_id')==run_id and e.get('terminal') is True for e in budget.events()):
        raise ValueError('Attempt already terminal in its owner ledger')
    runner=RemoteRunner(ROOT,admission_context=ctx,poll_s=3,observe_timeout_s=30)
    result=runner.run(spec['operation_id'],spec['argv'],spec['files'],spec['environment'],spec['phase_deadline'],spec['stage_cap_s'],synthesis_launch=False)
    ledger=Ledger(ROOT/'results/lifecycle.jsonl')
    def event(state,**extra):ledger.append(dict(run_id=run_id,operation_id=spec['operation_id'],state=state,at=time.time(),**extra))
    try:
        receipt=settle(directory,result,budget,plan['full_started_at'],plan['full_started_monotonic'],event)
    except (ValueError,OSError,KeyError) as error:
        if result.get('terminal') is not True:raise
        receipt={'schema':'r9_physical_attempt_failure_v1','run_id':run_id,'operation_id':spec['operation_id'],
           'role':load(directory/'job.json')['plan']['role'],'terminal':True,'cost_final':True,'qualified':False,
           'main':load(directory/'job.json')['plan']['main'],'synthetic':False,
           'pending':False,'error':str(error),'execution':result,'late_reconciliation':True,
           'native_wall_s':result.get('elapsed_seconds'),'native_cpu_s':result.get('cpu_seconds'),
           'complete_wall_s':time.monotonic()-plan['full_started_monotonic'],'automatic_retry':False}
        atomic_json(directory/'reconciled_failure.json',receipt)
        atomic_json(ROOT/'results/trials'/(run_id+'.json'),receipt)
        event('terminal',qualified=False,cost_final=True,late_reconciliation=True)
        record_terminal(budget,{'event':'native_terminal','operation_id':run_id,'terminal':True,
            'execution_status':'rejected_evidence','native_executed':result.get('started'),
            'native_elapsed_s':result.get('elapsed_seconds'),'cpu_user_plus_system_s':result.get('cpu_seconds'),
            'cost_nested_in_phase':True,'receipt':str(directory/'reconciled_failure.json')})
    resolve_pending(run_id,spec['operation_id'])
    return receipt
