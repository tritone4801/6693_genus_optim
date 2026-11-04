"""Linux stage supervision with affinity confinement and ownership-safe cleanup.

The supervisor runs once per registered stage. Recovery observes that original
stage; it never repeats a launch because an SSH observation timed out.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
import ctypes
import errno
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
import time
from .common import ContractError, file_ref, identity, read_json, write_json
from .state import boot_id, boottime


def process_identity(pid):
    p = Path("/proc")/str(pid)
    fields = (p/"stat").read_text().rsplit(")", 1)[1].split()
    return {"pid": int(pid), "start_ticks": int(fields[19]), "boot_id": boot_id(),
            "uid": p.stat().st_uid, "pgid": int(fields[2])}


def same_process(bound):
    try:
        return process_identity(bound["pid"]) == bound
    except (OSError, KeyError, ValueError):
        return False


def group_members(pgid):
    result = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = (entry/"stat").read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == pgid and fields[0] != "Z":
                result.append(process_identity(int(entry.name)))
        except (OSError, ValueError):
            continue
    return sorted(result, key=lambda x: x["pid"])


def _owned_signal(bound, sig):
    """A pidfd pins the process across PID reuse before signaling."""
    if not same_process(bound):
        return False
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise ContractError("Qualified pidfd signaling is required for owned cleanup")
    try:
        fd = os.pidfd_open(bound["pid"])
    except ProcessLookupError:
        return False
    try:
        if not same_process(bound):
            return False
        signal.pidfd_send_signal(fd, sig)
        return True
    except ProcessLookupError:
        return False
    finally:
        os.close(fd)


def signal_anchored_group(leader, sig):
    """Signal a fresh session whose direct child leader is still unreaped.

    Holding that child unreaped reserves its PID, PGID and session identity.
    The inherited no-escape filter prevents descendants leaving the session;
    unrelated processes cannot join it. This works on the RHEL 4.18 kernel,
    which has no pidfd_open syscall, without a check-then-kill PID race.
    """
    if not same_process(leader) or leader["pid"] != leader["pgid"] or leader["uid"] != os.getuid():
        return False
    try:
        fields = (Path("/proc")/str(leader["pid"])/"stat").read_text().rsplit(")", 1)[1].split()
        if int(fields[1]) != os.getpid() or int(fields[3]) != leader["pid"]:
            return False
        # WNOWAIT proves the direct-child relationship and never frees its PID.
        os.waitid(os.P_PID, leader["pid"], os.WEXITED | os.WNOHANG | os.WNOWAIT)
        os.killpg(leader["pgid"], sig)
        return True
    except (ChildProcessError, ProcessLookupError, FileNotFoundError):
        return False


def confine_native_process(cpus):
    """Bind first, then deny widening affinity or escaping the owned group.

    An unprivileged, inherited seccomp filter prevents sched_setaffinity in the
    actual tools and descendants. This is stronger than merely sampling taskset.
    Native qualification must demonstrate compatibility before enabling a run.
    """
    if platform.machine() != "x86_64" or sys.platform != "linux":
        raise ContractError("The qualified confinement profile is Linux x86-64 only")
    os.sched_setaffinity(0, set(cpus))
    if os.sched_getaffinity(0) != set(cpus):
        raise ContractError("Stage CPU-affinity readback differs")
    class Filter(ctypes.Structure):
        _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint32)]
    class Program(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ushort), ("filters", ctypes.POINTER(Filter))]
    # BPF: reject other architectures; deny affinity changes, setpgid and setsid.
    instructions = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xc000003e), (0x06, 0, 0, 0x80000000), (0x20, 0, 0, 0)]
    for syscall in (203, 109, 112):
        instructions += [(0x15, 0, 1, syscall), (0x06, 0, 0, 0x00050000 | errno.EPERM)]
    instructions += [(0x06, 0, 0, 0x7fff0000)]
    filters = (Filter * len(instructions))(*(Filter(*x) for x in instructions))
    program = Program(len(instructions), filters)
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    for args in ((38, 1, 0, 0, 0), (22, 2, ctypes.addressof(program), 0, 0)):
        if libc.prctl(*args) != 0:
            raise OSError(ctypes.get_errno(), "Process-local confinement installation failed")
    return {"profile": "linux_x86_64_affinity_and_owned_group_seccomp_v1", "cpu_ids": sorted(cpus),
            "no_new_privileges": True, "denied_syscalls": ["sched_setaffinity", "setpgid", "setsid"]}


def memory_available_bytes():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])*1024
    raise ContractError("MemAvailable is unavailable")


def group_rss_bytes(members):
    total = 0
    for member in members:
        if not same_process(member):
            continue
        try:
            for line in (Path("/proc")/str(member["pid"])/"status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1])*1024
        except OSError:
            pass
    return total


def check_cpu_topology(topology, permitted, selected):
    if len(selected) != 4 or len(set(selected)) != 4 or not set(selected) <= set(permitted):
        raise ContractError("Select exactly four permitted physical-core representatives")
    rows = {r["cpu"]: (r["socket"], r["core"]) for r in topology if r["online"]}
    if len({rows[c] for c in selected}) != 4:
        raise ContractError("Logical CPU masks repeat a physical core")
    return [list(selected[:2]), list(selected[2:])]


def admit_memory(active, new_bound_bytes, available_bytes, *, soft_bytes=12*1024**3, reserve_bytes=16*1024**3, helper_bound_bytes=0):
    if not isinstance(new_bound_bytes, int) or new_bound_bytes <= 0 or any(r.get("bound_bytes", 0) <= 0 for r in active):
        raise ContractError("Stage memory bounds are not qualified")
    bounds = sum(r["bound_bytes"] for r in active)+new_bound_bytes+helper_bound_bytes
    future = sum(max(0, r["bound_bytes"]-r["current_bytes"]) for r in active)
    required = reserve_bytes+new_bound_bytes+future+helper_bound_bytes
    return {"admitted": bounds <= soft_bytes and available_bytes >= required,
            "aggregate_bound_bytes": bounds, "required_available_bytes": required,
            "observed_available_bytes": available_bytes, "future_active_growth_bytes": future}


def _check_inputs(refs):
    observed = []
    for ref in refs:
        current = file_ref(ref["path"])
        if current != ref:
            raise ContractError("Native stage input changed: " + ref["path"])
        observed.append(current)
    return observed


def supervise(specification_path):
    """Called in the detached, uniquely identified stage supervisor process."""
    spec_path = Path(specification_path).resolve()
    spec = read_json(spec_path)
    if spec.get("synthetic_fixture") is not True:
        raise ContractError("Native admission integration is incomplete; production/qualification EDA launch is disabled")
    root = spec_path.parent
    if root.name != spec["stage_id"] or os.getpgrp() != os.getpid():
        raise ContractError("Stage path or fresh supervisor process group differs")
    if (root/"started.json").exists() or (root/"receipt.json").exists():
        raise ContractError("Stage already started; observe the original operation")
    own = process_identity(os.getpid())
    if spec["execution_boot_id"] != boot_id():
        raise ContractError("Stage cutoff belongs to another Linux boot")
    before = _check_inputs(spec["inputs"])
    os.sched_setaffinity(0, set(spec["cpu_ids"]))
    if os.sched_getaffinity(0) != set(spec["cpu_ids"]):
        raise ContractError("Supervisor affinity differs")
    confinement = {"profile": "linux_x86_64_affinity_and_owned_group_seccomp_v1", "cpu_ids": sorted(spec["cpu_ids"]),
        "no_new_privileges": True, "denied_syscalls": ["sched_setaffinity", "setpgid", "setsid"],
        "cleanup": "unreaped_direct_child_session_anchor_v1", "pidfd_required": False}
    os.nice(spec.get("nice_increment", 10))
    started_utc, started_boot = time.time(), boottime()
    write_json(root/"started.json", {"schema_version": "auto_vlsi.stage_start.v1", "supervisor": own,
        "specification": file_ref(spec_path), "started_utc": started_utc, "started_boottime": started_boot,
        "boot_id": boot_id(), "confinement": confinement})
    environment = dict(os.environ)
    environment.update(spec.get("environment", {}))
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        environment[name] = "1"
    deadline_utc = spec["deadline_utc"]
    cutoff_boot = min(started_boot+spec["stage_cap_s"], spec["deadline_boottime"]-spec["cleanup_allowance_s"],
                      started_boot+deadline_utc-started_utc-spec["cleanup_allowance_s"])
    child = None
    leader = None
    launch_attempted = False
    state, diagnostics, peak, samples = "FAILED", [], 0, []
    before_cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        if cutoff_boot <= boottime():
            raise ContractError("No time remains for stage plus owned cleanup")
        with (root/"stdout.log").open("xb") as output:
            launch_attempted = True
            child = subprocess.Popen(spec["argv"], cwd=spec["cwd"], env=environment,
                stdout=output, stderr=subprocess.STDOUT, start_new_session=True,
                preexec_fn=lambda: confine_native_process(spec["cpu_ids"]))
            leader = process_identity(child.pid)
            write_json(root/"child.json", {"leader": leader, "argv": spec["argv"], "confinement": confinement})
            state = "RUNNING"
            outcome = None
            while outcome is None:
                outcome = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                if outcome is not None:
                    break
                members = group_members(leader["pgid"])
                used = group_rss_bytes(members+[own])
                peak = max(peak, used)
                available = memory_available_bytes()
                sample = {"boottime": boottime(), "rss_sum_bytes": used, "available_bytes": available, "member_count": len(members)}
                samples.append(sample)
                if boottime() >= cutoff_boot or time.time() >= deadline_utc-spec["cleanup_allowance_s"]:
                    state = "TIMEOUT"
                    break
                if used > spec["memory_watchdog_bytes"] or available < spec["system_memory_reserve_bytes"]:
                    state = "RESOURCE_CANCELLED"
                    break
                if (root/"cancel.json").exists():
                    cancel = read_json(root/"cancel.json")
                    if cancel["specification_sha256"] == file_ref(spec_path)["sha256"]:
                        state = "CANCELLED"
                        break
                # seccomp prevents widening; observe thread-level masks as an
                # independent qualification/telemetry check too.
                for member in members:
                    try:
                        for task in (Path("/proc")/str(member["pid"])/"task").iterdir():
                            if not os.sched_getaffinity(int(task.name)) <= set(spec["cpu_ids"]):
                                raise ContractError("A stage thread escaped its qualified core mask")
                    except FileNotFoundError:
                        pass
                time.sleep(spec["observation_interval_s"])
            if state == "RUNNING":
                state = "SUCCEEDED" if outcome.si_code == os.CLD_EXITED and outcome.si_status == 0 else "FAILED"
    except BaseException as error:
        diagnostics.append(type(error).__name__ + ": " + str(error))
        state = "FAILED"
    finally:
        # Do not poll/wait/reap the direct leader until its entire session is
        # drained. The reserved leader PID prevents process-group reuse races.
        cleanup_start = boottime()
        for sig in (signal.SIGTERM, signal.SIGKILL):
            members = group_members(leader["pgid"]) if leader is not None else []
            if not members:
                break
            if any(m["uid"] != own["uid"] for m in members) or not signal_anchored_group(leader, sig):
                diagnostics.append("Session anchor identity is unresolved; no group signal issued")
                break
            until = boottime() + min(2., spec["cleanup_allowance_s"]/2)
            while boottime() < until:
                if not group_members(leader["pgid"]):
                    break
                time.sleep(.02)
        remaining = group_members(leader["pgid"]) if leader is not None else []
        if child is not None and not remaining:
            try:
                child.wait(timeout=.5)
            except subprocess.TimeoutExpired:
                diagnostics.append("Stage leader is still alive after bounded cleanup")
        if remaining or (launch_attempted and child is None) or (child is not None and leader is None):
            state = "OWNERSHIP_PENDING"
        try:
            after = _check_inputs(spec["inputs"])
        except (OSError, ValueError) as error:
            after = None
            diagnostics.append(str(error))
            if state == "SUCCEEDED":
                state = "FAILED_INPUT_IDENTITY"
        cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
        receipt = {"schema_version": "auto_vlsi.stage_receipt.v1", "campaign_id": spec["campaign_id"],
            "trial_id": spec["trial_id"], "stage_id": spec["stage_id"], "kind": spec["kind"],
            "input_key": spec["input_key"], "specification": file_ref(spec_path), "supervisor": own,
            "leader": leader, "launch_attempted": launch_attempted,
            "confinement": confinement, "state": state, "started_utc": started_utc, "ended_utc": time.time(),
            "observed_nice": os.getpriority(os.PRIO_PROCESS, 0),
            "service_wall_s": boottime()-started_boot, "cleanup_wall_s": boottime()-cleanup_start,
            "exit_code": child.returncode if child else None, "remaining_owned": remaining,
            "inputs_before": before, "inputs_after": after, "stdout": file_ref(root/"stdout.log") if (root/"stdout.log").is_file() else None,
            "cpu_seconds": cpu.ru_utime+cpu.ru_stime-before_cpu.ru_utime-before_cpu.ru_stime,
            "cpu_scope": "RUSAGE_CHILDREN_of_one_stage_supervisor", "reserved_core_seconds": len(spec["cpu_ids"])*(boottime()-started_boot),
            "memory_peak_sampled_rss_sum_bytes": peak,
            "memory_scope": "sampled_process_RSS_sum_including_supervisor_may_double_count_and_miss_transients",
            "resource_samples": samples, "timeout_censored": state == "TIMEOUT", "diagnostics": diagnostics}
        write_json(root/"receipt.json", receipt)


class NativeStageRunner:
    def __init__(self, campaign_root, store, *, python=sys.executable):
        self.root, self.store, self.python = Path(campaign_root).resolve(), store, python
        self.handles = {}

    def launch(self, specification):
        spec = dict(specification)
        if spec.get("synthetic_fixture") is not True:
            raise ContractError("Native admission integration is incomplete; EDA launch is disabled")
        stage = self.root/"stages"/spec["stage_id"]
        if not stage.resolve().is_relative_to(self.root/"stages"):
            raise ContractError("Stage path escapes campaign directory")
        stage.mkdir(parents=True, exist_ok=False)
        path = stage/"specification.json"
        write_json(path, spec)
        self.store.stage_intent(spec["stage_id"], spec["trial_id"], spec["kind"], spec["input_key"], spec)
        # A launch is attempted only here. Uncertain recovery never calls launch
        # for an already registered stage or reuses this directory.
        with (stage/"supervisor.log").open("xb") as log:
            child = subprocess.Popen([self.python, "-m", "auto_vlsi.runtime", str(path)],
                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        self.handles[spec["stage_id"]] = child
        return self.reconcile(spec["stage_id"])

    def reconcile(self, stage_id):
        stage = self.root/"stages"/stage_id
        handle = self.handles.get(stage_id)
        if handle is not None:
            handle.poll()
        if not (stage/"started.json").is_file():
            return {"state": "OWNERSHIP_PENDING", "reason": "No authenticated start receipt yet; never relaunch"}
        start = read_json(stage/"started.json")
        if file_ref(stage/"specification.json") != start["specification"]:
            raise ContractError("Stage specification changed after launch")
        if same_process(start["supervisor"]):
            return {"state": "RUNNING", "supervisor": start["supervisor"]}
        if not (stage/"receipt.json").is_file():
            return {"state": "OWNERSHIP_PENDING", "reason": "Supervisor gone without a complete terminal receipt"}
        receipt = read_json(stage/"receipt.json")
        child_binding = read_json(stage/"child.json") if (stage/"child.json").is_file() else None
        remaining = group_members(child_binding["leader"]["pgid"]) if child_binding else []
        if remaining or receipt["remaining_owned"]:
            return {"state": "OWNERSHIP_PENDING", "remaining_owned": remaining, "receipt": receipt}
        if receipt["specification"] != file_ref(stage/"specification.json") or receipt["supervisor"] != start["supervisor"]:
            raise ContractError("Terminal stage binding differs from its start")
        return {"state": receipt["state"], "receipt": receipt, "receipt_ref": file_ref(stage/"receipt.json")}

    def cancel(self, stage_id, reason):
        stage = self.root/"stages"/stage_id
        write_json(stage/"cancel.json", {"reason": reason, "specification_sha256": file_ref(stage/"specification.json")["sha256"]})


if __name__ == "__main__":
    supervise(sys.argv[1])
