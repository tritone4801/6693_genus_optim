"""Focused adversarial cases for winner-only physical acceptance."""

from pathlib import Path

import pytest

from auto_vlsi.common import ContractError, file_ref
from auto_vlsi_postlock.settings_readback import canonical_setting
from auto_vlsi_postlock.validate_winner import stage_ok
from auto_vlsi_postlock.winner_constraints import parse_sdc, parity
from auto_vlsi_postlock.winner_final import verify_final_obligation
from auto_vlsi_postlock.winner_rc import native_state, rc_coverage, timing_metric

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
        "final_rc/extraction.tcllist": f"rc aes AV_TT AV_RC /bound/QRC true true 1ps 1ff {spef} post_route\n",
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
