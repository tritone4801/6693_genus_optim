"""Independent gate consumers for the staged single-winner physical flow."""

import csv
from decimal import Decimal
from pathlib import Path
import re

from R9.physical import admission as native
from auto_vlsi.common import ContractError, check_ref, file_ref, read_json, write_json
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
    frozen = read_json(protocol)
    require(protocol == path.parent/"PHYSICAL_PROTOCOL.json"
            and frozen["qualification_contract_sha256"] == contract_sha256,
            "Qualification does not cover the frozen geometry, settings and exact native templates")
    if ref := value.get("qualification_source"):
        manifest_path = verified(ref)
        require(manifest_path == path.parent/"QUALIFICATION_SOURCE.json", "Readback manifest belongs to another context")
        manifest = read_json(manifest_path)
        require(value.get("native_launches") == 0 and manifest["native_launches"] == 0,
                "Readback is not bound to the retained native invocation")
        source = verified(manifest["source_result"])
        prior = sealed_result(source.parent)
        require(prior and prior == read_json(source)
                and prior["input_netlist_sha256"] == value["input_netlist_sha256"],
                "Original qualification seal or identity differs")
        verified(manifest["source_protocol"])
        receipt = read_json(verified(manifest["native_receipt"]))
        require(receipt["exit_code"] == 0 and not receipt["remaining_owned"]
                and receipt["inputs_before"] == receipt["inputs_after"],
                "Original qualification native receipt is incomplete")
        verified(receipt["stdout"])
        for native_ref in manifest["native_output"]:
            check_ref(source.parent, native_ref)
        acceptance = value["acceptance"]
        post_commit = read_json(check_ref(path.parent, acceptance["observation"]))
        require(acceptance["within_cutoff"] and post_commit["commit_sequence"] == acceptance["commit_sequence"]
                and post_commit["clock"]["deadline_utc"] == prior["clock"]["deadline_utc"]
                and post_commit["elapsed_after_durable_commit_s"] < post_commit["cutoff_s"] <= prior["clock"]["budget_s"],
                "Readback has no durable acceptance under the original cutoff")
        validation = read_json(check_ref(path.parent, acceptance["validation"]))
        require(validation["validated_result"]["qualification_source"] == ref,
                "Readback acceptance does not cover the native source manifest")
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


def power_grid_layers(path, plan):
    vias, _ = scope_source_vias(plan["platform"]["lefs"])
    return native.parse_def_layers(path.read_text(), {"via_layers": vias}, top="aes",
                                   require_signal_routing=False)


def bind_power_grid(context, plan):
    from .winner_owner import sealed_result
    result = sealed_result(context)
    require(result and result["phase"] == "pdn"
            and result["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1],
            "The power-grid source is not a sealed probe of this exact winner")
    protocol = verified(result["physical_protocol"])
    require(protocol == context/"PHYSICAL_PROTOCOL.json", "Power-grid source protocol does not belong to the probe")
    source_plan = read_json(protocol)["physical_plan"]
    require(all(source_plan[k] == plan[k] for k in ("geometry", "platform", "native_build", "track_policy")),
            "Power-grid source used a different floorplan, platform, build or track policy")
    reference = result["stages"]["winner_innovus"]["receipt_ref"]
    receipt_path = verified(reference)
    require(receipt_path == context/"stages/winner_innovus/receipt.json", "Power-grid source receipt differs")
    receipt = read_json(receipt_path)
    require(receipt["exit_code"] == 0 and receipt["inputs_before"] == receipt["inputs_after"]
            and not receipt["remaining_owned"], "The source probe lacks a complete native process receipt")
    log = verified(receipt["stdout"])
    raw = log.read_text()
    require(raw.splitlines().count("AV_WINNER_PDN_PROBE_COMPLETE") == 1, "Power-grid source phase did not finish")
    errors = re.findall(r"(?m)^\s*\*\*(?:ERROR|FATAL):[^\n]+", raw)
    require(all("IMPTR-2101" in line for line in errors),
            "An unrelated native error makes the source geometry unsuitable for replay")
    output = context/"winner/output"
    geometry = [output/name for name in ("power_grid_geometry.rpt", "floorplan_geometry.rpt")]
    require(all(native.parse_zero_check(p.read_text(), "geometry")["violations"] == 0 for p in geometry),
            "Power-grid source has unresolved pre-placement geometry violations")
    power = output/"power_grid.def"
    layers = power_grid_layers(power, plan)
    return {"context_id": context.name, "context_path": str(context), "def": file_ref(power), "layers": layers,
            "evidence": [file_ref(context/"FINAL_PHYSICAL_RESULT.json"), file_ref(protocol), reference, file_ref(log)]
                        + [file_ref(path) for path in geometry]}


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
    result = {"tracks": dict(tracks, evidence=file_ref(corrected)), "pins": pins,
            "pad_database_layer": pad, "geometry_report_counts": geometry,
            "geometry_reports": [file_ref(path) for path in reports],
            "scope": "Floorplan and PG geometry probe; complete connectivity is a later placed/final gate."}
    if bound := plan.get("bound_power_grid"):
        path = output/"power_grid.def"
        layers = power_grid_layers(path, plan)
        require(layers == bound["layers"], "The new database did not retain the bound supply routing scope")
        result["replayed_power_grid"] = {"def": file_ref(path), "source": bound, "layers": layers}
    return result


def runtime_pad_pitch_evidence(bundle, plan, raw):
    policy = plan["runtime_pad_pitch"]
    output = bundle/"output"
    source_path = output/"routing_layers.tcllist"
    effective_path = output/"routing_layers_effective.tcllist"
    source = layer_rows(source_path.read_text())
    effective = layer_rows(effective_path.read_text())
    pitch_fields = {"pitch_x", "pitch_y"}
    require(source.keys() == effective.keys(), "The native routing layer inventory changed")
    for name, row in source.items():
        allowed = pitch_fields if name == policy["layer"] else set()
        require(all(value == effective[name][key] for key, value in row.items() if key not in allowed),
                "A routing technology field other than the Pad nominal pitch changed")
    original = Decimal(policy["source_pitch"])
    target = Decimal(policy["target_pitch"])
    name = policy["layer"]
    require(all(Decimal(source[name][key]) == original and Decimal(effective[name][key]) in (original, target)
                for key in pitch_fields), "Pad coordinate readback is outside the original and derived pitches")
    before = re.findall(r"(?m)^AV_PAD_NOMINAL_PITCH_BEFORE (\d+)\s", raw)
    after = re.findall(r"(?m)^AV_PAD_NOMINAL_PITCH_AFTER (\d+)\s", raw)
    require(before == [str(policy["source_pitch_dbu"])] and after == [str(policy["target_pitch_dbu"])],
            "The legacy layer pitch setter/readback is incomplete or differs from the plan")
    expected = ["import", "pin_assignment", "floorplan"]
    if plan["phase"] in ("qualify", "final"):
        expected.extend(("place", "cts"))
    if plan["phase"] == "final":
        if plan.get("live_reports"):
            expected.append("live_congestion")
        expected.append("route")
    stage_values = re.findall(r"(?m)^AV_PAD_NOMINAL_PITCH_AT (\S+) (\d+)\s*$", raw)
    require(stage_values == [(stage, after[0]) for stage in expected],
            "The Pad nominal pitch was not retained at all native stage boundaries")
    return {"status": "PASS", "policy": policy, "source_layers": file_ref(source_path),
            "effective_layers": file_ref(effective_path), "observations_dbu": dict(stage_values)}


def connectivity_check(text, *, power_only=False):
    text = native.clean_report(text, "native connectivity")
    require(not re.search(r"(?m)^#\s+Command:.*\s-ignore_", text),
            "Native connectivity command excluded a finding category")
    if power_only:
        require(re.search(r"(?m)^#\s+Command:\s+check_connectivity -type special -check_pg_ports\b", text),
                "Native report does not cover all special routes and power ports")
    summaries = re.findall(r"(?ms)^Begin Summary\s*$(.*?)^End Summary\s*$", text)
    if not summaries:
        return native.parse_zero_check(text, "connectivity")
    require(len(summaries) == 1, "Ambiguous native connectivity summaries")
    if summaries[0].strip() == "Found no problems or warnings.":
        require(not re.search(r"(?m)^\s*Net\s+\S+[:,]", text),
                "Zero connectivity findings contradict native detail")
        return {"violations": 0, "native_summary_observed": True, "categories": {}, "totals": {}}
    categories = {}
    totals = {}
    for line in summaries[0].splitlines():
        if not line.strip():
            continue
        category = re.fullmatch(r"\s*(\d+) Problem\(s\) \((IMPVFC-\d+)\): (.+)", line)
        if category:
            count, rule, description = category.groups()
            require(rule not in categories, "Duplicate native connectivity category")
            categories[rule] = {"count": int(count), "description": description}
            continue
        total = re.fullmatch(r"\s*(\d+) total (info|warn(?:ing)?|error)\(s\) created\.", line)
        require(total and total[2] not in totals, "Unknown native connectivity summary line")
        totals[total[2]] = int(total[1])
    findings = sum(totals.values())
    require(totals and sum(row["count"] for row in categories.values()) == findings,
            "Native connectivity totals and category counts disagree")
    limit_flags = re.search(r"(?m)^#\s+Command:.* -error (\d+) -warning (\d+)\b", text)
    limit = min(map(int, limit_flags.groups())) if limit_flags else 1000
    require(findings < limit, "Native connectivity summary reached its report cap")
    require(findings or not re.search(r"(?m)^\s*Net\s+\S+[:,]", text),
            "Zero connectivity findings contradict native detail")
    return {"violations": findings, "native_summary_observed": True, "categories": categories, "totals": totals}


def placement_check(text):
    text = native.clean_report(text, "native placement")
    total = re.findall(r"(?m)^## Total instances with placement violations:\s*(\d+)\s*$", text)
    if not total:
        return native.parse_zero_check(text, "placement")
    unplaced = re.findall(r"(?m)^## Number of Unplaced Instances\s*=\s*(\d+)\s*$", text)
    require(len(total) == len(unplaced) == 1, "Incomplete or ambiguous native placement inventory")
    violations = int(total[0])
    require(violations or not re.search(r"(?mi)^### [1-9]\d* .*Violation>", text),
            "Zero placement findings contradict native detail")
    return {"violations": max(violations, int(unplaced[0])), "instances_with_violations": violations,
            "unplaced_instances": int(unplaced[0]), "native_summary_observed": True}


def routed_supply_findings(text, supplies):
    """Reconcile the full connectivity check, including functional pins on a supply net."""
    require(re.search(r"(?m)^#\s+Command:\s+check_connectivity -type all(?:\s|$)", text),
            "Expected the complete all-net connectivity report")
    summary = connectivity_check(text)
    details = [line.strip() for line in text.split("Begin Summary", 1)[0].splitlines()
               if line.lstrip().startswith("Net ")]
    require(len(details) == summary["violations"],
            "Native per-net connectivity detail does not cover every reported finding")
    counts = dict.fromkeys(supplies, 0)
    require(counts and len(counts) == len(supplies), "Missing or duplicate required supply net")
    for line in details:
        net = re.match(r"^Net ([^,\s:]+)[,:]", line)
        require(net, "Cannot attribute a native connectivity finding to its net")
        if net[1] in counts:
            counts[net[1]] += 1
    return {"required_net_findings": counts, "all_net_findings": len(details),
            "required_supply_findings": sum(counts.values()), "categories": summary.get("categories", {})}


def supply_connectivity(directory, *, trim_expected=False, routed_supplies=()):
    path = directory/"pg_connectivity.rpt"
    check = connectivity_check(path.read_text(), power_only=True)
    table = directory/"pg_pins.tcllist"
    rows = [native.split_tcl_list(line) for line in table.read_text().splitlines() if line]
    cells, pins, unresolved = set(), set(), []
    expected = {"power": "DVDD", "ground": "DVSS"}
    for inst, pin, kind, net in rows:
        require(pin not in pins and kind in expected, "Native PG pin inventory is ambiguous")
        pins.add(pin)
        cells.add((inst, kind))
        if net != expected[kind]:
            unresolved.append({"instance": inst, "pin": pin, "kind": kind, "actual": net})
    with (directory/"instances.tcllist").open(newline="") as stream:
        functional = {row["instance"] for row in csv.DictReader(stream, delimiter="\t")
                      if row["is_physical"] in ("false", "0")}
    missing = sorted({(inst, kind) for inst in functional for kind in expected}-cells)
    require(functional and pins, "No complete actual supply connection inventory")
    before = directory/"pg_connectivity_before_trim.rpt"
    require(before.is_file() == trim_expected, "Missing or unplanned native M1 trim evidence")
    trim = {}
    trim_violations = 0
    if before.is_file():
        geometry = directory/"pg_geometry_after_trim.rpt"
        trim_violations = native.parse_zero_check(geometry.read_text(), "geometry")["violations"]
        require(trim_violations < 100000, "Native post-trim geometry check reached its report cap")
        trim = {"pretrim_report": file_ref(before),
                "pretrim_check": connectivity_check(before.read_text(), power_only=True),
                "pretrim_def": file_ref(directory/"before_pg_trim.def"),
                "posttrim_geometry_report": file_ref(geometry), "posttrim_geometry_violations": trim_violations}
    typed_status = "FAILED" if check["violations"] or trim_violations or missing or unresolved else "PASS"
    result = {"status": typed_status, "report": file_ref(path), "check": check, "typed_pg_pins": len(pins),
              "pin_inventory": file_ref(table), "missing_instance_supplies": missing,
              "wrong_or_unresolved_pg_pin_nets": unresolved, "trim": trim}
    if routed_supplies:
        all_nets = directory/"connectivity.rpt"
        general = routed_supply_findings(all_nets.read_text(), routed_supplies)
        result.update(typed_supply_status=typed_status, general_connectivity=dict(general, report=file_ref(all_nets)))
        if general["required_supply_findings"]:
            result["status"] = "FAILED"
    return result


def finish_phase(owner, base, bundle, plan, protocol, resolved, receipt, raw, lock, phase):
    if phase == "final":
        from .winner_final import finish_final
        return finish_final(owner, base, bundle, plan, protocol, resolved, receipt, raw, lock)
    from .winner_owner import consumption_clock
    with consumption_clock(owner.store, owner.limits["consume_s"]):
        consume_qualification(owner.root, base, bundle, plan, protocol, raw, phase)


def consume_qualification(root, base, bundle, plan, protocol, raw, phase):
    marker = "AV_WINNER_PDN_PROBE_COMPLETE" if phase == "pdn" else "AV_WINNER_CTS_PROBE_COMPLETE"
    require(raw.splitlines().count(marker) == 1, "Winner qualification marker is missing")
    measured = floorplan_checks(bundle, plan)
    if plan.get("runtime_pad_pitch"):
        base["gates"]["runtime_pad_pitch"] = runtime_pad_pitch_evidence(bundle, plan, raw)
    stages = ("import",) if phase == "pdn" else ("import", "place", "cts")
    semantic = stage_constraints(bundle, plan, protocol, stages)
    path = root/"CONSTRAINT_PARITY.json"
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
            "power_grid_mode": "bound_def" if plan.get("bound_power_grid") else "original_rules_ring_stripe_core_pin_v1",
            "settings": {"cts_buffers": plan["cts_buffers"], "cts_inverters": plan["cts_inverters"]}}, prefix="av")
        base["gates"]["cts_native_settings"] = {"status": "PASS", "settings": settings}
        from .winner_final import cts_evidence
        base["gates"]["cts_native_coverage"] = cts_evidence(bundle, plan, protocol)
        if plan.get("live_reports"):
            from .live_reports import timed_sinks
            original = base["gates"]["cts_native_coverage"]
            timed = timed_sinks(bundle/"output", "cts", original, raw)
            base["gates"]["cts_native_coverage"] = {
                "status":"PASS" if timed["status"] == original["status"] == "PASS" else "FAILED",
                "unindexed":original, "timed_collection":timed}
        if plan.get("power_end_trim"):
            require(all(raw.splitlines().count(f"AV_PG_TRIM {stage} M1 {{DVDD DVSS}}") == 1
                        for stage in ("place", "cts")), "Missing exact native M1 supply trim stage markers")
        supply = {stage: supply_connectivity(bundle/"output/reports"/stage,
                                             trim_expected=bool(plan.get("power_end_trim")))
                  for stage in ("place", "cts")}
        supply_ok = all(row["status"] == "PASS" for row in supply.values())
        base["gates"]["placed_power_connectivity"] = {"status": "PASS" if supply_ok else "FAILED",
                                                     "readbacks": supply}
        if supply_ok and base["gates"]["cts_native_coverage"]["status"] == "PASS":
            base["flow_status"] = "CTS_QUALIFIED"
