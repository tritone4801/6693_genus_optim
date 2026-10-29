"""Local synthetic input-boundary tests; never creates a live owner."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import r9_freeze as freeze, r9_completion_inputs as projection
from native.identity import file_ref


class FreezeTests(unittest.TestCase):
    def setUp(self):
        (ROOT/'work').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='freeze-test-', dir=ROOT/'work')
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'SYNTHETIC_environment.json'
        ref = lambda name: {'path': name, 'sha256': 'a'*64, 'bytes': 5}
        self.selected = {'inputs': [ref('/SYNTHETIC/library')], 'loading_script': ref('/SYNTHETIC/load'), 'layer_map': ref('/SYNTHETIC/map')}
        self.prep = {'tools': [ref('/SYNTHETIC/GENUS/genus'), ref('/SYNTHETIC/CONFRML/lec')]}
        self.obs = {'schema': 'r9_1_environment_observation_v1', 'synthetic': False,
                    'host': 'cadpc12.ee.columbia.edu', 'user': 'sh4801', 'observed_at': 1000,
                    'inputs': self.selected['inputs'] + [self.selected['loading_script'], self.selected['layer_map']],
                    'tools': [dict(self.prep['tools'][0], version='21.16-s062_1'),
                              dict(self.prep['tools'][1], version='21.20-s200')]}

    def observe(self):
        self.path.write_text(json.dumps(self.obs))
        return freeze.observe_environment(self.path, self.selected, self.prep, 1100)

    def test_environment_unknown_version_rejected(self):
        self.obs['tools'][0]['version'] = None
        with self.assertRaisesRegex(ValueError, 'build is unverified'):
            self.observe()

    def test_environment_stale_or_future_rejected(self):
        for when in (-5000, 1200):
            self.obs['observed_at'] = when
            with self.assertRaises(ValueError):
                self.observe()

    def test_same_filename_changed_content_requires_rebaseline(self):
        self.obs = copy.deepcopy(self.obs)
        self.obs['inputs'][0]['sha256'] = 'b'*64
        with self.assertRaisesRegex(ValueError, 'changed from fixed model'):
            self.observe()

    def test_synthetic_observation_rejected(self):
        self.obs['synthetic'] = True
        with self.assertRaisesRegex(ValueError, 'Actual fixed-host'):
            self.observe()

    def test_actual_constraint_and_proof_source_extraction(self):
        c = freeze.frozen_constraints()
        p = freeze.frozen_proof_policy()
        self.assertIn('set_clock_uncertainty -hold 0.020', c['source_blocks']['sm_constraints'])
        self.assertFalse(p['semantics']['reset_case_analysis'])
        self.assertEqual(p['semantics']['input_constraints'], [])
        self.assertEqual(c['effective']['period_ps'], 1000)


class OwnerProjectionTests(unittest.TestCase):
    def setUp(self):
        (ROOT/'work').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='projection-test-', dir=ROOT/'work')
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.contract = {'owner_id': 'synthetic_owner', 'epoch_id': 'synthetic_epoch', 'campaign_id': 'synthetic_campaign'}
        (self.directory/'contract.json').write_text(json.dumps(self.contract))
        ref = file_ref(self.directory/'contract.json')
        ref['path'] = (self.directory/'contract.json').relative_to(ROOT).as_posix()
        (self.directory/'binding.json').write_text(json.dumps({k: ref for k in ('contract', 'execution_policy', 'user_authorization')}))
        self.keeper = {'pid': 10, 'birth': '123', 'boot_id': 'SYNTHETIC_BOOT', 'started_utc': 1000,
                       'started_monotonic': 500, 'deadline_utc': 29800, 'deadline_monotonic': 29300,
                       'envelope_sha256': 'a'*64}
        (self.directory/'keeper_identity.json').write_text(json.dumps(self.keeper))
        (self.directory/'ledger.jsonl').write_text('')
        self.events = []
        self.phases = {}
        budget = types.SimpleNamespace(events=lambda: self.events, envelope={}, envelope_sha256='a'*64)
        self.budget_patch = patch.object(projection, 'ClosureBudget', return_value=budget)
        self.validator_patch = patch.object(projection, 'validate_budget_records', side_effect=lambda *a, **kw:self.phases)
        self.budget_patch.start(); self.validator_patch.start()
        self.addCleanup(self.budget_patch.stop); self.addCleanup(self.validator_patch.stop)

    def test_missing_terminal_receipt_cannot_be_reconstructed(self):
        with self.assertRaisesRegex(ValueError, 'No actual terminal keeper receipt'):
            projection.normalized_owner(self.contract, self.directory, require_closed=True)

    def test_controller_sidecar_payload_is_extracted_only_with_exact_binding(self):
        path = self.directory/'selection.json'
        reference = file_ref(self.directory/'contract.json')
        value = {'recipe_id': 'MME', 'locked_at': 1100, 'selection_run_ids': ['a', 'b', 'c']}
        sidecar = {'schema': 'r9_1_selection_sidecar_v1', 'kind': 'baseline_lock',
                   'owner_id': self.contract['owner_id'], 'contract_sha256': reference['sha256'], 'value': value}
        path.write_text(json.dumps(sidecar))
        self.assertEqual(projection.selection_value(path, 'baseline_lock', self.contract, reference), value)
        for key, bad in [('kind', 'winner_lock'), ('owner_id', 'another_owner'),
                         ('contract_sha256', 'f'*64), ('schema', 'unbound_payload')]:
            with self.subTest(key=key):
                path.write_text(json.dumps(dict(sidecar, **{key: bad})))
                with self.assertRaisesRegex(ValueError, 'sidecar binding mismatch'):
                    projection.selection_value(path, 'baseline_lock', self.contract, reference)
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'sidecar binding mismatch'):
            projection.selection_value(path, 'baseline_lock', self.contract, reference)

    def test_build_inputs_consumes_controller_lock_and_closure_sidecars(self):
        reference = file_ref(self.directory/'contract.json')
        paths = {}
        values = {'baseline_lock': {'recipe_id': 'MME'}, 'study_closure': {'condition_id': 'bounded_study'}}
        for name, value in values.items():
            paths[name] = self.directory/(name+'.json')
            paths[name].write_text(json.dumps({'schema': 'r9_1_selection_sidecar_v1',
                'kind': name, 'owner_id': self.contract['owner_id'],
                'contract_sha256': reference['sha256'], 'value': value}))
        receipts = self.directory/'receipts.jsonl'
        receipts.write_text('')
        contract, owner, _, _ = projection.build_inputs(self.directory/'contract.json', self.directory,
            receipts, self.directory/'ledger.jsonl', baseline_lock_path=paths['baseline_lock'],
            closure_path=paths['study_closure'])
        self.assertEqual(contract['baseline_lock'], values['baseline_lock'])
        self.assertEqual(owner['study_closure'], values['study_closure'])

    def test_running_snapshot_leaves_unknown_cost_and_end(self):
        owner, _, _ = projection.normalized_owner(self.contract, self.directory, now=2000)
        self.assertEqual(owner['status'], 'running')
        self.assertIsNone(owner['ended_at'])
        self.assertIsNone(owner['complete_wall_s'])
        self.assertFalse(owner['cost_final'])

    def test_child_identity_comes_from_actual_admission_binding(self):
        self.events = [{'event': 'native_admitted', 'operation_id': 'parent',
                        'bindings': {'operation_id': 'explicit_child'}, 'phase_id': 'B'},
                       {'event': 'native_terminal', 'operation_id': 'parent', 'terminal': True}]
        _, admitted, terminal = projection.normalized_owner(self.contract, self.directory)
        self.assertEqual(set(admitted), {'explicit_child'})
        self.assertEqual(set(terminal), {'explicit_child'})

    def test_child_identity_not_inferred_from_name(self):
        self.events = [{'event': 'native_admitted', 'operation_id': 'parent_trial', 'bindings': {}, 'phase_id': 'B'}]
        with self.assertRaisesRegex(ValueError, 'explicitly bound child'):
            projection.normalized_owner(self.contract, self.directory)

    def test_wrong_keeper_birth_cannot_close_owner(self):
        returned = dict(self.keeper, birth='999', ended_utc=1100, ended_monotonic=600, status='closed', phases={})
        (self.directory/'keeper_return.json').write_text(json.dumps(returned))
        with self.assertRaisesRegex(ValueError, 'terminal identity mismatch'):
            projection.normalized_owner(self.contract, self.directory, require_closed=True)

    def test_owner_projection_retains_rejected_parser_record(self):
        self.events = [{'event': 'native_admitted', 'operation_id': 'parent',
                        'bindings': {'operation_id': 'actual_child'}, 'phase_id': 'B'},
                       {'event': 'native_terminal', 'operation_id': 'parent', 'terminal': True,
                        'native_executed': True, 'execution_status': 'rejected_evidence'}]
        owner, _, _ = projection.normalized_owner(self.contract, self.directory)
        self.assertEqual(owner['unresolved_rejections'], ['actual_child'])

    def test_qualification_phases_project_actual_combined_interval(self):
        self.phases = {'Q_resources': {'started_utc': 1000, 'ended_utc': 1200,
                         'original_deadline_utc': 1600, 'status': 'completed'},
                       'Q_proof': {'started_utc': 1210, 'ended_utc': 1900,
                         'original_deadline_utc': 4200, 'status': 'completed'},
                       'B': {'started_utc': 1950, 'ended_utc': None,
                         'original_deadline_utc': 7350, 'status': 'active'}}
        owner, _, _ = projection.normalized_owner(self.contract, self.directory)
        self.assertEqual(owner['phase_windows']['qualification'], {
            'started_at': 1000, 'ended_at': 1900, 'deadline': 4200, 'status': 'completed'})
        self.assertIsNone(owner['phase_windows']['baseline']['ended_at'])

    def test_budget_exhausted_keeper_is_retained_but_cannot_complete(self):
        returned = dict(self.keeper, ended_utc=29801, ended_monotonic=29301,
                        status='budget_exhausted', phases={})
        (self.directory/'keeper_return.json').write_text(json.dumps(returned))
        owner, _, _ = projection.normalized_owner(self.contract, self.directory)
        self.assertEqual(owner['status'], 'budget_exhausted')
        self.assertTrue(owner['cost_final'])
        with self.assertRaisesRegex(ValueError, 'without a complete closed'):
            projection.normalized_owner(self.contract, self.directory, require_closed=True)


if __name__ == '__main__':
    unittest.main()
