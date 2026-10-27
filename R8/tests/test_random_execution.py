"""Real random orchestration/admission/worker path with only EDA boundary fake."""
from tests.fixture_paths import TASKPACK
from pathlib import Path
from datetime import datetime,timezone
import json,os,unittest
from unittest.mock import patch
from tests import test_science_validation as fixed_fixture
from tests.science_fixture import PROJECT
from genus_random import random_v2 as runner,reproduce_fixed as rf,science_validation as s,contracts as c,engine,remote
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json


class RandomExecutionTests(unittest.TestCase):
    def setUp(self):
        fixed_fixture.ProducerBoundaryTests.setUp(self)
        self.owner_root=self.root/'random_owner';self.owner_root.mkdir()
        policy=TASKPACK/'config/random_budget.json'
        (self.owner_root/'envelope.json').write_bytes(policy.read_bytes())
        self.budget=ClosureBudget(self.owner_root);self.budget.start('R0_freeze');self.budget.finish('R0_freeze','readiness_passed')
        proposal=TASKPACK/'config/random_proposals.lock.json'
        self.f.write('proposals.json',proposal.read_bytes())
        atomic_json(self.root/'precommit.json',{'event':'proposal_precommitted','proposal_sha256':s.PROPOSAL_SHA256,'observed_utc':1700000000})
        atomic_json(self.root/'handoff.json',{'software_fixture_of_native_boundary':True})
        self.plan={'schema':'sha256_random_plan_v2','proposal_lock':c._bound(self.root/'proposals.json'),
            'proposal_precommit_event':c._bound(self.root/'precommit.json'),'parent_readiness':c._bound(self.root/'handoff.json')}
        atomic_json(self.root/'random_plan.json',self.plan)
        self.f.context.update(protocol_id=s.RANDOM,budget_root=str(self.owner_root),budget_envelope_sha256=self.budget.envelope_sha256,
            plan_lock=c._bound(self.root/'random_plan.json'))
        self.context_ref=self.f.save_context();self.plan_ref=c._bound(self.root/'random_plan.json')
        self.permit=runner._ExecutionPermit()
        runner._PERMITS[self.permit]=(os.getpid(),str(self.owner_root.resolve()),{'handoff_receipt':c._bound(self.root/'handoff.json')})
        self.addCleanup(lambda:runner._PERMITS.pop(self.permit,None))
        self.calls=[]

    def execute(self,plan):
        self.calls.append(plan)
        def evaluate(evaluator,run_id,configuration,phase,period,load,**kwargs):
            self.assertTrue(kwargs['force_proof'])
            for item in plan['inputs']:
                if item['target'].startswith('vendor/'):
                    self.assertEqual(evaluator.native_path(Path(plan['run_dir'])/item['target']),item['native_source'])
            selection=plan['selection'];binding=rf._admission_bindings(plan)
            row=self.f.row(run_id,configuration,slot=selection['slot'],index=selection['index'],role=selection['role'],
                seed=selection['seed'],area=100.01 if selection['slot']=='HHH' else 100,
                infeasible=selection['role']=='random')
            row['elapsed_seconds']=0.003
            for stage in ('synthesis_execution','proof_execution'):row[stage]['elapsed_seconds']=0.001
            self.f.attach_owner(row,binding,phase)
            start=plan['owner']['owner_phase_started_utc']+0.01
            for key in ('synthesis_execution','proof_execution'):
                directory=Path(row[key]['output_dir']);state=json.loads((directory/'state.json').read_text())
                state['started_utc']=datetime.fromtimestamp(start,timezone.utc).isoformat()
                state['ended_utc']=datetime.fromtimestamp(start+0.001,timezone.utc).isoformat()
                atomic_json(directory/'state.json',state)
                atomic_json(directory/'actual_command.json',{'started_utc':start+0.0005,'argv':['native-generation-SOFTWARE-FIXTURE']})
                req=json.loads((directory/'request.json').read_text());req['deadline_utc']=plan['execution_deadline_utc']
                atomic_json(directory/'request.json',req)
            return row
        # _worker really claims the actual one-shot admission, stages inputs,
        # builds the prepared Engine/transport, and calls Engine.evaluate.
        # The sole replacement is the native generation boundary itself.
        with patch.object(engine.Engine,'evaluate',new=evaluate),patch.object(engine,'NATIVE_ROOT',engine.NATIVE_ROOT),patch.object(remote,'NATIVE_ROOT',remote.NATIVE_ROOT):
            result=rf._worker(plan)
        return {'execution':{'execution_status':'completed','exit_code':0,'started':False,'remaining_owned':[]},'result':result}

    def test_actual_campaign_runs_fresh_controls_prefix_confirmation_and_reports(self):
        original=ClosureBudget.remaining
        def remaining(budget,phase):
            value=original(budget,phase)
            if phase.endswith('_search'):
                count=sum(e.get('event')=='native_admitted' and e.get('phase_id')==phase for e in budget.events())
                if count>=3:return min(value,1559)
            return value
        with patch.object(runner,'_handoff',return_value=self.permit),patch.object(rf,'_execute',side_effect=self.execute),patch.object(ClosureBudget,'remaining',new=remaining):
            result=runner.run_campaign(self.root,self.context_ref,self.plan_ref,self.environment,self.owner_root,capability=object())
        self.assertEqual(result['status'],'complete',result.get('native_stop_reason'))
        self.assertEqual(len(self.calls),12)
        self.assertEqual([p['selection']['role'] for p in self.calls[:4]],['fresh_control','fresh_control','random','confirmation'])
        self.assertEqual(len({p['reproduction_id'] for p in self.calls}),12)
        for seed in ('11','29','47'):
            document=json.loads((self.root/'results/seeds'/(seed+'.json')).read_text())
            self.assertEqual(document['random_attempts'],1);self.assertEqual(document['status'],'completed_no_improvement')
        status_path=Path(result['publication_inputs']['status_paths']['random'])
        self.assertEqual(status_path.parent,self.owner_root)
        self.assertEqual(json.loads(status_path.read_text())['schema'],'sha256_random_campaign_assessment_v3')
        self.assertFalse(result['R9_publication_started'])

    def test_search1559_has_zero_worker_native_and_no_fresh_control_credit(self):
        self.budget.start('R11_search')
        with patch.object(ClosureBudget,'remaining',return_value=1559),patch.object(rf,'_execute',side_effect=AssertionError('No worker/native')):
            result=runner.run_phase(self.root,self.context_ref,self.plan_ref,self.environment,self.owner_root,seed=11,phase_role='search',capability=self.permit)
        self.assertEqual(result['reason'],'insufficient_complete_trial_reserve')
        self.assertFalse(any(e['event']=='native_admitted' for e in self.budget.events()))

    def test_confirmation1919_has_no_confirmation_worker_or_later_seed(self):
        original=ClosureBudget.remaining
        def remaining(budget,phase):
            value=original(budget,phase)
            if phase.endswith('_confirm'):return min(value,1919)
            if phase.endswith('_search') and sum(e.get('event')=='native_admitted' and e.get('phase_id')==phase for e in budget.events())>=3:
                return min(value,1559)
            return value
        with patch.object(runner,'_handoff',return_value=self.permit),patch.object(rf,'_execute',side_effect=self.execute),patch.object(ClosureBudget,'remaining',new=remaining):
            result=runner.run_campaign(self.root,self.context_ref,self.plan_ref,self.environment,self.owner_root,capability=object())
        self.assertEqual(result['status'],'partial')
        self.assertEqual(len(self.calls),3)
        self.assertFalse(any(e.get('kind')=='confirmation_sha_trial' for e in self.budget.events()))
        self.assertEqual(self.budget.phases()['R29_search']['status'],'skipped')

    def test_readonly_resource_deployment_is_not_full_prepared_input_admission(self):
        self.budget.start('R11_search')
        environment=dict(self.environment);minimal=json.loads((self.root/'prepared.json').read_text())
        del minimal['native_input_verification'];atomic_json(self.root/'minimal_prepared.json',minimal)
        environment['prepared_environment']=c._bound(self.root/'minimal_prepared.json')
        owner={'schema':'scientific_trial_owner_v3','budget_root':str(self.owner_root),'envelope_sha256':self.budget.envelope_sha256,
            'owner_phase_started_utc':self.budget.phases()['R11_search']['started_utc'],'model_id':'synthetic_model','experiment_id':'synthetic_experiment'}
        selection={'schema':'scientific_trial_selection_v3','science_root':str(self.root),'science_context':self.context_ref,
            'plan_lock':self.plan_ref,'prior_receipts':[],'slot':'MMM','role':'fresh_control','index':0,'seed':11,'configuration':s.MMM}
        with self.assertRaisesRegex(ValueError,'no complete readonly'):
            rf.reproduce_fixed(selection,environment,owner,'R11_search',3000,self.root/'must_not_exist')
        self.assertFalse((self.root/'must_not_exist').exists())
        self.assertFalse(any(e['event']=='native_admitted' for e in self.budget.events()))


if __name__=='__main__':unittest.main()
