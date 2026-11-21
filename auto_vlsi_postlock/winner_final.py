"""Independent final routed validation and exact original-to-final C2."""

from collections import Counter
from decimal import Decimal
from pathlib import Path
import re

from R9.native.scientific.metrics import _native_table
from R9.physical import admission as native
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.contracts import DesignSpec
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.proof import consume_native_proof, prepare_native_proof
from .physical_plan import port_bits
from .settings_readback import check_settings
from .winner_constraints import parse_sdc
from .winner_input import AREA, require
from .winner_owner import StageTimeout, acceptance_record, consumption_clock
from .winner_plan import SYNTHESIS, platform_refs, verified
from .winner_rc import native_state, rc_coverage, timing_metric
from .winner_sta import analysis_coverage, electrical_check, timing_warnings, unconstrained_paths
from .winner_validation import (
    connectivity_check, placement_check, runtime_pad_pitch_evidence, scope_source_vias, stage_constraints,
    supply_connectivity,
)


def cts_evidence(bundle, plan, protocol, *, final=False):
    output = bundle/"output"
    tree_path = output/"clock_trees.rpt"
    tree = native.clean_report(tree_path.read_text(), "native clock tree report")
    require(re.search(r"\bprimary\b", tree), "CTS tree report omits the primary clock")
    sink_path = (output/"reports/route" if final else output)/"cts_sinks.tcllist"
    rows = [native.split_tcl_list(line) for line in sink_path.read_text().splitlines() if line]
    require(rows, "No actual typed Liberty clock-pin inventory")
    names = []
    missing = []
    for name, cell, arrivals in rows:
        require(name and cell.endswith("_ASAP7_75t_L"), "Native sink cell is outside selected LVT")
        names.append(name)
        if native.split_tcl_list(arrivals) not in (["primary"], [plan["view"]+"/primary"]):
            missing.append(name)
    require(len(names) == len(set(names)), "Duplicate CTS sink names")
    return {"status": "PASS" if not missing else "FAILED", "typed_clock_sink_count": len(names),
            "stage": "route" if final else "cts",
            "missing_or_ambiguous_primary_clock": missing, "sink_readback": file_ref(sink_path),
            "native_tree_report": file_ref(tree_path), "skew_groups": file_ref(output/"skew_groups.rpt"),
            "frozen_buffers": plan["cts_buffers"], "frozen_inverters": plan["cts_inverters"],
            "scope": "All native Liberty clock pins in the CTS database and their actual traced primary clock."}


def exact_original_proof(owner, bundle, protocol, resolved, lock):
    output = bundle/"output"
    netlist = file_ref(output/"postroute.v")
    root = Path(lock["original_native_root"])
    spec = DesignSpec(**protocol["design_spec"])
    original = ElaboratedDesign(root, spec).inventory()
    require(original["source_manifest"] == protocol["original_sources"] == lock["original_sources"],
            "Final C2 original source inventory differs from the parent contract")
    directory = owner.root/"final_proof"
    binding_path = directory/"binding.json"
    if binding_path.is_file():
        binding = read_json(binding_path)
    else:
        binding = prepare_native_proof(directory, campaign_id=owner.context_id, kind="C2", spec=spec,
            golden_root=root, golden_sources=spec.sources, revised_root=output, revised_sources=["postroute.v"],
            candidate_elaboration=original["elaboration_key"], original_elaboration=original["elaboration_key"],
            original_inventory=original, libraries=resolved["libraries"], contract=protocol["equivalence_contract"],
            profile=protocol["proof_profile"])
    verify_final_obligation(binding, owner.context_id, netlist)
    refs = binding["golden_sources"] + binding["revised_sources"] + binding["models"] + [
        binding["script"], binding["template"], file_ref(binding_path)]
    try:
        observed = owner.execute("winner_final_c2", "C2", binding["argv"], refs, cwd=directory,
                                 key=binding["cache_key"], downstream_s=owner.limits["consume_s"])
    except StageTimeout as error:
        return {"status": "TIMEOUT", "reason": str(error), "binding": file_ref(binding_path)}
    receipt = observed.get("receipt")
    if receipt is None:
        return {"status": "UNKNOWN_FORMAL", "reason": observed.get("reason"), "binding": file_ref(binding_path)}
    certificate = consume_native_proof(binding_path, receipt, receipt["stdout"]["path"], campaign_id=owner.context_id)
    require(certificate["actual_netlist"] == netlist, "Consumed proof uses another final netlist")
    path = directory/"consumed_certificate.json"
    if path.is_file():
        require(read_json(path) == certificate, "Resumed final proof consumption changed")
    else:
        write_json(path, certificate)
    return {"status": certificate["status"], "binding": file_ref(binding_path), "certificate": file_ref(path),
            "diagnostic": certificate.get("diagnostic"), "netlist": netlist}


def verify_final_obligation(binding, context, netlist):
    require(binding["campaign_id"] == context and binding["kind"] == "C2"
            and binding["actual_netlist"] == netlist and binding["assumptions"] == []
            and binding["unrestricted_sequential_scope"] and not binding["hierarchical_blackboxes"],
            "Final C2 is not the unrestricted original-to-exact-final-netlist obligation")


def stage_markers(raw, receipt, plan):
    native.clean_report(raw, "actual winner Innovus stdout")
    start = re.findall(r"(?m)^AV_STAGE_BEGIN\s+(\S+)\s+(\d+)\s*$", raw)
    stop = re.findall(r"(?m)^AV_STAGE_END\s+(\S+)\s+(\d+)\s*$", raw)
    expected = ["import", "floorplan", "place", "cts", "route"]
    require([row[0] for row in start] == [row[0] for row in stop] == expected
            and len(re.findall(r"(?m)^AV_TOOL_STAGES_FINISHED\s+\d+\s+FINAL_LEC_PENDING\s+RESULT_GATE_PENDING$", raw)) == 1,
            "The full native stage sequence is incomplete")
    previous = receipt["started_utc"] - 1
    for (_, first), (_, last) in zip(start, stop):
        require(previous <= int(first) <= int(last) <= receipt["ended_utc"]+1,
                "Native stage timing contradicts its exact process receipt")
        previous = int(last)
    programs = [native.split_tcl_list(row) for row in raw.splitlines() if row.startswith("AV_PROGRAM ")]
    require(len(programs) == 1 and programs[0][2] == plan["native_build"]
            and re.findall(r"(?m)^AV_CPU_USAGE\s+(\d+)\s*$", raw) == ["2"],
            "Actual Innovus build or native CPU count differs")
    return {"status": "PASS", "stages": expected, "units": native.parse_units(raw, prefix="AV"),
            "stdout": receipt["stdout"]}


def area_and_cells(directory, plan, resolved):
    library = {}
    for (_, cell), value in resolved["tables"]["liberty"].items():
        area = Decimal(value["raw_area"])
        require(cell not in library or library[cell] == area, "Conflicting original Liberty area for " + cell)
        library[cell] = area
    facts = {"liberty_areas": {cell: float(area) for cell, area in library.items()},
             "lef_areas": {cell: row["area"] for cell, row in resolved["tables"]["lef"].items()}}
    result = native.parse_instances((directory/"instances.tcllist").read_text(), facts)
    histogram = result["functional_cell_histogram"]
    exact = sum((library[cell]*count for cell, count in histogram.items()), Decimal(0))
    accepted_leaves = verified(plan["geometry"]["basis"]["source_leaf_table"])
    inputs = _native_table(accepted_leaves, ["instance", "lib_cell", "native_area"])
    old = {row["instance"].lstrip("/"): row["lib_cell"].split("/")[-1] for row in inputs}
    new = {name.lstrip("/"): info["cell"] for name, info in result["instances"].items() if info["cell"] in library}
    added = {k: new[k] for k in sorted(new.keys()-old.keys())}
    removed = {k: old[k] for k in sorted(old.keys()-new.keys())}
    resized = {k: [old[k], new[k]] for k in sorted(old.keys() & new.keys()) if old[k] != new[k]}
    input_histogram = Counter(old.values())
    area_delta = exact-Decimal(AREA)
    result.pop("instances")
    result.update(functional_library_area_decimal=str(exact), accepted_input_area_decimal=AREA,
                  same_unit_implementation_overhead_decimal=str(area_delta),
                  same_unit_implementation_overhead_percent_decimal=str(100*area_delta/Decimal(AREA)),
                  added_instances=added, removed_instances=removed, resized_instances=resized,
                  accepted_input_histogram=dict(sorted(input_histogram.items())),
                  cell_table=file_ref(directory/"instances.tcllist"), source_leaf_inventory=file_ref(accepted_leaves),
                  area_scope="Source Liberty library_area for functional cells; physical-only area in original LEF coordinate micron squared.")
    return result


def store_evidence(root, path, data):
    path = root/path
    if path.is_file():
        require(read_json(path) == data, "Resumed evidence changed at " + str(path))
    else:
        write_json(path, data)
    return file_ref(path)


def routed_checks(directory, congestion_readback=None):
    """Consume each native report independently, retaining measured failures and missing evidence."""
    directory = Path(directory)
    checks = {}
    missing = []
    violations = []
    reports = (
        ("geometry", "geometry.rpt", lambda text: native.parse_zero_check(text, "geometry")),
        ("placement", "placement.rpt", placement_check),
        ("connectivity", "connectivity.rpt", connectivity_check),
        ("routing", "route_summary.rpt", native.parse_route_summary),
        ("congestion", "congestion.rpt", native.parse_congestion),
    )
    for name, filename, parse in reports:
        path = directory / filename
        try:
            if name == "congestion" and congestion_readback is not None:
                measurement = congestion_readback()
            else:
                measurement = parse(path.read_text())
            if name == "geometry":
                require(measurement["violations"] < 100000, "Native final geometry reached its report cap")
            checks[name] = dict(measurement, original_report=file_ref(path))
            if measurement.get("violations", 0) or measurement.get("total_overflow", 0):
                violations.append(name)
        except (ValueError, OSError, KeyError) as error:
            checks[name] = {"cause": str(error), "original_report": file_ref(path) if path.is_file() else None}
            missing.append(name)
    return {"status": "INCOMPLETE_EVIDENCE" if missing else "FAILED" if violations else "PASS",
            "checks": checks, "failed_checks": violations, "unresolved_checks": missing}


def finish_final(owner, base, bundle, plan, protocol, resolved, receipt, raw, lock):
    output = bundle/"output"
    directory = output/"reports/route"
    plan_sha = read_json(bundle/"plan.json")["plan_sha256"]
    state = native_state(output, plan_sha, receipt)
    base.update(flow_status="ROUTED", final_netlist_sha256=state["files"]["postroute.v"]["sha256"],
                final_state=state)
    base["gates"]["execution"] = stage_markers(raw, receipt, plan)
    proof = exact_original_proof(owner, bundle, protocol, resolved, lock)
    base["gates"]["function"] = proof
    with consumption_clock(owner.store, owner.limits["consume_s"]) as cutoff:
        gates = base["gates"]
        missing = []
        failed = []

        def gate(name, action):
            try:
                result = action()
                gates[name] = result
                if result["status"] == "FAILED" or result.get("failed_checks"):
                    failed.append(name)
                if result["status"] not in ("FAILED", "PASS"):
                    missing.append(name)
                return result
            except (ValueError, OSError, KeyError, IndexError) as error:
                gates[name] = {"status": "INCOMPLETE_EVIDENCE", "cause": str(error)}
                missing.append(name)
                return None

        def semantic():
            result = stage_constraints(bundle, plan, protocol, ("import", "place", "cts", "route"))
            base["constraint_parity"] = store_evidence(owner.root, "CONSTRAINT_PARITY.json", result)
            return {"status": result["status"], "evidence": base["constraint_parity"]}

        def extraction():
            result = rc_coverage(output, state, plan)
            base["rc_evidence"] = store_evidence(owner.root, "FINAL_RC_EVIDENCE.json", result)
            return {"status": result["status"], "evidence": base["rc_evidence"]}

        gate("constraint_parity", semantic)
        if plan.get("runtime_pad_pitch"):
            gate("runtime_pad_pitch", lambda: runtime_pad_pitch_evidence(bundle, plan, raw))
        gate("extracted_timing", extraction)
        def clock_sinks():
            original = cts_evidence(bundle, plan, protocol, final=True)
            if not plan.get("live_reports"):
                return original
            from .live_reports import post_cts_clock_measurements, timed_sinks
            post_cts = cts_evidence(bundle, plan, protocol, final=False)
            traced = timed_sinks(output, "route", original, raw)
            traced_cts = timed_sinks(output, "cts", post_cts, raw)
            cts_timing = post_cts_clock_measurements(output)
            for sense, summary in cts_timing["corners"].items():
                per_sink = traced_cts["per_sink_timing_summary"][sense]
                for field in ("min_insertion_ps","max_insertion_ps"):
                    a, b = Decimal(summary[field]), Decimal(per_sink[field])
                    precision = (Decimal(1).scaleb(a.as_tuple().exponent)+Decimal(1).scaleb(b.as_tuple().exponent))/2
                    require(abs(a-b) <= precision, "Post-CTS sink insertion delay disagrees with the native skew group")
            return {"status": "PASS" if traced["status"] == traced_cts["status"] == post_cts["status"] == "PASS" else "FAILED",
                    "final": traced, "post_cts": traced_cts, "post_cts_measurements": cts_timing}
        gate("cts_native_coverage", clock_sinks)
        gate("native_settings", lambda: {"status": "PASS", "settings": check_settings(raw, bundle/"run.tcl", {
            "power_grid_mode": "bound_def" if plan.get("bound_power_grid") else "original_rules_ring_stripe_core_pin_v1",
            "settings": {"cts_buffers": plan["cts_buffers"], "cts_inverters": plan["cts_inverters"]}},
            prefix="av", final_extraction=True)})

        def timing():
            source = Path(plan["source_sdc"]["path"]).read_text()
            reset = parse_sdc(source).exceptions
            ports = protocol["equivalence_contract"]["ports"]
            inputs = port_bits([port for port in ports if port["direction"] == "in"])
            outputs = port_bits([port for port in ports if port["direction"] == "out"])
            sinks = {native.split_tcl_list(row)[0] for row in
                     (directory/"cts_sinks.tcllist").read_text().splitlines() if row}
            data = {pin.rsplit("/", 1)[0] + "/D" for pin in sinks}
            modes = [native.split_tcl_list(line) for line in (directory/"analysis_modes.tcllist").read_text().splitlines()]
            require(len(modes) == 2 and [row[:2] for row in modes] == [["setup", "setup"], ["hold", "hold"]]
                    and all(len(row) == 3 and row[2].lower() in ("0.001ns", "0.001000ns", "1ps") for row in modes),
                    "Native per-mode timing coverage was not acquired in the frozen units")
            coverage = {mode: analysis_coverage((directory/f"analysis_coverage_{mode}.rpt").read_text(),
                                                reset, mode=mode, outputs=outputs, data_pins=data)
                        for mode in ("setup", "hold")}
            warnings = timing_warnings((directory/"timing_coverage.rpt").read_text(), inputs, reset)
            constants = {pin for result in coverage.values() for pin in result["constant_async_pins"]}
            unconstrained = unconstrained_paths((directory/"unconstrained_paths.rpt").read_text(), reset,
                                                constants, sinks)
            precision = dict(native.split_tcl_list(row) for row in
                             (directory/"full_precision_wns.tcllist").read_text().splitlines() if row)
            results = {}
            for check, edge in (("setup", "late"), ("hold", "early")):
                internal = coverage[check]["checks"][check]
                io = coverage[check]["checks"]["external_delay_"+edge]
                count = {key: internal[key] + io[key] for key in ("total", "met", "violated", "untested")}
                results[check] = timing_metric((directory/(check+"_summary.rpt")).read_text(),
                                               precision[check], check, count)
            base["metrics"]["timing"] = results
            coverage_failed = any(result["unresolved_untested"] or any(row["violated"] for row in result["checks"].values())
                                  for result in coverage.values())
            failed = (any(row["status"] == "FAILED" for row in results.values()) or warnings["violations"]
                      or unconstrained["violations"] or coverage_failed)
            return {"status": "FAILED" if failed else "PASS", "timing": results, "coverage": coverage,
                    "native_assertion_checks": warnings, "unconstrained_paths": unconstrained}

        def electrical():
            scope = native.derive_electrical_applicability(resolved["libraries"], plan["source_sdc"]["path"])
            checks = {kind: electrical_check((directory/(kind+"_all.rpt")).read_text(),
                      (directory/(kind+".rpt")).read_text(), kind, scope["checks"][kind])
                      for kind in ("max_transition", "max_capacitance", "max_fanout")}
            return {"status": "FAILED" if any(r["violations"] for r in checks.values()) else "PASS", "checks": checks}

        def physical():
            def live_congestion():
                from .live_reports import nano_overflow
                map_ref = state["files"]["reports/route/nanoroute_gcells.rpt"]
                require(raw.splitlines().count("AV_LIVE_NANOROUTE_MAP "+plan_sha+" "+map_ref["sha256"]) == 1,
                        "Live NanoRoute map does not belong to the current native invocation")
                data = nano_overflow(verified(map_ref).read_text(), verified(state["files"]["postroute.def"]).read_text())
                database_map = state["files"]["postroute.db/aes.route.congmap.gz"]
                verified(database_map)
                return dict(data, full_map=map_ref, native_db_map=database_map, final_marker=state["marker"])
            result = routed_checks(directory, live_congestion if plan.get("live_reports") else None)
            if "routing" not in result["unresolved_checks"]:
                base["metrics"]["wire"] = result["checks"]["routing"]
            return result

        def actual_layers():
            vias, definitions = scope_source_vias(plan["platform"]["lefs"])
            result = native.parse_def_layers((output/"postroute.def").read_text(), {"via_layers": vias}, top="aes")
            return {"status": "PASS", "actual_geometry": result, "source_via_definition_sources": definitions}

        def area():
            measured = area_and_cells(directory, plan, resolved)
            geometry = native.parse_geometry((directory/"geometry_and_pins.tcllist").read_text(),
                                              plan["geometry"], public_ports=port_bits(protocol["equivalence_contract"]["ports"]))
            measured["geometry"] = geometry
            measured["utilization_from_coordinate_areas"] = measured["coordinate_cell_area"]/geometry["core_area"]
            base["metrics"]["area"] = measured
            return {"status": "PASS", "instance_table": measured["cell_table"]}

        for name, action in (("timing", timing), ("electrical", electrical), ("placement_and_routing", physical),
                             ("actual_routing_layers", actual_layers),
                             ("power_connectivity", lambda: supply_connectivity(
                                 directory, trim_expected=bool(plan.get("power_end_trim")),
                                 routed_supplies=plan["required_supplies"] if plan.get("live_reports") else ())),
                             ("area", area)):
            gate(name, action)
        for ref in platform_refs(protocol):
            verified(ref)
        for ref in state["files"].values():
            verified(ref)
        disposition = "PASS"
        if proof["status"] == "TIMEOUT":
            disposition = "TIMEOUT"
        elif proof["status"] != "PASS_PROVEN":
            cause = (proof.get("diagnostic") or {}).get("cause", "")
            disposition = "FAILED_FUNCTION" if "INEQUIVALENCE" in cause else "UNKNOWN_FORMAL"
        elif missing:
            disposition = "BLOCKED_CONSTRAINT_PARITY" if gates["constraint_parity"]["status"] == "BLOCKED_CONSTRAINT_PARITY" else "INCOMPLETE_EVIDENCE"
        elif failed:
            disposition = "FAILED_CONSTRAINTS"
        base.update(validation_status=disposition, unresolved_gates=missing, failed_gates=failed,
                    design_meets_frozen_constraints=True if disposition == "PASS" else
                        False if disposition in ("FAILED_CONSTRAINTS", "FAILED_FUNCTION") else None)
        paths = [p for p in owner.root.rglob("*") if p.is_file() and not p.is_symlink()
                 and not any(key in p.parts for key in ("runtime_home", "tmp", "acceptance"))
                 and p.name not in ("controller.lock", "campaign.sqlite3", "campaign.sqlite3-wal", "campaign.sqlite3-shm", "status.json")]
        evidence = [file_ref(p, logical_path=p.relative_to(owner.root).as_posix()) for p in sorted(paths)]
        base["acceptance"] = acceptance_record(owner.store, base, evidence, cutoff)
