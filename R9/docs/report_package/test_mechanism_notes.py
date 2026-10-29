"""Ensure later mechanism prose cannot leak into an earlier evidence snapshot."""
import copy
import csv
import json
from pathlib import Path
import unittest

from mechanism_notes import build_mechanism_notes

ROOT=Path(__file__).resolve().parents[2]


def snapshot(name):
    path=ROOT/'results/epoch2/analysis'/name
    index=json.loads((path/'evidence_index.json').read_text())
    with (path/'trial_results.csv').open(encoding='utf-8-sig',newline='') as f:
        return index,list(csv.DictReader(f))


class SnapshotScope(unittest.TestCase):
    def test_no_accepted_pair_reads_no_derived_data(self):
        result=build_mechanism_notes({'current_epoch_id':'epoch'},[],Path('not_a_real_data_directory'))
        self.assertEqual(result['markdown'],'');self.assertFalse(result['input_files'])

    def test_earlier_snapshot_omits_later_pilot(self):
        index,rows=snapshot('20261028T200809.737472Z')
        result=build_mechanism_notes(index,rows,ROOT)
        self.assertIn('K[5]',result['markdown']);self.assertNotIn('E01',result['markdown'])
        self.assertFalse(any('B02_E01' in f['path'] for f in result['input_files']))

    def test_accepted_pilot_adds_measured_note(self):
        index,rows=snapshot('20261028T204057.266673Z')
        result=build_mechanism_notes(index,rows,ROOT)
        self.assertIn('+0.77274',result['markdown']);self.assertIn('a_reg[31]',result['markdown'])
        self.assertEqual(len(result['native_sources']),9)
        self.assertNotIn('E02',result['markdown']);self.assertNotIn('E03',result['markdown'])
        self.assertFalse(any('B02_E02' in f['path'] or 'B02_E03' in f['path'] for f in result['input_files']))

    def test_intermediate_arithmetic_snapshot_omits_future_pilot(self):
        index,rows=snapshot('20261028T204957.999579Z')
        result=build_mechanism_notes(index,rows,ROOT)
        self.assertIn('E02/t1_balanced',result['markdown']);self.assertNotIn('E03',result['markdown'])
        self.assertFalse(any('B02_E03' in f['path'] for f in result['input_files']))

    def test_both_arithmetic_notes_are_compact_and_bound(self):
        index,rows=snapshot('20261028T205851.936347Z')
        result=build_mechanism_notes(index,rows,ROOT);note=result['paragraphs'][-1]
        self.assertIn('0.18954',note);self.assertIn('0.40824',note)
        self.assertIn('1,806 flip-flops unchanged',note)
        self.assertLessEqual(len(note.split()),90)
        paths=[f['path'].replace('\\','/') for f in result['input_files']]
        for pilot in ('E02','E03'):
            for file in ('observations.json','arithmetic_examples.json'):
                self.assertTrue(any(p.endswith('B02_'+pilot+'/'+file) for p in paths))
        self.assertEqual(len(result['native_sources']),15)
        changed=copy.deepcopy(index)
        next(r for r in changed['inputs'] if r.get('path','').endswith('r9_8e264167d86f_E_03_trial/native/final.v'))['binding_verified']=False
        with self.assertRaises(ValueError):build_mechanism_notes(changed,rows,ROOT)

    def test_nonaccepted_pilot_or_changed_binding_cannot_supply_note(self):
        index,rows=snapshot('20261028T204057.266673Z')
        altered=copy.deepcopy(rows)
        next(r for r in altered if r['run_id'].endswith('E_01'))['accepted_receipt']='false'
        self.assertNotIn('E01',build_mechanism_notes(index,altered,ROOT)['markdown'])
        changed=copy.deepcopy(index)
        next(r for r in changed['inputs'] if r.get('path','').endswith('r9_8e264167d86f_E_01_trial/leaf_areas.json'))['sha256']='0'*64
        with self.assertRaises(ValueError):build_mechanism_notes(changed,rows,ROOT)

    def test_settled_structural_failure_is_explained_without_claiming_equivalence(self):
        index,rows=snapshot('20261028T210913.203567Z')
        result=build_mechanism_notes(index,rows,ROOT)
        self.assertIn('576 non-equivalent internal state bits',result['markdown'])
        self.assertIn('59.098-second cost',result['markdown'])
        self.assertIn('do not establish full-top sequential equivalence',result['markdown'])
        self.assertTrue(any(r['kind']=='precheck_log' for r in result['native_sources']))
        earlier,old_rows=snapshot('20261028T210816.631961Z')
        self.assertNotIn('576 non-equivalent',build_mechanism_notes(earlier,old_rows,ROOT)['markdown'])
        changed=copy.deepcopy(index)
        next(r for r in changed['inputs'] if r.get('kind')=='precheck_log'
             and 'E_05_trial' in r['path'])['binding_verified']=False
        with self.assertRaises(ValueError):build_mechanism_notes(changed,rows,ROOT)

    def test_best_screening_trace_and_actual_recipe_crosses_are_snapshot_bound(self):
        index,rows=snapshot('20261028T230915.835754Z')
        result=build_mechanism_notes(index,rows,ROOT)
        self.assertIn('saving 0.58320 in core logic and 0.10206 in constants',result['markdown'])
        self.assertIn('MMM adds 0.23328',result['markdown'])
        self.assertIn('1313.43930 area and 8510 leaves',result['markdown'])
        self.assertIn('cannot be interpreted as the external wrapper alone',result['markdown'])
        changed=copy.deepcopy(index)
        next(r for r in changed['inputs'] if r.get('kind')=='final_netlist' and 'E_18_trial' in r['path'])['binding_verified']=False
        with self.assertRaises(ValueError):build_mechanism_notes(changed,rows,ROOT)
        earlier,old_rows=snapshot('20261028T221331.534760Z')
        old=build_mechanism_notes(earlier,old_rows,ROOT)
        self.assertNotIn('E13 combines',old['markdown'])
        self.assertNotIn('HHE maps',old['markdown'])
        self.assertFalse(any('B02_E13' in f['path'] or 'B02_E18' in f['path'] for f in old['input_files']))


if __name__=='__main__':unittest.main()
