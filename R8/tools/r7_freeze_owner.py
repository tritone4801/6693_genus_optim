"""Finalize new B's explicit execution bindings before its first phase."""
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'repair/native_20261026_r7'


def ref(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def main():
    if (OWNER / 'ledger.jsonl').exists() or (OWNER / 'prestart_freeze.json').exists():
        raise ValueError('Never refreeze a started or frozen owner')
    binding = json.loads((OWNER / 'binding.json').read_bytes())
    paths = ['model_candidate/predeclared_plan/native_plan.json',
        'model_candidate/predeclared_plan/source_expectations.json',
        'model_candidate/input_binding_r7/selected_inputs.json',
        'model_candidate/input_binding_r7/native_manifest.base.json',
        'tools/r7_model_native.py',
        'tools/r7_prepare_context.py', 'tools/r7_owner.py']
    deployment = json.loads((OWNER / 'deployment_manifest.json').read_bytes())
    for row in deployment['files']:
        actual = ref(ROOT / row['source_path'])
        if (actual['sha256'], actual['bytes']) != (row['sha256'], row['bytes']):
            raise ValueError('Prepared deployment source changed')
    freeze = {'schema': 'r7_B_prestart_source_binding_v1', 'observed_utc': time.time(),
        'source_bindings': [ref(ROOT / p) for p in paths],
        'deployment_manifest': ref(OWNER / 'deployment_manifest.json'),
        'bootstrap_manifest': ref(OWNER / 'bootstrap_manifest.json'),
        'allocation': ref(OWNER / 'allocation.json'), 'B_started': False,
        'scope': 'Freeze native candidate inputs and source expectations; the read-only qualification consumer is independently source-bound when evaluated'}
    (OWNER / 'prestart_freeze.json').write_text(json.dumps(freeze, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    binding.update(task_contract=ref(ROOT / 'model_candidate/predeclared_plan/sources/baseline_contract.json'),
        proposal_precommit=ref(ROOT / 'model_candidate/predeclared_plan/sources/random_proposals.lock.json'),
        prestart_source_binding=ref(OWNER / 'prestart_freeze.json'),
        candidate_plan=ref(ROOT / paths[0]), selected_inputs=ref(ROOT / paths[2]))
    (OWNER / 'binding.json').write_text(json.dumps(binding, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'binding': ref(OWNER / 'binding.json'), 'prestart_freeze': ref(OWNER / 'prestart_freeze.json'), 'B_started': False}))


if __name__ == '__main__':
    main()
