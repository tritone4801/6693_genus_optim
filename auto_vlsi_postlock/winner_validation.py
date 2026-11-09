"""Independent gate consumers for the staged single-winner physical flow."""

import csv
from pathlib import Path
import re

from R9.physical import admission as native
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from .settings_readback import check_settings
from .winner_constraints import parse_sdc, parity, verify_source
from .winner_input import LOCKED, require, same_bytes
from .winner_plan import SYNTHESIS, verified
from .winner_tracks import layer_rows, verify_tracks


def prerequisite(path, phase, policy_ref, contract_sha256):
    if phase in ("geometry", "pdn"):
        require(path is None, "This probe does not consume an unrelated qualification")
        return None
    require(path is not None, "A separately qualified winner-only phase is required")
    path = Path(path)
    value = read_json(path)
    from .winner_owner import sealed_result
    expected = "PDN_QUALIFIED" if phase == "qualify" else "CTS_QUALIFIED"
    require(value["schema_version"] == "auto_vlsi.winner_physical_validation.v1"
            and value["flow_status"] == expected
            and value["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1]
            and value["track_policy_reference"] and policy_ref
            and same_bytes(value["track_policy_reference"], policy_ref)
            and value == sealed_result(path.parent),
            "Qualification evidence is not the same winner and corrected physical policy")
    verified(value["track_policy_reference"])
    protocol = verified(value["physical_protocol"])
    require(protocol == path.parent/"PHYSICAL_PROTOCOL.json"
            and read_json(protocol)["qualification_contract_sha256"] == contract_sha256,
            "Qualification does not cover the frozen geometry, settings and exact native templates")
    return file_ref(path)


def stage_constraints(bundle, plan, protocol, stages):
    root = bundle/"output/semantics"
    source_path = Path(plan["source_sdc"]["path"])
    source = parse_sdc(source_path.read_text())
    tables = [Path(row["path"]) for row in plan["source_inputs"]
              if row["path"].endswith(f"/{SYNTHESIS}/reset_exceptions_final.tsv")]
    require(len(tables) == 1, "No unique accepted native reset inventory")
    with tables[0].open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    endpoints = [r["endpoint"] for r in rows if r.get("is_async") == "true" and r.get("is_clock") == "false"]
    public = verify_source(source, protocol, endpoints)
    reports = {}
    for stage in stages:
        path = root/stage
        objects = [native.split_tcl_list(line) for line in (path/"objects.tcllist").read_text().splitlines() if line]
        propagation = [row[1] for row in objects if len(row) == 2 and row[0] == "propagation"]
        require(len(propagation) == 1 and propagation[0] in ("ideal", "propagated"),
                "Native propagation mode is unavailable or ambiguous at " + stage)
        reset = {}
        for row in objects:
            if row[0] != "asynchronous_pin":
                continue
            require(len(row) == 4 and row[2] in ("SETN", "RESETN"), "Invalid native asynchronous pin")
            name = row[1].lstrip("/")
            require(name not in reset, "Duplicate native asynchronous pin")
            reset[name] = {"pin_kind": row[2], "connected_net": row[3]}
        actual = set(reset) & source.exceptions
        if stage == "import":
            actual = {name for name in actual if reset[name]["connected_net"] == "reset_n"}
        effective = parse_sdc((path/"effective.sdc").read_text())
        reports[stage] = parity(source, effective, stage=stage, objects=objects, public_ports=public,
                                propagated_native=propagation[0] == "propagated", endpoint_readback=actual,
                                view=plan["view"])
        reports[stage]["unresolved_reset_objects"] = sorted(source.exceptions-actual)
        reports[stage]["resolved_reset_inventory"] = reset
        reports[stage]["readbacks"] = [file_ref(path/name) for name in
            ("effective.sdc", "objects.tcllist", "ports.rpt", "clocks.rpt", "clock_uncertainty.rpt")]
    return {"schema_version": "auto_vlsi.winner_constraint_parity.v1",
            "input_netlist": plan["netlist"], "source_sdc": file_ref(source_path),
            "compatibility_sdc": file_ref(bundle/"winner_compat.sdc"),
            "accepted_genus_reset_inventory": file_ref(tables[0]),
            "status": "PASS" if all(v["status"] == "PASS" for v in reports.values()) else "BLOCKED_CONSTRAINT_PARITY",
            "stages": reports, "numeric_output_load_tolerance_ff": "0.0005",
            "scope": "Resolved native objects and canonical numeric/selector intent; propagation is stage-specific."}


def pin_legality(path):
    text = native.clean_report(path.read_text(), "native fixed-pin inventory")
    counts = re.findall(r"(?m)^\s*TOTAL\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|?", text)
    if not counts:
        # Some variants omit a terminal separator but still emit the explicit total.
        counts = re.findall(r"(?m)^\s*TOTAL\s*\|\s*([0-9 |]+)\s*$", text)
        values = [tuple(map(int, re.findall(r"\d+", row))) for row in counts]
    else:
        values = [tuple(map(int, row)) for row in counts]
    require(values and len(set(values)) == 1 and values[0][:4] == (0, 76, 76, 0)
            and all(value == 0 for value in values[0][4:]), "Native pin assignment is incomplete or illegal")
    return {"public_pins": 76, "legal_pins": 76, "evidence": file_ref(path)}


def scope_source_vias(lefs):
    vias = {}
    definitions = {}
    for ref in lefs:
        text = verified(ref).read_text()
        for match in re.finditer(r"(?ms)^VIA\s+(\S+)\s+(.*?)^END\s+\1\s*$", text):
            name = match[1]
            layers = sorted(set(re.findall(r"\bLAYER\s+(\S+)\s*;", match[2])))
            if name in vias:
                require(vias[name] == layers, "Conflicting source via definition " + name)
            vias[name] = layers
            definitions.setdefault(name, []).append(ref["path"])
    return vias, definitions


def floorplan_checks(bundle, plan):
    output = bundle/"output"
    layers = layer_rows((output/"routing_layers.tcllist").read_text())
    pad = layers["Pad"]
    require(pad["route_index"] == "10" and pad["min_width"] == plan["track_policy"]["min_width"]
            and pad["min_spacing"] == plan["track_policy"]["min_spacing"], "Native Pad rule or index changed")
    corrected = output/"tracks_corrected.rpt"
    tracks = verify_tracks(corrected.read_text(), plan["track_policy"])
    pins = pin_legality(output/"floorplan_pin_check.rpt")
    reports = [output/name for name in ("power_grid_geometry.rpt", "floorplan_geometry.rpt")]
    geometry = [native.parse_zero_check(path.read_text(), "geometry")["violations"] for path in reports]
    return {"tracks": dict(tracks, evidence=file_ref(corrected)), "pins": pins,
            "pad_database_layer": pad, "geometry_report_counts": geometry,
            "geometry_reports": [file_ref(path) for path in reports],
            "scope": "Floorplan and PG geometry probe; complete connectivity is a later placed/final gate."}


def finish_phase(owner, base, bundle, plan, protocol, resolved, receipt, raw, lock, phase):
    if phase == "final":
        from .winner_final import finish_final
        return finish_final(owner, base, bundle, plan, protocol, resolved, receipt, raw, lock)
    marker = "AV_WINNER_PDN_PROBE_COMPLETE" if phase == "pdn" else "AV_WINNER_CTS_PROBE_COMPLETE"
    require(raw.splitlines().count(marker) == 1, "Winner qualification marker is missing")
    from .winner_owner import consumption_clock
    with consumption_clock(owner.store, owner.limits["consume_s"]):
        measured = floorplan_checks(bundle, plan)
        stages = ("import",) if phase == "pdn" else ("import", "place", "cts")
        semantic = stage_constraints(bundle, plan, protocol, stages)
        path = owner.root/"CONSTRAINT_PARITY.json"
        if path.is_file():
            require(read_json(path) == semantic, "Resumed constraint readback differs")
        else:
            write_json(path, semantic)
        base.update(flow_status="PDN_PROBED" if phase == "pdn" else "CTS_PROBED",
                    metrics={"floorplan": measured}, constraint_parity=file_ref(path))
        geometry_ok = not any(measured["geometry_report_counts"])
        base["gates"]["floorplan_and_pdn_geometry"] = {"status": "PASS" if geometry_ok else "FAILED",
                                                       "metrics": measured}
        base["gates"]["constraint_parity"] = {"status": semantic["status"], "evidence": file_ref(path)}
        if not geometry_ok:
            base.update(validation_status="BLOCKED_TECHNOLOGY_CONTRACT",
                        cause="Native corrected flow retains nonzero floorplan/PG geometry findings")
        elif semantic["status"] != "PASS":
            base.update(validation_status="BLOCKED_CONSTRAINT_PARITY",
                        cause="Effective winner constraints did not match at all required probe stages")
        elif phase == "pdn":
            base["flow_status"] = "PDN_QUALIFIED"
        else:
            settings = check_settings(raw, bundle/"run.tcl", {
                "power_grid_mode": "original_rules_ring_stripe_core_pin_v1",
                "settings": {"cts_buffers": plan["cts_buffers"], "cts_inverters": plan["cts_inverters"]}}, prefix="av")
            base["gates"]["cts_native_settings"] = {"status": "PASS", "settings": settings}
            # Full native CTS sink/readback validation is required before final execution.
            from .winner_final import cts_evidence
            base["gates"]["cts_native_coverage"] = cts_evidence(bundle, plan, protocol)
            if base["gates"]["cts_native_coverage"]["status"] == "PASS":
                base["flow_status"] = "CTS_QUALIFIED"
