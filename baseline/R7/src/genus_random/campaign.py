"""Precommitted three-seed campaign and separately charged confirmation."""
from __future__ import annotations
import json,statistics,subprocess,sys,time
from pathlib import Path
from .budget import Budget
from .ledger import atomic_json,canonical_json
from .engine import Engine,MEDIUM,HIGH,load
from .proposal import ProposalPlan

def ranking(trial):
    return (trial['measurement']['mapped_standard_cell_area'],trial['elapsed_seconds'],trial['configuration_id'])

class Campaign:
    def __init__(self,root):
        self.root=Path(root).resolve();self.engine=Engine(root);self.budget=Budget(root);self.proposals=ProposalPlan(root)

    def frozen(self):
        from .contracts import check_frozen
        check_frozen(self.root)
        return [load(self.root/name) for name in ['experiment.lock.json','search_plan.lock.json','baseline_receipt.json']]

    def seed_path(self,seed):return self.root/'results/seeds'/(str(seed)+'.json')

    def seed(self,seed):
        path=self.seed_path(seed)
        return load(path) if path.exists() else {'seed':seed,'attempts':[],'confirmed':False,'selected_run_id':None,'confirmation_run_id':None}

    def save(self,record):atomic_json(self.seed_path(record['seed']),record)

    def _evaluate_search(self,seed,role,run_id,configuration,experiment,plan,baseline,proposal_index=None):
        key=canonical_json(configuration)
        reservation=self.budget.reserve_synthesis(seed,run_id,key,role,plan['random_cap'],
            reference_complete_median_s=baseline['reference_complete_median_s'])
        if 'result' in reservation:return load(self.root/'results/trials'/(run_id+'.json'))
        result=self.engine.evaluate(run_id,configuration,'search_'+str(seed),experiment['selected_period_s'],
            experiment['resolved_contract']['constraints']['output_load']['resolved_load_per_output_F'],
            synthesis_cap=plan['caps']['synthesis_timeout_s'],proof_cap=plan['caps']['proof_timeout_s'])
        self.frozen()
        result.update(seed=seed,role=role,proposal_index=proposal_index,experiment_hash=experiment['experiment_hash'],search_plan_hash=plan['search_plan_hash'])
        atomic_json(self.root/'results/trials'/(run_id+'.json'),result)
        execution=result['synthesis_execution']
        if execution.get('started'):
            self.budget.synthesis_started(run_id,execution['native_state']['native_process'])
        elif execution.get('terminal'):
            self.budget.synthesis_prevented(run_id,'Terminal native no-spawn receipt: '+str(execution.get('stop_reason',execution.get('execution_status'))))
        self.budget.complete_attempt(run_id,result)
        return result

    def search(self,seed):
        experiment,plan,baseline=self.frozen()
        phases=self.budget.snapshot()['phases']
        if 'finalize_'+str(seed) in phases:return self.seed(seed)
        for key,row in phases.items():
            if row['phase']=='admission' and row['status']=='active':self.budget.close_phase(key,'qualified')
        phase=self.budget.start_search(seed,experiment['experiment_hash'],plan['search_plan_hash'])
        record=self.seed(seed);record.update(phase='search_'+str(seed),search_started_utc=phase['started_utc'])
        self.save(record)
        reason='random_configuration_cap_reached'
        controls=[('reference_medium',MEDIUM),('strong_high',HIGH)]
        while True:
            existing=[load(self.root/'results/trials'/(name+'.json')) for name in record['attempts']]
            if self.budget.search_counters(seed)['consecutive_environment_errors']>=2:
                reason='two_consecutive_environment_failures';break
            if not self.budget.can_start_trial(phase['phase_id'],baseline['reference_complete_median_s']):
                reason='insufficient_complete_trial_reserve';break
            if len(existing)<2:
                role,configuration=controls[len(existing)];run_id='seed_'+str(seed)+'_'+role
                proposal_index=None
            else:
                pending=[event for event in self.budget.ledger.events() if event.get('event')=='proposal_claimed'
                    and event.get('seed')==seed and event['attempt_id'] not in record['attempts']]
                if pending:
                    if len(pending)!=1:raise ValueError('More than one unresolved proposal; no order may be skipped')
                    proposal=dict(pending[0],configuration=json.loads(pending[0]['configuration_id']));run_id=proposal['attempt_id']
                else:
                    proposal=self.proposals.next(seed)
                    if proposal is None:break
                    run_id='seed_'+str(seed)+'_random_'+str(proposal['proposal_index']).zfill(2)
                    proposal=self.proposals.claim(seed,run_id)
                role='random';configuration=proposal['configuration'];proposal_index=proposal['proposal_index']
            trial=self._evaluate_search(seed,role,run_id,configuration,experiment,plan,baseline,proposal_index)
            if run_id not in record['attempts']:record['attempts'].append(run_id)
            eligible=[item for item in [*existing,trial] if item['eligible']]
            record['selected_run_id']=min(eligible,key=ranking)['run_id'] if eligible else None
            self.save(record)
            print(json.dumps({'seed':seed,'run_id':run_id,'eligible':trial['eligible'],'area':(trial.get('measurement') or {}).get('mapped_standard_cell_area'),
                'slack_s':(trial.get('measurement') or {}).get('worst_setup_slack_s'),'preservation_status':trial['preservation_status']}),flush=True)
            if (trial.get('preservation') or {}).get('credible_counterexample'):
                reason='preservation_counterexample_requires_bounded_diagnosis'
                record['promotion_hold']={'status':'unresolved','run_id':run_id,
                    'reason':reason,'recorded_utc':time.time(),
                    'evidence':trial['preservation'].get('log'),
                    'failed_points':trial['preservation'].get('failed_points',[])}
                self.save(record);break
            if role=='reference_medium' and not trial['eligible']:
                reason='fresh_medium_control_not_eligible';break
        final=self.budget.close_search_and_start_finalization(seed,reason)
        record.update(stop_reason=reason,phase=final['phase_id'],search_closed_utc=final['started_utc'],finalization_deadline_utc=final['deadline_utc'])
        if record.get('promotion_hold',{}).get('status')=='unresolved':
            record['promotion_hold']['diagnosis_deadline_utc']=min(record['promotion_hold']['recorded_utc']+600,final['deadline_utc']-60)
        self.save(record)
        return record

    def reproduce(self,seed,run_id,output_run_id):
        experiment,plan,baseline=self.frozen();phase='finalize_'+str(seed)
        row=self.budget.phase(phase)
        if row['status']!='active' or self.budget.remaining(phase)<=60:raise ValueError('Reproduction requires the existing active finalization window')
        record=self.seed(seed)
        if run_id not in record['attempts']:raise ValueError('Finalization only repeats an already measured configuration')
        original=load(self.root/'results/trials'/(run_id+'.json'))
        if not original['eligible']:raise ValueError('Only eligible measured artifacts can be selected for confirmation')
        repeat=self.engine.evaluate(output_run_id,original['configuration'],phase,experiment['selected_period_s'],
            experiment['resolved_contract']['constraints']['output_load']['resolved_load_per_output_F'],
            synthesis_cap=plan['caps']['synthesis_timeout_s'],proof_cap=plan['caps']['proof_timeout_s'])
        repeat.update(seed=seed,role='clean_confirmation',reproduction_of=run_id,experiment_hash=experiment['experiment_hash'])
        atomic_json(self.root/'results/trials'/(output_run_id+'.json'),repeat)
        return repeat

    def finalize(self,seed,aggregate=False):
        experiment,plan,baseline=self.frozen();record=self.seed(seed);phase='finalize_'+str(seed)
        row=self.budget.phase(phase)
        if row['status']!='active':return record
        if record.get('promotion_hold',{}).get('status')=='unresolved':
            raise ValueError('Preservation counterexample remains unresolved; confirmation and promotion are held inside the original finalization deadline')
        if aggregate and seed!=47:raise ValueError('Aggregate belongs only to seed 47 finalization')
        if self.budget.remaining(phase)<=60:
            record.update(finalization_status='finalization_incomplete',confirmed=False);self.save(record)
            self.budget.close_phase(phase,'finalization_incomplete');return record
        candidates=sorted([load(self.root/'results/trials'/(name+'.json')) for name in record['attempts'] if load(self.root/'results/trials'/(name+'.json'))['eligible']],key=ranking)
        record.setdefault('confirmation_attempts',[])
        for original in candidates:
            if record.get('confirmed'):break
            if not self.budget.can_start_trial(phase,baseline['reference_complete_median_s']):break
            repeat_id='seed_'+str(seed)+'_confirmation_'+str(len(record['confirmation_attempts'])).zfill(2)
            argv=[sys.executable,'-m','genus_random','reproduce','--seed',str(seed),'--run-id',original['run_id'],'--output-run-id',repeat_id]
            logdir=self.root/'runs/reproduction'/repeat_id;logdir.mkdir(parents=True,exist_ok=True)
            atomic_json(logdir/'command.json',{'argv':argv,'phase_id':phase,'phase_deadline_utc':row['deadline_utc']})
            with (logdir/'stdout.log').open('w') as stdout,(logdir/'stderr.log').open('w') as stderr:
                completed=subprocess.run(argv,cwd=self.root,stdout=stdout,stderr=stderr,check=False,
                    timeout=max(1,self.budget.remaining(phase)-60))
            if completed.returncode!=0:
                record['confirmation_attempts'].append({'original':original['run_id'],'repeat':repeat_id,'confirmed':False,'reason':'reproduction_command_failed'})
                self.save(record);continue
            repeat=load(self.root/'results/trials'/(repeat_id+'.json'))
            replay,replay_execution=self.engine.prove(repeat_id+'_original_replay',phase,'sha256',self.engine.sources,
                Path(original['measurement']['artifacts']['netlist']['path']),plan['caps']['proof_timeout_s'],'positive_reference')
            areas=[point['measurement']['mapped_standard_cell_area'] for point in (original,repeat)] if repeat.get('measurement') else None
            slacks=[point['measurement']['worst_setup_slack_s'] for point in (original,repeat)] if repeat.get('measurement') else None
            area_spread=(max(areas)-min(areas))/statistics.median(areas) if areas else None
            slack_spread=max(slacks)-min(slacks) if slacks else None
            confirmed=bool(repeat['eligible'] and replay.get('qualified') and area_spread<=0.001 and slack_spread<=5e-12)
            attempt={'original':original['run_id'],'repeat':repeat_id,'proof_replay':replay,'proof_replay_execution':replay_execution,
                'area_spread_fraction':area_spread,'setup_slack_spread_s':slack_spread,'confirmed':confirmed,
                'reproduction_command':argv}
            record['confirmation_attempts'].append(attempt)
            if confirmed:record.update(confirmed=True,selected_run_id=original['run_id'],confirmation_run_id=repeat_id,proof_replay=replay)
            else:attempt['reason']='confirmation_failed_or_unexplained_repeat_spread'
            self.save(record)
        record['finalization_status']='confirmed' if record.get('confirmed') else 'unconfirmed'
        record['seed_winner_confirmed']=bool(record.get('confirmed'))
        record['overall_status']='incomplete_pending_required_project_gates'
        record['status_scope']='Seed confirmation is separate from technology, final checks, evidence and publication.'
        self.save(record)
        from .reporting import write_seed_report
        write_seed_report(self.root,seed,self.budget.snapshot())
        if aggregate:
            from importlib.util import spec_from_file_location,module_from_spec
            spec=spec_from_file_location('final_functional_workflow',self.root/'verification/run_functional.py');module=module_from_spec(spec);spec.loader.exec_module(module)
            output=self.root/'runs/final_functional_47'
            final_functional=load(output/'functional.json') if (output/'functional.json').exists() else module.run(self.root,output,phase_id=phase)
            record['final_functional_receipt']=str(output/'functional.json');self.save(record)
            record['required_final_checks_status']='passed' if final_functional['status']=='passed' else 'failed'
            if final_functional['status']!='passed':
                record['finalization_status']='finalization_incomplete'
                record['overall_status']='required_final_checks_failed'
            self.save(record)
            # Scientific verification belongs to this finalize phase. The
            # report/archive is a separate, preallocated C4 publication step.
            record['delivery_status']='pending_publication'
            record['post_scientific_reporting_required']=True
            self.save(record)
        self.budget.close_phase(phase,record['finalization_status'])
        record['finalization_ended_utc']=time.time();self.save(record)
        return record
