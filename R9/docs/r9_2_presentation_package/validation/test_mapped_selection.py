"""Focused synthetic selection checks; no native evidence or artifact export."""
import importlib.util
import json
from pathlib import Path
import unittest

SOURCE=Path(__file__).resolve().parents[1]/'source/derive_content.py'
spec=importlib.util.spec_from_file_location('r9_2_deck_selection_test',SOURCE)
deck=importlib.util.module_from_spec(spec);spec.loader.exec_module(deck)


class MappedSelection(unittest.TestCase):
    def setUp(self):
        self.model={'epoch_id':'r9_2_unit','trials':[],'mapping_classes':[],
                    'confirmation':{'winner_confirmed':False}}
        self.catalog={'screen_order':list(deck.report.CANDIDATES[1:])}
        self.add('b0','original','MME',100,phase='baseline')
        for i,v in enumerate(self.catalog['screen_order']):
            self.add('e'+str(i),v,'MME',110+i)
        self.add('late_extension','round_fused_wrapper_onehot','HHE',80)
    def add(self,run,variant,recipe,area,phase='screen_and_refine'):
        trial={'run_id':run,'variant_id':variant,'recipe_id':recipe,'phase':phase,
               'epoch_id':'r9_2_unit','historical':'false','eligible_current_epoch':'true',
               'accepted_receipt':'true','classification':'valid_feasible','proof_status':'pass',
               'area_library_area':str(area),'started_at':str(len(self.model['trials'])+1)}
        histogram={'DFF_example':4,'FAx1_example':2,'OTHER':3,'not_DFF':1}
        mapping={k:trial[k] for k in ('run_id','variant_id','recipe_id','epoch_id','historical','classification')}
        mapping.update(leaf_count='10',cell_histogram_json=json.dumps(histogram),
                       cell_area_json=json.dumps({k:area*n/10 for k,n in histogram.items()}))
        self.model['trials'].append(trial);self.model['mapping_classes'].append(mapping)
        return trial
    def test_late_confirmed_winner_uses_worst_complete_comparable_cohort(self):
        self.add('fresh_original','original','MME',99,phase='confirmation')
        for run,area in [('c1',82),('c2',84),('c3',83)]:
            self.add(run,'round_fused_wrapper_onehot','HHE',area,phase='confirmation')
        self.model['confirmation']={'winner_confirmed':True,
            'winner_variant':'round_fused_wrapper_onehot','winner_recipe':'HHE',
            'winner_runs':['late_extension','c1','c2','c3']}
        result=deck.mapped_comparison(self.model,self.catalog)
        base,winner,adverse=result['samples']
        self.assertEqual(base['trial']['run_id'],'fresh_original')
        self.assertEqual(winner['trial']['run_id'],'c2')
        self.assertEqual((winner['area_library_area'],winner['delta_baseline_area']),(84,-15))
        self.assertEqual((winner['leaves'],winner['DFF_named'],winner['FAx_named']),(10,4,2))
        self.assertEqual(adverse['trial']['run_id'],'e7')
        self.assertTrue(result['joint_RTL_recipe_observation'])
        self.assertEqual(result['all_mapping_rows'],self.model['mapping_classes'])
    def test_unconfirmed_screening_and_failed_pilot_window(self):
        # A failed first pilot consumes its slot. A later observation must not
        # enter the pilot window merely because the first one did not qualify.
        self.model['trials'][1].update(classification='failed',accepted_receipt='false',proof_status='fail')
        self.add('outside_pilot','wrapper_flat','MME',999)
        historical=self.add('historical_low','round_csa_t1','MME',1)
        historical['historical']='true'
        result=deck.mapped_comparison(self.model,self.catalog)
        self.assertEqual(result['samples'][1]['role'],'screening_minimum_unconfirmed')
        self.assertEqual(result['samples'][1]['trial']['run_id'],'late_extension')
        self.assertEqual(result['samples'][2]['trial']['run_id'],'e7')
    def test_missing_exact_mapping_never_substitutes_another_run(self):
        self.model['mapping_classes']=[r for r in self.model['mapping_classes'] if r['run_id']!='late_extension']
        selected=deck.mapped_comparison(self.model,self.catalog)['samples'][1]
        self.assertEqual(selected['trial']['run_id'],'late_extension')
        self.assertIsNone(selected['mapping']);self.assertIsNone(selected['area_library_area'])
    def test_inconsistent_histogram_totals_fail_closed(self):
        self.model['mapping_classes'][0]['leaf_count']='9'
        with self.assertRaisesRegex(ValueError,'totals differ'):
            deck.mapped_comparison(self.model,self.catalog)


if __name__=='__main__':unittest.main(verbosity=2)
