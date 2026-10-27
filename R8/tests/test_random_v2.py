"""Random protocol producer/consumer boundaries; native generation is mocked."""
from tests.fixture_paths import TASKPACK
from copy import deepcopy
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
from tests.science_fixture import ScienceFixture,PROJECT
from genus_random import science_validation as s,contracts as c,random_v2 as runner,reproduce_fixed as rf
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json,Ledger


class RandomTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='r3_random_software_');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.f=ScienceFixture(self.root,s.RANDOM)
        for p in self.f.patches():p.start();self.addCleanup(p.stop)
        proposal=TASKPACK/'config/random_proposals.lock.json'
        self.f.write('proposals.json',proposal.read_bytes());self.orders=json.loads(proposal.read_text())
        self.f.write('precommit.json',json.dumps({'event':'proposal_precommitted','proposal_sha256':s.PROPOSAL_SHA256,'observed_utc':1700000000}))
        self.f.write('parent_ready.json',json.dumps({'software_fixture_only':True}))
        self.plan={'schema':'sha256_random_plan_v2','proposal_lock':c._bound(self.root/'proposals.json'),
            'proposal_precommit_event':c._bound(self.root/'precommit.json'),'parent_readiness':c._bound(self.root/'parent_ready.json')}
        self.f.write('random_plan.json',json.dumps(self.plan));self.f.context['plan_lock']=c._bound(self.root/'random_plan.json')
        self.f.save_context();self.serial=0

    def row(self,seed,role,index,config=None,*,infeasible=False,area=100):
        self.serial+=1
        cfg=config or (s.MMM if role=='fresh_control' and index==0 else s.HHH if role=='fresh_control'
                       else self.orders['full_orders'][str(seed)][index] if role=='random' else s.MMM)
        return self.f.row('r%d'%self.serial,cfg,slot='MMM' if role=='fresh_control' and index==0 else 'HHH' if role=='fresh_control'
            else 'random_%02d'%index if role=='random' else 'confirmation',index=index,role=role,seed=seed,area=area,infeasible=infeasible)

    def controls(self,seed=11):return [self.row(seed,'fresh_control',0),self.row(seed,'fresh_control',1,area=100.01)]
    def state(self,rows):
        self.f.owner_fixture(rows)
        return s.validate_random_history(self.root,self.f.context,self.plan,rows)

    def test_zero_random_controls_only_vs_actual_attempts_zero_gain(self):
        rows=self.controls();rows.append(self.row(11,'confirmation',0))
        state=self.state(rows);self.assertEqual(state['seeds']['11']['status'],'controls_only');self.assertEqual(state['random_campaign_status'],'partial')
        rows=self.controls();rows.append(self.row(11,'random',0,infeasible=True));rows.append(self.row(11,'confirmation',0))
        state=self.state(rows);self.assertEqual(state['seeds']['11']['status'],'completed_no_improvement')
        self.assertEqual(state['seeds']['11']['confirmed_random_improvement'],0.0)

    def test_exact_prefix_and_proposal_byte_identity_reject_reordering(self):
        rows=self.controls();rows.append(self.row(11,'random',0,self.orders['full_orders']['11'][1]))
        with self.assertRaisesRegex(ValueError,'prefix'):self.state(rows)
        changed=deepcopy(self.orders);changed['full_orders']['11'].reverse()
        self.f.write('proposals.json',json.dumps(changed));plan=deepcopy(self.plan);plan['proposal_lock']=c._bound(self.root/'proposals.json')
        with self.assertRaisesRegex(ValueError,'Proposal bytes'):s.validate_random_history(self.root,self.f.context,plan,[])

    def test_no_cross_seed_free_control_or_old_HME(self):
        rows=[self.row(11,'random',0,s.HME)]
        with self.assertRaisesRegex(ValueError,'Fresh seed controls'):self.state(rows)
        rows=self.controls();foreign=deepcopy(rows[0]);foreign['science_binding']['seed']=29
        with self.assertRaises(ValueError):self.state(rows+[foreign])

    def test_HHH_valid_infeasible_continues_but_incomplete_control_stops(self):
        rows=[self.row(11,'fresh_control',0),self.row(11,'fresh_control',1,infeasible=True)]
        self.f.owner_fixture(rows)
        action=s.next_random_action(self.root,self.f.context,self.plan,rows,seed=11,phase_role='search')
        self.assertEqual(action['role'],'random');self.assertEqual(action['index'],0)
        rows[1]['synthesis_execution']['terminal']=False
        with self.assertRaisesRegex(ValueError,'observation_pending'):self.state(rows)

    def local_failure(self,index):
        row=self.row(11,'random',index);row['measurement']=None;row['proof_execution']=None;row['preservation']=None
        ex=row['synthesis_execution'];ex.update(execution_status='tool_error',exit_code=1)
        directory=Path(ex['output_dir']);raw=json.loads((directory/'state.json').read_text());raw['returncode']=1;atomic_json(directory/'state.json',raw)
        (directory/'stdout.log').write_text('SYNTEST-1 configuration-local SOFTWARE FIXTURE\n')
        values=[{'path':'fixture_input','sha256':'a'*64,'actual_sha256':'a'*64}]
        atomic_json(directory/'input_before.json',values);atomic_json(directory/'input_after.json',values)
        self.f.write('local_rules.json',json.dumps({'schema':'sha256_configuration_local_failures_v1','frozen_before_first_trial_utc':1700000000,
            'rules':[{'stage':'synthesis','scope':'configuration_local','native_exact_line':'SYNTEST-1 configuration-local SOFTWARE FIXTURE'}]}))
        self.f.context['configuration_local_failure_rules']=c._bound(self.root/'local_rules.json')
        return row

    def test_two_terminal_local_failures_stop_valid_infeasible_resets(self):
        rows=self.controls()+[self.local_failure(0),self.local_failure(1)]
        state=self.state(rows);self.assertEqual(state['seeds']['11']['stop_reason'],'consecutive_terminal_tool_failures_stop=2')
        with self.assertRaisesRegex(ValueError,'after terminal'):self.state(rows+[self.row(11,'random',2)])
        rows=self.controls()+[self.local_failure(0),self.row(11,'random',1,infeasible=True),self.local_failure(2)]
        state=self.state(rows);self.assertIsNone(state['seeds']['11']['stop_reason']);self.assertEqual(state['seeds']['11']['consecutive_terminal_failures'],1)

    def test_unknown_tool_error_and_proof_failure_not_infeasible(self):
        rows=self.controls()+[self.local_failure(0)]
        (Path(rows[-1]['synthesis_execution']['output_dir'])/'stdout.log').write_text('unknown native failure\n')
        with self.assertRaisesRegex(ValueError,'unknown or shared'):self.state(rows)
        rows=self.controls()+[self.row(11,'random',0)]
        original=c._proof
        def failed(root,receipt,*args):
            out=original(root,receipt,*args)
            if 'r%d'%self.serial in str(receipt['log']['path']):out.update(qualified=False,preservation_status='mismatch',credible_counterexample=True)
            return out
        with patch.object(c,'_proof',side_effect=failed):
            state=self.state(rows)
        self.assertEqual(state['seeds']['11']['stop_reason'],'preservation_failed')

    def test_one_confirmation_no_second_best_or_later_seed_retry(self):
        rows=self.controls()+[self.row(11,'random',0,area=99)]
        rows.append(self.row(11,'confirmation',0,rows[-1]['configuration'],area=102))
        state=self.state(rows);self.assertEqual(state['seeds']['11']['stop_reason'],'winner_unconfirmed')
        self.assertEqual(state['seeds']['11']['returned_status'],'fallback_verified_control')
        for extra in (self.row(11,'confirmation',0),self.row(29,'fresh_control',0)):
            with self.assertRaises(ValueError):self.state(rows+[extra])

    def test_confirmation_artifact_uses_its_own_metrics_and_control_denominator(self):
        rows=self.controls();rows[1]['measurement']['mapped_standard_cell_area']=99.99
        rows.append(self.row(11,'random',0,area=99.98));rows.append(self.row(11,'confirmation',0,rows[-1]['configuration'],area=99.99))
        state=self.state(rows);seed=state['seeds']['11']
        self.assertEqual(seed['confirmed_selection']['measurement']['mapped_standard_cell_area'],99.99)
        self.assertEqual(seed['returned_status'],'fallback_verified_control');self.assertEqual(seed['confirmed_random_improvement'],0)

    def test_three_seeds_with_attempts_and_confirmation_complete_no_improvement(self):
        rows=[]
        for seed in (11,29,47):rows+=self.controls(seed)+[self.row(seed,'random',0,infeasible=True),self.row(seed,'confirmation',0)]
        state=self.state(rows);self.assertEqual(state['random_campaign_status'],'complete')
        self.assertTrue(all(v['status']=='completed_no_improvement' for v in state['seeds'].values()))

    def test_disk_labels_cannot_mint_execution_capability(self):
        with self.assertRaises(ValueError):runner.run_campaign(self.root,c._bound(self.root/'science_context.json'),c._bound(self.root/'random_plan.json'),{},self.root,capability={'publisher_returned':True})


if __name__=='__main__':unittest.main()
