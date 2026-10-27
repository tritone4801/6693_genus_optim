"""Record the actual C2 exit and the documented no-new-native C3 decision."""
from pathlib import Path
import argparse
import hashlib
import json
import time
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json


def ref(root, path):
    path = Path(path)
    if not path.is_absolute(): path = root / path
    with path.open('rb') as stream: checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'path': path.relative_to(root).as_posix(), 'sha256': checksum}


def finish(root, receipts):
    root = Path(root).resolve(); repair = root / 'repair/closure_20261024_r1'
    budget = ClosureBudget(repair); budget.active('C2')
    checked = []
    for path in receipts:
        reference = ref(root, path); value = json.loads((root / reference['path']).read_text(encoding='utf-8-sig'))
        if not (value.get('status') == 'passed' or value.get('exit_code') == 0):
            raise ValueError('Required software validation has not passed: ' + reference['path'])
        bindings = list(value.get('source_bindings', [])) + list(value.get('test_sources', []))
        for key in ('implementation', 'fixture_sources', 'recovery_helper'):
            if isinstance(value.get(key), dict): bindings.append(value[key])
        for binding in bindings:
            if binding.get('path') and binding.get('sha256'):
                if ref(root, binding['path'])['sha256'] != binding['sha256']:
                    raise ValueError('Validated implementation/input changed: ' + binding['path'])
        checked.append(reference)
    if len(checked) < 5 or len({r['path'] for r in checked}) != len(checked):
        raise ValueError('Distinct A, B/C/E, D, F and budget validation receipts are required')
    consumer_path = repair / 'tests/real_payload_preflight_final.json'
    consumer = json.loads(consumer_path.read_text(encoding='utf-8'))
    if (consumer.get('artifact_closure_valid') is not True or consumer.get('native_checks_failed')
            or consumer.get('missing') or consumer.get('contradictions')):
        raise ValueError('Actual historical dependency consumer has not passed')
    for binding in consumer.get('source_bindings', []):
        if ref(root, binding['path'])['sha256'] != binding['sha256']:
            raise ValueError('Actual consumer implementation changed: ' + binding['path'])
    consumer_ref = ref(root, consumer_path)
    technology = json.loads((repair / 'qualification/technology_qualification.json').read_text())
    gate = json.loads((repair / 'assessments/recampaign_admission.json').read_text())
    if technology.get('status') != 'unresolved' or gate.get('search_enabled') is not False:
        raise ValueError('This terminal path is only for the documented unresolved model branch')
    prepared = repair / 'assessments/C3_native_work_decision_prepared.json'
    decision = json.loads(prepared.read_text())
    if decision.get('status') != 'prepared_not_phase_executed':
        raise ValueError('The separately prepared C3 decision is required')
    for run in ('seed_11_random_09', 'seed_29_random_02', 'seed_29_random_06', 'seed_47_random_01'):
        recovery = json.loads((repair / 'assessments' / (run + '.json')).read_text())
        if recovery.get('measurement', {}).get('ppa_feasible') is not False:
            raise ValueError('Recovered case needs a separate native decision: ' + run)
    budget.record('C2', {'event': 'software_validation_completed', 'receipts': checked,
                         'real_payload_consumer': consumer_ref,
                         'native_execution_in_C2': False})
    c2 = budget.finish('C2', 'software_repair_validated', {'validation_receipts': checked,
                                                       'real_payload_consumer': consumer_ref})
    started = budget.start('C3')
    decision.update(status='not_required_model_unresolved', executed_decision_utc=time.time(),
                    owner_phase='C3', original_deadline_utc=started['original_deadline_utc'],
                    phase_transition_performed=True, C3_execution_claimed=True,
                    native_execution_claimed=False,
                    prepared_decision=ref(root, prepared), new_native_trials=0, new_supplemental_proofs=0,
                    new_functional_regressions=0, new_campaign_enabled=False,
                    does_not_certify_physical_model=True)
    atomic_json(repair / 'assessments/C3_native_work_decision.json', decision)
    c3 = budget.finish('C3', 'not_required_model_unresolved', {
        'decision': ref(root, repair / 'assessments/C3_native_work_decision.json'),
        'reason': 'Existing original proofs/functional/raw recovered; four recovered candidates electrically infeasible; unresolved model forbids full PPA promotion.'})
    c4 = budget.start('C4')
    return {'C2': c2, 'C3': c3, 'C4': c4}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--root', default='.')
    parser.add_argument('--receipt', action='append', required=True)
    args = parser.parse_args(); print(json.dumps(finish(args.root, args.receipt), ensure_ascii=False))
