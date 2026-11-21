"""Plan and materialize an exact single-winner native bundle."""

from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import re

from R9.native.scientific import technology
from auto_vlsi.common import ContractError, check_ref, durable_bytes, file_ref, identity, read_json, write_json
from auto_vlsi.native import unique_refs
from auto_vlsi.proof import _quote

from .physical_plan import derive_geometry
from .winner_input import (
    EVIDENCE_REVISION, LOCKED, LOCK_SCHEMA, PARENT, RECIPE, RECIPE_CODE, RTL_ID, TRIAL, pinned, require, same_bytes,
)

PLAN_SCHEMA = "auto_vlsi.single_winner_physical_plan.v1"
PACKAGE = Path(__file__).resolve().parent
TEMPLATE_VERSION = "winner_13"
BASE_TEMPLATES = PACKAGE/"prepared/templates_06"
OVERLAY = PACKAGE/"prepared/winner_templates_01"
SYNTHESIS = f"jobs/{TRIAL}/genus/native"
CLOCK_CELL = {"buffer": r"BUFx[\w.]+_ASAP7_75t_L", "inverter": r"CKINVDCx[\w.]+_ASAP7_75t_L"}
NATIVE_BUILDS = {"21.16": "21.16-s078_1", "21.18": "21.18-s099_1", "19.10": "19.10-p002_1"}


def innovus_install(release):
    root = Path("/tools/cadence/INNOVUS191") if release == "19.10" else Path("/tools/cadence/INNOVUS")/release
    environment = {}
    if release == "21.18":
        environment["OA_HOME"] = str(root/"oa_v22.60.087")
    elif release == "19.10":
        oa = root/"oa_v22.60.012"
        oa_lib = oa/"lib/linux_rhel60_64/opt"
        tool_lib = root/"tools.lnx86/lib/64bit"
        environment = {"OA_HOME": str(oa), "LD_LIBRARY_PATH": f"{oa_lib}:{tool_lib}"}
    return {"build": NATIVE_BUILDS[release], "launcher": root/"bin/innovus",
            "engine": root/"tools.lnx86/innovus/bin/64bit/innovus",
            "environment": environment}


def nominal_pad_pitch_policy(track_policy):
    pad = track_policy["native_layer_inventory"]["Pad"]
    dbu = track_policy["def_dbu_per_coordinate_micron"]
    original = Decimal(pad["pitch_x"])
    target = Decimal(track_policy["replacement"][0]["step"])
    require(original == Decimal(pad["pitch_y"])
            and target == Decimal(track_policy["replacement"][1]["step"])
            and target > original and original * dbu == int(original * dbu)
            and target * dbu == int(target * dbu), "Pad nominal pitch is not bound to both axes and native DBU")
    docs = Path("/tools/cadence/INNOVUS/21.18/doc")
    sources = ("innovusDBAref/dbGetLayerByName.html", "innovusDBAref/dbLayerWirePitch.html",
               "innovusDBAref/dbSetLayerWirePitch.html", "TCRcom/eval_legacy.html")
    return {"layer": "Pad", "source_pitch": str(original), "target_pitch": str(target),
            "dbu_per_coordinate_micron": dbu, "source_pitch_dbu": int(original * dbu),
            "target_pitch_dbu": int(target * dbu), "setter_argument_unit": "DBU",
            "installed_interfaces": [file_ref(docs/name) for name in sources]}


def verified(reference):
    path = Path(reference["path"])
    require(path.is_file() and file_ref(path) == reference, "Native bound input differs: " + str(path))
    return path


def platform_refs(protocol):
    platform = protocol["platform"]
    return (platform["lefs"] + platform["libraries"] +
            [platform["layer_map"], platform["model_loader"], platform["qrc"]] +
            protocol["proof_profile"]["models"])


def bind_native(lock, staged):
    """Use archived native paths as explicit roots and verify the same retained bytes."""
    require(lock["schema_version"] == LOCK_SCHEMA and lock["evidence_revision"] == EVIDENCE_REVISION
            and lock["parent_campaign"] == PARENT and lock["winner_trial_id"] == TRIAL
            and lock["recipe"] == RECIPE and lock["recipe_code"] == RECIPE_CODE and lock["rtl_identity"] == RTL_ID,
            "Winner lock has an unexpected design identity")
    native_parent = Path(lock["native_parent_root"])
    staged = Path(staged).resolve()
    mapped = pinned(staged/"mapped_netlist.v", "mapped_netlist.v")
    sdc = pinned(staged/"final.sdc", "final.sdc")
    for name in ("WINNER.json", "c1_certificate.json", "c2_certificate.json"):
        pinned(staged/name, name)
    seal = file_ref(native_parent/"sealed_result.json")
    db = file_ref(native_parent/"campaign.sqlite3")
    protocol_ref = file_ref(native_parent/"protocol.json")
    for actual, expected in ((seal, lock["parent_seal"]), (db, lock["parent_database"]),
                             (protocol_ref, lock["parent_protocol"])):
        require(same_bytes(actual, expected), "Retained native parent differs from the verified evidence")
    protocol = read_json(protocol_ref["path"])
    require(identity("auto_vlsi.protocol.v1", protocol) == lock["parent_protocol_identity"]
            and protocol["original_sources"] == lock["original_sources"]
            and protocol["platform"] == lock["platform"] and protocol["proof_profile"]["models"] == lock["models"],
            "Retained native protocol differs from the winner lock")
    verified_artifacts = {}
    for logical, archived in lock["native_relative_bindings"].items():
        path = Path(archived["path"])
        require(path == native_parent/logical and path.is_relative_to(native_parent) and ".." not in path.parts,
                "Archived native path does not resolve under its explicit parent")
        verified(archived)
        verified_artifacts[logical] = archived
    for name, saved in (("final.v", mapped), ("final.sdc", sdc)):
        require(same_bytes(saved, verified_artifacts[f"{SYNTHESIS}/{name}"]),
                "Staged physical input differs from accepted Genus output")
    original_root = Path(lock["original_native_root"])
    require(original_root == native_parent/"inputs/original", "Unexpected original source root")
    original_refs = []
    for ref in lock["original_sources"]["files"]:
        path = check_ref(original_root, ref)
        original_refs.append(file_ref(path))
    for ref in platform_refs(protocol):
        verified(ref)
    return protocol, verified_artifacts, original_refs, [seal, db, protocol_ref]


def derived_geometry(protocol, leaf):
    lvt = [ref["path"] for ref in protocol["platform"]["lefs"] if "_L_4x_" in Path(ref["path"]).name]
    require(len(lvt) == 1, "Selected LVT cell LEF is ambiguous")
    plan = derive_geometry(leaf, lvt[0], protocol["platform"]["lefs"][0]["path"],
                           protocol["equivalence_contract"]["ports"])
    basis = plan["basis"]
    basis["winner_lef_coordinate_area_decimal"] = basis.pop("baseline_lef_coordinate_area_decimal")
    basis["winner_leaf_count"] = basis.pop("baseline_leaf_count")
    basis["nominal_winner_utilization"] = basis.pop("nominal_baseline_utilization")
    basis["coordinates"] = "Original LEF coordinate microns and their square, without scale inference"
    return plan


def liberty_tables(protocol):
    libraries = [ref["path"] for ref in protocol["proof_profile"]["models"]]
    lefs = [ref["path"] for ref in protocol["platform"]["lefs"]]
    return {"libraries": libraries, "tables": {
        "liberty": technology.liberty_cell_areas(libraries),
        "lef": technology.lef_cell_areas(lefs),
    }}


def compatibility_sdc(path):
    """Only the two pinned Genus unit commands are moved to the Innovus unit setup."""
    raw = Path(path).read_bytes()
    patterns = (b"set_units -capacitance 1fF", b"set_units -time 1ps")
    stripped = []
    for line in raw.splitlines(keepends=True):
        if line.strip().startswith(b"set_units"):
            stripped.append(line.strip())
    require(tuple(stripped) == patterns, "Unexpected source SDC unit commands")
    return b"".join(line for line in raw.splitlines(keepends=True) if line.strip() not in patterns)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ContractError("Winner template base changed at a required transformation: " + old[:120])
    return text.replace(old, new, 1)


def native_template(phase="final", *, live_reports=False):
    text = (BASE_TEMPLATES/"run.tcl").read_text()
    edits = [
        ("# Matched post-lock physical confirmation; no synthesis or OpenAccess operation.",
         "# Single locked winner physical validation. Derived from templates_06."),
        ("source [file join $av_bundle inputs.tcl]",
         "source [file join $av_bundle inputs.tcl]\nsource [file join $av_bundle winner_observe.tcl]"),
        ("        write_db [file join $av(out) import.db]",
         "        av_winner_semantics import\n        av_layer_inventory\n        av_set_pad_nominal_pitch\n        write_db [file join $av(out) import.db]"),
        ("    uplevel 1 $body\n    foreach binding",
         "    uplevel 1 $body\n    av_verify_pad_nominal_pitch $stage\n    foreach binding"),
        ("        check_pin_assignment -out_file",
         "        av_verify_pad_nominal_pitch pin_assignment\n        check_pin_assignment -out_file"),
        ("        av_set generate_special_via_ignore_rule_enclosure false\n        if",
         "        av_track_table original\n        av_set generate_special_via_ignore_rule_enclosure false\n        if"),
        ('        if {$av(power_grid_mode) eq "bound_def"} {\n'
         '            read_def $av(power_grid_def) -special_nets\n'
         '        } else {\n'
         '            source [file join $av_bundle power_grid.tcl]\n'
         '        }',
         '        if {$av(phase) ne "geometry"} {\n'
         '            av_apply_track_policy\n'
         '            if {$av(power_grid_mode) eq "bound_def"} {\n'
         '                av_replay_power_grid\n'
         '            } else {\n'
         '                source [file join $av_bundle power_grid.tcl]\n'
         '            }\n'
         '        }'),
        ('proc av_connect_power {} {\n    route_special',
         'proc av_connect_power {} {\n    global av\n'
         '    if {$av(power_grid_mode) eq "bound_def"} {\n'
         '        av_bind_supply_pins\n'
         '        return\n'
         '    }\n'
         '    route_special'),
        ('        create_basic_path_groups -expanded\n    }\n    av_stage place',
         '        create_basic_path_groups -expanded\n'
         '        write_def [file join $av(out) floorplan.def] -routing\n    }\n'
         '    if {$av(phase) eq "geometry"} {puts "AV_WINNER_GEOMETRY_COMPLETE"; return}\n'
         '    if {$av(phase) eq "pdn"} {av_cts_api_probe; puts "AV_WINNER_PDN_PROBE_COMPLETE"; return}\n'
         '    av_stage place'),
        ('        set_propagated_clock [all_clocks]',
         '        set_interactive_constraint_modes [list AV_FUNCTIONAL]\n'
         '        av_restore_clock_source_latency\n'
         '        set_propagated_clock [all_clocks]'),
        ('        av_reports cts -post_cts\n    }\n    av_stage route',
         '        av_reports cts -post_cts\n        av_cts_sinks [file join $av(out) cts_sinks.tcllist]\n'
         '        if {$av(phase) eq "qualify"} {av_final_timing [file join $av(out) reports cts]}\n    }\n'
         '    if {$av(phase) eq "qualify"} {puts "AV_WINNER_CTS_PROBE_COMPLETE"; return}\n'
         '    av_stage route'),
        ('    av_geometry\n    write_sdc -view AV_TT',
         '    av_geometry\n    av_winner_semantics $stage\n    write_sdc -view AV_TT'),
        ('    report_analysis_coverage -view AV_TT -verbose {met violated untested} > [file join $directory analysis_coverage.rpt]',
         '    if {$stage eq "place"} {\n'
         '        report_analysis_coverage -view AV_TT -verbose {met violated untested} > [file join $directory analysis_coverage.rpt]\n'
         '    } else {\n'
         '        av_analysis_coverage $directory\n'
         '    }'),
        ('        av_reports route -post_route',
         '        av_trim_power_ends route\n        av_extract_final\n        av_reports route -post_route\n'
         '        av_cts_sinks [file join $av(out) reports route cts_sinks.tcllist]'),
        ('        av_reports place -pre_cts',
         '        av_trim_power_ends place\n        av_reports place -pre_cts'),
        ('        av_reports cts -post_cts',
         '        av_trim_power_ends cts\n        av_reports cts -post_cts'),
        ('    check_connectivity -type all -out_file [file join $directory connectivity.rpt]',
         '    if {$stage eq "route"} {\n'
         '        check_connectivity -type all -error 100000 -warning 100000 -out_file [file join $directory connectivity.rpt]\n'
         '    } else {\n'
         '        check_connectivity -type all -out_file [file join $directory connectivity.rpt]\n'
         '    }\n'
         '    av_check_power [file join $directory pg_connectivity.rpt]\n'
         '    av_pg_inventory $directory'),
        ('    check_drc -check_only all -out_file [file join $directory geometry.rpt]',
         '    if {$stage eq "route"} {\n'
         '        check_drc -check_only all -limit 100000 -out_file [file join $directory geometry.rpt]\n'
         '    } else {\n'
         '        check_drc -check_only all -out_file [file join $directory geometry.rpt]\n'
         '    }'),
        ('    time_design $timing_stage -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000',
         '    if {$stage eq "route"} {av_final_timing $directory} else {\n'
         '        time_design $timing_stage -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000\n'
         '    }'),
        ('        time_design $timing_stage -hold -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000',
         '        if {$stage ne "route"} {time_design $timing_stage -hold -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000}'),
        ('        write_db [file join $av(out) postroute.db]',
         '        av_final_rc_readback\n        write_db [file join $av(out) postroute.db]\n        av_final_identity'),
        ('        write_netlist [file join $av(out) postroute_pg.v] -include_pg_ports',
         '        write_netlist [file join $av(out) postroute_pg.v] -include_pg'),
    ]
    for old, new in edits:
        text = replace_once(text, old, new)
    if live_reports:
        text = replace_once(text, 'source [file join $av_bundle winner_observe.tcl]',
                            'source [file join $av_bundle winner_observe.tcl]\nsource [file join $av_bundle live_route_reports.tcl]')
        text = replace_once(text, '        av_cts_sinks [file join $av(out) cts_sinks.tcllist]',
                            '        av_cts_sinks [file join $av(out) cts_sinks.tcllist]\n        av_live_clock_report cts')
        text = replace_once(text, '        av_final_rc_readback\n        write_db',
                            '        av_final_rc_readback\n        av_live_clock_report route\n        av_live_congestion\n        write_db')
    if phase == "qualify":
        head, tail = text.split("    av_stage route {", 1)
        text = head + "}\n\n" + tail[tail.index("if {[catch {av_main}"):]
    return text.encode("utf-8")


def native_power_grid():
    text = (BASE_TEMPLATES/"power_grid.tcl").read_text()
    # The documented grid option snaps the centerlines without a DRC waiver.
    text = replace_once(text, "-offset 1.728 -center 0", "-offset 1.728 -center 0 -snap_wire_center_to_grid grid")
    text = replace_once(text, "-start_from left -start_offset 1.908", "-start_from left -start_offset 1.908 -snap_wire_center_to_grid grid")
    text = replace_once(text, "-start_from bottom -start_offset 2.46", "-start_from bottom -start_offset 2.46 -snap_wire_center_to_grid grid")
    old = (
        "route_special -nets {DVDD DVSS} -connect {core_pin floating_stripe} \\\n"
        "    -allow_jogging 1 -allow_layer_change 1 \\\n"
        "    -core_pin_target {ring stripe} -floating_stripe_target {ring stripe followpin} \\\n"
        "    -crossover_via_layer_range {M1 M7} -target_via_layer_range {M1 M7}"
    )
    new = """route_special -nets {DVDD DVSS} -connect {core_pin} -allow_jogging 0 -allow_layer_change 1 -core_pin_target {stripe} -layer_change_range {M1 M3} -crossover_via_layer_range {M1 M3} -target_via_layer_range {M1 M3}
route_special -nets {DVDD DVSS} -connect {floating_stripe} -allow_jogging 1 -allow_layer_change 1 -floating_stripe_target {ring stripe} -layer_change_range {M3 M5} -crossover_via_layer_range {M3 M5} -target_via_layer_range {M3 M5}"""
    text = replace_once(text, old, "av_bind_supply_pins\n" + new)
    return text.encode("utf-8")


def qualification_contract(plan):
    fields = ("parent_campaign", "winner_trial_id", "rtl_identity", "netlist", "source_sdc",
              "sdc_translation", "geometry", "platform", "cts_buffers", "cts_inverters", "track_policy",
              "signal_route_layers", "power_route_layers", "via_cut_layers", "required_supplies", "view",
              "rc_corner", "native_build", "native_release", "native_cpus", "template_version", "track_policy_command",
              "bound_power_grid", "runtime_pad_pitch", "power_end_trim", "clock_source_latency_policy")
    frozen = {field: plan[field] for field in fields}
    for field in ("netlist", "source_sdc"):
        frozen[field] = {k: plan[field][k] for k in ("bytes", "sha256")}
    frozen["templates"] = {
        "flow": sha256(native_template("final", live_reports=bool(plan.get("live_reports")))).hexdigest(),
        "power": sha256(native_power_grid()).hexdigest(),
        "mmmc": file_ref(BASE_TEMPLATES/"mmmc.tcl")["sha256"],
        "overlay": plan["overlay"]["sha256"],
    }
    if plan.get("live_reports"):
        frozen["live_reports"] = dict(plan["live_reports"], script={
            key:plan["live_reports"]["script"][key] for key in ("sha256","bytes")})
    return identity("auto_vlsi.winner_qualification_contract.v1", frozen)


def make_plan(lock, protocol, native, original_refs, parent_refs, staged, resolved, phase, track_policy=None,
              *, innovus_release="21.16", power_grid_context=None, nominal_pad_pitch=False, trim_power_ends=False):
    source_sdc = file_ref(staged/"final.sdc")
    functional = {name for _, name in resolved["tables"]["liberty"]}
    cts = {role: sorted(cell for cell in functional if re.fullmatch(rule, cell))
           for role, rule in CLOCK_CELL.items()}
    require(all(cts.values()) and not protocol["cell_policy"]["dont_use_cells"],
            "CTS cell policy has no exact qualified LVT inventory")
    geometry = derived_geometry(protocol, native[f"{SYNTHESIS}/leaf_cells.tsv"]["path"])
    require(len(geometry["pins"]) == lock["public_signal_bits"], "Physical plan has the wrong public interface")
    refs = unique_refs(parent_refs + original_refs + list(native.values()) + platform_refs(protocol) +
                       [source_sdc, file_ref(staged/"mapped_netlist.v")])
    plan = {
        "schema_version": PLAN_SCHEMA, "role": "locked_winner", "designs": 1, "phase": phase,
        "parent_campaign": PARENT, "winner_trial_id": TRIAL, "recipe_code": RECIPE_CODE,
        "rtl_identity": RTL_ID, "implementation_revision": lock["implementation_revision"],
        "netlist": file_ref(staged/"mapped_netlist.v"), "source_sdc": source_sdc,
        "sdc_translation": {"native_time_ps": 1, "native_capacitance_fF": 1,
                            "removed_source_commands": ["set_units -capacitance 1fF", "set_units -time 1ps"],
                            "native_command": "set_library_unit -time 1ps -cap 1ff"},
        "platform": protocol["platform"], "geometry": geometry, "cts_buffers": cts["buffer"],
        "cts_inverters": cts["inverter"], "track_policy": track_policy,
        "signal_route_layers": ["M2", "M7"], "power_route_layers": ["M1", "M7"],
        "via_cut_layers": ["V1", "V6"], "required_supplies": ["DVDD", "DVSS"],
        "view": "AV_TT", "rc_corner": "AV_RC_TYP_4X", "native_build": NATIVE_BUILDS[innovus_release],
        "native_release": innovus_release,
        "native_cpus": 2, "source_inputs": refs, "template_version": TEMPLATE_VERSION,
        "base_template": file_ref(BASE_TEMPLATES/"run.tcl"), "overlay": file_ref(OVERLAY/"winner_observe.tcl"),
        "power_grid_policy": "Grid-snapped rings/stripes; row rail targets are M3 stripes, separately connected to rings.",
        "track_policy_command": "Incremental add_tracks with a preferred Pad width/pitch pattern and orthogonal explicit pitch",
        "site_units": "Original LEF coordinate microns", "original_physical_run": "NOT_REQUESTED",
        "bound_power_grid": None, "runtime_pad_pitch": None, "power_end_trim": None,
        "netlist_export_policy": {
            "logical": "write_netlist postroute.v",
            "physical_pg": "write_netlist postroute_pg.v -include_pg",
            "scope": "Default logical export for unrestricted C2; reconcile the actual physical-only instance inventory.",
        },
    }
    if track_policy:
        from .winner_tracks import verify_policy
        verify_policy(track_policy, plan)
        if track_policy.get("variant") == "restrict_unused_pad":
            plan["track_policy_command"] = "Delete only generated Pad tracks. Retain the source layer and lower tracks."
        elif innovus_release == "19.10":
            plan["track_policy_command"] = "Replace only the two generated Pad track sets using explicit create_tracks."
    if power_grid_context is not None:
        require(phase != "geometry" and track_policy and track_policy.get("variant", "width_pitch") == "width_pitch",
                "A supply replay requires the retained rule-derived legal Pad tracks")
        from .winner_validation import bind_power_grid
        binding = bind_power_grid(power_grid_context, plan)
        plan["bound_power_grid"] = binding
        plan["source_inputs"] = unique_refs(refs + [binding["def"]] + binding["evidence"])
        plan["power_grid_policy"] = "Read the exact same-winner supply geometry and independently recheck it."
    if nominal_pad_pitch:
        require(innovus_release == "21.18" and phase != "geometry" and track_policy
                and track_policy.get("variant", "width_pitch") == "width_pitch",
                "Nominal Pad pitch requires the documented 21.18 interface and verified replacement tracks")
        pad_pitch = nominal_pad_pitch_policy(track_policy)
        plan["runtime_pad_pitch"] = pad_pitch
        plan["source_inputs"] = unique_refs(plan["source_inputs"] + pad_pitch["installed_interfaces"])
    if trim_power_ends:
        require(nominal_pad_pitch and power_grid_context is None,
                "M1 end trimming requires the verified 21.18 layer correction and native PG regeneration")
        docs = Path("/tools/cadence/INNOVUS/21.18/doc/TCRcom")
        interfaces = [file_ref(docs/name) for name in (
            "edit_trim_routes.html", "check_connectivity.html", "check_drc.html", "group_path.html",
            "write_netlist.html", "write_parasitics.html", "read_parasitics.html", "extract_rc.html",
            "report_annotated_parasitics.html", "report_timing_summary.html",
            "report_analysis_coverage.html", "timing_Category_Attributes.html", "reset_clock_latency.html")]
        plan["power_end_trim"] = {
            "command": "edit_trim_routes -nets {DVDD DVSS} -layers {M1}",
            "stages": ["place", "cts", "route"],
            "scope": "Native trimming on the supply nets and M1 after each PG connection update.",
            "installed_interfaces": interfaces,
        }
        plan["source_inputs"] = unique_refs(plan["source_inputs"] + interfaces)
    plan["clock_source_latency_policy"] = {
        "source_latency_ps": 0,
        "clock": "primary", "root_port": "clk",
        "action": "Reset the exact CCOpt-generated source assertion before post-CTS timing optimization.",
        "preserve_propagation": True,
    }
    return plan


def materialize_bundle(directory, plan):
    directory = Path(directory).resolve()
    if (directory/"plan.json").is_file():
        stored = read_json(directory/"plan.json")
        require(stored["plan"] == plan, "Resumed winner bundle differs from the frozen plan")
        for ref in stored["files"]:
            verified(ref)
        return stored["plan_sha256"], stored["files"] + [file_ref(directory/"plan.json")]
    directory.mkdir(parents=True, exist_ok=False)
    emitted = directory/"winner_compat.sdc"
    durable_bytes(emitted, compatibility_sdc(plan["source_sdc"]["path"]))
    plan_sha = identity(PLAN_SCHEMA, plan)
    geometry = plan["geometry"]
    power_grid = plan["bound_power_grid"]
    pad_pitch = plan["runtime_pad_pitch"] or {}
    scalar = {
        "top": "aes", "port_count": len(geometry["pins"]), "expected_version": plan["native_build"],
        "innovus_release": plan["native_release"],
        "plan_sha256": plan_sha, "site": geometry["geometry"]["site"],
        "phase": plan["phase"], "power_grid_mode": "bound_def" if power_grid else "original_rules_ring_stripe_core_pin_v1",
        "power_grid_def": power_grid["def"]["path"] if power_grid else "",
        "trim_power_ends": int(plan["power_end_trim"] is not None),
        "manufacturing_grid": geometry["basis"]["grid"],
        "mapped_netlist": plan["netlist"]["path"], "emitted_sdc": emitted,
        "QRC": plan["platform"]["qrc"]["path"], "rc_corner": plan["rc_corner"],
        "pad_rule_width": (plan["track_policy"] or {}).get("min_width", ""),
        "pad_pitch_target": pad_pitch.get("target_pitch", ""),
        "pad_pitch_source_dbu": pad_pitch.get("source_pitch_dbu", ""),
        "pad_pitch_target_dbu": pad_pitch.get("target_pitch_dbu", ""),
        "pad_pitch_dbu_per_micron": pad_pitch.get("dbu_per_coordinate_micron", ""),
        "track_variant": (plan["track_policy"] or {}).get("variant", "width_pitch"),
    }
    lists = {key: geometry["geometry"][key] for key in ("die_box", "io_box", "core_box")}
    lists.update(libs=[r["path"] for r in plan["platform"]["libraries"]],
                 lefs=[r["path"] for r in plan["platform"]["lefs"]],
                 cts_buffers=plan["cts_buffers"], cts_inverters=plan["cts_inverters"], dont_use_cells=[])
    lines = [f"set av({k}) {_quote(v)}" for k, v in scalar.items()]
    lines.extend("set av("+k+") [list "+" ".join(_quote(x) for x in v)+"]" for k, v in lists.items())
    lines.append("set av(pins) {}")
    for pin in geometry["pins"]:
        lines.append("lappend av(pins) [list "+" ".join(_quote(pin[k]) for k in ("name", "layer", "x", "y"))+"]")
    lines.append("set av(input_bindings) {}")
    # Tcl stage checks read only the actual native design/technology contract.
    # Full parent/proof provenance is separately bound by the native supervisor.
    input_bindings = [plan["netlist"], plan["source_sdc"], file_ref(emitted)] + plan["platform"]["lefs"] + plan["platform"]["libraries"] + [plan["platform"]["qrc"]]
    if power_grid:
        input_bindings.append(power_grid["def"])
    for ref in input_bindings:
        lines.append("lappend av(input_bindings) [list "+" ".join(_quote(ref[k]) for k in ("path", "sha256", "bytes"))+"]")
    lines.append("set av(track_replacement) {}")
    for row in (plan["track_policy"] or {}).get("replacement", []):
        lines.append("lappend av(track_replacement) [list "+" ".join(_quote(row[k]) for k in ("layer", "direction", "count", "start", "step"))+"]")
    durable_bytes(directory/"inputs.tcl", ("\n".join(lines)+"\n").encode("utf-8"))
    durable_bytes(directory/"run.tcl", native_template(plan["phase"], live_reports=bool(plan.get("live_reports"))))
    durable_bytes(directory/"power_grid.tcl", native_power_grid())
    durable_bytes(directory/"mmmc.tcl", (BASE_TEMPLATES/"mmmc.tcl").read_bytes())
    durable_bytes(directory/"winner_observe.tcl", (OVERLAY/"winner_observe.tcl").read_bytes())
    files = [file_ref(directory/name) for name in (
        "inputs.tcl", "run.tcl", "power_grid.tcl", "mmmc.tcl", "winner_observe.tcl", "winner_compat.sdc")]
    if plan.get("live_reports"):
        observer = verified(plan["live_reports"]["script"])
        durable_bytes(directory/"live_route_reports.tcl", observer.read_bytes())
        files.append(file_ref(directory/"live_route_reports.tcl"))
    write_json(directory/"plan.json", {"plan": plan, "plan_sha256": plan_sha, "files": files})
    return plan_sha, files + [file_ref(directory/"plan.json")]
