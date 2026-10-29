"""Synthetic reporting guards only; no native runs or scientific evidence."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import research_figures as f


def row(variant='original',recipe='MMM',area=100,run='fixture'):
    return dict(run_id=run,variant_id=variant,recipe_id=recipe,sources_sha256='source_'+variant,
                recipe_sha256='recipe_'+recipe,accepted_receipt=True,terminal=True,pending=False,
                classification='valid_feasible',proof_scope='original_rtl_to_final_netlist',
                proof_status='pass',proof_normal_completion=True,area_library_area=area)


class AttributionGuards(unittest.TestCase):
    def index(self, recipe='MME'):
        return {'selection_records':{'x/baseline_lock.json':{'kind':'baseline_lock','value':{'recipe_id':'MMM'}},
              'x/winner_lock.json':{'kind':'winner_lock','value':{'candidate':{'variant_id':'candidate','recipe_id':recipe}}}}}

    def cells(self):
        return [row(),row('original','MME',98,'b'),row('candidate','MMM',95,'c'),row('candidate','MME',90,'d')]

    def test_real_sidecar_wrapper_and_difference_in_differences(self):
        result=f.attribution_table(self.cells(),self.index())
        self.assertEqual(result['baseline_recipe'],'MMM')
        # A11 - A10 - A01 + A00 = 90 - 95 - 98 + 100 = -3.
        self.assertEqual(result['interaction_library_area'],-3)
        self.assertIn('Negative I means',result['markdown'])

    def test_missing_cell_or_nonqualified_attempt_blocks_interaction(self):
        failed=row('candidate','MME',1,'failure');failed['accepted_receipt']=False
        for rows in (self.cells()[:-1],self.cells()+[failed]):
            result=f.attribution_table(rows,self.index())
            self.assertIsNone(result['interaction_library_area'])
            self.assertFalse(result['cells']['variant_selected']['valid'])

    def test_pending_and_mixed_source_identity_are_not_valid_cells(self):
        for change in ({'pending':True},{'sources_sha256':'changed'}):
            second=row(run='second');second.update(change)
            result=f.aggregate([row(),second]);self.assertFalse(result['valid'])
            self.assertEqual(result['attempt_count'],2)

    def test_median_repeat_range_and_all_count(self):
        result=f.aggregate([row(area=100),row(area=101,run='b'),row(area=104,run='c')])
        self.assertEqual((result['median'],result['minimum'],result['maximum']),(101,100,104))
        self.assertEqual(result['counts'],dict(F=3,I=0,X=0,P=0))

    def test_same_recipe_cannot_claim_interaction(self):
        result=f.attribution_table(self.cells(),self.index('MMM'))
        self.assertIsNone(result['interaction_library_area'])

    def test_crossed_identity_change_blocks_interaction(self):
        rows=self.cells();rows[-1]['sources_sha256']='different_candidate_source'
        result=f.attribution_table(rows,self.index())
        self.assertTrue(all(c['valid'] for c in result['cells'].values()))
        self.assertIsNone(result['interaction_library_area'])

    @unittest.skipUnless(f.os.name=='nt','Windows/WSL path interoperability')
    def test_wsl_reference_interpretation(self):
        self.assertEqual(f.local_path('/mnt/d/Cadence_projects/R9'),Path('D:/Cadence_projects/R9'))

    def test_no_confirmed_winner_no_delta_figure(self):
        self.assertIsNone(f.confirmed_delta([],[],{'published_completion':{'status':'complete_no_gain','winner_confirmed':False}},Path('.')))

    def test_unclosed_or_unqualified_confirmation_rejected(self):
        completion={'status':'complete_below_target','winner_confirmed':True,'all_costs_final':True,
                    'checked_artifact_bytes':True,'baseline':{'run_ids':['a']},'winner':{'run_ids':['b']}}
        index={'published_completion':completion,'owner_ledger_valid':True}
        with self.assertRaises(ValueError):f.confirmed_delta([],[],index,Path('.'))
        index['owner_ended_at']=100
        with self.assertRaises(ValueError):f.confirmed_delta([],[],index,Path('.'))


if __name__=='__main__':unittest.main()
