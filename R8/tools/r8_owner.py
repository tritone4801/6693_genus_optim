"""Actual B owner clock, with no automatic phase advancement or native launch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'control/owner_r8'
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from genus_random.cadpc_protocol import repair_cost_binding
from r8_protocol import envelope_bytes


def ref(path, base):
    raw = path.read_bytes()
    return {'path': path.relative_to(base).as_posix(), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def keeper():
    budget = ClosureBudget(OWNER)
    if budget.envelope_path.read_bytes()!=envelope_bytes():raise ValueError('R8 envelope changed')
    repair_cost_binding(OWNER, json.loads((OWNER / 'binding.json').read_bytes()))
    if budget.events():
        raise ValueError('B already started; never reopen owner')
    observed = time.time()
    phase = budget.start('R8_resources', prestart_observed_utc=observed)
    stat = Path('/proc/self/stat').read_text()
    identity = {'schema': 'r8_keeper_identity_v1', 'pid': os.getpid(),
                'birth': stat[stat.rfind(')') + 2:].split()[19],
                'boot': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                'started_utc': observed, 'started_monotonic': time.monotonic(),
                'envelope_sha256': budget.envelope_sha256,
                'binding_sha256': budget.binding_sha256}
    atomic_json(OWNER / 'keeper_identity.json', identity)
    print(json.dumps({'started': phase, 'keeper': identity}), flush=True)
    # Keep the controller's WSL clock domain alive. Remote processes retain
    # their own bounded supervisor deadlines if this keeper is lost.
    while True:
        phases = budget.phases()
        active = [(pid, row) for pid, row in phases.items() if row['status'] == 'active']
        if active:
            pid, row = active[0]
            if time.time() >= row['original_deadline_utc'] or time.monotonic() >= row['original_deadline_monotonic']:
                result = budget.finish(pid, 'budget_exhausted', {'keeper_observed_deadline': True})
                atomic_json(OWNER / 'keeper_deadline_return.json', result)
                print(json.dumps({'deadline_exhausted': pid}), flush=True)
                return
        if (OWNER / 'close_keeper.json').exists():
            if active:
                raise ValueError('Cannot close keeper while a phase is active')
            atomic_json(OWNER / 'keeper_return.json', {**identity, 'ended_utc': time.time(),
                'ended_monotonic': time.monotonic(), 'status': 'closed', 'phases': phases})
            return
        time.sleep(0.25)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['keeper', 'status', 'start', 'finish', 'skip', 'close'])
    p.add_argument('--phase')
    p.add_argument('--status')
    p.add_argument('--details', type=Path)
    args = p.parse_args()
    if args.action == 'keeper':
        return keeper()
    budget = ClosureBudget(OWNER)
    details = json.loads(args.details.read_bytes()) if args.details else {}
    if args.action == 'status':
        print(json.dumps({'phases': budget.phases(), 'binding_sha256': budget.binding_sha256}))
    elif args.action == 'start':
        print(json.dumps(budget.start(args.phase)))
    elif args.action == 'finish':
        print(json.dumps(budget.finish(args.phase, args.status, details)))
    elif args.action == 'skip':
        print(json.dumps(budget.skip(args.phase, args.status, details)))
    elif args.action == 'close':
        if any(row['status'] == 'active' for row in budget.phases().values()):
            raise ValueError('Finish active phase before closing keeper')
        atomic_json(OWNER / 'close_keeper.json', {'requested_utc': time.time()})


if __name__ == '__main__':
    main()
