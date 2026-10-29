"""Synthetic planning tests: no EDA, no native admission, no research results."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import r9_campaign as campaign
from tools.build_catalog import build_r9_1_catalog
from test_completion import CampaignFixture


def h(value):
    return hashlib.sha256(value.encode()).hexdigest()


class PlannerFixture:
    def __init__(self):
        self.catalog = build_r9_1_catalog()
        for variant in self.catalog['variants']:
            variant['qualification']['locally_checked'] = True
        body = {k:v for k,v in self.catalog.items() if k != 'catalog_sha256'}
        self.catalog['catalog_sha256'] = hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.contract = {'owner_id':'o', 'campaign_id':'c', 'epoch_id':'e', 'frozen_at':900,
            'content':{'producer_sha256':h('p'),'catalog_sha256':self.catalog['catalog_sha256']}, 'qualification_fixtures':{},
            'evidence_contract':{'variants':{v['candidate_id']:h(v['candidate_id']) for v in self.catalog['variants']}},
            'study_stop':{'registered_at':900,'condition_id':'pilot','kind':'bounded_screen_closed',
                          'minimum_screen_attempts':6,'required_variants':campaign.PILOT}}
        self.owner = {'owner_id':'o','campaign_id':'c','epoch_id':'e','started_at':1000,'deadline':29800,
            'status':'active','phase_windows':{'baseline':{'started_at':1000,'deadline':6400},
            'screen_and_refine':{'started_at':2000,'deadline':16400},
            'confirmation':{'started_at':3000,'deadline':8400}}}
        self.rows = []
        self.now = 1000

    def plan(self):
        return campaign.plan_rows(self.contract,self.catalog,self.rows,self.owner,self.now)

    def add(self, variant='original', recipe='MMM', phase='baseline', role='baseline', area=100, status='valid_feasible', mapping=None):
        start = max(self.now, self.owner['phase_windows'][phase]['started_at'])
        action = next(a for a in self.catalog['actions'] if a['variant_id']==variant and a['recipe_id']==recipe)
        self.rows.append({'run_id':f'r{len(self.rows):02}', 'phase':phase,'role':role,'status':status,
            'candidate':{'variant_id':variant,'sources_sha256':h(variant),'recipe_id':recipe,'recipe_sha256':action['recipe_sha256']},
            'area_library_area':area if status=='valid_feasible' else None,
            'native':{'started_at':start,'ended_at':start+10}, 'mapping':mapping})
        self.now = start + 11

    def baselines(self):
        for recipe,area in [('MMM',101),('MME',100),('HHE',102)]:
            self.add(recipe=recipe,area=area)
        self.contract['baseline_lock'] = self.plan()['baseline_lock']
        self.add(recipe='MME'); self.add(recipe='MME')
        self.now = max(self.now,2000)

    def pilot(self, improvement=False):
        for variant in campaign.PILOT:
            self.add(variant,'MME','screen_and_refine','search',area=98 if improvement and variant=='bool_factored' else 100)


class R91CampaignPlannerTests(unittest.TestCase):
    def test_initial_sequence_baseline_lock_then_exact_two_repeats(self):
        f=PlannerFixture()
        for recipe,area in [('MMM',101),('MME',100),('HHE',102)]:
            intent=f.plan()
            self.assertEqual(intent['candidate']['recipe_id'],recipe)
            self.assertEqual(intent['role'],'baseline')
            self.assertFalse(intent['native_authorization'])
            f.add(recipe=recipe,area=area)
        lock=f.plan()
        self.assertEqual(lock['action'],'persist_baseline_lock')
        self.assertEqual(lock['baseline_lock']['recipe_id'],'MME')
        f.contract['baseline_lock']=lock['baseline_lock']
        for _ in range(2):
            self.assertEqual(f.plan()['candidate']['recipe_id'],'MME')
            f.add(recipe='MME')
        f.now=2000
        self.assertEqual(f.plan()['candidate']['variant_id'],'bool_factored')

    def test_baseline_failure_never_retried_or_ignored(self):
        f=PlannerFixture(); f.add(status='tool_error')
        self.assertEqual(f.plan()['reason'],'baseline_control_unqualified_no_automatic_retry')

    def test_baseline_denominator_cannot_be_weakened(self):
        f=PlannerFixture(); f.baselines(); f.contract['baseline_lock']['recipe_id']='MMM'
        with self.assertRaisesRegex(ValueError,'denominator'): f.plan()

    def test_failed_selected_repeat_stops(self):
        f=PlannerFixture(); f.baselines(); f.rows[-1]['status']='timeout'
        self.assertEqual(f.plan()['reason'],'strict_nonpassing_selected_baseline_repeat')

    def test_six_pilot_alias_and_no_repeat_after_failed_precheck(self):
        f=PlannerFixture(); f.baselines()
        for i,variant in enumerate(campaign.PILOT):
            self.assertEqual(f.plan()['candidate']['variant_id'],variant)
            f.add(variant,'MME','screen_and_refine','search',status='proof_unknown' if i==0 else 'valid_feasible')
        decision=f.plan()
        self.assertEqual(decision['action'],'persist_branch_decision')
        self.assertEqual(decision['branch_decision']['branch'],'stop')
        self.assertEqual(decision['branch_decision']['evidence_run_ids'],[r['run_id'] for r in f.rows[5:]])
        all_spec=next(v for v in f.catalog['variants'] if v['candidate_id']=='all_same_state')['transforms']
        self.assertEqual(all_spec['w_read'],'decoded')
        self.assertEqual(all_spec['boolean'],'factored')

    def test_no_gain_close_requires_all_six_predeclared_pilot_attempts(self):
        f=PlannerFixture(); f.baselines(); f.pilot()
        f.contract['branch_decision']=f.plan()['branch_decision']
        closed=f.plan()
        self.assertEqual(closed['action'],'close_no_gain')
        self.assertTrue(closed['completion_gate_required'])
        self.assertFalse(closed['winner_confirmed']); self.assertFalse(closed['target_met'])
        self.assertEqual(len(closed['study_closure']['evidence_run_ids']),6)
        f.contract['study_stop']['registered_at']=901
        self.assertEqual(f.plan()['action'],'stop')

    def test_factorial_counts_pilot_and_stays_within_eighteen_attempts(self):
        f=PlannerFixture(); f.baselines(); f.pilot(True)
        f.contract['branch_decision']=f.plan()['branch_decision']
        self.assertEqual(f.contract['branch_decision']['branch'],'same_state_factorial')
        while True:
            intent=f.plan()
            if intent['action'] != 'run': break
            c=intent['candidate']
            f.add(c['variant_id'],c['recipe_id'],'screen_and_refine','search',area=98 if c['variant_id']=='bool_factored' else 100)
        self.assertEqual(intent['action'],'persist_winner_lock')
        screen=f.rows[5:]
        self.assertEqual(len(screen),18)
        self.assertEqual(len({(r['candidate']['variant_id'],r['candidate']['recipe_id']) for r in screen}),18)
        self.assertEqual(len({r['candidate']['variant_id'] for r in screen if r['candidate']['recipe_id']=='MME' and r['candidate']['variant_id']!='rotate16'}),15)

    def test_final_requires_three_fresh_winner_plus_one_baseline(self):
        f=PlannerFixture(); f.baselines(); f.pilot(True)
        f.contract['branch_decision']={'branch':'stop','baseline_recipe':'MME','evidence_run_ids':[r['run_id'] for r in f.rows[5:]]}
        f.contract['winner_lock']=f.plan()['winner_lock']; f.now=3000
        for _ in range(3):
            intent=f.plan()
            self.assertEqual(intent['role'],'confirmation')
            self.assertEqual(intent['candidate']['variant_id'],'bool_factored')
            f.add('bool_factored','MME','confirmation','confirmation',area=98)
        intent=f.plan(); self.assertEqual(intent['role'],'baseline')
        f.add('original','MME','confirmation','baseline')
        self.assertEqual(f.plan()['action'],'complete_gate')

    def test_final_failure_does_not_allow_replacement_confirmation(self):
        f=PlannerFixture(); f.baselines(); f.pilot(True)
        f.contract['branch_decision']={'branch':'stop','baseline_recipe':'MME','evidence_run_ids':[r['run_id'] for r in f.rows[5:]]}
        f.contract['winner_lock']=f.plan()['winner_lock']; f.now=3000
        f.add('bool_factored','MME','confirmation','confirmation',status='timeout')
        self.assertEqual(f.plan()['reason'],'strict_nonpassing_comparable_confirmation_no_automatic_retry')

    def test_fresh_phase_and_owner_reserve_guard(self):
        f=PlannerFixture(); f.owner['phase_windows'].pop('baseline')
        self.assertEqual(f.plan()['action'],'enter_phase')
        f=PlannerFixture(); f.now=5301
        self.assertEqual(f.plan()['reason'],'phase_or_owner_execution_allowance_exhausted')
        f=PlannerFixture(); f.owner['status']='closed'
        self.assertEqual(f.plan()['reason'],'owner_not_active_cannot_reopen')

    def test_refinement_time_limit_preserves_observed_winner_for_new_c_phase(self):
        f=PlannerFixture();f.baselines();f.pilot(True)
        f.contract['branch_decision']=f.plan()['branch_decision']
        f.now=15200
        f.owner['phase_windows'].pop('confirmation')
        result=f.plan()
        self.assertEqual(result['action'],'persist_winner_lock')
        self.assertEqual(result['expansion_stop']['reason'],'phase_or_owner_execution_allowance_exhausted')
        self.assertEqual(len(f.rows),11)
        f.contract['winner_lock']=result['winner_lock']
        self.assertEqual(f.plan()['action'],'enter_phase')
        self.assertEqual(f.plan()['phase'],'confirmation')

    def test_incomplete_pilot_time_limit_cannot_be_closed_as_no_gain(self):
        f=PlannerFixture();f.baselines()
        for variant in campaign.PILOT[:-1]:
            f.add(variant,'MME','screen_and_refine','search',area=98)
        f.now=15200
        self.assertEqual(f.plan()['action'],'stop')
        self.assertNotIn('study_closure',f.plan())
        self.assertNotIn('winner_lock',f.plan())

    def test_finished_pilot_budget_stop_allows_only_predeclared_no_gain(self):
        f=PlannerFixture();f.baselines();f.pilot()
        # A mapped difference can justify expansion without an area improvement.
        f.contract['branch_decision']={'branch':'same_state_factorial','baseline_recipe':'MME',
                                      'evidence_run_ids':[r['run_id'] for r in f.rows[5:]]}
        f.now=15200
        self.assertEqual(f.plan()['action'],'close_no_gain')
        f.contract['study_stop']['minimum_screen_attempts']=7
        self.assertEqual(f.plan()['action'],'stop')

    def test_structural_proof_cost_can_stop_expansion_without_losing_winner(self):
        f=PlannerFixture();f.baselines();f.pilot()
        structural=next(r for r in f.rows if r['candidate']['variant_id']=='rotate16')
        structural['area_library_area']=98
        structural['native']['stages']=[{'name':'precheck','elapsed_s':2800}]
        f.contract['branch_decision']=f.plan()['branch_decision']
        result=f.plan()
        self.assertEqual(result['action'],'persist_winner_lock')
        self.assertEqual(result['expansion_stop']['reason'],'structural_proof_budget_cannot_cover_another_bounded_trial')

    def test_new_phase_does_not_reset_owner_reserve_or_cleanup_allowance(self):
        f=PlannerFixture();f.owner['phase_windows'].pop('baseline')
        f.now=f.owner['deadline']-600-1260
        self.assertEqual(f.plan()['action'],'stop')
        f.now-=1
        self.assertEqual(f.plan()['action'],'enter_phase')

    def test_local_qualification_required_before_trial(self):
        f=PlannerFixture(); f.baselines()
        row=next(v for v in f.catalog['variants'] if v['candidate_id']=='bool_factored')
        row['qualification']['locally_checked']=False
        body={k:v for k,v in f.catalog.items() if k!='catalog_sha256'}
        f.catalog['catalog_sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        f.contract['content']['catalog_sha256']=f.catalog['catalog_sha256']
        self.assertEqual(f.plan()['reason'],'candidate_local_qualification_missing')

    def test_ledger_dropped_operation_forces_reconciliation(self):
        with tempfile.TemporaryDirectory() as temp:
            f=CampaignFixture(temp)
            rows=campaign.validate_history(f.contract,f.receipts[:-1],f.ledger,temp,allow_synthetic=True)
            self.assertIsNone(rows)

    def test_raw_receipts_drive_the_locked_three_plus_one_sequence(self):
        with tempfile.TemporaryDirectory() as temp:
            f=CampaignFixture(temp);catalog=PlannerFixture().catalog
            f.contract['content']['catalog_sha256']=catalog['catalog_sha256']
            f.contract['evidence_contract']['variants']['bool_factored']=f.contract['evidence_contract']['variants'].pop('candidate1')
            recipes={a['recipe_id']:a['recipe_sha256'] for a in catalog['actions']}
            f.contract['evidence_contract']['recipes']=recipes
            for receipt in f.receipts:
                candidate=receipt['candidate']
                if candidate['variant_id']=='candidate1':candidate['variant_id']='bool_factored'
                candidate['recipe_sha256']=recipes[candidate['recipe_id']]
                receipt['native']['content']=copy.deepcopy(f.contract['content'])
                receipt['native']['proof_precheck']['cache_key']=campaign.completion.precheck_key(
                    {'sha256':receipt['proof']['golden_sources_sha256']},
                    {'sha256':candidate['sources_sha256']},f.contract['content'])
                f.refresh(receipt)
            f.contract['winner_lock']['candidate']=copy.deepcopy(f.receipts[5]['candidate'])
            f.contract['winner_lock']['content']=copy.deepcopy(f.contract['content'])
            owner=copy.deepcopy(f.owner);owner['status']='active'
            owner['phase_windows']['confirmation'].pop('ended_at')
            for count,role in [(6,'confirmation'),(7,'confirmation'),(8,'confirmation'),(9,'baseline')]:
                receipts=f.receipts[:count];ids={r['run_id'] for r in receipts}
                ledger=[event for event in f.ledger if event['run_id'] in ids]
                next_step=campaign.next_intent(f.contract,catalog,receipts,ledger,owner,2100,temp,allow_synthetic=True)
                self.assertEqual(next_step['action'],'run',next_step)
                self.assertEqual(next_step['role'],role)
                self.assertFalse(next_step['target_met'])
            last=campaign.next_intent(f.contract,catalog,f.receipts,f.ledger,owner,2100,temp,allow_synthetic=True)
            self.assertEqual(last['action'],'complete_gate')
            # The same fully checked evidence is accepted by the independent
            # gate only as explicitly synthetic test material.
            checked=f.evaluate()
            self.assertEqual(checked['evaluated_status'],'complete_target_met',checked)
            self.assertFalse(checked['native_completion_claim_permitted'])

    def test_tampered_raw_evidence_rejected_before_proposal(self):
        with tempfile.TemporaryDirectory() as temp:
            f=CampaignFixture(temp)
            artifact=next(a for a in f.receipts[0]['native']['artifacts'] if a['kind']=='final_netlist')
            (Path(temp)/artifact['path']).write_text('modified')
            with self.assertRaisesRegex(ValueError,'changed artifact'):
                campaign.validate_history(f.contract,f.receipts,f.ledger,temp,allow_synthetic=True)


if __name__ == '__main__': unittest.main()
