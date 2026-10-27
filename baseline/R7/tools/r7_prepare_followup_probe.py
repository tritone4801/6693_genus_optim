"""Bind an independently validated follow-up to the active original B2 owner."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'repair/native_20261026_r7'
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'model_candidate'))
from genus_random.closure_budget import ClosureBudget
from genus_random.remote import NATIVE_PYTHON
from prepare_followup_binding import prepare
from r7_prepare_probe import ref, write_new


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', required=True, choices=['repeat_stability', 'tiny_qualification'])
    p.add_argument('--decision', type=Path, required=True)
    p.add_argument('--context', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    phase = ClosureBudget(OWNER).active('B2_model')
    repeat = a.stage == 'repeat_stability'
    op = 'r7_model_load_002' if repeat else 'r7_model_tiny_001'
    cap = 300 if repeat else 600
    if time.time() + cap + 60 > phase['original_deadline_utc']:
        raise ValueError('Insufficient original B2 allowance for requested probe and collection')
    context = json.loads(a.context.read_bytes())
    kind = 'model_load_probe' if repeat else 'model_tiny_probe'
    if context['owner_phase_id'] != 'B2_model' or context['operation_class'] != kind:
        raise ValueError('Context role differs from requested probe')
    prepare(a.stage, op, a.decision, a.output)
    native = json.loads((a.output / 'native_manifest.base.json').read_bytes())
    native.update(operation_id=op, deadline_utc=min(time.time()+cap, phase['original_deadline_utc']-60))
    manifest = a.output / 'native_manifest.json'
    write_new(manifest, native)
    inputs = {name: ref(a.output/name) for name in ('native_manifest.json', 'preceding_validation.json',
                                                  'selected_inputs.json', 'runtime_binding.tcl')}
    inputs['candidate_native_wrapper.py'] = ref(ROOT/'model_candidate/candidate_native_wrapper.py')
    spec = dict(phase='B2_model', kind=kind, operation_id=op, stage_cap_s=cap,
                resource_context=a.context.resolve().relative_to(ROOT).as_posix(),
                candidate_plan=ref(ROOT/'model_candidate/predeclared_plan/native_plan.json'),
                selected_inputs=ref(a.output/'selected_inputs.json'), preceding_validation=ref(a.decision),
                argv=native['native_argv'], input_files=inputs,
                worker_argv=[NATIVE_PYTHON, '-B', 'candidate_native_wrapper.py', '--manifest',
                             'native_manifest.json', '--receipt', 'candidate_execution.json', '--', *native['native_argv']],
                environment={'SHA_MODEL_CANDIDATE_BINDING': native['runtime_binding']['path']})
    target = a.output / 'spec.json'
    write_new(target, spec)
    print(json.dumps({'spec': ref(target), 'deadline_utc': native['deadline_utc'], 'native_started': False}))


if __name__ == '__main__':
    main()
