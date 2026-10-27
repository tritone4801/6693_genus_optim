"""Fake-transport risk checks only; these tests never connect or launch EDA."""
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from genus_random.remote import (HOST,USER,NATIVE_ROOT,RemoteRunner,
    RemoteObservationPending,SSHTransport,TransportError)


class Clock:
    def __init__(self): self.now=100.0
    def __call__(self): return self.now
    def sleep(self,seconds): self.now+=seconds


class FakeTransport:
    def __init__(self,states,uncertain_launch=False):
        self.states=list(states);self.last="missing";self.request=None
        self.launches=0;self.fetches=0;self.uploads=0;self.uncertain_launch=uncertain_launch
        self.admission_context={'canonical_root':NATIVE_ROOT,'tmp_root':NATIVE_ROOT+'/tmp','owner_deadline_utc':1000,
                                'operation_class':'tiny'}

    def require_context(self):return self.admission_context

    def admit(self,request):
        # This existing one-shot fixture mocks resources. Actual production
        # gates and observable denials are exercised in test_native_resource_boundaries.
        return {'admitted':True,'status':'admitted','software_fixture_only':True}

    def inspect(self,operation_id):
        if self.states: self.last=self.states.pop(0)
        exists=self.last!="missing"
        state=None
        if exists:
            state={"operation_id":operation_id,"host":HOST,"status":"complete" if self.last.startswith("complete") else "running",
                "manager_pid":101,"manager_birth":"fixture_manager","native_process":{"pid":102,"birth":"fixture_native"},
                "manager_alive_now":self.last in {"running","complete_manager_alive"},
                "native_leader_alive_now":self.last=="running",
                "owned_alive_now":[{"pid":102,"birth":"fixture_native"}] if self.last=="running" else [],
                "remaining_owned_after_termination":[],"started_utc":"2026-10-23T00:00:00+00:00",
                "argv":["/fixed/tool","a b","$(literal)"],"returncode":0,
                "elapsed_seconds":1.5,"cpu_user_seconds":0.3,"cpu_system_seconds":0.1,
                "peak_memory_bytes":4096,"allocated_cpu_ids":[0,1],"cpu_scope":"SOFTWARE_FIXTURE",
                "memory_scope":"SOFTWARE_FIXTURE"}
            if self.last.startswith("complete"): state["ended_utc"]="2026-10-23T00:00:01+00:00"
        self.last_state=state
        return {"exists":exists,"request":self.request if exists else None,"state":state,"host":HOST,"user":USER}

    def upload(self,operation_id,request):
        self.uploads+=1;self.request=json.loads(json.dumps(request))

    def launch(self,operation_id):
        self.launches+=1
        if self.uncertain_launch: raise TransportError("SOFTWARE FIXTURE: response lost after actual launch")
        return {"manager_pid":101,"operation_id":operation_id}

    def fetch(self,operation_id,output_dir):
        self.fetches+=1
        Path(output_dir).mkdir(parents=True,exist_ok=True)
        (Path(output_dir)/"stdout.log").write_text("SOFTWARE_FIXTURE_NATIVE_TEXT\n")
        (Path(output_dir)/"state.json").write_text(json.dumps({k:v for k,v in self.last_state.items()
            if k not in {"manager_alive_now","native_leader_alive_now","owned_alive_now"}}))
        (Path(output_dir)/"request.json").write_text(json.dumps(self.request))


class RemoteTests(unittest.TestCase):
    def setUp(self):
        parent=os.environ.get("GENUS_RANDOM_TEST_TMP")
        if parent is None and os.name=="nt": parent=str(Path(__file__).resolve().parents[1]/"runs/software_fixtures")
        if parent:Path(parent).mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix="sha256_fake_remote_",dir=parent)
        self.root=Path(self.temp.name);self.clock=Clock()

    def tearDown(self): self.temp.cleanup()

    def runner(self,transport,timeout=2):
        return RemoteRunner(self.root,transport,self.clock,self.clock.sleep,poll_s=0.1,observe_timeout_s=timeout)

    def run_job(self,runner,op="fixture_01",phase=1000):
        return runner.run(op,["/fixed/tool","a b","$(literal)"],{"input.tcl":"puts {fixture}\n"},
            {"OUTPUT":"{run_dir}/a b","ROOT":"{root}"},phase,100,synthesis_launch=True)

    def test_one_launch_environment_and_actual_terminal_ownership(self):
        transport=FakeTransport(["missing","running","complete_manager_alive","complete"])
        result=self.run_job(self.runner(transport))
        self.assertEqual(transport.launches,1)
        self.assertEqual(transport.fetches,1)
        self.assertTrue(result["terminal"])
        self.assertEqual(result["execution_status"],"completed")
        self.assertEqual(result["remaining_owned"],[])
        self.assertAlmostEqual(result["cpu_seconds"],0.4)
        self.assertEqual(transport.request["environment"]["OUTPUT"],NATIVE_ROOT+"/operations/fixture_01/a b")
        self.assertEqual(transport.request["deadline_utc"],200)
        self.assertEqual(transport.request["argv"][2],"$(literal)")
        self.assertFalse((self.root/"runs/ledger.jsonl").exists())

    def test_uncertain_ssh_launch_is_never_launched_twice(self):
        class MalformedResponse(SSHTransport):
            def _exec(self,*args,**kwargs): return b"response lost after launch"
        with self.assertRaises(TransportError):
            MalformedResponse._json_response(MalformedResponse()._exec('SOFTWARE_FIXTURE'))
        transport=FakeTransport(["missing","running","complete"],uncertain_launch=True)
        result=self.run_job(self.runner(transport))
        self.assertTrue(result["terminal"])
        self.assertEqual(transport.launches,1)
        self.assertTrue((self.root/"runs/remote_control/fixture_01/launch_intent.json").is_file())

    def test_observation_timeout_resume_and_global_active_operation(self):
        transport=FakeTransport(["missing","running"])
        runner=self.runner(transport,timeout=0.25)
        with self.assertRaises(RemoteObservationPending) as pending:
            self.run_job(runner)
        self.assertFalse(pending.exception.receipt["terminal"])
        self.assertIsNone(pending.exception.receipt["execution_status"])
        original=json.loads((self.root/"runs/remote_control/fixture_01/native_request.json").read_text())
        with self.assertRaises(RemoteObservationPending) as other:
            self.run_job(runner,"fixture_other")
        self.assertEqual(other.exception.receipt["resume_operation_id"],"fixture_01")
        transport.states=["complete"]
        result=self.run_job(runner)
        self.assertEqual(transport.launches,1)
        self.assertEqual(result["operation_deadline"],original["deadline_utc"])
        with self.assertRaises(ValueError):
            runner.run("fixture_01",["changed"],{}, {},1000,100)

    def test_prelaunch_expiry_is_not_a_native_launch(self):
        transport=FakeTransport(["missing"])
        result=self.run_job(self.runner(transport),phase=150)
        self.assertTrue(result["terminal"])
        self.assertFalse(result["started"])
        self.assertEqual(result["execution_status"],"interrupted")
        self.assertEqual(transport.launches,0)

    def test_fetch_rejects_tar_path_escape_without_any_transport(self):
        payload=io.BytesIO()
        with tarfile.open(fileobj=payload,mode="w:gz") as archive:
            info=tarfile.TarInfo("../escaped.txt");info.size=3
            archive.addfile(info,io.BytesIO(b"bad"))
        class FakeBytes(SSHTransport):
            def _python(self,*args,**kwargs): return payload.getvalue()
        with self.assertRaises(ValueError): FakeBytes().fetch("fixture_01",self.root/"mirror")
        self.assertFalse((self.root/"escaped.txt").exists())


if __name__=="__main__":unittest.main()
