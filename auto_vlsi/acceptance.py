"""Independent raw-evidence consumption, composition and durable acceptance.

Producer summaries select no verdicts. This consumer rederives candidate bytes
and invocations, reparses native proof/measurement evidence and checks the
actual C1-covered candidate -> fresh Genus netlist -> C2 composition.
"""
from __future__ import annotations
from dataclasses import replace
import json
import os
import resource
import time
from pathlib import Path, PurePosixPath
from . import emitted_check, proof
from .catalog import plan_materialization
from .c0_job import validate_c0_binding
from .common import ContractError, canonical, check_ref, file_ref, finite, identity, read_json, sha256, write_json
from .commit import DeadlineCommitter
from .contracts import DesignSpec, Recipe
from .frontend import ElaboratedDesign
from .leaf_check import Icarus
from .native import platform_refs, unique_refs, validate_synthesis_binding
from .technology_store import consume_native_measurement


def owned_path(root, logical):
    logical = str(logical)
    pure = PurePosixPath(logical)
    if pure.is_absolute() or ".." in pure.parts or "\\" in logical or not pure.parts:
        raise ContractError("Evidence location must be owned and relative")
    root = Path(root).resolve()
    path = root.joinpath(*pure.parts)
    if not path.resolve().is_relative_to(root):
        raise ContractError("Evidence location escaped its campaign")
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ContractError("Owned evidence may not redirect through a symlink")
    return path


def owned_refs(root, paths):
    result = {}
    root = Path(root).resolve()
    for path in paths:
        path = Path(path)
        files = sorted(path.rglob("*")) if path.is_dir() else [path]
        for p in files:
            if p.is_symlink():
                raise ContractError("Owned retained evidence contains a symlink")
            if p.is_file():
                logical = p.relative_to(root).as_posix()
                owned_path(root, logical)
                result[logical] = file_ref(p, logical_path=logical)
    return [result[k] for k in sorted(result)]


def empty_proof():
    return {"status": "NOT_RUN", "cache_key": None, "certificate_refs": [],
            "producer_stage_id": None, "coverage_complete": False, "reused": False,
            "backend": "qualified_native_full_top"}


def empty_measurement():
    return {"valid": False, "area": None, "area_decimal": None, "area_unit": None,
            "setup_wns_ps": None, "setup_tns_ps": None, "timing_coverage_valid": False,
            "hard_constraints_pass": False, "validation_reasons": []}


def verify_admission(record, spec, profile):
    """Check numerical resource evidence rather than an admitted boolean alone."""
    body = {k: v for k, v in record.items() if k != "sha256"}
    profile_id = identity("auto_vlsi.resource_profile.v1", profile)
    if (record["sha256"] != identity("auto_vlsi.admission.v1", body) or not record["admitted"] or record["reasons"] or
            record["resource_profile_sha256"] != profile_id or record["kind"] != spec["kind"] or
            record["lane"] != spec["lane"] or record["cpu_ids"] != spec["cpu_ids"] or record["shared_lock"] != profile["shared_lock"]):
        raise ContractError("Native admission receipt identity/closure differs")
    f, stage = record["facts"], profile["stage_profiles"][spec["kind"]]
    if (f["host"], f["user"], f["uid"]) != (profile["host"], profile["user"], profile["uid"]):
        raise ContractError("Admission used an unexpected native host identity")
    topology = {r["cpu"]: (r["socket"], r["core"]) for r in f["topology"] if r["online"]}
    if len({topology[c] for c in profile["cpu_pool"]}) != 4 or spec["cpu_ids"] != profile["lane_masks"][spec["lane"]]:
        raise ContractError("Admission did not reserve distinct permitted physical cores")
    active = record["active_stages"]
    if len(active) >= len(profile["lane_masks"]) or any(a["lane"] == spec["lane"] for a in active):
        raise ContractError("Admission overlaps an occupied native lane")
    from .runtime import admit_memory
    expected = admit_memory(active, stage["memory_bound_bytes"], f["available_memory_bytes"],
        soft_bytes=profile["memory_soft_bytes"], reserve_bytes=profile["system_reserve_bytes"],
        helper_bound_bytes=profile["helper_memory_bound_bytes"], helper_current_bytes=f["helper_current_bytes"])
    if record["memory"] != expected or not expected["admitted"]:
        raise ContractError("Admission memory growth/reserve arithmetic differs")
    root, expected_root = f["writable_root"], profile["writable_root_identity"]
    if any(root[k] != expected_root[k] for k in ("path", "dev", "ino", "uid")):
        raise ContractError("Admission writable domain identity differs")
    if (not root["directory"] or not root["writable"] or root["mount"]["filesystem"] in ("nfs", "nfs4", "cifs") or
            "noquota" not in root["mount"]["options"] or root["free_bytes"] < record["required_free_bytes"] or
            root["free_inodes"] < record["required_free_inodes"] or
            record["required_free_bytes"] < max(5*1024**3, 2*stage["incremental_peak_bytes"]) or
            record["required_free_inodes"] < max(10000, 2*stage["incremental_peak_inodes"])):
        raise ContractError("Admission local storage/headroom is incomplete")
    for feature in stage.get("license_features", []):
        seats = profile["qualified_license_capacities"].get(feature, 0)
        used = sum(feature in profile["stage_profiles"][a["kind"]].get("license_features", []) for a in active)
        observed = f["licenses"].get(feature, {}).get("available")
        if "license_probe" in profile:
            from .license_probe import verify_observation
            verify_observation(f["licenses"][feature], profile["license_probe"], feature, f["observed_utc"])
        permitted_unknown = profile["unknown_license_policy"] == "qualified_single_no_wait_attempt" or (
            profile["unknown_license_policy"] == "bounded_single_checkout_probe" and profile.get("execution_context") == "QUALIFICATION")
        if used >= seats or observed == 0 or (observed is None and not permitted_unknown):
            raise ContractError("Admission lacks the required qualified license capacity")
    if (record["remaining_s"] < record["required_remaining_path_s"] or
            not 0 <= record["observed_utc"]-f["observed_utc"] <= profile["observation_max_age_s"]):
        raise ContractError("Admission remaining path/freshness is invalid")


class EvidenceConsumer:
    def __init__(self, store, protocol_ref, context_ref, technology_store):
        self.store, self.root, self.technology = store, store.root, technology_store
        self.protocol_ref, self.context_ref = protocol_ref, context_ref
        self.protocol = read_json(check_ref(self.root, protocol_ref))
        self.context = read_json(check_ref(self.root, context_ref))
        self.meta = store.metadata()
        if (identity("auto_vlsi.protocol.v1", self.protocol) != self.meta["protocol_sha256"] or
                self.context["campaign_id"] != self.meta["campaign_id"] or self.context["protocol"] != protocol_ref):
            raise ContractError("Consumer protocol/context differs from the authoritative campaign")
        self.consumer_id = identity("auto_vlsi.independent_consumer.v1", {
            "consumer": sha256(__file__), "commit": sha256(Path(__file__).parent/"commit.py"),
            "protocol_sha256": self.meta["protocol_sha256"]})
        self.committer = DeadlineCommitter(store, independent_consumer_id=self.consumer_id)

    def _frozen(self):
        check_ref(self.root, self.protocol_ref)
        check_ref(self.root, self.context_ref)
        unique_refs(self.protocol["implementation_files"])
        platform_refs(self.protocol["platform"])
        profile = self.protocol["proof_profile"]
        if (file_ref(profile["tool"]["executable"]) != profile["tool"]["file"] or
                profile["template"] != file_ref(Path(proof.__file__).parent/"native/prove_template.do")):
            raise ContractError("Native proof executable/template changed")

    def _stage(self, stage_id, kind, key, inputs, argv=None, environment=None, cwd=None):
        from .runtime import group_members, same_process
        row = self.store.db.execute("SELECT * FROM stages WHERE stage_id=?", (stage_id,)).fetchone()
        if row is None or row["kind"] != kind or row["input_key"] != key:
            raise ContractError("Native evidence has no matching prior durable stage intent")
        directory = owned_path(self.root, "stages/"+stage_id)
        self.paths.add(directory)
        spec, receipt = read_json(directory/"specification.json"), read_json(directory/"receipt.json")
        start, child = read_json(directory/"started.json"), read_json(directory/"child.json")
        if spec != json.loads(row["specification"]) or spec.get("synthetic_fixture") is True:
            raise ContractError("Native stage specification changed or is only a fixture")
        if any(receipt[k] != spec[k] for k in ("campaign_id", "trial_id", "stage_id", "kind", "input_key")):
            raise ContractError("Stage result belongs to another invocation")
        if spec["campaign_id"] != self.meta["campaign_id"] or receipt["specification"] != file_ref(directory/"specification.json"):
            raise ContractError("Stage belongs to another campaign or specification")
        if receipt["supervisor"] != start["supervisor"] or receipt["leader"] != child["leader"] or receipt["remaining_owned"]:
            raise ContractError("Native stage ownership closure is incomplete")
        if same_process(receipt["supervisor"]) or group_members(child["leader"]["pgid"]):
            raise ContractError("Native evidence is still executing")
        if (receipt["inputs_before"] != receipt["inputs_after"] or receipt["inputs_before"] != spec["inputs"] or
                any(ref not in receipt["inputs_before"] for ref in inputs)):
            raise ContractError("Native input provenance is missing or changed")
        unique_refs(receipt["inputs_before"])
        if argv is not None and spec["argv"] != argv:
            raise ContractError("Actual native invocation differs from independent derivation")
        if cwd is not None and spec["cwd"] != cwd:
            raise ContractError("Native stage used an unexpected fresh output directory")
        if environment is not None and any(spec["environment"].get(k) != v for k, v in environment.items()):
            raise ContractError("Actual native environment differs from the frozen contract")
        profile = self.protocol["resource_profile"]
        if spec["resource_profile_sha256"] != identity("auto_vlsi.resource_profile.v1", profile):
            raise ContractError("Native stage resource profile changed")
        verify_admission(spec["admission"], spec, profile)
        verify_admission(receipt["launch_admission"], spec, profile)
        if (receipt["confinement"]["cpu_ids"] != spec["cpu_ids"] or not receipt["confinement"]["no_new_privileges"] or
                receipt["confinement"]["cleanup"] != "unreaped_direct_child_session_anchor_v1" or receipt["observed_nice"] < 10 or
                not self.store.clock.anchor["started_utc"] <= receipt["started_utc"] <= receipt["ended_utc"] or
                spec["deadline_utc"] != self.store.clock.anchor["deadline_utc"]):
            raise ContractError("Native resource, ownership or original clock contract differs")
        if receipt["stdout"] != file_ref(directory/"stdout.log"):
            raise ContractError("Raw native stage stdout changed")
        self.paths.add(directory)
        self.stage_receipts[stage_id] = receipt
        return receipt

    def _designs(self, request):
        original_root = owned_path(self.root, self.context["original_root"])
        original = read_json(check_ref(self.root, self.context["original_inventory"]))
        spec = DesignSpec(**self.protocol["design_spec"])
        if ElaboratedDesign(original_root, spec).inventory() != original:
            raise ContractError("Frozen original raw sources/elaboration changed")
        declared = self.protocol["original_sources"]
        if original["source_manifest"] != declared:
            raise ContractError("Snapshot differs from the pinned original source bundle")
        cat = self.protocol["catalog"]
        catalog = read_json(cat["manifest"]["path"])
        if file_ref(cat["manifest"]["path"]) != cat["manifest"] or catalog["sha256"] != cat["sha256"]:
            raise ContractError("Frozen generic catalog changed")
        candidate_root = owned_path(self.root, request["candidate_root"])
        candidate = read_json(candidate_root/"candidate.json")
        plan = plan_materialization(original_root, spec, original, cat["root"], catalog, request["forward_id"], request["inverse_id"])
        for path, raw in plan["contents"].items():
            if owned_path(candidate_root, path).read_bytes() != raw:
                raise ContractError("Candidate bytes exceed the exact permitted catalog materialization")
        observed = ElaboratedDesign(candidate_root, plan["design_spec"]).inventory()
        if (candidate["source_manifest"] != observed["source_manifest"] or candidate["elaboration_key"] != observed["elaboration_key"] or
                canonical(candidate["design_spec"]) != canonical(plan["design_spec"].record()) or candidate["bindings"] != plan["bindings"] or
                candidate["structure_hash"] != plan["structure_hash"] or candidate["catalog_sha256"] != catalog["sha256"] or
                candidate["original_source_sha256"] != original["source_manifest"]["sha256"] or
                candidate["forward_id"] != request["forward_id"] or candidate["inverse_id"] != request["inverse_id"]):
            raise ContractError("Candidate manifest/elaboration does not describe the independently derived RTL")
        self.paths.update((original_root, candidate_root))
        return spec, original_root, original, candidate_root, candidate, catalog

    def _proof(self, kind, directory, stage_id, *, spec, original_root, original, candidate_root, candidate, libraries, netlist=None):
        c1 = kind == "C1"
        binding_path = directory/"binding.json"
        binding = proof.validate_native_binding(binding_path, campaign_id=self.meta["campaign_id"], kind=kind,
            spec=spec if c1 else DesignSpec(**candidate["design_spec"]),
            golden_root=original_root if c1 else candidate_root,
            golden_sources=spec.sources if c1 else candidate["design_spec"]["sources"],
            revised_root=candidate_root if c1 else netlist.parent,
            revised_sources=candidate["design_spec"]["sources"] if c1 else [netlist.name],
            candidate_elaboration=candidate["elaboration_key"], original_elaboration=original["elaboration_key"],
            original_inventory=original, libraries=libraries, contract=self.protocol["equivalence_contract"], profile=self.protocol["proof_profile"])
        inputs = binding["golden_sources"]+binding["revised_sources"]+binding["models"]+[binding["script"], binding["template"]]
        stage = self._stage(stage_id, kind, binding["cache_key"], inputs, argv=binding["argv"])
        result = proof.consume_native_proof(binding_path, stage, (stage.get("stdout") or {}).get("path"), campaign_id=self.meta["campaign_id"])
        self.paths.add(directory)
        write_json(self.consumption/(kind.lower()+".json"), result)
        return result

    def _validate(self, request, record):
        # Retain rejected/truncated evidence as well as successful inputs.
        for name in ("candidate_root", "c0_directory", "genus_directory", "c2_directory"):
            self.paths.add(owned_path(self.root, request[name]))
        self.paths.add(owned_path(self.root, self.context["original_root"]))
        self.paths.add(check_ref(self.root, self.context["original_inventory"]))
        self._frozen()
        spec, original_root, original, candidate_root, candidate, catalog = self._designs(request)
        record["candidate_rtl_id"] = candidate["source_manifest"]["sha256"]
        record["original_rtl_id"] = original["source_manifest"]["sha256"]
        record["identity"].update(original_sources_sha256=record["original_rtl_id"], candidate_sources_sha256=record["candidate_rtl_id"])
        c0_directory = owned_path(self.root, request["c0_directory"])
        c0_binding = validate_c0_binding(c0_directory/"binding.json", campaign_root=self.root,
            protocol_ref=self.protocol_ref, context_ref=self.context_ref, candidate_root=candidate_root, candidate=candidate)
        c0_root = Path(c0_binding["output_directory"])
        compiler = Icarus(**self.protocol["icarus"])
        c0 = emitted_check.consume_target_c0(c0_root/"receipt.json", campaign_id=self.meta["campaign_id"],
            original_root=original_root, original_spec=spec, original_inventory=original,
            candidate_root=candidate_root, candidate=candidate, catalog=catalog, compiler=compiler,
            started_utc=self.store.clock.anchor["started_utc"], deadline_utc=self.store.clock.anchor["deadline_utc"])
        c0_stage = self._stage(request["c0_stage_id"], "C0", c0_binding["input_key"], c0_binding["inputs"],
            argv=c0_binding["argv"], cwd=c0_binding["cwd"])
        if c0_stage["state"] != "SUCCEEDED" or c0_stage["exit_code"] != 0:
            raise ContractError("Actual-target C0 native helper stage did not complete")
        self.paths.add(c0_directory)
        record["c0"] = c0
        p = self.protocol["platform"]
        resolved = self.technology.resolve([r["path"] for r in p["libraries"]], [r["path"] for r in p["lefs"]], self.protocol["technology_interpretation"])
        if [file_ref(f) for f in resolved["libraries"]] != self.protocol["proof_profile"]["models"]:
            raise ContractError("C1/C2 functional models differ from the selected source technology")
        key = proof.semantic_proof_key("C1", original["elaboration_key"], candidate["elaboration_key"],
            self.protocol["equivalence_contract"], self.protocol["proof_profile"])
        cached = self.store.db.execute("SELECT * FROM proofs WHERE proof_key=?", (key,)).fetchone()
        if cached is None or request["trial_id"] not in json.loads(cached["waiters"]) or not cached["certificate"]:
            raise ContractError("C1 lacks its same-campaign single-flight cost/provenance record")
        certificate_ref = json.loads(cached["certificate"])
        certificate = read_json(check_ref(self.root, certificate_ref))
        producer = cached["producer_stage_id"]
        self.paths.add(check_ref(self.root, certificate_ref))
        if original["source_manifest"] == candidate["source_manifest"] and original["elaboration_key"] == candidate["elaboration_key"]:
            if (certificate["campaign_id"] != self.meta["campaign_id"] or certificate["kind"] != "C1" or
                    certificate["cache_key"] != key or certificate["status"] != "PASS_IDENTITY" or certificate["solver_invoked"] is not False or
                    certificate["original_elaboration"] != original["elaboration_key"] or certificate["candidate_elaboration"] != candidate["elaboration_key"] or
                    certificate["original_source_sha256"] != original["source_manifest"]["sha256"] or
                    certificate["candidate_source_sha256"] != candidate["source_manifest"]["sha256"] or
                    certificate["contract_sha256"] != identity("auto_vlsi.equivalence_contract.v1", self.protocol["equivalence_contract"]) or
                    certificate["profile_sha256"] != identity("auto_vlsi.proof_profile.v1", self.protocol["proof_profile"])):
                raise ContractError("C1 identity certificate is incomplete or stale")
            c1 = dict(certificate, coverage_complete=True)
        else:
            binding_path = Path(certificate["binding"]["path"])
            check_ref(self.root, file_ref(binding_path, logical_path=binding_path.relative_to(self.root).as_posix()))
            if file_ref(binding_path) != certificate["binding"]:
                raise ContractError("Cached C1 binding bytes changed")
            c1 = self._proof("C1", binding_path.parent, producer, spec=spec, original_root=original_root, original=original,
                candidate_root=candidate_root, candidate=candidate, libraries=resolved["libraries"])
        record["proofs"]["c1"] = {"status": c1["status"], "coverage_complete": c1["coverage_complete"], "cache_key": key,
            "certificate_refs": [certificate_ref["path"]], "producer_stage_id": producer,
            "reused": json.loads(cached["waiters"])[0] != request["trial_id"], "backend": "source_and_elaboration_identity" if c1["status"] == "PASS_IDENTITY" else "native_full_top"}
        if c1["status"] not in ("PASS_IDENTITY", "PASS_PROVEN"):
            raise ContractError("Complete C1 did not close: " + c1["status"])
        directory = owned_path(self.root, request["genus_directory"])
        binding = validate_synthesis_binding(directory/"binding.json", campaign_id=self.meta["campaign_id"], candidate_root=candidate_root,
            candidate=candidate, recipe=request["recipe"], protocol=self.protocol)
        stage = self._stage(request["genus_stage_id"], "GENUS", binding["input_key"], binding["inputs"],
            argv=binding["argv"], environment=binding["environment"], cwd=binding["cwd"])
        if stage["state"] != "SUCCEEDED" or stage["exit_code"] != 0 or stage["trial_id"] != request["trial_id"]:
            raise ContractError("Fresh native synthesis did not complete successfully")
        self.paths.add(directory)
        netlist = Path(binding["actual_netlist_path"])
        record["identity"]["netlist_sha256"] = sha256(netlist)
        expected = dict(binding["expected_identity"], artifact_sha256=sha256(netlist))
        measured, policy = consume_native_measurement(binding["output_directory"], expected, resolved)
        if measured["tool_build"] != self.protocol["genus_profile"]["tool"]["build"] or measured["native_evidence"]["scalars"].get("max_cpus_per_server") != "2":
            raise ContractError("Genus build or actual two-core readback changed")
        if policy["dont_use_cells"] != self.protocol["cell_policy"]["dont_use_cells"]:
            raise ContractError("The frozen selected-cell policy changed")
        write_json(self.consumption/"measurement.json", {"measurement": measured, "cell_policy": policy, "technology_key": resolved["key"]})
        record["measurement"] = {"valid": True, "area": measured["mapped_standard_cell_area"], "area_decimal": measured["area_decimal"],
            "area_unit": measured["area_unit"], "setup_wns_ps": measured["worst_setup_slack_s"]*1e12,
            "setup_tns_ps": measured["setup_tns_s"]*1e12, "timing_coverage_valid": measured["coverage_complete"],
            "hard_constraints_pass": measured["ppa_feasible"], "validation_reasons": [],
            "electrical_violations": {n: measured[n] for n in ("max_transition_violations", "max_capacitance_violations", "fanout_violations")}}
        c2_dir = owned_path(self.root, request["c2_directory"])
        c2 = self._proof("C2", c2_dir, request["c2_stage_id"], spec=spec, original_root=original_root, original=original,
            candidate_root=candidate_root, candidate=candidate, libraries=resolved["libraries"], netlist=netlist)
        record["proofs"]["c2"] = {"status": c2["status"], "coverage_complete": c2["coverage_complete"], "cache_key": c2["cache_key"],
            "certificate_refs": [(self.consumption/"c2.json").relative_to(self.root).as_posix() if self.consumption.is_relative_to(self.root)
                                 else str(self.consumption/"c2.json")],
            "producer_stage_id": request["c2_stage_id"], "reused": False, "backend": "native_full_top"}
        if "comparison" in self.protocol:
            record["proofs"]["c2"].update(diagnostic=c2["diagnostic"], attempt=c2["attempt"])
        if c2["actual_netlist"] != file_ref(netlist) or c2["candidate_elaboration"] != candidate["elaboration_key"]:
            raise ContractError("C2 does not compose with the exact C1-covered candidate and actual Genus netlist")
        if self.stage_receipts[request["c2_stage_id"]]["trial_id"] != request["trial_id"]:
            raise ContractError("Fresh synthesis lacks its own fresh C2 stage")
        self._frozen()
        for ref in candidate["source_manifest"]["files"]:
            check_ref(candidate_root, ref)

    def validate_and_commit(self, trial_id):
        cpu_started = resource.getrusage(resource.RUSAGE_SELF)
        row = self.store.db.execute("SELECT * FROM trials WHERE trial_id=?", (trial_id,)).fetchone()
        if row is None:
            raise ContractError("Trial was never registered by the controller")
        if row["acceptance"]:
            return self.committer.reconcile(trial_id)
        request = json.loads(row["specification"])
        if request["trial_id"] != trial_id or request["schema_version"] != "auto_vlsi.trial_request.v1":
            raise ContractError("Malformed authoritative trial request")
        Recipe(**request["recipe"])
        parent = owned_path(self.root, "consumption/"+trial_id)
        parent.mkdir(parents=True, exist_ok=True)
        self.consumption = parent/f"{len(list(parent.iterdir()))+1:04d}"
        self.consumption.mkdir()
        self.paths, self.stage_receipts = {self.consumption, check_ref(self.root, self.protocol_ref), check_ref(self.root, self.context_ref)}, {}
        self.store.append_event("CONSUMER_STARTED", {"trial_id": trial_id, "consumer_id": self.consumer_id,
            "attempt": self.consumption.relative_to(self.root).as_posix()})
        record = {"schema_version": "auto_vlsi.trial_record.v1", "campaign_id": self.meta["campaign_id"],
            "trial_id": trial_id, "action_id": row["action_id"], "original_rtl_id": self.protocol["original_sources"]["sha256"],
            "candidate_rtl_id": None, "recipe": request["recipe"], "proofs": {"c1": empty_proof(), "c2": empty_proof()},
            "identity": {"protocol_sha256": self.meta["protocol_sha256"], "original_sources_sha256": None,
                "candidate_sources_sha256": None, "netlist_sha256": None,
                "platform_sha256": identity("auto_vlsi.platform.v1", self.protocol["platform"]),
                "resource_profile_sha256": identity("auto_vlsi.resource_profile.v1", self.protocol["resource_profile"])},
            "measurement": empty_measurement(), "stage_attempts": [], "validation_reasons": []}
        semantic_started = time.monotonic()
        try:
            self._validate(request, record)
            record["semantic_validation_complete"] = True
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            record["semantic_validation_complete"] = False
            record["validation_reasons"].append(type(exc).__name__+": "+str(exc))
            # A valid measurement can survive a later C2 failure for diagnosis,
            # but incomplete proof never becomes a trainable quality label.
            if not record["measurement"]["valid"]:
                record["measurement"]["validation_reasons"] = record["validation_reasons"][:]
        semantic_wall_s = time.monotonic()-semantic_started
        self.store.append_event('INDEPENDENT_SEMANTIC_VALIDATION_COMPLETE',{'trial_id':trial_id,'wall_s':semantic_wall_s,
            'complete':record['semantic_validation_complete']})
        origin = self.store.clock.anchor["started_utc"]
        # Failed native attempts are cost observations too. They need not be
        # valid measurements, and cannot disappear merely because an earlier
        # semantic check stopped quality consumption before reaching them.
        for row in self.store.db.execute("SELECT * FROM stages WHERE trial_id=?", (trial_id,)):
            if row["stage_id"] in self.stage_receipts:
                continue
            directory = owned_path(self.root, "stages/"+row["stage_id"])
            self.paths.add(directory)
            if (directory/"receipt.json").is_file():
                spec = json.loads(row["specification"])
                try:
                    self._stage(row["stage_id"], row["kind"], row["input_key"], spec["inputs"], argv=spec["argv"])
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    record["validation_reasons"].append("Unresolved stage cost provenance: "+str(exc))
        for stage_id, r in self.stage_receipts.items():
            state = r["state"] if r["state"] in ("SUCCEEDED", "FAILED", "TIMEOUT", "CANCELLED", "OWNERSHIP_PENDING") else "FAILED"
            record["stage_attempts"].append({"stage_id": stage_id, "kind": r["kind"], "state": state,
                "input_key": r["input_key"], "started_elapsed_s": max(0, r["started_utc"]-origin),
                "ended_elapsed_s": max(0, r["ended_utc"]-origin), "artifact_refs": ["stages/"+stage_id+"/receipt.json"],
                "timeout_censored": r["timeout_censored"], "service_wall_s": r["service_wall_s"], "cpu_seconds": r["cpu_seconds"]})
        own = [r for r in self.stage_receipts.values() if r["trial_id"] == trial_id]
        shared = [sid for sid, r in self.stage_receipts.items() if r["trial_id"] != trial_id]
        record["cost"] = {"elapsed_at_record_s": self.store.clock.elapsed(),
            "accounted_stage_ids": [r["stage_id"] for r in own], "shared_cost_references": shared,
            "reserved_core_seconds": sum(r["reserved_core_seconds"] for r in own),
            "cpu_seconds": sum(r["cpu_seconds"] for r in own), "cpu_scope": "sum_of_unique_owned_native_stage_receipts"}
        cpu_now = resource.getrusage(resource.RUSAGE_SELF)
        record["cost"]["independent_validation_cpu_seconds"] = cpu_now.ru_utime+cpu_now.ru_stime-cpu_started.ru_utime-cpu_started.ru_stime
        record["cost"]["helper_cost_scope"] = "validation_subset_of_campaign_controller_CPU_segment; do_not_add_twice"
        record["cost"]["independent_semantic_validation_wall_s"] = semantic_wall_s
        record["acceptance"] = {"disposition": "NOT_CONSUMED", "eligible_for_incumbent": False,
            "independent_consumer_id": self.consumer_id, "accepted_elapsed_s": None, "evidence_durable": False, "reasons": []}
        write_json(self.consumption/"record_before_acceptance.json", record)
        refs = owned_refs(self.root, self.paths)
        record["artifacts"] = [dict(r, role="retained_trial_evidence") for r in refs]
        commit_started = time.monotonic()
        try:
            result = self.committer.commit(trial_id, record, refs)
        finally:
            self.store.append_event('DURABLE_ACCEPTANCE_COST',{'trial_id':trial_id,'wall_s':time.monotonic()-commit_started,
                'scope':'raw evidence fsync, validation persistence, authoritative commit and immutable observation'})
        return dict(result, record=record)
