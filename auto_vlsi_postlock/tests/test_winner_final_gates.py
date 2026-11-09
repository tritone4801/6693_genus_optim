"""Focused adversarial cases for winner-only physical acceptance."""

from pathlib import Path

import pytest

from R9.physical.admission import parse_def_layers, parse_zero_check
from auto_vlsi.common import ContractError, file_ref, write_json
from auto_vlsi_postlock.settings_readback import canonical_setting
from auto_vlsi_postlock.validate_winner import stage_ok
from auto_vlsi_postlock.winner_constraints import parse_sdc, parity
from auto_vlsi_postlock.winner_final import verify_final_obligation
from auto_vlsi_postlock.winner_input import LOCKED
from auto_vlsi_postlock.winner_rc import native_state, rc_coverage, timing_metric
from auto_vlsi_postlock.winner_tracks import LAYER_COLUMNS
from auto_vlsi_postlock.winner_validation import (
    connectivity_check, placement_check, prerequisite, runtime_pad_pitch_evidence,
)


def test_native_pg_findings_are_counted_and_unwaived():
    header = "#  Command: check_connectivity -type special -check_pg_ports -error 100000 -warning 100000\n"
    details = "Net DVSS: dangling Wire at (8.640, 9.720) (8.640, 9.720) on layer: M1\n"
    report = header + details + (
        "Begin Summary\n    1 Problem(s) (IMPVFC-94): The net has dangling wire(s).\n"
        "    1 total info(s) created.\nEnd Summary\n"
    )
    assert connectivity_check(report, power_only=True)["violations"] == 1
    with pytest.raises(ContractError):
        connectivity_check(report.replace("1 total", "0 total"), power_only=True)
    with pytest.raises(ContractError):
        connectivity_check(report.replace("ports -error", "ports -ignore_dangling_wires -error"), power_only=True)
    with pytest.raises(ContractError):
        connectivity_check(report.replace("-error 100000", "-error 1"), power_only=True)


def test_native_place_reports_pin_access_findings():
    report = (
        "## Total instances with placement violations: 26\n"
        "### 26 Pin Access Violation>\n"
        "## Number of Unplaced Instances = 0\n"
    )
    assert placement_check(report)["violations"] == 26
    with pytest.raises(ContractError):
        placement_check(report.replace("violations: 26", "violations: 0"))

SOURCE = """current_design aes
create_clock -name primary -period 1000.0 -waveform {0.0 500.0} [get_ports clk]
set_clock_transition 20.0 [get_clocks primary]
set_load -pin_load 2.573 [get_ports {read_data[0]}]
set_false_path -from [get_ports reset_n] -to [list [get_pins u/SETN] [get_pins v/RESETN]]
set_false_path -from [get_ports reset_n] -to [get_pins u/SETN]
"""
PORTS = {"clk", "reset_n", "read_data[0]"}
OBJECTS = [["units", "0.001000ns", "0.001000pf"], ["clock", "AV_TT/primary", "1000"]] + [
    ["port", name] for name in sorted(PORTS)]


def parity_with(text, stage="import", propagated=False):
    return parity(parse_sdc(SOURCE), parse_sdc(text), stage=stage, objects=OBJECTS,
                  public_ports=PORTS, propagated_native=propagated,
                  endpoint_readback={"u/SETN", "v/RESETN"})


def test_sdc_collections_serialization_and_propagation():
    observed = """current_design aes
create_clock [get_ports {clk}] -name primary -period 1.000e3 -waveform {0 500.000}
set_load -max -pin_load 2.572712 [get_ports {read_data[0]}]
set_load -min -pin_load 2.573000 [get_ports {read_data[0]}]
set __coll_2 [get_pins {{u/SETN}}]
append_to_collection __coll_2 [get_pins v/RESETN]
set_false_path -from [get_ports reset_n] -to $__coll_2
set_propagated_clock [get_clocks primary]
"""
    assert parity_with(observed, "cts", True)["status"] == "PASS"
    assert parity_with(observed, "cts", False)["status"] == "MISMATCH_OR_INCOMPLETE"
    assert parity_with(observed, "import", False)["status"] == "MISMATCH_OR_INCOMPLETE"


@pytest.mark.parametrize(("old", "new"), [
    ("1000.0", "1010.0"),
    ("2.573", "2.574"),
    ("v/RESETN", "w/RESETN"),
])
def test_changed_frozen_sdc_fails(old, new):
    assert parity_with(SOURCE.replace(old, new))["status"] == "MISMATCH_OR_INCOMPLETE"


def test_native_path_group_serialization_is_separate_from_sdc_timing():
    groups = """
group_path -name in2reg -from [get_ports {clk reset_n}] -to [get_pins {u/D u/SETN v/RESETN}]
group_path -name in2out -from [get_ports {clk reset_n}] -to [get_ports {read_data[0]}]
group_path -name reg2out -from [get_pins u/CLK] -to [get_ports {read_data[0]}]
group_path -name reg2reg -from [get_pins u/CLK] -to [get_pins {u/D u/SETN v/RESETN}]
"""
    assert parity_with(SOURCE + groups, "place")["status"] == "PASS"
    assert parity_with(SOURCE + groups, "import")["status"] == "MISMATCH_OR_INCOMPLETE"
    with pytest.raises(ContractError):
        parse_sdc(SOURCE + groups.replace("-name in2reg", "-name in2reg -weight 3"))
    assert parity_with(SOURCE + groups.replace("u/CLK", "u/D"), "place")["status"] == "MISMATCH_OR_INCOMPLETE"
    changed = (SOURCE + groups).replace("1000.0", "1010.0")
    assert parity_with(changed, "place")["status"] == "MISMATCH_OR_INCOMPLETE"


@pytest.mark.parametrize("raw", ["top 100 trunk 100", "top 100 trunk 100 top 100",
                                 "top 100 trunk 100 leaf 99", "top 100 trunk NaN leaf 100"])
def test_branch_map_must_be_complete_finite_and_uniform(raw):
    with pytest.raises(ValueError):
        canonical_setting("cts_target_skew", raw)


def test_native_zero_exit_cannot_hide_m10(tmp_path):
    log = tmp_path/"stdout.log"
    log.write_text("**ERROR: (IMPTR-2101): Layer M10: Pitch is smaller than the original rule.\n")
    receipt = {"state": "SUCCEEDED", "stage_id": "native", "exit_code": 0, "stdout": file_ref(log),
               "inputs_before": [], "inputs_after": [], "remaining_owned": []}
    with pytest.raises(ContractError, match="IMPTR-2101"):
        stage_ok({"state": "SUCCEEDED", "receipt": receipt}, "fixture")


def test_rounded_negative_timing_is_failure():
    summary = "# SETUP NSIGMA WNS TNS FEP\nView : ALL * -0.000 0.000 0\n"
    result = timing_metric(summary, "-0.00004", "setup", {"violated": 0})
    assert result["status"] == "FAILED"
    with pytest.raises(ContractError, match="coverage"):
        timing_metric(summary, "0", "setup", {"violated": 1})


def test_wrong_final_state_and_proof(tmp_path):
    (tmp_path/"postroute.v").write_text("modified")
    (tmp_path/"final_state.tcllist").write_text("native_state trial aes 5\npostroute.v 99 fake\n")
    with pytest.raises(ContractError, match="identity"):
        native_state(tmp_path, "trial", {"started_utc": 4, "ended_utc": 6})
    netlist = file_ref(tmp_path/"postroute.v")
    binding = {"campaign_id": "winner", "kind": "C2", "actual_netlist": dict(netlist, sha256="old"),
               "unrestricted_sequential_scope": True, "hierarchical_blackboxes": False, "assumptions": []}
    with pytest.raises(ContractError, match="exact-final"):
        verify_final_obligation(binding, "winner", netlist)


def test_missing_required_native_rc_cannot_pass(tmp_path):
    p = tmp_path/"final_rc"
    p.mkdir()
    spef = p/"route.spef"
    spef.write_text('*DESIGN "aes"\n*T_UNIT 1 PS\n*C_UNIT 1 FF\n*R_UNIT 1 OHM\n*DIVIDER /\n*DELIMITER :\n'
                    '*D_NET clk 0.1\n*END\n')
    files = {
        "postroute.v": "module aes; endmodule\n",
        "postroute.def": "NETS 2 ;\n- clk + ROUTED M3 ( 0 0 ) ( 1 1 ) ;\n"
                         "- d + ROUTED M2 ( 0 0 ) ( 2 0 ) ;\nEND NETS\n",
        "final_rc/extraction.tcllist": f"rc aes AV_TT AV_RC /bound/QRC true true 1ps 1ff {spef} post_route medium\n",
        "final_rc/nets.tcllist": "name is_power is_ground drivers loads is_clock wire_capacitance_max\n"
                                "clk false false 1 3 true 0.1\n"
                                "d false false 1 1 false 0.1\n",
        "final_rc/annotation_summary.rpt": "Annotation summary\n",
        "final_rc/unannotated.rpt": "Not annotated: d\n",
    }
    refs = {"final_rc/route.spef": file_ref(spef)}
    for path, content in files.items():
        f = tmp_path/path
        f.write_text(content)
        refs[path] = file_ref(f)
    state = {"files": refs, "marker": {}, "database_files": []}
    plan = {"view": "AV_TT", "rc_corner": "AV_RC", "platform": {"qrc": {"path": "/bound/QRC"}}}
    result = rc_coverage(tmp_path, state, plan)
    assert result["status"] == "INCOMPLETE_EVIDENCE" and result["missing_required_nets"] == ["d"]


def test_qualification_requires_sealed_matching_physical_contract(tmp_path, monkeypatch):
    path = tmp_path/"FINAL_PHYSICAL_RESULT.json"
    policy = tmp_path/"tracks.json"
    protocol = tmp_path/"PHYSICAL_PROTOCOL.json"
    write_json(policy, {"variant": "width_pitch"})
    write_json(protocol, {"qualification_contract_sha256": "qualified"})
    value = {
        "schema_version": "auto_vlsi.winner_physical_validation.v1",
        "flow_status": "CTS_QUALIFIED",
        "input_netlist_sha256": LOCKED["mapped_netlist.v"][1],
        "track_policy_reference": file_ref(policy),
        "physical_protocol": file_ref(protocol),
    }
    write_json(path, value)
    from auto_vlsi_postlock import winner_owner
    monkeypatch.setattr(winner_owner, "sealed_result", lambda _: value)
    assert prerequisite(path, "final", file_ref(policy), "qualified") == file_ref(path)
    with pytest.raises(ContractError, match="exact native templates"):
        prerequisite(path, "final", file_ref(policy), "changed")
    monkeypatch.setattr(winner_owner, "sealed_result", lambda _: None)
    with pytest.raises(ContractError, match="same winner"):
        prerequisite(path, "final", file_ref(policy), "qualified")


def test_replayed_pdn_scope_requires_both_supplies_but_does_not_count_as_final_routing():
    text = """DESIGN aes ;
UNITS DISTANCE MICRONS 4000 ;
NETS 1 ;
- clk + USE CLOCK ;
END NETS
SPECIALNETS 2 ;
- DVDD ( * VDD )
  + ROUTED M1 64 + SHAPE FOLLOWPIN ( 0 0 ) ( 16 * ) VIA12
  + USE POWER ;
- DVSS ( * VSS )
  + ROUTED M1 64 + SHAPE FOLLOWPIN ( 0 32 ) ( 16 * ) VIA12
  + USE GROUND ;
END SPECIALNETS
"""
    facts = {"via_layers": {"VIA12": ["M1", "V1", "M2"]}}
    assert parse_def_layers(text, facts, top="aes", require_signal_routing=False)["sections"]["SPECIALNETS"] == {
        "nets": 2, "routed_nets": 2}
    with pytest.raises(ValueError, match="Missing actual signal"):
        parse_def_layers(text, facts, top="aes")
    with pytest.raises(ValueError, match="unmapped layer"):
        parse_def_layers(text, {"via_layers": {"VIA12": ["M1", "Pad"]}}, top="aes", require_signal_routing=False)


def test_native_zero_geometry_sentence_remains_subject_to_details():
    summary = "No DRC violations were found\n"
    assert parse_zero_check(summary, "geometry")["violations"] == 0
    with pytest.raises(ValueError, match="contradicts"):
        parse_zero_check(summary + "OFFGRID: ( Off Grid or Wrong Way ) Special Wire of Net DVDD\n", "geometry")


def test_nominal_pitch_readback_preserves_other_routing_fields(tmp_path):
    output = tmp_path/"output"
    output.mkdir()
    header = " ".join(LAYER_COLUMNS) + "\n"
    metal = "layer:M1 M1 routing vertical 1 -1 0.12 0.12 0 0 0.04 0.04 0.04 0.004 {}\n"
    pad = "layer:Pad Pad routing horizontal 10 -1 0.32 0.32 0.16 0.16 0.16 0.16 8.0 0.004 {}\n"
    (output/"routing_layers.tcllist").write_text(header + metal + pad)
    effective = output/"routing_layers_effective.tcllist"
    effective.write_text(header + metal + pad.replace("0.32 0.32", "8.16 8.16"))
    plan = {"phase": "pdn", "runtime_pad_pitch": {"layer": "Pad", "source_pitch": "0.32",
            "target_pitch": "8.16", "source_pitch_dbu": 1280, "target_pitch_dbu": 32640}}
    raw = ("AV_PAD_NOMINAL_PITCH_BEFORE 1280 0.32 0.32\n"
           "AV_PAD_NOMINAL_PITCH_AFTER 32640 8.16 8.16\n"
           "AV_PAD_NOMINAL_PITCH_AT import 32640\n"
           "AV_PAD_NOMINAL_PITCH_AT pin_assignment 32640\n"
           "AV_PAD_NOMINAL_PITCH_AT floorplan 32640\n")
    assert runtime_pad_pitch_evidence(tmp_path, plan, raw)["status"] == "PASS"
    effective.write_text(header + metal.replace("0.12", "0.16") + pad)
    with pytest.raises(ContractError, match="other than the Pad"):
        runtime_pad_pitch_evidence(tmp_path, plan, raw)
