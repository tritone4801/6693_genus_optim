"""Resumable bounded owner and durable acceptance for one physical validation."""

from contextlib import closing, contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import resource
import signal
import sqlite3
import sys
import time

from auto_vlsi.commit import fsync_owned_evidence
from auto_vlsi.common import ContractError, check_ref, file_ref, identity, read_json, write_json
from auto_vlsi.controller import prior_context_terminal
from auto_vlsi.license_probe import LicenseProbeManager
from auto_vlsi.resources import GIB, HostRegistry, LegacyHostLease, ResourceAdmission
from auto_vlsi.runtime import process_identity
from auto_vlsi.state import BoundedExecutionClock, StateStore
from .winner_guard import GuardedStageRunner

PROTOCOL_SCHEMA = "auto_vlsi.single_winner_physical_protocol.v1"
RESULT_SCHEMA = "auto_vlsi.winner_physical_validation.v1"
PHASES = {
    # Finite stop guards. No runtime estimate is implied.
    "geometry": {"context_s": 1500, "capability_s": 180, "innovus_s": 900, "proof_s": 0,
                 "consume_s": 180, "cleanup_s": 30},
    "pdn": {"context_s": 1700, "capability_s": 180, "innovus_s": 1000, "proof_s": 0,
            "consume_s": 240, "cleanup_s": 30},
    "qualify": {"context_s": 5300, "capability_s": 180, "innovus_s": 4300, "proof_s": 0,
                "consume_s": 300, "cleanup_s": 30},
    "final": {"context_s": 9000, "capability_s": 180, "innovus_s": 5400, "proof_s": 1800,
              "consume_s": 480, "cleanup_s": 30},
}
FINAL_ROUTE_TIMEOUT_RETRY = dict(PHASES["final"], context_s=16200, innovus_s=13200)
FINAL_WITH_OBSERVATION = dict(FINAL_ROUTE_TIMEOUT_RETRY, context_s=18000, observe_s=1200)
NATIVE_TERMINAL = {"SUCCEEDED", "FAILED", "TIMEOUT", "CANCELLED", "NOT_RUN",
                   "RESOURCE_CANCELLED", "FAILED_INPUT_IDENTITY", "ADMISSION_REJECTED"}


class OwnershipUnresolved(ContractError):
    pass


class StageTimeout(ContractError):
    pass


def recorded_resource_profile(parent, root, limits, qualification_ref):
    profile = deepcopy(parent["resource_profile"])
    if profile["lane_masks"] != [profile["cpu_pool"][:2]] or len(profile["cpu_pool"]) != 4:
        raise ContractError("The bound single lane and four-core pool differ")
    if (profile["memory_soft_bytes"], profile["helper_memory_bound_bytes"],
            profile["system_reserve_bytes"]) != (12*GIB, GIB, 3*GIB):
        raise ContractError("The specified memory envelope differs from the bound resource profile")
    if sorted(os.sched_getaffinity(0)) != profile["cpu_pool"] or os.getpriority(os.PRIO_PROCESS, 0) < 10:
        raise ContractError("Launch the physical controller with the bound CPU pool and nice 10")
    st = root.parent.stat()
    profile.update(execution_context="QUALIFICATION", unknown_license_policy="bounded_single_checkout_probe",
                   cleanup_allowance_s=limits["cleanup_s"], writable_root=str(root.parent),
                   writable_root_identity={"path": str(root.parent), "dev": st.st_dev, "ino": st.st_ino,
                                           "uid": st.st_uid})

    def stage(cap, memory, features=()):
        return {"cap_s": cap, "memory_bound_bytes": memory*GIB,
                "incremental_peak_bytes": 2*GIB, "incremental_peak_inodes": 5000,
                "license_features": list(features), "qualification_evidence": qualification_ref}

    original = profile["stage_profiles"]
    # This feature name was read from the geometry probe's actual license summary.
    profile["qualified_license_capacities"]["Innovus_Impl_System"] = 1
    profile["stage_profiles"] = {
        "INNOVUS_CHECK": stage(limits["capability_s"], 2, ("Innovus_Impl_System",)),
        "INNOVUS": stage(limits["innovus_s"], 6, ("Innovus_Impl_System",)),
    }
    if "observe_s" in limits:
        profile["stage_profiles"]["INNOVUS_OBSERVE"] = stage(limits["observe_s"], 6, ("Innovus_Impl_System",))
    if "import_s" in limits:
        profile["stage_profiles"]["INNOVUS_IMPORT"] = stage(limits["import_s"], 6, ("Innovus_Impl_System",))
    if limits["proof_s"]:
        profile["stage_profiles"]["C2"] = stage(limits["proof_s"], 4, original["C2"]["license_features"])
    return profile


@contextmanager
def consumption_clock(store, seconds):
    """Limit independent parsing and acceptance under the original context."""
    clock = store.clock
    path = store.root/"consumption_clock.json"
    if path.is_file():
        anchor = read_json(path)
        if anchor["budget_s"] != seconds or anchor["boot_id"] != clock.anchor["boot_id"]:
            raise ContractError("Resumed consumption clock differs")
        until = anchor["cutoff_elapsed_s"]
    else:
        until = min(clock.BUDGET, clock.elapsed()+seconds)
        write_json(path, {"budget_s": seconds, "cutoff_elapsed_s": until, "boot_id": clock.anchor["boot_id"]})
    allowed = min(until-clock.elapsed(), clock.remaining())
    if allowed <= 0:
        raise StageTimeout("Independent consumption cannot begin after cutoff")

    def timed_out(_number, _frame):
        raise StageTimeout("Independent consumption exceeded its frozen guard")

    previous = signal.signal(signal.SIGALRM, timed_out)
    signal.setitimer(signal.ITIMER_REAL, allowed)
    try:
        yield until
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def acceptance_record(store, validated, evidence, cutoff):
    """Commit one physical result without creating an optimizer trial."""
    root, clock = store.root, store.clock
    commits = [row for row in store.events() if row["kind"] == "PHYSICAL_VALIDATION_COMMITTED"]
    if commits:
        prior_result, prior = recovered_acceptance(store)
        if prior_result != validated:
            raise ContractError("Reconsumption differs from the durable physical validation")
        return prior
    fsync_owned_evidence(root, evidence)
    sequence = len(list((root/"acceptance").glob("validation_*.json"))) + 1
    val_path = root/"acceptance"/f"validation_{sequence:04d}.json"
    write_json(val_path, {"validated_result": validated, "evidence": evidence, "validated_clock": clock.checkpoint()})
    val_ref = file_ref(val_path, logical_path=val_path.relative_to(root).as_posix())
    if clock.elapsed() >= cutoff:
        raise StageTimeout("Raw evidence and validation finished after the acceptance cutoff")
    event = store.append_event("PHYSICAL_VALIDATION_COMMITTED", {"validation": val_ref, "cutoff_s": cutoff})
    observed = clock.elapsed()
    obs_path = root/"acceptance"/"post_commit_observation.json"
    write_json(obs_path, {"commit_sequence": event, "validation": val_ref,
                         "elapsed_after_durable_commit_s": observed, "cutoff_s": cutoff,
                         "clock": clock.checkpoint()})
    obs = {"commit_sequence": event, "validation": val_ref,
           "observation": file_ref(obs_path, logical_path=obs_path.relative_to(root).as_posix()),
           "elapsed_after_durable_commit_s": observed, "within_cutoff": clock.elapsed() < cutoff}
    store.append_event("PHYSICAL_ACCEPTANCE_OBSERVED", obs)
    if not obs["within_cutoff"] or clock.elapsed() >= cutoff:
        store.append_event("PHYSICAL_ACCEPTANCE_LATE", {"observation": obs["observation"], "clock": clock.checkpoint()})
        raise StageTimeout("Durable physical acceptance or observation finished after the cutoff")
    return obs


def recovered_acceptance(store):
    events = store.events()
    commits = [row for row in events if row["kind"] == "PHYSICAL_VALIDATION_COMMITTED"]
    if not commits:
        return None
    observations = [row for row in events if row["kind"] == "PHYSICAL_ACCEPTANCE_OBSERVED"]
    if len(commits) != 1 or len(observations) != 1 or any(
            row["kind"] == "PHYSICAL_ACCEPTANCE_LATE" for row in events):
        raise ContractError("Prior physical commit is late or has no durable post-commit observation")
    observation = observations[0]["payload"]
    record = read_json(check_ref(store.root, observation["observation"]))
    validation = read_json(check_ref(store.root, observation["validation"]))
    commit = commits[0]
    if (not observation["within_cutoff"] or observation["commit_sequence"] != commit["sequence"]
            or record["commit_sequence"] != commit["sequence"]
            or not record["validation"] == commit["payload"]["validation"] == observation["validation"]
            or record["elapsed_after_durable_commit_s"] >= commit["payload"]["cutoff_s"]):
        raise ContractError("Physical post-commit observation does not bind the original transaction and cutoff")
    for reference in validation["evidence"]:
        check_ref(store.root, reference)
    return validation["validated_result"], observation


def sealed_result(root):
    db = root/"campaign.sqlite3"
    if not db.is_file():
        return None
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro", uri=True, timeout=2)) as connection:
        rows = list(connection.execute("SELECT value FROM metadata WHERE key='sealed'"))
        if len(rows) != 1 or json.loads(rows[0][0]) is not True:
            return None
        events = [json.loads(r[0]) for r in connection.execute("SELECT payload FROM events WHERE kind='CAMPAIGN_SEALED'")]
    if len(events) != 1:
        raise ContractError("A sealed physical context lacks one authoritative result event")
    exported = root/"FINAL_PHYSICAL_RESULT.json"
    if exported.is_file() and read_json(exported) != events[0]:
        raise ContractError("The exported physical result differs from the immutable SQLite seal")
    return events[0]


class WinnerOwner:
    def __init__(self, root, parent, frozen, source_refs, tools, *, create, lease):
        self.root = Path(root).resolve()
        self.lease = lease
        self.parent = parent
        self.limits = frozen["limits"]
        self.context_id = frozen["context_id"]
        self.tools = tools
        self.cpu_start = resource.getrusage(resource.RUSAGE_SELF)
        self.clock = BoundedExecutionClock(frozen["clock"])
        key = identity(PROTOCOL_SCHEMA, frozen)
        self.store = StateStore(self.root, campaign_id=self.context_id, protocol_sha256=key,
                                clock=self.clock, create=create, context_kind="QUALIFICATION")
        try:
            if self.store.metadata()["campaign_id"] != self.context_id:
                raise ContractError("The resumed database belongs to another physical attempt")
            self.frozen_path = self.root/"PHYSICAL_PROTOCOL.json"
            if create:
                write_json(self.frozen_path, frozen)
            elif read_json(self.frozen_path) != frozen:
                raise ContractError("Physical protocol differs from the original context")
            self.profile = recorded_resource_profile(parent, self.root, self.limits, file_ref(self.frozen_path))
            self.registry = HostRegistry(parent["host_registry_path"], self.lease, project_id=parent["project_id"])
            actor = self.registry.claim(context_id=self.context_id, context_kind="QUALIFICATION",
                campaign_root=self.root, clock_anchor=self.clock.checkpoint(), protocol_sha256=key,
                prior_terminal=prior_context_terminal, parent_campaign=frozen["parent"])
            authority = {"schema_version": "auto_vlsi.execution_authority.v1", "campaign_id": self.context_id,
                "context_kind": "QUALIFICATION", "resource_profile_sha256": identity("auto_vlsi.resource_profile.v1", self.profile),
                "registry_actor": actor, "scope": "CONTROLLED_QUALIFICATION_ONLY", "main_campaign_permission": False,
                "bounds_are_calibrated_predictions": False, "qualification_purpose": "Single locked AES winner physical validation",
                "execution_budget_s": self.clock.BUDGET, "implementation_files": source_refs,
                "tools": list(tools.values()), "allowed_python_modules": []}
            suffix = f"_{actor['generation']:04d}.json"
            authority_path = self.root/("execution_authority"+suffix)
            write_json(authority_path, authority)
            write_json(self.root/("resource_profile"+suffix), self.profile)
            manager = LicenseProbeManager(self.root, self.profile["license_probe"])
            self.runner = GuardedStageRunner(self.root, self.store, python=sys.executable,
                admission=ResourceAdmission(self.profile, self.clock, self.lease, license_manager=manager),
                registry=self.registry, execution_authority=file_ref(authority_path))
            self.stages = {}
        except BaseException:
            self.store.close()
            raise

    def publish(self, state, **data):
        path = self.root/"status.json"
        value = {"context_id": self.context_id, "state": state, "owner": process_identity(os.getpid()),
                 "clock": self.clock.checkpoint(), **data}
        write_json(path, value, replace=path.exists())
        print(json.dumps(value, sort_keys=True), flush=True)

    def execute(self, stage_id, kind, argv, refs, *, cwd, environment=None, downstream_s=0, key=None):
        remaining = self.profile["stage_profiles"][kind]["cap_s"] + downstream_s + self.limits["cleanup_s"]
        argv = [str(arg) for arg in argv]
        spec = {"schema_version": "auto_vlsi.stage_spec.v1", "campaign_id": self.context_id,
                "trial_id": stage_id, "stage_id": stage_id, "kind": kind,
                "input_key": key or identity("auto_vlsi.winner_physical_stage.v1", {"argv": argv, "refs": refs}),
                "argv": argv, "inputs": refs, "cwd": str(cwd), "environment": environment or {},
                "lane": 0, "required_path_s": remaining}
        directory = self.root/"stages"/stage_id
        row = self.store.db.execute("SELECT * FROM stages WHERE stage_id=?", (stage_id,)).fetchone()
        if row:
            saved = read_json(directory/"specification.json")
            if (saved != json.loads(row["specification"]) or
                    any(saved[k] != spec[k] for k in ("kind", "argv", "input_key", "cwd", "required_path_s"))
                    or any(saved["environment"].get(k) != v for k, v in spec["environment"].items())):
                raise ContractError("Resume attempted to change the original stage specification")
            state = self.runner.reconcile(stage_id)
        elif directory.exists():
            raise OwnershipUnresolved("Stage directory has no committed launch intent")
        else:
            while True:
                if self.clock.remaining() < remaining:
                    raise StageTimeout("The original context cannot admit this stage and its remaining path")
                state = self.runner.launch(spec)
                if state["state"] != "ADMISSION_WAIT":
                    break
                self.publish("ADMISSION_WAIT", stage_id=stage_id, reasons=state["admission"]["reasons"])
                time.sleep(1)
        self.publish("OBSERVING_STAGE", stage_id=stage_id)
        while state["state"] in ("RUNNING", "OWNERSHIP_PENDING"):
            if self.clock.elapsed() >= self.clock.BUDGET + self.limits["cleanup_s"]:
                raise OwnershipUnresolved("The original deadline and bounded observation grace expired")
            time.sleep(.25)
            state = self.runner.reconcile(stage_id)
        self.stages[stage_id] = {k: v for k, v in state.items() if k != "receipt"}
        if row is None or row["state"] not in NATIVE_TERMINAL:
            self.store.stage_update(stage_id, state["state"], receipt=state.get("receipt_ref"))
        self.publish("STAGE_OBSERVED", stage_id=stage_id, disposition=state["state"])
        if state["state"] == "OWNERSHIP_UNRESOLVED":
            raise OwnershipUnresolved(state["reason"])
        if state["state"] == "TIMEOUT":
            raise StageTimeout(state.get("reason", f"{stage_id} exceeded its finite native guard"))
        return state

    def finish(self, result):
        unresolved = self.runner.active_resources()
        if unresolved:
            result.update(validation_status="OWNERSHIP_UNRESOLVED", design_meets_frozen_constraints=None,
                          reserved_resources=unresolved)
        usage = resource.getrusage(resource.RUSAGE_SELF)
        result["accounting"] = {"controller_cpu_s_this_generation":
            usage.ru_utime+usage.ru_stime-self.cpu_start.ru_utime-self.cpu_start.ru_stime,
            "controller_peak_rss_bytes": usage.ru_maxrss*1024,
            "cpu_pool": sorted(os.sched_getaffinity(0)), "nice": os.getpriority(os.PRIO_PROCESS, 0)}
        result["clock"] = self.clock.checkpoint()
        result["stages"] = self.stages
        result["attempts"] = [{"id": self.context_id, "phase": result["phase"], "flow_status": result["flow_status"],
                               "validation_status": result["validation_status"], "clock": result["clock"],
                               "stages": self.stages}]
        from jsonschema import validate
        validate(result, read_json(Path(__file__).parent/"schemas/winner_physical_validation.schema.json"))
        self.store.seal(result)
        self.store.export_events(self.root/"events.jsonl")
        write_json(self.root/"FINAL_PHYSICAL_RESULT.json", result)
        self.publish("TERMINAL", validation_status=result["validation_status"])
        return result

    def close(self):
        self.store.close()


def new_clock(phase, limits=None):
    return BoundedExecutionClock.start_bounded((limits or PHASES[phase])["context_s"]).checkpoint()
