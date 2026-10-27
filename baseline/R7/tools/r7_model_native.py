"""Narrow B1/B2 adapter. No owner creation, phase opening or automatic retry.

Spec: phase, kind, operation_id, stage_cap_s, resource_context (R7-relative),
candidate_plan and selected_inputs references {path,sha256,bytes}, argv (Genus),
worker_argv (the bound identity wrapper followed by -- and the same Genus argv),
input_files {operation-relative-name: reference}, environment. A subsequent
probe additionally needs preceding_validation bound to the previous execution.
Every first raw load consumes a model_load_probe slot; raw success is not a
model qualification. Run only after root has activated the existing B owner.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from genus_random import remote
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from genus_random.native_admission import AdmissionDenied, validate_context
from r7_prepare_context import (NATIVE_ROOT, owner_binding, project_path,
                                read_reference, reference)

DEFAULT_OWNER = ROOT/'repair/native_20261026_r7'
CAPS = {'model_load_probe': (2, 300), 'model_tiny_probe': (1, 600)}

def live_context(path, budget, phase_id):
    ctx = json.loads(Path(path).read_bytes())
    phase = budget.active(phase_id)
    parent, _ = owner_binding(budget)
    if (ctx['owner_phase_id'] != phase_id or ctx['owner_phase_start'] != phase['started_utc']
            or ctx['owner_envelope_sha256'] != budget.envelope_sha256
            or ctx.get('repair_owner_return') != parent or ctx['canonical_root'] != NATIVE_ROOT):
        raise AdmissionDenied('Context differs from active B owner, original A return or R7 root')
    raw = budget.envelope_path.read_bytes().decode('utf-8')
    ctx.update(owner_protocol_id=budget.envelope['protocol_id'], owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=budget.envelope_sha256, owner_status='active',
        owner_role=budget.spec(phase_id)['role'], owner_checked_utc=time.time(),
        owner_deadline_utc=min(phase['original_deadline_utc'], time.time()+budget.remaining(phase_id)-budget.reserve_s(phase_id)))
    validate_context(ctx)
    return ctx


def mutate(context_path, manifest_path, owner=DEFAULT_OWNER, *, bootstrap=False):
    budget = ClosureBudget(owner)
    ctx = live_context(context_path, budget, 'B1_resources')
    manifest = json.loads(Path(manifest_path).read_bytes())
    kind = 'workspace_bootstrap' if bootstrap else 'bounded_deployment'
    if ctx['operation_class'] != kind:
        raise AdmissionDenied('Mutation context has a different operation class')
    op = manifest['operation_id']
    guard = budget.admit_mutation('B1_resources', kind, op, 120,
        bindings={'manifest': reference(manifest_path), 'parent_A_return': ctx['repair_owner_return']})
    ctx['owner_deadline_utc'] = min(ctx['owner_deadline_utc'], guard['effective_deadline_utc'])
    transport = remote.SSHTransport(ctx)
    try:
        if bootstrap:
            receipt = transport.bootstrap_workspace(manifest)
        else:
            contents = {}
            for row in manifest['files']:
                raw = project_path(row['source_path']).read_bytes()
                if len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
                    raise AdmissionDenied('Deployment source bytes changed')
                contents[row['path']] = raw.decode('utf-8')
            receipt = transport.deploy_bundle(manifest, contents)
    except remote.RemoteObservationPending as error:
        receipt = error.receipt
    except AdmissionDenied as error:
        receipt = dict(error.receipt, error=str(error))
        receipt.setdefault('terminal', True)
        receipt.setdefault('status', 'denied')
        receipt.setdefault('remote_writes', 0)
    destination = budget.root/'resources'/kind/op/'receipt.json'
    atomic_json(destination, receipt)
    budget.record('B1_resources', {'event': 'mutation_terminal', 'operation_id': op,
        'terminal': receipt.get('terminal') is True, 'status': receipt.get('status'),
        'remote_writes': receipt.get('remote_writes'), 'native_executed': False,
        'native_EDA_launches': 0, 'receipt': str(destination.relative_to(budget.root))})
    return receipt


def candidate_plan(spec, budget, selected):
    plan_ref = spec['candidate_plan']
    plan = json.loads(read_reference(plan_ref))
    read_reference(plan['proposal'])
    for name in ('task_contract', 'source_expectations', 'source_index', 'actual_inputs'):
        read_reference(plan[name])
    for ref in plan['candidate_files'].values():
        read_reference(ref)
    rows = plan['probes']
    if (plan.get('schema') != 'r7_model_native_plan_v1' or not plan.get('candidate_id')
            or not rows or rows[0]['kind'] != 'model_load_probe'
            or rows[0]['purpose'] != 'first_raw_falsification'
            or len({r['operation_id'] for r in rows}) != len(rows)):
        raise AdmissionDenied('An immutable ordered candidate probe plan is required')
    kinds = [r['kind'] for r in rows]
    if any(k not in CAPS for k in kinds) or kinds.count('model_load_probe') > 2 or kinds.count('model_tiny_probe') > 1:
        raise AdmissionDenied('Candidate plan exceeds original probe counts')
    if 'model_tiny_probe' in kinds and kinds[-1] != 'model_tiny_probe':
        raise AdmissionDenied('Tiny probe must follow planned loads')
    for index, row in enumerate(rows):
        purpose = ('first_raw_falsification' if index == 0 else
                   'repeat_stability_or_documented_invocation_repair' if row['kind'] == 'model_load_probe' else 'tiny_qualification_after_valid_loads')
        if row.get('purpose') != purpose or type(row.get('stage_cap_s')) is not int or not 0 < row['stage_cap_s'] <= CAPS[row['kind']][1]:
            raise AdmissionDenied('Undeclared probe purpose/cap')
    matching = [i for i,r in enumerate(rows) if r['operation_id'] == spec['operation_id']]
    if len(matching) != 1:
        raise AdmissionDenied('Operation was not declared before first load')
    index = matching[0]
    if any(spec[k] != rows[index][k] for k in ('kind', 'stage_cap_s')):
        raise AdmissionDenied('Operation differs from frozen candidate plan')
    for selected_key, plan_key in (('loading_script','loading_script'), ('layer_map','layer_map'), ('context','context')):
        if any(selected[selected_key][k] != plan['candidate_files'][plan_key][k] for k in ('sha256','bytes')):
            raise AdmissionDenied('Selected candidate dependency changed since predeclaration')
    if spec['kind'] == 'model_load_probe':
        if (selected['stage'] != ('first_load' if index == 0 else 'repeat_stability')
                or any(selected['native_script'][k] != plan['candidate_files']['raw_probe'][k] for k in ('sha256','bytes'))):
            raise AdmissionDenied('Selected raw stage/script differs from frozen candidate')
    binding = {'candidate_plan': plan_ref, 'proposal': plan['proposal'],
               'technology_input_sha256': selected['technology_input_sha256'],
               'model_setup_sha256': selected['model_setup_sha256']}
    events = [r for r in budget.events() if r.get('phase_id') == 'B2_model']
    frozen = [r for r in events if r.get('event') == 'r7_candidate_frozen']
    if frozen and (len(frozen) != 1 or frozen[0]['candidate_binding'] != binding):
        raise AdmissionDenied('Candidate/plan/input identity cannot be reset within B')
    if any(r.get('event') == 'r7_candidate_stopped' for r in events):
        raise AdmissionDenied('Candidate was stopped; no new native attempt')
    admissions = [r for r in events if r.get('event') == 'native_admitted']
    for old in admissions:
        if old['operation_id'] not in {r['operation_id'] for r in rows}:
            raise AdmissionDenied('B2 contains another candidate operation')
    predecessors = rows[:index]
    repair_review = None
    if index and spec.get('invocation_repair'):
        repair_review = json.loads(read_reference(spec['invocation_repair']))
        previous = predecessors[-1]['operation_id']
        execution = ROOT/'runs/remote_control'/previous/'execution.json'
        if (spec['kind'] != 'model_load_probe' or index != 1
                or repair_review.get('status') != 'documented_invocation_repair'
                or repair_review.get('previous_operation_id') != previous
                or repair_review.get('previous_execution') != reference(execution)
                or not repair_review.get('root_cause') or not repair_review.get('source_supported_fix')
                or repair_review.get('model_semantics_changed') is not False
                or any(repair_review.get(k) != binding[k] for k in ('technology_input_sha256','model_setup_sha256'))):
            raise AdmissionDenied('Invocation repair must bind a known failed attempt, exact unchanged model and supported local correction')
    for previous in predecessors:
        receipts = [r for r in events if r.get('event') == 'native_terminal' and r['operation_id'] == previous['operation_id']]
        accepted_status = {'completed','tool_error'} if repair_review else {'completed'}
        if not receipts or receipts[-1].get('terminal') is not True or receipts[-1].get('execution_status') not in accepted_status:
            raise AdmissionDenied('Previous probe failed or remains unresolved')
    if index and not repair_review:
        review = json.loads(read_reference(spec['preceding_validation']))
        previous = predecessors[-1]['operation_id']
        expected_status = 'valid_for_repeat' if spec['kind'] == 'model_load_probe' else 'valid_for_tiny'
        execution = ROOT/'runs/remote_control'/previous/'execution.json'
        if (review.get('status') != expected_status or review.get('operation_id') != previous
                or review.get('execution') != reference(execution)
                or review.get('candidate_plan_sha256') != plan_ref['sha256']
                or any(review.get(k) != binding[k] for k in ('technology_input_sha256', 'model_setup_sha256'))):
            raise AdmissionDenied('Independent previous-probe validation is absent or not bound')
    if not frozen:
        if admissions or index:
            raise AdmissionDenied('First operation must freeze this candidate before native admission')
        budget.record('B2_model', {'event': 'r7_candidate_frozen', 'candidate_binding': binding,
                                  'raw_load_is_qualification': False})
    return binding


def run(spec_path, owner=DEFAULT_OWNER):
    spec = json.loads(Path(spec_path).read_bytes())
    if spec.get('phase') != 'B2_model' or spec.get('kind') not in CAPS:
        raise AdmissionDenied('Only B2 mapping probes are supported')
    budget = ClosureBudget(owner)
    ctx = live_context(project_path(spec['resource_context']), budget, 'B2_model')
    selected_raw = read_reference(spec['selected_inputs'])
    selected = json.loads(selected_raw)
    # Reuse the candidate renderer's exact input schema checks, without writing.
    sys.path.insert(0, str(ROOT/'model_candidate'))
    from render_binding import render
    render(selected)
    inputs = {name: read_reference(ref).decode('utf-8') for name,ref in spec['input_files'].items()}
    if not spec['argv'] or spec['argv'][0] != '/tools/cadence/GENUS/21.16/bin/genus':
        raise AdmissionDenied('Expected the selected actual Genus executable')
    worker = spec['worker_argv']
    if (not isinstance(worker, list) or len(worker) < 6
            or worker[:2] != [remote.NATIVE_PYTHON, '-B'] or worker.count('--') != 1
            or worker[worker.index('--')+1:] != spec['argv']
            or worker[2] not in inputs
            or spec['input_files'][worker[2]] != reference(ROOT/'model_candidate/candidate_native_wrapper.py')):
        raise AdmissionDenied('Exact bound candidate identity wrapper and Genus argv required')
    if worker.count('--manifest') != 1 or worker.count('--receipt') != 1:
        raise AdmissionDenied('Wrapper manifest and receipt arguments required exactly once')
    manifest_name = worker[worker.index('--manifest')+1]
    if manifest_name not in inputs:
        raise AdmissionDenied('Native wrapper manifest must be an exact bound operation input')
    native_manifest = json.loads(inputs[manifest_name])
    if (native_manifest.get('schema') != 'asap7_candidate_native_manifest_v1'
            or native_manifest.get('operation_id') != spec['operation_id']
            or native_manifest.get('native_argv') != spec['argv']
            or any(native_manifest.get(k) != selected[k] for k in ('technology_input_sha256','model_setup_sha256'))):
        raise AdmissionDenied('Wrapper manifest differs from selected candidate/operation')
    binding = candidate_plan(spec, budget, selected)
    op,kind,cap = spec['operation_id'],spec['kind'],spec['stage_cap_s']
    guard = budget.admit_native('B2_model', kind, op, cap, CAPS[kind][0],
        bindings=dict(binding, spec=reference(spec_path), parent_A_return=ctx['repair_owner_return']))
    ctx.update(operation_id=op, operation_class=kind,
               owner_deadline_utc=guard['effective_deadline_utc'])
    environment = dict(spec.get('environment', {}))
    remote.NATIVE_ROOT = ctx['canonical_root']
    runner = remote.RemoteRunner(ROOT, admission_context=ctx, poll_s=3, observe_timeout_s=45)
    try:
        receipt = runner.run(op, worker, inputs, environment, guard['effective_deadline_utc']+60,
                             cap, synthesis_launch=kind == 'model_tiny_probe')
    except remote.RemoteObservationPending as error:
        receipt = dict(error.receipt, terminal=False, execution_status='observation_pending')
    destination = budget.root/'qualification/native_probes'/op/('execution.json' if receipt.get('terminal') is True else 'observation_pending.json')
    atomic_json(destination, receipt)
    budget.record('B2_model', {'event': 'native_terminal', 'operation_id': op,
        'terminal': receipt.get('terminal') is True, 'execution_status': receipt['execution_status'],
        'native_executed': receipt.get('started'), 'native_started': receipt.get('started'),
        'native_elapsed_s': 0 if receipt.get('started') is False else receipt.get('elapsed_s'),
        'cpu_user_plus_system_s': 0 if receipt.get('started') is False else receipt.get('cpu_seconds'),
        'cost_nested_in_phase': True, 'receipt': str(destination.relative_to(budget.root)),
        'raw_load_is_qualification': False})
    if receipt.get('terminal') is True and receipt['execution_status'] != 'completed':
        budget.record('B2_model', {'event': 'r7_attempt_failed', 'operation_id': op,
                                  'reason': 'Failed attempt remains charged; any additional counted load requires an explicit source-supported invocation repair and remaining original budget'})
    return 0 if receipt.get('terminal') is True and receipt['execution_status'] == 'completed' else 3 if not receipt.get('terminal') else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner', type=Path, default=DEFAULT_OWNER)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--bootstrap', action='store_true')
    group.add_argument('--deploy', action='store_true')
    group.add_argument('--spec', type=Path)
    group.add_argument('--stop-candidate', type=Path, help='Bound local validation/failure evidence; never restart')
    parser.add_argument('--context', type=Path)
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    if args.stop_candidate:
        budget = ClosureBudget(args.owner)
        budget.record('B2_model', {'event': 'r7_candidate_stopped', 'evidence': reference(args.stop_candidate)})
        return 0
    if args.spec:
        return run(args.spec, args.owner)
    if args.context is None or args.manifest is None:
        parser.error('Bootstrap/deployment requires context and immutable manifest')
    receipt = mutate(args.context, args.manifest, args.owner, bootstrap=args.bootstrap)
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt.get('status') == 'complete' else 2


if __name__ == '__main__':
    raise SystemExit(main())
