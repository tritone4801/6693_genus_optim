"""Single-winner AES physical validation entry point."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from xml.etree import ElementTree

from auto_vlsi.common import ContractError, check_ref, file_ref, read_json, write_json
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


def run_native(args, *, create):
    from auto_vlsi.state import BoundedExecutionClock
    from .native_capability import capability_build
    from .winner_owner import (PHASES, PROTOCOL_SCHEMA, OwnershipUnresolved, StageTimeout,
                               WinnerOwner, new_clock, recovered_acceptance, sealed_result)
    from .winner_plan import (PACKAGE, bind_native, innovus_install, liberty_tables, make_plan,
                              materialize_bundle, qualification_contract, verified)

    root = args.root.resolve()
    if create:
        phase = args.phase
        innovus_release = args.innovus_release
        if root.exists():
            raise FileExistsError(root)
        clock = new_clock(phase)
        write_json(root.parent/(root.name+"_entry.json"), {
            "schema_version": "auto_vlsi.winner_physical_entry.v1", "context_id": root.name,
            "phase": phase, "clock": clock, "limits": PHASES[phase], "innovus_release": innovus_release,
        })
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
        verified(frozen["winner_input_lock"])
    limits = PHASES[phase]
    require(os.name == "posix" and len(os.sched_getaffinity(0)) == 4 and os.getpriority(os.PRIO_PROCESS, 0) >= 10,
            "Use the verified Linux four-core CPU pool and low-priority wrapper")
    require(phase == "geometry" or policy_ref, "This phase needs the exact reviewed winner track policy")
    from .winner_validation import prerequisite
    lock_path = staged/LOCK_NAME
    lock = read_json(lock_path)
    guard_qual = guard_qualification(staged)
    implementation = source_refs(lock) + [guard_qual]
    protocol, native, original, parent_refs = bind_native(lock, staged)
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
    contract_sha256 = qualification_contract(plan)
    qualification_ref = prerequisite(qualification, phase, policy_ref, contract_sha256)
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
                "AV_PHYSICAL_EXECUTION_DEADLINE": str(int(clock["deadline_utc"]-limits["proof_s"]-limits["consume_s"])),
            }
            observed = owner.execute("winner_innovus", "INNOVUS", base_argv +
                ["-files", str(bundle/"run.tcl"), "-log", str(root/"winner_innovus")],
                common_refs + bundle_refs + plan["source_inputs"], cwd=bundle, environment=environment,
                downstream_s=limits["proof_s"]+limits["consume_s"])
            base["flow_status"] = "NATIVE_FAILED"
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
    modes.add_parser("resume").add_argument("--root", type=Path, required=True)
    modes.add_parser("readback").add_argument("--root", type=Path, required=True)
    args = cli.parse_args(argv)
    if args.mode == "lock":
        print(json.dumps(create_lock(args), sort_keys=True))
    elif args.mode == "readback":
        path = args.root/"FINAL_PHYSICAL_RESULT.json"
        print(json.dumps(read_json(path if path.is_file() else args.root/"status.json"), sort_keys=True))
    else:
        try:
            print(json.dumps(run_native(args, create=args.mode == "create"), sort_keys=True))
        except (ContractError, OSError, ValueError) as error:
            root = args.root.resolve()
            entry = root.parent/(root.name+"_entry.json")
            if args.mode == "create" and entry.is_file() and not root.exists():
                write_json(root.parent/(root.name+"_prelaunch_rejected.json"), {
                    "entry": file_ref(entry), "state": "PRELAUNCH_REJECTED", "cause": str(error),
                    "observed_utc": time.time(), "native_launches": 0,
                })
            raise


if __name__ == "__main__":
    main()
