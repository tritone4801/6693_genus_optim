"""Consume the native 21.18 AES timing and electrical reports without dropping findings."""

from collections import Counter
import re

from R9.physical import admission as native
from .winner_input import require
from .winner_rc import NUMBER, value


def analysis_coverage(text, reset_endpoints, *, mode="both", outputs=None, data_pins=None):
    native.clean_report(text, "AES analysis coverage")
    summary, marker, details = text.partition("TIMING CHECK COVERAGE DETAILS")
    require(marker and re.search(r"TIMING CHECK COVERAGE SUMMARY \(Analysis View:\s+AV_TT\)", summary),
            "Missing complete native AV_TT analysis coverage")
    checks = {}
    aliases = {"externaldelay_(early)": "external_delay_early", "externaldelay_(late)": "external_delay_late",
               "externaldelay(early)": "external_delay_early", "externaldelay(late)": "external_delay_late",
               "pulsewidth": "pulse_width", "datachecksetup": "data_check_setup", "datacheckhold": "data_check_hold"}

    def check_name(label):
        name = re.sub(r"\s+", "_", label.strip()).lower()
        return aliases.get(name, name)

    for label, total, met, violated, untested in re.findall(
            r"(?m)^\s*([A-Za-z_ ()]+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$",
            re.sub(r"\(\s*"+NUMBER+r"\s*%\s*\)", "", summary)):
        name = check_name(label)
        require(name not in checks and name in native.CHECK_TYPES | set(aliases.values()),
                "Unknown or duplicate native analysis class " + name)
        total, met, violated, untested = map(int, (total, met, violated, untested))
        require(total == met + violated + untested, "Native coverage counts disagree for " + name)
        checks[name] = {"total": total, "met": met, "violated": violated, "untested": untested}
    required = {"setup": {"setup", "external_delay_late"}, "hold": {"hold", "external_delay_early"},
                "both": {"setup", "hold", "external_delay_late", "external_delay_early"}}[mode]
    require(all(name in checks and checks[name]["total"] > 0 for name in required),
            "Missing mandatory native setup/hold or I/O coverage")

    endpoints = {name: Counter() for name in required}
    for pin, kind in re.findall(
            r"(?m)^\s*(\S+)(?:\s+[v^])?\s+\S+(?:\s+[v^])?\s+"
            r"(Setup|Hold|ExternalDelay\((?:Early|Late)\))\s+(?:"+NUMBER+r"|UNTESTED)\b[^\n]*$", details):
        name = check_name(kind)
        if name in endpoints:
            endpoints[name][pin] += 1
    for name, pins in endpoints.items():
        require(sum(pins.values()) == checks[name]["total"], "Incomplete native timing detail for " + name)
        expected = outputs if name.startswith("external_delay_") else data_pins
        if expected is not None:
            require(set(pins) == set(expected), "Timing report has different endpoints for " + name)

    reset_endpoints = set(reset_endpoints)
    other_async_pin = {"SETN": "RESETN", "RESETN": "SETN"}
    counterpart = {inst + "/" + other_async_pin[pin]
                   for inst, pin in (endpoint.rsplit("/", 1) for endpoint in reset_endpoints)}
    accounted, untested_counts, unresolved = Counter(), Counter(), []
    constants = set()
    for line in details.splitlines():
        if not re.search(r"\bUNTESTED\b", line):
            continue
        match = re.fullmatch(r"\s*(\S+)(?:\s+[v^])?\s+(\S+)(?:\s+[v^])?\s+"
                             r"([A-Za-z_ ()]+?)\s+UNTESTED\s+(.+?)\s*", line)
        require(match, "Unknown untested analysis coverage row")
        pin, ref, check, reason = match.groups()
        check = check_name(check)
        untested_counts[check] += 1
        if reason == "const" and pin in counterpart and check in ("recovery", "removal", "pulse_width"):
            constants.add(pin)
        elif (reason == "const" and check in ("data_check_setup", "data_check_hold")
              and pin.rsplit("/", 1)[0] == ref.rsplit("/", 1)[0]
              and (pin in counterpart and ref in reset_endpoints or ref in counterpart and pin in reset_endpoints)):
            pass
        elif (reason == "False Path" and pin in reset_endpoints and check in ("recovery", "removal")
                or reason == "No endpoint clock" and pin == ref and pin in reset_endpoints and check == "pulse_width"):
            pass
        else:
            unresolved.append({"pin": pin, "reference": ref, "check": check, "reason": reason})
            continue
        accounted[(check, reason)] += 1
    require(untested_counts == Counter({name: row["untested"] for name, row in checks.items() if row["untested"]}),
            "Native untested details are incomplete or do not match the summary")
    return {"checks": checks, "unresolved_untested": unresolved, "constant_async_pins": sorted(constants),
            "required_endpoint_counts": {name: len(pins) for name, pins in endpoints.items()},
            "accounted_untested": [{"check": key[0], "reason": key[1], "count": count}
                                   for key, count in sorted(accounted.items())]}


def timing_warnings(text, input_ports, reset_endpoints, *, propagated=True):
    native.clean_report(text, "AES timing assertions")
    summary, marker, details = text.partition("TIMING CHECK DETAIL")
    require(marker and "TIMING CHECK SUMMARY" in summary, "Missing native timing diagnostic tables")
    descriptions = {
        "no_drive": ("No drive assertion", set(input_ports)),
        "no_input_delay": ("No input delay assertion with respect to clock", {"clk", "reset_n"}),
        "uncons_endpoint": ("Unconstrained signal arriving at end point", set(reset_endpoints)),
    }
    warnings = {}
    for category, description, count in re.findall(r"(?m)^\s*([a-z][a-z_]+)\s+([^\n]+?)\s+(\d+)\s*$", summary):
        require(category not in warnings, "Duplicate native timing warning category")
        count = int(count)
        if category in descriptions:
            expected, allowed = descriptions[category]
            require(description == expected, "Native timing diagnostic description changed")
            pins = re.findall(r"(?m)^\s*(\S+)\s+"+re.escape(description)+r"\s+AV_TT\s*$", details)
            require(len(pins) == count and len(pins) == len(set(pins)), "Incomplete native timing diagnostic detail")
            unexpected = sorted(set(pins)-allowed)
        elif category == "ideal_clock_waveform" and not propagated and count == 1:
            unexpected = []
        else:
            unexpected = ["unqualified native diagnostic"]
        warnings[category] = {"count": count, "unexpected": unexpected}
    return {"warnings": warnings, "violations": sum(row["count"] for row in warnings.values() if row["unexpected"])}


def unconstrained_paths(text, reset_endpoints, constants, clock_sinks):
    native.clean_report(text, "AES unconstrained timing paths")
    paths = re.split(r"(?m)^\s*Path \d+:\s*$", text)[1:]
    if not paths:
        return native.parse_zero_check(text, "unconstrained")
    require(len(paths) < 10000, "Native unconstrained path report reached its cap")
    unexpected = []
    counts = Counter()
    for body in paths:
        start = re.findall(r"(?m)^\s*Startpoint:\s+\([RF]\)\s+(\S+)\s*$", body)
        end = re.findall(r"(?m)^\s*Endpoint:\s+\([RF]\)\s+(\S+)\s*$", body)
        require(len(start) == len(end) == 1, "Unknown native unconstrained path endpoint")
        first, last = start[0], end[0]
        if first == "reset_n" and last in reset_endpoints:
            counts["exact_source_reset_exception"] += 1
        elif first == "reset_n" and last in constants:
            counts["native_inactive_constant_async_pin"] += 1
        elif first == "clk" and last in clock_sinks:
            counts["clock_distribution_to_clock_pin"] += 1
        else:
            unexpected.append({"startpoint": first, "endpoint": last})
    return {"violations": len(unexpected), "explicit_native_paths": len(paths),
            "accounted_paths": dict(counts), "unresolved_paths": unexpected}


def electrical_check(all_checks, violators, kind, scope):
    for text in (all_checks, violators):
        native.clean_report(text, "native " + kind)
        require(re.search(r"(?im)^\s*Check type\s*:\s*"+kind+r"\s*$", text),
                "Native electrical report has the wrong check scope")
    pin = r"(?m)^\s*Pin\s*:\s*(\S+)\s+View\s*:\s*AV_TT\s*$"
    slack = r"(?im)^\s*slack\s*:\s*("+NUMBER+r")(?:\s*\((MET|VIOLATED)\))?\s*$"
    no_violations = re.search(r"(?im)^\s*No Violations found\.?\s*$", violators)
    rows = re.findall(pin, violators)
    slacks = re.findall(slack, violators)
    require(len(rows) == len(slacks) and bool(rows) != bool(no_violations),
            "Electrical violator inventory has no explicit completion")
    require(all(value(raw, kind) < 0 or status.upper() == "VIOLATED" for raw, status in slacks),
            "Native all-violators contains an unclassified row")
    if not scope["source_applicable"]:
        require(not rows and re.search(r"(?im)^\s*No Check found\.?\s*$", all_checks),
                "Source N/A conflicts with native electrical scope")
        return {"applicable": False, "violations": 0, "source_scope": scope}
    worst_pin = re.findall(pin, all_checks)
    worst_slack = re.findall(slack, all_checks)
    require(len(worst_pin) == len(worst_slack) == 1, "No native most-critical applicable electrical check")
    raw, status = worst_slack[0]
    worst = value(raw, kind)
    require(bool(rows) == (worst < 0 or status.upper() == "VIOLATED"), "Worst electrical check and all-violators disagree")
    return {"applicable": True, "violations": len(rows), "native_worst_slack": str(worst),
            "native_worst_pin": worst_pin[0], "source_scope": scope}
