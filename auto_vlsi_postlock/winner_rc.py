"""Check final routed-state RC, SPEF membership and unrounded timing evidence."""

from decimal import Decimal, InvalidOperation
import gzip
from pathlib import Path
import re

from R9.physical.admission import clean_report, split_tcl_list
from auto_vlsi.common import check_ref, file_ref
from .winner_input import require

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"


def value(raw, label):
    try:
        result = Decimal(raw)
    except (InvalidOperation, ValueError) as error:
        raise ValueError("Invalid " + label) from error
    require(result.is_finite(), "Nonfinite " + label)
    return result


def native_state(output, plan_sha, receipt):
    output = Path(output).resolve()
    path = output/"final_state.tcllist"
    lines = path.read_text().splitlines()
    fields = split_tcl_list(lines[0])
    require(len(fields) == 4 and fields[:3] == ["native_state", plan_sha, "aes"]
            and receipt["started_utc"]-1 <= int(fields[3]) <= receipt["ended_utc"]+1,
            "Final exported state marker has another plan, design or invocation")
    refs = {}
    for line in lines[1:]:
        logical, size, sha = split_tcl_list(line)
        require(logical not in refs, "Duplicate final-state artifact")
        ref = {"path": logical, "sha256": sha, "bytes": int(size)}
        resolved = check_ref(output, ref)
        refs[logical] = file_ref(resolved)
    required = {
        "postroute.v", "postroute_pg.v", "postroute.sdc", "postroute.def",
        "final_rc/extraction.tcllist", "final_rc/nets.tcllist", "final_rc/annotation_summary.rpt",
        "final_rc/unannotated.rpt", "reports/route/full_precision_wns.tcllist",
        "reports/route/setup_summary.rpt", "reports/route/hold_summary.rpt",
    }
    require(required <= refs.keys(), "Incomplete final routed-state artifact inventory")
    database = output/"postroute.db"
    require(database.exists(), "Final routed DB is unavailable")
    if database.is_file():
        database_files = [file_ref(database)]
        external_links = []
    else:
        database_files = []
        external_links = []
        for file in sorted(database.rglob("*")):
            if file.is_symlink():
                external_links.append({"path": file.relative_to(output).as_posix(),
                                       "target": str(file.readlink())})
            elif file.is_file():
                database_files.append(file_ref(file))
        require(database_files, "Final database has no owned serialized data")
    expected_database = {name: ref for name, ref in refs.items()
                         if name == "postroute.db" or name.startswith("postroute.db/")}
    require(expected_database == {Path(ref["path"]).relative_to(output).as_posix(): ref
                                  for ref in database_files},
            "Actual routed database changed after the native final-state fingerprint")
    return {"marker": file_ref(path), "native_plan_sha256": plan_sha, "top": "aes",
            "files": refs, "database_files": database_files, "database_external_links": external_links}


def canonical_net(name):
    # SPEF and DEF may escape bus brackets or the literal slash in an identifier.
    return re.sub(r"\\(.)", r"\1", name).lstrip("/")


def read_spef(path):
    opener = gzip.open if path.suffix == ".gz" else open
    header, names, nets = {}, {}, {}
    in_map = False
    active = None
    with opener(path, "rt", encoding="utf-8", errors="strict") as stream:
        for raw in stream:
            line = raw.strip()
            if not line:
                continue
            if line == "*NAME_MAP":
                in_map = True
                continue
            if in_map:
                item = re.fullmatch(r"(\*\d+)\s+(\S+)", line)
                if item:
                    require(item[1] not in names, "Repeated SPEF name index")
                    names[item[1]] = canonical_net(item[2])
                    continue
                in_map = False
            if line.startswith("*D_NET "):
                require(active is None, "SPEF net lacks a terminal record")
                _, name, cap = line.split()
                name = names[name] if re.fullmatch(r"\*\d+", name) else canonical_net(name)
                require(name not in nets, "Repeated extracted net identity")
                total = value(cap, "SPEF total capacitance")
                require(total >= 0, "Negative extracted capacitance")
                nets[name] = total
                active = name
            elif line == "*END":
                require(active is not None, "Unmatched SPEF net end")
                active = None
            else:
                key, _, tail = line.partition(" ")
                if key in ("*DESIGN", "*T_UNIT", "*C_UNIT", "*R_UNIT", "*DIVIDER", "*DELIMITER"):
                    require(key not in header, "Duplicate SPEF header")
                    header[key] = tail.strip()
    require(active is None and nets and header.get("*DESIGN", "").strip('"') == "aes",
            "SPEF has no complete extracted AES net inventory")
    require({"*T_UNIT", "*C_UNIT", "*R_UNIT", "*DIVIDER", "*DELIMITER"} <= header.keys(),
            "SPEF lacks an explicit scale or naming convention")
    units = {}
    for key, allowed in {"*T_UNIT": {"PS", "NS"}, "*C_UNIT": {"FF", "PF"},
                         "*R_UNIT": {"OHM", "KOHM"}}.items():
        parts = header[key].upper().split()
        require(len(parts) == 2 and parts[1] in allowed and value(parts[0], key) > 0, "Unsupported SPEF units")
        units[key] = parts
    return header, units, nets


def native_net_inventory(path):
    rows = [split_tcl_list(line) for line in path.read_text().splitlines() if line]
    require(rows and rows.pop(0) == ["name", "is_power", "is_ground", "drivers", "loads", "is_clock",
                                     "wire_capacitance_max"], "No native RC net inventory header")
    result = {}
    for name, power, ground, drivers, loads, clock, cap in rows:
        name = canonical_net(name)
        require(name not in result and power in ("true", "false", "1", "0")
                and ground in ("true", "false", "1", "0") and clock in ("true", "false", "1", "0"),
                "Native net type or identity is ambiguous")
        result[name] = {"supply": power in ("true", "1") or ground in ("true", "1"),
                        "drivers": int(drivers), "loads": int(loads), "clock": clock in ("true", "1"),
                        "wire_capacitance": value(cap, "native wire capacitance") if cap else None}
    require(result and any(v["clock"] for v in result.values()), "Native net inventory omits actual clocks")
    return result


def routed_signal_nets(def_text):
    match = re.search(r"(?ms)^NETS\s+(\d+)\s*;(.*?)^END\s+NETS\s*$", def_text)
    require(match is not None, "Final DEF signal net section is absent")
    rows = re.findall(r"(?<!\S)-\s+(\S+)(.*?);", match[2], re.S)
    require(len(rows) == int(match[1]), "Final DEF signal net count differs")
    return {canonical_net(name) for name, body in rows if re.search(r"\+\s+(?:ROUTED|FIXED|COVER)\b", body)}


def annotation_issues(text, required, inventory):
    for visible, total in re.findall(r"(?i)List the first (\d+) of total (\d+)\b", text):
        require(visible == total, "Native annotation listing was capped")
    missing = {canonical_net(name) for name in re.findall(
        r"(?im)^\s*Not Annotated [^:\n]+ Net:\s*\[(.*)\]\s*$", text)}
    broken = {canonical_net(name) for name in re.findall(
        r"(?im)^\s*Annotated [^:\n]+ Net \(broken\):\s*\[(.+?)\]\s*(?:\[|$)", text)}
    unresolved = (missing | broken) - inventory.keys()
    return {"native_unannotated": sorted(missing), "native_broken": sorted(broken),
            "native_required_issues": sorted((missing | broken) & required),
            "native_unresolved_issue_names": sorted(unresolved)}


def rc_coverage(output, state, plan):
    refs = state["files"]
    r = split_tcl_list(Path(refs["final_rc/extraction.tcllist"]["path"]).read_text().strip())
    require(len(r) == 12 and r[:5] == ["rc", "aes", plan["view"], plan["rc_corner"],
                                      plan["platform"]["qrc"]["path"]]
            and r[5] in ("true", "1") and r[6] in ("true", "1") and r[10:] == ["post_route", "medium"],
            "Native RC view, QRC, engine or detailed-routed/extracted status differs")
    require(r[7].lower() in ("0.001ns", "0.001000ns", "1ps")
            and r[8].lower() in ("0.001pf", "0.001000pf", "1ff"), "Final STA units differ from qualified import")
    spef = Path(r[9]).resolve()
    require(spef.is_relative_to(output) and spef.relative_to(output).as_posix() in refs, "SPEF is not bound to final export")
    header, units, nets = read_spef(spef)
    inventory = native_net_inventory(Path(refs["final_rc/nets.tcllist"]["path"]))
    routed = routed_signal_nets(Path(refs["postroute.def"]["path"]).read_text())
    required = {name for name, row in inventory.items()
                if not row["supply"] and (row["drivers"] > 0 and row["loads"] > 0 or row["clock"])}
    required |= routed
    require(required and required <= inventory.keys(), "Routed net inventory cannot be resolved to final native nets")
    missing = sorted(required-nets.keys())
    extra = sorted(nets.keys()-inventory.keys())
    zero = sorted(name for name in required & nets.keys()
                  if nets[name] == 0 or inventory[name]["wire_capacitance"] is None
                  or inventory[name]["wire_capacitance"] <= 0)
    summaries = []
    issues = {}
    for rel in ("final_rc/annotation_summary.rpt", "final_rc/unannotated.rpt"):
        path = Path(refs[rel]["path"])
        text = clean_report(path.read_text(), "actual final annotation report")
        require(re.search(r"annotat", text, re.I), "Native annotation report has no annotation scope")
        summaries.append(file_ref(path))
        if rel.endswith("unannotated.rpt"):
            issues = annotation_issues(text, required, inventory)
    return {"schema_version": "auto_vlsi.winner_final_rc_evidence.v1",
            "status": "PASS" if not (missing or zero or extra or issues["native_required_issues"]
                                     or issues["native_unresolved_issue_names"]) else "INCOMPLETE_EVIDENCE",
            "view": plan["view"], "corner": plan["rc_corner"], "qrc": plan["platform"]["qrc"],
            "engine": r[10], "effort": r[11],
            "native_units": {"time": r[7], "capacitance": r[8]}, "spef_header": header, "spef_units": units,
            "spef": file_ref(spef), "state": state["marker"], "final_netlist": refs["postroute.v"],
            "final_def": refs["postroute.def"], "routed_db_files": state["database_files"],
            "native_annotation_reports": summaries, "native_required_nets": len(required), "spef_nets": len(nets),
            "native_annotation_issue_inventory": issues,
            "missing_required_nets": missing, "missing_or_zero_native_required_wire_rc": zero,
            "unresolved_spef_net_names": extra,
            "excluded_supply_nets": sorted(name for name, row in inventory.items() if row["supply"]),
            "excluded_unloaded_or_undriven_unrouted_nets": sorted(name for name, row in inventory.items()
                if not row["supply"] and name not in required),
            "coverage_basis": "SPEF membership and positive final native wire capacitance on every routed or loaded driven signal and clock net."}


def timing_metric(summary, unrounded, check, coverage):
    clean_report(summary, f"complete native {check} summary")
    header = re.findall(r"(?im)^\s*#?\s*" + check + r"\s+(NSIGMA\s+)?WNS\s+TNS\s+FEP\s*$", summary)
    require(len(header) == 1, "No complete native timing summary header for " + check)
    sigma = r"\S+\s+" if header[0] else ""
    rows = re.findall(r"(?im)^\s*View\s*:\s*(ALL|AV_TT)\s+"+sigma+
                      "("+NUMBER+r")\s+("+NUMBER+r")\s+(\d+)\s*$", summary)
    chosen = [row for row in rows if row[0] == "ALL"] or [row for row in rows if row[0] == "AV_TT"]
    require(len(chosen) == 1, "No complete native WNS/TNS/failing-endpoint inventory for " + check)
    _, rounded, total, count = chosen[0]
    wns, rounded_wns, tns = (value(x, check) for x in (unrounded, rounded, total))
    precision = Decimal(1).scaleb(rounded_wns.as_tuple().exponent)/2
    require(abs(wns-rounded_wns) <= precision, "Full-precision timing and global summary disagree")
    count = int(count)
    require(tns <= 0 and (count == 0) == (coverage["violated"] == 0),
            "Timing summary and complete analysis coverage disagree")
    feasible = wns >= 0 and tns == 0 and count == 0 and coverage["violated"] == 0
    return {"status": "PASS" if feasible else "FAILED", "wns_ps_decimal": str(wns),
            "reported_wns_ps_decimal": rounded, "reported_tns_ps_decimal": total,
            "violating_endpoints": count, "coverage_checks": coverage}
