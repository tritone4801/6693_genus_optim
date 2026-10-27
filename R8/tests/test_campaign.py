"""Software-only end-to-end selection/resume fixture; never invokes SSH/EDA."""
import itertools,json,tempfile,time,unittest
from pathlib import Path
from genus_random.budget import Budget
from genus_random.campaign import Campaign
from genus_random.engine import MEDIUM,HIGH
from genus_random.ledger import atomic_json,canonical_json
from genus_random.proposal import ProposalPlan

PROJECT=Path(__file__).resolve().parents[1]

class FakeEngine:
    def __init__(self,root,interrupt=False):self.root=root;self.calls=[];self.interrupt=interrupt
    def evaluate(self,run_id,configuration,*args,**kwargs):
        self.calls.append(run_id)
        if self.interrupt and '_random_00' in run_id:
            self.interrupt=False;raise RuntimeError('Software fixture: disconnect before native spawn')
        eligible=run_id.endswith('reference_medium') or run_id.endswith('random_01')
        area=10 if run_id.endswith('reference_medium') else (9 if eligible else 1)
        result={'schema':'software_fixture_only','run_id':run_id,'configuration':configuration,'configuration_id':canonical_json(configuration),
            'elapsed_seconds':1.0,'eligible':eligible,'execution_status':'completed','evidence_status':'valid','ppa_feasible':True,
            'preservation_status':'pass' if eligible else 'inconclusive','preservation':{'credible_counterexample':False},
            'measurement':{'mapped_standard_cell_area':area,'worst_setup_slack_s':1e-12},
            'synthesis_execution':{'started':True,'native_state':{'native_process':{'pid':424242,'birth':'software_fixture'}}}}
        atomic_json(self.root/'results/trials'/(run_id+'.json'),result);return result

class CampaignFixture(unittest.TestCase):
    def setup_fixture(self,root,interrupt=False):
        Budget(root).start_admission('fixture_admission')
        legal=[dict(zip(MEDIUM,values)) for values in itertools.product(['low','medium','high'],['low','medium','high'],['low','medium','high','extreme'])]
        proposals=ProposalPlan(root).freeze(legal,[MEDIUM,HIGH])
        campaign=Campaign(root);campaign.engine=FakeEngine(root,interrupt)
        frozen=[{'experiment_hash':'software_fixture','selected_period_s':1e-9,'resolved_contract':{'constraints':{'output_load':{'resolved_load_per_output_F':1e-15}}}},
            {'search_plan_hash':'software_fixture','caps':{'synthesis_timeout_s':600,'proof_timeout_s':300},'random_cap':proposals['random_cap']},
            {'reference_complete_median_s':1.0}]
        campaign.frozen=lambda:frozen
        return campaign

    def test_only_certified_area_promotes_and_cap_order_is_exact(self):
        with tempfile.TemporaryDirectory(dir=PROJECT/'tests',prefix='.campaign_fixture_') as folder:
            campaign=self.setup_fixture(Path(folder));record=campaign.search(11)
            self.assertEqual(record['selected_run_id'],'seed_11_random_01')
            self.assertEqual(len(record['attempts']),14)
            self.assertEqual(campaign.budget.search_counters(11)['charged_synthesis_launches'],14)
            self.assertEqual(campaign.budget.phase('finalize_11')['status'],'active')
            order=campaign.proposals.order(11)[:12]
            actual=[json.loads((Path(folder)/'results/trials'/(name+'.json')).read_text())['configuration_id'] for name in record['attempts'][2:]]
            self.assertEqual(actual,order)

    def test_resume_consumes_the_pending_claim_without_skipping(self):
        with tempfile.TemporaryDirectory(dir=PROJECT/'tests',prefix='.campaign_fixture_') as folder:
            campaign=self.setup_fixture(Path(folder),True)
            with self.assertRaisesRegex(RuntimeError,'before native spawn'):campaign.search(11)
            self.assertEqual(campaign.proposals.next(11)['proposal_index'],1)
            result=campaign.search(11)
            self.assertEqual(result['attempts'][2],'seed_11_random_00')
            self.assertEqual(len(result['attempts']),14)
            self.assertEqual(campaign.engine.calls.count('seed_11_random_00'),2)
            self.assertEqual(campaign.budget.search_counters(11)['charged_synthesis_launches'],14)

    def test_counterexample_does_not_flow_into_confirmation(self):
        with tempfile.TemporaryDirectory(dir=PROJECT/'tests',prefix='.campaign_fixture_') as folder:
            campaign=self.setup_fixture(Path(folder))
            original_evaluate=campaign.engine.evaluate
            def evaluate(*args,**kwargs):
                result=original_evaluate(*args,**kwargs)
                if '_random_00' in result['run_id']:
                    result['preservation']={'credible_counterexample':True,'log':{'path':'software_fixture'},'failed_points':['software_fixture']}
                return result
            campaign.engine.evaluate=evaluate
            result=campaign.search(11)
            self.assertEqual(result['promotion_hold']['status'],'unresolved')
            self.assertEqual(len(result['attempts']),3)
            self.assertEqual(campaign.budget.phase('finalize_11')['status'],'active')
            with self.assertRaisesRegex(ValueError,'counterexample remains unresolved'):
                campaign.finalize(11)
            self.assertEqual(len(campaign.engine.calls),3)

if __name__=='__main__':unittest.main()
