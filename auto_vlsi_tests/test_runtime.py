"""Harmless Linux subprocess qualification, isolated from native EDA results."""
import os
from pathlib import Path
import signal
import sys
import time
import pytest
pytest.importorskip("resource", reason="Native runtime fixtures require Linux")
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.runtime import NativeStageRunner, _owned_signal, admit_memory, check_cpu_topology, process_identity, same_process
from auto_vlsi.state import CampaignClock, StateStore, boot_id, boottime


def _spec(root, script, *, stage_id="test_stage", cap=5):
    cpus = sorted(os.sched_getaffinity(0))[:2]
    script_file = root/(stage_id+".py")
    script_file.write_text(script)
    return {"schema_version": "auto_vlsi.stage_spec.v1", "synthetic_fixture": True,
            "campaign_id": "runtime_fixture", "trial_id": "trial", "stage_id": stage_id,
            "kind": "C1", "input_key": "b"*64, "cpu_ids": cpus,
            "argv": [sys.executable, str(script_file)], "cwd": str(root), "inputs": [file_ref(script_file)],
            "environment": {}, "deadline_utc": time.time()+30, "stage_cap_s": cap,
            "deadline_boottime": boottime()+30, "execution_boot_id": boot_id(),
            "cleanup_allowance_s": 1, "memory_watchdog_bytes": 256*1024**2,
            "system_memory_reserve_bytes": 0, "observation_interval_s": .025, "nice_increment": 0}


def _wait(runner, stage_id, timeout=15):
    end = time.monotonic()+timeout
    while time.monotonic() < end:
        result = runner.reconcile(stage_id)
        if result["state"] not in ("RUNNING", "OWNERSHIP_PENDING"):
            return result
        time.sleep(.025)
    raise AssertionError("Stage handle remains unresolved: " + str(result))


def test_actual_process_and_descendant_cannot_widen_affinity_or_escape_group(tmp_path):
    permitted = sorted(os.sched_getaffinity(0))
    if len(permitted) < 3:
        pytest.skip("Requires a wider available test mask than the stage")
    script = f"""import os,json,subprocess,sys
before=sorted(os.sched_getaffinity(0))
try:
 os.sched_setaffinity(0, {set(permitted)!r})
 widened=True
except PermissionError:
 widened=False
try:
 os.setsid()
 escaped=True
except PermissionError:
 escaped=False
print(json.dumps({{'before':before,'after':sorted(os.sched_getaffinity(0)),'widened':widened,'escaped':escaped}}),flush=True)
subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])
"""
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="runtime_fixture", protocol_sha256="a"*64, clock=CampaignClock.start()) as store:
        runner = NativeStageRunner(directory, store)
        spec = _spec(tmp_path, script)
        runner.launch(spec)
        result = _wait(runner, spec["stage_id"])
        assert result["state"] == "SUCCEEDED"
        assert result["receipt"]["remaining_owned"] == []
        import json
        output = json.loads((directory/"stages/test_stage/stdout.log").read_text())
        assert output["before"] == output["after"] == spec["cpu_ids"]
        assert not output["widened"] and not output["escaped"]
        assert result["receipt"]["confinement"]["no_new_privileges"]


def test_timeout_is_censored_and_reconcile_does_not_launch_again(tmp_path):
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="runtime_fixture", protocol_sha256="a"*64, clock=CampaignClock.start()) as store:
        runner = NativeStageRunner(directory, store)
        spec = _spec(tmp_path, "import time; time.sleep(60)", cap=.15)
        runner.launch(spec)
        result = _wait(runner, spec["stage_id"])
        assert result["state"] == "TIMEOUT" and result["receipt"]["timeout_censored"]
        assert result["receipt"]["remaining_owned"] == []
        again = NativeStageRunner(directory, store).reconcile(spec["stage_id"])
        assert again["receipt"] == result["receipt"]
        assert store.db.execute("SELECT count(*) FROM stages").fetchone()[0] == 1
        with pytest.raises(FileExistsError):
            runner.launch(spec)


def test_startup_exhausted_stage_cannot_launch_a_late_child(tmp_path):
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="runtime_fixture", protocol_sha256="a"*64, clock=CampaignClock.start()) as store:
        runner = NativeStageRunner(directory, store)
        spec = _spec(tmp_path, "raise AssertionError('late tool must not start')", cap=.000001)
        runner.launch(spec)
        result = _wait(runner, spec["stage_id"])
        assert result["state"] == "TIMEOUT"
        assert not result["receipt"]["launch_attempted"]
        assert result["receipt"]["remaining_owned"] == []
        assert not (directory/"stages/test_stage/child.json").exists()


def test_pid_reuse_and_missing_terminal_evidence_do_not_release_or_kill(tmp_path):
    own = process_identity(os.getpid())
    stale = dict(own, start_ticks=own["start_ticks"]+1)
    assert not _owned_signal(stale, signal.SIGTERM)
    assert same_process(own)
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="runtime_fixture", protocol_sha256="a"*64, clock=CampaignClock.start()) as store:
        runner = NativeStageRunner(directory, store)
        stage = directory/"stages/missing"
        stage.mkdir(parents=True)
        spec = {"fixture": True}
        write_json(stage/"specification.json", spec)
        # This impossible process identity is an explicit synthetic stale PID.
        gone = dict(own, pid=2147483647, pgid=2147483647)
        write_json(stage/"started.json", {"supervisor": gone, "specification": file_ref(stage/"specification.json")})
        result = runner.reconcile("missing")
        assert result["state"] == "OWNERSHIP_PENDING"
        assert "terminal receipt" in result["reason"]


def test_future_growth_memory_admission_and_physical_core_mapping():
    g = 1024**3
    active = [{"bound_bytes": 3*g, "current_bytes": 2*g}]
    assert admit_memory(active, 2*g, 20*g, helper_bound_bytes=g)["admitted"]
    assert not admit_memory(active, 2*g, 20*g-1, helper_bound_bytes=g)["admitted"]
    assert not admit_memory(active, 10*g, 100*g)["admitted"]
    assert not admit_memory(active, 2*g, 100*g, helper_bound_bytes=g, helper_current_bytes=g+1)["admitted"]
    assert not admit_memory([{"bound_bytes": g, "current_bytes": g+1}], g, 100*g)["admitted"]
    topology = [{"cpu": n, "socket": 0, "core": n % 4, "online": True} for n in range(8)]
    assert check_cpu_topology(topology, range(8), [0, 1, 2, 3]) == [[0, 1], [2, 3]]
    with pytest.raises(ContractError, match="physical core"):
        check_cpu_topology(topology, range(8), [0, 4, 1, 2])


def test_native_launch_remains_disabled_until_admission_is_integrated(tmp_path):
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="runtime_fixture", protocol_sha256="a"*64, clock=CampaignClock.start()) as store:
        runner = NativeStageRunner(directory, store)
        spec = _spec(tmp_path, "raise AssertionError('must never execute')")
        spec["synthetic_fixture"] = False
        with pytest.raises(ContractError, match="admission integration"):
            runner.launch(spec)
        assert not (directory/"stages").exists()
