"""Read the live NanoRoute GCell grid and timed primary-clock inventories."""
from collections import Counter
from itertools import pairwise
from pathlib import Path
import re

from R9.physical.admission import clean_report, split_tcl_list
from auto_vlsi.common import file_ref, read_json
from .winner_input import LOCKED, require
from .winner_plan import OVERLAY, verified

SCRIPT = OVERLAY / "live_route_reports.tcl"


def correction_basis(path, root):
    from .winner_owner import sealed_result
    path = Path(path).resolve()
    require(path.name == "FINAL_PHYSICAL_RESULT.json" and path.parent.parent == root.parent and path.parent != root,
            "Expected a distinct sibling checkpoint diagnostic")
    diagnostic = sealed_result(path.parent)
    require(diagnostic and diagnostic == read_json(path) and diagnostic["phase"] == "observation"
            and diagnostic["flow_status"] == "OBSERVATION_INCOMPLETE" and "IMPTR-2101" in diagnostic["cause"]
            and diagnostic["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1],
            "Live capture requires the recorded restore failure on the same mapped winner")
    protocol = read_json(verified(diagnostic["physical_protocol"]))
    receipt = read_json(verified(diagnostic["stages"]["inspect_route"]["receipt_ref"]))
    require(not receipt["remaining_owned"] and "IMPTR-2101" in verified(receipt["stdout"]).read_text(),
            "Missing native restore failure or unresolved ownership")
    original_path = verified(protocol["source_result"])
    original = sealed_result(original_path.parent)
    require(original and original == read_json(original_path) and original["flow_status"] == "ROUTED"
            and original["validation_status"] == "INCOMPLETE_EVIDENCE" and original["acceptance"]["within_cutoff"]
            and original["final_state"]["marker"] == protocol["source_final_marker"]
            and {"native_settings","actual_routing_layers","placement_and_routing"} <= set(original["unresolved_gates"]),
            "Correction does not bind the original routed winner and its incomplete gates")
    return {"diagnostic": file_ref(path), "diagnostic_stdout": receipt["stdout"],
            "source_result": protocol["source_result"], "source_protocol": original["physical_protocol"],
            "source_marker": protocol["source_final_marker"],
            "reason": "Checkpoint restore initialized routing with the source Pad pitch before loading the saved map.",
            "change": "Collect all NanoRoute GCells and STA primary-clock pins in the live qualified implementation."}


def nano_overflow(text, def_text):
    clean_report(text, "live NanoRoute congestion map")
    require(re.search(r"(?m)^#\s+Design:\s+aes\s*$", text) and
            re.search(r"(?m)^#\s+Command:\s+eval_legacy \{dumpNanoCongestArea\s+\S+\s+-all\}\s*$", text)
            and "overflow/remain/total tracks" in text, "Expected the complete native AES NanoRoute map")
    boundaries = {"X": set(), "Y": set()}
    ranges = re.findall(r"(?m)^GCELLGRID (X|Y) (-?\d+) DO (\d+) STEP (\d+) ;\s*$", def_text)
    for axis, first, count, step in ranges:
        require(int(count) > 0 and int(step) > 0, "Invalid final DEF GCell grid")
        boundaries[axis].update(int(first) + i * int(step) for i in range(int(count)))
    x_edges, y_edges = (set(pairwise(sorted(boundaries[axis]))) for axis in ("X", "Y"))
    require(x_edges and y_edges, "Final DEF has no complete GCell grid")
    row = re.compile(r"\(\s*(-?\d+),\s*(-?\d+)\)\s+\(\s*(-?\d+),\s*(-?\d+)\)\s+"
                     r"V:\s*(-?\d+)/(-?\d+)/(\d+)\s+H:\s*(-?\d+)/(-?\d+)/(\d+)")
    seen = set()
    overflow = Counter()
    demand = Counter()
    hotspots = 0
    body = text.split("overflow/remain/total tracks",1)[1]
    for line in body.splitlines():
        line = line.strip()
        if not line or set(line) == {"-"}:
            continue
        match = row.fullmatch(line)
        require(match, "Malformed or incomplete native NanoRoute GCell")
        x0, y0, x1, y1, vo, vr, vt, ho, hr, ht = map(int, match.groups())
        cell = (x0,y0)
        require((x0,x1) in x_edges and (y0,y1) in y_edges and cell not in seen,
                "Duplicate or foreign NanoRoute GCell in final DEF grid")
        seen.add(cell)
        for axis, signed, remaining, capacity in (("V",vo,vr,vt),("H",ho,hr,ht)):
            require(signed <= 0 and remaining <= capacity and -signed >= max(0,-remaining),
                    "Impossible signed native congestion counters")
            overflow[axis] -= signed
            demand[axis] += capacity - remaining
        hotspots += bool(vo or ho)
    require(len(seen) == len(x_edges)*len(y_edges) and demand["H"] > 0 and demand["V"] > 0,
            "Native congestion map is incomplete or has no actual two-axis routing demand")
    return {"total_overflow":sum(overflow.values()), "horizontal_overflow":overflow["H"],
            "vertical_overflow":overflow["V"], "horizontal_track_demand":demand["H"],
            "vertical_track_demand":demand["V"], "gcells":len(seen), "overflowed_gcells":hotspots,
            "scope":"Entire live final NanoRoute congestion map, signed overflow by layer group at every DEF GCell."}


def timed_sinks(output, stage, typed, raw):
    directory = output / "reports" / stage
    source = directory / "primary_sinks.tcllist"
    rows = [split_tcl_list(line) for line in source.read_text().splitlines()]
    require(all(len(row)==1 for row in rows), "Malformed primary clock pin collection")
    traced = {row[0] for row in rows}
    require(len(traced)==len(rows) and raw.splitlines().count(f"AV_LIVE_CLOCK_REPORT {stage} AV_TT primary {len(rows)}")==1,
            "Duplicate sinks or missing live clock collection marker")
    native_rows = [split_tcl_list(line) for line in verified(typed["sink_readback"]).read_text().splitlines()]
    pins = {row[0] for row in native_rows}
    unexpected_clocks = [r[0] for r in native_rows if split_tcl_list(r[2]) not in ([],["primary"],["AV_TT/primary"])]
    timing = {}
    for sense in ("early","late"):
        path = directory / ("clock_tree_" + sense + ".rpt")
        report = clean_report(path.read_text(), "live timed clock tree")
        require("primary" in report and len(report.splitlines()) > len(pins), "Missing native sink tree and slew details")
        timing[sense] = file_ref(path)
    return {"status":"PASS" if pins == traced and not unexpected_clocks else "FAILED",
            "stage":stage, "typed_sinks":len(pins), "traced_primary_sinks":len(traced),
            "missing":sorted(pins-traced), "unexpected":sorted(traced-pins), "foreign_clocks":unexpected_clocks,
            "timed_collection":file_ref(source), "native_tree_slew_and_arrival":timing, "unindexed_db_getter":typed}
