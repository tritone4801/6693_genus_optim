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
from auto_vlsi_postlock.winner_sta import analysis_coverage, electrical_check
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
    zero = header + "Begin Summary\n    Found no problems or warnings.\nEnd Summary\n"
    assert connectivity_check(zero, power_only=True)["violations"] == 0
    with pytest.raises(ContractError, match="contradict"):
        connectivity_check(zero + details, power_only=True)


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


def test_post_cts_port_propagation_keeps_frozen_source_latency():
    propagated = SOURCE + "set_propagated_clock [get_clocks {primary}]\nset_propagated_clock [get_ports {clk}]\n"
    command = "set_clock_latency -source -early -min -rise -192.095 [get_ports {clk}] -clock primary\n"
    assert parity_with(propagated, "cts", True)["status"] == "PASS"
    altered = parity_with(propagated + command, "cts", True)
    assert not altered["checks"]["frozen_clock_source_latency"]
    assert altered["clock_source_latency_readback_ps"] == {"early min rise": "-192.095"}
    assert parity_with(propagated + command.replace("-192.095", "0"), "cts", True)["status"] == "PASS"


def test_native_sta_coverage_keeps_actual_io_and_async_scope():
    report = """TIMING CHECK COVERAGE SUMMARY (Analysis View:  AV_TT)
    Setup 1 1 (100%) 0 (0%) 0 (0%)
    Hold 1 1 (100%) 0 (0%) 0 (0%)
    ExternalDelay (Late) 1 1 (100%) 0 (0%) 0 (0%)
    ExternalDelay (Early) 1 1 (100%) 0 (0%) 0 (0%)
    Recovery 2 0 (0%) 0 (0%) 2 (100%)
    DataCheckSetup 1 0 (0%) 0 (0%) 1 (100%)
    TIMING CHECK COVERAGE DETAILS
    u/D ^ u/CLK ^ Setup 12.500 -
    u/D v u/CLK ^ Hold 5.500 -
    read_data[0] ^ - ExternalDelay(Late) 12.500 -
    read_data[0] ^ - ExternalDelay(Early) 5.500 -
    u/SETN u/CLK ^ Recovery UNTESTED False Path
    u/RESETN u/CLK ^ Recovery UNTESTED const
    u/SETN u/RESETN ^ DataCheckSetup UNTESTED const
"""
    def consume(text):
        return analysis_coverage(text, {"u/SETN"}, outputs={"read_data[0]"}, data_pins={"u/D"})
    assert not consume(report)["unresolved_untested"]
    assert consume(report.replace("u/SETN u/CLK", "u/RESETN u/CLK"))["unresolved_untested"]
    with pytest.raises(ContractError, match="different endpoints"):
        consume(report.replace("read_data[0] ^ - ExternalDelay(Early)", "read_data[1] ^ - ExternalDelay(Early)"))
    with pytest.raises(ContractError, match="Incomplete native timing detail"):
        consume(report.replace("u/D v u/CLK ^ Hold 5.500 -", ""))


def test_native_electrical_explicit_no_check_and_negative():
    title = "Check type : max_transition\n"
    case = title + "Pin : u/Z View : AV_TT\n slack : -0.000 (VIOLATED)\n"
    assert electrical_check(case, case, "max_transition", {"source_applicable": True})["violations"] == 1
    with pytest.raises(ContractError, match="disagree"):
        electrical_check(case, title + "No Violations found\n", "max_transition", {"source_applicable": True})
    result = electrical_check(title + "No Check found\n", title + "No Violations found\n",
                              "max_transition", {"source_applicable": False})
    assert result["applicable"] is False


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
    hold = "# HOLD                   WNS     TNS   FEP\n View : AV_TT     -0.586 -1.208 4\n"
    value = timing_metric(hold, "-0.58599999999999997", "hold", {"violated": 4})
    assert value["status"] == "FAILED" and value["violating_endpoints"] == 4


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
        "final_rc/unannotated.rpt": "# List the first 1 of total 1 not annotated real nets:\n"
                                    "Not Annotated Real Net: [d]\n",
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
    with spef.open("a") as stream:
        stream.write("*D_NET d 0.1\n*END\n")
    refs["final_rc/route.spef"] = file_ref(spef)
    result = rc_coverage(tmp_path, state, plan)
    assert result["status"] == "INCOMPLETE_EVIDENCE" and not result["missing_required_nets"]
    assert result["native_annotation_issue_inventory"]["native_required_issues"] == ["d"]
    native = tmp_path/"final_rc/unannotated.rpt"
    native.write_text("Annotated Real Net (broken): [d] [1 0.1 0 0 1 0.02]\n")
    refs["final_rc/unannotated.rpt"] = file_ref(native)
    assert rc_coverage(tmp_path, state, plan)["status"] == "INCOMPLETE_EVIDENCE"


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
