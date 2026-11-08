"""Conformal failure diagnostics. These records cannot establish equivalence."""
import re

from R9.native.scientific import preservation_merge as flat


def comparison_diagnostics(text):
    record = {"native_verdict": None, "counts": {}, "aborted_points": [], "inventory_complete": False}
    try:
        verification = flat._section(text, "verification")
        verdicts = re.findall(r"(?mi)^\s*\d+\. Compare Results:\s*(\S+)\s*$", verification)
        count_rows = re.findall(r"(?mi)^\s*Number of (EQ|NON-EQ|Aborted|Uncompared) compare points\s*:\s*(\d+)\s*$", verification)
        counts = {name.lower().replace("non-eq", "neq"): int(n) for name, n in count_rows}
        record.update(native_verdict=verdicts[0].upper() if len(verdicts) == 1 else None, counts=counts)
        compared, merges = flat._comparison_points(flat._section(text, "comparison"))
        counts_from_points = dict.fromkeys(("eq", "neq", "aborted", "uncompared"), 0)
        for point in compared+merges:
            status = point["status"].lower()
            if status.startswith("abort"):
                counts_from_points["aborted"] += 1
                record["aborted_points"].append({
                    "golden": point["golden"][-1], "revised": point["revised"][-1],
                    "point_kind": point["golden"][-2], "native_status": point["status"]})
            elif status.startswith("equivalent"):
                counts_from_points["eq"] += 1
            elif status.startswith("non-equivalent"):
                counts_from_points["neq"] += 1
            elif status.startswith("uncompared"):
                counts_from_points["uncompared"] += 1
            else:
                return record
        record["inventory_complete"] = (len(count_rows) == 4 and len(verdicts) == 1 and counts == counts_from_points)
    except ValueError as error:
        record["inventory_issue"] = str(error)
    return record


def classify(text, stage, *, status, reasons, binding_verified, setup_verified, global_limited=False):
    inventory = comparison_diagnostics(text)
    counts = inventory["counts"]
    diagnostics = "\n".join([*reasons, *stage.get("diagnostics", [])])
    native_failures = text + "\n" + diagnostics
    if status == "PASS_PROVEN":
        cause = "COMPLETE_EQUIVALENCE"
    elif status == "NEQ":
        cause = "COMPLETE_COUNTEREXAMPLE"
    elif status == "TIMEOUT":
        cause = "GLOBAL_DEADLINE" if global_limited else "PROCESS_TIMEOUT"
    elif stage["state"] == "RESOURCE_CANCELLED" or re.search(r"(?i)MEMORY_RESERVE_OR_GROWTH|STORAGE_HEADROOM", diagnostics):
        cause = "RESOURCE_STOP"
    elif re.search(r"(?im)(?:licen[cs]e|checkout)[^\n]*(?:denied|failed|unavailable|not available)|"
                   r"(?:unable|failed) to (?:check\s*out|obtain)[^\n]*licen[cs]e", native_failures):
        cause = "LICENSE_FAILURE"
    elif not binding_verified:
        cause = "IDENTITY_MISMATCH" if diagnostics else "UNCLASSIFIED"
    elif re.search(r"(?im)undefined (?:module|cells?)\b(?!\s*:)|cannot find (?:cell|module)|unresolved (?:module|cell)|"
                   r"black box due to undefined cells:\s*yes", native_failures):
        cause = "MISSING_MODEL"
    elif (setup_verified and inventory["inventory_complete"] and inventory["native_verdict"] == "ABORT"
          and counts["aborted"] > 0):
        cause = "SOLVER_ABORT"
    elif not inventory["inventory_complete"]:
        cause = "INCOMPLETE_REPORT"
    elif counts.get("uncompared") or counts.get("aborted") or re.search(r"(?i)coverage|unmapped|not.?mapped", diagnostics):
        cause = "UNRESOLVED_COVERAGE"
    else:
        cause = "UNCLASSIFIED"
    efforts = re.findall(r"(?mi)^\s*Compare effort\s*:\s*(\S+)\s*$", text)
    return {**inventory, "cause": cause, "native_exit": stage.get("exit_code"),
            "execution_state": stage["state"], "raw_log": stage.get("stdout"),
            "compare_effort": efforts[0].lower() if len(efforts) == 1 else None,
            "identity_verified": binding_verified, "setup_verified": setup_verified,
            "same_obligation_solver_retry_enabled": False}
