"""Bind the first raw load to the actually active B2 deadline; no native call."""
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'repair/native_20261026_r7'
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.remote import NATIVE_PYTHON


def ref(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')


def main():
    budget = ClosureBudget(OWNER)
    phase = budget.active('B2_model')
    base = json.loads((ROOT / 'model_candidate/input_binding_r7/native_manifest.base.json').read_bytes())
    if base['operation_id'] is not None or base['deadline_utc'] is not None:
        raise ValueError('Only unstarted manifest template accepted')
    base['operation_id'] = 'r7_model_load_001'
    base['deadline_utc'] = min(time.time() + 300, phase['original_deadline_utc'] - 60)
    manifest = OWNER / 'native_manifest_load001.json'
    write_new(manifest, base)
    spec = {'phase': 'B2_model', 'kind': 'model_load_probe',
        'operation_id': base['operation_id'], 'stage_cap_s': 300,
        'resource_context': 'repair/native_20261026_r7/b2_load001_context.json',
        'candidate_plan': ref(ROOT / 'model_candidate/predeclared_plan/native_plan.json'),
        'selected_inputs': ref(ROOT / 'model_candidate/input_binding_r7/selected_inputs.json'),
        'argv': base['native_argv'],
        'input_files': {'candidate_native_wrapper.py': ref(ROOT / 'model_candidate/candidate_native_wrapper.py'),
                        'native_manifest.json': ref(manifest)},
        'worker_argv': [NATIVE_PYTHON, '-B', 'candidate_native_wrapper.py', '--manifest', 'native_manifest.json',
            '--receipt', 'candidate_execution.json', '--', *base['native_argv']],
        'environment': {'SHA_MODEL_CANDIDATE_BINDING': base['runtime_binding']['path']}}
    write_new(OWNER / 'load001_spec.json', spec)
    print(json.dumps({'spec': ref(OWNER / 'load001_spec.json'), 'deadline_utc': base['deadline_utc'], 'native_started': False}))


if __name__ == '__main__':
    main()
