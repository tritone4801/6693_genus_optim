"""Owned observations of the exact routed winner checkpoint in a separate process."""
from pathlib import Path
import os
import re
import socket
import subprocess
import sys

from R9.physical import admission as native
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from .winner_input import LOCKED, require
from .winner_plan import OVERLAY, bind_native, innovus_install, verified

SCRIPT = OVERLAY / "inspect_route.tcl"
OBSERVATION_LIMITS = dict(context_s=2300, capability_s=180, import_s=360, innovus_s=1200, proof_s=0,
                          consume_s=300, cleanup_s=30)


def bind_runtime_exclusion(parent, prior_protocol):
    """Resolve a boot-local NFS device number without replacing the existing lock."""
    from auto_vlsi.resources import lock_identity
    from auto_vlsi.state import boot_id
    profile = parent["resource_profile"]
    historical = profile["shared_lock"]
    live = lock_identity(historical["path"])
    if historical == live:
        return parent, None
    different = {key for key in historical if historical[key] != live[key]}
    old_clock = prior_protocol["clock"]
    require(different == {"dev"} and boot_id() != old_clock["boot_id"]
            and profile["host"] == socket.getfqdn() and profile["uid"] == os.getuid() == live["uid"],
            "Shared exclusion differs beyond a boot-local device number")
    stat = Path(live["path"]).lstat()
    require(stat.st_size == 0 and max(stat.st_ctime, stat.st_mtime) < old_clock["started_utc"],
            "The NFS exclusion file no longer has its pre-campaign identity")
    mount = subprocess.run(["findmnt", "-n", "-t", "nfs,nfs4", "-T", live["canonical_path"],
                            "-o", "SOURCE,FSROOT,FSTYPE,TARGET"], capture_output=True, text=True,
                           check=True, timeout=10).stdout.split()
    require(mount == ["kamino.ee.columbia.edu:/userHome", "/", "nfs4", "/homes"],
            "Unexpected NFS export for the existing exclusion inode")
    binding = {"historical": historical, "observed": live, "historical_boot": old_clock["boot_id"],
               "current_boot": boot_id(), "mount": mount, "ctime_ns": stat.st_ctime_ns,
               "mtime_ns": stat.st_mtime_ns, "bytes": stat.st_size}
    return dict(parent, resource_profile=dict(profile, shared_lock=live)), binding


def def_payload(path):
    data = Path(path).read_bytes()
    start = re.search(rb"(?m)^VERSION [^\r\n]+ ;\r?$", data)
    require(start and all(line.startswith(b"#") or not line.strip()
                          for line in data[:start.start()].splitlines()), "Missing native DEF header")
    return data[start.start():]


def observe_native(owner, bundle, plan, state, stage_kind, *, import_only=False, downstream_s):
    from .validate_winner import stage_ok
    install = innovus_install(plan["native_release"])
    mode = "import" if import_only else "route"
    directory = owner.root / ("observation_" + mode)
    directory.mkdir(exist_ok=True)
    exported = read_json(bundle / "plan.json")
    require(exported["plan"] == plan and exported["plan_sha256"] == state["native_plan_sha256"],
            "Routed observation plan and checkpoint differ")
    refs = [file_ref(SCRIPT), file_ref(bundle / "plan.json"), file_ref(owner.frozen_path),
            state["marker"], owner.tools["innovus_engine"], *plan["source_inputs"], *exported["files"]]
    if not import_only:
        refs.extend(state["files"].values())
    env = {**install["environment"], "AV_OBSERVE_OUT": str(directory),
           "AV_OBSERVE_MODE": mode, "AV_OBSERVE_BUNDLE": str(bundle),
           "AV_OBSERVE_MARKER_SHA": state["marker"]["sha256"]}
    args = [install["launcher"], "-stylus", "-no_gui", "-batch", "-abort_on_error", "-wait", "0",
            "-files", SCRIPT, "-log", directory / "observe"]
    receipt, stdout = stage_ok(owner.execute("inspect_" + mode, stage_kind, args, refs, cwd=directory,
                                             environment=env, downstream_s=downstream_s), "Routed " + mode)
    program = "AV_OBSERVE_PROGRAM {} 2 {}".format(plan["native_build"], state["native_plan_sha256"])
    terminal = ("AV_OBSERVE_LOCKED_IMPORT " + LOCKED["mapped_netlist.v"][1] if import_only else
                "AV_OBSERVE_COMPLETE " + state["marker"]["sha256"] + " " + state["native_plan_sha256"])
    require(all(stdout.splitlines().count(line) == 1 for line in (program, terminal)),
            "Observation build, CPU count or source state differs from the owned stage")
    return directory, receipt


def consume_observation(directory, bundle, plan, state):
    from .winner_final import routed_checks
    output = bundle / "output"
    records = [native.split_tcl_list(line) for line in (directory / "state.tcllist").read_text().splitlines()]
    require(len(records) == 2 and records[0][:6] == ["state", state["marker"]["sha256"],
            state["native_plan_sha256"], plan["native_build"], "2", "aes"]
            and records[1][:3] == ["analysis", plan["view"], plan["rc_corner"]],
            "Native observation has a different final DB, view or corner")
    require(def_payload(directory / "restored.def") == def_payload(verified(state["files"]["postroute.def"])),
            "Restored routed DEF differs from the fingerprinted export")
    typed = [native.split_tcl_list(line)[0] for line in
             (output / "reports/route/cts_sinks.tcllist").read_text().splitlines()]
    traced = [native.split_tcl_list(line) for line in (directory / "primary_sinks.tcllist").read_text().splitlines()]
    require(typed and len(typed) == len(set(typed)) and all(len(row) == 1 for row in traced),
            "Malformed native clock sink inventories")
    observed = [row[0] for row in traced]
    require(len(observed) == len(set(observed)), "Duplicate native register in traced clock collection")
    clocks = {"status": "PASS" if set(typed) == set(observed) else "FAILED",
              "typed_clock_pins": len(typed), "traced_primary_clock_pins": len(observed),
              "missing": sorted(set(typed)-set(observed)), "unexpected": sorted(set(observed)-set(typed)),
              "inventory": file_ref(directory / "primary_sinks.tcllist")}
    def overflow():
        path = directory / "overflow.rpt"
        report = path.read_text()
        usage = re.findall(r"(?mi)^\s*Usage\s*:.*?=\s*\(\s*(\d+)\s+(\d+)\s*\)\s*$", report)
        require(len(usage) == 1 and all(int(n) > 0 for n in usage[0]),
                "Native congestion report has no positive two-axis routing demand")
        cells = directory / "congestion_gcells.rpt"
        require(cells.stat().st_size > 0, "Missing native GCell inventory")
        return dict(native.parse_congestion(report), native_report=file_ref(path),
                    native_cells=file_ref(cells), horizontal_usage=int(usage[0][0]),
                    vertical_usage=int(usage[0][1]), source_marker=state["marker"],
                    scope="Innovus global routing overflow on the restored final placement and connectivity.")
    physical = routed_checks(output / "reports/route", overflow)
    return {"restored_def": file_ref(directory / "restored.def"), "state_readback": file_ref(directory / "state.tcllist"),
            "source_final_marker": state["marker"], "clock_sinks": clocks, "placement_and_routing": physical}


def qualified_observation(path, final_root):
    from .winner_owner import sealed_result
    path = Path(path).resolve()
    require(path.name == "FINAL_PHYSICAL_RESULT.json" and path.parent.parent == final_root.parent,
            "Expected a separately sealed sibling observation")
    observed = sealed_result(path.parent)
    require(observed and observed == read_json(path) and observed["flow_status"] == "OBSERVATION_QUALIFIED"
            and observed["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1]
            and observed["acceptance"]["within_cutoff"] and "reserved_resources" not in observed,
            "The native final-state observer has no qualified, drained receipt for this winner")
    protocol = read_json(verified(observed["physical_protocol"]))
    require(protocol["script"]["sha256"] == file_ref(SCRIPT)["sha256"],
            "Native observer script differs from qualification")
    for stage in ("inspect_import", "inspect_route"):
        receipt = read_json(verified(observed["stages"][stage]["receipt_ref"]))
        require(receipt["exit_code"] == 0 and not receipt["remaining_owned"]
                and receipt["inputs_before"] == receipt["inputs_after"], "Incomplete observation native receipt")
        verified(receipt["stdout"])
    prior_path = verified(protocol["source_result"])
    prior = sealed_result(prior_path.parent)
    require(prior and prior == read_json(prior_path) and prior["flow_status"] == "ROUTED"
            and prior["validation_status"] == "INCOMPLETE_EVIDENCE"
            and {"actual_routing_layers", "native_settings", "placement_and_routing"} <= set(prior["unresolved_gates"])
            and prior["final_state"]["marker"] == protocol["source_final_marker"],
            "Observation does not bind the earlier incomplete final route and its diagnosis")
    return {"observation_result": file_ref(path), "source_result": file_ref(prior_path),
            "source_protocol": prior["physical_protocol"], "source_marker": protocol["source_final_marker"],
            "observer_script": file_ref(SCRIPT), "scope": protocol["congestion_scope"]}


def run_qualification(args):
    from auto_vlsi.state import BoundedExecutionClock
    from .validate_winner import acquire_lease, guard_qualification, result_base, source_refs
    from .winner_owner import (OwnershipUnresolved, StageTimeout, WinnerOwner, acceptance_record,
                               consumption_clock, new_clock, recovered_acceptance, sealed_result)
    from .winner_rc import native_state
    root, source, staged = [p.resolve() for p in (args.root, args.source, args.staged)]
    require(root.parent == source.parent and root != source, "Use a new sibling observation context")
    if args.resume:
        sealed = sealed_result(root)
        if sealed:
            return sealed
        original = read_json(root / "PHYSICAL_PROTOCOL.json")
        clock = original["clock"]
        diagnosis = original.get("diagnosis")
    else:
        require(not root.exists(), "Observation context exists; use explicit resume")
        clock = new_clock("observation", OBSERVATION_LIMITS)
        diagnosis = file_ref(args.diagnosis.resolve()) if args.diagnosis else None
        write_json(root.parent / (root.name + "_entry.json"), {"context_id": root.name, "clock": clock,
                   "limits": OBSERVATION_LIMITS, "source": str(source), "phase": "observation"})
    prior = sealed_result(source)
    require(prior and prior["flow_status"] == "ROUTED" and prior["phase"] == "final" and
            prior["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1] and prior["acceptance"]["within_cutoff"],
            "A durable original routed winner is required for this observation")
    lock = read_json(staged / "WINNER_INPUT_LOCK.json")
    parent, _, _, _ = bind_native(lock, staged)
    if diagnosis:
        diagnostic = read_json(verified(diagnosis))
        require(diagnostic["next_context"] == root.name and diagnostic["reason"] and diagnostic["change"]
                and diagnostic["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1],
                "Retry diagnosis belongs to another context or design")
        for ref in diagnostic["basis"]:
            verified(ref)
    phys = read_json(verified(prior["physical_protocol"]))
    parent, lock_mount = bind_runtime_exclusion(parent, phys)
    bundle = source / "winner"
    plan = phys["physical_plan"]
    receipt = read_json(source / "stages/winner_innovus/receipt.json")
    state = native_state(bundle / "output", read_json(bundle / "plan.json")["plan_sha256"], receipt)
    require(state == prior["final_state"] and plan["netlist"]["sha256"] == LOCKED["mapped_netlist.v"][1],
            "Final native checkpoint differs from the earlier seal")
    implementation = source_refs(lock) + [guard_qualification(staged)]
    tools = phys["native_tools"]
    require(file_ref(sys.executable) == tools["python"], "Unexpected native Python")
    for ref in tools.values(): verified(ref)
    frozen = {"context_id": root.name, "phase": "observation", "clock": clock, "parent": phys["parent"],
              "diagnosis": diagnosis,
              "limits": OBSERVATION_LIMITS, "source_result": file_ref(source/"FINAL_PHYSICAL_RESULT.json"),
              "source_protocol": prior["physical_protocol"], "source_final_marker": state["marker"],
              "source_issue": prior.get("unresolved_gates", []), "original_acceptance": prior["acceptance"],
              "shared_exclusion_mount": lock_mount,
              "implementation_revision": lock["implementation_revision"], "implementation": implementation,
              "winner_input_lock": file_ref(staged/"WINNER_INPUT_LOCK.json"), "script": file_ref(SCRIPT),
              "native_tools": tools, "cpu_pool": parent["resource_profile"]["cpu_pool"], "native_lane": [10, 11],
              "congestion_scope": "Native global overflow from a disposable copy of the exact routed state."}
    with acquire_lease(parent["resource_profile"]["shared_lock"], BoundedExecutionClock(clock), args.resume) as lease:
        owner = WinnerOwner(root, parent, frozen, implementation, tools, create=not args.resume, lease=lease)
        base = result_base(root.name, "observation")
        try:
            if args.resume and (accepted := recovered_acceptance(owner.store)):
                base, base_acceptance = accepted
                base["acceptance"] = base_acceptance
            else:
                base["physical_protocol"] = file_ref(owner.frozen_path)
                base["final_netlist_sha256"] = prior["final_netlist_sha256"]
                observe_native(owner, bundle, plan, state, "INNOVUS_IMPORT", import_only=True,
                               downstream_s=OBSERVATION_LIMITS["innovus_s"] + OBSERVATION_LIMITS["consume_s"])
                directory, _ = observe_native(owner, bundle, plan, state, "INNOVUS", downstream_s=OBSERVATION_LIMITS["consume_s"])
                with consumption_clock(owner.store, OBSERVATION_LIMITS["consume_s"]) as cutoff:
                    measurement = consume_observation(directory, bundle, plan, state)
                    base["gates"]["clock_sinks"] = measurement["clock_sinks"]
                    base["gates"]["placement_and_routing"] = measurement["placement_and_routing"]
                    base["observation"] = measurement
                    base["flow_status"] = ("OBSERVATION_QUALIFIED" if not measurement["placement_and_routing"]["unresolved_checks"]
                                           else "OBSERVATION_INCOMPLETE")
                    paths = [p for p in root.rglob("*") if p.is_file() and not p.is_symlink()
                             and not {"tmp", "runtime_home", "acceptance"}.intersection(p.parts)
                             and not p.name.startswith("campaign.sqlite3")
                             and p.name not in {"controller.lock", "status.json"}]
                    refs = [file_ref(p, logical_path=p.relative_to(root).as_posix()) for p in sorted(paths)]
                    base["acceptance"] = acceptance_record(owner.store, base, refs, cutoff)
        except OwnershipUnresolved as error:
            base.update(validation_status="OWNERSHIP_UNRESOLVED", cause=str(error))
        except StageTimeout as error:
            base.update(validation_status="TIMEOUT", cause=str(error))
        except (ContractError, ValueError, OSError) as error:
            base.update(flow_status="OBSERVATION_INCOMPLETE", cause=str(error))
        try:
            return owner.finish(base)
        finally:
            owner.close()
