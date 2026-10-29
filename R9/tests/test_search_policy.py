import importlib.util
import copy
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / (name + '.py'))
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value
build = module('build_catalog').build_catalog
choose = module('select_next').select
build_new = module('build_catalog').build_r9_1_catalog

class SearchPolicyTests(unittest.TestCase):
    def setUp(self): self.catalog = build()
    def row(self, action, status='valid_feasible', area=1300):
        return {'action_id': action, 'status': status, 'library_area': area, 'complete_wall_s': 600, 'independently_validated': True}
    def initial(self):
        return [self.row('original__MMM', area=1305), self.row('original__MME', area=1304), self.row('original__HHE', area=1306)]
    def test_exact_domain_and_shared_initialization(self):
        self.assertEqual(len(self.catalog['actions']), 48)
        self.assertEqual(len({row['action_id'] for row in self.catalog['actions']}), 48)
        for method in ['random', 'structured_local']:
            self.assertEqual(choose(self.catalog, [], method, 11)['action_id'], 'original__MMM')
    def test_random_without_replacement_and_seed_changes_order(self):
        def trajectory(seed):
            history = self.initial(); order=[]
            while True:
                action=choose(self.catalog, history, 'random', seed)['action_id']
                if action is None: break
                order.append(action); history.append(self.row(action))
            return order
        first=trajectory(11)
        self.assertEqual(first, trajectory(11)); self.assertNotEqual(first, trajectory(29))
        self.assertEqual(len(set(first)), 45)
    def test_screen_uses_strongest_original_recipe(self):
        self.assertEqual(choose(self.catalog, self.initial(), 'structured_local', 11)['action_id'], 'bool_factored__MME')
    def test_failure_costs_and_incomplete_stop(self):
        history=self.initial()+[self.row('w_balanced__MME','timeout')]
        self.assertEqual(choose(self.catalog,history,'random',11)['trial_wall_sum_s'],2400)
        history[-1]['status']='incomplete'
        self.assertIsNone(choose(self.catalog,history,'random',11)['action_id'])
    def test_no_feasible_baseline_stops_both_policies(self):
        history=self.initial()
        for row in history: row['status']='valid_infeasible'
        for method in ['random','structured_local']:
            self.assertIsNone(choose(self.catalog,history,method,11)['action_id'])
    def test_reject_untrusted_or_nan_history(self):
        history=self.initial(); history[0]['independently_validated']=False
        with self.assertRaises(ValueError): choose(self.catalog,history,'random',11)
    def test_reject_mutated_catalog_and_foreign_initialization(self):
        catalog=copy.deepcopy(self.catalog); catalog['shared_initial_actions'][0]='outside_domain'
        with self.assertRaises(ValueError): choose(catalog,[],'random',11)
        body={k:v for k,v in catalog.items() if k!='catalog_sha256'}
        catalog['catalog_sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        with self.assertRaises(ValueError): choose(catalog,[],'random',11)
        history=self.initial(); history[0]['library_area']=float('nan')
        with self.assertRaises(ValueError): choose(self.catalog,history,'random',11)
    def test_never_uses_future_results(self):
        history=self.initial(); proposal=choose(self.catalog,history,'structured_local',11)
        self.assertEqual(proposal,choose(self.catalog,history,'structured_local',11))
        self.assertEqual(proposal['owner_elapsed_s'],None)

class R91CatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = build_new()

    def rehash(self):
        body = {k:v for k,v in self.catalog.items() if k != 'catalog_sha256'}
        self.catalog['catalog_sha256'] = hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()

    def checked(self):
        for row in self.catalog['variants']:
            row['qualification']['locally_checked'] = True
        self.rehash()

    def initial(self):
        return [{'action_id':'original__'+recipe, 'status':'valid_feasible',
                 'library_area':1300+i, 'complete_wall_s':600, 'independently_validated':True}
                for i,recipe in enumerate(('MMM','MME','HHE'))]

    def test_structural_domain_is_distinct_and_not_admitted(self):
        self.assertEqual(len(self.catalog['variants']), 19)
        self.assertEqual(len(self.catalog['actions']), 57)
        rotate = next(v for v in self.catalog['variants'] if v['candidate_id'] == 'rotate16')
        self.assertEqual(rotate['proof_scope'], 'full_top_sequential')
        self.assertFalse(rotate['qualification']['native_proof_qualified'])
        self.assertFalse(rotate['qualification']['admitted'])
        self.assertEqual(choose(self.catalog, [], 'structured_local', 11)['action_id'], 'original__MMM')

    def test_unchecked_candidates_are_not_proposed(self):
        proposal = choose(self.catalog, self.initial(), 'structured_local', 11)
        self.assertIsNone(proposal['action_id'])
        self.assertEqual(proposal['reason'], 'local_qualification_required')

    def test_six_pilot_then_explicit_branch(self):
        self.checked()
        history = self.initial()
        for name in ['bool_factored','t1_balanced','w_balanced','w_decoded','rotate16','all_same_state']:
            proposal = choose(self.catalog, history, 'structured_local', 11)
            self.assertEqual(proposal['action_id'], name+'__MMM')
            history.append(dict(self.initial()[0], action_id=proposal['action_id']))
        self.assertEqual(choose(self.catalog, history, 'structured_local', 11)['reason'], 'pilot_complete_branch_decision_required')
        next_action = choose(self.catalog, history, 'structured_local', 11, 'same_state_factorial')['action_id']
        self.assertTrue(next_action.endswith('__MMM'))
        self.assertNotIn(next_action, {h['action_id'] for h in history})

    def test_structural_same_state_masquerade_rejected(self):
        rotate = next(v for v in self.catalog['variants'] if v['candidate_id'] == 'rotate16')
        rotate['proof_scope'] = 'same_state'
        self.rehash()
        with self.assertRaisesRegex(ValueError, 'masquerades'):
            choose(self.catalog, [], 'structured_local', 11)

    def test_offline_native_admission_claim_refused(self):
        self.catalog['variants'][0]['qualification']['admitted'] = True
        self.rehash()
        with self.assertRaisesRegex(ValueError, 'qualification'):
            choose(self.catalog, [], 'structured_local', 11)

    def test_unregistered_random_comparison_refused(self):
        with self.assertRaisesRegex(ValueError, 'not enabled'):
            choose(self.catalog, [], 'random', 11)


if __name__ == '__main__': unittest.main()
