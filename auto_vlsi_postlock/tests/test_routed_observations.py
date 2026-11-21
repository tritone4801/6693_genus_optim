import sys

import pytest

from R9.physical.admission import parse_def_layers
from auto_vlsi_postlock.route_observation import def_payload
from auto_vlsi_postlock.live_reports import measured_primary_tree, nano_overflow, post_cts_clock_measurements
from auto_vlsi_postlock.winner_plan import native_template
from auto_vlsi_postlock.winner_validation import routed_supply_findings, supply_connectivity


def test_supply_findings_include_functional_pins_and_disconnected_special_wires(tmp_path):
    details = [
        "Net DVDD, Pin Pin: ff/RESETN; Direction: INPUT; Use: SIGNAL;: has an unconnected terminal at (0, 0)",
        "Net DVDD: has special routes with opens at (1, 1)",
        "Net read_data[0], Pin Pin: b/A;: has an unconnected terminal at (2, 2)",
    ]
    report = "\n".join(["#  Command: check_connectivity -type all -error 100000 -warning 100000", *details,
        "Begin Summary", "    2 Problem(s) (IMPVFC-96): Terminal(s) are not connected.",
        "    1 Problem(s) (IMPVFC-200): Special Wires: Pieces of the net are not connected together.",
        "    3 total info(s) created.", "End Summary"])
    result = routed_supply_findings(report, ["DVDD", "DVSS"])
    assert result["required_net_findings"] == {"DVDD": 2, "DVSS": 0}
    assert result["all_net_findings"] == 3
    (tmp_path/"pg_connectivity.rpt").write_text("# Command: check_connectivity -type special -check_pg_ports\n"
            "Begin Summary\n Found no problems or warnings.\nEnd Summary\n")
    (tmp_path/"pg_pins.tcllist").write_text("ff ff/VDD power DVDD\nff ff/VSS ground DVSS\n")
    (tmp_path/"instances.tcllist").write_text("instance\tis_physical\nff\tfalse\n")
    (tmp_path/"connectivity.rpt").write_text(report)
    assert supply_connectivity(tmp_path)["status"] == "PASS"
    full = supply_connectivity(tmp_path, routed_supplies=["DVDD", "DVSS"])
    assert full["typed_supply_status"] == "PASS" and full["status"] == "FAILED"
    assert full["general_connectivity"]["required_supply_findings"] == 2
    for bad in (report.replace(details[1], ""), report.replace("-type all","-type special"),
                report.replace("Net DVDD:","Net unidentified net:")):
        with pytest.raises(ValueError):
            routed_supply_findings(bad, ["DVDD", "DVSS"])


def test_clock_measurements_bind_both_corners_and_reject_incomplete_rows(tmp_path):
    trees = ("Target and measured clock slews (in ps):\nWorst Rising Leaf Slew Trunk Slew\n"
             "AV_DELAY:both.early 22.7 20.7 35.4 33.2 ignored - ignored -\n"
             "AV_DELAY:both.late 28.0 25.4 40.9 38.5 explicit 100.0 explicit 100.0\n")
    skew = ("Skew Group Summary:\nMin ID Max ID Avg ID Std.Dev. ID Skew Target Type\n"
            "AV_DELAY:both.early primary/AV_FUNCTIONAL - 132.5 214.7 174.9 19.8 ignored - 82.2 -\n"
            "AV_DELAY:both.late primary/AV_FUNCTIONAL none 155.8 255.6 209.3 23.5 explicit 100.0 99.8 100%\n"
            "Skew Group Min/Max path pins:\n")
    (tmp_path/"clock_trees.rpt").write_text(trees)
    path = tmp_path/"skew_groups.rpt"
    path.write_text(skew)
    result = post_cts_clock_measurements(tmp_path)["corners"]
    assert result["early"]["worst_leaf_rise_ps"] == "22.7" and result["late"]["max_insertion_ps"] == "255.6"
    for bad in (skew.replace("99.8","NaN"),skew.replace("AV_DELAY:both.late","AV_DELAY:both.early")):
        path.write_text(bad)
        with pytest.raises(ValueError):
            post_cts_clock_measurements(tmp_path)


def test_complete_timed_tree_requires_each_typed_pin_master_and_native_units():
    pins = {"ff1/CLK":"DFF_L","ff2/CLK":"DFF_L"}
    header = ("# Command: report_clock_tree_structure -check_type setup -delay_type late -show_sinks -update_timing "
              "-out_file tree.rpt\nClock tree primary:\n Total FF: 2\n")
    first = r" \_ (L2) ff1/CLK (DFF_L), at (1,2), slew 12.2ps, skew_groups {primary/AV_FUNCTIONAL 145.2ps}"+"\n"
    second = r" \_ (L3) ff2/CLK (DFF_L), at (3,4), slew 0.013ns, skew_groups {primary/AV_FUNCTIONAL 150000fs}"+"\n"
    good=header+first+second
    result=measured_primary_tree(good,pins,"late")
    assert float(result["max_slew_ps"])==13 and float(result["sink_arrival_spread_ps"])==4.8
    assert result["earliest_pin"]=="ff1/CLK" and result["latest_pin"]=="ff2/CLK"
    for bad in (header+first,good+second,good.replace("12.2ps","NaNps"),good.replace("0.013ns","0.013"),
                good.replace("ff1/CLK (DFF_L)","ff1/CLK (unknown)"),good.replace("-delay_type late","-delay_type early")):
        with pytest.raises(ValueError):
            measured_primary_tree(bad,pins,"late")


def routed_def(body):
    return f"""DESIGN aes ;
UNITS DISTANCE MICRONS 4000 ;
NETS 1 ;
- clk {body} ;
END NETS
SPECIALNETS 2 ;
- DVDD + ROUTED M1 32 + SHAPE FOLLOWPIN ( 0 0 ) ( 16 * ) VIA12 + USE POWER ;
- DVSS + ROUTED M2 32 + SHAPE STRIPE ( 0 0 ) ( * 16 ) VIA12 + USE GROUND ;
END SPECIALNETS
"""


def test_net_attributes_do_not_hide_later_paths_or_unknown_vias():
    facts = {"via_layers": {"VIA12": ["M1", "V1", "M2"]}}
    body = "+ ROUTED M2 ( 0 0 ) VIA12 + SOURCE TIMING + WEIGHT 10 + USE CLOCK"
    out = parse_def_layers(routed_def(body + " + FIXED M3 ( 0 0 ) ( * 16 )"), facts, top="aes")
    assert out["wire_layers_by_section"] == {"NETS": ["M2","M3"], "SPECIALNETS":["M1","M2"]}
    assert out["via_layers"] == {"VIA12":["M1","M2","V1"]}
    for tail in (" NEW M8 ( 0 0 )", " + ROUTED M1 ( 0 0 )", " UNKNOWN_VIA", " + SOURCE INVALID"):
        with pytest.raises(ValueError):
            parse_def_layers(routed_def(body + tail), facts, top="aes")


def test_def_payload_ignores_only_native_header_comments(tmp_path):
    payload = b"VERSION 5.8 ;\nDESIGN aes ;\nEND DESIGN\n"
    a, b = [tmp_path / name for name in ("original.def", "restored.def")]
    a.write_bytes(b"# Generated on an earlier day\n" + payload)
    b.write_bytes(b"# Command: write_def restored.def -routing\n" + payload)
    assert def_payload(a) == def_payload(b)
    b.write_bytes(payload.replace(b"aes", b"other"))
    assert def_payload(a) != def_payload(b)
    b.write_bytes(b"DESIGN hidden ;\n" + payload)
    with pytest.raises(ValueError):
        def_payload(b)


def test_complete_signed_nanoroute_map_includes_every_exact_def_cell():
    grid = "GCELLGRID X -16 DO 3 STEP 32 ;\nGCELLGRID Y 0 DO 2 STEP 16 ;\n"
    head = '#  Design: aes\n#  Command: eval_legacy {dumpNanoCongestArea /x/map.rpt -all}\nArea Density overflow/remain/total tracks\n----\n'
    first = '(-16, 0) (16, 16) V: -1/2/5 H: 0/3/4\n'
    second = '(16, 0) (48, 16) V: 0/3/5 H: -2/-1/4\n'
    result = nano_overflow(head+first+second, grid)
    assert (result["gcells"], result["overflowed_gcells"], result["total_overflow"]) == (2,2,3)
    for bad in (head+first, head+first+first, (head+first+second).replace("(48, 16)","(49, 16)"),
                (head+first+second).replace("-1/2/5","1/2/5"), head+first+second+"unread tail",
                (head+first+second).replace(" -all","")):
        with pytest.raises(ValueError):
            nano_overflow(bad, grid)


def test_live_capture_occurs_before_fingerprinting_without_restoring_the_design():
    original = native_template().decode()
    final = native_template(live_reports=True).decode()
    assert "live_route_reports.tcl" not in original
    assert "read_db " not in final
    marker = "        av_final_rc_readback\n        av_live_clock_report route\n        av_live_congestion\n        write_db"
    assert final.count(marker) == 1 and final.index(marker) < final.index("        av_final_identity")
    qualify = native_template("qualify", live_reports=True).decode()
    assert "av_live_clock_report cts" in qualify and "        av_live_congestion" not in qualify


@pytest.mark.skipif(sys.platform != "linux", reason="physical workflow uses Linux process accounting")
def test_missing_congestion_cannot_erase_observed_geometry_or_imply_zero(tmp_path):
    from auto_vlsi_postlock.winner_final import routed_checks
    (tmp_path / "geometry.rpt").write_text("Verification Complete: 12 Viols\n")
    (tmp_path / "placement.rpt").write_text("No placement violations found\n")
    (tmp_path / "congestion.rpt").write_text(
        "**WARN: (IMPSP-9105): Global router needs be called before using this command.\n")
    result = routed_checks(tmp_path)
    assert result["status"] == "INCOMPLETE_EVIDENCE"
    assert result["checks"]["geometry"]["violations"] == 12
    assert result["failed_checks"] == ["geometry"]
    assert set(result["unresolved_checks"]) == {"congestion", "connectivity", "routing"}


@pytest.mark.skipif(sys.platform != "linux", reason="Linux NFS device and boot identities")
def test_exclusion_remount_requires_stable_inode_and_older_metadata(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from auto_vlsi import resources, state
    from auto_vlsi_postlock import route_observation as module
    path = tmp_path / "lock"
    path.touch()
    live = resources.lock_identity(path)
    old = dict(live, dev=live["dev"]+1)
    profile = {"shared_lock": old, "uid": live["uid"], "host": module.socket.getfqdn()}
    parent = {"resource_profile":profile}
    original = {"clock":{"boot_id":"first", "started_utc":path.stat().st_ctime+2}}
    monkeypatch.setattr(state, "boot_id", lambda:"second")
    monkeypatch.setattr(module.subprocess, "run", lambda *a,**k:SimpleNamespace(
        stdout="kamino.ee.columbia.edu:/userHome / nfs4 /homes"))
    updated, evidence = module.bind_runtime_exclusion(parent, original)
    assert updated["resource_profile"]["shared_lock"] == live
    assert parent["resource_profile"]["shared_lock"] == old == evidence["historical"]
    monkeypatch.setattr(resources, "lock_identity", lambda _:dict(live, ino=live["ino"]+1))
    with pytest.raises(ValueError, match="beyond"):
        module.bind_runtime_exclusion(parent, original)
