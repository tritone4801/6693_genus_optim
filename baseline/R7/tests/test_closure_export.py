"""B/C/E synthetic archive boundaries; no fixture is a native EDA result."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from genus_random import closure_export as ce
from genus_random import packaging
from genus_random.ledger import atomic_json


class ClosureExportBoundaryTests(unittest.TestCase):
    def setUp(self):
        parent = Path(__file__).resolve().parent
        self.temp = tempfile.TemporaryDirectory(prefix='.closure_fixture_', dir=parent)
        self.root = Path(self.temp.name)
        self.source = self.root / 'original'
        self.source.mkdir()
        self.serial = 0
        self.repair = 'repair/closure_20261024_r1'
        self.write('runs/native/native_complete.txt', 'SOFTWARE_FIXTURE_COMPLETION\n')
        self.write('runs/native/final.v', 'module fixture; endmodule\n')
        self.write('runs/native/noextension', 'required evidence without suffix\n')
        self.write('runs/ledger.jsonl', self.ledger('finalize_47', 10, 60, 1))
        self.write(self.repair + '/ledger.jsonl', self.ledger('C3', 100, 1000, 2))
        self.write(self.repair + '/envelope.json', json.dumps({
            'phase_allocations_s': {'C3': 1000, 'C4': 3600}, 'repair_cap_s': 4600,
            'conditional_campaign_cap_s': 0, 'total_cap_s': 4600}))
        self.manifest = self.make_manifest()
        self.stage = self.root / 'staged'
        ce.stage_payload(self.source, self.manifest, self.stage)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def ledger(phase, start, allowance, measured, reserve=0):
        rows = [dict(event='phase_started', phase_id=phase, started_utc=start,
                     original_deadline_utc=start + allowance, allowance_s=allowance),
                dict(event='phase_finished', phase_id=phase, ended_utc=start + measured,
                     original_deadline_utc=start + allowance, status='complete', measured_elapsed_s=measured,
                     conservative_tail_charge_s=reserve, charged_s=measured + reserve)]
        return ''.join(json.dumps(row) + '\n' for row in rows)

    def write(self, relative, content):
        path = self.source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def make_manifest(self):
        paths = sorted(p.relative_to(self.source).as_posix() for p in self.source.rglob('*') if p.is_file())
        return {'schema': 'closure_evidence_manifest_v1', 'parent': {'protocol': 'SOFTWARE_FIXTURE_ONLY'},
            'repair_root': self.repair, 'entries': [{'path': p, 'sha256': ce.sha(self.source / p),
                'status': 'present_verified', 'required': True, 'claim_ids': ['synthetic_archive_boundary']} for p in paths],
            'claims': [{'claim_id': 'synthetic_archive_boundary', 'required_paths': paths}],
            'original_path_prefixes': [str(self.source)], 'historical_source_path_map': {},
            'runtime_path_map': {}, 'native_checks': [], 'required_scientific_phases': []}

    def audit(self, bundle=None, scope='payload', **kwargs):
        self.serial += 1
        with patch('subprocess.Popen', side_effect=AssertionError('Offline audit must not launch a process')):
            return ce.audit_export(bundle=bundle or self.stage, scope=scope, offline=True,
                                   out=self.root / ('check_' + str(self.serial)), **kwargs)

    def delivery(self):
        bundle = self.root / 'delivery'
        payload = packaging.build_payload(self.stage, bundle / 'evidence_payload.zip', deadline_utc=time.time() + 60)
        validation = self.audit(bundle / 'evidence_payload.zip')
        ledger = self.root / 'publication_source.jsonl'
        ledger.write_text(self.ledger('C4', time.time() - 2, 3600, 1, 60), encoding='utf-8')
        packaging.write_publication(bundle, payload, work_ledger=self.source / self.repair / 'ledger.jsonl',
                                    publication_ledger=ledger, validation=validation, deadline_utc=time.time() + 60)
        return bundle, payload, validation

    def test_suffix_independent_staging_and_archive_include_required_txt_jsonl_noextension(self):
        bundle = self.root / 'bundle'
        payload = packaging.build_payload(self.stage, bundle / 'evidence_payload.zip', deadline_utc=time.time() + 60)
        with zipfile.ZipFile(payload['path']) as stream:
            self.assertIsNone(stream.testzip())
            for name in ('runs/native/native_complete.txt', 'runs/ledger.jsonl', 'runs/native/noextension'):
                self.assertEqual(stream.read(name), (self.source / name).read_bytes())
            self.assertNotIn('publication.json', stream.namelist())
            self.assertNotIn('publication_ledger.jsonl', stream.namelist())

    def test_artifact_valid_does_not_promote_unknown_scientific_gates(self):
        report = self.audit()
        self.assertTrue(report['artifact_closure_valid'])
        self.assertEqual(report['exit_code'], 2)
        self.assertEqual(report['statuses']['overall_status'], 'evidence_incomplete')
        self.assertEqual(report['native_jobs'], 0)
        self.assertFalse(report['network_access'])

    def test_tampered_selected_netlist_is_hash_contradiction(self):
        (self.stage / 'runs/native/final.v').write_text('changed netlist bytes\n')
        report = self.audit()
        self.assertEqual(report['exit_code'], 3)
        self.assertFalse(report['artifact_closure_valid'])

    def test_missing_completion_marker_does_not_fall_back_to_existing_old_root(self):
        (self.stage / 'runs/native/native_complete.txt').unlink()
        self.assertTrue((self.source / 'runs/native/native_complete.txt').is_file())
        report = self.audit()
        self.assertEqual(report['exit_code'], 2)
        self.assertTrue(report['missing'])
        self.assertFalse(report['artifact_closure_valid'])

    def test_missing_historical_ledger_is_incomplete(self):
        (self.stage / 'runs/ledger.jsonl').unlink()
        report = self.audit()
        self.assertEqual(report['exit_code'], 2)
        self.assertFalse(report['artifact_closure_valid'])

    def test_relocated_archive_reads_only_declared_new_root(self):
        payload = packaging.build_payload(self.stage, self.root / 'original_bundle/evidence_payload.zip', deadline_utc=time.time() + 60)
        moved = self.root / 'unrelated_location/renamed.zip'
        moved.parent.mkdir()
        shutil.copyfile(payload['path'], moved)
        (self.source / 'runs/native/final.v').write_text('original root changed after sealing\n')
        report = self.audit(moved)
        self.assertTrue(report['artifact_closure_valid'])
        self.assertEqual(report['exit_code'], 2)

    def test_current_source_and_historical_source_bindings_remain_distinct(self):
        self.write('src/helper.py', 'new implementation\n')
        old_key = self.repair + '/history/source/src/helper.py'
        self.write(old_key, 'old implementation\n')
        manifest = self.make_manifest()
        manifest['historical_source_path_map'] = {'src/helper.py': old_key}
        stage = self.root / 'distinct_source_stage'
        ce.stage_payload(self.source, manifest, stage)
        report = self.audit(stage)
        self.assertTrue(report['artifact_closure_valid'], report.get('contradictions'))
        resolver = ce.Resolver(stage, manifest)
        historical = resolver.check({'path': str(self.source / 'src/helper.py'), 'sha256': ce.sha(self.source / old_key)})
        self.assertEqual(historical, (stage / old_key).resolve())

    def test_missing_publication_sidecar_is_incomplete(self):
        bundle, _, _ = self.delivery()
        (bundle / 'publication.json').unlink()
        report = self.audit(bundle, scope='delivery')
        self.assertEqual(report['exit_code'], 2)
        self.assertFalse(report['artifact_closure_valid'])

    def test_delivery_relocation_retains_measured_plus_reserve_and_study_blocker(self):
        bundle, _, _ = self.delivery()
        moved = self.root / 'relocated_delivery'
        shutil.copytree(bundle, moved)
        report = self.audit(moved, scope='delivery')
        self.assertTrue(report['artifact_closure_valid'], report.get('contradictions'))
        self.assertEqual(report['exit_code'], 2)
        self.assertEqual(report['delivery_status'], 'published')
        self.assertEqual(report['publication_ledger_terminal']['phases']['C4']['charged_s'], 61)
        self.assertEqual(report['statuses']['overall_status'], 'evidence_incomplete')

    def test_sidecar_payload_hash_tampering_is_contradiction(self):
        bundle, _, _ = self.delivery()
        path = bundle / 'publication.json'; data = ce.load(path)
        data['payload']['sha256'] = '0' * 64; atomic_json(path, data)
        self.assertEqual(self.audit(bundle, scope='delivery')['exit_code'], 3)

    def test_sidecar_scientific_ledger_binding_tampering_is_contradiction(self):
        bundle, _, _ = self.delivery()
        path = bundle / 'publication.json'; data = ce.load(path)
        data['scientific_ledger']['sha256'] = '0' * 64; atomic_json(path, data)
        self.assertEqual(self.audit(bundle, scope='delivery')['exit_code'], 3)

    def test_sidecar_cost_tampering_is_contradiction(self):
        bundle, _, _ = self.delivery()
        path = bundle / 'publication.json'; data = ce.load(path)
        data['cost']['charged_s'] = 1; atomic_json(path, data)
        report = self.audit(bundle, scope='delivery')
        self.assertEqual(report['exit_code'], 3)
        self.assertEqual(report['delivery_status'], 'publication_failed')
        self.assertNotEqual(report['statuses']['overall_status'], 'complete')

    def test_sidecar_falsely_complete_study_is_contradiction(self):
        bundle, _, _ = self.delivery()
        path = bundle / 'publication.json'; data = ce.load(path)
        data['statuses']['overall_status'] = 'complete'; atomic_json(path, data)
        self.assertEqual(self.audit(bundle, scope='delivery')['exit_code'], 3)

    def test_failure_marker_cannot_coexist_with_published_sidecar(self):
        bundle, _, _ = self.delivery()
        atomic_json(bundle / 'publication_failure.json', {'status': 'publication_failed', 'reason': 'SOFTWARE_FIXTURE_ONLY tail timeout'})
        report = self.audit(bundle, scope='delivery')
        self.assertEqual(report['exit_code'], 3)
        self.assertNotEqual(report.get('delivery_status'), 'published')

    def test_failure_marker_and_failed_sidecar_preserve_failed_delivery(self):
        bundle, _, _ = self.delivery()
        atomic_json(bundle / 'publication_failure.json', {'status': 'publication_failed', 'reason': 'SOFTWARE_FIXTURE_ONLY tail timeout'})
        path = bundle / 'publication.json'; data = ce.load(path)
        data['delivery_status'] = 'publication_failed'
        data['statuses']['delivery_status'] = 'publication_failed'
        atomic_json(path, data)
        report = self.audit(bundle, scope='delivery')
        self.assertEqual(report['exit_code'], 2, report.get('contradictions'))
        self.assertEqual(report['delivery_status'], 'publication_failed')
        self.assertEqual(report['statuses']['overall_status'], 'evidence_incomplete')

    def test_payload_and_publication_are_write_once(self):
        bundle, payload, validation = self.delivery()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            packaging.build_payload(self.stage, bundle / 'evidence_payload.zip', deadline_utc=time.time() + 60)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            packaging.write_publication(bundle, payload, work_ledger=self.source / self.repair / 'ledger.jsonl',
                publication_ledger=self.root / 'publication_source.jsonl', validation=validation, deadline_utc=time.time() + 60)

    def test_forbidden_self_manifest_dependency_is_rejected(self):
        data = deepcopy(self.manifest)
        data['entries'].append({'path': ce.MANIFEST, 'sha256': '0' * 64, 'status': 'present_verified', 'required': True})
        atomic_json(self.stage / ce.MANIFEST, data)
        self.assertEqual(self.audit()['exit_code'], 3)


if __name__ == '__main__':
    unittest.main()
