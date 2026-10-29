"""Execute one declared R9 trial under its existing owner; never retry it.

--dry-run writes no state and performs no remote operation. Real execution
requires the frozen contract, active owner, new request and a fresh context.
The operation and all rejected/unknown evidence remain recorded on failure.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time

from r9_config import ROOT,OWNER,PROTOCOL,NATIVE_ROOT,RESULTS,TRIAL_CONTROL
RESULTS_REL=RESULTS.relative_to(ROOT)
CONTROL_REL=TRIAL_CONTROL.relative_to(ROOT)
sys.path[:0]=[str(ROOT),str(ROOT/'runtime/src')]
from native.adapter import build_payload,consume_trial,normalize_receipt
from native.identity import digest,file_ref,source_manifest
from genus_random.remote import RemoteRunner,RemoteObservationPending
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import FileLock,Ledger,atomic_json
from genus_random.native_admission import validate_context,source_bindings
from r9_owner import owner_window,verify_binding

PHASES={'qualification':'Q_proof','baseline':'B','screen_and_refine':'E','confirmation':'C'}
CLASSES={'qualification':'r9_proof_fixture','baseline':'fixed_sha_trial',
         'screen_and_refine':'random_sha_trial','confirmation':'confirmation_sha_trial'}


def load(path):return json.loads(Path(path).read_bytes())


def local(value):
    p=(ROOT/value).resolve()
    if not p.is_relative_to(ROOT):raise ValueError('Execution input escapes R9')
    return p


def stamp(value):
    if isinstance(value,str):
        from datetime import datetime
        return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
    return value


def make_payload(spec,contract,deadline):
    recipe=next(r for r in load(ROOT/'config/recipes.json')['recipes'] if r['recipe_id']==spec['recipe_id'])
    candidate=source_manifest(local(spec['candidate_dir']))
    binding={k:contract[k] for k in ('campaign_id','epoch_id','owner_id','content')}
    binding.update(phase=spec['phase'],role=spec['role'],candidate={
        'variant_id':spec['variant_id'],'sources_sha256':candidate['sha256'],
        'recipe_id':recipe['recipe_id'],'recipe_sha256':recipe['recipe_sha256']})
    if contract['evidence_contract']['variants'].get(spec['variant_id'])!=candidate['sha256']:
        raise ValueError('Candidate bytes differ from the frozen catalog')
    fixture=spec['phase']=='qualification'
    if fixture:
        binding['fixture_id']=spec['fixture_id']
        fixed=contract['qualification_fixtures'][spec['fixture_id']]
        if fixed['candidate_sources_sha256']!=candidate['sha256']:raise ValueError('Fixture differs from predeclaration')
    return build_payload(preparation=load(local(spec['preparation'])),
        selected=load(local(spec['selected'])),run_id=spec['run_id'],recipe=recipe,
        golden_dir=ROOT/'golden',candidate_dir=local(spec['candidate_dir']),remote_root=NATIVE_ROOT,
        binding=binding,execution_deadline=deadline,kind='qualification' if fixture else 'trial',
        diagnostic_role=spec.get('diagnostic_role'))


def make_plan(spec,contract,contract_path,job,phase,phase_state,budget,cap,deadline,start,mono):
    """Bind the full-trial admission to the exact prepared input and owner."""
    plan={'run_id':spec['run_id'],'reproduction_id':spec['run_id'],
          'operation_id':job['operation_id'],'job_sha256':digest(job),
          'contract':file_ref(contract_path),'requested_cap_s':cap,
          'owner_phase_id':phase,'owner_phase_start':phase_state['started_utc'],
          'owner_envelope_sha256':budget.envelope_sha256,
          'model_id':contract['evidence_contract']['identity']['model_id'],
          'experiment_id':contract['campaign_id'],'input_set_sha256':digest(job['input_bindings']),
          'execution_deadline_utc':deadline,'child_deadline_utc':deadline+60,
          'full_started_at':start,'full_started_monotonic':mono}
    plan['plan_sha256']=digest(plan)
    return plan


def run(spec_path,contract_path,context_path):
    if sys.platform!='linux':raise ValueError('Use the established WSL control plane')
    spec=load(spec_path);contract=load(contract_path)
    phase=PHASES[spec['phase']];fixture=phase=='Q_proof';kind=CLASSES[spec['phase']]
    budget=ClosureBudget(OWNER);bound=verify_binding(budget)
    if file_ref(contract_path)['sha256']!=bound['contract']['sha256']:raise ValueError('Owner contract differs')
    owner=owner_window(budget);phase_state=budget.active(phase)
    cap=min(900 if fixture else 3000,budget.remaining(phase),owner['remaining_s']-600)
    if cap<=(60 if fixture else 1260):raise ValueError('Insufficient execution plus cleanup allowance')
    full_start=time.time();full_mono=time.monotonic()
    deadline=min(full_start+cap-60,owner['execution_deadline_utc']-60,
                 phase_state['original_deadline_utc']-60)
    op,files,environment,job=make_payload(spec,contract,deadline)
    run_id=spec['run_id'];path=ROOT/CONTROL_REL/run_id
    remote_control=ROOT/'runs/remote_control'/op
    lifecycle=Ledger(ROOT/RESULTS_REL/'lifecycle.jsonl')
    base={'operation_id':op,'run_id':run_id,'owner_id':contract['owner_id'],
          'epoch_id':contract['epoch_id'],'campaign_id':contract['campaign_id'],
          'phase':spec['phase'],'role':spec['role']}
    def event(state,at,**extra):
        lifecycle.append(dict(base,state=state,at=at,observed_at=time.time(),**extra))
    with FileLock(ROOT/'control/.execution.lock'):
        if path.exists() or any(e.get('operation_id')==op for e in lifecycle.events()):
            raise ValueError('Operation already planned/consumed. Reconcile this exact handle; never retry.')
        path.mkdir(parents=True)
        atomic_json(path/'request_spec.json',spec);atomic_json(path/'job.json',job)
        event('planned',full_start)
        plan=make_plan(spec,contract,contract_path,job,phase,phase_state,budget,
                       cap,deadline,full_start,full_mono)
        atomic_json(path/'plan.json',plan)
    execution=None;admitted=False;running_recorded=False
    try:
        guard=budget.admit_native(phase,kind,run_id,cap,bindings=plan)
        admitted=True;event('admitted',guard['observed_utc'])
        identity={'pid':os.getpid(),'birth':Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
                  'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
        ctx=load(context_path)
        if ctx['canonical_root']!=NATIVE_ROOT:raise ValueError('Wrong workspace')
        ctx.update(source_bindings())
        ctx.update(owner_protocol_id=PROTOCOL,owner_envelope_sha256=budget.envelope_sha256,
            owner_budget_policy_source_utf8=budget.envelope_path.read_text(),
            owner_budget_policy_sha256=budget.envelope_sha256,owner_phase_id=phase,
            owner_phase_start=phase_state['started_utc'],owner_role=budget.spec(phase)['role'],
            owner_status='active',owner_checked_utc=time.time(),owner_deadline_utc=deadline,
            model_id=plan['model_id'],experiment_id=plan['experiment_id'],
            operation_class='r9_proof_fixture' if fixture else 'r9_trial')
        ctx.pop('parent_claim',None);ctx.pop('child_admission',None)
        if not fixture:
            claim=dict(reproduction_id=run_id,plan_sha256=plan['plan_sha256'],owner_phase_id=phase,
                owner_phase_start=phase_state['started_utc'],owner_envelope_sha256=budget.envelope_sha256,
                worker_identity=identity,status='claimed',operation_class=kind)
            ctx['parent_claim']=claim
            ctx['child_admission']=dict(operation_id=op,parent_plan_sha256=claim['plan_sha256'],
                parent_reproduction_id=run_id,worker_identity=identity,kind='r9_trial',status='admitted',
                stage_cap_s=cap,effective_deadline_utc=deadline)
            budget.record(phase,dict(claim,event='fixed_worker_claimed'))
        environment.update(TMPDIR=ctx['tmp_root'],TMP=ctx['tmp_root'],TEMP=ctx['tmp_root'])
        # Allocation includes decoded libraries and all stage outputs, not only text.
        payload_bytes=sum(len(t.encode()) for t in files.values())
        decoded=sum(r['decoded']['bytes'] for r in load(local(spec['preparation']))['gzip_derivations'])
        ctx['prediction']={'bytes':max(2**30,payload_bytes+decoded+256*2**20),'inodes':2000,
                           'basis':'Full payload, decoded Liberty and 256MiB outputs/control; at least 1GiB peak'}
        ctx['retained_growth']={'bytes':29*(decoded+64*2**20)+2*2**30,'inodes':60000,
                               'basis':'27 trials and two fixtures, retained decoded libraries plus 64MiB each and 2GiB controls'}
        validate_context(ctx);atomic_json(path/'context.json',ctx)
        runner=RemoteRunner(ROOT,admission_context=ctx,poll_s=3,observe_timeout_s=None)
        execution=runner.run(op,['/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python',
            '-B','{run_dir}/worker.py','{run_dir}'],files,environment,deadline+60,cap,
            synthesis_launch=not fixture)
        atomic_json(path/'execution.json',execution)
        if execution.get('terminal') is not True:raise RemoteObservationPending(execution)
        if execution.get('started') is False:
            raise ValueError('Native operation did not start: '+str(execution.get('status',execution.get('reason'))))
        event('running',stamp(execution['native_state']['started_utc']),
              execution_reference=file_ref(path/'execution.json'))
        running_recorded=True
        validated=consume_trial(execution,job,remote_control)
        full_end=time.time()
        receipt=normalize_receipt(validated,job,contract,evidence_root=ROOT,
            complete_started_at=full_start,complete_ended_at=full_end)
        execution_artifact=next(x for x in receipt['native']['artifacts'] if x['kind']=='execution')
        event('terminal',full_end,cost_final=True,complete_wall_s=receipt['timing']['complete_wall_s'],
              execution_sha256=execution_artifact['sha256'])
        event('validated',time.time())
        from protocol import evidence
        classification='qualification' if fixture else evidence.validate_receipt(receipt,contract['evidence_contract'])
        atomic_json(ROOT/RESULTS_REL/'trials'/(run_id+'.json'),receipt)
        event('classified',time.time(),classification=classification if isinstance(classification,str) else classification['status'])
        budget.record(phase,{'event':'native_terminal','operation_id':run_id,'terminal':True,
            'execution_status':receipt['execution_status'],'native_executed':True,
            'native_elapsed_s':execution.get('elapsed_seconds'),'cpu_user_plus_system_s':execution.get('cpu_seconds'),
            'cost_nested_in_phase':True,'receipt':str(ROOT/RESULTS_REL/'trials'/(run_id+'.json'))})
        return {'run_id':run_id,'status':receipt['execution_status'],'receipt':str(ROOT/RESULTS_REL/'trials'/(run_id+'.json'))}
    except BaseException as error:
        if isinstance(error,RemoteObservationPending):
            execution=error.receipt
            atomic_json(path/'execution.json',execution)
        # A durable launch intent is written before any attempt to launch. Once
        # present, absence of a terminal observation is unknown, never no-launch.
        launch_intent=(remote_control/'launch_intent.json').is_file()
        pending=(isinstance(error,RemoteObservationPending) or
                 (execution is not None and execution.get('terminal') is not True) or
                 (execution is None and launch_intent))
        terminal=not pending
        native_executed=(None if launch_intent else False) if execution is None else execution.get('started')
        native_time=None if native_executed is not False else 0
        native_cpu=native_time
        if execution is not None:
            native_time=execution.get('elapsed_seconds',native_time)
            native_cpu=execution.get('cpu_seconds',native_cpu)
        observed=time.time()
        failure={'schema':'r9_execution_failure_v1','run_id':run_id,'operation_id':op,
                 'admitted':admitted,'terminal':terminal,'pending':pending,
                 'native_executed':native_executed,'cost_final':terminal,
                 'error_type':type(error).__name__,'error':str(error),
                 'started_at':full_start,'observed_at':observed,'complete_wall_s':time.monotonic()-full_mono,
                 'execution':execution,'launch_intent':launch_intent,'no_retry':True,
                 'classification':'observation_pending' if pending else
                    'not_started' if native_executed is False else 'rejected_evidence'}
        atomic_json(path/'failure.json',failure)
        if not running_recorded and execution and (execution.get('native_state') or {}).get('started_utc'):
            event('running',stamp(execution['native_state']['started_utc']),
                  execution_reference=file_ref(path/'execution.json'))
        if pending:
            atomic_json(ROOT/CONTROL_REL.parent/'pending_operation.json',failure)
        elif admitted:
            # These events deliberately stop before validated/classified: a
            # failed replay cannot be mistaken for accepted scientific data.
            if not any(e.get('operation_id')==op and e.get('state')=='terminal' for e in lifecycle.events()):
                event('terminal',observed,cost_final=True,complete_wall_s=failure['complete_wall_s'],
                      failure_reference=file_ref(path/'failure.json'))
        if admitted:
            budget.record(phase,{'event':'native_terminal','operation_id':run_id,'terminal':terminal,
                'execution_status':failure['classification'],'native_executed':native_executed,
                'native_elapsed_s':native_time,'cpu_user_plus_system_s':native_cpu,
                'cost_nested_in_phase':True,'receipt':str(path/'failure.json')})
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--request',type=Path,required=True);p.add_argument('--contract',type=Path,required=True)
    p.add_argument('--context',type=Path);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    if a.dry_run:
        op,files,env,job=make_payload(load(a.request),load(a.contract),time.time()+3000)
        print(json.dumps({'dry_run':True,'native_started':False,'operation_id':op,
                          'job_sha256':digest(job),'files':list(files),'environment':env}));return
    if not a.context:p.error('Real execution requires --context from actual setup')
    print(json.dumps(run(a.request,a.contract,a.context)))


if __name__=='__main__':main()
