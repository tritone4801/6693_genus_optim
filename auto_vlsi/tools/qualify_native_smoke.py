"""Serial native capability probe, outside and ineligible for formal history.

Its declared memory/time stop budgets are controlled qualification limits.
They are not calibrated AES performance predictions or a native entry PASS.
"""
from __future__ import annotations
import argparse
import getpass
import json
import os
from pathlib import Path
import resource
import socket
import sys
import time
from auto_vlsi.common import ContractError, canonical, file_ref, identity, read_json, sha256, write_json
from auto_vlsi.contracts import AES_SOURCES, DesignSpec, G0
from auto_vlsi.native import platform_refs, prepare_synthesis
from auto_vlsi.proof import prepare_native_proof, consume_native_proof
from auto_vlsi.resources import GIB, HostRegistry, LegacyHostLease, ResourceAdmission, lock_identity
from auto_vlsi.runtime import NativeStageRunner, group_members, process_identity, same_process
from auto_vlsi.state import BoundedExecutionClock, StateStore
from auto_vlsi.technology_store import TechnologyStore, consume_native_measurement


def prior_terminal(actor):
    if same_process(actor["owner_process"]):
        return False
    root = Path(actor["campaign_root"])
    for path in (root/"stages").glob("*/specification.json"):
        stage = path.parent
        if not (stage/"started.json").is_file() or not (stage/"receipt.json").is_file():
            return False
        if same_process(read_json(stage/"started.json")["supervisor"]):
            return False
        receipt = read_json(stage/"receipt.json")
        if receipt["remaining_owned"] or receipt["specification"] != file_ref(path):
            return False
        if (stage/"child.json").is_file() and group_members(read_json(stage/"child.json")["leader"]["pgid"]):
            return False
    return True


def platform(checkout):
    tech = Path("/courses/ee6693/tech/asap7/asap7sc7p5t_28")
    libs = [tech/"LIB/NLDM"/n for n in (
        "asap7sc7p5t_AO_LVT_TT_nldm_211120.lib.gz", "asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib.gz",
        "asap7sc7p5t_OA_LVT_TT_nldm_211120.lib.gz", "asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib.gz",
        "asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib.gz")]
    lefs = [tech/"techlef_misc/asap7_tech_4x_201209.lef"]+[tech/"LEF/scaled"/n for n in (
        "asap7sc7p5t_28_L_4x_220121a.lef", "asap7sc7p5t_28_R_4x_220121a.lef", "asap7sc7p5t_28_SL_4x_220121a.lef")]
    model = Path("/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R7/model_candidate")
    value = {"libraries": [file_ref(p) for p in libs], "lefs": [file_ref(p) for p in lefs],
        "qrc": file_ref(tech/"qrc/qrcTechFile_typ03_scaled4xV06"),
        "model_loader": file_ref(model/"loader.tcl"), "layer_map": file_ref(model/"asap7_identity_none.ccl")}
    platform_refs(value)
    return value


def run(root, inherited_lock_fd):
    checkout = Path(__file__).parents[2].resolve()
    root = Path(root).resolve()
    os.sched_setaffinity(0, {0, 1, 2, 3})
    os.nice(10)
    clock = BoundedExecutionClock.start_bounded(10800)
    context_id = "auto_vlsi_native_smoke_"+checkout.name
    lock_path = "/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock"
    lease = LegacyHostLease(lock_identity(lock_path))
    lease.fd = inherited_lock_fd
    lease.check()
    amendment = {"version": "user_actual_resources_20261104_v1", "report_actual_resources": True,
        "authority": "User permits validation with resources adapted to actual availability and requires observed resources in the report.",
        "original_system_reserve_gib": 16, "effective_validation_system_reserve_gib": 6,
        "parallelism": "serial fallback explicitly authorized"}
    request = {"scope": "CONTROLLED_QUALIFICATION_ONLY", "main_campaign_permission": False,
        "bounds_are_calibrated_predictions": False, "stage_time_stop_budget_s": 2400,
        "stage_memory_stop_budget_bytes": 8*GIB, "helper_memory_stop_budget_bytes": GIB,
        "execution_budget_s": 10800, "user_resource_amendment": amendment,
        "explanation": "First capability probes use declared stop budgets with live monitoring; observed costs will inform later qualified profiles."}
    write_json(checkout/"qualification_request.json", request)
    st = checkout.stat()
    stages = {kind: {"memory_bound_bytes": 8*GIB, "cap_s": 2400,
        "qualification_evidence": file_ref(checkout/"qualification_request.json"),
        "bound_kind": "controlled_stop_budget_not_a_calibrated_prediction", "incremental_peak_bytes": GIB,
        "incremental_peak_inodes": 1000, "license_features": features}
        for kind, features in (("C1", ["Conformal_Ultra", "Conformal_Asic"]), ("C2", ["Conformal_Ultra", "Conformal_Asic"]),
                              ("GENUS", ["Genus_Synthesis"]))}
    stages["PREPARE"] = dict(stages["C1"], memory_bound_bytes=128*1024**2, cap_s=20, license_features=[])
    profile = {"schema_version": "auto_vlsi.resource_profile.v1", "execution_context": "QUALIFICATION",
        "profile_state": "CONTROLLED_QUALIFICATION", "host": socket.getfqdn(), "user": getpass.getuser(), "uid": os.getuid(),
        "cpu_pool": [0, 1, 2, 3], "lane_masks": [[0, 1]], "serial_fallback_authorized": True,
        "memory_soft_bytes": 12*GIB, "system_reserve_bytes": 6*GIB, "helper_memory_bound_bytes": GIB,
        "user_resource_amendment": amendment, "writable_root": str(checkout),
        "writable_root_identity": {"path": str(checkout), "dev": st.st_dev, "ino": st.st_ino, "uid": st.st_uid},
        "shared_lock": lease.binding, "stage_profiles": stages, "qualified_license_capacities": {
            "Genus_Synthesis": 1, "Conformal_Ultra": 1, "Conformal_Asic": 1},
        "license_capacity_scope": "controlled_single_checkout_limit_not_qualified_concurrent_seat_count",
        "unknown_license_policy": "bounded_single_checkout_probe", "lmutil": "/tools/cadence/IC23.10.000/bin/lmutil",
        "observation_max_age_s": 60, "observation_interval_s": .25, "cleanup_allowance_s": 15}
    write_json(checkout/"resource_profile.json", profile)
    inputs_dir = checkout/"qualification_inputs"
    original = read_json(inputs_dir/"original_inventory.json")
    candidate = read_json(inputs_dir/"canright/candidate.json")
    spec = DesignSpec("aes", AES_SOURCES)
    tech = platform(checkout)
    tool_genus = {"executable": "/tools/cadence/GENUS/21.16/bin/genus", "build": "21.16-s062_1"}
    tool_lec = {"executable": "/tools/cadence/CONFRML/21.20/bin/lec", "build": "21.20-s200"}
    for tool in (tool_genus, tool_lec):
        tool["file"] = file_ref(tool["executable"])
    implementation = [file_ref(p) for p in sorted((checkout/"auto_vlsi").glob("*.py"))]
    implementation += [file_ref(p) for p in sorted((checkout/"auto_vlsi/native").iterdir()) if p.is_file()]
    implementation += [file_ref(p) for p in sorted((checkout/"auto_vlsi/tools").glob("*.py"))]
    implementation += [file_ref(p) for p in sorted((checkout/"R9/native/scientific").glob("*.py"))]
    protocol = {"schema_version": "auto_vlsi.native_smoke_protocol.v1", "configuration_state": "CONTROLLED_QUALIFICATION",
        "qualification_probe_recipes": ["MHH"], "design_spec": spec.record(), "platform": tech,
        "timing": {"period_s": 1e-9, "output_load_F": 2.5727120000000004e-15}, "resource_profile": profile,
        "genus_profile": {"producer": file_ref(checkout/"auto_vlsi/native/synthesize.tcl"), "tool": tool_genus},
        "implementation_files": implementation, "scope": "native capability probe, not complete entry qualification or formal search"}
    write_json(checkout/"smoke_protocol.json", protocol)
    registry = HostRegistry(checkout.parent/"AUTO_VLSI_HOST_REGISTRY_20261104.json", lease, project_id="AUTO_VLSI_20261104")
    with StateStore(root, create=True, campaign_id=context_id, protocol_sha256=identity("auto_vlsi.native_smoke_protocol.v1", protocol),
                    clock=clock, context_kind="QUALIFICATION") as store:
        actor = registry.claim(context_id=context_id, context_kind="QUALIFICATION", campaign_root=root,
            clock_anchor=clock.checkpoint(), protocol_sha256=store.metadata()["protocol_sha256"], prior_terminal=prior_terminal)
        authority = {"schema_version": "auto_vlsi.execution_authority.v1", "campaign_id": context_id, "context_kind": "QUALIFICATION",
            "resource_profile_sha256": identity("auto_vlsi.resource_profile.v1", profile), "registry_actor": actor,
            "scope": "CONTROLLED_QUALIFICATION_ONLY", "main_campaign_permission": False, "bounds_are_calibrated_predictions": False,
            "qualification_purpose": "RHEL ownership/confinement, actual AES C1, MHH, and fresh C2 capability probes",
            "execution_budget_s": clock.BUDGET, "implementation_files": implementation,
            "tools": [file_ref(sys.executable), tool_genus["file"], tool_lec["file"]],
            "allowed_python_modules": ["auto_vlsi.tools.native_guard_fixture"], "user_resource_amendment": amendment}
        write_json(root/"execution_authority.json", authority)
        admission = ResourceAdmission(profile, clock, lease)
        runner = NativeStageRunner(root, store, admission=admission, registry=registry,
            execution_authority=file_ref(root/"execution_authority.json"))
        report = {"schema_version": "auto_vlsi.native_smoke_result.v1", "campaign_id": context_id,
            "scope": protocol["scope"], "main_campaign_started": False, "resource_profile": profile, "stages": [],
            "native_eda_attempts": 0, "native_entry_ready": False, "status": "RUNNING", "started_utc": clock.anchor["started_utc"]}
        def publish(state, **fields):
            report.update(fields, current_state=state, elapsed_s=clock.elapsed())
            write_json(root/"status.json", report, replace=(root/"status.json").exists())
            print(json.dumps({"state": state, "elapsed_s": report["elapsed_s"], **fields}), flush=True)
        def execute(stage_id, kind, key, argv, refs, *, cwd=checkout, environment=None, required=None):
            stage_spec = {"schema_version": "auto_vlsi.stage_spec.v1", "campaign_id": context_id, "trial_id": stage_id,
                "stage_id": stage_id, "kind": kind, "input_key": key, "argv": argv, "inputs": refs,
                "cwd": str(cwd), "environment": environment or {}, "lane": 0,
                "required_path_s": required or stages[kind]["cap_s"]+profile["cleanup_allowance_s"]+10}
            while True:
                observed = runner.launch(stage_spec)
                if observed["state"] != "ADMISSION_WAIT":
                    break
                publish("ADMISSION_WAIT", pending_stage=stage_id, admission_reasons=observed["admission"]["reasons"])
                if clock.remaining() < stage_spec["required_path_s"]:
                    raise ContractError("Controlled qualification path no longer fits its original envelope")
                time.sleep(min(30, clock.remaining()))
            if kind in ("C1", "C2", "GENUS"):
                report["native_eda_attempts"] += 1
            publish("STAGE_RUNNING", pending_stage=stage_id)
            next_status = time.monotonic()+30
            while observed["state"] in ("RUNNING", "OWNERSHIP_PENDING"):
                time.sleep(.5)
                observed = runner.reconcile(stage_id)
                helper_current = next(int(x.split()[1])*1024 for x in Path("/proc/self/status").read_text().splitlines() if x.startswith("VmRSS:"))
                if helper_current > profile["helper_memory_bound_bytes"] and observed["state"] == "RUNNING":
                    runner.cancel(stage_id, "CONTROLLER_HELPER_MEMORY_STOP_BUDGET_EXCEEDED")
                if time.monotonic() >= next_status:
                    publish("STAGE_RUNNING", pending_stage=stage_id)
                    next_status = time.monotonic()+30
                if clock.remaining() <= 0 and observed["state"] == "RUNNING":
                    runner.cancel(stage_id, "DECLARED_QUALIFICATION_ENVELOPE_EXPIRED")
                if observed["state"] == "OWNERSHIP_PENDING" and clock.remaining() <= 0:
                    raise ContractError("Qualification ownership remains unresolved after its original deadline")
            receipt = observed["receipt"]
            store.stage_update(stage_id, observed["state"], receipt=observed["receipt_ref"])
            report["stages"].append({"stage_id": stage_id, "kind": kind, "state": observed["state"], "receipt": observed["receipt_ref"],
                "service_wall_s": receipt["service_wall_s"], "cpu_seconds": receipt["cpu_seconds"],
                "sampled_rss_sum_peak_bytes": receipt["memory_peak_sampled_rss_sum_bytes"]})
            publish("STAGE_TERMINAL", completed_stage=stage_id, terminal_state=observed["state"])
            return receipt
        try:
            guard = execute("guard", "PREPARE", identity("auto_vlsi.guard.v1", implementation),
                [sys.executable, "-m", "auto_vlsi.tools.native_guard_fixture"], implementation)
            if guard["state"] != "SUCCEEDED" or guard["remaining_owned"]:
                raise ContractError("Actual RHEL confinement/owned cleanup did not qualify")
            facts = json.loads(Path(guard["stdout"]["path"]).read_text())
            if facts["widened"] or facts["escaped"] or facts["before"] != [0, 1] or facts["after"] != [0, 1]:
                raise ContractError("Actual RHEL guard readbacks differ")
            report["runtime_guard"] = "PASS_ON_ACTUAL_HOST"
            technology = TechnologyStore(checkout/"technology_store")
            decode_started = time.monotonic()
            resolved = technology.resolve([r["path"] for r in tech["libraries"]], [r["path"] for r in tech["lefs"]],
                {"profile": "ASAP7_LVT_TT_exact_library_area_and_scaled_LEF_v1"})
            report["technology_interpretation_wall_s"] = time.monotonic()-decode_started
            proof_profile = {"tool": tool_lec, "template": file_ref(checkout/"auto_vlsi/native/prove_template.do"),
                "models": [file_ref(p) for p in resolved["libraries"]], "compare_threads": "1,2",
                "x_handling": {"C1": {"golden": "E", "revised": "E"}, "C2": {"golden": "DC", "revised": "E"}},
                "flatten_model": {"dff_to_dlat_feedback": False, "dff_to_dlat_zero": False},
                "x_handling_scope": "C1 couples original existing undefined source choices as pseudo inputs; C2 retains standard RTL-defined-space refinement with revised-X error checking",
                "x_handling_reference": "/tools/cadence/CONFRML/21.20/doc/Conformal_Ref/LEC_Ref_commands.html: SET X CONVERSION",
                "assumptions": [], "scope": "unrestricted_full_top_sequential", "qualification_only": True}
            contract = {"schema_version": "auto_vlsi.aes_equivalence_contract.v1", "ports": original["ports"],
                "clock": "clk", "reset": "reset_n", "reset_kind": "asynchronous_active_low", "all_outputs_every_cycle": True,
                "initial_state": "native_sequential_correspondence_no_forced_state", "added_assumptions": [],
                "original_undefined_behavior": "Original array-index/default X space remains undefined; no new invalid-cycle output exception or input/reset constraint is added",
                "key_lengths": [128, 256], "directions": ["encrypt", "decrypt"], "cycle_alignment": "original_exact",
                "control_sequences": "original_all_unconstrained_inputs", "key_expansion": "complete_original"}
            def prove(label, kind, golden_root, golden_sources, revised_root, revised_sources, candidate_key):
                binding = prepare_native_proof(root/"jobs"/label, campaign_id=context_id, kind=kind,
                    spec=spec, golden_root=golden_root, golden_sources=golden_sources, revised_root=revised_root,
                    revised_sources=revised_sources, candidate_elaboration=candidate_key, original_elaboration=original["elaboration_key"],
                    original_inventory=original, libraries=resolved["libraries"], contract=contract, profile=proof_profile)
                refs = binding["golden_sources"]+binding["revised_sources"]+binding["models"]+[binding["script"], binding["template"], file_ref(root/"jobs"/label/"binding.json")]
                receipt = execute(label, kind, binding["cache_key"], binding["argv"], refs)
                result = consume_native_proof(root/"jobs"/label/"binding.json", receipt, receipt["stdout"]["path"], campaign_id=context_id)
                write_json(root/"jobs"/label/"independent_proof.json", result)
                report[label] = {"status": result["status"], "coverage_complete": result["coverage_complete"], "reasons": result["reasons"]}
                publish("PROOF_CONSUMED", proof_stage=label, proof_status=result["status"])
                return result
            clone = prove("c1_original_clone", "C1", inputs_dir/"original", AES_SOURCES,
                inputs_dir/"clone", AES_SOURCES, original["elaboration_key"])
            if clone["status"] != "PASS_PROVEN":
                raise ContractError("Actual original-clone native proof did not close")
            forward = prove("c1_canright", "C1", inputs_dir/"original", AES_SOURCES,
                inputs_dir/"canright", candidate["design_spec"]["sources"], candidate["elaboration_key"])
            if forward["status"] != "PASS_PROVEN":
                raise ContractError("Actual Canright replacement native C1 did not close")
            r0 = read_json(inputs_dir/"r0_candidate.json")
            synthesis = prepare_synthesis(root/"jobs/g0_original", campaign_id=context_id, candidate_root=inputs_dir/"original",
                candidate=r0, recipe=G0, protocol=protocol)
            receipt = execute("g0_original", "GENUS", synthesis["input_key"], synthesis["argv"],
                synthesis["inputs"]+[file_ref(root/"jobs/g0_original/binding.json")], cwd=Path(synthesis["cwd"]),
                environment=synthesis["environment"], required=2*stages["GENUS"]["cap_s"]+300)
            if receipt["state"] != "SUCCEEDED":
                raise ContractError("Actual original AES MHH synthesis did not complete")
            actual = Path(synthesis["actual_netlist_path"])
            measured, cell_policy = consume_native_measurement(synthesis["output_directory"],
                dict(synthesis["expected_identity"], artifact_sha256=sha256(actual)), resolved)
            if measured["native_evidence"]["scalars"].get("max_cpus_per_server") != "2":
                raise ContractError("Actual Genus two-core getter did not retain 2")
            write_json(root/"jobs/g0_original/independent_measurement.json", {"measurement": measured, "cell_policy": cell_policy})
            report["g0_measurement"] = {"area_decimal": measured["area_decimal"], "setup_wns_ps": measured["worst_setup_slack_s"]*1e12,
                "hard_constraints_pass": measured["ppa_feasible"], "scope": "qualification-only, ineligible as the formal baseline"}
            mapped = prove("c2_original", "C2", inputs_dir/"original", AES_SOURCES, actual.parent, [actual.name], original["elaboration_key"])
            if mapped["status"] != "PASS_PROVEN":
                raise ContractError("Actual mapped original AES C2 did not close")
            report["status"] = "POSITIVE_SMOKE_PASS_NOT_COMPLETE_ENTRY_QUALIFICATION"
        except BaseException as exc:
            report["status"] = "PARTIAL_OR_FAILED"
            report["error"] = type(exc).__name__+": "+str(exc)
        finally:
            report["ended_utc"] = time.time()
            report["helper_peak_rusage_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
            report["helper_peak_scope"] = "controller_RUSAGE_SELF_high_water_RSS_not_whole_project_physical_peak"
            report["clock"] = clock.checkpoint()
            publish("TERMINAL")
            if not runner.active_resources():
                store.seal({"scope": report["scope"], "status": report["status"], "native_entry_ready": False})
            store.export_events(root/"events.jsonl")
            write_json(root/"result.json", report)
    lease.close()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--inherited-lock-fd", required=True, type=int)
    args = parser.parse_args()
    result = run(args.root, args.inherited_lock_fd)
    raise SystemExit(0 if result["status"].startswith("POSITIVE_SMOKE_PASS") else 1)
