"""Coordinator call/phase boundaries only; fixed production endpoints mocked.

Actual publisher-return capabilities, R0/skip/R9 ledgers and one-shot handoff
logic run unchanged. These tests never claim real publication or EDA results.
"""
from tests.fixture_paths import TASKPACK
import copy,json,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from genus_random import advance_handoff as h,advance_publication as pub,native_admission as native,random_v2 as campaign
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from genus_random.remote import SSHTransport

ROOT=Path(__file__).resolve().parents[1]
CONFIG=TASKPACK/'config'
SCIENCE_PHASES=['R11_search','R11_confirm','R29_search','R29_confirm','R47_search','R47_confirm']

class CoordinatorBoundaries(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.coordinator_',dir=ROOT/'tests');self.root=Path(self.temp.name)
        self.parent=self.root/'parent';self.parent.mkdir();self.parent_budget=self.parent/'repair';self.parent_budget.mkdir()
        (self.parent_budget/'envelope.json').write_bytes((CONFIG/'recovery_budget.json').read_bytes())
        self.binding={'task_contract':{'sha256':'c'*64},'proposal_precommit':{'sha256':'d'*64},
            'child_budget_policy':{'sha256':h._digest(CONFIG/'random_budget.json')}}
        atomic_json(self.parent_budget/'binding.json',self.binding);self.budget=ClosureBudget(self.parent_budget)
        for phase in self.budget.envelope['phases']:
            self.budget.start(phase['phase_id'])
            if phase['phase_id']!='P5_publish':self.budget.finish(phase['phase_id'],'fixture_complete')
        self.child=self.root/'child';self.child_budget=self.child/'repair'
        self.claims=self.root/'claims.json';atomic_json(self.claims,{'fixture_only':True})
        self.input_source=self.root/'input.json';atomic_json(self.input_source,{'fixture_only':True})
        self.parent_kwargs={'root':self.parent,'repair_root':self.parent_budget,'parent_bundle':self.root/'opaque_parent.zip',
            'technology_root':self.root,'output_dir':self.parent/'delivery','current_pointer':self.parent/'current.json','status_paths':{}}
        self.spec={'project_root':self.child,'budget_root':self.child_budget,'frozen_envelope':CONFIG/'random_budget.json',
            'frozen_binding':self.binding,'required_claims':self.claims,'technology_root':self.root,
            'child_inputs':[{'relative_path':name,'source':h._reference(self.input_source)} for name in ('science.json','plan.json','software.json')],
            'science_context':{'path':'science.json','sha256':h._digest(self.input_source)},'plan':{'path':'plan.json','sha256':h._digest(self.input_source)},
            'environment':{'fixture_only':True},'resource_context':{'fixture_only':True},'retained_growth':{'bytes':0,'inodes':0},
            'software_status':self.child/'software.json','output_dir':self.child/'delivery','current_pointer':self.child/'current.json'}
        self.eligible=True;self.resource_pass=True;self.readiness_pass=True;self.calls=[]
        self.patches=[patch.object(pub,'publish_advance',side_effect=self.publisher),
            patch.object(native,'fresh_resource_check',side_effect=self.resource),patch.object(h,'_readiness_subprocess',side_effect=self.readiness),
            patch.object(campaign,'run_campaign',side_effect=self.campaign),patch.object(campaign,'write_results',side_effect=self.write_results),
            patch.object(SSHTransport,'_exec',side_effect=AssertionError('No SSH in coordinator fixtures'))]
        self.publisher_mock,self.resource_mock,self.readiness_mock,self.campaign_mock,self.results_mock,self.ssh_mock=[p.start() for p in self.patches]
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        h._RETURNS.clear();h._READY.clear();self.temp.cleanup()
    def publisher(self,root,**kwargs):
        self.calls.append(('publish',str(root)))
        budget=ClosureBudget(kwargs['repair_root']);phase='P5_publish' if Path(root)==self.parent else 'R9_publish'
        self.assertEqual(budget.active(phase)['role'],'publication')
        if phase=='P5_publish':self.assertFalse(self.child.exists())
        end=budget.finish(phase,'sealed_for_publication',publication_commit=True);deadline=end['ended_utc']+120
        directory=Path(kwargs['output_dir']);directory.mkdir()
        transport=directory/'transport.zip';transport.write_bytes(b'opaque fixture; no semantic publication claim')
        exchange=directory/'exchange.zip';exchange.write_bytes(b'opaque fixture exchange')
        commit=directory/'transport_commit.json';atomic_json(commit,{'transport':{'sha256':h._digest(transport)},'tail_deadline_utc':deadline})
        for name in ('technology','fixed'):atomic_json(directory/(name+'.json'),{'fixture_only':True})
        return {'status':'published','readiness_eligible':self.eligible if phase=='P5_publish' else False,
            'transport':str(transport),'exchange':str(exchange),'transport_commit':str(commit),'tail_deadline_utc':deadline,
            'publication_owner':{'phase_id':phase,'repair_root':str(budget.root)},
            'validated_status_documents':{name:h._reference(directory/(name+'.json')) for name in ('technology','fixed')},
            'validated_model_id':'CONDITIONAL_COORDINATOR_FIXTURE','fixture_only':True}
    def resource(self,budget,context,retained,*,out):
        self.calls.append(('resource',budget.active('R0_freeze')['phase_id']))
        files={}
        for key in ('decision','expected_context','policy'):
            path=budget.root/'resources'/(key+'.json');atomic_json(path,{'fixture_only':True,'admitted':self.resource_pass});files[key]=h._reference(path)
        value={'admitted':self.resource_pass,'request':{'fixture_only':True},**files}
        atomic_json(out,value);value['receipt']=h._reference(out)
        budget.record('R0_freeze',{'event':'readiness_fresh_resource_observed','receipt':value['receipt']})
        return value
    def readiness(self,**kwargs):
        self.calls.append(('independent_readiness','R0_freeze'));budget=ClosureBudget(self.child_budget)
        self.assertEqual(budget.active('R0_freeze')['role'],'readiness')
        path=Path(kwargs['out'])/'audit.json';value={'artifact_closure_valid':True,'readiness_admitted':self.readiness_pass,'fixture_only':True}
        atomic_json(path,value);return dict(value,audit_path=str(path))
    def write_results(self,root,context,plan,budget_root,state=None):
        path=Path(budget_root)/'random_assessment.json';atomic_json(path,{'fixture_only':True,'status':(state or {}).get('random_campaign_status','partial')})
        return {'status_paths':{'random':str(path)},'science_context':context,'random_plan':plan,'fixture_only':True}
    def campaign(self,root,context,plan,environment,budget_root,*,capability):
        self.calls.append(('campaign','one_call'));h.claim_child_execution(capability,budget_root)
        budget=ClosureBudget(budget_root)
        for phase in SCIENCE_PHASES:budget.start(phase);budget.finish(phase,'fixture_complete')
        return {'status':'complete','publication_inputs':self.write_results(root,context,plan,budget_root),'fixture_only':True}
    def invoke(self,spec=None):return h.publish_and_continue(self.parent_kwargs,self.spec if spec is None else spec,authorized=True)
    def assert_terminal_child(self):
        phases=ClosureBudget(self.child_budget).phases();self.assertEqual(phases['R9_publish']['status'],'sealed_for_publication')
        self.assertFalse(any(p['status']=='active' for p in phases.values()));self.assertEqual(self.publisher_mock.call_count,2)
        self.ssh_mock.assert_not_called();return phases

    def test_blocked_parent_does_not_create_child_or_allocate_R0(self):
        self.eligible=False;result=h.publish_and_continue(self.parent_kwargs,None,authorized=True)
        self.assertEqual(result['child']['status'],'not_admitted');self.assertFalse(self.child.exists())
        self.assertEqual(self.publisher_mock.call_count,1);self.resource_mock.assert_not_called();self.campaign_mock.assert_not_called()
    def test_actual_R0_resource_failure_closes_skips_six_then_R9(self):
        self.resource_pass=False;result=self.invoke();phases=self.assert_terminal_child()
        self.assertEqual(result['child']['status'],'not_admitted');self.assertEqual(phases['R0_freeze']['status'],'blocked')
        for phase in SCIENCE_PHASES:self.assertEqual(phases[phase]['status'],'skipped')
        self.resource_mock.assert_called_once();self.readiness_mock.assert_not_called();self.campaign_mock.assert_not_called()
    def test_actual_R0_independent_refusal_closes_skips_six_then_R9(self):
        self.readiness_pass=False;result=self.invoke();phases=self.assert_terminal_child()
        self.assertEqual(result['child']['status'],'not_admitted');self.assertEqual(phases['R0_freeze']['status'],'blocked')
        for phase in SCIENCE_PHASES:self.assertEqual(phases[phase]['status'],'skipped')
        self.resource_mock.assert_called_once();self.readiness_mock.assert_called_once();self.campaign_mock.assert_not_called()
    def test_successful_R0_calls_campaign_once_and_existing_R9_publisher(self):
        result=self.invoke();phases=self.assert_terminal_child()
        self.assertEqual(result['child']['status'],'complete');self.assertEqual(phases['R0_freeze']['status'],'readiness_passed')
        self.campaign_mock.assert_called_once();self.assertEqual([x[0] for x in self.calls],['publish','resource','independent_readiness','campaign','publish'])
        with self.assertRaisesRegex(ValueError,'already observed'):self.invoke()
        self.campaign_mock.assert_called_once();self.assertEqual(self.publisher_mock.call_count,2)
    def test_pending_trial_is_not_reopened_or_retried_before_R9(self):
        def pending(root,context,plan,environment,budget_root,*,capability):
            h.claim_child_execution(capability,budget_root);budget=ClosureBudget(budget_root);phase=budget.start('R11_search');now=time.time()
            budget.admit_native('R11_search','fresh_control_sha_trial','fixture_pending_001',3000,bindings={
                'software_fixture_only':True,'reproduction_id':'fixture_pending_001','owner_phase_id':'R11_search',
                'owner_phase_start':phase['started_utc'],'owner_envelope_sha256':budget.envelope_sha256,
                'model_id':'CONDITIONAL_COORDINATOR_FIXTURE','experiment_id':'CONDITIONAL_COORDINATOR_FIXTURE',
                'input_set_sha256':'a'*64,'plan_sha256':'b'*64,'child_deadline_utc':now+2990,'execution_deadline_utc':now+2930})
            raise ValueError('native observation pending; fixture performs no native launch')
        self.campaign_mock.side_effect=pending;result=self.invoke();phases=self.assert_terminal_child()
        self.assertEqual(result['child']['status'],'partial');self.assertEqual(phases['R11_search']['status'],'incomplete')
        for phase in SCIENCE_PHASES[1:]:self.assertEqual(phases[phase]['status'],'skipped')
        events=ClosureBudget(self.child_budget).events()
        self.assertEqual(len([e for e in events if e['event']=='native_admitted']),1)
        self.assertEqual(len([e for e in events if e['event']=='native_terminal']),0)
        self.assertEqual(len([e for e in events if e['event']=='phase_started' and e['phase_id']=='R11_search']),1)
        self.campaign_mock.assert_called_once()
        with self.assertRaises(ValueError):ClosureBudget(self.child_budget).start('R11_search')
    def test_no_caller_callable_or_missing_authorization_is_accepted(self):
        called=[]
        with self.assertRaises(TypeError):h.publish_and_continue(self.parent_kwargs,self.spec,authorized=True,publisher=lambda:called.append(True))
        with self.assertRaises(ValueError):h.publish_and_continue(self.parent_kwargs,self.spec,authorized=False)
        self.assertEqual(called,[]);self.publisher_mock.assert_not_called();self.assertFalse(self.child.exists())

if __name__=='__main__':unittest.main(verbosity=2)
