"""Bind a scoped track correction to the measured winner technology database."""

from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
import re

from R9.physical.admission import split_tcl_list
from auto_vlsi.common import file_ref, read_json
from .winner_input import LOCKED, require

SCHEMA = "auto_vlsi.winner_track_policy.v1"
LAYER_COLUMNS = ["object", "name", "type", "direction", "route_index", "cut_index", "pitch_x", "pitch_y",
                 "offset_x", "offset_y", "width", "min_width", "min_spacing", "mfg_grid", "spacing_tables"]
TRACK = re.compile(r"(?m)^\s*TRACKS\s+([XY])\s+(-?\d+)\s+DO\s+(\d+)\s+STEP\s+(\d+)\s+LAYER\s+([^;]+);")


def layer_rows(raw):
    header, _, body = raw.strip().partition("\n")
    require(split_tcl_list(header) == LAYER_COLUMNS, "Unexpected installed database layer inventory")
    rows = {}
    for row in re.split(r"\n(?=layer:)", body):
        data = split_tcl_list(row.strip())
        require(len(data) == len(LAYER_COLUMNS), "Unresolved native layer attributes")
        value = dict(zip(LAYER_COLUMNS, data))
        name = value["name"]
        require(name not in rows and value["object"] == "layer:" + name, "Ambiguous native layer identifier")
        rows[name] = value
    indices = [int(r["route_index"]) for r in rows.values() if r["type"] == "routing"]
    require(len(set(indices)) == len(indices) and min(indices) == 1, "Ambiguous routing layer indices")
    return rows


def track_rows(raw):
    result = []
    for axis, first, count, step, layers in TRACK.findall(raw):
        names = layers.split()
        require(names and all(re.fullmatch(r"\w+", name) for name in names), "Ambiguous native track layer")
        for name in names:
            result.append({"layer": name, "direction": axis, "start_dbu": int(first),
                           "count": int(count), "step_dbu": int(step)})
    require(result, "No native DEF-style track rows")
    return result


def derive(observation):
    observation = Path(observation).resolve()
    protocol = read_json(observation/"PHYSICAL_PROTOCOL.json")
    plan = protocol["physical_plan"]
    result = read_json(observation/"NATIVE_RESULT.json")
    require(plan["netlist"]["sha256"] == result["input_netlist_sha256"] == LOCKED["mapped_netlist.v"][1]
            and protocol["phase"] == "geometry" and result["stages"]["winner_innovus"]["state"] == "SUCCEEDED",
            "Track diagnosis is not from the locked winner's native geometry probe")
    paths = {name: observation/name for name in
             ("routing_layers.tcllist", "tracks_original.rpt", "tracks_original_preferred.rpt",
              "floorplan.def", "winner_innovus.log", "PHYSICAL_PROTOCOL.json", "NATIVE_RESULT.json")}
    layers = layer_rows(paths["routing_layers.tcllist"].read_text())
    tracks = track_rows(paths["tracks_original.rpt"].read_text())
    preferred = track_rows(paths["tracks_original_preferred.rpt"].read_text())
    raw_def = paths["floorplan.def"].read_text()
    dbu = re.findall(r"\bUNITS\s+DISTANCE\s+MICRONS\s+(\d+)\s*;", raw_def)
    box = re.findall(r"\bDIEAREA\s+\(\s*(\d+)\s+(\d+)\s*\)\s+\(\s*(\d+)\s+(\d+)\s*\)\s*;", raw_def)
    require(dbu == ["4000"] and len(box) == 1 and box[0][:2] == ("0", "0"), "Unqualified native coordinate system")
    units = int(dbu[0])
    extent = dict(zip(("X", "Y"), (int(v) for v in box[0][2:])))
    grid = Decimal(plan["geometry"]["basis"]["grid"])
    require(grid == Decimal(".004") and grid*units == int(grid*units), "Unexpected source manufacturing grid")
    pad = layers["Pad"]
    require(pad["type"] == "routing" and int(pad["route_index"]) == 10 and pad["direction"] == "horizontal",
            "The actual Pad layer does not resolve the tenth router metal index")
    width, spacing = Decimal(pad["min_width"]), Decimal(pad["min_spacing"])
    require(width > 0 and spacing > 0, "Pad rule table does not resolve positive width and spacing")
    observed = paths["winner_innovus.log"].read_text()
    lines = re.findall(r"(?m)^.*IMPTR-210[148].*$", observed)
    require(any("IMPTR-2101" in line and "Layer M10" in line for line in lines)
            and any(f"min width={int(width*units)} + min spacing={int(spacing*units)}" in line for line in lines),
            "Native M10 diagnostic does not bind the observed Pad rule dimensions")
    step = ((width + spacing)/grid).to_integral_value(rounding=ROUND_CEILING) * grid
    chosen = []
    for axis in ("X", "Y"):
        old = [r for r in tracks if r["layer"] == "Pad" and r["direction"] == axis]
        require(len(old) == 1 and Decimal(old[0]["step_dbu"])/units < step, "Unexpected original Pad track set")
        start = Decimal(old[0]["start_dbu"])/units
        require(start % grid == 0 and start >= width/2, "Pad start is not on the source manufacturing grid")
        end = Decimal(extent[axis])/units - width/2
        count = int(((end-start)/step).to_integral_value(rounding=ROUND_FLOOR)) + 1
        require(count > 0, "No legal Pad tracks fit in the frozen die")
        chosen.append({"layer": "Pad", "direction": axis, "start": str(start), "step": str(step), "count": count})
    from pathlib import PurePosixPath
    native_root = PurePosixPath(result["stages"]["winner_innovus"]["receipt_ref"]["path"]).parents[2]
    native_relative = {name: f"winner/output/{name}" for name in (
        "routing_layers.tcllist", "tracks_original.rpt", "tracks_original_preferred.rpt", "floorplan.def")}
    native_relative.update({"winner_innovus.log": "stages/winner_innovus/stdout.log",
        "PHYSICAL_PROTOCOL.json": "PHYSICAL_PROTOCOL.json", "NATIVE_RESULT.json": "FINAL_PHYSICAL_RESULT.json"})
    return {"schema_version": SCHEMA, "geometry_context": protocol["context_id"],
            "netlist_sha256": plan["netlist"]["sha256"], "source_lefs": plan["platform"]["lefs"],
            "native_layer_inventory": layers, "original_tracks": tracks, "preferred_tracks": preferred,
            "def_dbu_per_coordinate_micron": units, "manufacturing_grid": str(grid),
            "diagnostic_router_layer": "M10", "native_database_layer": "Pad", "native_route_index": 10,
            "min_width": str(width), "min_spacing": str(spacing), "replacement": chosen,
            "evidence": [{"local": file_ref(path), "native": str(native_root/native_relative[name])}
                         for name, path in paths.items()], "observed_m10_diagnostics": lines,
            "policy_scope": "Only Pad track sets are replaced. LEF rules and all lower-layer tracks remain bound. "
                            "Actual PG, pin and signal connectivity must still be checked."}


def verify_policy(policy, plan):
    require(policy["schema_version"] == SCHEMA and policy["netlist_sha256"] == plan["netlist"]["sha256"]
            and policy["source_lefs"] == plan["platform"]["lefs"] and policy["native_route_index"] == 10
            and [(r["layer"], r["direction"]) for r in policy["replacement"]] == [("Pad", "X"), ("Pad", "Y")],
            "Track policy is not bound to this exact winner and original technology")
    require(policy.get("variant", "width_pitch") in ("width_pitch", "restrict_unused_pad"),
            "Unrecognized Pad track policy variant")
    for row in policy["evidence"]:
        from .winner_input import same_bytes
        require(same_bytes(file_ref(row["native"]), row["local"]), "Native track-policy evidence changed")
    bound = Path(plan["platform"]["lefs"][0]["path"]).read_text()
    blocks = re.findall(r"(?ms)^LAYER\s+Pad\s*$(.*?)^END\s+Pad\b", bound)
    require(len(blocks) == 1, "Native Pad cannot be linked uniquely to the original source LEF")
    widths = re.findall(r"(?m)^\s*WIDTH\s+([0-9.]+)\s*;", blocks[0])
    table = re.search(r"\bSPACINGTABLE\s+PARALLELRUNLENGTH\s+([^;]+);", blocks[0])
    narrow = re.search(r"(?m)^\s*WIDTH\s+0(?:\.0+)?\s+([0-9.]+)[ \t]+([0-9.]+)\s*$", table[1]) if table else None
    width, spacing, grid = (Decimal(policy[k]) for k in ("min_width", "min_spacing", "manufacturing_grid"))
    require(widths and Decimal(widths[0]) == width and narrow and all(Decimal(x) == spacing for x in narrow.groups())
            and re.search(r"\bMANUFACTURINGGRID\s+0?\.004\s*;", bound), "Source LEF does not verify the inferred Pad rule")
    for row in policy["replacement"]:
        require(Decimal(row["step"]) >= width + spacing and Decimal(row["step"]) % grid == 0
                and Decimal(row["start"]) % grid == 0 and int(row["count"]) > 0,
                "Replacement Pad tracks contradict the original rules")


def verify_tracks(raw, policy):
    dbu = policy["def_dbu_per_coordinate_micron"]
    actual = track_rows(raw)
    expected = []
    restricted = policy.get("variant") == "restrict_unused_pad"
    for r in ([] if restricted else policy["replacement"]):
        expected.append({"layer": r["layer"], "direction": r["direction"],
            "start_dbu": int(Decimal(r["start"])*dbu), "step_dbu": int(Decimal(r["step"])*dbu), "count": r["count"]})
    key = lambda r: (r["layer"], r["direction"], r["start_dbu"], r["count"], r["step_dbu"])
    require(sorted((r for r in actual if r["layer"] == "Pad"), key=key) == sorted(expected, key=key),
            "Native Pad tracks differ from the frozen rule-derived replacement")
    require(sorted((r for r in actual if r["layer"] != "Pad"), key=key) ==
            sorted((r for r in policy["original_tracks"] if r["layer"] != "Pad"), key=key),
            "A lower/source-derived track set changed")
    return {"actual_pad_tracks": expected, "other_track_sets": len(actual)-len(expected), "dbu": dbu,
            "pad_generated_tracks_restricted": restricted}
