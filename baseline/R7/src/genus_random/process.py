"""Bound exactly the explicit command supplied by the caller (no EDA recipes).

run_owned(argv, *, cwd, phase_deadline, stage_cap_s, cores=8, lock_path,
          output_dir, on_started=None, cleanup_s=60, env=None)->execution dict.
Optional on_heartbeat(identity) runs about every five seconds while owned.
Pass the ORIGINAL phase deadline; this function reserves cleanup_s inside it.
on_started(identity) receives the actual command PID/birth, not a wrapper PID.
Linux uses a dedicated subreaper supervisor so even nested setsid/double-fork
children remain attributable. Windows starts suspended and uses a Job Object
with hard CPU affinity and kill-on-close. No previous-project imports exist.
"""
from __future__ import annotations
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from .ledger import FileLock, atomic_json


def _proc_snapshot():
    table = {}
    for item in Path("/proc").iterdir():
        if not item.name.isdigit():
            continue
        try:
            raw = (item / "stat").read_text()
            fields = raw[raw.rfind(")")+2:].split()
            table[int(item.name)] = {"pid": int(item.name), "state": fields[0],
                "ppid": int(fields[1]), "pgrp": int(fields[2]), "birth": fields[19],
                "rss_bytes": int(fields[21])*os.sysconf("SC_PAGE_SIZE")}
        except (OSError, ValueError, IndexError):
            continue
    return table


def _linux_worker(request_path):
    import ctypes
    import resource
    request_path = Path(request_path)
    request = json.loads(request_path.read_text())
    directory = request_path.parent
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER, in this dedicated supervisor only.
        raise OSError(ctypes.get_errno(), "Cannot establish an owned subreaper")
    allowed = sorted(os.sched_getaffinity(0))[:request["cores"]]
    if not allowed:
        raise ValueError("No allowed CPU exists")
    os.sched_setaffinity(0, allowed)
    stopped = [False]
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stopped.__setitem__(0, True))
    started_utc, started_mono = time.time(), time.monotonic()
    monotonic_deadline = started_mono + min(request["max_runtime_s"],max(0, request["operation_deadline"]-started_utc))
    owned, peak, samples, returncode, leader_returned = {}, 0, 0, None, None
    boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    command = None

    def scan():
        nonlocal peak, samples
        table = _proc_snapshot()
        changed = True
        while changed:
            changed = False
            for pid, row in table.items():
                parent = table.get(row["ppid"])
                if row["ppid"] == os.getpid() or (parent and owned.get(parent["pid"], {}).get("birth") == parent["birth"]):
                    if owned.get(pid, {}).get("birth") != row["birth"]:
                        owned[pid] = {**row, "boot_id": boot_id}
                        changed = True
        live = [row for pid,row in table.items() if owned.get(pid, {}).get("birth") == row["birth"] and row["state"] != "Z"]
        peak = max(peak, sum(row["rss_bytes"] for row in live))
        samples += 1
        return live

    def reap():
        nonlocal returncode, leader_returned
        while True:
            try:
                pid, status, _ = os.wait4(-1, os.WNOHANG)
            except ChildProcessError:
                return
            if not pid:
                return
            if command is not None and pid == command.pid:
                returncode = os.waitstatus_to_exitcode(status)
                command.returncode = returncode
                leader_returned = time.monotonic()

    with (directory / "stdout.log").open("wb") as out, (directory / "stderr.log").open("wb") as err:
        try:
            # Affinity is already constrained before the actual child exec.
            if time.time() >= request["operation_deadline"]:
                raise TimeoutError("Operation deadline passed before actual child spawn")
            command = subprocess.Popen(request["argv"], cwd=request["cwd"], stdout=out, stderr=err,
                stdin=subprocess.DEVNULL, start_new_session=True)
            identity = _proc_snapshot().get(command.pid)
            if identity is None:
                raise RuntimeError("Actual child birth identity unavailable")
            identity = {**identity, "boot_id": boot_id, "started_utc": time.time(), "allocated_cpu_ids": allowed}
            owned[command.pid] = identity
            atomic_json(directory / "process_started.json", identity)
            reason = None
            while True:
                live = scan()
                reap()
                if stopped[0]:
                    reason = "interrupted"
                    break
                if time.monotonic() >= monotonic_deadline:
                    reason = "timeout"
                    break
                if returncode is not None and not live:
                    break
                if leader_returned is not None and time.monotonic()-leader_returned > 0.5:
                    reason = "owned_descendants_outlived_command"
                    break
                time.sleep(0.025)
        except BaseException as error:
            reason = "environment_error"
            (directory / "worker_error.txt").write_text(type(error).__name__ + ": " + str(error))
        finally:
            # Each signal is birth-bound. Dedicated subreaper children cannot
            # be unrelated jobs, and fresh descendants are sampled on each pass.
            for sig, duration in ((signal.SIGTERM, 0.5), (signal.SIGKILL, 1.5)):
                until = time.monotonic()+duration
                while True:
                    live = scan()
                    for group in {row["pgrp"] for row in live if row["pgrp"] != os.getpgrp()}:
                        try:
                            os.killpg(group, sig)
                        except ProcessLookupError:
                            pass
                    for row in live:
                        try:
                            os.kill(row["pid"], sig)
                        except ProcessLookupError:
                            pass
                    reap()
                    if not live or time.monotonic() >= until:
                        break
                    time.sleep(0.025)
            remaining = scan()
            reap()
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            status = reason or ("completed" if returncode == 0 else "tool_error")
            if reason == "owned_descendants_outlived_command":
                status = "environment_error"
            if remaining:
                status = "environment_error"
            result = {"execution_status": status, "exit_code": returncode,
                "started": command is not None, "argv": request["argv"], "cwd": request["cwd"],
                "started_utc": started_utc, "ended_utc": time.time(),
                "elapsed_s": time.monotonic()-started_mono, "operation_deadline": request["operation_deadline"],
                "allocated_cpu_ids": allowed, "allocated_cores": len(allowed),
                "cpu_seconds": usage.ru_utime+usage.ru_stime, "cpu_user_s": usage.ru_utime,
                "cpu_system_s": usage.ru_stime, "cpu_scope": "RUSAGE_CHILDREN of dedicated subreaper; reaped owned descendants",
                "peak_memory_bytes": peak, "memory_scope": "Peak sampled sum of birth-bound owned RSS; shared pages may be counted multiple times",
                "memory_samples": samples, "remaining_owned": remaining, "stop_reason": reason,
                "stdout_path": str(directory / "stdout.log"), "stderr_path": str(directory / "stderr.log")}
            atomic_json(directory / "owned_processes.json", {"members": list(owned.values()), "remaining_owned": remaining})
            atomic_json(directory / "execution.json", result)
    return 0


def _windows_run(request, directory, on_started, on_heartbeat, environment):
    import ctypes as C
    from ctypes import wintypes as W
    kernel = C.WinDLL("kernel32", use_last_error=True)
    class BASIC(C.Structure):
        _fields_ = [("PerProcessUserTimeLimit", C.c_int64), ("PerJobUserTimeLimit", C.c_int64),
            ("LimitFlags", W.DWORD), ("MinimumWorkingSetSize", C.c_size_t), ("MaximumWorkingSetSize", C.c_size_t),
            ("ActiveProcessLimit", W.DWORD), ("Affinity", C.c_size_t), ("PriorityClass", W.DWORD), ("SchedulingClass", W.DWORD)]
    class IO(C.Structure):
        _fields_ = [(name, C.c_uint64) for name in ("ReadOperationCount","WriteOperationCount","OtherOperationCount","ReadTransferCount","WriteTransferCount","OtherTransferCount")]
    class EXTENDED(C.Structure):
        _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO), ("ProcessMemoryLimit", C.c_size_t),
            ("JobMemoryLimit", C.c_size_t), ("PeakProcessMemoryUsed", C.c_size_t), ("PeakJobMemoryUsed", C.c_size_t)]
    class ACCOUNT(C.Structure):
        _fields_ = [("TotalUserTime",C.c_int64),("TotalKernelTime",C.c_int64),("ThisPeriodTotalUserTime",C.c_int64),
            ("ThisPeriodTotalKernelTime",C.c_int64),("TotalPageFaultCount",W.DWORD),("TotalProcesses",W.DWORD),
            ("ActiveProcesses",W.DWORD),("TotalTerminatedProcesses",W.DWORD)]
    class THREAD(C.Structure):
        _fields_ = [("dwSize",W.DWORD),("cntUsage",W.DWORD),("th32ThreadID",W.DWORD),
            ("th32OwnerProcessID",W.DWORD),("tpBasePri",W.LONG),("tpDeltaPri",W.LONG),("dwFlags",W.DWORD)]
    kernel.CreateJobObjectW.argtypes, kernel.CreateJobObjectW.restype = [C.c_void_p,W.LPCWSTR], W.HANDLE
    kernel.SetInformationJobObject.argtypes = [W.HANDLE,C.c_int,C.c_void_p,W.DWORD]
    kernel.QueryInformationJobObject.argtypes = [W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p]
    kernel.AssignProcessToJobObject.argtypes = [W.HANDLE,W.HANDLE]
    kernel.TerminateJobObject.argtypes = [W.HANDLE,W.UINT]
    kernel.CloseHandle.argtypes = [W.HANDLE]
    kernel.GetCurrentProcess.restype = W.HANDLE
    kernel.GetProcessAffinityMask.argtypes = [W.HANDLE,C.POINTER(C.c_size_t),C.POINTER(C.c_size_t)]
    kernel.GetProcessTimes.argtypes = [W.HANDLE,C.POINTER(W.FILETIME),C.POINTER(W.FILETIME),C.POINTER(W.FILETIME),C.POINTER(W.FILETIME)]
    kernel.CreateToolhelp32Snapshot.argtypes, kernel.CreateToolhelp32Snapshot.restype = [W.DWORD,W.DWORD],W.HANDLE
    kernel.Thread32First.argtypes = kernel.Thread32Next.argtypes = [W.HANDLE,C.POINTER(THREAD)]
    kernel.OpenThread.argtypes, kernel.OpenThread.restype = [W.DWORD,W.BOOL,W.DWORD],W.HANDLE
    kernel.ResumeThread.argtypes, kernel.ResumeThread.restype = [W.HANDLE],W.DWORD
    job, process, reason = kernel.CreateJobObjectW(None,None), None, None
    if not job:
        raise C.WinError(C.get_last_error())
    started, mono, identity, cpus, error_reason = time.time(), time.monotonic(), None, [], None
    monotonic_deadline = mono+min(request["max_runtime_s"],max(0,request["operation_deadline"]-started))
    info, accounting = EXTENDED(), ACCOUNT()
    try:
        process_mask, system_mask = C.c_size_t(),C.c_size_t()
        if not kernel.GetProcessAffinityMask(kernel.GetCurrentProcess(),C.byref(process_mask),C.byref(system_mask)):
            raise C.WinError(C.get_last_error())
        cpus = [bit for bit in range(C.sizeof(C.c_size_t)*8) if process_mask.value & (1<<bit)][:request["cores"]]
        if not cpus:
            raise ValueError("No CPU is allowed by the parent affinity")
        info.BasicLimitInformation.LimitFlags = 0x2000 | 0x10  # KILL_ON_JOB_CLOSE | AFFINITY
        info.BasicLimitInformation.Affinity = sum(1<<bit for bit in cpus)
        if not kernel.SetInformationJobObject(job,9,C.byref(info),C.sizeof(info)):
            raise C.WinError(C.get_last_error())
        with (directory/"stdout.log").open("wb") as out,(directory/"stderr.log").open("wb") as err:
            process = subprocess.Popen(request["argv"],cwd=request["cwd"],stdout=out,stderr=err,
                stdin=subprocess.DEVNULL,creationflags=0x4 | subprocess.CREATE_NEW_PROCESS_GROUP,env=environment)
            if not kernel.AssignProcessToJobObject(job,W.HANDLE(int(process._handle))):
                process.kill()
                process.wait()
                raise C.WinError(C.get_last_error())
            creation,exit_time,kernel_time,user_time = (W.FILETIME() for _ in range(4))
            if not kernel.GetProcessTimes(W.HANDLE(int(process._handle)),C.byref(creation),C.byref(exit_time),C.byref(kernel_time),C.byref(user_time)):
                raise C.WinError(C.get_last_error())
            identity = {"pid":process.pid,"birth":(creation.dwHighDateTime<<32)|creation.dwLowDateTime,
                "started_utc":time.time(),"allocated_cpu_ids":cpus}
            atomic_json(directory/"process_started.json",identity)
            if on_started:
                on_started(identity)
            thread_snapshot = kernel.CreateToolhelp32Snapshot(0x4,0)
            try:
                entry = THREAD(); entry.dwSize = C.sizeof(entry)
                found = kernel.Thread32First(thread_snapshot,C.byref(entry))
                resumed = False
                while found:
                    if entry.th32OwnerProcessID == process.pid:
                        handle = kernel.OpenThread(0x2,False,entry.th32ThreadID)
                        if handle:
                            try:
                                resumed = kernel.ResumeThread(handle) != 0xFFFFFFFF or resumed
                            finally:
                                kernel.CloseHandle(handle)
                    found = kernel.Thread32Next(thread_snapshot,C.byref(entry))
                if not resumed:
                    raise RuntimeError("Cannot resume the Job-bound process")
            finally:
                kernel.CloseHandle(thread_snapshot)
            try:
                next_heartbeat = 0
                while process.poll() is None:
                    remaining = min(request["operation_deadline"]-time.time(),monotonic_deadline-time.monotonic())
                    if remaining <= 0:
                        reason = "timeout"
                        break
                    if on_heartbeat and time.monotonic() >= next_heartbeat:
                        on_heartbeat(identity)
                        next_heartbeat = time.monotonic()+5
                    try:
                        process.wait(timeout=min(0.1,remaining))
                    except subprocess.TimeoutExpired:
                        pass
            except KeyboardInterrupt:
                reason = "interrupted"
    except BaseException as error:
        reason = "interrupted" if isinstance(error,KeyboardInterrupt) else "environment_error"
        error_reason = type(error).__name__+": "+str(error)
    finally:
        # Also terminate nested descendants after the command ends; no process
        # can escape the non-breakaway Job, even with a new process group.
        if process is not None and process.poll() is not None and reason is None:
            grace = time.monotonic()+0.5
            while kernel.QueryInformationJobObject(job,1,C.byref(accounting),C.sizeof(accounting),None):
                if accounting.ActiveProcesses==0:
                    break
                if time.monotonic()>=grace:
                    reason="environment_error"
                    error_reason="Owned descendants outlived the command"
                    break
                time.sleep(0.025)
        kernel.TerminateJobObject(job,1)
        if process is not None:
            process.wait(timeout=5)
        query_until = time.monotonic()+2
        while True:
            accounting_ok = bool(kernel.QueryInformationJobObject(job,1,C.byref(accounting),C.sizeof(accounting),None))
            if not accounting_ok or accounting.ActiveProcesses==0 or time.monotonic()>=query_until:
                break
            time.sleep(0.025)
        memory_ok = bool(kernel.QueryInformationJobObject(job,9,C.byref(info),C.sizeof(info),None))
        kernel.CloseHandle(job)
    result = {"execution_status":reason or ("completed" if process is not None and process.returncode==0 else "tool_error"),
        "exit_code":process.returncode if process is not None else None,"started":identity is not None,
        "argv":request["argv"],"cwd":request["cwd"],"stop_reason":reason,"error_reason":error_reason,
        "started_utc":started,"ended_utc":time.time(),"elapsed_s":time.monotonic()-mono,
        "operation_deadline":request["operation_deadline"],"allocated_cpu_ids":cpus,"allocated_cores":len(cpus),
        "cpu_seconds":(accounting.TotalUserTime+accounting.TotalKernelTime)/1e7 if accounting_ok else None,
        "cpu_user_s":accounting.TotalUserTime/1e7 if accounting_ok else None,
        "cpu_system_s":accounting.TotalKernelTime/1e7 if accounting_ok else None,
        "cpu_scope":"Windows Job Object accounting for all owned descendants",
        "peak_memory_bytes":info.PeakJobMemoryUsed if memory_ok else None,"memory_scope":"Windows Job Object peak committed job memory",
        "remaining_owned":([] if accounting.ActiveProcesses==0 else [{"active_process_count":accounting.ActiveProcesses}]) if accounting_ok else None,
        "stdout_path":str(directory/"stdout.log"),"stderr_path":str(directory/"stderr.log")}
    if result["remaining_owned"] != []:
        result["execution_status"]="environment_error"
    atomic_json(directory/"execution.json",result)
    return result


def run_owned(argv, *, cwd, phase_deadline, stage_cap_s, cores=8, lock_path,
              output_dir, on_started=None, cleanup_s=60, env=None, on_heartbeat=None):
    if (not isinstance(argv,(list,tuple)) or not argv or any(not isinstance(x,str) for x in argv)
            or type(cores) is not int or not 1 <= cores <= 8
            or any(not math.isfinite(float(x)) for x in (phase_deadline,stage_cap_s,cleanup_s))
            or stage_cap_s <= 0 or cleanup_s < 60):
        raise ValueError("Use an explicit argv, finite deadlines and 1..8 cores")
    directory = Path(output_dir).resolve()
    if directory.exists() and any(directory.iterdir()):
        raise ValueError("Each execution requires a fresh unique output directory")
    directory.mkdir(parents=True,exist_ok=True)
    started = time.time()
    effective = min(started+stage_cap_s,phase_deadline-cleanup_s)
    request = {"argv":list(argv),"cwd":str(Path(cwd).resolve()),"cores":cores,
        "phase_deadline":phase_deadline,"operation_deadline":effective,"max_runtime_s":max(0,effective-started)}
    atomic_json(directory/"command.json",request)
    with FileLock(lock_path):
        owner_path = Path(str(lock_path)+".owner.json")
        if owner_path.is_file():
            previous = json.loads(owner_path.read_text())
            previous_execution = Path(previous["execution_path"])
            if not previous_execution.is_file() or json.loads(previous_execution.read_text()).get("remaining_owned") != []:
                raise RuntimeError("Previous owned execution has no terminal orphan-free receipt; no new native job")
        atomic_json(owner_path,{"execution_path":str(directory/"execution.json"),"registered_utc":time.time()})
        if effective <= time.time():
            result = {"execution_status":"interrupted","started":False,"exit_code":None,
                "stop_reason":"No time before the phase cleanup reserve","remaining_owned":[],
                "started_utc":started,"ended_utc":time.time(),"elapsed_s":time.time()-started}
            atomic_json(directory/"execution.json",result)
            return result
        if os.name == "nt":
            environment = dict(os.environ)
            if env:
                environment.update(env)
            return _windows_run(request,directory,on_started,on_heartbeat,environment)
        if not Path("/proc").is_dir() or not hasattr(os,"sched_setaffinity"):
            raise RuntimeError("Owned descendant supervision requires Linux /proc and affinity")
        environment = dict(os.environ)
        if env:
            environment.update(env)
        source_root = str(Path(__file__).resolve().parents[1])
        environment["PYTHONPATH"] = source_root + os.pathsep + environment.get("PYTHONPATH","")
        wrapper_log = (directory/"supervisor.log").open("wb")
        wrapper = subprocess.Popen([sys.executable,"-m","genus_random.process","--worker",str(directory/"command.json")],
            stdout=wrapper_log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,env=environment,start_new_session=True)
        notified, parent_error, next_heartbeat = False,None,0
        supervisor_monotonic_limit = time.monotonic()+request["max_runtime_s"]+8
        try:
            while wrapper.poll() is None:
                marker = directory/"process_started.json"
                if marker.is_file() and not notified:
                    identity = json.loads(marker.read_text())
                    notified = True
                    if on_started:
                        on_started(identity)
                if notified and on_heartbeat and time.monotonic() >= next_heartbeat:
                    on_heartbeat(identity)
                    next_heartbeat = time.monotonic()+5
                if time.time() > effective+8 or time.monotonic() > supervisor_monotonic_limit:
                    raise TimeoutError("Owned supervisor did not finish cleanup")
                time.sleep(0.025)
        except BaseException as error:
            parent_error = type(error).__name__+": "+str(error)
            wrapper.terminate()
            try:
                wrapper.wait(timeout=5)
            except subprocess.TimeoutExpired:
                wrapper.kill()
                wrapper.wait()
        finally:
            wrapper_log.close()
        marker = directory/"process_started.json"
        if marker.is_file() and not notified and on_started:
            on_started(json.loads(marker.read_text()))
        path = directory/"execution.json"
        if path.is_file():
            result = json.loads(path.read_text())
            if parent_error:
                result.update(execution_status="interrupted",parent_error=parent_error)
                atomic_json(path,result)
            return result
        result = {"execution_status":"environment_error","started":marker.exists(),"exit_code":None,
            "started_utc":started,"ended_utc":time.time(),"elapsed_s":time.time()-started,
            "remaining_owned":None,"stop_reason":parent_error or "Supervisor failed before a terminal ownership receipt",
            "supervisor_log":str(directory/"supervisor.log")}
        atomic_json(path,result)
        return result


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--worker":
        raise SystemExit(_linux_worker(sys.argv[2]))
    raise SystemExit("This module only supervises a caller-supplied command")
