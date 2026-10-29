"""Project-specific phase budgets and search launch accounting.

Budget(root, clock=time.time): attach_admission(session_id); start_admission(id);
phase(id); remaining(id); snapshot(); operation_deadline(id,cap,cleanup_s=60);
can_start_trial(id,reference_complete_median_s); close_phase(id,status);
heartbeat(id,owner=None); reconcile_admission(id,terminal_utc=None,evidence=None);
start_search(seed,experiment_hash,search_plan_hash);
close_search_and_start_finalization(seed,reason);
reserve_synthesis(seed,id,configuration_id,role,random_cap,retry_of=None,
                  retry_reason=None,reference_complete_median_s=None);
synthesis_started(id,identity); synthesis_prevented(id,reason);
complete_attempt(id,result); search_counters(seed).

The unique time authority is runs/ledger.jsonl, including the root's existing
phase_started admission event. Trial eligibility is the evaluator's duty, not
an accounting boolean. A reserved but unacknowledged launch consumes its cap
until an explicit pre-spawn prevention is recorded. No phase is reopened.
"""
from __future__ import annotations
import math
from pathlib import Path
import time
from .ledger import FileLock, Ledger, PROTOCOL, digest

ADMISSION_S = 21600
SEEDS = (11, 29, 47)
ROLES = {"reference_medium", "strong_high", "random"}


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("A finite number is required")
    return float(value)


class Budget:
    def __init__(self, root, clock=time.time):
        self.root, self.clock = Path(root), clock
        self.ledger = Ledger(self.root / "runs/ledger.jsonl")
        self.lock_path = self.root / "runs/.budget.lock"

    def _event(self, event, **values):
        return {"event": event, "protocol": PROTOCOL, **values}

    def _fold(self):
        phases, attempts = {}, {}
        for event in self.ledger.events():
            if event.get("protocol", PROTOCOL) != PROTOCOL:
                raise ValueError("A foreign experiment cannot share this ledger")
            rows = [event]
            if event.get("event") == "phase_transition":
                rows = [event["finished"], event["started"]]
            for row in rows:
                kind = row.get("event")
                if kind == "phase_started":
                    key = row.get("phase_id") or (row.get("session_id") if row["phase"] == "admission" else row["phase"])
                    start, end, allowance = map(_number, (row["started_utc"], row["deadline_utc"], row["allowance_s"]))
                    if not key or end < start or allowance <= 0 or abs(end-start-allowance) > 0.00001:
                        raise ValueError("Malformed original phase interval")
                    if key in phases:
                        raise ValueError("A phase start cannot be duplicated or reset")
                    phases[key] = {**row, "phase_id": key, "status": "active"}
                elif kind == "phase_finished":
                    key = row["phase_id"]
                    if key not in phases or phases[key]["status"] != "active":
                        raise ValueError("A closed/missing phase cannot be finished again")
                    if _number(row["ended_utc"]) < phases[key]["started_utc"]:
                        raise ValueError("Phase finish precedes its start")
                    phases[key].update(status=row["status"], ended_utc=row["ended_utc"], finish=row)
                elif kind == "phase_heartbeat":
                    key = row["phase_id"]
                    if key not in phases or phases[key]["status"] != "active" or row.get("original_deadline_utc") != phases[key]["deadline_utc"]:
                        raise ValueError("A heartbeat cannot reopen or rebase a phase")
                    phases[key]["last_heartbeat"] = row
            kind = event.get("event")
            if kind == "synthesis_reserved":
                key = event["attempt_id"]
                if key in attempts:
                    raise ValueError("Attempt reservation identity is duplicated")
                attempts[key] = {**event, "launch_state": "uncertain"}
            elif kind in {"synthesis_started", "synthesis_prevented", "attempt_completed"}:
                item = attempts[event["attempt_id"]]
                if kind == "attempt_completed":
                    if "result" in item:
                        raise ValueError("An attempt result cannot be replaced")
                    item.update(result=event["result"], result_digest=event["result_digest"])
                else:
                    if item["launch_state"] != "uncertain":
                        raise ValueError("A launch disposition cannot be changed")
                    item["launch_state"] = "started" if kind == "synthesis_started" else "prevented"
                    item["launch_evidence"] = event
        return phases, attempts

    def phase(self, phase_id):
        phases, _ = self._fold()
        if phase_id not in phases:
            raise ValueError("Unknown phase: " + str(phase_id))
        return dict(phases[phase_id])

    def remaining(self, phase_id):
        row = self.phase(phase_id)
        return max(0.0, row["deadline_utc"]-self.clock()) if row["status"] == "active" else 0.0

    def heartbeat(self, phase_id, owner=None):
        with FileLock(self.lock_path):
            row = self.phase(phase_id)
            if row["status"] != "active":
                raise ValueError("A closed phase cannot heartbeat or reopen")
            event = self._event("phase_heartbeat", phase_id=phase_id, utc=self.clock(),
                original_deadline_utc=row["deadline_utc"], owner=owner)
            self.ledger.append(event)
            return event

    def snapshot(self):
        phases, attempts = self._fold()
        now = self.clock()
        used = {key: max(0.0, row.get("ended_utc", min(now, row["deadline_utc"]))-row["started_utc"])
                for key, row in phases.items()}
        admission = sum(used[key] for key, row in phases.items() if row["phase"] == "admission")
        return {"protocol": PROTOCOL, "phases": phases, "phase_charged_s": used,
            "admission_charged_s": admission, "admission_remaining_s": max(0.0, ADMISSION_S-admission),
            "total_charged_s": sum(used.values()), "attempts": attempts}

    def attach_admission(self, session_id):
        row = self.phase(session_id)
        if row["phase"] != "admission":
            raise ValueError("This is not an admission session")
        return row

    def start_admission(self, session_id):
        with FileLock(self.lock_path):
            phases, _ = self._fold()
            if session_id in phases:
                return self.attach_admission(session_id)
            if any(row["status"] == "active" for row in phases.values()):
                raise ValueError("Reconcile the existing session; no overlapping admission owners")
            if any(row["phase"] != "admission" for row in phases.values()):
                raise ValueError("Admission cannot reopen after search starts")
            remaining = self.snapshot()["admission_remaining_s"]
            if remaining <= 60:
                raise ValueError("Admission reserve is exhausted")
            now = self.clock()
            self.ledger.append(self._event("phase_started", phase="admission", phase_id=session_id,
                session_id=session_id, started_utc=now, deadline_utc=now+remaining, allowance_s=remaining))
            return self.phase(session_id)

    def close_phase(self, phase_id, status="complete"):
        if not status or status == "active":
            raise ValueError("A phase needs an explicit terminal disposition")
        with FileLock(self.lock_path):
            row = self.phase(phase_id)
            if row["status"] != "active":
                return row
            if phase_id.startswith("search_"):
                raise ValueError("Use the atomic search-to-finalization transition")
            self.ledger.append(self._event("phase_finished", phase_id=phase_id, status=status,
                ended_utc=self.clock(), original_deadline_utc=row["deadline_utc"]))
            return self.phase(phase_id)

    def reconcile_admission(self, session_id, *, terminal_utc=None, evidence=None):
        """No evidence => conservatively charge through the original deadline.

        A caller supplying an earlier actual terminal time must supply its
        retained process/session evidence and ensure owned jobs are terminal.
        """
        with FileLock(self.lock_path):
            row = self.attach_admission(session_id)
            if row["status"] != "active":
                return row
            if terminal_utc is not None and not evidence:
                raise ValueError("Actual interrupted-session end requires retained evidence")
            ended = row["deadline_utc"] if terminal_utc is None else _number(terminal_utc)
            if ended < row["started_utc"] or (terminal_utc is not None and ended > self.clock()):
                raise ValueError("Invalid admission reconciliation time")
            self.ledger.append(self._event("phase_finished", phase_id=session_id,
                status="interrupted_reconciled", ended_utc=ended, evidence=evidence,
                conservative=terminal_utc is None, original_deadline_utc=row["deadline_utc"]))
            return self.phase(session_id)

    def start_search(self, seed, experiment_hash, search_plan_hash):
        if seed not in SEEDS or not experiment_hash or not search_plan_hash:
            raise ValueError("Use an admitted seed and both frozen identities")
        key = "search_" + str(seed)
        with FileLock(self.lock_path):
            phases, _ = self._fold()
            if key in phases:
                old = phases[key]
                if old.get("experiment_hash") != experiment_hash or old.get("search_plan_hash") != search_plan_hash:
                    raise ValueError("Frozen search identity changed")
                return old
            if not phases or any(row["status"] == "active" for row in phases.values()):
                raise ValueError("Finish admission/the previous phase before starting a seed")
            if seed != SEEDS[0]:
                previous = phases.get("finalize_" + str(SEEDS[SEEDS.index(seed)-1]))
                if not previous or previous["status"] == "active":
                    raise ValueError("Complete the preceding seed's finalization first")
            now = self.clock()
            self.ledger.append(self._event("phase_started", phase=key, phase_id=key, seed=seed,
                started_utc=now, deadline_utc=now+7200, allowance_s=7200,
                experiment_hash=experiment_hash, search_plan_hash=search_plan_hash))
            return self.phase(key)

    def close_search_and_start_finalization(self, seed, reason):
        key, final_key = "search_"+str(seed), "finalize_"+str(seed)
        with FileLock(self.lock_path):
            phases, _ = self._fold()
            if final_key in phases:
                return phases[final_key]
            row = self.phase(key)
            if row["status"] != "active":
                raise ValueError("No active search can transition")
            now = self.clock()
            # An offline/late resume cannot postpone an expired phase's next
            # deadline. Its finalization window already began at search expiry.
            ended = min(now, row["deadline_utc"])
            finished = self._event("phase_finished", phase_id=key, ended_utc=ended,
                status="closed", reason=reason, recorded_utc=now,
                original_deadline_utc=row["deadline_utc"])
            started = self._event("phase_started", phase=final_key, phase_id=final_key, seed=seed,
                started_utc=ended, deadline_utc=ended+3600, allowance_s=3600,
                experiment_hash=row["experiment_hash"], search_plan_hash=row["search_plan_hash"])
            self.ledger.append(self._event("phase_transition", finished=finished, started=started))
            return self.phase(final_key)

    def operation_deadline(self, phase_id, stage_cap_s, cleanup_s=60):
        cap, cleanup = _number(stage_cap_s), _number(cleanup_s)
        row, now = self.phase(phase_id), self.clock()
        if cap <= 0 or cleanup < 60 or row["status"] != "active":
            raise ValueError("No operation outside an active phase and its cleanup reserve")
        deadline = min(now+cap, row["deadline_utc"]-cleanup)
        if deadline <= now:
            raise ValueError("No operation time remains before cleanup")
        return deadline

    def can_start_trial(self, phase_id, reference_complete_median_s):
        median = _number(reference_complete_median_s)
        if median <= 0:
            raise ValueError("Use an actual positive complete-reference median")
        return self.remaining(phase_id) >= median+60

    def search_counters(self, seed):
        _, attempts = self._fold()
        rows = [row for row in attempts.values() if row["seed"] == seed]
        charged = [row for row in rows if row["launch_state"] != "prevented"]
        results = [row["result"] for row in rows if "result" in row]
        consecutive = 0
        for row in reversed(results):
            if row.get("execution_status") != "environment_error":
                break
            consecutive += 1
        return {"charged_synthesis_launches": len(charged),
            "confirmed_synthesis_starts": sum(row["launch_state"] == "started" for row in rows),
            "uncertain_synthesis_launches": sum(row["launch_state"] == "uncertain" for row in rows),
            "retry_launches": sum(bool(row.get("retry_of")) for row in charged),
            "distinct_random_configs": len({row["configuration_id"] for row in rows if row["role"] == "random"}),
            "consecutive_environment_errors": consecutive}

    def reserve_synthesis(self, seed, attempt_id, configuration_id, role, random_cap,
                          retry_of=None, retry_reason=None, reference_complete_median_s=None):
        with FileLock(self.lock_path):
            _, attempts = self._fold()
            if attempt_id in attempts:
                old = attempts[attempt_id]
                if any(old.get(k) != v for k, v in {"seed":seed, "configuration_id":configuration_id,
                        "role":role, "retry_of":retry_of}.items()):
                    raise ValueError("Attempt identity changed on resume")
                return old
            if seed not in SEEDS or role not in ROLES or not attempt_id or not configuration_id:
                raise ValueError("Invalid search attempt")
            if type(random_cap) is not int or not 1 <= random_cap <= 12:
                raise ValueError("Use the frozen finite random cap")
            phase = self.phase("search_"+str(seed))
            if phase["status"] != "active" or self.remaining(phase["phase_id"]) <= 60:
                raise ValueError("Search is closed or only cleanup time remains")
            if reference_complete_median_s is None:
                raise ValueError("An actual complete-reference median is required before a new search trial")
            if not self.can_start_trial(phase["phase_id"], reference_complete_median_s):
                raise ValueError("Insufficient useful-attempt reserve")
            counts = self.search_counters(seed)
            if counts["charged_synthesis_launches"] >= 16 or counts["consecutive_environment_errors"] >= 2:
                raise ValueError("Search launch/environment stop cap reached")
            same = [row for row in attempts.values() if row["seed"] == seed and row["configuration_id"] == configuration_id]
            if retry_of:
                original = attempts.get(retry_of, {})
                result = original.get("result", {})
                if (original.get("seed") != seed or original.get("configuration_id") != configuration_id
                        or original.get("role") != role or original.get("retry_of") or not retry_reason
                        or result.get("retry_class") != "documented_transient_infrastructure_failure"
                        or result.get("execution_status") not in {"environment_error", "tool_error"}
                        or not result.get("retry_reason") or counts["retry_launches"] >= 2
                        or any(row.get("retry_of") for row in same)):
                    raise ValueError("No permitted transient infrastructure retry")
            elif same:
                raise ValueError("A repeated configuration needs its one explicit infrastructure retry")
            elif role == "random" and counts["distinct_random_configs"] >= random_cap:
                raise ValueError("Distinct randomized configuration cap reached")
            elif role != "random" and any(row["seed"] == seed and row["role"] == role for row in attempts.values()):
                raise ValueError("Fixed control already requested")
            event = self._event("synthesis_reserved", seed=seed, phase_id=phase["phase_id"],
                attempt_id=attempt_id, configuration_id=configuration_id, role=role,
                retry_of=retry_of, retry_reason=retry_reason, reserved_utc=self.clock(),
                original_deadline_utc=phase["deadline_utc"])
            self.ledger.append(event)
            return self._fold()[1][attempt_id]

    def synthesis_started(self, attempt_id, identity):
        if not identity or not identity.get("pid") or identity.get("birth") is None:
            raise ValueError("Actual process birth identity is required")
        return self._launch_disposition(attempt_id, "synthesis_started", identity=identity)

    def synthesis_prevented(self, attempt_id, reason):
        if not reason:
            raise ValueError("Explicit proof/reason of pre-spawn prevention is required")
        return self._launch_disposition(attempt_id, "synthesis_prevented", reason=reason)

    def _launch_disposition(self, attempt_id, event, **evidence):
        with FileLock(self.lock_path):
            row = self._fold()[1][attempt_id]
            target = "started" if event == "synthesis_started" else "prevented"
            if row["launch_state"] != "uncertain":
                if row["launch_state"] == target and all(row["launch_evidence"].get(k) == v for k,v in evidence.items()):
                    return row
                raise ValueError("Launch disposition is immutable")
            self.ledger.append(self._event(event, attempt_id=attempt_id, utc=self.clock(), **evidence))
            return self._fold()[1][attempt_id]

    def complete_attempt(self, attempt_id, result):
        with FileLock(self.lock_path):
            row = self._fold()[1][attempt_id]
            fingerprint = digest(result)
            if "result" in row:
                if row["result_digest"] != fingerprint:
                    raise ValueError("Completed attempt evidence changed")
                return row
            self.ledger.append(self._event("attempt_completed", attempt_id=attempt_id,
                result=result, result_digest=fingerprint, recorded_utc=self.clock()))
            return self._fold()[1][attempt_id]


def resolved_stage_caps(reference_durations):
    """Three successful reference (synthesis_s,proof_s) records -> frozen caps."""
    if len(reference_durations) != 3:
        raise ValueError("Exactly three successful reference stage durations are required")
    syn = [_number(row["synthesis_s"]) for row in reference_durations]
    proof = [_number(row["proof_s"]) for row in reference_durations]
    if min(syn+proof) <= 0 or max(syn) > 1800 or max(proof) > 900:
        raise ValueError("Reference duration is absent or exceeds the admission hard cap")
    return {"synthesis_timeout_s": math.ceil(min(1800, max(600, 4*max(syn)))),
        "proof_timeout_s": math.ceil(min(900, max(300, 4*max(proof))))}
