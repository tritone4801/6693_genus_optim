"""Project actual immutable owner/keeper/lifecycle records into completion input.

No missing lifecycle events or terminal receipts are manufactured. Running
snapshots are explicitly partial and cannot be passed off as closed owners.
Selection locks are overlays; the owner-bound frozen contract stays unchanged.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'runtime/src'))
from native.identity import canonical, file_ref
from genus_random.closure_budget import ClosureBudget, validate_budget_records
from protocol.completion import check_ledger, evaluate_campaign
from protocol.recovery_lineage import validate_recovery_lineage

PHASE_GROUPS = {'Q_resources': 'qualification', 'Q_proof': 'qualification',
                'B': 'baseline', 'E': 'screen_and_refine', 'C': 'confirmation'}


def load(path):
    return json.loads(Path(path).read_bytes())


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def verify_reference(ref, root):
    actual = file_ref(root/ref['path'])
    if any(actual[k] != ref[k] for k in ('sha256', 'bytes')):
        raise ValueError('Owner-bound input changed: '+ref['path'])


def selection_value(path, kind, frozen, contract_reference):
    """Consume the controller's immutable sidecar, never a bare lock payload."""
    sidecar = load(path)
    expected = {'schema': 'r9_1_selection_sidecar_v1', 'kind': kind,
                'owner_id': frozen['owner_id'], 'contract_sha256': contract_reference['sha256']}
    for key, value in expected.items():
        if sidecar.get(key) != value:
            raise ValueError('Selection sidecar binding mismatch: '+key)
    if not isinstance(sidecar.get('value'), dict):
        raise ValueError('Selection sidecar value is missing')
    return sidecar['value']


def normalized_owner(contract, owner_directory, *, require_closed=False, now=None):
    directory = Path(owner_directory).resolve()
    binding = load(directory/'binding.json')
    for key in ('contract', 'execution_policy', 'user_authorization'):
        verify_reference(binding[key], ROOT)
    keeper = load(directory/'keeper_identity.json')
    budget = ClosureBudget(directory)
    events = budget.events()
    phases = validate_budget_records(budget.envelope, events,
                                     envelope_sha256=budget.envelope_sha256,
                                     require_terminal=require_closed)
    if keeper['envelope_sha256'] != budget.envelope_sha256:
        raise ValueError('Keeper belongs to a different frozen budget')
    returned = directory/'keeper_return.json'
    terminal = load(returned) if returned.is_file() else None
    if terminal:
        for key in ('pid', 'birth', 'boot_id', 'started_utc', 'started_monotonic',
                    'deadline_utc', 'deadline_monotonic', 'envelope_sha256'):
            if terminal.get(key) != keeper.get(key):
                raise ValueError('Keeper terminal identity mismatch: '+key)
        if terminal.get('status') not in ('closed', 'budget_exhausted') or terminal.get('phases') != phases:
            raise ValueError('Keeper terminal phases disagree with budget replay')
        if require_closed and terminal['status'] != 'closed':
            raise ValueError('Keeper ended without a complete closed campaign')
    elif require_closed:
        raise ValueError('No actual terminal keeper receipt; cannot declare completion')
    owner = {k: contract[k] for k in ('owner_id', 'epoch_id', 'campaign_id')}
    owner.update(status=terminal['status'] if terminal else 'running', started_at=keeper['started_utc'],
                 ended_at=terminal['ended_utc'] if terminal else None,
                 deadline=keeper['deadline_utc'], cost_final=bool(terminal),
                 complete_wall_s=(terminal['ended_utc']-keeper['started_utc']) if terminal else None,
                 snapshot_at=time.time() if now is None else now, phase_windows={},
                 provenance={'keeper_identity': file_ref(directory/'keeper_identity.json'),
                             'budget_ledger': file_ref(directory/'ledger.jsonl'),
                             'keeper_terminal': file_ref(returned) if terminal else None})
    recovery = validate_recovery_lineage(contract, ROOT)
    if recovery is not None:
        if (keeper['started_utc'] != recovery['original_started_at']
                or keeper['deadline_utc'] != recovery['owner_deadline']):
            raise ValueError('Replacement keeper changed original accounting clock')
        owner['recovery_lineage'] = recovery
    for phase_id, phase in phases.items():
        if phase_id not in PHASE_GROUPS:
            raise ValueError('Unrecognized owner phase: '+phase_id)
        name = PHASE_GROUPS[phase_id]
        prior = owner['phase_windows'].get(name)
        start = phase['started_utc'] if prior is None else min(phase['started_utc'], prior['started_at'])
        end = phase.get('ended_utc')
        if prior is not None and end is not None and prior['ended_at'] is not None:
            end = max(end, prior['ended_at'])
        # Q comprises two consecutive controller phases but one fixed 1h group.
        cap = 3600 if name == 'qualification' else {'baseline': 5400, 'screen_and_refine': 14400, 'confirmation': 5400}[name]
        deadline = min(phase['original_deadline_utc'], start+cap, keeper['deadline_utc'])
        if recovery is not None and name == 'qualification':
            deadline = min(deadline, recovery['qualification_deadline'])
        owner['phase_windows'][name] = {'started_at': start, 'ended_at': end, 'deadline': deadline,
                                      'status': phase['status']}
    parent_admissions = {event['operation_id']: event for event in events if event.get('event') == 'native_admitted'}
    parent_terminals = {event['operation_id']: event for event in events
                        if event.get('event') == 'native_terminal' and event.get('terminal') is True}
    admitted, terminal_ops = {}, {}
    for parent_id, event in parent_admissions.items():
        # The controller admits a trial parent while RemoteRunner owns its
        # declared child. Use the actual immutable plan binding, never suffixes.
        child_id = event.get('bindings', {}).get('operation_id')
        if not isinstance(child_id, str) or not child_id or child_id in admitted:
            raise ValueError('Native admission lacks a unique explicitly bound child operation')
        admitted[child_id] = event
        if parent_id in parent_terminals:
            terminal_ops[child_id] = parent_terminals[parent_id]
    owner['unresolved_operations'] = sorted(set(admitted)-set(terminal_ops))
    owner['unresolved_rejections'] = sorted(op for op, event in terminal_ops.items()
        if event.get('native_executed') is not True or event.get('execution_status') in
           ('rejected_evidence', 'not_started', 'observation_pending'))
    if require_closed and owner['unresolved_operations']:
        raise ValueError('Native admission remains unresolved')
    return owner, admitted, terminal_ops


def build_inputs(contract_path, owner_directory, receipts_path, lifecycle_path, *,
                 baseline_lock_path=None, winner_lock_path=None, closure_path=None,
                 require_closed=False):
    contract_path = Path(contract_path).resolve()
    frozen = load(contract_path)
    binding = load(Path(owner_directory)/'binding.json')
    if (ROOT/binding['contract']['path']).resolve() != contract_path:
        raise ValueError('Requested contract is not the owner-bound contract')
    contract = dict(frozen)
    contract_reference = file_ref(contract_path)
    for key, path in (('baseline_lock', baseline_lock_path), ('winner_lock', winner_lock_path)):
        if path is not None:
            if frozen.get(key) is not None:
                raise ValueError('Frozen field and sidecar both define '+key)
            contract[key] = selection_value(path, key, frozen, contract_reference)
    contract['frozen_contract_reference'] = contract_reference
    owner, admitted, terminal = normalized_owner(contract, owner_directory, require_closed=require_closed)
    if closure_path is not None:
        owner['study_closure'] = selection_value(closure_path, 'study_closure', frozen, contract_reference)
    receipts, lifecycle = jsonl(receipts_path), jsonl(lifecycle_path)
    receipt_operations = {r['native']['operation_id'] for r in receipts}
    if not receipt_operations.issubset(admitted):
        raise ValueError('Receipt has no actual ClosureBudget admission')
    if require_closed and receipt_operations != set(admitted):
        raise ValueError('Actual admitted operation missing from receipt set')
    if require_closed:
        check_ledger(receipts, lifecycle)
    for receipt in receipts:
        op = receipt['native']['operation_id']
        admission = admitted[op]
        if PHASE_GROUPS[admission['phase_id']] != receipt['native']['phase']:
            raise ValueError('Actual admission phase differs from normalized receipt')
        if op not in terminal:
            raise ValueError('Receipt claims termination absent from actual owner ledger')
        if terminal[op].get('native_executed') is not True:
            raise ValueError('Normalized receipt claims native execution absent from actual owner ledger')
        if receipt['native']['deadline'] > admission['original_phase_deadline_utc']:
            raise ValueError('Normalized deadline exceeds actual owner admission')
    return contract, owner, receipts, lifecycle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('contract', 'owner', 'receipts', 'lifecycle', 'output'):
        parser.add_argument('--'+option, type=Path, required=True)
    for option in ('baseline-lock', 'winner-lock', 'closure'):
        parser.add_argument('--'+option, type=Path)
    parser.add_argument('--complete', action='store_true', help='Require terminal owner and run completion gate')
    args = parser.parse_args()
    contract, owner, receipts, ledger = build_inputs(args.contract, args.owner, args.receipts, args.lifecycle,
        baseline_lock_path=args.baseline_lock, winner_lock_path=args.winner_lock, closure_path=args.closure,
        require_closed=args.complete)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, value in (('completion_contract', contract), ('completion_owner', owner)):
        (args.output/(name+'.json')).write_bytes(canonical(value))
    for name, rows in (('completion_receipts', receipts), ('completion_ledger', ledger)):
        (args.output/(name+'.jsonl')).write_bytes(b''.join(canonical(row) for row in rows))
    result = evaluate_campaign(contract, receipts, ledger, owner, ROOT) if args.complete else {
        'status': 'running_snapshot', 'native_completion_claim_permitted': False,
        'receipt_count': len(receipts), 'unresolved_operations': owner['unresolved_operations']}
    (args.output/'decision.json').write_bytes(canonical(result))
    print(json.dumps({'status': result['status'], 'output': str(args.output)}))


if __name__ == '__main__':
    main()
