"""Bounded baseline-only Innovus import, tracks, units and CTS qualification."""
from decimal import Decimal
import os
from pathlib import Path
import re

from R9.physical import admission as physical
from auto_vlsi.common import ContractError, durable_bytes, file_ref, read_json, write_json
from auto_vlsi.proof import consume_native_proof
from auto_vlsi.technology_store import TechnologyStore
from .native_capability import capability_build
from .owner import PhysicalOwner
from .physical_plan import derive_geometry, prepare
from .physical_workflow import native_failure
from .settings_readback import BRANCH_SETTINGS, canonical_setting

BASELINE_SHA = "b58267b7ebddc80ebf133127affc1d86f6f0260cedc0cb4156893e1332a6d356"


def _read(reference):
    if file_ref(reference["path"]) != reference:
        raise ContractError("Physical qualification input changed")
    return Path(reference["path"]).read_text()


def technology_facts(platform):
    rows = []
    for reference in platform["lefs"]:
        text = _read(reference)
        units = re.findall(r"(?m)^\s*DATABASE\s+MICRONS\s+(\d+)\s*;", text)
        grid = re.findall(r"(?m)^\s*MANUFACTURINGGRID\s+(\S+)\s*;", text)
        m10 = re.findall(r"(?ms)^[ \t]*LAYER[ \t]+M10[ \t]*\n(.*?)^[ \t]*END[ \t]+M10[ \t]*$", text)
        rows.append({"lef": reference, "database_microns": units, "manufacturing_grid": grid,
                     "M10_source_rules": m10})
    return {"loaded_lef_order": rows, "liberties": platform["libraries"], "qrc": platform["qrc"]}


def _substitute(text, old, new):
    if text.count(old) != 1:
        raise ContractError("Qualification instrumentation anchor changed")
    return text.replace(old, new)


def _instrumented_templates(package, target, *, through_cts):
    source = package/"prepared/templates_06"
    run = (source/"run.tcl").read_text()
    power = (source/"power_grid.tcl").read_text()
    anchor = "        init_design\n"
    run = _substitute(run, anchor, anchor+'        puts [list AV_IMPORT_UNITS time [get_time_unit] capacitance [get_capacitance_unit]]\n')
    anchor = "        create_floorplan -site $av(site) -no_snap_to_grid -box_size [concat $av(die_box) $av(io_box) $av(core_box)]\n"
    run = _substitute(run, anchor, '        puts {AV_PROBE_COMMAND create_floorplan}\n'+anchor+
        '        puts {AV_PROBE_COMMAND report_tracks}\n        report_tracks > [file join $av(out) generated_tracks.def]\n')
    for cmd in ("add_rings", "add_stripes", "route_special"):
        power = re.sub(r"(?m)^"+cmd+r" ", "puts {AV_PROBE_COMMAND "+cmd+"}\n"+cmd+" ", power)
    stop = "    av_stage route {" if through_cts else "    av_stage place {"
    run = _substitute(run, stop, '    puts AV_CONTINUATION_PHYSICAL_PROBE_COMPLETE\n    return\n'+stop)
    target.mkdir()
    for name, contents in (("run.tcl", run.encode()), ("power_grid.tcl", power.encode()),
                           ("mmmc.tcl", (source/"mmmc.tcl").read_bytes())):
        durable_bytes(target/name, contents)


def _m10_diagnostic(stdout, track_path, def_path):
    matches = [line.strip() for line in stdout.splitlines() if "IMPTR-2101" in line and "M10" in line]
    commands = list(re.finditer(r"(?m)^AV_PROBE_COMMAND (\S+)$", stdout))
    first_error = stdout.find(matches[0]) if matches else -1
    previous = [m[1] for m in commands if m.start() < first_error]
    tracks = track_path.read_text() if track_path.is_file() else ""
    generated = [line.strip() for line in tracks.splitlines() if re.search(r"\bTRACKS\b.*\bM10\b", line)]
    def_units = re.findall(r"\bUNITS\s+DISTANCE\s+MICRONS\s+(\d+)\s*;",
        def_path.read_text() if def_path.is_file() else "")
    result = {"errors": matches, "first_trigger_command": previous[-1] if previous else None,
              "reported_track_rows_M10": generated, "def_units_per_micron": def_units}
    if len(def_units) == 1:
        values = re.findall(r"\b(STEP)\s+(\d+)", "\n".join(generated))
        result["generated_step_um"] = [str(Decimal(n)/Decimal(def_units[0])) for _, n in values]
    return result


def _units(bundle, stdout, sdc):
    source = physical.sdc_constraints(sdc.read_text())
    observed_path = bundle/"output/imported.sdc"
    observations = {"source_sdc": file_ref(sdc), "readbacks": [line for line in stdout.splitlines()
                    if line.startswith(("AV_UNITS ", "AV_IMPORT_UNITS "))],
                    "units_import_warnings": [line for line in stdout.splitlines() if
                    "set_units" in line and re.search(r"(?i)skip|unsupported|ignor", line)]}
    if observed_path.is_file():
        observed = physical.sdc_constraints(observed_path.read_text())
        # The command is not supported by this Innovus import path. Native
        # time/capacitance getters must independently establish those units.
        compare = lambda c: [line for line in c if not str(line).startswith("set_units")]
        observations.update(imported_sdc=file_ref(observed_path),
                            effective_sdc_equal=compare(source)==compare(observed))
    return observations


def run(root, protocol, historical_main, docs, inherited_fd):
    root, historical_main = Path(root).resolve(), Path(historical_main).resolve()
    package = Path(__file__).parent
    sources = protocol["implementation_files"] + [file_ref(Path(physical.__file__)),
        file_ref(package.parent/"R9/physical/settings_readback.py")]
    owner = PhysicalOwner(root, protocol, os.dup(inherited_fd), sources, prequalification=True)
    outcome = {"schema_version": "auto_vlsi.continuation.physical_prequalification.v1", "status": "INCOMPLETE",
               "platform": protocol["platform"], "installed_docs": docs, "baseline_role": "historical_original_only"}
    try:
        document_commands = {command["command"] for ref in docs for command in read_json(ref["path"])["commands"]
                             if command["references"] and _read(ref)}
        if not {"report_tracks", "create_tracks", "init_design", "set_library_unit", "get_time_unit", "get_capacitance_unit"} <= document_commands:
            raise ContractError("Installed Innovus API references are incomplete")
        native = historical_main/"jobs/trial_0001/genus/native"
        netlist, sdc = native/"final.v", native/"final.sdc"
        binding_path = historical_main/"jobs/trial_0001/c2/binding.json"
        proof_receipt = historical_main/"stages/trial_0001_c2/receipt.json"
        receipt = read_json(proof_receipt)
        proof = consume_native_proof(binding_path, receipt, receipt["stdout"]["path"], campaign_id=receipt["campaign_id"])
        if (file_ref(netlist)["sha256"] != BASELINE_SHA or proof["actual_netlist"] != file_ref(netlist) or
                proof["status"] != "PASS_PROVEN"):
            raise ContractError("Physical prequalification requires the pinned complete original baseline C2")
        baseline_refs = [file_ref(binding_path), file_ref(proof_receipt), file_ref(native/"leaf_cells.tsv")]
        outcome.update(original_baseline=file_ref(netlist), original_c2=baseline_refs[:2],
                       original_technology=technology_facts(protocol["platform"]))
        write_json(root/"technology_source_facts.json", outcome["original_technology"])
        capability = file_ref(package/"capability.tcl")
        tool = owner.tools["innovus"]["path"]
        argv = [tool, "-stylus", "-no_gui", "-batch", "-abort_on_error", "-wait", "0"]
        cap = owner.execute("innovus_capability", "INNOVUS_CHECK", argv+["-files", capability["path"],
            "-log", str(root/"capability")], [capability, *docs], phase_end_elapsed_s=1800)
        if cap["state"] != "SUCCEEDED":
            failure, cause = native_failure(cap, "Innovus startup qualification")
            outcome.update(status="BLOCKED_TOOL_OR_LICENSE", native_failure=failure)
            raise ContractError(cause)
        build = capability_build(_read(cap["stdout"]))
        outcome["tool_build"] = build
        platform = protocol["platform"]
        tech = TechnologyStore(protocol["technology_store_path"]).resolve(
            [r["path"] for r in platform["libraries"]], [r["path"] for r in platform["lefs"]],
            protocol["technology_interpretation"])
        cell_lefs = [r["path"] for r in platform["lefs"] if "_L_4x_" in Path(r["path"]).name]
        if len(cell_lefs) != 1:
            raise ContractError("The original LVT site/cell LEF is ambiguous")
        geometry = derive_geometry(native/"leaf_cells.tsv", cell_lefs[0], platform["lefs"][0]["path"],
                                   protocol["equivalence_contract"]["ports"])
        outcomes = {}
        for label, through_cts in (("import_tracks", False), ("baseline_place_cts", True)):
            templates = root/("templates_"+label)
            _instrumented_templates(package, templates, through_cts=through_cts)
            bundle = root/("bundle_"+label)
            plan, inputs = prepare(bundle, template_root=templates, role="baseline", parent_refs=baseline_refs+docs,
                protocol=protocol, geometry_plan=geometry, netlist=netlist, common_sdc=sdc, native_build=build,
                functional_cells={cell for _, cell in tech["tables"]["liberty"]})
            stop = min(owner.clock.elapsed()+(3600 if through_cts else 1800), 5400 if through_cts else 1800)
            environment = {"AV_PHYSICAL_RUNTIME_READY": "1", "AV_PHYSICAL_OWNER_ID": owner.context_id,
                "AV_PHYSICAL_PLAN_SHA256": plan["sha256"],
                "AV_PHYSICAL_EXECUTION_DEADLINE": str(int(owner.clock.anchor["started_utc"]+stop))}
            phase = owner.execute(label, "PLACE_CTS_CHECK" if through_cts else "FLOORPLAN_CHECK",
                argv+["-files", str(bundle/"run.tcl"), "-log", str(root/label)], inputs,
                cwd=bundle, environment=environment, remaining_path_s=1800 if through_cts else 60,
                phase_end_elapsed_s=stop)
            raw = _read(phase["stdout"]) if phase.get("stdout") else ""
            track_path, def_path = bundle/"output/generated_tracks.def", bundle/"output/power_grid.def"
            detail = {"receipt": file_ref(root/"stages"/label/"receipt.json"),
                      "track_rules": _m10_diagnostic(raw, track_path, def_path),
                      "geometry": geometry,
                      "track_report": file_ref(track_path) if track_path.is_file() else None}
            outcomes[label] = detail
            outcome["probe_results"] = outcomes
            try:
                detail["unit_readback"] = _units(bundle, raw, sdc)
            except (OSError, ValueError) as error:
                detail["unit_readback"] = {"semantic_equality_established": False, "error": str(error)}
            if detail["track_rules"]["errors"]:
                outcome.update(status="BLOCKED_TECHNOLOGY_CONTRACT",
                    cause="Original Innovus baseline reproduced IMPTR-2101 on M10 during "+
                          str(detail["track_rules"]["first_trigger_command"]))
                break
            if phase["state"] != "SUCCEEDED" or raw.count("\nAV_CONTINUATION_PHYSICAL_PROBE_COMPLETE\n") != 1:
                failure, cause = native_failure(phase, "Bounded Innovus "+label)
                outcome.update(native_failure=failure)
                raise ContractError(cause)
            physical.clean_report(raw, "Innovus prequalification")
            physical.parse_units(raw, prefix="AV")
            physical.parse_units(raw, prefix="AV_IMPORT")
            if not detail["unit_readback"].get("effective_sdc_equal"):
                outcome["status"] = "BLOCKED_TECHNOLOGY_CONTRACT"
                raise ContractError("Native SDC round-trip did not establish unchanged full effective constraints")
            if through_cts:
                observed = {}
                for line in raw.splitlines():
                    if line.startswith("AV_SETTING "):
                        words = physical.split_tcl_list(line)
                        if words[1] in BRANCH_SETTINGS:
                            key = words[1]
                            if key in observed or canonical_setting(key, words[3]) != canonical_setting(key, words[5]):
                                raise ContractError("Independent typed CTS branch readback differs")
                            observed[key] = words[5]
                if set(observed) != BRANCH_SETTINGS:
                    raise ContractError("Native CTS branch readback is incomplete")
                detail["typed_cts_getters"] = observed
                outcome["status"] = "QUALIFIED_API_AND_TECHNOLOGY"
    except (OSError, ValueError, KeyError, TypeError) as error:
        outcome["cause"] = str(error)
    try:
        return owner.finish(outcome)
    finally:
        owner.lease.close()
