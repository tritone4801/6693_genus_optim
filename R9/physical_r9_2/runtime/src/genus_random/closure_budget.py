"""Frozen v3 owner budgets; v1/v2 ledgers remain readable but cannot execute."""
from pathlib import Path
import hashlib
import json
import math
import os
import re
import sys
import time
from .ledger import Ledger, FileLock
from .cadpc_protocol import PROTOCOLS as CADPC_PROTOCOLS, RANDOM as CADPC_RANDOM, is_random, validate_envelope

V2 = "recovery_budget_envelope_v2"
V3 = "sha256_execution_budget_v3"
ROLES = {"evidence", "software", "resource_deployment", "model_qualification",
         "fixed_validation", "publication", "readiness", "search", "confirmation"}
NATIVE_ROLES = {'physical_sha_trial':'fixed_validation', 'r9_proof_fixture': 'model_qualification', 
    "model_load_probe": "model_qualification", "model_tiny_probe": "model_qualification",
    "fixed_sha_trial": "fixed_validation", "fresh_control_sha_trial": "search",
    "random_sha_trial": "search", "confirmation_sha_trial": "confirmation"}
TRIALS = {"physical_sha_trial", "fixed_sha_trial", "fresh_control_sha_trial", "random_sha_trial",
          "confirmation_sha_trial"}
MUTATIONS = {"workspace_bootstrap", "bounded_deployment"}
PENDING_STATUSES = {"incomplete", "observation_pending", "budget_exhausted", "blocked"}
EPS = 1e-5
RECOVERY_PROTOCOL = 'SHA256_ASAP7_R9_1_EPOCH2_20261028'
PHYSICAL_PROTOCOL = 'SHA256_ASAP7_R9_2_PHYSICAL_20261029'


def recovery_clock(envelope):
    """The authorized successor inherits absolute clocks; it gets no new hours."""
    value = envelope.get('recovery_clock')
    if envelope.get('protocol_id') != RECOVERY_PROTOCOL:
        if value is not None:
            raise ValueError('Recovery clock requires the exact successor protocol')
        return None
    if not isinstance(value, dict) or value.get('schema') != 'r9_1_recovery_clock_v1':
        raise ValueError('Successor requires immutable inherited clocks')
    for key in ('original_started_at', 'original_started_monotonic', 'owner_deadline',
                'owner_deadline_monotonic', 'qualification_deadline', 'qualification_deadline_monotonic'):
        _number(value.get(key), key)
    for deadline, start, cap in (('owner_deadline','original_started_at',28800),
        ('owner_deadline_monotonic','original_started_monotonic',28800),
        ('qualification_deadline','original_started_at',3600),
        ('qualification_deadline_monotonic','original_started_monotonic',3600)):
        _same(value[deadline]-value[start],cap,'Inherited '+deadline)
    if not isinstance(value.get('boot_id'),str) or not value['boot_id']:
        raise ValueError('Inherited boot identity is required')
    expected={'prior_qualification_attempts':2,'replacement_qualification_attempt_cap':2,
              'total_qualification_attempt_cap':4,
              'full_trial_caps':{'baseline':5,'screen_and_refine':18,'confirmation':4}}
    if any(value.get(k)!=v for k,v in expected.items()):
        raise ValueError('Authorized recovery attempt caps differ')
    return value


def phase_deadlines(envelope, pid, utc, mono, pre, physical_anchor=None):
    spec=phase_spec(envelope,pid)
    deadline, mono_deadline=utc+spec['allowance_s']-pre,mono+spec['allowance_s']-pre
    inherited=recovery_clock(envelope)
    if inherited:
        deadline=min(deadline,inherited['owner_deadline'])
        mono_deadline=min(mono_deadline,inherited['owner_deadline_monotonic'])
        if spec['budget_group']=='qualification':
            deadline=min(deadline,inherited['qualification_deadline'])
            mono_deadline=min(mono_deadline,inherited['qualification_deadline_monotonic'])
    if envelope.get('protocol_id') == PHYSICAL_PROTOCOL and physical_anchor:
        deadline=min(deadline,physical_anchor['started_utc']+21600)
        mono_deadline=min(mono_deadline,physical_anchor['started_monotonic']+21600)
    return deadline,mono_deadline

def _number(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError("Invalid " + name)
    return float(value)

def _same(a, b, name):
    if abs(_number(a, name) - _number(b, name)) > EPS:
        raise ValueError(name + " differs")

def clock_domain():
    if sys.platform == "linux":
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    elif os.name == "nt":
        # Controller-only fallback. This is a conservative boot-epoch grouping,
        # not a verified kernel boot ID; native/mutation admission below requires
        # the project's Linux/WSL control plane with its actual boot UUID.
        import ctypes
        uptime = ctypes.windll.kernel32.GetTickCount64
        uptime.restype = ctypes.c_ulonglong
        boot = "windows-boot-" + str(round((time.time() - uptime() / 1000) / 60))
    else:
        raise ValueError("No verified boot-scoped clock on this platform")
    return {"platform": sys.platform, "boot_id": boot, "clock": "time.monotonic"}

def phase_specs(envelope):
    if envelope.get("schema") == V3:
        inherited=recovery_clock(envelope)
        if envelope.get('protocol_id') in CADPC_PROTOCOLS:
            validate_envelope(envelope)
        rows = envelope.get("phases", [])
        result = {}
        for row in rows:
            pid = row.get("phase_id")
            if not isinstance(pid, str) or not pid or pid in result:
                raise ValueError("Invalid or duplicate phase identity")
            if row.get("role") not in ROLES or row.get("max_open_instances") != 1:
                raise ValueError("Unknown role or reopen policy")
            cap = _number(row.get("wall_cap_s"), "phase cap", 0.000001)
            for op in row.get("native_operations", []):
                kind = op.get("operation_class")
                if NATIVE_ROLES.get(kind) != row["role"]:
                    raise ValueError("Unknown/disallowed native operation class")
                if type(op.get("max_attempts")) is not int or op["max_attempts"] < 1:
                    raise ValueError("Invalid attempt limit")
                _number(op.get("wall_cap_s"), "operation cap", 0.000001)
            kinds = [op["operation_class"] for op in row.get("native_operations", [])]
            if len(kinds) != len(set(kinds)):
                raise ValueError("Duplicate native class")
            for mutation in row.get("remote_mutation_operations", []):
                if mutation not in MUTATIONS or row["role"] != "resource_deployment":
                    raise ValueError("Unknown/disallowed mutation class")
            result[pid] = dict(row, allowance_s=cap)
        if not result:
            raise ValueError("Empty phase specification")
        groups = group_caps(envelope)
        for pid, row in result.items():
            if row["budget_group"] not in groups:
                raise ValueError("Unknown phase group")
            if any(dep not in result for dep in row.get("depends_on", [])):
                raise ValueError("Unknown predecessor")
            reserve_s(envelope, pid, specs=result)
        listed = [p for g in envelope["groups"] for p in g["phase_ids"]]
        if len(listed) != len(set(listed)) or set(listed) != set(result):
            raise ValueError("Phase group membership differs")
        for g in envelope["groups"]:
            if any(result[p]["budget_group"] != g["group_id"] for p in g["phase_ids"]):
                raise ValueError("Phase belongs to wrong group")
        if envelope.get("active_phase_concurrency") != 1 or envelope.get("closed_phase_reopen") is not False or envelope.get("cross_phase_borrowing") is not False:
            raise ValueError("Unsupported phase execution policy")
        _number(envelope.get("total_wall_cap_s"), "total cap", 0.000001)
        if inherited:
            if total_cap(envelope)!=28800 or groups!={'qualification':3600,'baseline':5400,'screen_and_refine':14400,'confirmation':5400}:
                raise ValueError('Successor cannot change phase or global caps')
            for pid,kind,count,cap in (('Q_proof','r9_proof_fixture',2,900),('B','fixed_sha_trial',5,3000),
                                      ('E','random_sha_trial',18,3000),('C','confirmation_sha_trial',4,3000)):
                if result[pid]['native_operations']!=[{'operation_class':kind,'max_attempts':count,'wall_cap_s':cap}]:
                    raise ValueError('Successor operation allowance differs')
        return result
    if envelope.get("schema") == V2:
        return envelope["phase_specs"]
    if envelope.get("schema") in (None, "closure_envelope_v1") and "phase_allocations_s" in envelope:
        from .legacy_budget_records import phase_spec as legacy
        return {p: legacy(envelope, p) for p in envelope["phase_allocations_s"]}
    raise ValueError("Unknown budget schema")

def phase_spec(envelope, pid):
    specs = phase_specs(envelope)
    if pid not in specs:
        raise ValueError("Undeclared phase: " + str(pid))
    return specs[pid]

def group_caps(envelope):
    if envelope.get("schema") == V3:
        rows = envelope.get("groups", [])
        values = {g["group_id"]: _number(g["wall_cap_s"], "group cap", 0.000001) for g in rows}
        if len(values) != len(rows):
            raise ValueError("Duplicate group")
        return values
    return envelope.get("group_caps_s", {})

def total_cap(envelope):
    return _number(envelope.get("total_wall_cap_s", envelope.get("total_cap_s")), "total cap", 0.000001)

def reserve_s(envelope, pid, *, specs=None):
    spec = (specs or phase_specs(envelope))[pid]
    if envelope.get("schema") != V3:
        raise ValueError("Legacy reserve is read-only")
    values = envelope.get("reserve_by_role_s", {})
    if envelope.get('protocol_id') == PHYSICAL_PROTOCOL and pid == 'P':
        if envelope.get('owner_final_reserve_s') != 600:
            raise ValueError('Physical final reserve must remain 600 seconds')
        return 600
    try:
        return sum(_number(values[key], "reserve") for key in spec["reserve_keys"])
    except KeyError as error:
        raise ValueError("Undeclared reserve key") from error

def operation_policy(envelope, pid, kind):
    spec = phase_spec(envelope, pid)
    if envelope.get("schema") != V3:
        raise ValueError("Legacy operation policy is read-only")
    for op in spec["native_operations"]:
        if op["operation_class"] == kind:
            return dict(op, max_launches=op["max_attempts"], stage_cap_s=op["wall_cap_s"], child_cap_s=op["wall_cap_s"])
    raise ValueError("Native class disallowed by owner role")

def _elapsed(start, end):
    """UTC is a deadline bound, never a replacement for same-boot elapsed."""
    if start.get("clock_domain") and end.get("clock_domain") != start["clock_domain"]:
        raise ValueError("Clock domain/boot disagreement requires pending disposition")
    return _number(end["ended_monotonic"] - start["started_monotonic"], "monotonic elapsed")

def _pending(admitted, terminal):
    return set(admitted) - set(terminal)

def validate_budget_records(envelope, events, *, envelope_sha256=None, require_terminal=False):
    if envelope.get("schema") != V3:
        phase_specs(envelope)  # reject unknown, retain exact historical semantics
        from .legacy_budget_records import validate_budget_records as legacy
        return legacy(envelope, events, envelope_sha256=envelope_sha256, require_terminal=require_terminal)
    specs = phase_specs(envelope)
    inherited=recovery_clock(envelope)
    phases, admitted, terminal, counts, observations = {}, {}, {}, {}, {}
    for event in events:
        kind, pid = event.get("event"), event.get("phase_id")
        if event.get("envelope_sha256") and envelope_sha256 and event["envelope_sha256"] != envelope_sha256:
            raise ValueError("Frozen envelope identity differs")
        state_event = kind in {"phase_started", "phase_finished", "native_admitted", "mutation_admitted", "native_terminal", "mutation_terminal"}
        if state_event and (pid not in specs or not event.get("envelope_sha256")):
            raise ValueError("Declared owner/envelope identity required")
        if kind == "phase_started":
            spec = specs[pid]
            domain = event.get("clock_domain")
            bootstrap = (not phases and pid == "P0_evidence" and spec["role"] == "evidence"
                         and not spec["native_operations"] and not spec["remote_mutation_operations"]
                         and isinstance(event.get("bootstrap_scope"), str) and event["bootstrap_scope"]
                         and isinstance(event.get("goal_observed_start_utc"), (int, float)))
            if not bootstrap and (not isinstance(domain, dict)
                    or domain.get("platform") not in {"linux", "win32"}
                    or not isinstance(domain.get("boot_id"), str) or not domain["boot_id"]
                    or domain.get("clock") != "time.monotonic"):
                raise ValueError("Phase clock domain and boot identity required")
            if pid in phases:
                raise ValueError("Phase reopened: " + pid)
            if any(p["status"] == "active" for p in phases.values()):
                raise ValueError("Simultaneous active phases")
            if any(dep not in phases or phases[dep]["status"] == "active" for dep in spec["depends_on"]):
                raise ValueError("Required predecessor not terminal")
            for key in ("role", "budget_group", "native_operations", "remote_mutation_operations", "allowance_s"):
                if event.get(key) != spec[key]:
                    raise ValueError("Phase specification differs: " + key)
            pre = _number(event.get("prestart_measured_charge_s", 0), "prestart charge")
            _number(event["started_utc"], "start UTC")
            _number(event["started_monotonic"], "start monotonic")
            physical_anchor=None
            if envelope.get('protocol_id') == PHYSICAL_PROTOCOL:
                physical_anchor=event.get('physical_owner_clock')
                if not isinstance(physical_anchor,dict):raise ValueError('Physical owner absolute clocks missing')
                if physical_anchor.get('boot_id')!=domain['boot_id']:raise ValueError('Physical owner boot differs')
                if phases and physical_anchor!=next(iter(phases.values()))['physical_owner_clock']:
                    raise ValueError('Physical owner clock reset')
                previous=list(phases.values())[-1] if phases else physical_anchor
                previous_utc=previous.get('ended_utc',previous.get('started_utc'))
                previous_mono=previous.get('ended_monotonic',previous.get('started_monotonic'))
                _same(event.get('prestart_observed_utc'),previous_utc,'Physical preceding UTC')
                _same(event.get('prestart_observed_monotonic'),previous_mono,'Physical preceding monotonic')
                _same(pre,max(event['started_utc']-previous_utc,event['started_monotonic']-previous_mono),'Physical elapsed prestart')
            utc_deadline,mono_deadline=phase_deadlines(envelope,pid,event['started_utc'],event['started_monotonic'],pre,physical_anchor)
            _same(event["original_deadline_utc"], utc_deadline, "Original phase interval")
            _same(event["original_deadline_monotonic"], mono_deadline, "Monotonic phase interval")
            if inherited:
                if domain!={'platform':'linux','boot_id':inherited['boot_id'],'clock':'time.monotonic'}:
                    raise ValueError('Inherited WSL boot clock differs')
                prior=list(phases.values())[-1] if phases else None
                prior_utc=prior['ended_utc'] if prior else inherited['original_started_at']
                prior_mono=prior['ended_monotonic'] if prior else inherited['original_started_monotonic']
                _same(event.get('prestart_observed_utc'),prior_utc,'Inherited preceding UTC')
                _same(event.get('prestart_observed_monotonic'),prior_mono,'Inherited preceding monotonic')
                _same(pre,max(event['started_utc']-prior_utc,event['started_monotonic']-prior_mono),'Inherited elapsed prestart')
                if event['started_utc']>=utc_deadline or event['started_monotonic']>=mono_deadline:
                    raise ValueError('Inherited phase deadline already exhausted')
            elif pre and not physical_anchor:
                if phases:
                    previous = list(phases.values())[-1]
                    _same(pre, event["started_utc"] - previous["ended_utc"], "Observed interphase cost")
                else:
                    _same(pre, event["started_utc"] - event.get("goal_observed_start_utc", event.get("prestart_observed_utc", event["started_utc"])), "Observed initial cost")
            phases[pid] = dict(event, status="active")
        elif kind == "phase_finished":
            old = phases.get(pid)
            if not old or old["status"] != "active":
                raise ValueError("Unmatched phase terminal")
            if not isinstance(event.get("status"), str) or event["status"] in ("", "active"):
                raise ValueError("Terminal status required")
            _number(event.get('ended_utc'),'terminal UTC')
            elapsed = _elapsed(old, event)
            pre = old.get("prestart_measured_charge_s", 0)
            tail = _number(event.get("conservative_tail_charge_s", 0), "tail")
            expected = reserve_s(envelope, pid, specs=specs) if specs[pid]["role"] == "publication" else 0
            if tail and (not expected or tail != expected):
                raise ValueError("Unallocated publication tail")
            _same(event["measured_elapsed_s"], elapsed, "Measured accounting")
            _same(event.get("prestart_measured_charge_s", 0), pre, "Prestart accounting")
            _same(event["charged_s"], elapsed + pre + tail, "Cost not elapsed plus prestart plus tail once")
            _same(event["original_deadline_utc"], old["original_deadline_utc"], "Deadline at closure")
            _same(event["overrun_s"], max(0, elapsed + pre + tail - old["allowance_s"]), "Overrun")
            if tail and elapsed + pre + tail > old["allowance_s"] + EPS:
                raise ValueError("Publication tail exceeds owner")
            if event["status"] == "skipped" and (not old.get("conditional_skip") or not event.get("details", {}).get("reason") or not event["details"].get("gate_evidence")):
                raise ValueError("Conditional skip lacks gate evidence")
            if any(admitted[op]["phase_id"] == pid for op in _pending(admitted, terminal)) and event["status"] not in PENDING_STATUSES:
                raise ValueError("Pending operation requires explicit incomplete owner closure")
            pending=[op for op in _pending(admitted,terminal) if admitted[op]['phase_id']==pid]
            known=[row for op,row in observations.items() if admitted[op]['phase_id']==pid]
            if event.get('native_pending_count',0)!=len(pending):
                raise ValueError('Pending operation count differs')
            for output,field in (('native_elapsed_nested_s','native_elapsed_s'),('cpu_user_plus_system_s','cpu_user_plus_system_s')):
                expected_cost=None if pending or any(row.get(field) is None and row.get('native_executed') is not False for row in known) else sum(row.get(field,0) or 0 for row in known)
                if output in event and event[output]!=expected_cost:
                    raise ValueError('Nested actual cost differs: '+output)
            phases[pid].update(event)
        elif kind in ("native_admitted", "mutation_admitted"):
            phase = phases.get(pid)
            if not phase or phase["status"] != "active":
                raise ValueError("Admission under absent/closed owner")
            spec = specs[pid]
            mutation = kind == "mutation_admitted"
            op_class = event.get("kind")
            if mutation:
                if op_class not in spec["remote_mutation_operations"] or spec["role"] != "resource_deployment":
                    raise ValueError("Mutation class disallowed by owner role")
                rule = {"wall_cap_s": 120, "max_attempts": 1}
            else:
                rule = operation_policy(envelope, pid, op_class)
            cap = _number(event.get("stage_cap_s"), "operation cap", 0.000001)
            if cap > rule["wall_cap_s"]:
                raise ValueError("Native/mutation cap exceeds frozen specification")
            op = event.get("operation_id")
            if not isinstance(op, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", op) or op in admitted:
                raise ValueError("Operation identity duplicated or invalid")
            if _pending(admitted, terminal):
                raise ValueError("Previous operation pending reconciliation")
            key = (pid, op_class)
            counts[key] = counts.get(key, 0) + 1
            if counts[key] > rule["max_attempts"]:
                raise ValueError("Operation count exceeds frozen specification")
            for name, value in {"owner_phase_started_utc": phase["started_utc"], "role": spec["role"], "original_phase_deadline_utc": phase["original_deadline_utc"]}.items():
                if event.get(name) != value:
                    raise ValueError("Operation owner identity differs: " + name)
            if event.get("clock_domain") != phase.get("clock_domain"):
                raise ValueError("Admission clock namespace disagreement")
            now = _number(event.get("observed_utc"), "admission UTC")
            mono = _number(event.get("observed_monotonic"), "admission monotonic")
            reserve = reserve_s(envelope, pid, specs=specs)
            remaining = min(phase["original_deadline_utc"] - now, phase["original_deadline_monotonic"] - mono)
            def observed_charge(p):
                if p['status'] != 'active':
                    return p['charged_s']
                return _number(mono-p['started_monotonic'], 'active elapsed') + p.get('prestart_measured_charge_s',0)
            total_used = sum(observed_charge(p) for p in phases.values())
            group_used = sum(observed_charge(p) for p in phases.values() if p['budget_group']==spec['budget_group'])
            remaining = min(remaining,total_cap(envelope)-total_used,group_caps(envelope)[spec['budget_group']]-group_used)
            deadline = _number(event.get("effective_deadline_utc"), "operation deadline")
            mono_deadline = _number(event.get("effective_deadline_monotonic"), "operation monotonic deadline")
            if now < phase["started_utc"] or mono < phase["started_monotonic"] or deadline <= now or mono_deadline <= mono:
                raise ValueError("Invalid admission time interval")
            if deadline > min(now + cap, phase["original_deadline_utc"] - reserve) + EPS or mono_deadline > min(mono + cap, phase["original_deadline_monotonic"] - reserve) + EPS:
                raise ValueError("Operation deadline exceeds owner or stage")
            if deadline > now+remaining-reserve+EPS or mono_deadline > mono+remaining-reserve+EPS:
                raise ValueError('Operation exceeds group or total budget')
            if op_class in TRIALS:
                trial = envelope["native_trial"]
                child_cleanup = _number(trial["child_cleanup_reserve_s"], "child reserve")
                minimum = _number(trial["minimum_child_execution_allowance_s"], "minimum child allowance")
                if remaining + EPS < reserve + child_cleanup + minimum:
                    raise ValueError("Insufficient complete trial execution after all reserves")
                bound = event.get("bindings", {})
                for name, value in {"reproduction_id": op, "owner_phase_id": pid, "owner_phase_start": phase["started_utc"], "owner_envelope_sha256": envelope_sha256 or event["envelope_sha256"]}.items():
                    if bound.get(name) != value:
                        raise ValueError("Complete-trial owner binding differs: " + name)
                if not all(bound.get(name) for name in ("model_id", "experiment_id", "input_set_sha256", "plan_sha256")):
                    raise ValueError("Complete-trial model/experiment/plan/input binding required")
                for name in ("plan_sha256", "input_set_sha256"):
                    if not isinstance(bound[name], str) or not re.fullmatch(r"[0-9a-f]{64}", bound[name]):
                        raise ValueError("Complete digest required: " + name)
                execution = _number(bound.get("execution_deadline_utc"), "execution deadline")
                child = _number(bound.get("child_deadline_utc"), "child deadline")
                if execution > child - child_cleanup + EPS or child > deadline + EPS or execution - now < minimum - EPS:
                    raise ValueError("Complete child execution/deadlines differ")
            admitted[op] = event
        elif kind in ("native_terminal", "mutation_terminal"):
            op = event.get("operation_id")
            if op not in admitted:
                raise ValueError("Operation terminal has no admission")
            row = admitted[op]
            late=event.get('late_reconciliation')
            if phases[pid]['status']!='active' and envelope.get('protocol_id')==PHYSICAL_PROTOCOL and late:
                phase_end=next(e for e in reversed(events[:events.index(event)]) if e.get('event')=='phase_finished' and e.get('phase_id')==pid)
                expected_hash=hashlib.sha256(json.dumps(phase_end,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                if (event.get('terminal') is not True or late.get('original_phase_finished_sha256')!=expected_hash
                    or late.get('no_new_launch') is not True or event.get('observed_utc',0)<phase_end['ended_utc']
                    or event.get('observed_monotonic',0)<phase_end['ended_monotonic']
                    or event.get('clock_domain')!=phase_end['clock_domain']):
                    raise ValueError('Late physical terminal does not bind original closure and same clock')
            elif phases[pid]['status']!='active':
                raise ValueError('Terminal belongs to closed owner without exact late reconciliation')
            if row["phase_id"] != pid:
                raise ValueError("Terminal belongs to another/closed owner")
            if (kind == "mutation_terminal") != (row["event"] == "mutation_admitted"):
                raise ValueError("Terminal operation class differs")
            if type(event.get("terminal")) is not bool:
                raise ValueError("Explicit terminal or pending disposition required")
            for key in ("native_elapsed_s", "cpu_user_plus_system_s"):
                if event.get(key) is not None:
                    _number(event[key], key)
            prior = observations.get(op)
            if prior and prior["terminal"] is True:
                if event["terminal"] is not True:
                    raise ValueError("Confirmed terminal cannot become pending")
                for key in ("native_executed", "native_elapsed_s", "cpu_user_plus_system_s"):
                    if prior.get(key) is not None and event.get(key) != prior[key]:
                        raise ValueError("Repeated terminal contradicts known " + key)
            observations[op] = event
            if event["terminal"]:
                terminal[op] = event
    if envelope.get('protocol_id')==PHYSICAL_PROTOCOL:
        for pid,phase in phases.items():
            phase['unresolved_operations_after_reconciliation']=sorted(op for op in _pending(admitted,terminal) if admitted[op]['phase_id']==pid)
    if require_terminal and any(p["status"] == "active" for p in phases.values()):
        raise ValueError("Active phase remains")
    return phases

class ClosureBudget:
    def __init__(self, repair, clock=time.time, *, monotonic_clock=time.monotonic, domain=None):
        self.root = Path(repair).resolve()
        self.clock, self.monotonic = clock, monotonic_clock
        self.domain = domain if domain is not None else clock_domain()
        self.envelope_path = self.root / "envelope.json"
        raw = self.envelope_path.read_bytes()
        self.envelope, self.envelope_sha256 = json.loads(raw), hashlib.sha256(raw).hexdigest()
        self.binding_path = self.root / 'binding.json'
        self.binding_sha256 = hashlib.sha256(self.binding_path.read_bytes()).hexdigest() if self.binding_path.is_file() else None
        self.ledger = Ledger(self.root / "ledger.jsonl")
        self.publication = Ledger(self.root / "publication_ledger.jsonl")
    def events(self):
        return self.ledger.events() + self.publication.events()
    def _unchanged(self):
        if hashlib.sha256(self.envelope_path.read_bytes()).hexdigest() != self.envelope_sha256:
            raise ValueError("Owner envelope changed")
        if self.binding_sha256:
            if not self.binding_path.is_file() or hashlib.sha256(self.binding_path.read_bytes()).hexdigest() != self.binding_sha256:
                raise ValueError('Owner binding changed')
            for event in self.events():
                if event.get('binding_sha256') and event['binding_sha256'] != self.binding_sha256:
                    raise ValueError('Frozen binding identity differs')
        if self.envelope.get("schema") == V3:
            name = "random_budget.json" if is_random(self.envelope.get("protocol_id")) else "recovery_budget.json"
            policy = self.root / "taskpack" / "config" / name
            if policy.is_file() and policy.read_bytes() != self.envelope_path.read_bytes():
                raise ValueError("Envelope differs from exact frozen task policy")
    def _execution(self):
        self._unchanged()
        if self.envelope.get("schema") != V3:
            raise ValueError("Legacy v1/v2 owner is read-only; no new execution or reopening")
        if self.envelope.get('protocol_id') in CADPC_PROTOCOLS:
            validate_envelope(self.envelope)
    def phases(self):
        self._unchanged()
        return validate_budget_records(self.envelope, self.events(), envelope_sha256=self.envelope_sha256)
    def spec(self, pid):
        return phase_spec(self.envelope, pid)
    def reserve_s(self, pid):
        return reserve_s(self.envelope, pid)
    def operation_policy(self, pid, kind):
        return operation_policy(self.envelope, pid, kind)
    def _clock_check(self, row):
        if row.get("clock_domain") != self.domain:
            raise ValueError("Clock domain/boot disagreement; no new operation")
        if self.monotonic() < row["started_monotonic"]:
            raise ValueError("Monotonic clock reversed")
    def active(self, pid):
        self._execution()
        row = self.phases().get(pid)
        if not row or row["status"] != "active":
            raise ValueError("Authorized phase is not active: " + pid)
        self._clock_check(row)
        if self.clock() >= row["original_deadline_utc"] or self.monotonic() >= row["original_deadline_monotonic"]:
            raise ValueError("Original phase deadline expired: " + pid)
        return row
    def _charge(self, row):
        if row["status"] != "active":
            return row["charged_s"]
        self._clock_check(row)
        return self.monotonic() - row["started_monotonic"] + row.get("prestart_measured_charge_s", 0)
    def _balances(self, pid, now=None):
        phases = self.phases()
        used = sum(self._charge(row) for row in phases.values())
        group = self.spec(pid)["budget_group"]
        group_used = sum(self._charge(row) for p, row in phases.items() if self.spec(p)["budget_group"] == group)
        available=min(total_cap(self.envelope) - used, group_caps(self.envelope)[group] - group_used)
        if self.envelope.get('protocol_id') == PHYSICAL_PROTOCOL and phases:
            anchor=next(iter(phases.values()))['physical_owner_clock']
            if self.domain.get('boot_id')!=anchor['boot_id']:raise ValueError('Physical owner boot changed')
            available=min(available,anchor['started_utc']+21600-self.clock(),
                          anchor['started_monotonic']+21600-self.monotonic())
        inherited=recovery_clock(self.envelope)
        if inherited:
            if self.domain!={'platform':'linux','boot_id':inherited['boot_id'],'clock':'time.monotonic'}:
                raise ValueError('Inherited WSL boot clock differs')
            available=min(available,inherited['owner_deadline']-self.clock(),
                          inherited['owner_deadline_monotonic']-self.monotonic())
            if group=='qualification':
                available=min(available,inherited['qualification_deadline']-self.clock(),
                              inherited['qualification_deadline_monotonic']-self.monotonic())
        if is_random(self.envelope.get('protocol_id')) and self.binding_sha256:
            binding=json.loads(self.binding_path.read_text())
            aggregate=_number(binding.get('aggregate_wall_cap_s'),'aggregate cap',0.000001)
            if self.envelope['protocol_id']==CADPC_RANDOM:
                if aggregate!=60600:raise ValueError('Fixed-cadpc A+B+C aggregate cap differs')
                from .cadpc_protocol import repair_cost_binding
                repair=repair_cost_binding(self.root,binding)
                parent=(_number(binding.get('parent_native_charged_s'),'parent B charged cost')
                        +repair['charged_s'])
            else:
                parent=_number(binding.get('parent_R3_charged_s'),'parent R3 charged cost')
            available=min(available,aggregate-parent-used)
        return available
    def remaining(self, pid):
        row = self.active(pid)
        return max(0, min(row["original_deadline_utc"] - self.clock(), row["original_deadline_monotonic"] - self.monotonic(), self._balances(pid)))
    def effective_child_cap(self, pid):
        return max(0, min(self.envelope["native_trial"]["complete_child_cap_s"], self.remaining(pid) - self.reserve_s(pid)))
    def _ledger_for(self, pid):
        return self.publication if self.spec(pid)["role"] == "publication" else self.ledger
    def _start_row(self, pid, phases, *, prestart_observed_utc=None, conditional_skip=False):
        spec = self.spec(pid)
        if pid in phases or any(p["status"] == "active" for p in phases.values()):
            raise ValueError("No phase restart/reopen or simultaneous phase")
        if any(dep not in phases or phases[dep]["status"] == "active" for dep in spec["depends_on"]):
            raise ValueError("Required predecessor absent or active")
        now, mono = self.clock(), self.monotonic()
        previous = list(phases.values())[-1]["ended_utc"] if phases else prestart_observed_utc
        pre = _number(now - previous, "observed prestart") if previous is not None else 0
        inherited=recovery_clock(self.envelope)
        previous_mono=None
        if inherited:
            previous=list(phases.values())[-1]['ended_utc'] if phases else inherited['original_started_at']
            previous_mono=list(phases.values())[-1]['ended_monotonic'] if phases else inherited['original_started_monotonic']
            pre=_number(max(now-previous,mono-previous_mono),'inherited observed prestart')
        physical_anchor=None
        if self.envelope.get('protocol_id') == PHYSICAL_PROTOCOL:
            if phases:
                physical_anchor=next(iter(phases.values()))['physical_owner_clock']
            elif (self.root/'keeper_identity.json').is_file():
                identity=json.loads((self.root/'keeper_identity.json').read_bytes())
                physical_anchor={k:identity[k] for k in ('started_utc','started_monotonic','boot_id')}
            else:
                raise ValueError('Physical keeper must establish the original clock before setup')
            previous=list(phases.values())[-1]['ended_utc'] if phases else physical_anchor['started_utc']
            previous_mono=list(phases.values())[-1]['ended_monotonic'] if phases else physical_anchor['started_monotonic']
            pre=_number(max(now-previous,mono-previous_mono),'physical elapsed prestart')
        deadline,mono_deadline=phase_deadlines(self.envelope,pid,now,mono,pre,physical_anchor)
        row = dict(event="phase_started", schema="execution_phase_event_v3", phase_id=pid,
            started_utc=now, started_monotonic=mono, clock_domain=self.domain,
            original_deadline_utc=deadline,
            original_deadline_monotonic=mono_deadline,
            prestart_measured_charge_s=pre, prestart_observed_utc=previous,
            prestart_basis="observed previous owner terminal or caller observed task start",
            envelope_sha256=self.envelope_sha256, conditional_skip=conditional_skip)
        if inherited:
            row['prestart_observed_monotonic']=previous_mono
            row['prestart_basis']='same original boot; all prior Q and recovery wait charged once'
        if physical_anchor:
            row['physical_owner_clock']=physical_anchor
            row['prestart_observed_monotonic']=previous_mono
            row['prestart_basis']='same physical owner boot; setup and all interphase gaps charged once'
        for key in ("role", "budget_group", "native_operations", "remote_mutation_operations", "allowance_s"):
            row[key] = spec[key]
        if self.binding_sha256:
            row['binding_sha256'] = self.binding_sha256
        return row
    def start(self, pid, *, prestart_observed_utc=None):
        self._execution()
        with FileLock(self.root / ".phase.lock"):
            phases = self.phases()
            if self._balances(pid) <= 0:
                raise ValueError("Group/global budget exhausted")
            row = self._start_row(pid, phases, prestart_observed_utc=prestart_observed_utc)
            if row["prestart_measured_charge_s"] >= row["allowance_s"]:
                raise ValueError("Prestart exhausted owner; terminal skip required")
            validate_budget_records(self.envelope, self.events() + [row], envelope_sha256=self.envelope_sha256)
            self._ledger_for(pid).append(row)
            return row
    def skip(self, pid, reason, gate_evidence):
        self._execution()
        if not reason or not gate_evidence:
            raise ValueError("Explicit conditional reason and gate evidence required")
        with FileLock(self.root / ".phase.lock"):
            start = self._start_row(pid, self.phases(), conditional_skip=True)
            end = self._finish_row(pid, start, "skipped", {"reason": reason, "gate_evidence": gate_evidence}, False)
            validate_budget_records(self.envelope, self.events() + [start, end], envelope_sha256=self.envelope_sha256)
            self._ledger_for(pid).append_many([start, end])
            return end
    def _finish_row(self, pid, phase, status, details, publication_commit):
        self._clock_check(phase)
        now, mono = self.clock(), self.monotonic()
        measured = _number(mono - phase["started_monotonic"], "elapsed")
        pre = phase.get("prestart_measured_charge_s", 0)
        tail = self.reserve_s(pid) if publication_commit else 0
        if publication_commit and (self.spec(pid)["role"] != "publication" or min(phase["original_deadline_utc"] - now, phase["original_deadline_monotonic"] - mono, self._balances(pid)) < tail - EPS):
            raise ValueError("Publication reserve unavailable")
        rows = [r for r in self.events() if r.get("phase_id") == pid]
        admitted = {r["operation_id"]: r for r in rows if r.get("event") in ("native_admitted", "mutation_admitted")}
        costs = {r["operation_id"]: r for r in rows if r.get("event") in ("native_terminal", "mutation_terminal")}
        pending = set(admitted) - {op for op, row in costs.items() if row.get("terminal") is True}
        def nested(key):
            if pending or any(r.get(key) is None and r.get("native_executed") is not False for r in costs.values()):
                return None
            return sum(r.get(key, 0) or 0 for r in costs.values())
        return dict(event="phase_finished", schema="execution_phase_event_v3", phase_id=pid,
            ended_utc=now, ended_monotonic=mono, clock_domain=self.domain,
            original_deadline_utc=phase["original_deadline_utc"],
            status=status, measured_elapsed_s=measured, prestart_measured_charge_s=pre,
            conservative_tail_charge_s=tail, charged_s=measured + pre + tail,
            overrun_s=max(0, measured + pre + tail - phase["allowance_s"]),
            native_elapsed_nested_s=nested("native_elapsed_s"), cpu_user_plus_system_s=nested("cpu_user_plus_system_s"),
            native_pending_count=len(pending), cpu_scope="nested native only; controller CPU not profiled",
            stage_costs_nested=True, envelope_sha256=self.envelope_sha256, details=details or {})
    def finish(self, pid, status, details=None, publication_commit=False):
        self._execution()
        with FileLock(self.root / ".phase.lock"):
            phase = self.phases().get(pid)
            if not phase or phase["status"] != "active":
                raise ValueError("Cannot finish absent/closed phase")
            row = self._finish_row(pid, phase, status, details, publication_commit)
            validate_budget_records(self.envelope, self.events() + [row], envelope_sha256=self.envelope_sha256)
            self._ledger_for(pid).append(row)
            return row
    def record(self, pid, event):
        self._execution()
        phase = self.phases().get(pid)
        terminal = event.get("event") in ("native_terminal", "mutation_terminal")
        late=(self.envelope.get('protocol_id')==PHYSICAL_PROTOCOL and terminal
              and event.get('terminal') is True and event.get('late_reconciliation'))
        if not phase or phase["status"] != "active" and not late:
            raise ValueError("Owner phase is closed")
        if not terminal:
            self.active(pid)
        if event.get("event") in ("phase_started", "phase_finished"):
            raise ValueError("Use phase boundary APIs")
        row = dict(event, phase_id=pid, observed_utc=self.clock(), observed_monotonic=self.monotonic(),
            clock_domain=self.domain, envelope_sha256=self.envelope_sha256)
        validate_budget_records(self.envelope, self.events() + [row], envelope_sha256=self.envelope_sha256)
        self._ledger_for(pid).append(row)
        return row
    def _admit(self, pid, kind, operation_id, cap_s, max_launches, bindings, mutation):
        self._execution()
        if self.domain.get('platform')!='linux':
            raise ValueError('Native/mutation admission requires the verified Linux/WSL boot clock')
        cap = _number(cap_s, "operation cap", 0.000001)
        if not isinstance(operation_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", operation_id):
            raise ValueError("Safe unique operation identity required")
        with FileLock(self.root / ".native_admission.lock"):
            phase = self.active(pid)
            spec = self.spec(pid)
            rule = {"wall_cap_s": 120, "max_attempts": 1} if mutation else self.operation_policy(pid, kind)
            if mutation and kind not in spec["remote_mutation_operations"]:
                raise ValueError("Mutation class disallowed by owner")
            if type(max_launches) is not int or max_launches < 1 or cap > rule["wall_cap_s"]:
                raise ValueError("Frozen operation slot/cap exceeded")
            event_name = "mutation_admitted" if mutation else "native_admitted"
            events = self.events()
            admissions = [r for r in events if r.get("event") in ("native_admitted", "mutation_admitted")]
            terminal = {r["operation_id"] for r in events if r.get("event") in ("native_terminal", "mutation_terminal") and r.get("terminal") is True}
            for old in admissions:
                if old["operation_id"] == operation_id:
                    if old["phase_id"] != pid or old["kind"] != kind or old["stage_cap_s"] != cap or old.get("bindings", {}) != (bindings or {}):
                        raise ValueError("Same ID changed request")
                    return old  # observation/reconciliation, never a launch credit
            if any(r["operation_id"] not in terminal for r in admissions):
                raise ValueError("Prior operation pending reconciliation")
            if sum(r["phase_id"] == pid and r["kind"] == kind for r in admissions) >= min(max_launches, rule["max_attempts"]):
                raise ValueError("Operation allowance exhausted")
            remaining, reserve = self.remaining(pid), self.reserve_s(pid)
            effective = min(cap, remaining - reserve)
            if kind in TRIALS:
                trial = self.envelope["native_trial"]
                if effective - trial["child_cleanup_reserve_s"] < trial["minimum_child_execution_allowance_s"] - EPS:
                    raise ValueError("Insufficient complete trial execution allowance after all reserves")
            if effective <= 0:
                raise ValueError("Operation cleanup allowance exhausted")
            now, mono = self.clock(), self.monotonic()
            row = dict(event=event_name, kind=kind, operation_id=operation_id, stage_cap_s=cap,
                original_phase_deadline_utc=phase["original_deadline_utc"], owner_phase_started_utc=phase["started_utc"],
                role=spec["role"], effective_deadline_utc=min(now + effective, phase["original_deadline_utc"] - reserve),
                effective_deadline_monotonic=min(mono + effective, phase["original_deadline_monotonic"] - reserve),
                launch_counts_even_if_observation_uncertain=True, bindings=bindings or {})
            return self.record(pid, row)
    def admit_native(self, pid, kind, operation_id, cap_s, max_launches=None, bindings=None):
        maximum = self.operation_policy(pid, kind)["max_attempts"] if max_launches is None else max_launches
        return self._admit(pid, kind, operation_id, cap_s, maximum, bindings, False)
    def admit_mutation(self, pid, kind, operation_id, cap_s=120, bindings=None):
        return self._admit(pid, kind, operation_id, cap_s, 1, bindings, True)
