"""One serial native controller with cold preparation and stage-level recovery.

Serial execution is the explicitly authorized fallback. The policy, evidence
consumer and absolute five-hour clock are shared by every attempted action.
Qualification and confirmation use separate finite clocks and empty databases.
"""
from __future__ import annotations
from dataclasses import asdict
import json
import os
from pathlib import Path
import resource
import sqlite3
import sys
import time
from .acceptance import EvidenceConsumer
from .catalog import materialize, plan_materialization
from .c0_job import prepare_c0, validate_c0_binding
from .common import ContractError, check_ref, durable_bytes, file_ref, identity, read_json, write_json
from .completion import CompletionEstimator, STAGES
from .contracts import DesignSpec, Recipe, snapshot_original
from .frontend import ElaboratedDesign
from .native import prepare_synthesis, validate_synthesis_binding, unique_refs
from .policies import select_policy
from .proof import consume_native_proof, identity_c1, prepare_native_proof, semantic_proof_key, validate_native_binding
from .resources import HostRegistry, LegacyHostLease, ResourceAdmission
from .runtime import NativeStageRunner, group_members, process_identity, same_process
from .search import Observation, RTL
from .state import BoundedExecutionClock, CampaignClock, StateStore, boottime
from .technology_store import TechnologyStore


class NoAdmission(ContractError):
    pass


def prior_context_terminal(actor):
    if same_process(actor["owner_process"]):
        # An intentional same-process transition is possible only after the
        # prior database is sealed and all its native stages are drained.
        database = Path(actor["campaign_root"])/"campaign.sqlite3"
        if not database.is_file():
            return False
        connection = sqlite3.connect(database.as_uri()+"?mode=ro", uri=True)
        try:
            row = connection.execute("SELECT value FROM metadata WHERE key='sealed'").fetchone()
            if row is None or json.loads(row[0]) is not True:
                return False
        finally:
            connection.close()
    for path in (Path(actor["campaign_root"])/"stages").glob("*/specification.json"):
        directory = path.parent
        if (directory/"guard_start.json").is_file():
            from auto_vlsi_postlock.winner_guard import drained_guard
            if not drained_guard(directory):
                return False
            continue
        if not (directory/"started.json").is_file() or not (directory/"receipt.json").is_file():
            return False
        if same_process(read_json(directory/"started.json")["supervisor"]):
            return False
        receipt = read_json(directory/"receipt.json")
        if receipt["remaining_owned"] or receipt["specification"] != file_ref(path):
            return False
        if (directory/"child.json").is_file() and group_members(read_json(directory/"child.json")["leader"]["pgid"]):
            return False
    return True


def build_registry(root, protocol, original, spec):
    """All target-dependent work here runs after the context clock starts."""
    catalog = read_json(protocol["catalog"]["manifest"]["path"])
    rows = []
    for f in (e for e in catalog["entries"] if e["direction"] == "forward"):
        for i in (e for e in catalog["entries"] if e["direction"] == "inverse"):
            if protocol["search"].get("method") == "P_ONLY" and not (f["identity"] and i["identity"]):
                continue
            logical = "candidates/"+f["implementation_id"].replace(":", "_")+"__"+i["implementation_id"].replace(":", "_")
            destination = root/logical
            if (destination/"candidate.json").is_file():
                plan = plan_materialization(root/"inputs/original", spec, original, protocol["catalog"]["root"], catalog,
                    f["implementation_id"], i["implementation_id"])
                if any((destination/p).read_bytes() != raw for p, raw in plan["contents"].items()):
                    raise ContractError("Interrupted cold preparation changed candidate bytes")
                candidate = read_json(destination/"candidate.json")
                if ElaboratedDesign(destination, DesignSpec(**candidate["design_spec"])).inventory()["source_manifest"] != candidate["source_manifest"]:
                    raise ContractError("Interrupted candidate manifest changed")
            else:
                if destination.exists():
                    n = 1
                    while (root/(logical+"__recovery_%03d" % n)).exists():
                        n += 1
                    logical += "__recovery_%03d" % n
                    destination = root/logical
                candidate = materialize(root/"inputs/original", spec, original, protocol["catalog"]["root"], catalog,
                                        f["implementation_id"], i["implementation_id"], destination)
            rtl = RTL(candidate["source_manifest"]["sha256"], f["implementation_id"], i["implementation_id"],
                      f["structural_family"], i["structural_family"], f["static_novelty_rank"], i["static_novelty_rank"])
            rows.append({"rtl": asdict(rtl), "candidate_root": logical, "candidate": file_ref(root/logical/"candidate.json", logical_path=logical+"/candidate.json")})
    if len({r["rtl"]["rtl_id"] for r in rows}) != len(rows):
        raise ContractError("Duplicate emitted sources must be resolved before opening the search space")
    return rows


class Session:
    def timed(self,kind,work,**fields):
        started = time.monotonic()
        cpu = resource.getrusage(resource.RUSAGE_SELF)
        try:
            return work()
        finally:
            ended = resource.getrusage(resource.RUSAGE_SELF)
            self.store.append_event('CONTROLLER_PHASE_COMPLETE',{'phase':kind,'wall_s':time.monotonic()-started,
                'cpu_seconds':ended.ru_utime+ended.ru_stime-cpu.ru_utime-cpu.ru_stime,
                'scope':'disjoint synchronous controller phase; CPU is a subset of the process segment',**fields})

    def __init__(self, root, protocol_path=None, *, create=False, campaign_id=None, context_kind="MAIN",
                 bounded_seconds=None, inherited_lock_fd=None, parent_campaign=None, qualification_clock=None):
        self.root = Path(root).resolve()
        if create:
            protocol = read_json(protocol_path)
            unique_refs(protocol["implementation_files"])
        else:
            protocol = read_json(self.root/"protocol.json")
        self.protocol = protocol
        profile = protocol["resource_profile"]
        if len(profile["lane_masks"]) != 1:
            raise ContractError("This qualified fallback enables exactly one serial native lane")
        os.sched_setaffinity(0, set(profile["cpu_pool"]))
        current_nice = os.getpriority(os.PRIO_PROCESS, 0)
        if current_nice < 10:
            os.nice(10-current_nice)
        for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ[key] = "1"
        self.lease = LegacyHostLease(profile["shared_lock"])
        if inherited_lock_fd is None:
            self.lease.acquire()
        else:
            self.lease.fd = inherited_lock_fd
            self.lease.check()
        if context_kind not in ("QUALIFICATION", "COMPARISON", "COMPARISON_CONFIRMATION") and create:
            from .entry import verify_frozen_protocol
            verify_frozen_protocol(protocol, context_kind=context_kind, recheck=True)
        elif context_kind in ("COMPARISON", "COMPARISON_CONFIRMATION") and create:
            from .study import verify_arm
            verify_arm(protocol, self.root, campaign_id, context_kind, parent_campaign)
        self.controller_cpu_start = resource.getrusage(resource.RUSAGE_SELF)
        self.controller_started = time.time()
        if create:
            # No original RTL is read or elaborated until this immutable start.
            clock = CampaignClock.start() if context_kind in ("MAIN", "COMPARISON") else BoundedExecutionClock.start_bounded(bounded_seconds)
            if qualification_clock is not None:
                if (context_kind != "QUALIFICATION" or qualification_clock.BUDGET != bounded_seconds or
                        qualification_clock.remaining() <= 0):
                    raise ContractError("Only an active bounded qualification may supply its original clock")
                clock = qualification_clock
            self.store = StateStore(self.root, create=True, campaign_id=campaign_id,
                protocol_sha256=identity("auto_vlsi.protocol.v1", protocol), clock=clock, context_kind=context_kind)
            write_json(self.root/"protocol.json", protocol)
        else:
            self.store = StateStore(self.root, protocol_sha256=identity("auto_vlsi.protocol.v1", protocol))
        meta = self.store.metadata()
        if not create and meta["context_kind"] in ("CONFIRMATION", "COMPARISON_CONFIRMATION") and parent_campaign is None:
            owners = read_json(protocol["host_registry_path"])["contexts"]
            parent_campaign = next(a["parent_campaign"] for a in owners if a["context_id"] == meta["campaign_id"])
        if not create and meta["context_kind"] in ("COMPARISON", "COMPARISON_CONFIRMATION"):
            from .study import verify_arm
            verify_arm(protocol, self.root, meta["campaign_id"], meta["context_kind"], parent_campaign, resume=True)
        self.registry = HostRegistry(protocol["host_registry_path"], self.lease, project_id=protocol["project_id"])
        self.actor = self.registry.claim(context_id=meta["campaign_id"], context_kind=meta["context_kind"], campaign_root=self.root,
            clock_anchor=self.store.clock.checkpoint(), protocol_sha256=meta["protocol_sha256"], prior_terminal=prior_context_terminal,
            parent_campaign=parent_campaign, comparison=protocol.get("comparison"))
        self._authority()
        from .license_probe import LicenseProbeManager
        self.license_manager = LicenseProbeManager(self.root, profile["license_probe"]) if "license_probe" in profile else None
        self.admission = ResourceAdmission(profile, self.store.clock, self.lease, license_manager=self.license_manager)
        self.runner = NativeStageRunner(self.root, self.store, python=protocol["python"]["file"]["path"],
            admission=self.admission, registry=self.registry, execution_authority=self.authority_ref)
        self.spec = DesignSpec(**protocol["design_spec"])
        if create or not (self.root/"context.json").is_file():
            self._prepare_context()
        self.context = read_json(self.root/"context.json")
        self.protocol_ref = file_ref(self.root/"protocol.json", logical_path="protocol.json")
        self.context_ref = file_ref(self.root/"context.json", logical_path="context.json")
        self.original = read_json(check_ref(self.root, self.context["original_inventory"]))
        self.catalog = read_json(protocol["catalog"]["manifest"]["path"])
        self.rows = {r["rtl"]["rtl_id"]: r for r in self.context["candidate_registry"]}
        self.policy = select_policy([RTL(**r["rtl"]) for r in self.rows.values()],
            [Recipe(**r) for r in protocol["recipes"]], self.catalog, protocol["search"], protocol["timing"]["period_s"]*1e12)
        self.estimator = CompletionEstimator(protocol) if "completion_estimator" in protocol else None
        self.proof_keys = {}
        self.technology = TechnologyStore(protocol["technology_store_path"])
        self.resolved = self.technology.resolve([r["path"] for r in protocol["platform"]["libraries"]],
            [r["path"] for r in protocol["platform"]["lefs"]], protocol["technology_interpretation"])
        if self.estimator and [file_ref(p) for p in self.resolved["libraries"]] != protocol["proof_profile"]["models"]:
            raise ContractError("Resolved proof libraries differ before any target native stage")
        self.consumer = EvidenceConsumer(self.store, self.protocol_ref, self.context_ref, self.technology)
        self._replay()
        if create and context_kind == "COMPARISON":
            self.store.append_event("COLD_COMPARISON_SPACE", {"study": protocol["comparison"]["manifest"],
                "method": protocol["search"]["method"], "seed": protocol["search"]["seed"],
                "baseline": self.policy.baseline_action.action_id,
                "action_ids": [a.action_id for a in self.policy.actions], "proof_cache_imported": False,
                "runtime_history_imported": False, "quality_history_imported": False})
        self.store.append_event("CONTROLLER_CPU_SEGMENT_STARTED", {"process": process_identity(os.getpid()), "generation": self.store.generation})

    def _authority(self):
        meta = self.store.metadata()
        profile = self.protocol["resource_profile"]
        authority = {"schema_version": "auto_vlsi.execution_authority.v1", "campaign_id": meta["campaign_id"],
            "context_kind": meta["context_kind"], "resource_profile_sha256": identity("auto_vlsi.resource_profile.v1", profile),
            "registry_actor": self.actor, "implementation_files": self.protocol["implementation_files"],
            "tools": self.protocol["native_tools"], "allowed_python_modules": ["auto_vlsi.c0_job"],
            "execution_budget_s": self.store.clock.BUDGET}
        if meta["context_kind"] == "QUALIFICATION":
            authority.update(scope="CONTROLLED_QUALIFICATION_ONLY", main_campaign_permission=False,
                bounds_are_calibrated_predictions=False, qualification_purpose="Integrated producer-independent native trial qualification")
            if self.protocol.get("continuation_qualification"):
                authority["allowed_python_modules"].append("auto_vlsi.tools.native_guard_fixture")
        elif meta["context_kind"] in ("COMPARISON", "COMPARISON_CONFIRMATION"):
            authority.update(scope="QUALIFIED_COMPARISON", comparison=self.protocol["comparison"],
                             entry_receipt=self.protocol["continuation_receipt"])
        else:
            authority.update(scope="QUALIFIED_EXPERIMENT", entry_receipt=self.protocol["entry_receipt"])
        target = self.root/("execution_authority_%04d.json" % self.store.generation)
        write_json(target, authority)
        self.authority_ref = file_ref(target)

    def _prepare_context(self):
        started = time.monotonic()
        snapshot = self.root/"inputs/original"
        if snapshot.exists():
            for ref in self.protocol["original_sources"]["files"]:
                path = snapshot/ref["path"]
                if path.exists():
                    check_ref(snapshot, ref)
                else:
                    raw = check_ref(self.protocol["original_source_root"], ref).read_bytes()
                    durable_bytes(path, raw)
                    path.chmod(0o444)
        else:
            snapshot_original(self.protocol["original_source_root"], snapshot, self.spec)
        original = ElaboratedDesign(self.root/"inputs/original", self.spec).inventory()
        if original["source_manifest"] != self.protocol["original_sources"]:
            raise ContractError("Cold original snapshot differs from the pinned original bytes")
        inventory_path = self.root/"inputs/original_inventory.json"
        if inventory_path.exists():
            if read_json(inventory_path) != original:
                raise ContractError("Interrupted original inventory changed")
        else:
            write_json(inventory_path, original)
        rows = build_registry(self.root, self.protocol, original, self.spec)
        context = {"schema_version": "auto_vlsi.campaign_context.v1", "campaign_id": self.store.metadata()["campaign_id"],
            "protocol": file_ref(self.root/"protocol.json", logical_path="protocol.json"), "clock": self.store.clock.checkpoint(),
            "original_root": "inputs/original", "original_inventory": file_ref(self.root/"inputs/original_inventory.json", logical_path="inputs/original_inventory.json"),
            "candidate_registry": rows}
        write_json(self.root/"context.json", context)
        self.store.append_event("COLD_TARGET_PREPARATION_COMPLETE", {"wall_s": time.monotonic()-started,
            "distinct_rtls": len(rows), "context": file_ref(self.root/"context.json", logical_path="context.json")})

    def _replay(self):
        for event in self.store.events():
            p = event["payload"]
            if event["kind"] == "ACTION_RESERVED":
                d = p["decision"]
                a = self.policy.by_id[p["action_id"]]
                self.policy.reserve(a, d["decision_class"], d["complete_incremental_cost_s"], parents=d["supporting_parents"],
                    model=d["model"], predicted=d["prediction"], remaining=d["remaining_time_s"])
            elif event["kind"] == "ACCEPTANCE_OBSERVED":
                self._ingest(p["trial_id"], p["acceptance"], event["sequence"])

    def _ingest(self, trial_id, accepted, sequence, *, persist_timing=False):
        row = self.store.db.execute("SELECT * FROM trials WHERE trial_id=?", (trial_id,)).fetchone()
        validation = read_json(check_ref(self.root, accepted["validation"]))
        record = validation["record"]
        m, proofs = record["measurement"], record["proofs"]
        # Reconcile immutable post-commit evidence before it trains or wins.
        checked = self.consumer.committer.reconcile(trial_id)
        disposition = checked["disposition"]
        stage_rows = self.store.db.execute("SELECT * FROM stages WHERE trial_id=?", (trial_id,)).fetchall()
        cost, censored = 0., False
        action = self.policy.by_id[row["action_id"]]
        stage_success = {"C0": bool(record.get("c0")), "C1": proofs["c1"]["status"] == "PASS_PROVEN",
                         "GENUS": m["valid"], "C2": proofs["c2"]["status"] == "PASS_PROVEN"}
        timings = []
        for stage in stage_rows:
            if stage["receipt"]:
                reference = json.loads(stage["receipt"])
                if self.estimator and file_ref(reference["path"]) != reference:
                    raise ContractError("Bound runtime receipt changed")
                r = read_json(reference["path"])
                cost += r["service_wall_s"]
                censored |= r["timeout_censored"]
                if self.estimator:
                    kind = stage["kind"]
                    outcome = ("CENSORED" if r["timeout_censored"] else "COMPLETED"
                               if r["state"] == "SUCCEEDED" and stage_success[kind] else "FAILED")
                    timings.append(dict(sample_id=stage["stage_id"], kind=kind,
                        obligation=self.c1_key(action) if kind == "C1" else action.action_id,
                        seconds=r["service_wall_s"], disposition=outcome))
        if self.estimator:
            events = self.store.db.execute("""SELECT payload FROM events WHERE kind='CONTROLLER_PHASE_COMPLETE'
                AND json_extract(payload,'$.trial_id')=? AND json_extract(payload,'$.phase')=
                'independent_validation_and_durable_acceptance' ORDER BY sequence LIMIT 1""", (trial_id,)).fetchone()
            if events:
                timings.append(dict(sample_id=trial_id+"_acceptance", kind="acceptance", obligation=action.action_id,
                    seconds=json.loads(events[0])["wall_s"],
                    disposition="COMPLETED" if disposition in ("ELIGIBLE", "VERIFIED_INFEASIBLE") else "FAILED"))
            for sample in timings:
                self.estimator.observe(**sample)
            if persist_timing:
                self.store.append_event("COMPLETION_ESTIMATOR_UPDATED", {"trial_id": trial_id, "samples": timings})
        self.policy.ingest(Observation(action, m["area_decimal"], m["setup_wns_ps"], m["setup_tns_ps"],
            proofs["c1"]["status"], proofs["c2"]["status"], m["valid"], m["hard_constraints_pass"], disposition,
            checked.get("accepted_elapsed_s"), sequence, cost, censored))

    def c1_key(self, action):
        key = action.rtl.rtl_id
        if key not in self.proof_keys:
            ref = self.rows[key]["candidate"]
            candidate = read_json(check_ref(self.root, ref))
            self.proof_keys[key] = semantic_proof_key("C1", self.original["elaboration_key"],
                candidate["elaboration_key"], self.protocol["equivalence_contract"], self.protocol["proof_profile"])
        return self.proof_keys[key]

    def completion_path(self, action, start="C0", valid_c1=None):
        c1_key = self.c1_key(action)
        c1 = self.store.db.execute("SELECT * FROM proofs WHERE proof_key=?", (c1_key,)).fetchone()
        identity_only = (action.rtl.forward_id, action.rtl.inverse_id) == self.policy.original_pair
        cached = action.rtl.rtl_id in (self.policy.valid_c1 if valid_c1 is None else valid_c1)
        state, wait, dependency = "REQUIRED", 0, None
        if identity_only or cached or (c1 is not None and c1["state"] == "PASS"):
            state = "IDENTITY" if identity_only else "SAME_ARM_PASS"
        elif c1 is not None and c1["state"] == "PENDING" and start == "C0":
            state = "PENDING_SAME_ARM_C1"
            origin = c1["producer_stage_id"]
            stage = self.root/"stages"/origin
            started = stage/"started.json"
            # The serial owner normally has no other in-flight work. On
            # recovery an unfinished C1 still has a nonzero completion cost.
            bound = self.estimator.stage("C1", c1_key)["estimate_s"]
            spent = max(0, boottime()-read_json(started)["started_boottime"]) if started.is_file() else 0
            wait = max(self.estimator.cleanup, bound-spent)
            dependency = {"stage_id": origin, "spent_s": spent}
        elif c1 is not None and c1["state"] != "PENDING":
            state = "UNRESOLVED_SAME_ARM_C1"
        obligations = [(kind, c1_key if kind == "C1" else action.action_id)
            for kind in STAGES[STAGES.index(start):] if kind != "C1" or state == "REQUIRED"]
        result = self.estimator.path(obligations, c1_state=state, dependency_wait_s=wait, dependency=dependency)
        if state == "UNRESOLVED_SAME_ARM_C1":
            result.update(estimate_s=None, reasonable=False, blocking_proof_status=c1["state"])
        return result

    def required_path(self, action, valid_c1=None, pending=None):
        if self.estimator:
            return self.completion_path(action, valid_c1=valid_c1)["estimate_s"]
        p = self.protocol["resource_profile"]["stage_profiles"]
        key = action.rtl.rtl_id
        cached = key in (valid_c1 if valid_c1 is not None else self.policy.valid_c1)
        identity_only = (action.rtl.forward_id, action.rtl.inverse_id) == self.policy.original_pair
        return p["C0"]["cap_s"]+p["GENUS"]["cap_s"]+p["C2"]["cap_s"]+(0 if cached or identity_only else p["C1"]["cap_s"])+self.protocol["acceptance_cleanup_allowance_s"]

    def execute(self, stage_id, trial_id, kind, binding, *, remaining_path):
        row = self.store.db.execute("SELECT * FROM stages WHERE stage_id=?", (stage_id,)).fetchone()
        if row is None:
            completion = remaining_path if isinstance(remaining_path, dict) else None
            if completion is not None:
                remaining_path = completion["estimate_s"]
                self.store.append_event("COMPLETE_PATH_ESTIMATED", {"stage_id": stage_id, **completion})
            if remaining_path is None:
                raise NoAdmission("Remaining obligations lack a reasonable completion estimate under the frozen profile")
            spec = {"schema_version": "auto_vlsi.stage_spec.v1", "campaign_id": self.store.metadata()["campaign_id"],
                "trial_id": trial_id, "stage_id": stage_id, "kind": kind, "input_key": binding.get("input_key", binding.get("cache_key")),
                "argv": binding["argv"], "inputs": binding.get("inputs", [])+[file_ref(binding["binding_path"])],
                "cwd": binding.get("cwd", str(Path(__file__).parents[1])), "environment": binding.get("environment", {}),
                "lane": 0, "required_path_s": remaining_path}
            if completion is not None:
                spec["completion_estimate"] = completion
            wait_start = None
            wait_reasons = set()
            while True:
                if self.store.clock.remaining() < remaining_path:
                    if completion is not None and wait_start is not None:
                        self.store.append_event("NATIVE_ADMISSION_WAIT_ENDED", {"stage_id": stage_id,
                            "wall_s": time.monotonic()-wait_start, "reasons": sorted(wait_reasons), "admitted": False})
                    raise NoAdmission("Complete remaining path no longer fits the original deadline")
                admission_start = time.monotonic()
                observed = self.runner.launch(spec)
                if observed["state"] != "ADMISSION_WAIT":
                    break
                if wait_start is None:
                    wait_start = admission_start
                wait_reasons.update(observed["admission"]["reasons"])
                self.publish("ADMISSION_WAIT", stage_id=stage_id, reasons=observed["admission"]["reasons"])
                time.sleep(min(1., self.store.clock.remaining()))
            if completion is not None and wait_start is not None:
                self.store.append_event("NATIVE_ADMISSION_WAIT_ENDED", {"stage_id": stage_id,
                    "wall_s": time.monotonic()-wait_start, "reasons": sorted(wait_reasons), "admitted": True})
        else:
            observed = self.runner.reconcile(stage_id)
        while observed["state"] in ("RUNNING", "OWNERSHIP_PENDING"):
            self.publish("STAGE_RUNNING", stage_id=stage_id, kind=kind)
            if observed["state"] == "OWNERSHIP_PENDING" and not (self.root/"stages"/stage_id/"started.json").is_file():
                # An acquired shared lease excludes any surviving inherited
                # owner after a restart, but an uncertain attempt is retained.
                if row is not None:
                    raise ContractError("Unresolved pre-start stage; retained without duplicate launch")
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024 > self.protocol["resource_profile"]["helper_memory_bound_bytes"]:
                self.runner.cancel(stage_id, "Controller helper RSS exceeded the declared envelope")
            time.sleep(.25)
            observed = self.runner.reconcile(stage_id)
        current = self.store.db.execute("SELECT state FROM stages WHERE stage_id=?", (stage_id,)).fetchone()[0]
        if current not in ("SUCCEEDED", "FAILED", "TIMEOUT", "CANCELLED", "NOT_RUN"):
            self.store.stage_update(stage_id, observed["state"], receipt=observed.get("receipt_ref"))
        return observed["receipt"]

    def _proof(self, kind, directory, stage_id, trial_id, candidate_root, candidate, remaining_path, netlist=None):
        args = dict(campaign_id=self.store.metadata()["campaign_id"], kind=kind,
            spec=self.spec if kind == "C1" else DesignSpec(**candidate["design_spec"]),
            golden_root=self.root/"inputs/original" if kind == "C1" else candidate_root,
            golden_sources=self.spec.sources if kind == "C1" else candidate["design_spec"]["sources"],
            revised_root=candidate_root if kind == "C1" else netlist.parent,
            revised_sources=candidate["design_spec"]["sources"] if kind == "C1" else [netlist.name],
            candidate_elaboration=candidate["elaboration_key"], original_elaboration=self.original["elaboration_key"],
            original_inventory=self.original, libraries=self.resolved["libraries"], contract=self.protocol["equivalence_contract"], profile=self.protocol["proof_profile"])
        path = directory/"binding.json"
        b = self.timed('proof_binding_preparation',lambda:validate_native_binding(path, **args) if path.exists() else prepare_native_proof(directory, **args))
        b = dict(b, binding_path=str(path), inputs=b["golden_sources"]+b["revised_sources"]+b["models"]+[b["script"], b["template"]])
        r = self.execute(stage_id, trial_id, kind, b, remaining_path=remaining_path)
        result = consume_native_proof(path, r, (r.get("stdout") or {}).get("path"), campaign_id=self.store.metadata()["campaign_id"])
        out = directory/"producer_consumption.json"
        if out.exists():
            if read_json(out) != result:
                raise ContractError("Recovered proof consumption changed")
        else:
            write_json(out, result)
        return result, file_ref(out, logical_path=out.relative_to(self.root).as_posix())

    def run_trial(self, trial_id):
        row = self.store.db.execute("SELECT * FROM trials WHERE trial_id=?", (trial_id,)).fetchone()
        if row["acceptance"]:
            return self.consumer.committer.reconcile(trial_id)
        request = json.loads(row["specification"])
        action = self.policy.by_id[row["action_id"]]
        candidate_root = self.root/request["candidate_root"]
        candidate = read_json(candidate_root/"candidate.json")
        profiles = self.protocol["resource_profile"]["stage_profiles"]
        allowance = self.protocol["acceptance_cleanup_allowance_s"]
        def remaining(start):
            if self.estimator:
                return self.completion_path(action, start)
            if start == "C0":
                return self.required_path(action)
            return sum(profiles[k]["cap_s"] for k in STAGES[STAGES.index(start):-1])+allowance
        try:
            c0args = dict(campaign_root=self.root, protocol_ref=self.protocol_ref, context_ref=self.context_ref,
                          candidate_root=candidate_root, candidate=candidate)
            path = self.root/request["c0_directory"]/"binding.json"
            b = self.timed('target_C0_preparation',lambda:validate_c0_binding(path, **c0args) if path.exists() else prepare_c0(path.parent, **c0args))
            r = self.execute(request["c0_stage_id"], trial_id, "C0", dict(b, binding_path=str(path)), remaining_path=remaining("C0"))
            if r["state"] != "SUCCEEDED":
                raise ContractError("C0 helper did not complete")
            key = semantic_proof_key("C1", self.original["elaboration_key"], candidate["elaboration_key"],
                                     self.protocol["equivalence_contract"], self.protocol["proof_profile"])
            dependency = self.store.proof_request(key, trial_id, request["c1_stage_id"])
            if dependency["disposition"] == "PRODUCER":
                if self.original["source_manifest"] == candidate["source_manifest"] and self.original["elaboration_key"] == candidate["elaboration_key"]:
                    out = self.root/request["c1_directory"]/"identity.json"
                    cert = identity_c1(self.store.metadata()["campaign_id"], self.original, candidate,
                        self.protocol["equivalence_contract"], self.protocol["proof_profile"], out)
                    ref = file_ref(out, logical_path=out.relative_to(self.root).as_posix())
                else:
                    cert, ref = self._proof("C1", self.root/request["c1_directory"], request["c1_stage_id"], trial_id,
                        candidate_root, candidate, remaining("C1"))
                self.store.proof_complete(key, request["c1_stage_id"], "PASS" if cert["status"] in ("PASS_IDENTITY", "PASS_PROVEN") else cert["status"], ref)
            elif dependency["disposition"] == "WAIT":
                producer = dependency["cost_origin_stage_id"]
                old = self.store.db.execute("SELECT specification FROM trials WHERE trial_id=(SELECT trial_id FROM stages WHERE stage_id=?)", (producer,)).fetchone()
                if old is None:
                    raise ContractError("C1 producer interrupted before its launch intent; retained without duplicate proof")
                origin = json.loads(old[0])
                cert, ref = self._proof("C1", self.root/origin["c1_directory"], producer, origin["trial_id"], candidate_root, candidate,
                    remaining("C1"))
                self.store.proof_complete(key, producer, "PASS" if cert["status"] == "PASS_PROVEN" else cert["status"], ref)
            else:
                cert = read_json(check_ref(self.root, dependency["certificate"]))
            if cert["status"] not in ("PASS_IDENTITY", "PASS_PROVEN"):
                raise ContractError("Full C1 did not close: "+cert["status"])
            self.policy.valid_c1.add(action.rtl.rtl_id)
            path = self.root/request["genus_directory"]/"binding.json"
            args = dict(campaign_id=self.store.metadata()["campaign_id"], candidate_root=candidate_root, candidate=candidate,
                        recipe=request["recipe"], protocol=self.protocol)
            b = self.timed('synthesis_binding_preparation',lambda:validate_synthesis_binding(path, **args) if path.exists() else prepare_synthesis(path.parent, **args))
            r = self.execute(request["genus_stage_id"], trial_id, "GENUS", dict(b, binding_path=str(path)),
                remaining_path=remaining("GENUS"))
            if r["state"] != "SUCCEEDED":
                raise ContractError("Fresh synthesis did not complete: "+r["state"])
            self._proof("C2", self.root/request["c2_directory"], request["c2_stage_id"], trial_id, candidate_root, candidate,
                        remaining("C2"), Path(b["actual_netlist_path"]))
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.store.append_event("TRIAL_PRODUCER_STOPPED", {"trial_id": trial_id, "error": type(error).__name__+": "+str(error)})
        accepted = self.timed('independent_validation_and_durable_acceptance',lambda:self.consumer.validate_and_commit(trial_id),
                              **({"trial_id": trial_id} if self.estimator else {}))
        event = self.store.db.execute("SELECT sequence FROM events WHERE kind='ACCEPTANCE_OBSERVED' ORDER BY sequence DESC LIMIT 1").fetchone()
        self._ingest(trial_id, accepted, event[0], persist_timing=True)
        self.publish("TRIAL_CONSUMED", trial_id=trial_id, disposition=accepted["disposition"])
        return accepted

    def reserve(self, action, decision):
        trial_id = "trial_%04d" % (self.store.db.execute("SELECT count(*) FROM trials").fetchone()[0]+1)
        request = {"schema_version": "auto_vlsi.trial_request.v1", "trial_id": trial_id,
            "forward_id": action.rtl.forward_id, "inverse_id": action.rtl.inverse_id, "recipe": asdict(action.recipe),
            "candidate_root": self.rows[action.rtl.rtl_id]["candidate_root"]}
        for kind, key in (("c0", "c0"), ("c1", "c1"), ("genus", "genus"), ("c2", "c2")):
            request[key+"_directory"] = "jobs/"+trial_id+"/"+kind
            request[key+"_stage_id"] = trial_id+"_"+kind
        self.store.register_trial(trial_id, action.action_id, request, decision)
        return trial_id

    def publish(self, state, **fields):
        signature = (state, fields)
        if getattr(self, "last_publish_signature", None) == signature and time.monotonic()-self.last_publish_time < 2:
            return
        self.last_publish_signature, self.last_publish_time = signature, time.monotonic()
        write_json(self.root/"status.json", {"schema_version": "auto_vlsi.controller_status.v1", "campaign_id": self.store.metadata()["campaign_id"],
            "state": state, "elapsed_s": self.store.clock.elapsed(), "remaining_s": self.store.clock.remaining(),
            "incumbent_action_id": self.policy.incumbent.action.action_id if hasattr(self, "policy") and self.policy.incumbent else None,
            **fields}, replace=(self.root/"status.json").exists())

    def run_search(self, *, maximum_trials=None):
        attempted = 0
        budget_wait_start = None
        comparison = self.store.metadata()["context_kind"] == "COMPARISON"
        if comparison and maximum_trials is not None:
            raise ContractError("A comparison arm has no trial-count early stop")
        for row in self.store.db.execute("SELECT trial_id FROM trials WHERE acceptance IS NULL ORDER BY trial_id").fetchall():
            self.run_trial(row[0])
        if comparison:
            baseline = self.policy.baseline_action
            if baseline.action_id not in self.policy.reserved:
                path = self.completion_path(baseline)
                if path["estimate_s"] is None or path["estimate_s"] > self.store.clock.remaining():
                    self.store.append_event("BASELINE_NOT_ADMITTED", path)
                    return "BASELINE_INVALID"
                action, decision = self.policy.propose_next(self.store.clock.remaining(), self.required_path)
                if action != baseline:
                    raise ContractError("A cold arm must reserve its own original/MHH baseline first")
                decision["completion_estimate"] = path
                self.run_trial(self.reserve(action, decision))
            row = self.policy.observations.get(baseline.action_id)
            if row is None or not row.eligible:
                return "BASELINE_INFEASIBLE" if row and row.verified else "BASELINE_INVALID"
        while self.store.clock.remaining() > 0:
            proposed = self.policy.propose_next(self.store.clock.remaining(), self.required_path)
            if proposed is None:
                finite_space_remaining = any(a.action_id not in self.policy.reserved and a.rtl.rtl_id not in self.policy.invalid_rtl for a in self.policy.actions)
                if not finite_space_remaining:
                    return "EXHAUSTED_SPACE"
                if budget_wait_start is None:
                    budget_wait_start = self.store.clock.elapsed()
                    payload = {'started_elapsed_s':budget_wait_start}
                    if comparison:
                        payload.update(deferred=getattr(self.policy, "deferred", []),
                            available_paths={a.action_id: self.completion_path(a) for a in self.policy.actions
                                if a.action_id not in self.policy.reserved and a.rtl.rtl_id not in self.policy.invalid_rtl})
                    self.store.append_event('NO_ADMISSIBLE_PATH_WAIT_STARTED',payload)
                self.publish("NO_ADMISSIBLE_PATH_WAITING_FOR_ORIGINAL_HORIZON")
                # The serial state cannot change without new work. The
                # remaining horizon can only shrink until the arm closes.
                time.sleep(min(60. if comparison else 1., self.store.clock.remaining()))
                continue
            if budget_wait_start is not None:
                self.store.append_event('NO_ADMISSIBLE_PATH_WAIT_ENDED',{'wall_s':self.store.clock.elapsed()-budget_wait_start})
                budget_wait_start = None
            action, decision = proposed
            if comparison:
                decision["completion_estimate"] = self.completion_path(action)
            self.run_trial(self.reserve(action, decision))
            attempted += 1
            if maximum_trials is not None and attempted >= maximum_trials:
                if self.store.metadata()["context_kind"] == "MAIN":
                    raise ContractError("A formal main campaign has no trial-count early stop")
                return "BOUNDED_QUALIFICATION_COMPLETE"
        if budget_wait_start is not None:
            self.store.append_event('NO_ADMISSIBLE_PATH_WAIT_ENDED',{'wall_s':self.store.clock.elapsed()-budget_wait_start})
        return "NO_ADMISSIBLE_PATH_AT_HORIZON" if comparison and budget_wait_start is not None else "SEALED"

    def close(self):
        if hasattr(self, "store"):
            usage = resource.getrusage(resource.RUSAGE_SELF)
            write_json(self.root/("controller_usage_%04d.json" % self.store.generation), {
                "generation": self.store.generation, "process": process_identity(os.getpid()),
                "wall_s": time.time()-self.controller_started,
                "cpu_seconds": usage.ru_utime+usage.ru_stime-self.controller_cpu_start.ru_utime-self.controller_cpu_start.ru_stime,
                "peak_rusage_rss_bytes": usage.ru_maxrss*1024, "scope": "this_process_segment_until_final_close_sample_including_seal"})
            if not self.store.metadata()["sealed"]:
                self.store.append_event("CONTROLLER_CPU_SEGMENT_ENDED", {"generation": self.store.generation,
                    "wall_s": time.time()-self.controller_started,
                    "cpu_seconds": usage.ru_utime+usage.ru_stime-self.controller_cpu_start.ru_utime-self.controller_cpu_start.ru_stime,
                    "peak_rusage_rss_bytes": usage.ru_maxrss*1024, "scope": "this_controller_process_segment_RUSAGE_SELF"})
            self.store.close()
        self.lease.close()
