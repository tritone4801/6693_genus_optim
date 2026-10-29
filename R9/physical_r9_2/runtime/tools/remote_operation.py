"""Serial bounded native operation runner with birth-bound descendant ownership."""
from __future__ import annotations
import argparse
import ctypes
import datetime
import fcntl
import json
import os
from pathlib import Path
import resource
import select
import signal
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from genus_random.native_admission import (AdmissionDenied, existing_project_locks,
    sample_and_evaluate, validate_request)
from genus_random.resource_sampler import process_view, verify_process_view, fixed_cadpc_profile, reconcile_owned_state


def write(path, value):
    temporary = Path(str(path) + ".tmp")
    with temporary.open("w") as out:
        json.dump(value, out, indent=2, allow_nan=False)
        out.write("\n"); out.flush(); os.fsync(out.fileno())
    os.replace(temporary, path)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def birth(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def proc_snapshot():
    """One Linux process table snapshot; session changes do not change ancestry."""
    result = {}
    page_size = os.sysconf("SC_PAGE_SIZE")
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
            result[int(entry.name)] = {"pid": int(entry.name), "ppid": int(fields[1]),
                                       "pgid": int(fields[2]), "sid": int(fields[3]),
                                       "birth": fields[19], "state": fields[0],
                                       "rss_bytes": max(0, int(fields[21])) * page_size}
        except (OSError, ValueError, IndexError):
            continue
    return result


def owned_snapshot(identities, manager_pid=None, manager_birth=None):
    """Fixed-profile view: traverse only matched own lifetimes and their children."""
    expected = dict(identities)
    if manager_pid is not None:
        expected[int(manager_pid)] = manager_birth
    queue = [(int(pid), token, None) for pid, token in expected.items()]
    result, seen = {}, set()
    page_size = os.sysconf('SC_PAGE_SIZE')
    while queue:
        pid, token, parent = queue.pop()
        if pid <= 1 or pid in seen or pid in expected and expected[pid] is None:
            continue
        seen.add(pid)
        directory = Path('/proc/%s' % pid)
        try:
            if directory.stat().st_uid != os.geteuid():
                continue
            fields = (directory/'stat').read_text().rsplit(')',1)[1].split()
            row = {'pid':pid,'ppid':int(fields[1]),'pgid':int(fields[2]),'sid':int(fields[3]),
                   'birth':fields[19],'state':fields[0],
                   'rss_bytes':max(0,int(fields[21]))*page_size}
            if token is not None and row['birth'] != str(token):
                continue
            if parent is not None and row['ppid'] != parent:
                continue
            result[pid] = row
            for task in (directory/'task').iterdir():
                for child in (task/'children').read_text().split():
                    child = int(child)
                    # A reused known PID cannot be reclassified as a new child.
                    queue.append((child, expected.get(child), pid))
        except (OSError, ValueError, IndexError):
            continue
    return result


def enable_subreaper():
    """Adopt owned orphans when a launcher exits before its nested setsid job."""
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        raise OSError(ctypes.get_errno(), "Cannot establish owned-child subreaper")


class OwnedDescendants:
    """Track descendants by ancestry and birth, independent of process groups.

    The manager is a dedicated subreaper which launches only the native root.
    Its adopted children are therefore also owned. Previously seen identities
    survive reparenting; a reused PID is never accepted as the previous child.
    """
    def __init__(self, root_pid, root_birth, manager_pid=None, manager_birth=None, *, fixed_profile=False):
        self.root_pid = int(root_pid)
        self.manager_pid = manager_pid
        self.manager_birth = manager_birth
        self.members = {self.root_pid: root_birth}
        self.fixed_profile = fixed_profile
        self.lock = threading.RLock()

    def refresh(self):
        with self.lock:
            snapshot = (owned_snapshot(self.members, self.manager_pid, self.manager_birth)
                        if self.fixed_profile else proc_snapshot())
            frontier = {pid for pid, token in self.members.items()
                        if token is not None and pid in snapshot and snapshot[pid]["birth"] == token}
            if (self.manager_pid in snapshot and self.manager_birth is not None
                    and snapshot[self.manager_pid]["birth"] == self.manager_birth):
                frontier.add(self.manager_pid)
            changed = True
            while changed:
                changed = False
                for pid, info in snapshot.items():
                    if pid not in frontier and info["ppid"] in frontier:
                        # A PID known with another birth belongs to another
                        # process lifetime; do not silently overwrite ownership.
                        if pid in self.members and self.members[pid] != info["birth"]:
                            continue
                        self.members[pid] = info["birth"]
                        frontier.add(pid)
                        changed = True
            return {pid: info for pid, info in snapshot.items()
                    if pid in self.members and self.members[pid] is not None
                    and self.members[pid] == info["birth"]}

    def identities(self):
        with self.lock:
            return [{"pid": pid, "birth": token} for pid, token in sorted(self.members.items())]

    def reap_adopted(self):
        # Preserve Popen's ownership of the native leader's wait status.
        for member in self.identities():
            if member["pid"] == self.root_pid:
                continue
            if birth(member["pid"]) != member["birth"]:
                continue
            try:
                os.waitpid(member["pid"], os.WNOHANG)
            except (ChildProcessError, ProcessLookupError):
                pass

    def terminate(self, wait_seconds=2):
        """Kill only current matching lifetimes, refreshing for late descendants.

        A group signal is used only when every live member of that group in the
        current table is owned. Individual signals recheck birth immediately.
        """
        end = time.monotonic() + max(0, wait_seconds)
        while True:
            current = self.refresh()
            live = {pid: info for pid, info in current.items() if info["state"] != "Z"}
            # The fixed profile deliberately has no unrelated process view;
            # individual birth-bound signals suffice and never assume an entire
            # group is owned from a partial table.
            all_processes = {} if self.fixed_profile else proc_snapshot()
            safe_groups = set()
            for info in (() if self.fixed_profile else live.values()):
                group = info["pgid"]
                group_members = {pid for pid, item in all_processes.items()
                                 if item["pgid"] == group and item["state"] != "Z"}
                if group > 0 and group != os.getpgrp() and group_members and group_members <= set(live):
                    safe_groups.add(group)
            for group in safe_groups:
                # The current group has only matching owned members. No wildcard
                # name matching or scheduler-wide cancellation is used.
                try:
                    os.killpg(group, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            for pid, info in live.items():
                if birth(pid) != info["birth"]:
                    continue
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            self.reap_adopted()
            remaining = [p for p in self.refresh().values() if p["state"] != "Z"]
            if not remaining:
                return []
            if time.monotonic() >= end:
                return [{"pid": p["pid"], "birth": p["birth"]} for p in remaining]
            time.sleep(.01)


def _validate_execution_request(request, root):
    validate_request(request, root=root, require_early=True)
    name = request["operation_id"]
    if not name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-" for c in name):
        raise ValueError("Invalid operation ID")
    argv = request['argv']
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
        raise AdmissionDenied('argv must be a nonempty string array')
    for relative, content in request.get('input_text_files', {}).items():
        path = Path(relative)
        if (not isinstance(relative, str) or not relative or path.is_absolute()
                or '..' in path.parts or '\\' in relative or not isinstance(content, str)):
            raise AdmissionDenied('Input files must be operation-relative immutable text')
    if any(not isinstance(k, str) or not isinstance(v, str) for k, v in request.get('environment', {}).items()):
        raise AdmissionDenied('Explicit string environment is required')
    if request['resource_admission']['context']['operation_class'] in {'workspace_bootstrap','bounded_deployment','input_deployment','resource_observation'}:
        raise AdmissionDenied('Write-only preparation admission cannot launch a native command')
    directory = root / 'operations' / name
    if directory.exists() or directory.is_symlink():
        raise AdmissionDenied('Operation already exists; inspect its original handle')
    if ((root/'operations').is_symlink() or not (root/'operations').is_dir()
            or (root/'operations').stat().st_dev != root.stat().st_dev):
        raise AdmissionDenied('Prepared operations parent must be an existing plain directory')
    return directory


def _ack(fd, record):
    if fd is not None:
        try:
            os.write(fd, (json.dumps(record, sort_keys=True)+'\n').encode())
        finally:
            os.close(fd)


def run(request_path, root, *, inherited_fds=None, admission_fd=None):
    """Direct and manager entries both resample under the same existing lock."""
    request = request_path if isinstance(request_path,dict) else json.loads(request_path.read_text())
    try:
        _validate_execution_request(request, root)
        context = request['resource_admission']['context']
        with existing_project_locks(context, inherited_fds=inherited_fds) as locks:
            facts, decision = sample_and_evaluate(request, lock=locks['shared'], gate='final')
            directory = _validate_execution_request(request, root)
            # This acknowledgement is controller IPC, not a quota-domain file.
            _ack(admission_fd, {'admitted': True, 'manager_pid': os.getpid(),
                'operation_id': request['operation_id'], 'state': str(directory/'state.json')})
            admission_fd = None
            return _run_admitted(request, root, directory, facts, decision)
    except AdmissionDenied as exc:
        record = dict(exc.receipt, admitted=False, native_started=False,
                      operation_id=request.get('operation_id'), reason=str(exc),
                      remote_workload_writes=0)
        _ack(admission_fd, record)
        return record


def _run_admitted(request, root, directory, facts, decision):
    name = request['operation_id']
    cores = list(range(8))
    if not set(cores).issubset(os.sched_getaffinity(0)):
        raise AdmissionDenied('Required recorded CPU IDs 0-7 are unavailable')
    cap = min(float(request['timeout_seconds']),float(request['deadline_utc'])-time.time())
    if cap <= 0:
        raise AdmissionDenied('Original stage deadline expired before workload allocation')
    context=request['resource_admission']['context']
    view=process_view(context)
    if facts.get('process_view')!=view:
        raise AdmissionDenied('Final sampled process namespace/view differs before allocation')
    os.sched_setaffinity(0,cores)
    # No operation directory, per-job log, or input exists before this point.
    directory.mkdir(exist_ok=False)
    write(directory / "request.json", request)
    state = {"operation_id": name, "manager_pid": os.getpid(), "manager_birth": birth(os.getpid()),
             "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
             "process_view":view,
             "host": socket.getfqdn(), "started_utc": utc(), "status": "preparing", "native_process": None}
    if fixed_cadpc_profile(context):
        state.update(resource_profile='cadpc12_fixed_user',uid=os.geteuid())
    state['resource_admission'] = decision
    state['resource_facts'] = facts
    state_path = directory / "state.json"
    write(state_path, state)
    state["allocated_cpu_ids"] = cores
    argv = request["argv"]
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
        raise ValueError("argv must be a nonempty string array")
    for relative, content in request.get("input_text_files", {}).items():
        target = (directory / relative).resolve()
        target.relative_to(directory.resolve())
        target.parent.mkdir(parents=True, exist_ok=True); target.write_text(content)
    command = [a.replace("{run_dir}", str(directory)).replace("{root}", str(root)) for a in argv]
    environment = os.environ.copy()
    environment.update({k: "8" for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")})
    environment.update({str(k): str(v) for k, v in request.get("environment", {}).items()})
    environment["PYTHONDONTWRITEBYTECODE"]="1"
    usage_before = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.monotonic()
    peak = [0]; stop = threading.Event(); process = None; owned = None; sampler = None
    try:
        enable_subreaper()
        if time.time() >= float(request['deadline_utc']):
            state.update(status='budget_cutoff',remaining_owned_after_termination=[])
            return state
        with (directory / "stdout.log").open("wb") as stdout, (directory / "stderr.log").open("wb") as stderr:
            process = subprocess.Popen(command, cwd=directory, stdout=stdout, stderr=stderr,
                                       stdin=subprocess.DEVNULL, env=environment, start_new_session=True)
            state.update(status="running", argv=command,
                         native_process={"pid": process.pid, "pgid": process.pid, "birth": birth(process.pid)})
            owned = OwnedDescendants(process.pid, state["native_process"]["birth"],
                                     os.getpid(), state["manager_birth"],
                                     fixed_profile=fixed_cadpc_profile(context))
            write(state_path, state)
            def sample():
                previous = None
                while not stop.is_set():
                    members = owned.refresh()
                    rss = sum(info["rss_bytes"] for info in members.values() if info["state"] != "Z")
                    peak[0] = max(peak[0], rss)
                    identities = owned.identities()
                    if identities != previous:
                        write(directory / "owned_processes.json", {"boot_id": state["boot_id"], "process_view":state['process_view'], "members": identities,
                                                                   "updated_utc": utc()})
                        previous = identities
                    stop.wait(.1)
            sampler = threading.Thread(target=sample, daemon=True); sampler.start()
            limit = min(cap - (time.monotonic() - started), float(request["deadline_utc"]) - time.time())
            try:
                code = process.wait(timeout=max(0, limit))
                state.update(status="complete" if code == 0 else "tool_error", returncode=code)
            except subprocess.TimeoutExpired:
                state["remaining_owned_after_termination"] = owned.terminate()
                process.wait(timeout=10)
                state.update(status="budget_cutoff" if time.time() >= float(request["deadline_utc"]) else "trial_timeout", returncode=process.returncode)
            finally:
                state["remaining_owned_after_termination"] = owned.terminate()
                stop.set(); sampler.join(timeout=2)
    except BaseException as error:
        if owned is not None:
            state["remaining_owned_after_termination"] = owned.terminate()
        elif process is not None and birth(process.pid) == state.get("native_process", {}).get("birth"):
            try: os.kill(process.pid, signal.SIGKILL)
            except ProcessLookupError: pass
        if process is not None:
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: pass
        stop.set()
        if sampler is not None: sampler.join(timeout=2)
        state.update(status="tool_error", error=str(error))
    finally:
        if owned is not None:
            owned.reap_adopted()
            state["owned_processes"] = owned.identities()
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        state.update(ended_utc=utc(), elapsed_seconds=time.monotonic()-started,
                     cpu_user_seconds=after.ru_utime-usage_before.ru_utime,
                     cpu_system_seconds=after.ru_stime-usage_before.ru_stime,
                     peak_memory_bytes=peak[0], memory_scope="peak observed sum of birth-bound PPID descendants and subreaper-adopted children RSS sampled at 100 ms; shared pages can be counted more than once",
                     cpu_scope="wait rusage for native child, descendants reaped by it, and owned orphans adopted/reaped by manager")
        if state.get("remaining_owned_after_termination"):
            state.update(status="environment_error", error="Owned descendants remain after bounded termination; do not launch another operation")
        write(state_path, state)
    return state


def launch(request_path, root):
    request = request_path if isinstance(request_path,dict) else json.loads(request_path.read_text())
    try:
        _validate_execution_request(request, root)
        context = request['resource_admission']['context']
        with existing_project_locks(context) as locks:
            sample_and_evaluate(request, lock=locks['shared'], gate='final')
            _validate_execution_request(request, root)
            read_fd, write_fd = os.pipe()
            try:
                command = [sys.executable, '-B', str(Path(__file__).resolve()), '--root', str(root),
                           '--run-stdin', '--lock-fds', ','.join(map(str, locks['fds'])),
                           '--admission-fd', str(write_fd)]
                manager = subprocess.Popen(command, stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    pass_fds=tuple(locks['fds'])+(write_fd,), start_new_session=True)
                manager.stdin.write((json.dumps(request)+'\n').encode());manager.stdin.close()
            finally:
                os.close(write_fd)
            try:
                ready, _, _ = select.select([read_fd], [], [], min(30, max(0, request['deadline_utc']-time.time())))
                if not ready:
                    return {'manager_pid': manager.pid, 'operation_id': request['operation_id'],
                            'admitted': None, 'observation_status': 'pending', 'retry_native_launch': False}
                raw = os.read(read_fd, 1024*1024)
                if not raw:
                    return {'manager_pid': manager.pid, 'operation_id': request['operation_id'],
                            'admitted': None, 'observation_status': 'pending', 'retry_native_launch': False}
                return json.loads(raw)
            finally:
                os.close(read_fd)
    except AdmissionDenied as exc:
        return dict(exc.receipt, admitted=False, native_started=False,
                    operation_id=request.get('operation_id'), reason=str(exc), remote_workload_writes=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--launch", type=Path)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--status")
    parser.add_argument("--launch-stdin",action="store_true")
    parser.add_argument("--run-stdin",action="store_true")
    parser.add_argument('--lock-fds')
    parser.add_argument('--admission-fd', type=int)
    args = parser.parse_args()
    if args.launch or args.launch_stdin:
        request=json.load(sys.stdin) if args.launch_stdin else args.launch
        print(json.dumps(launch(request, args.root)))
    elif args.run or args.run_stdin:
        fds = [int(fd) for fd in args.lock_fds.split(',')] if args.lock_fds else None
        result = run(json.load(sys.stdin) if args.run_stdin else args.run, args.root, inherited_fds=fds, admission_fd=args.admission_fd)
        if args.admission_fd is None:
            print(json.dumps(result))
    else:
        path = args.root / "operations" / args.status / "state.json"
        state = json.loads(path.read_text())
        try:
            context=json.loads((path.parent/'request.json').read_text()).get('resource_admission',{}).get('context',{})
            boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
            if fixed_cadpc_profile(context):
                history_path=path.parent/'owned_processes.json'
                history=json.loads(history_path.read_bytes()) if history_path.exists() else None
                reconciliation=reconcile_owned_state(state,history,boot,context)
                live={(r['pid'],str(r['birth'])) for r in reconciliation['live_identities']}
                state['manager_alive_now']=(state['manager_pid'],str(state['manager_birth'])) in live
                leader=state.get('native_process')
                state['native_leader_alive_now']=bool(leader and (leader['pid'],str(leader['birth'])) in live)
                state['process_reconciliation']=reconciliation
            else:
                verify_process_view(state,boot,process_view())
                state["manager_alive_now"] = birth(state["manager_pid"]) == state["manager_birth"]
                state["native_leader_alive_now"] = bool(state.get("native_process")) and birth(state["native_process"]["pid"]) == state["native_process"]["birth"]
        except (ValueError,OSError) as error:
            state.update(manager_alive_now=None,native_leader_alive_now=None,process_observation_error=str(error))
        print(json.dumps(state))


if __name__ == "__main__":
    main()
