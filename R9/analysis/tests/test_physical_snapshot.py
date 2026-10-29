"""Reporting guard tests with explicitly synthetic, isolated local records."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_results import Snapshot
from physical_snapshot import capture


class PhysicalSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.output = self.root / 'snapshot'
        self.output.mkdir()
        self.reader = Snapshot(self.root, None, 1000)

    def put(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = json.dumps(value).encode()
        path.write_bytes(raw)
        return {'path': relative, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

    def fixture(self):
        rows, refs = [], []
        for role, area in [('baseline_pilot', 100), ('confirmed_winner', 99), ('baseline_repeat', 100)]:
            main = self.put('results/epoch2/trials/' + role + '.json', {'run_id':'main_' + role,
                'synthetic':False,'candidate':{'variant_id':role,'recipe_id':'MME'},
                'measurement':{'area_library_area':area-1}})
            receipt = {'run_id': role, 'role': role, 'terminal': True, 'cost_final': True,
                       'qualified': True, 'execution_status': 'completed', 'raw_replay_validated': True,
                       'main':{'receipt':main},
                       'admission': {'measurement': {'area_library_area': area},
                                     'final_proof': {'status': 'pass'}, 'native_evidence': []}}
            refs.append(self.put('physical/results/trials/' + role + '.json', receipt))
            rows.append({key: receipt[key] for key in ('run_id', 'role', 'qualified', 'execution_status','main')})
            rows[-1].update(measurement=receipt['admission']['measurement'],
                            final_proof=receipt['admission']['final_proof'], raw_evidence=[])
        keeper = self.put('physical/control/owner/keeper_return.json', {'status': 'closed', 'ended_utc': 900})
        disposition = self.put('physical/final_disposition.json', {'status': 'comparison_complete',
                 'terminal': True, 'unresolved_operations': [], 'postroute_comparison_qualified': True})
        contract = self.put('physical/control/frozen/contract.json', {'schema': 'r9_physical_contract_v1', 'synthetic': False})
        return {'schema': 'r9_physical_result_projection_v1', 'status': 'comparison_complete', 'cost_final': True,
                'source_refs': {'attempts': refs, 'keeper_return': keeper, 'final_disposition': disposition, 'physical_contract': contract},
                'attempts': rows, 'uses_synthesis_area_as_postroute': False, 'signoff_claim': False}

    def run_capture(self, projection):
        self.put('results/epoch2/physical/postroute.json', projection)
        result = capture(self.reader, self.output)
        saved = json.loads((self.output / 'physical_results.json').read_bytes())
        self.assertFalse(saved['report_is_completion_authority'])
        return result, saved

    def test_absent_physical_work_creates_no_synthetic_result(self):
        self.assertIsNone(capture(self.reader, self.output))
        self.assertFalse((self.output / 'physical_results.json').exists())

    def test_copy_preserves_bound_terminal_cohort(self):
        result, saved = self.run_capture(self.fixture())
        self.assertTrue(result['source_bindings_valid'])
        self.assertTrue(result['comparison_qualified'])
        self.assertEqual(len(saved['projection']['attempts']), 3)
        self.assertEqual(self.reader.warnings, [])

    def test_active_projection_never_qualifies_comparison(self):
        value = self.fixture()
        value.update(cost_final=False, status='running')
        value['source_refs'].update(keeper_return=None, final_disposition=None)
        result, _ = self.run_capture(value)
        self.assertFalse(result['comparison_qualified'])

    def test_changed_reported_area_is_rejected(self):
        value = self.fixture()
        value['attempts'][1]['measurement']['area_library_area'] = 1
        result, saved = self.run_capture(value)
        self.assertFalse(result['source_bindings_valid'])
        self.assertFalse(result['comparison_qualified'])
        self.assertIn('differs from saved receipt', ' '.join(saved['diagnostics']))

    def test_changed_receipt_bytes_are_rejected(self):
        value = self.fixture()
        self.put(value['source_refs']['attempts'][0]['path'], {'changed': True})
        result, _ = self.run_capture(value)
        self.assertFalse(result['source_bindings_valid'])

    def test_final_without_actual_keeper_return_is_rejected(self):
        value = self.fixture()
        value['source_refs']['keeper_return'] = None
        result, _ = self.run_capture(value)
        self.assertFalse(result['comparison_qualified'])
        self.assertFalse(result['source_bindings_valid'])

    def test_explicit_synthetic_contract_is_not_native_evidence(self):
        value = self.fixture()
        value['source_refs']['physical_contract'] = self.put('physical/control/frozen/contract.json',
                 {'schema': 'r9_physical_contract_v1', 'synthetic': True})
        result, _ = self.run_capture(value)
        self.assertFalse(result['comparison_qualified'])


if __name__ == '__main__':
    unittest.main()
