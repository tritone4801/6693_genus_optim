"""Single-winner AES physical validation entry point."""

import argparse
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from xml.etree import ElementTree

from auto_vlsi.common import ContractError, check_ref, file_ref, identity, read_json, write_json
from .winner_input import LOCKED, PARENT, RECIPE_CODE, TRIAL, require, select

SOURCE_ROOT = Path(__file__).resolve().parents[1]
SOURCE_MANIFEST = "IMPLEMENTATION_SOURCES.json"
LOCK_NAME = "WINNER_INPUT_LOCK.json"


def create_lock(args):
    result = subprocess.run(["git", "-C", str(SOURCE_ROOT), "rev-parse", "HEAD"],
                            check=True, capture_output=True, text=True)
    revision = result.stdout.strip()
    dirty = subprocess.run(["git", "-C", str(SOURCE_ROOT), "status", "--porcelain", "--untracked-files=no"],
                           check=True, capture_output=True, text=True)
    require(not dirty.stdout.strip(), "Commit the physical implementation before locking this revision")
    lock = select(args.evidence, args.archive, revision)
    require(revision != lock["evidence_revision"], "Physical implementation and historical evidence revisions must be distinct")
    write_json(args.output, lock)
    return lock


def source_refs(lock):
    path = SOURCE_ROOT/SOURCE_MANIFEST
    manifest = read_json(path)
    require(manifest["revision"] == lock["implementation_revision"], "Native source export revision differs from the lock")
    refs = [file_ref(check_ref(SOURCE_ROOT, ref)) for ref in manifest["files"]]
    return [file_ref(path)] + refs


def guard_qualification(staged):
    path = staged/"NATIVE_GUARD_TESTS.xml"
    suites = list(ElementTree.parse(path).iter("testsuite"))
    require(suites and sum(int(row.get("tests", "0")) for row in suites) >= 3
            and all(int(row.get(key, "0")) == 0 for row in suites
                    for key in ("failures", "errors", "skipped")),
            "This native release has no passing lifetime-guard fault qualification")
    return file_ref(path)


@contextmanager
def acquire_lease(binding, clock, resume):
    from auto_vlsi.resources import LegacyHostLease
    lease = LegacyHostLease(binding)
    while True:
        try:
            lease.acquire()
            break
        except ContractError as error:
            if not resume or "holds the existing project exclusion" not in str(error) or clock.remaining() <= 0:
                raise
            time.sleep(1)
    try:
        yield lease
    finally:
        lease.close()


def result_base(context, phase):
    return {
        "schema_version": "auto_vlsi.winner_physical_validation.v1",
        "context_id": context, "phase": phase, "parent_campaign": PARENT, "winner_trial_id": TRIAL,
        "recipe_code": RECIPE_CODE, "input_netlist_sha256": LOCKED["mapped_netlist.v"][1],
        "original_physical_run": "NOT_REQUESTED", "postroute_gain_vs_original_percent": None,
        "flow_status": "NOT_RUN", "validation_status": "INCOMPLETE_EVIDENCE",
        "design_meets_frozen_constraints": None, "final_netlist_sha256": None,
        "gates": {}, "metrics": {}, "attempts": [], "evidence": [],
    }


def stage_ok(state, label):
    from .physical_workflow import native_failure
    from R9.physical.admission import clean_report
    receipt = state.get("receipt")
    if not receipt:
        raise ContractError(label + ": " + state.get("reason", state["state"]))
    if state["state"] != "SUCCEEDED" or receipt["exit_code"] != 0:
        details, message = native_failure(receipt, label)
        raise ContractError(message)
    require(receipt["inputs_before"] == receipt["inputs_after"] and not receipt["remaining_owned"],
            label + ": changed inputs or unresolved ownership")
    raw = Path(receipt["stdout"]["path"]).read_text(errors="replace")
    require(file_ref(receipt["stdout"]["path"]) == receipt["stdout"], label + ": changed native log")
    try:
        clean_report(raw, label)
    except ValueError as error:
        _, diagnostic = native_failure(receipt, label)
        raise ContractError(diagnostic) from error
    return receipt, raw


def timeout_retry_binding(source, root, phase):
    from .winner_owner import sealed_result
    from .winner_plan import verified

    require(phase == "final" and source != root and source.parent == root.parent,
            "A long native retry requires a distinct sibling final context")
    prior = sealed_result(source)
    require(prior and prior["phase"] == "final" and prior["validation_status"] == "TIMEOUT"
            and prior["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1],
            "Retry source must be the same winner and a sealed final timeout")
    protocol = verified(prior["physical_protocol"])
    require(protocol == source/"PHYSICAL_PROTOCOL.json", "Timed out native protocol differs")
    frozen = read_json(protocol)
    stage = prior["stages"]["winner_innovus"]
    path = verified(stage["receipt_ref"])
    guard = read_json(path)
    require(path == source/"stages/winner_innovus/guard_receipt.json" and stage["state"] == "TIMEOUT"
            and guard["state"] == "DRAINED" and guard["trigger"] == "DEADLINE" and not guard["remaining_owned"],
            "Retry requires the authenticated drained lifetime guard")
    spec = read_json(verified(guard["specification"]))
    require(spec["campaign_id"] == source.name and spec["stage_id"] == "winner_innovus"
            and spec["stage_cap_s"] == frozen["limits"]["innovus_s"] == 5400,
            "Retry source differs from the finite first native invocation")
    stdout = source/"stages/winner_innovus/stdout.log"
    raw = stdout.read_text(errors="replace")
    lines = raw.splitlines()
    require(any(line.startswith("AV_STAGE_BEGIN route ") for line in lines)
            and any(line.startswith("*** opt_design #3 [begin]") for line in lines)
            and not any(line.startswith("AV_TOOL_STAGES_FINISHED ") for line in lines)
            and not (source/"winner/output/postroute.db").exists(),
            "Retry requires a routed optimization timeout with no final checkpoint")
    return {"source_context": str(source), "source_result": file_ref(source/"FINAL_PHYSICAL_RESULT.json"),
            "source_protocol": file_ref(protocol), "guard_receipt": file_ref(path), "stdout": file_ref(stdout),
            "original_innovus_limit_s": spec["stage_cap_s"],
            "qualification_contract_sha256": frozen["qualification_contract_sha256"],
            "diagnosis": "The first detailed route completed and native setup ECO routing exhausted the first invocation limit."}


def run_native(args, *, create):
    from auto_vlsi.state import BoundedExecutionClock
    from .native_capability import capability_build
    from .winner_owner import (FINAL_ROUTE_TIMEOUT_RETRY, PHASES, PROTOCOL_SCHEMA, OwnershipUnresolved, StageTimeout,
                               WinnerOwner, new_clock, recovered_acceptance, sealed_result)
    from .winner_plan import (PACKAGE, bind_native, innovus_install, liberty_tables, make_plan,
                              materialize_bundle, qualification_contract, verified)
    from .route_observation import bind_runtime_exclusion
    from .live_reports import correction_basis, SCRIPT as live_script

    root = args.root.resolve()
    if create:
        phase = args.phase
        innovus_release = args.innovus_release
        if root.exists():
            raise FileExistsError(root)
        retry = timeout_retry_binding(args.retry_from.resolve(), root, phase) if args.retry_from else None
        correction = correction_basis(args.live_after, root) if getattr(args, "live_after", None) else None
        require(not (correction and retry), "A live acquisition correction and an unchanged timeout retry are distinct modes")
        limits = FINAL_ROUTE_TIMEOUT_RETRY if retry or (correction and phase=="final") else PHASES[phase]
        clock = new_clock(phase, limits)
        entry = {
            "schema_version": "auto_vlsi.winner_physical_entry.v1", "context_id": root.name,
            "phase": phase, "clock": clock, "limits": limits, "innovus_release": innovus_release,
        }
        if retry:
            entry["retry_after"] = retry
        if correction:
            entry["live_capture_after"] = correction
        write_json(root.parent/(root.name+"_entry.json"), entry)
        staged = args.staged.resolve()
        policy_ref = file_ref(args.track_policy.resolve()) if args.track_policy else None
        qualification = args.qualification.resolve() if args.qualification else None
        power_grid_context = args.power_grid_from.resolve() if args.power_grid_from else None
        nominal_pad_pitch = args.pad_nominal_pitch_override
        trim_power_ends = args.trim_power_ends
    else:
        sealed = sealed_result(root)
        if sealed:
            return sealed
        frozen = read_json(root/"PHYSICAL_PROTOCOL.json")
        phase = frozen["phase"]
        innovus_release = frozen["innovus_release"]
        clock = frozen["clock"]
        staged = Path(frozen["staged_root"])
        policy_ref = frozen["track_policy_reference"]
        qualification = Path(frozen["qualification_reference"]["path"]) if frozen["qualification_reference"] else None
        bound_grid = frozen["physical_plan"]["bound_power_grid"]
        power_grid_context = Path(bound_grid["context_path"]) if bound_grid else None
        nominal_pad_pitch = bool(frozen["physical_plan"].get("runtime_pad_pitch"))
        trim_power_ends = bool(frozen["physical_plan"].get("power_end_trim"))
        prior_retry = frozen.get("retry_after")
        retry = timeout_retry_binding(Path(prior_retry["source_context"]), root, phase) if prior_retry else None
        previous_correction = frozen.get("live_capture_after")
        correction = correction_basis(verified(previous_correction["diagnostic"]), root) if previous_correction else None
        limits = FINAL_ROUTE_TIMEOUT_RETRY if retry or (correction and phase=="final") else PHASES[phase]
        require(limits == frozen["limits"], "Resumed execution profile differs from the original limits")
        verified(frozen["winner_input_lock"])
    require(os.name == "posix" and len(os.sched_getaffinity(0)) == 4 and os.getpriority(os.PRIO_PROCESS, 0) >= 10,
            "Use the verified Linux four-core CPU pool and low-priority wrapper")
    require(phase == "geometry" or policy_ref, "This phase needs the exact reviewed winner track policy")
    from .winner_validation import prerequisite
    lock_path = staged/LOCK_NAME
    lock = read_json(lock_path)
    guard_qual = guard_qualification(staged)
    implementation = source_refs(lock) + [guard_qual]
    protocol, native, original, parent_refs = bind_native(lock, staged)
    if correction:
        previous_protocol = read_json(verified(correction["source_protocol"]))
        protocol, lock_mount = bind_runtime_exclusion(protocol, previous_protocol)
    install = innovus_install(innovus_release)
    for name, value in install["environment"].items():
        paths = value.split(os.pathsep) if name == "LD_LIBRARY_PATH" else [value]
        for runtime_path in paths:
            require(Path(runtime_path).is_dir(), "Selected Innovus runtime is unavailable: " + runtime_path)
    tools = {"innovus": file_ref(install["launcher"]), "innovus_engine": file_ref(install["engine"]),
             "lec": protocol["proof_profile"]["tool"]["file"],
             "python": file_ref(sys.executable)}
    for ref in tools.values():
        verified(ref)
    resolved = liberty_tables(protocol)
    track_policy = read_json(verified(policy_ref)) if policy_ref else None
    plan = make_plan(lock, protocol, native, original, parent_refs, staged, resolved, phase, track_policy,
                     innovus_release=innovus_release, power_grid_context=power_grid_context,
                     nominal_pad_pitch=nominal_pad_pitch, trim_power_ends=trim_power_ends)
    if correction:
        require(qualification_contract(plan) == previous_protocol["qualification_contract_sha256"],
                "The live observation changed the previously frozen physical implementation")
        plan["template_version"] = "winner_14_live_reports"
        plan["live_reports"] = {"script":file_ref(live_script), "congestion":"dumpNanoCongestArea -all, every DEF GCell",
                                "clock_sinks":"all_registers -clock primary -clock_pins, live timed AV_TT",
                                "timed_clock_tree":"report_clock_tree_structure, setup/late and hold/early, show_sinks"}
    contract_sha256 = qualification_contract(plan)
    qualification_ref = prerequisite(qualification, phase, policy_ref, contract_sha256)
    entry_deadline = min(clock["deadline_utc"]-limits["proof_s"]-limits["consume_s"],
                         clock["started_utc"]+7200)
    candidate_protocol = {
        "schema_version": PROTOCOL_SCHEMA, "context_id": root.name, "phase": phase,
        "clock": clock, "limits": limits, "implementation_revision": lock["implementation_revision"],
        "evidence_revision": lock["evidence_revision"], "winner_input_lock": file_ref(lock_path),
        "staged_root": str(staged), "track_policy_reference": policy_ref,
        "qualification_reference": qualification_ref, "physical_plan": plan,
        "qualification_contract_sha256": contract_sha256,
        "parent": {"campaign_id": PARENT, "sealed": True, "protocol_sha256": lock["parent_protocol_identity"]},
        "native_tools": tools, "innovus_release": innovus_release, "innovus_environment": install["environment"],
        "guard_qualification": guard_qual, "cpu_pool": protocol["resource_profile"]["cpu_pool"],
        "native_lane": protocol["resource_profile"]["lane_masks"][0],
        "memory_soft_bytes": 12*1024**3, "helper_memory_bound_bytes": 1024**3,
        "system_reserve_bytes": 3*1024**3, "clock_units": protocol["timing"],
        "license_policy": "One native lane. Innovus uses bounded direct checkout with -wait 0. Conformal uses bound advisory admission.",
    }
    if retry:
        require(contract_sha256 == retry["qualification_contract_sha256"],
                "A time-limit recovery must use the original frozen physical contract")
        candidate_protocol["retry_after"] = retry
        candidate_protocol["innovus_stage_entry_deadline_utc"] = int(entry_deadline)
    if correction:
        candidate_protocol["live_capture_after"] = correction
        candidate_protocol["shared_exclusion_mount"] = lock_mount
        candidate_protocol["postroute_observation_policy"] = plan["live_reports"]
        if phase == "final":
            candidate_protocol["final_checker_scope"] = {
                "power_connectivity": "All typed supply pins and special routing, plus every all-net finding on DVDD or DVSS.",
                "clock_measurements": "Native primary-clock early/late timing trees, post-CTS insertion delay, skew and slew.",
                "checker_sources": [file_ref(Path(__file__).with_name(name)) for name in
                                    ("winner_validation.py", "live_reports.py", "winner_final.py")],
            }
        candidate_protocol["innovus_stage_entry_deadline_utc"] = int(entry_deadline)
        if phase == "final":
            candidate_protocol["limit_basis"] = {
                "prior_limits": previous_protocol["limits"],
                "reason": "The previous complete route required the qualified 13200 s native guard. "
                          "Live report acquisition runs in that invocation; C2, consumption and cleanup retain their reservations."}
    if create:
        frozen = candidate_protocol
    else:
        require(frozen == candidate_protocol, "Native inputs or execution plan changed on resume")
    base = result_base(root.name, phase)
    base["track_policy_reference"] = policy_ref
    base["gates"]["input_identity"] = {"status": "PASS", "winner_input_lock": file_ref(lock_path)}
    with acquire_lease(protocol["resource_profile"]["shared_lock"], BoundedExecutionClock(clock), not create) as lease:
        owner = WinnerOwner(root, protocol, frozen, implementation, tools, create=create, lease=lease)
        try:
            base["physical_protocol"] = file_ref(owner.frozen_path)
            if not create:
                recovered = recovered_acceptance(owner.store)
                if recovered:
                    validated, observation = recovered
                    validated["acceptance"] = observation
                    for row in owner.store.db.execute("SELECT stage_id FROM stages"):
                        stage = owner.runner.reconcile(row["stage_id"])
                        owner.stages[row["stage_id"]] = {k: v for k, v in stage.items() if k != "receipt"}
                    result = owner.finish(validated)
                    owner.close()
                    return result
            capability = PACKAGE/"capability.tcl"
            base_argv = [tools["innovus"]["path"], "-stylus", "-no_gui", "-batch", "-abort_on_error", "-wait", "0"]
            common_refs = [file_ref(owner.frozen_path), file_ref(lock_path), tools["innovus_engine"]]
            common_refs += [qualification_ref] if qualification_ref else []
            if retry:
                common_refs.extend(retry[key] for key in ("source_result", "source_protocol", "guard_receipt", "stdout"))
            if correction:
                common_refs.extend(correction[key] for key in ("diagnostic", "source_result", "source_marker", "diagnostic_stdout"))
            receipt, raw = stage_ok(owner.execute("innovus_capability", "INNOVUS_CHECK",
                base_argv + ["-files", str(capability), "-log", str(root/"innovus_capability")],
                [file_ref(capability)] + common_refs, cwd=root, environment=install["environment"],
                downstream_s=limits["innovus_s"]+limits["proof_s"]+limits["consume_s"]),
                "Innovus capability")
            observed_build = capability_build(raw, release=innovus_release, executable=tools["innovus_engine"]["path"])
            require(observed_build == install["build"], "Native Innovus build differs from the frozen installed build")
            base["gates"]["native_capability"] = {"status": "PASS", "build": observed_build, "cpus": 2,
                                                 "stage_receipt": file_ref(root/"stages/innovus_capability/receipt.json")}
            bundle = root/"winner"
            plan_sha, bundle_refs = materialize_bundle(bundle, plan)
            environment = {
                **install["environment"],
                "AV_PHYSICAL_RUNTIME_READY": "1", "AV_PHYSICAL_OWNER_ID": root.name,
                "AV_PHYSICAL_PLAN_SHA256": plan_sha,
                "AV_PHYSICAL_EXECUTION_DEADLINE": str(int(entry_deadline)),
            }
            base["flow_status"] = "NATIVE_FAILED"
            observed = owner.execute("winner_innovus", "INNOVUS", base_argv +
                ["-files", str(bundle/"run.tcl"), "-log", str(root/"winner_innovus")],
                common_refs + bundle_refs + plan["source_inputs"], cwd=bundle, environment=environment,
                downstream_s=limits["proof_s"]+limits["consume_s"])
            receipt, raw = stage_ok(observed, "Single-winner Innovus")
            if phase == "geometry":
                require(raw.splitlines().count("AV_WINNER_GEOMETRY_COMPLETE") == 1, "Winner geometry marker absent")
                refs = [file_ref(bundle/"output"/name) for name in (
                    "routing_layers.tcllist", "tracks_original.rpt", "tracks_original_preferred.rpt",
                    "floorplan.def", "floorplan_pin_check.rpt", "imported.sdc")]
                base.update(flow_status="GEOMETRY_PROBED", evidence=refs)
                base["gates"]["winner_geometry"] = {"status": "OBSERVED", "evidence": refs}
            else:
                from .winner_validation import finish_phase
                finish_phase(owner, base, bundle, plan, protocol, resolved, receipt, raw, lock, phase)
        except OwnershipUnresolved as error:
            base.update(validation_status="OWNERSHIP_UNRESOLVED", cause=str(error))
        except StageTimeout as error:
            base.update(validation_status="TIMEOUT", cause=str(error))
        except (ContractError, OSError, ValueError) as error:
            base["cause"] = str(error)
            if "IMPTR-2101" in str(error):
                base["validation_status"] = "BLOCKED_TECHNOLOGY_CONTRACT"
        try:
            return owner.finish(base)
        finally:
            owner.close()


def main(argv=None):
    from .winner_plan import NATIVE_BUILDS

    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    pin = modes.add_parser("lock")
    pin.add_argument("--evidence", type=Path, required=True)
    pin.add_argument("--archive", type=Path, required=True)
    pin.add_argument("--output", type=Path, required=True)
    create = modes.add_parser("create")
    create.add_argument("--root", type=Path, required=True)
    create.add_argument("--staged", type=Path, required=True)
    create.add_argument("--phase", choices=("geometry", "pdn", "qualify", "final"), required=True)
    create.add_argument("--track-policy", type=Path)
    create.add_argument("--qualification", type=Path)
    create.add_argument("--innovus-release", choices=tuple(NATIVE_BUILDS), default="21.16")
    create.add_argument("--power-grid-from", type=Path)
    create.add_argument("--pad-nominal-pitch-override", action="store_true")
    create.add_argument("--trim-power-ends", action="store_true")
    create.add_argument("--retry-from", type=Path)
    create.add_argument("--live-after", type=Path, help="Sealed diagnostic establishing the need for live final-state capture")
    modes.add_parser("resume").add_argument("--root", type=Path, required=True)
    consume = modes.add_parser("reconsume-qualification")
    consume.add_argument("--root", type=Path, required=True)
    consume.add_argument("--source", type=Path, required=True)
    consume.add_argument("--staged", type=Path, required=True)
    consume.add_argument("--resume", action="store_true")
    modes.add_parser("readback").add_argument("--root", type=Path, required=True)
    observe = modes.add_parser("observe-final")
    for field in ("root", "source", "staged"):
        observe.add_argument("--"+field, type=Path, required=True)
    observe.add_argument("--diagnosis", type=Path, help="Bound diagnosis and changed configuration for an observation retry")
    observe.add_argument("--resume", action="store_true")
    args = cli.parse_args(argv)
    if args.mode == "lock":
        print(json.dumps(create_lock(args), sort_keys=True))
    elif args.mode == "observe-final":
        from .route_observation import run_qualification
        try:
            print(json.dumps(run_qualification(args), sort_keys=True))
        except (ContractError, OSError, ValueError) as error:
            root = args.root.resolve()
            entry = root.parent/(root.name+"_entry.json")
            if not args.resume and entry.is_file() and not root.exists():
                write_json(root.parent/(root.name+"_prelaunch_rejected.json"), {
                    "entry": file_ref(entry), "state": "PRELAUNCH_REJECTED", "cause": str(error),
                    "observed_utc": time.time(), "native_launches": 0})
            raise
    elif args.mode == "readback":
        path = args.root/"FINAL_PHYSICAL_RESULT.json"
        print(json.dumps(read_json(path if path.is_file() else args.root/"status.json"), sort_keys=True))
    elif args.mode == "reconsume-qualification":
        print(json.dumps(reconsume_qualification(args), sort_keys=True))
    else:
        try:
            print(json.dumps(run_native(args, create=args.mode == "create"), sort_keys=True))
        except (ContractError, OSError, ValueError) as error:
            root = args.root.resolve()
            entry = root.parent/(root.name+"_entry.json")
            if args.mode == "create" and not root.exists():
                write_json(root.parent/(root.name+"_prelaunch_rejected.json"), {
                    "entry": file_ref(entry) if entry.is_file() else None,
                    "state": "PRELAUNCH_REJECTED", "cause": str(error),
                    "observed_utc": time.time(), "native_launches": 0,
                })
            raise


def reconsume_qualification(args):
    """Correct the report consumer under the original clock without a second native run."""
    import resource
    from jsonschema import validate
    from auto_vlsi.commit import fsync_owned_evidence
    from auto_vlsi.state import BoundedExecutionClock, StateStore
    from .winner_owner import (PROTOCOL_SCHEMA, StageTimeout, acceptance_record, consumption_clock,
                               recovered_acceptance, sealed_result)
    from .winner_plan import PACKAGE, bind_native, materialize_bundle, qualification_contract, verified
    from .winner_validation import consume_qualification, prerequisite

    root, source, staged = args.root.resolve(), args.source.resolve(), args.staged.resolve()
    require(root != source and root.parent == source.parent, "Reconsumption requires a separate sibling context")
    old = sealed_result(source)
    require(old and old["phase"] == "qualify" and old["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1]
            and old.get("cause") == "Unknown native connectivity summary line",
            "Retained qualification does not have the supported report-consumption failure")
    old_protocol = verified(old["physical_protocol"])
    require(old_protocol == source/"PHYSICAL_PROTOCOL.json", "Retained qualification protocol differs")
    physical = read_json(old_protocol)
    plan = physical["physical_plan"]
    require(physical["context_id"] == source.name and qualification_contract(plan) == physical["qualification_contract_sha256"],
            "Reconsumption would change the original native contract")
    require(sorted(os.sched_getaffinity(0)) == physical["cpu_pool"] and os.getpriority(os.PRIO_PROCESS, 0) >= 10,
            "Use the original four-core low-priority pool for physical readback")
    prior = verified(physical["qualification_reference"])
    prerequisite(prior, "qualify", physical["track_policy_reference"], physical["qualification_contract_sha256"])
    lock_path = verified(physical["winner_input_lock"])
    lock = read_json(lock_path)
    protocol, *_ = bind_native(lock, Path(physical["staged_root"]))
    readback_lock = read_json(staged/LOCK_NAME)
    require(readback_lock["common_protocol"] == lock["common_protocol"]
            and readback_lock["locked_files"] == lock["locked_files"], "Readback release selects different inputs")
    implementations = source_refs(readback_lock)
    bundle = source/"winner"
    require((bundle/"plan.json").is_file(), "Native qualification bundle is missing")
    materialize_bundle(bundle, plan)
    record = old["stages"]["winner_innovus"]
    receipt_path = verified(record["receipt_ref"])
    require(receipt_path == source/"stages/winner_innovus/receipt.json", "Native qualification receipt differs")
    receipt, raw = stage_ok(dict(record, receipt=read_json(receipt_path)), "Retained native qualification")
    result_ref = file_ref(source/"FINAL_PHYSICAL_RESULT.json")
    clock = BoundedExecutionClock(old["clock"])
    require(all(clock.anchor[key] == physical["clock"][key] for key in
                ("started_utc", "started_boottime", "boot_id", "deadline_utc", "budget_s"))
            and clock.boot() == clock.anchor["boot_id"], "Readback lost the native context's original clock")
    frozen = dict(physical, context_id=root.name, clock=old["clock"],
                  readback={"source_result": result_ref, "source_protocol": file_ref(old_protocol),
                            "native_receipt": file_ref(receipt_path), "native_launches": 0,
                            "consumer_revision": readback_lock["implementation_revision"],
                            "consumer_source_manifest": implementations[0]})
    if args.resume and (sealed := sealed_result(root)):
        require(read_json(root/"PHYSICAL_PROTOCOL.json") == frozen, "Resumed readback request differs")
        if not (root/"FINAL_PHYSICAL_RESULT.json").exists():
            write_json(root/"FINAL_PHYSICAL_RESULT.json", sealed)
        return sealed
    protocol_id = identity(PROTOCOL_SCHEMA, frozen)
    start = resource.getrusage(resource.RUSAGE_SELF)
    with closing(StateStore(root, campaign_id=root.name, protocol_sha256=protocol_id, clock=clock,
                            create=not args.resume, context_kind="QUALIFICATION")) as store:
        require(store.metadata()["filesystem"] == "xfs", "Physical readback requires the admitted host-local XFS")
        frozen_path = root/"PHYSICAL_PROTOCOL.json"
        if args.resume:
            require(read_json(frozen_path) == frozen, "Resumed qualification readback request differs")
        else:
            write_json(frozen_path, frozen)
        base = result_base(root.name, "qualify")
        base.update(physical_protocol=file_ref(frozen_path), track_policy_reference=physical["track_policy_reference"],
                    stages=old["stages"], native_launches=0, attempts=old["attempts"],
                    gates={key: old["gates"][key] for key in ("input_identity", "native_capability")})
        try:
            recovered = recovered_acceptance(store)
            if recovered:
                base, observation = recovered
            else:
                with consumption_clock(store, physical["limits"]["consume_s"]) as cutoff:
                    native_paths = sorted(p for p in (bundle/"output").rglob("*") if p.is_file() and not p.is_symlink())
                    require(native_paths and all(receipt["started_utc"]-1 <= p.stat().st_mtime <= receipt["ended_utc"]+1
                                                 for p in native_paths), "Retained native output timestamps differ")
                    native_refs = [file_ref(path, logical_path=path.relative_to(source).as_posix()) for path in native_paths]
                    consume_qualification(root, base, bundle, plan, protocol, raw, "qualify")
                    fsync_owned_evidence(source, native_refs)
                    manifest = root/"QUALIFICATION_SOURCE.json"
                    scope = dict(frozen["readback"], native_output=native_refs)
                    if manifest.is_file():
                        require(read_json(manifest) == scope, "Resumed native evidence inventory differs")
                    else:
                        write_json(manifest, scope)
                    base["qualification_source"] = file_ref(manifest)
                    base["evidence"] = [file_ref(p, logical_path=p.name) for p in
                                        (frozen_path, manifest, root/"CONSTRAINT_PARITY.json")]
                    observation = acceptance_record(store, base, base["evidence"], cutoff)
            base["acceptance"] = observation
        except StageTimeout as error:
            base.update(flow_status="CTS_PROBED", validation_status="TIMEOUT", cause=str(error))
        except (ContractError, ValueError, OSError, KeyError) as error:
            base.update(flow_status="CTS_PROBED", validation_status="INCOMPLETE_EVIDENCE", cause=str(error))
        usage = resource.getrusage(resource.RUSAGE_SELF)
        base.update(clock=clock.checkpoint(), accounting={
            "cpu_pool": sorted(os.sched_getaffinity(0)), "nice": os.getpriority(os.PRIO_PROCESS, 0),
            "readback_cpu_s": usage.ru_utime+usage.ru_stime-start.ru_utime-start.ru_stime,
            "readback_peak_rss_bytes": usage.ru_maxrss*1024})
        validate(base, read_json(PACKAGE/"schemas/winner_physical_validation.schema.json"))
        store.seal(base)
        store.export_events(root/"events.jsonl")
        write_json(root/"FINAL_PHYSICAL_RESULT.json", base)
        return base


if __name__ == "__main__":
    main()
