import sys

import pytest

from R9.physical.admission import parse_def_layers
from auto_vlsi_postlock.route_observation import def_payload
from auto_vlsi_postlock.live_reports import nano_overflow
from auto_vlsi_postlock.winner_plan import native_template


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
