"""Observed-time S0/S1 controller only. No EDA admission or legacy writes.

The bounded command runner requires POSIX (use the controller's WSL Python).
Existing production modules are deliberately not modified before S2.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import signal
import subprocess
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from genus_random.ledger import Ledger, FileLock, atomic_json

BOOTSTRAP = {'S0_inventory', 'S1_storage'}


def number(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError('Invalid ' + name)
    return float(value)


class BootstrapBudget:
    def __init__(self, repair, clock=time.time):
        self.root = Path(repair).resolve(); self.clock = clock
        self.envelope_path = self.root / 'envelope.json'
        self.envelope = json.loads(self.envelope_path.read_text(encoding='utf-8'))
        self.envelope_sha256 = hashlib.sha256(self.envelope_path.read_bytes()).hexdigest()
        if self.envelope.get('schema') != 'recovery_budget_envelope_v2':
            raise ValueError('Bootstrap requires the new frozen v2 envelope')
        policy = json.loads((self.root / 'taskpack/config/budget_policy.json').read_text(encoding='utf-8'))
        for key in ('phase_specs', 'group_caps_s', 'total_cap_s', 'reserves_s'):
            if self.envelope.get(key) != policy.get(key): raise ValueError('Envelope differs from frozen policy: ' + key)
        self.ledger = Ledger(self.root / 'ledger.jsonl')

    def _unchanged(self):
        if hashlib.sha256(self.envelope_path.read_bytes()).hexdigest() != self.envelope_sha256:
            raise ValueError('Owner envelope changed')

    def phases(self):
        self._unchanged(); result = {}
        for event in self.ledger.events():
            kind = event.get('event'); pid = event.get('phase_id')
            if kind not in {'phase_started', 'phase_finished'}: continue
            if pid not in self.envelope['phase_specs']: raise ValueError('Undeclared phase')
            spec = self.envelope['phase_specs'][pid]
            if event.get('envelope_sha256', self.envelope_sha256) != self.envelope_sha256:
                raise ValueError('Phase envelope binding changed')
            if kind == 'phase_started':
                if pid in result: raise ValueError('Phase cannot reopen')
                start = number(event.get('started_utc'), 'start')
                deadline = number(event.get('original_deadline_utc'), 'deadline')
                allowance = number(event.get('allowance_s'), 'allowance')
                prestart = number(event.get('prestart_measured_charge_s', 0), 'prestart')
                if (allowance != spec['allowance_s'] or event.get('role') != spec['role']
                        or event.get('budget_group') != spec['budget_group']
                        or event.get('native_operations') != spec['native_operations']
                        or abs(deadline-start+prestart-allowance) > 1e-5):
                    raise ValueError('Original phase identity/deadline differs')
                if prestart and (pid != self.envelope.get('initial_charge_owner')
                        or abs(prestart-self.envelope.get('initial_contract_read_measured_s', -1)) > 1e-5
                        or abs(start-prestart-self.envelope.get('task_goal_observed_start_utc', -1)) > 1e-5):
                    raise ValueError('Prestart charge is not the frozen initial observation')
                if any(row['status'] == 'active' for row in result.values()): raise ValueError('Concurrent phases')
                if any(dep not in result or result[dep]['status'] == 'active' for dep in spec['depends_on']):
                    raise ValueError('Required predecessor not terminal')
                result[pid] = dict(event, status='active')
            else:
                if pid not in result or result[pid]['status'] != 'active': raise ValueError('Unmatched phase close')
                previous = result[pid]; elapsed = number(event.get('measured_elapsed_s'), 'elapsed')
                prestart = previous.get('prestart_measured_charge_s', 0)
                reserve = number(event.get('conservative_tail_charge_s', 0), 'tail')
                charge = number(event.get('charged_s'), 'charge')
                if (event.get('status') in {None, '', 'active'} or event.get('original_deadline_utc') != previous['original_deadline_utc']
                        or abs(event['ended_utc']-previous['started_utc']-elapsed) > 1e-5
                        or abs(event.get('prestart_measured_charge_s', 0)-prestart) > 1e-5
                        or abs(charge-elapsed-prestart-reserve) > 1e-5 or reserve != 0):
                    raise ValueError('Invalid bootstrap terminal accounting')
                result[pid] = dict(previous, **event)
        return result

    def _balances(self, pid, now):
        phases = self.phases(); spec = self.envelope['phase_specs'][pid]
        charge = lambda row: row.get('charged_s', max(0, now-row['started_utc']) + row.get('prestart_measured_charge_s', 0))
        total = sum(charge(row) for row in phases.values())
        group = sum(charge(row) for name, row in phases.items()
                    if self.envelope['phase_specs'][name]['budget_group'] == spec['budget_group'])
        return min(self.envelope['total_cap_s']-total, self.envelope['group_caps_s'][spec['budget_group']]-group)

    def remaining(self, pid):
        if pid not in BOOTSTRAP: raise ValueError('Bootstrap grants only S0/S1')
        row = self.phases().get(pid)
        if not row or row['status'] != 'active': raise ValueError('Owner phase is absent or closed')
        now = self.clock()
        return max(0, min(row['original_deadline_utc']-now, self._balances(pid, now)))

    def start(self, pid):
        if pid not in BOOTSTRAP: raise ValueError('Bootstrap grants only S0/S1')
        with FileLock(self.root / '.phase.lock'):
            phases = self.phases(); spec = self.envelope['phase_specs'][pid]
            if pid in phases or any(row['status'] == 'active' for row in phases.values()):
                raise ValueError('No reopen or simultaneous phase')
            if any(dep not in phases or phases[dep]['status'] == 'active' for dep in spec['depends_on']):
                raise ValueError('Required predecessor not terminal')
            now = self.clock()
            if self._balances(pid, now) <= 0: raise ValueError('Group/global allowance exhausted')
            if pid == self.envelope.get('initial_charge_owner'):
                raise ValueError('Initial observed S0 event must already exist; never reconstruct/backdate it')
            row = dict(event='phase_started', phase_id=pid, started_utc=now,
                original_deadline_utc=now+spec['allowance_s'], allowance_s=spec['allowance_s'],
                role=spec['role'], budget_group=spec['budget_group'], native_operations=spec['native_operations'],
                envelope_sha256=self.envelope_sha256, prestart_measured_charge_s=0, bootstrap_EDA_permission=False)
            self.ledger.append(row); return row

    def finish(self, pid, status, details=None):
        if pid not in BOOTSTRAP or not isinstance(status, str) or not status or status == 'active':
            raise ValueError('Bootstrap terminal status required')
        with FileLock(self.root / '.phase.lock'):
            row = self.phases().get(pid)
            if not row or row['status'] != 'active': raise ValueError('No close of absent/closed phase')
            now = self.clock(); elapsed = now-row['started_utc']; prestart = row.get('prestart_measured_charge_s', 0)
            if elapsed < 0: raise ValueError('Clock precedes observed start')
            charge = elapsed+prestart
            terminal = dict(event='phase_finished', phase_id=pid, ended_utc=now,
                original_deadline_utc=row['original_deadline_utc'], status=status if self.remaining(pid)>0 else 'budget_exhausted',
                requested_terminal_status=status, measured_elapsed_s=elapsed, prestart_measured_charge_s=prestart,
                conservative_tail_charge_s=0, charged_s=charge, overrun_s=max(0,charge-row['allowance_s']),
                stage_costs_nested=True, envelope_sha256=self.envelope_sha256, details=details or {})
            self.ledger.append(terminal); return terminal

    def run(self, pid, argv, out, timeout_s=None):
        if os.name == 'nt': raise ValueError('Use WSL Python for bounded owned-process-group execution')
        if not isinstance(argv, list) or not argv or any(not isinstance(a, str) or not a for a in argv):
            raise ValueError('Explicit nonempty argv required')
        forbidden = {'genus','lec','conformal','xrun','spectre','innovus','--execute-plan','--launch'}
        if any(Path(a).name.lower() in forbidden for a in argv): raise ValueError('Bootstrap has no EDA/worker launch permission')
        out = Path(out).resolve()
        if not out.is_relative_to(self.root) or out.exists(): raise ValueError('New local output directory inside repair required')
        with FileLock(self.root / '.phase.lock'):
            remaining = self.remaining(pid)
            limit = min(remaining, number(timeout_s, 'timeout') if timeout_s is not None else remaining)
            if limit <= 0: raise ValueError('Original owner deadline exhausted')
            started = self.clock(); monotonic = time.monotonic(); run_id = uuid.uuid4().hex
            out.mkdir(parents=True)
            intent = dict(event='bootstrap_command_admitted', phase_id=pid, run_id=run_id, argv=argv,
                started_utc=started, effective_timeout_s=limit, owner_deadline_utc=self.phases()[pid]['original_deadline_utc'],
                envelope_sha256=self.envelope_sha256, EDA_permission=False)
            self.ledger.append(intent)
            process = None; timed_out = False; error = None
            with (out/'stdout.log').open('wb') as stdout, (out/'stderr.log').open('wb') as stderr:
                try:
                    process = subprocess.Popen(argv, stdout=stdout, stderr=stderr, start_new_session=True)
                    self.ledger.append(dict(event='bootstrap_command_started', phase_id=pid, run_id=run_id,
                        observed_utc=self.clock(), pid=process.pid, pgid=process.pid,
                        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
                    try: process.wait(timeout=max(0,limit-(time.monotonic()-monotonic)))
                    except subprocess.TimeoutExpired:
                        timed_out = True; os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=5)
                except Exception as caught:
                    error = str(caught)
                    if process is not None and process.poll() is None:
                        os.killpg(process.pid,signal.SIGKILL); process.wait(timeout=5)
                stdout.flush(); stderr.flush(); os.fsync(stdout.fileno()); os.fsync(stderr.fileno())
            ended = self.clock()
            receipt = dict(schema='recovery_bootstrap_command_v1', phase_id=pid, run_id=run_id, argv=argv,
                started_utc=started, ended_utc=ended, elapsed_s=ended-started, effective_timeout_s=limit,
                owner_deadline_utc=intent['owner_deadline_utc'], status='budget_cutoff' if timed_out else 'launch_failed' if error else 'complete',
                returncode=process.returncode if process else None, error=error, envelope_sha256=self.envelope_sha256,
                stdout=str(out/'stdout.log'), stderr=str(out/'stderr.log'), EDA_permission=False, costs_nested_in_owner=True)
            atomic_json(out/'receipt.json', receipt)
            self.ledger.append(dict(event='bootstrap_command_terminal', phase_id=pid, run_id=run_id,
                observed_utc=self.clock(), status=receipt['status'], returncode=receipt['returncode'], receipt=str(out/'receipt.json'), costs_nested_in_owner=True))
            return receipt


def main(argv=None):
    parser=argparse.ArgumentParser(); parser.add_argument('--repair', required=True)
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('status')
    start=commands.add_parser('start'); start.add_argument('phase')
    finish=commands.add_parser('finish'); finish.add_argument('phase'); finish.add_argument('--status',required=True); finish.add_argument('--details-json')
    run=commands.add_parser('run'); run.add_argument('phase'); run.add_argument('--out',required=True); run.add_argument('--timeout',type=float)
    args, child=parser.parse_known_args(argv); budget=BootstrapBudget(args.repair)
    if args.command=='status': result={'phases':budget.phases(),'remaining':{p:budget.remaining(p) for p,r in budget.phases().items() if p in BOOTSTRAP and r['status']=='active'}}
    elif args.command=='start': result=budget.start(args.phase)
    elif args.command=='finish': result=budget.finish(args.phase,args.status,json.loads(Path(args.details_json).read_text(encoding='utf-8')) if args.details_json else None)
    else:
        if child and child[0]=='--': child=child[1:]
        result=budget.run(args.phase,child,args.out,args.timeout)
    print(json.dumps(result,ensure_ascii=False)); return 0


if __name__=='__main__':
    raise SystemExit(main())
