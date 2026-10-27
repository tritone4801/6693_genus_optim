"""Software subprocess checks for the wrapper; never invokes EDA or SSH."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from candidate_native_wrapper import load_identity, run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.technology_identity import TECHNOLOGY_ROLES, technology_input_identity, model_setup_identity


def reference(path):
    raw = path.read_bytes()
    return {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


class WrapperChecks(unittest.TestCase):
    def exercise(self, case):
        with tempfile.TemporaryDirectory(prefix='wrapper_software_', dir=HERE) as folder:
            folder = Path(folder)
            inputs = []
            for role in TECHNOLOGY_ROLES:
                path = folder / role
                path.write_text('SOFTWARE_MOCK_INPUT_' + role, encoding='utf-8')
                inputs.append(dict(technology_role=role, **reference(path)))
            dependencies = []
            for name in ('loader', 'map', 'binding', 'fixture'):
                path = folder / name
                path.write_text('SOFTWARE_MOCK_' + name, encoding='utf-8')
                dependencies.append(reference(path))
            child = folder / 'software_child.py'
            body = 'import time\ntime.sleep(0.05)\n'
            if case == 'mutation':
                body += 'from pathlib import Path\nPath(' + repr(inputs[0]['path']) + ').write_text("CHANGED")\n'
            if case == 'native_failure':
                body += 'raise SystemExit(7)\n'
            child.write_text(body, encoding='utf-8')
            native = reference(child)
            modules = [reference(ROOT / 'src/genus_random' / name) for name in
                       ('__init__.py', 'ledger.py', 'technology_identity.py')]
            refs = inputs + dependencies + [native] + modules
            technology = technology_input_identity(refs, resolve=lambda r: Path(r['path']),
                                                   load_order=list(TECHNOLOGY_ROLES))
            setup = {'schema': 'asap7_model_setup_v1', 'tool_build': 'SOFTWARE_MOCK_ONLY',
                     'interconnect_mode': 'ple', 'settings': {'mock': True},
                     'loading_script': dependencies[0], 'layer_map': dependencies[1]}
            identity = model_setup_identity(setup, resolve=lambda r: Path(r['path']),
                                            technology_input_sha256=technology['technology_input_sha256'])
            argv = [sys.executable, '-B', str(child)]
            manifest = {'schema': 'asap7_candidate_native_manifest_v2', 'operation_id': 'software-test',
                'deadline_utc': time.time() + 15, 'native_argv': argv, 'input_refs': refs,
                'technology_load_order': list(TECHNOLOGY_ROLES), 'model_setup': setup,
                'technology_input_sha256': technology['technology_input_sha256'],
                'model_setup_sha256': identity['model_setup_sha256'], 'native_script': native,
                'runtime_binding': dependencies[2], 'identity_module_root': str(ROOT / 'src'),
                'identity_modules': modules,
                'fixture': {'source': dependencies[3], 'top': 'closure_ple_tiny', 'role': 'bounded_model_probe_only'}}
            if case == 'bad_before':
                Path(inputs[0]['path']).write_text('WRONG_BEFORE', encoding='utf-8')
            if case == 'bad_fixture':
                Path(dependencies[3]['path']).write_text('WRONG_FIXTURE', encoding='utf-8')
            manifest_path = folder / 'manifest.json'
            manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
            receipt_path = folder / 'receipt.json'
            with patch.dict(os.environ, {'SHA_MODEL_CANDIDATE_BINDING': dependencies[2]['path']}):
                code = run(manifest_path, receipt_path, argv)
            return code, json.loads(receipt_path.read_text())

    def test_unchanged_success(self):
        code, value = self.exercise('success')
        self.assertEqual(code, 0)
        self.assertEqual(value['native_launches'], 1)
        self.assertEqual(value['before'], value['after'])
        self.assertEqual(value['status'], 'native_completed_bytes_unchanged')

    def test_wrong_before_never_launches(self):
        code, value = self.exercise('bad_before')
        self.assertEqual(code, 2)
        self.assertEqual(value['native_launches'], 0)

    def test_wrong_fixture_never_launches(self):
        code, value = self.exercise('bad_fixture')
        self.assertEqual(code, 2)
        self.assertEqual(value['native_launches'], 0)

    def test_mutation_fails_after_native(self):
        code, value = self.exercise('mutation')
        self.assertEqual(code, 2)
        self.assertEqual(value['native_returncode'], 0)
        self.assertIsNone(value['after'])
        self.assertIn('after_error', value)

    def test_native_failure_retains_verified_bytes(self):
        code, value = self.exercise('native_failure')
        self.assertEqual(code, 7)
        self.assertEqual(value['before'], value['after'])
        self.assertEqual(value['status'], 'native_failed_bytes_unchanged')


if __name__ == '__main__':
    unittest.main(verbosity=2)
