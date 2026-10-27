"""Small SOFTWARE FIXTURES only: no EDA, PDK, remote host or native claims.

Run: PYTHONPATH=src python -m unittest discover -s tests -p test_control_core.py -v
The Linux-only nested setsid case must be executed on the native Linux host;
a Windows skip does not establish that case's result.
"""
import itertools
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from genus_random.budget import Budget, resolved_stage_caps
from genus_random.ledger import Ledger, PROTOCOL, canonical_json
from genus_random.process import run_owned
from genus_random.proposal import ProposalPlan


class Clock:
    def __init__(self,value=100): self.value=value
    def __call__(self): return self.value


class ControlCore(unittest.TestCase):
    def setUp(self):
        temporary_parent = os.environ.get("GENUS_RANDOM_TEST_TMP")
        if temporary_parent is None and os.name == "nt":
            temporary_parent = str(Path(__file__).resolve().parents[1]/"runs/software_fixtures")
        if temporary_parent:
            Path(temporary_parent).mkdir(parents=True,exist_ok=True)
        self.temporary=tempfile.TemporaryDirectory(prefix="sha256_software_fixture_",dir=temporary_parent)
        self.root=Path(self.temporary.name)
        self.clock=Clock()
        Ledger(self.root/"runs/ledger.jsonl").append({"event":"phase_started","protocol":PROTOCOL,
            "phase":"admission","session_id":"fixture_admission","started_utc":100,
            "deadline_utc":21700,"allowance_s":21600})
        self.budget=Budget(self.root,self.clock)

    def tearDown(self): self.temporary.cleanup()

    def search(self):
        self.clock.value=120
        self.budget.close_phase("fixture_admission")
        return self.budget.start_search(11,"fixture_experiment_hash","fixture_plan_hash")

    def test_original_admission_and_atomic_phase_resume(self):
        before=(self.root/"runs/ledger.jsonl").read_bytes()
        self.assertEqual(self.budget.attach_admission("fixture_admission")["deadline_utc"],21700)
        self.assertEqual(before,(self.root/"runs/ledger.jsonl").read_bytes())
        self.budget.heartbeat("fixture_admission",{"pid":"SOFTWARE_FIXTURE_ONLY"})
        self.assertEqual(self.budget.phase("fixture_admission")["last_heartbeat"]["original_deadline_utc"],21700)
        phase=self.search()
        self.clock.value=140
        final=self.budget.close_search_and_start_finalization(11,"fixture exhausted")
        self.assertEqual(final["started_utc"],140)
        self.assertEqual(final["deadline_utc"],3740)
        resumed=Budget(self.root,self.clock)
        self.clock.value=4000
        self.assertEqual(resumed.close_search_and_start_finalization(11,"resume")["deadline_utc"],3740)
        self.assertEqual(resumed.remaining("finalize_11"),0)
        self.assertEqual(resumed.start_search(11,"fixture_experiment_hash","fixture_plan_hash")["deadline_utc"],phase["deadline_utc"])
        with self.assertRaises(ValueError): resumed.operation_deadline("finalize_11",50)
        self.assertEqual(sum(row["event"]=="phase_transition" for row in resumed.ledger.events()),1)

    def test_expired_search_resume_cannot_delay_finalization(self):
        phase=self.search()
        self.clock.value=phase["deadline_utc"]+4000
        final=self.budget.close_search_and_start_finalization(11,"offline expiry")
        self.assertEqual(final["started_utc"],phase["deadline_utc"])
        self.assertEqual(final["deadline_utc"],phase["deadline_utc"]+3600)
        self.assertEqual(self.budget.remaining("finalize_11"),0)

    def test_interrupted_admission_charges_without_new_credit(self):
        self.clock.value=150
        self.budget.reconcile_admission("fixture_admission")
        self.assertEqual(self.budget.snapshot()["admission_charged_s"],21600)
        with self.assertRaises(ValueError): self.budget.start_admission("another")
        with self.assertRaises(ValueError):
            self.budget.start_search(29,"fixture","fixture")

    def test_launch_retry_and_resume_caps(self):
        self.search()
        first=self.budget.reserve_synthesis(11,"a","fixture_cfg","random",2,reference_complete_median_s=20)
        self.assertEqual(first["launch_state"],"uncertain")
        self.assertEqual(Budget(self.root,self.clock).search_counters(11)["charged_synthesis_launches"],1)
        self.budget.synthesis_started("a",{"pid":123,"birth":"FIXTURE_ONLY"})
        outcome={"execution_status":"environment_error","retry_class":"documented_transient_infrastructure_failure",
            "retry_reason":"fixture transient license receipt"}
        self.budget.complete_attempt("a",outcome)
        self.budget.reserve_synthesis(11,"b","fixture_cfg","random",2,retry_of="a",retry_reason="same fixture cause",reference_complete_median_s=20)
        self.budget.complete_attempt("b",outcome)
        with self.assertRaises(ValueError):
            self.budget.reserve_synthesis(11,"c","another","random",2,reference_complete_median_s=20)
        with self.assertRaises(ValueError):
            self.budget.reserve_synthesis(11,"d","fixture_cfg","random",2,retry_of="a",retry_reason="again",reference_complete_median_s=20)
        self.assertEqual(self.budget.search_counters(11)["distinct_random_configs"],1)
        self.assertEqual(self.budget.search_counters(11)["retry_launches"],1)
        self.assertEqual(self.budget.search_counters(11)["consecutive_environment_errors"],2)

    def test_prevented_launch_and_stage_useful_attempt_floor(self):
        self.search()
        self.budget.reserve_synthesis(11,"prevented","fixture","random",2,reference_complete_median_s=20)
        self.budget.synthesis_prevented("prevented","fixture Popen not entered")
        self.assertEqual(self.budget.search_counters(11)["charged_synthesis_launches"],0)
        self.clock.value=self.budget.phase("search_11")["deadline_utc"]-100
        self.assertFalse(self.budget.can_start_trial("search_11",50))
        self.assertEqual(self.budget.operation_deadline("search_11",600),self.clock()+40)
        with self.assertRaises(ValueError):
            self.budget.reserve_synthesis(11,"too_late","other","random",2,reference_complete_median_s=50)
        self.assertEqual(resolved_stage_caps([{"synthesis_s":200,"proof_s":80},
            {"synthesis_s":220,"proof_s":90},{"synthesis_s":210,"proof_s":85}]),
            {"synthesis_timeout_s":880,"proof_timeout_s":360})

    def test_torn_ledger_keeps_raw_suffix_and_consumed_records(self):
        path=self.root/"fixture.jsonl"
        ledger=Ledger(path)
        ledger.append({"event":"complete","number":1})
        with path.open("ab") as stream: stream.write(b'{"event":"torn')
        self.assertEqual(len(ledger.events()),1)
        ledger.append({"event":"complete","number":2})
        self.assertEqual([row["number"] for row in ledger.events()],[1,2])
        self.assertEqual(len(list(self.root.glob("fixture.jsonl.torn.*"))),1)

    def test_sixteen_launch_cap_includes_controls_and_two_retries(self):
        self.search()
        def attempt(key,configuration,role="random",retry_of=None):
            self.budget.reserve_synthesis(11,key,configuration,role,12,retry_of=retry_of,
                retry_reason="fixture retry" if retry_of else None,reference_complete_median_s=20)
            self.budget.synthesis_started(key,{"pid":1000,"birth":"FIXTURE_ONLY_"+key})
        for control in ("reference_medium","strong_high"):
            attempt(control,control,control)
            self.budget.complete_attempt(control,{"execution_status":"completed"})
        for index in range(12):
            key="random_"+str(index)
            attempt(key,key)
            if index < 2:
                self.budget.complete_attempt(key,{"execution_status":"environment_error",
                    "retry_class":"documented_transient_infrastructure_failure","retry_reason":"fixture only"})
                attempt(key+"_retry",key,retry_of=key)
                self.budget.complete_attempt(key+"_retry",{"execution_status":"completed"})
            else:
                self.budget.complete_attempt(key,{"execution_status":"completed"})
        counts=self.budget.search_counters(11)
        self.assertEqual(counts["charged_synthesis_launches"],16)
        self.assertEqual(counts["confirmed_synthesis_starts"],16)
        self.assertEqual(counts["retry_launches"],2)
        self.assertEqual(counts["distinct_random_configs"],12)
        with self.assertRaises(ValueError):
            self.budget.reserve_synthesis(11,"seventeenth","unseen","random",12,reference_complete_median_s=20)

    def test_frozen_order_controls_and_claim_resume(self):
        values=("low","medium","high")
        legal=[dict(zip(("syn_generic_effort","syn_map_effort","syn_opt_effort"),row))
            for row in itertools.product(values,repeat=3)]
        controls=[{key:value for key in legal[0]} for value in ("medium","high")]
        proposals=ProposalPlan(self.root)
        plan=proposals.freeze(legal,controls)
        expected=sorted(canonical_json(row) for row in legal if row not in controls)
        random.Random(11).shuffle(expected)
        self.assertEqual(proposals.order(11),expected)
        self.assertEqual(plan["random_cap"],12)
        first=proposals.claim(11,"fixture_1")
        resumed=ProposalPlan(self.root)
        self.assertEqual(resumed.claim(11,"fixture_1")["configuration_id"],first["configuration_id"])
        self.assertEqual(resumed.next(11)["configuration_id"],expected[1])
        self.assertEqual(resumed.order(29),proposals.order(29))
        with self.assertRaises(ValueError): resumed.claim(29,"fixture_1")
        self.assertEqual(resumed.freeze(legal,controls)["plan_hash"],plan["plan_hash"])
        with self.assertRaises(ValueError): resumed.freeze(legal[:-1],controls)

    def test_short_command_and_timeout_are_owned_and_labelled(self):
        observations=[]
        affinity_script="""import os,ctypes
if hasattr(os,'sched_getaffinity'):
 count=len(os.sched_getaffinity(0))
else:
 kernel=ctypes.WinDLL('kernel32',use_last_error=True)
 kernel.GetCurrentProcess.restype=ctypes.c_void_p
 kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
 own,system=ctypes.c_size_t(),ctypes.c_size_t()
 assert kernel.GetProcessAffinityMask(kernel.GetCurrentProcess(),ctypes.byref(own),ctypes.byref(system))
 count=own.value.bit_count()
print('SOFTWARE_FIXTURE_CORES='+str(count))
"""
        normal=run_owned([sys.executable,"-c",affinity_script],cwd=self.root,
            phase_deadline=time.time()+65,stage_cap_s=2,lock_path=self.root/"native.lock",
            output_dir=self.root/"normal",on_started=observations.append)
        self.assertEqual(normal["execution_status"],"completed")
        self.assertEqual(normal["remaining_owned"],[])
        self.assertTrue(observations[0]["birth"])
        self.assertLessEqual(normal["allocated_cores"],8)
        observed=int((self.root/"normal/stdout.log").read_text().strip().split("=")[-1])
        self.assertGreater(observed,0)
        self.assertLessEqual(observed,8)
        timeout=run_owned([sys.executable,"-c","import time; time.sleep(30)"],cwd=self.root,
            phase_deadline=time.time()+65,stage_cap_s=0.4,lock_path=self.root/"native.lock",output_dir=self.root/"timeout")
        self.assertEqual(timeout["execution_status"],"timeout")
        self.assertEqual(timeout["remaining_owned"],[])
        self.assertLess(timeout["elapsed_s"],5)
        orphan=run_owned([sys.executable,"-c",
            "import subprocess,sys; subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'])"],
            cwd=self.root,phase_deadline=time.time()+65,stage_cap_s=2,
            lock_path=self.root/"native.lock",output_dir=self.root/"orphan")
        self.assertEqual(orphan["execution_status"],"environment_error")
        self.assertEqual(orphan["remaining_owned"],[])

    @unittest.skipUnless(sys.platform.startswith("linux"),"Requires actual Linux /proc and subreaper")
    def test_linux_nested_setsid_and_double_fork_cleanup(self):
        script="""import os,time
if os.fork()==0:
 os.setsid()
 if os.fork()==0:
  time.sleep(30)
 os._exit(0)
time.sleep(30)
"""
        result=run_owned([sys.executable,"-c",script],cwd=self.root,phase_deadline=time.time()+65,
            stage_cap_s=0.6,lock_path=self.root/"native.lock",output_dir=self.root/"nested")
        self.assertEqual(result["execution_status"],"timeout")
        self.assertEqual(result["remaining_owned"],[])
        members=json.loads((self.root/"nested/owned_processes.json").read_text())["members"]
        self.assertGreaterEqual(len(members),3)
        self.assertTrue(all(row["birth"] for row in members))


if __name__=="__main__": unittest.main()
