"""Prepare operation-local repeat/tiny inputs after an actual bound decision.

No SSH, owner creation, deadline invention, native call or semantic pass occurs.
The controller must independently validate the decision and original evidence.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

from render_binding import render

HERE = Path(__file__).resolve().parent
FIRST = HERE / 'input_binding_r7'
REMOTE = '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R7'


def bound(remote_path, raw):
    return {'path': remote_path, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def prepare(stage, operation_id, decision_path, output):
    if stage not in {'repeat_stability', 'tiny_qualification'}:
        raise ValueError('Separately admitted repeat or tiny only')
    if not re.fullmatch(r'r7_model_(?:load_002|tiny_001)', operation_id):
        raise ValueError('Exact predeclared follow-up operation required')
    if (stage == 'repeat_stability') != (operation_id == 'r7_model_load_002'):
        raise ValueError('Operation and stage differ')
    selected = json.loads((FIRST / 'selected_inputs.json').read_bytes())
    native = json.loads((FIRST / 'native_manifest.base.json').read_bytes())
    raw = decision_path.read_bytes(); decision = json.loads(raw)
    status = 'valid_for_repeat' if stage == 'repeat_stability' else 'valid_for_tiny'
    purpose = 'repeat_stability_only' if stage == 'repeat_stability' else 'tiny_qualification_after_valid_loads'
    expected_prior = 'r7_model_load_001' if stage == 'repeat_stability' else 'r7_model_load_002'
    if (decision.get('status') != status or decision.get('operation_id') != expected_prior
            or any(decision.get(key) != selected[key] for key in ('technology_input_sha256', 'model_setup_sha256'))
            or not decision.get('execution') or not decision.get('candidate_plan_sha256')):
        raise ValueError('Actual preceding validation and identities are required')
    run = REMOTE + '/operations/' + operation_id
    decision_ref = bound(run + '/preceding_validation.json', raw)
    selected['stage'] = stage
    selected['first_validation'] = {
        'status': status, 'purpose': purpose, 'first_operation_id': expected_prior,
        'technology_input_sha256': selected['technology_input_sha256'],
        'model_setup_sha256': selected['model_setup_sha256'], 'reference': decision_ref}
    selected_raw = (json.dumps(selected, indent=2) + '\n').encode()
    runtime_raw = render(selected).encode()
    new_refs = [bound(run + '/selected_inputs.json', selected_raw),
                bound(run + '/runtime_binding.tcl', runtime_raw), decision_ref]
    native['operation_id'] = None; native['deadline_utc'] = None
    native['runtime_binding'] = new_refs[1]
    native['input_refs'] += new_refs
    output.mkdir(parents=True, exist_ok=False)
    for name, value in [('preceding_validation.json', raw), ('selected_inputs.json', selected_raw),
                        ('runtime_binding.tcl', runtime_raw),
                        ('native_manifest.base.json', (json.dumps(native, indent=2) + '\n').encode())]:
        (output / name).write_bytes(value)
    result = {'schema': 'r7_followup_preparation_v1', 'stage': stage, 'operation_id': operation_id,
        'native_EDA_launches': 0, 'owner_started': False,
        'runtime_binding_environment': new_refs[1]['path'],
        'operation_text_inputs': ['candidate_native_wrapper.py', 'native_manifest.json',
                                 'preceding_validation.json', 'selected_inputs.json', 'runtime_binding.tcl'],
        'native_manifest_incomplete': True, 'semantic_validation_by_this_renderer': False}
    (output / 'PREPARATION.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=['repeat_stability', 'tiny_qualification'])
    parser.add_argument('--operation-id', required=True)
    parser.add_argument('--decision', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.stage, args.operation_id, args.decision, args.output)))
