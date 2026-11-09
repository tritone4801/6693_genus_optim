"""Lifetime supervision for one registered winner-physical native stage."""

import ctypes
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.runtime import (
    NativeStageRunner, group_rss_bytes, memory_available_bytes, process_identity,
    same_process, signal_anchored_group,
)
from auto_vlsi.state import boot_id, boottime

START = "guard_start.json"
RECEIPT = "guard_receipt.json"
SCHEMA = "auto_vlsi.winner_lifetime_guard.v1"
WAIT = .1


def proc_stat(pid):
    return (Path("/proc")/str(pid)/"stat").read_text().rsplit(")", 1)[1].split()


def running(bound):
    if not bound or not same_process(bound):
        return False
    try:
        return proc_stat(bound["pid"])[0] != "Z"
    except FileNotFoundError:
        return False


def unreaped_child(pid):
    try:
        os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        return True
    except ChildProcessError:
        return False


def still_executing(pid):
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None


def subreaper():
    # Native grandchildren are adopted here even if the ordinary supervisor dies.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        raise OSError(ctypes.get_errno(), "Cannot install stage subreaper")


def live_children():
    own = os.getpid()
    path = Path(f"/proc/{own}/task/{own}/children")
    children = []
    for value in path.read_text().split():
        pid = int(value)
        try:
            state, ppid = proc_stat(pid)[:2]
            if state == "Z":
                continue
            ref = process_identity(pid)
            if int(ppid) != own or ref["uid"] != os.getuid() or not unreaped_child(pid):
                raise ContractError("An adopted process has no authenticated child anchor")
            children.append(ref)
        except FileNotFoundError:
            continue
    return children


def stop_adopted(root, cleanup_end):
    """Only act on unreaped direct children of this isolated subreaper."""
    signaled = {}
    binding = root/"child.json"
    leader = read_json(binding)["leader"] if binding.is_file() else None
    if leader and signal_anchored_group(leader, signal.SIGTERM):
        signaled[leader["pid"]] = leader
    start = boottime()
    while True:
        children = live_children()
        if not children:
            # Release retained PID/session anchors only after the owned tree drains.
            while True:
                try:
                    if os.waitpid(-1, os.WNOHANG)[0] == 0:
                        break
                except ChildProcessError:
                    break
            return list(signaled.values()), []
        sig = signal.SIGTERM if boottime()-start < .5 else signal.SIGKILL
        if leader:
            signal_anchored_group(leader, sig)
        for ref in children:
            pid = ref["pid"]
            if same_process(ref) and unreaped_child(pid):
                # This guard is the sole reaper. The PID cannot be recycled here.
                try:
                    os.kill(pid, sig)
                    signaled[pid] = ref
                except ProcessLookupError:
                    pass
        if boottime() >= cleanup_end:
            return list(signaled.values()), live_children()
        time.sleep(WAIT)


def supervise_lifetime(path):
    path = Path(path).resolve()
    root, spec = path.parent, read_json(path)
    if root.name != spec["stage_id"] or spec["execution_boot_id"] != boot_id():
        raise ContractError("Guard context or boot identity differs")
    subreaper()
    pool = set(spec.get("resource_profile", {}).get("cpu_pool", spec["cpu_ids"]))
    affinity = os.sched_getaffinity(0)
    if not set(spec["cpu_ids"]) <= affinity <= pool:
        raise ContractError("Lifetime guard did not inherit the declared project CPU pool")
    if os.getpriority(os.PRIO_PROCESS, 0) < spec.get("nice_increment", 10):
        raise ContractError("Lifetime guard must inherit the declared low priority")
    start_boot, start_utc = boottime(), time.time()
    cleanup = spec["cleanup_allowance_s"]
    cutoff = min(start_boot + spec["stage_cap_s"], spec["deadline_boottime"] - cleanup,
                 start_boot + spec["deadline_utc"] - start_utc - cleanup)
    self_ref = process_identity(os.getpid())
    start = {"schema_version": SCHEMA, "guard": self_ref, "specification": file_ref(path),
             "start_boottime": start_boot, "start_utc": start_utc, "work_cutoff_boottime": cutoff,
             "cpu_ids": sorted(affinity), "nice": os.getpriority(os.PRIO_PROCESS, 0)}
    write_json(root/START, start)
    try:
        parent = process_identity(os.getppid())
    except OSError:
        parent = None
    native = spec.get("synthetic_fixture") is not True
    fds = (spec["shared_lock_fd"],) if native else ()
    trigger = "DEADLINE_BEFORE_WORKER"
    worker = None
    worker_identity = None
    guard_rss_peak = available_floor = None
    errors = []
    try:
        if boottime() < cutoff:
            worker = subprocess.Popen([sys.executable, "-m", "auto_vlsi.runtime", str(path)],
                                      start_new_session=True, pass_fds=fds)
            worker_identity = process_identity(worker.pid)
            trigger = "WORKER_EXIT"
            while still_executing(worker.pid):
                helpers = [self_ref] + ([parent] if parent and parent["uid"] == self_ref["uid"] else [])
                guard_rss = group_rss_bytes(helpers)
                available = memory_available_bytes()
                guard_rss_peak = max(guard_rss, guard_rss_peak or 0)
                available_floor = min(available, available_floor or available)
                if (boottime() >= cutoff or time.time() >= spec["deadline_utc"]-cleanup):
                    trigger = "DEADLINE"
                    break
                if guard_rss > spec.get("resource_profile", {}).get("helper_memory_bound_bytes", 1024**3):
                    trigger = "HELPER_MEMORY"
                    break
                time.sleep(WAIT)
    except Exception as error:
        trigger = "GUARD_ERROR"
        errors.append(str(error))
    if worker:
        try:
            if still_executing(worker.pid) and worker_identity:
                signal_anchored_group(worker_identity, signal.SIGTERM)
                until = boottime() + min(.5, cleanup/4)
                while still_executing(worker.pid) and boottime() < until:
                    time.sleep(WAIT)
                if still_executing(worker.pid):
                    signal_anchored_group(worker_identity, signal.SIGKILL)
            worker.wait(timeout=min(2., cleanup/2))
        except (OSError, subprocess.TimeoutExpired) as error:
            errors.append(str(error))
    cleanup_end = boottime() + min(4., cleanup/2)
    try:
        signaled, remaining = stop_adopted(root, cleanup_end)
    except (OSError, ContractError) as error:
        errors.append(str(error))
        signaled, remaining = [], [{"reason": "Direct-child cleanup inventory unresolved"}]
    usage = resource.getrusage(resource.RUSAGE_SELF)
    children_usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    write_json(root/RECEIPT, {
        "schema_version": SCHEMA, "guard": self_ref, "start": file_ref(root/START),
        "specification": start["specification"], "worker": worker_identity,
        "worker_exit_code": worker.returncode if worker else None, "trigger": trigger,
        "state": "DRAINED" if not remaining else "OWNERSHIP_UNRESOLVED",
        "signaled_adopted_children": signaled, "remaining_owned": remaining,
        "diagnostics": errors,
        "ended_boottime": boottime(), "ended_utc": time.time(),
        "cpu_ids": start["cpu_ids"], "nice": start["nice"],
        "guard_cpu_seconds": usage.ru_utime+usage.ru_stime,
        "reaped_tree_cpu_seconds": children_usage.ru_utime+children_usage.ru_stime,
        "reaped_tree_cpu_scope": "Guard RUSAGE_CHILDREN after worker and adopted child reap; overlaps normal stage CPU",
        "guard_and_controller_peak_rss_bytes_sampled": guard_rss_peak,
        "available_memory_floor_bytes_sampled": available_floor,
    })


def guard_receipt(directory):
    start_path, receipt_path = directory/START, directory/RECEIPT
    if not start_path.is_file() or not receipt_path.is_file():
        return None
    start, receipt = read_json(start_path), read_json(receipt_path)
    if (start["schema_version"] != SCHEMA or receipt["schema_version"] != SCHEMA
            or receipt["start"] != file_ref(start_path) or receipt["guard"] != start["guard"]
            or receipt["specification"] != start["specification"]
            or receipt["specification"] != file_ref(directory/"specification.json")):
        raise ContractError("Lifetime guard receipt differs from its registered stage")
    return receipt


def drained_guard(directory):
    receipt = guard_receipt(directory)
    return bool(receipt and receipt["state"] == "DRAINED" and not receipt["remaining_owned"]
                and not running(receipt["guard"]) and not running(receipt["worker"]))


class GuardedStageRunner(NativeStageRunner):
    def supervisor_argv(self, path):
        return [self.python, "-m", "auto_vlsi_postlock.winner_guard", str(path)]

    def reconcile(self, stage_id):
        directory = self.root/"stages"/stage_id
        handle = self.handles.get(stage_id)
        if handle is not None:
            handle.poll()
        spec = read_json(directory/"specification.json")
        guard = read_json(directory/START) if (directory/START).is_file() else None
        if guard and running(guard["guard"]):
            return {"state": "RUNNING"}
        receipt = guard_receipt(directory)
        if not receipt:
            until = min(spec["deadline_utc"], (directory/"specification.json").stat().st_mtime + 15)
            if not guard and time.time() < until and boot_id() == spec["execution_boot_id"]:
                return {"state": "OWNERSHIP_PENDING", "reason": "Waiting for the authenticated guard start"}
            return {"state": "OWNERSHIP_UNRESOLVED", "reason": "Missing terminal lifetime-guard receipt"}
        reference = file_ref(directory/RECEIPT)
        if not drained_guard(directory):
            return {"state": "OWNERSHIP_UNRESOLVED", "reason": "Guard could not prove all owned children drained",
                    "guard_receipt": reference}
        path = directory/"receipt.json"
        if (receipt["trigger"] != "WORKER_EXIT" or receipt["worker_exit_code"] != 0 or
                receipt["signaled_adopted_children"] or not path.is_file()):
            state = "TIMEOUT" if receipt["trigger"].startswith("DEADLINE") else "FAILED"
            return {"state": state, "reason": "Lifetime guard drained an interrupted native supervisor",
                    "guard_receipt": reference, "receipt_ref": reference}
        native = read_json(path)
        start = read_json(directory/"started.json")
        if (native["remaining_owned"] or native["state"] == "OWNERSHIP_PENDING"):
            return {"state": "FAILED", "reason": "Native supervisor reported incomplete cleanup",
                    "guard_receipt": reference, "receipt_ref": reference}
        if (native["supervisor"] != start["supervisor"] or native["supervisor"] != receipt["worker"]
                or native["specification"] != start["specification"]
                or native["specification"] != receipt["specification"]):
            raise ContractError("Native receipt differs from the guard's authenticated supervisor")
        return {"state": native["state"], "receipt": native, "receipt_ref": file_ref(path),
                "guard_receipt": reference}


if __name__ == "__main__":
    supervise_lifetime(sys.argv[1])
