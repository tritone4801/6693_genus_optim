"""Focused fault tests for the winner-only stage owner and acceptance clock."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import pytest

if sys.platform != "linux":
    pytest.skip("Native supervisor tests require Linux", allow_module_level=True)

from auto_vlsi.common import file_ref, read_json
from auto_vlsi.runtime import same_process
from auto_vlsi.state import BoundedExecutionClock, StateStore
from auto_vlsi_postlock import winner_owner
from auto_vlsi_postlock.winner_guard import GuardedStageRunner, drained_guard, running


WORKLOAD = """import os,signal,time
pid=os.fork()
if pid==0:
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    print('grandchild',os.getpid(),sorted(os.sched_getaffinity(0)),flush=True)
    time.sleep(90)
else:
    print('leader',os.getpid(),sorted(os.sched_getaffinity(0)),flush=True)
    time.sleep(90)
"""


def launch_fixture(root):
    root = Path(root)
    clock = BoundedExecutionClock.start_bounded(30)
    store = StateStore(root, create=True, campaign_id="harmless-winner-guard",
                       protocol_sha256="fixture", clock=clock, context_kind="QUALIFICATION")
    runner = GuardedStageRunner(root, store)
    pool = sorted(os.sched_getaffinity(0))
    spec = {
        "synthetic_fixture": True, "campaign_id": "harmless-winner-guard", "stage_id": "one",
        "trial_id": "one", "kind": "FIXTURE", "input_key": "one", "argv": [sys.executable, "-c", WORKLOAD],
        "cwd": str(root), "inputs": [], "stage_cap_s": 16, "cleanup_allowance_s": 4,
        "cpu_ids": pool[:2], "memory_watchdog_bytes": 512*1024**2,
        "system_memory_reserve_bytes": 128*1024**2, "observation_interval_s": .05, "nice_increment": 10,
        "resource_profile": {"cpu_pool": pool, "helper_memory_bound_bytes": 1024**3},
        **clock.native_cutoffs(),
    }
    runner.launch(spec)
    time.sleep(60)


def until(condition, seconds=7):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        observed = condition()
        if observed:
            return observed
        time.sleep(.05)
    raise AssertionError("Bounded fixture observation expired")


@pytest.mark.skipif(os.getpriority(os.PRIO_PROCESS, 0) < 10 or len(os.sched_getaffinity(0)) != 4,
                    reason="Use the qualified four-core low-priority fixture wrapper")
def test_controller_and_supervisor_loss_adopts_only_own_tree(tmp_path):
    root = tmp_path/"controller"
    controller = subprocess.Popen([sys.executable, "-c",
        "from auto_vlsi_postlock.tests.test_winner_runtime import launch_fixture; import sys; launch_fixture(sys.argv[1])",
        str(root)])
    sentinel = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        stage = root/"stages/one"
        until(lambda: (stage/"child.json").is_file() and "grandchild" in (stage/"stdout.log").read_text())
        born = read_json(stage/"started.json")["supervisor"]
        child = read_json(stage/"child.json")["leader"]
        assert same_process(born) and same_process(child)
        before = file_ref(stage/"specification.json")
        controller.kill()
        controller.wait(timeout=3)
        os.kill(born["pid"], signal.SIGKILL)
        until(lambda: drained_guard(stage))
        receipt = read_json(stage/"guard_receipt.json")
        assert receipt["worker"] == born and receipt["worker_exit_code"] == -signal.SIGKILL
        assert receipt["signaled_adopted_children"] and receipt["remaining_owned"] == []
        assert not running(child) and sentinel.poll() is None
        assert receipt["cpu_ids"] == sorted(os.sched_getaffinity(0))
        assert "grandchild" in (stage/"stdout.log").read_text()
        store = StateStore(root, create=False)
        try:
            assert store.generation == 2
            assert store.clock.anchor["deadline_utc"] == read_json(stage/"specification.json")["deadline_utc"]
            resumed = GuardedStageRunner(root, store)
            assert resumed.reconcile("one")["state"] == "FAILED"
            assert before == file_ref(stage/"specification.json")
            assert len(list((root/"stages").iterdir())) == 1
        finally:
            store.close()
    finally:
        for proc in (controller, sentinel):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=3)


@pytest.mark.parametrize("delay_after_commit", [False, True])
def test_acceptance_crossing_cutoff(tmp_path, monkeypatch, delay_after_commit):
    sample = [100.0]
    clock = BoundedExecutionClock.start_bounded(20, wall=lambda: sample[0],
                                               boot_clock=lambda: sample[0], boot=lambda: "fixture")
    store = StateStore(tmp_path/"acceptance", create=True, campaign_id="acceptance-fixture",
                       protocol_sha256="fixture", clock=clock, context_kind="QUALIFICATION")
    actual_write = winner_owner.write_json
    def delayed_write(path, data, **kwargs):
        actual_write(path, data, **kwargs)
        after_commit = path.name == "post_commit_observation.json"
        if after_commit == delay_after_commit:
            sample[0] += 21
    monkeypatch.setattr(winner_owner, "write_json", delayed_write)
    try:
        with pytest.raises(winner_owner.StageTimeout):
            winner_owner.acceptance_record(store, {"validation_status": "PASS"}, [], 20)
        events = [r["kind"] for r in store.events()]
        assert ("PHYSICAL_VALIDATION_COMMITTED" in events) == delay_after_commit
        assert ("PHYSICAL_ACCEPTANCE_LATE" in events) == delay_after_commit
        assert store.metadata()["sealed"] is False
    finally:
        store.close()
