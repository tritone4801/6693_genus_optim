"""Synthetic persisted finalization shape; never writes actual reports or runs EDA."""
import copy
import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from genus_random.reporting import _seed
from genus_random.plotting import run_export


PROJECT = Path(__file__).resolve().parents[1]


class ReplayReceiptIntegrationTests(unittest.TestCase):
    def test_standalone_png_pdf_from_explicit_software_fixture(self):
        runtime = json.loads((PROJECT / 'config/reporting_runtime.json').read_text(encoding='utf-8'))
        if runtime.get('mode') == 'linux_project_python' and os.name != 'posix':
            self.skipTest('The frozen project-local plotting interpreter is native Linux; run this case in WSL')
        with tempfile.TemporaryDirectory(dir=PROJECT / 'tests', prefix='.plotting_fixture_') as folder:
            root = Path(folder)
            data = {'software_fixture_only': True, 'baseline_area': 11, 'seeds': [
                {'seed': 11, 'charged_search_s': 120, 'timeline': [
                    {'charged_search_s': 20, 'area': 10, 'run_id': 'synthetic_a', 'role': 'reference_medium'},
                    {'charged_search_s': 80, 'area': 9, 'run_id': 'synthetic_b', 'role': 'random'}],
                 'controls': [{'charged_search_s': 20, 'area': 10, 'eligible': True}]},
                {'seed': 29, 'charged_search_s': 100, 'timeline': [], 'controls': []},
                {'seed': 47, 'charged_search_s': 110, 'timeline': [
                    {'charged_search_s': 30, 'area': 10.5, 'run_id': 'synthetic_c', 'role': 'reference_medium'}],
                 'controls': []}]}
            source = root / 'verified_area_data.json'
            source.write_text(json.dumps(data), encoding='utf-8')
            metadata = run_export(source, root / 'exports', PROJECT / 'config/reporting_runtime.json',
                                  deadline_utc=time.time() + 60)
            self.assertEqual(metadata['matplotlib'], runtime['matplotlib_version'])
            self.assertEqual(metadata['python'], runtime['python_version'])
            self.assertTrue(metadata['software_fixture_only'])
            self.assertEqual(metadata['formats'], ['png', 'pdf'])
            self.assertTrue((root / 'exports/verified_area_vs_charged_time.png').read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
            self.assertTrue((root / 'exports/verified_area_vs_charged_time.pdf').read_bytes().startswith(b'%PDF-'))
            self.assertFalse((root / 'runs').exists())
            self.assertFalse((root / 'results').exists())

    def test_campaign_direct_replay_requires_exact_qualified_artifact(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / 'tests', prefix='.reporting_fixture_') as folder:
            root = Path(folder)
            trials = root / 'results/trials'
            seeds = root / 'results/seeds'
            trials.mkdir(parents=True)
            seeds.mkdir()
            original_hash = 'a' * 64
            repeated_hash = 'b' * 64
            original = {
                'run_id': 'synthetic_original', 'seed': 11, 'role': 'random',
                'configuration': {'syn_generic_effort': 'medium', 'syn_map_effort': 'medium', 'syn_opt_effort': 'medium'},
                'elapsed_seconds': 5, 'ended_utc': 1010,
                'execution_status': 'completed', 'evidence_status': 'valid',
                'preservation_status': 'pass', 'eligible': True,
                'measurement': {
                    'mapped_standard_cell_area': 10, 'worst_setup_slack_s': 1e-12,
                    'ppa_feasible': True, 'identity_verified': True, 'coverage_complete': True,
                    'setup_violations': 0, 'max_transition_violations': 0,
                    'max_capacitance_violations': 0, 'fanout_violations': 0,
                    'artifacts': {'netlist': {'sha256': original_hash}}},
                'preservation': {'qualified': True, 'preservation_status': 'pass', 'artifact_sha256': original_hash},
                'synthesis_execution': {'accepted_before_deadline': True},
                'proof_execution': {'accepted_before_deadline': True}}
            repeat = copy.deepcopy(original)
            repeat.update(run_id='synthetic_repeat', role='clean_confirmation', ended_utc=1110)
            repeat['measurement']['artifacts']['netlist']['sha256'] = repeated_hash
            repeat['preservation']['artifact_sha256'] = repeated_hash
            for record in (original, repeat):
                (trials / (record['run_id'] + '.json')).write_text(json.dumps(record), encoding='utf-8')
            state = {'seed': 11, 'attempts': [original['run_id']], 'phase': 'finalize_11',
                     'confirmed': True, 'selected_run_id': original['run_id'],
                     'confirmation_run_id': repeat['run_id']}
            snapshot = {'phases': {'search_11': {'started_utc': 1000, 'deadline_utc': 1100},
                                   'finalize_11': {'status': 'active'}},
                        'phase_charged_s': {'search_11': 100, 'finalize_11': 20}}
            matching = {'qualified': True, 'preservation_status': 'pass', 'artifact_sha256': original_hash}
            cases = [
                ('direct_matching', matching, True),
                ('direct_wrong_artifact', dict(matching, artifact_sha256=repeated_hash), False),
                ('direct_unqualified', dict(matching, qualified=False), False),
                ('direct_not_pass', dict(matching, preservation_status='mismatch'), False),
                ('legacy_nested_matching', {'receipt': matching}, True),
                ('legacy_nested_wrong_artifact', {'receipt': dict(matching, artifact_sha256=repeated_hash)}, False)]
            for label, replay, expected in cases:
                with self.subTest(label=label):
                    state['proof_replay'] = replay
                    (seeds / '11.json').write_text(json.dumps(state), encoding='utf-8')
                    summary, _ = _seed(root, 11, snapshot)
                    self.assertEqual(summary['proof_replay_valid'], expected)
                    self.assertEqual(summary['confirmed'], expected)
                    self.assertEqual(summary['confirmed_area'], 10 if expected else None)
            self.assertFalse((root / 'results/seed_reports').exists())
            self.assertFalse((root / 'results/summary.json').exists())
            self.assertFalse((root / 'runs').exists())


if __name__ == '__main__':
    unittest.main()
