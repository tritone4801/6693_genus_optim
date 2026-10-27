"""Deliver this failed native round as a local checkpoint, never a promotion."""
import json
from pathlib import Path
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'repair/native_20261026_r6'
RESEARCH = ROOT.parent / 'SHA256_ASAP7_MODEL_RESEARCH_20261026_R2'
OUTPUT = ROOT.parent / '6693_PROJECT/SHA256_ASAP7_MODEL_R6_CHECKPOINT_20261026.zip'
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json


def main():
    started = time.time()
    budget = ClosureBudget(OWNER)
    budget.active('B4_publish')
    if OUTPUT.exists():
        raise ValueError('Never overwrite checkpoint')
    required = [ROOT / name for name in (
        'REPORT_ZH.md', 'RESEARCH_ADDENDUM_ZH.md',
        'model_candidate/postload_diagnosis/DIAGNOSIS.md',
        'model_candidate/postload_diagnosis/NEXT_ROUND_PATCH.diff',
        'model_candidate/predeclared_plan/first_native_evaluation.json',
        'runs/remote_control/r6_model_load_001/execution.json',
        'runs/remote/r6_model_load_001/candidate_execution.json')]
    for path in required:
        if not path.is_file():
            raise ValueError('Required result absent: ' + str(path))
    actual = json.loads(required[-2].read_bytes())
    if actual['terminal'] is not True or actual['remaining_owned'] != [] or actual['execution_status'] != 'tool_error':
        raise ValueError('Checkpoint does not match observed failed terminal operation')
    details = {'publication_type': 'local_failed_round_checkpoint',
        'canonical_promotion': False, 'model_qualified': False,
        'fixed_SHA_trials': 0, 'random_started': False,
        'report': 'REPORT_ZH.md', 'native_operation': 'r6_model_load_001',
        'tail_policy': 'Original 300-second conservative B4 tail charged for final file assembly and return; not a scientific pass'}
    # This flag charges the existing conservative publication tail. It does
    # not produce any canonical transport, promotion or readiness token.
    finished = budget.finish('B4_publish', 'incomplete', details, publication_commit=True)
    tail_deadline = time.monotonic() + finished['conservative_tail_charge_s']
    phases = budget.phases()
    a_return = json.loads((OWNER / 'parent_A_return.json').read_bytes())
    costs = {'schema': 'r6_local_checkpoint_costs_v1',
        'A_closed_unchanged_charged_s': a_return['charged_s'],
        'B_phases': phases, 'B_charged_s': sum(p['charged_s'] for p in phases.values()),
        'B_native_elapsed_nested_s': actual['elapsed_s'],
        'B_native_cpu_seconds': actual['cpu_seconds'], 'native_EDA_launches': 1,
        'C_started': False, 'new_research_and_software_preparation':
        'Separate user-authorized post-A supplement; not charged against or refunded from A; individual test/read receipts preserved',
        'canonical_publication': False, 'all_owner_phases_terminal': True}
    atomic_json(OWNER / 'owner_costs.json', costs)
    files = set(required)
    for name in ('src', 'tools', 'config', 'flow', 'verification', 'tests',
                 'model_candidate', 'supplement_test_results', 'repair/native_20261026_r6',
                 'runs/remote/r6_model_load_001', 'runs/remote_control/r6_model_load_001', 'runs/mutations'):
        for path in (ROOT / name).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and not path.name.endswith(('.pyc', '.lock')):
                files.add(path)
    # No external PDK binaries or private connection material are included.
    with zipfile.ZipFile(OUTPUT, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            if time.monotonic() >= tail_deadline:
                raise TimeoutError('Original conservative tail expired')
            archive.write(path, 'R6/' + path.relative_to(ROOT).as_posix())
        for path in sorted(RESEARCH.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and not path.name.endswith(('.pyc', '.lock')):
                archive.write(path, RESEARCH.name + '/' + path.relative_to(RESEARCH).as_posix())
    # Read back key deliverables only; no broad audit/checksum inventory.
    with zipfile.ZipFile(OUTPUT) as archive:
        for path in required:
            if archive.read('R6/' + path.relative_to(ROOT).as_posix()) != path.read_bytes():
                raise ValueError('Required deliverable readback differs')
        count = len(archive.namelist())
    atomic_json(OWNER / 'close_keeper.json', {'requested_utc': time.time()})
    wait_until = min(tail_deadline, time.monotonic() + 5)
    while not (OWNER / 'keeper_return.json').exists() and time.monotonic() < wait_until:
        time.sleep(.1)
    if not (OWNER / 'keeper_return.json').is_file():
        raise ValueError('Actual keeper return not observed')
    returned = {'schema': 'r6_local_checkpoint_return_v1', 'status': 'checkpoint_written',
        'started_utc': started, 'ended_utc': time.time(), 'archive': str(OUTPUT),
        'entries_before_final_return': count, 'required_deliverables_read_back': len(required),
        'within_charged_tail': time.monotonic() < tail_deadline,
        'canonical_publication': False, 'model_qualified': False, 'native_reruns': 0}
    if not returned['within_charged_tail']:
        raise TimeoutError('Checkpoint tail elapsed')
    atomic_json(OWNER / 'checkpoint_return.json', returned)
    with zipfile.ZipFile(OUTPUT, 'a', compression=zipfile.ZIP_DEFLATED) as archive:
        for name in ('keeper_return.json', 'checkpoint_return.json', 'close_keeper.json'):
            archive.write(OWNER / name, 'R6/repair/native_20261026_r6/' + name)
    print(json.dumps({**returned, 'archive_bytes': OUTPUT.stat().st_size,
        'B_charged_s': costs['B_charged_s']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
