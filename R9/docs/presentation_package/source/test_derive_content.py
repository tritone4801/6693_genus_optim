"""Reporting checks on a copied immutable actual snapshot; no native work."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import derive_content as d

SNAPSHOT=d.ROOT/'results/epoch2/analysis/20261028T202635.860548Z'

class SnapshotContentTests(unittest.TestCase):
    def setUp(self):
        # The content builder needs a directory inside R9 to retain source paths.
        self.tmp=tempfile.TemporaryDirectory(dir=d.ROOT/'docs/presentation_package/.build',prefix='content_test_')
        self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)
        for name in ('evidence_index.json','trial_results.csv','mapping_classes.csv','cost_breakdown.csv'):
            shutil.copyfile(SNAPSHOT/name,self.path/name)

    def test_exact_snapshot_baselines_and_pending_unknowns(self):
        result=d.derive(self.path);self.assertEqual(result['current_results']['selected_recipe'],'MME')
        table=result['slides'][6]['table'];self.assertEqual(len(table),6)
        self.assertEqual(table[4],['B04 / MME','1304.25390','8296','0.0','518.240'])
        self.assertEqual(table[5],['B05 / MME','pending','unknown','unknown','unknown'])
        self.assertIsNone(result['current_results']['confirmed_gain_fraction'])
        self.assertEqual(result['status_label'],'INTERIM RESEARCH PRESENTATION')
        self.assertEqual(result['current_results']['historical_qualification_attempts'],2)
        self.assertIn('2 new + 2 old',result['slides'][-1]['table'][1][2])

    def test_final_label_cannot_override_running_snapshot(self):
        with self.assertRaisesRegex(ValueError,'Final presentation requires'):d.derive(self.path,final=True)

    def test_newer_explicit_snapshot_updates_b05_and_preserves_candidate_pending(self):
        result=d.derive(d.ROOT/'results/epoch2/analysis/20261028T203222.302898Z')
        self.assertEqual(result['slides'][6]['table'][5],['B05 / MME','1304.25390','8296','0.0','518.136'])
        self.assertEqual(result['current_results']['candidate_attempts'],1)
        self.assertEqual(result['current_results']['accepted_candidates'],0)
        self.assertIn('pending: 1',result['slides'][10]['lead'])
        self.assertIsNone(result['current_results']['confirmed_gain_fraction'])

    def test_mechanism_requires_sources_in_the_selected_snapshot(self):
        index=d.load(self.path/'evidence_index.json')
        for item in index['inputs']:
            if item['path'].endswith('B_02_trial/native/final.v'):item['sha256']='0'*64
        (self.path/'evidence_index.json').write_text(json.dumps(index),encoding='utf-8')
        result=d.derive(self.path);self.assertNotEqual(result['slides'][8]['kind'],'mechanism')
        self.assertNotIn('B01_B02_observations.json',[Path(x['path']).name for x in result['input_files']])

    def test_snapshot_counts_and_epoch_are_required(self):
        index=d.load(self.path/'evidence_index.json');index['attempt_count']+=1
        (self.path/'evidence_index.json').write_text(json.dumps(index),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'count differs'):d.derive(self.path)
        index['current_epoch_id']='r9_1_epoch1'
        (self.path/'evidence_index.json').write_text(json.dumps(index),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'epoch2'):d.derive(self.path)

    def test_completed_screening_table_and_three_recipe_crosses(self):
        result=d.derive(d.ROOT/'results/epoch2/analysis/20261028T230915.835754Z')
        matrix=next(s for s in result['slides'] if s['kind']=='factorial_results')
        self.assertIn('16/16',matrix['lead'])
        self.assertEqual(matrix['table'][3][4],'1303.56864\n1F 0I 0X 0P')
        cross=next(s for s in result['slides'] if s['kind']=='recipe_results')
        self.assertEqual(cross['table'][3],['HHE','1311.15024','1313.43930','+2.28906','1/0/0/0; 1/0/0/0'])
        self.assertIsNone(result['current_results']['confirmed_gain_fraction'])
        self.assertEqual(len(result['slides']),13)

    def test_early_snapshot_does_not_read_future_results(self):
        result=d.derive(self.path)
        matrix=next(s for s in result['slides'] if s['kind']=='factorial_results')
        self.assertEqual(matrix['table'][1][1],'N/A\n2F 0I 0X 1P')
        self.assertEqual(matrix['table'][3][4],'N/A\n0F 0I 0X 0P')
        cross=next(s for s in result['slides'] if s['kind']=='recipe_results')
        self.assertEqual(cross['table'][3][2],'N/A')
        physical=next(s for s in result['slides'] if s['kind']=='physical_results')
        self.assertEqual(physical['table'][1][1:4],['unknown','unknown','unknown'])

if __name__=='__main__':unittest.main()
