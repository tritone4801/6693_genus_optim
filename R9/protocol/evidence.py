"""Validate audited receipt data and conservatively summarize an R9 study.

This is a schema/decision-policy validator, NOT a Cadence log parser. The caller
must independently audit the raw evidence before setting audit.audited=True.
No function in this module launches tools, contacts a server, or creates owners.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys


SCHEMA = "auto_vlsi_r9_receipt_v1"
CONTRACT_SCHEMA = "auto_vlsi_r9_evidence_contract_v1"
IDENTITIES = ("golden_sources_sha256", "constraints_sha256", "model_id", "toolchain_id")
ELECTRICAL_RULES = ("transition", "capacitance", "fanout")
EXECUTION_STATES = {"completed", "tool_error", "timeout", "incomplete"}
ROLES = {"baseline", "search", "confirmation", "diagnostic"}
PROOF_SCOPE = "original_rtl_to_final_netlist"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
TOKEN = re.compile(r"[A-Za-z0-9_.:-]{1,160}\Z")


class ValidationError(ValueError):
    """A receipt cannot be trusted by this offline policy."""


def _object(value, name):
    if not isinstance(value, dict):
        raise ValidationError(f"{name} must be an object")
    return value


def _number(value, name, *, minimum=None, strictly_positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValidationError(f"{name} must be a finite number, not a boolean")
    if minimum is not None and value < minimum:
        raise ValidationError(f"{name} must be >= {minimum}")
    if strictly_positive and value <= 0:
        raise ValidationError(f"{name} must be positive")
    return float(value)


def _integer(value, name, *, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValidationError(f"{name} must be an integer >= {minimum}")
    return value


def _boolean(value, name):
    if type(value) is not bool:
        raise ValidationError(f"{name} must be a boolean")
    return value


def _hash(value, name):
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        raise ValidationError(f"{name} must be an exact lowercase SHA-256")
    return value


def _token(value, name):
    if not isinstance(value, str) or not TOKEN.fullmatch(value):
        raise ValidationError(f"{name} must be a nonempty identifier")
    return value


def _reject_nonfinite(value):
    """Reject NaN/Infinity even in fields that do not enter the objective."""
    if isinstance(value, float) and not math.isfinite(value):
        raise ValidationError("non-finite number in receipt")
    if isinstance(value, dict):
        for item in value.values():
            _reject_nonfinite(item)
    elif isinstance(value, list):
        for item in value:
            _reject_nonfinite(item)


def validate_contract(contract):
    contract = _object(contract, "contract")
    _reject_nonfinite(contract)
    if contract.get("schema") != CONTRACT_SCHEMA:
        raise ValidationError("unsupported evidence contract schema")
    identity = _object(contract.get("identity"), "contract.identity")
    for key in IDENTITIES:
        (_hash if key.endswith("sha256") else _token)(identity.get(key), f"contract.identity.{key}")
    for category in ("recipes", "variants"):
        registry = _object(contract.get(category), f"contract.{category}")
        if not registry:
            raise ValidationError(f"contract.{category} cannot be empty")
        for name, checksum in registry.items():
            _token(name, category + " name")
            _hash(checksum, category + "." + name)
    original = contract.get("original_variant_id", "original")
    if contract["variants"].get(original) != identity["golden_sources_sha256"]:
        raise ValidationError("original variant must bind exactly the original golden source set")
    recipes = contract.get("baseline_recipes")
    if (not isinstance(recipes, list) or not recipes or len(set(recipes)) != len(recipes)
            or any(name not in contract["recipes"] for name in recipes)):
        raise ValidationError("baseline_recipes must be unique registered recipes")
    _integer(contract.get("expected_output_bits"), "expected_output_bits", minimum=1)
    if _integer(contract.get("required_repeat_count", 2), "required_repeat_count", minimum=2) < 2:
        raise ValidationError("at least two fresh repeats are required")
    low = _number(contract.get("target_gain_min", .01), "target_gain_min", minimum=0)
    high = _number(contract.get("target_gain_stretch", .03), "target_gain_stretch", minimum=0)
    if not 0 < low <= high < 1:
        raise ValidationError("targets must satisfy 0 < min <= stretch < 1")
    _hash(contract.get("proof_assumptions_sha256"), "proof_assumptions_sha256")
    return contract


def _timing(receipt):
    timing = _object(receipt.get("timing"), "timing")
    complete = _number(timing.get("complete_wall_s"), "complete_wall_s", minimum=0)
    final = _boolean(timing.get("cost_final"), "timing.cost_final")
    stages = _object(timing.get("native_stage_wall_s", {}), "native_stage_wall_s")
    stage_total = 0.0
    for name, cost in stages.items():
        _token(name, "native stage name")
        stage_total += _number(cost, "native_stage_wall_s." + name, minimum=0)
    if stage_total > complete + 1e-6:
        raise ValidationError("nested native-stage wall times exceed complete trial wall time")
    if ("owner_start_elapsed_s" in timing) != ("owner_end_elapsed_s" in timing):
        raise ValidationError("both owner elapsed endpoints are required together")
    interval = None
    if "owner_start_elapsed_s" in timing:
        start = _number(timing["owner_start_elapsed_s"], "owner_start_elapsed_s", minimum=0)
        end = _number(timing["owner_end_elapsed_s"], "owner_end_elapsed_s", minimum=0)
        if end - start + 1e-6 < complete:
            raise ValidationError("owner interval must enclose the complete trial")
        interval = [start, end]
    cpu = timing.get("measured_cpu_s")
    if cpu is not None:
        cpu = _number(cpu, "measured_cpu_s", minimum=0)
    return {"complete_wall_s": complete, "cost_final": final,
            "native_wall_s": stage_total, "other_trial_wall_s": complete - stage_total,
            "measured_cpu_s": cpu, "owner_interval_s": interval}


def _measurement(receipt):
    measured = _object(receipt.get("measurement"), "measurement")
    area = _number(measured.get("area_library_area"), "area_library_area", strictly_positive=True)
    wns = _number(measured.get("setup_wns_s"), "setup_wns_s")
    tns = _number(measured.get("setup_tns_s"), "setup_tns_s")
    if tns > 0:
        raise ValidationError("setup_tns_s cannot be positive")
    setup_violations = _integer(measured.get("setup_violations"), "setup_violations")
    for flag in ("setup_coverage_complete", "electrical_coverage_complete", "sdc_audit_pass", "area_consistency_pass"):
        if _boolean(measured.get(flag), "measurement." + flag) is not True:
            raise ValidationError(flag + " must pass before a measured feasibility verdict")
    if measured.get("area_basis") != "source_liberty_leaf_sum":
        raise ValidationError("area must use source-Liberty leaf-cell summation")
    applicable = _object(measured.get("electrical_applicability"), "electrical_applicability")
    violations = _object(measured.get("electrical_violations"), "electrical_violations")
    if set(applicable) != set(ELECTRICAL_RULES) or set(violations) != set(ELECTRICAL_RULES):
        raise ValidationError("all electrical rules need an explicit applicability and result")
    electrical_ok = True
    for rule in ELECTRICAL_RULES:
        applies = _boolean(applicable[rule], "electrical_applicability." + rule)
        value = violations[rule]
        if applies:
            electrical_ok &= _integer(value, "electrical_violations." + rule) == 0
        elif value is not None:
            raise ValidationError("a non-applicable rule must be null, never an invented zero")
    setup_ok = wns >= 0 and tns == 0 and setup_violations == 0
    return {"area_library_area": area, "setup_wns_s": wns, "setup_tns_s": tns,
            "setup_feasible": setup_ok, "electrical_feasible": electrical_ok,
            "positive_setup_margin": wns > 0}


def _proof(receipt, contract):
    proof = receipt.get("proof")
    if proof is None:
        return "proof_unknown"
    proof = _object(proof, "proof")
    status = proof.get("status")
    if status in ("unknown", "not_run"):
        return "proof_unknown"
    if status not in ("pass", "fail"):
        raise ValidationError("unknown proof status")
    if proof.get("scope") != PROOF_SCOPE:
        raise ValidationError("candidate-to-netlist proof is insufficient; original golden-to-final-netlist is required")
    bindings = {"golden_sources_sha256": contract["identity"]["golden_sources_sha256"],
                "candidate_sources_sha256": receipt["candidate"]["sources_sha256"],
                "revised_netlist_sha256": receipt.get("netlist_sha256"),
                "assumptions_sha256": contract["proof_assumptions_sha256"]}
    for name, expected in bindings.items():
        actual = _hash(proof.get(name), "proof." + name)
        if actual != _hash(expected, "expected " + name):
            raise ValidationError("proof binding mismatch: " + name)
    if status == "fail":
        return "proof_failed"
    for flag in ("full_top", "reset_contract_preserved", "normal_completion"):
        if _boolean(proof.get(flag), "proof." + flag) is not True:
            raise ValidationError("proof." + flag + " must be true")
    for count in ("blackboxes", "cutpoints", "unmapped_points"):
        if _integer(proof.get(count), "proof." + count) != 0:
            raise ValidationError("unqualified proof scope: " + count)
    if _integer(proof.get("covered_public_output_bits"), "covered_public_output_bits") != contract["expected_output_bits"]:
        raise ValidationError("full declared public-output coverage is missing")
    return "pass"


def validate_receipt(receipt, contract, *, allow_synthetic=False):
    """Validate a declared independently audited receipt; no raw proof is replayed."""
    validate_contract(contract)
    receipt = _object(receipt, "receipt")
    _reject_nonfinite(receipt)
    timing = _timing(receipt)
    if receipt.get("schema") != SCHEMA:
        raise ValidationError("unsupported receipt schema")
    run_id = _token(receipt.get("run_id"), "run_id")
    synthetic = _boolean(receipt.get("synthetic"), "synthetic")
    if synthetic and not allow_synthetic:
        raise ValidationError("synthetic example is not native research evidence")
    fresh = _boolean(receipt.get("fresh_execution"), "fresh_execution")
    role = receipt.get("role")
    if role not in ROLES:
        raise ValidationError("unknown receipt role")
    identity = _object(receipt.get("identity"), "identity")
    for name in IDENTITIES:
        if identity.get(name) != contract["identity"][name]:
            raise ValidationError("identity mismatch: " + name)
    candidate = _object(receipt.get("candidate"), "candidate")
    for name in ("variant_id", "recipe_id"):
        _token(candidate.get(name), "candidate." + name)
    for category, name, checksum in (("variants", "variant_id", "sources_sha256"),
                                    ("recipes", "recipe_id", "recipe_sha256")):
        actual = _hash(candidate.get(checksum), "candidate." + checksum)
        if contract[category].get(candidate[name]) != actual:
            raise ValidationError("unregistered or mismatched candidate binding: " + name)
    execution = receipt.get("execution_status")
    if execution not in EXECUTION_STATES:
        raise ValidationError("unknown execution_status")
    # Partial measurements are never a reward, but malformed numeric data is
    # still rejected rather than hidden behind a non-passing execution status.
    partial = receipt.get("measurement")
    if isinstance(partial, dict):
        for name in ("area_library_area", "setup_wns_s", "setup_tns_s"):
            if name in partial and partial[name] is not None:
                _number(partial[name], "measurement." + name,
                        strictly_positive=(name == "area_library_area"))
        if "setup_violations" in partial and partial["setup_violations"] is not None:
            _integer(partial["setup_violations"], "measurement.setup_violations")
    if execution != "incomplete" and timing["cost_final"] is not True:
        raise ValidationError("terminal execution requires final complete wall cost")
    result = {"run_id": run_id, "status": execution, "eligible": False, "role": role,
              "candidate": dict(candidate), "fresh_execution": fresh, "synthetic": synthetic,
              "validation_scope": "audited_receipt_policy_only", **timing}
    if execution != "completed":
        return result
    audit = _object(receipt.get("audit"), "audit")
    if _boolean(audit.get("audited"), "audit.audited") is not True:
        raise ValidationError("completed receipt requires an independent raw-evidence audit declaration")
    _token(audit.get("audit_id"), "audit.audit_id")
    _hash(audit.get("raw_evidence_sha256"), "audit.raw_evidence_sha256")
    _hash(receipt.get("netlist_sha256"), "netlist_sha256")
    proof = _proof(receipt, contract)
    if proof != "pass":
        result["status"] = proof
        return result
    measured = _measurement(receipt)
    feasible = measured["setup_feasible"] and measured["electrical_feasible"]
    result.update(measured, status="valid_feasible" if feasible else "valid_infeasible", eligible=feasible,
                  proof_status="pass", audit_id=audit["audit_id"],
                  raw_evidence_sha256=audit["raw_evidence_sha256"])
    return result


def validate_many(receipts, contract, *, allow_synthetic=False):
    """Keep rejection records and their known cost instead of silently dropping them."""
    validate_contract(contract)
    results = []
    seen = set()
    for index, receipt in enumerate(receipts):
        try:
            result = validate_receipt(receipt, contract, allow_synthetic=allow_synthetic)
            if result["run_id"] in seen:
                raise ValidationError("duplicate run_id cannot represent independent repeats")
            seen.add(result["run_id"])
            results.append(result)
        except (ValidationError, TypeError, KeyError) as error:
            rejected = {"record_index": index, "run_id": receipt.get("run_id") if isinstance(receipt, dict) else None,
                        "status": "rejected", "eligible": False, "reason": str(error),
                        "validation_scope": "audited_receipt_policy_only"}
            try:
                rejected.update(_timing(receipt))
            except (ValidationError, TypeError, AttributeError):
                rejected.update(complete_wall_s=None, cost_final=False)
            results.append(rejected)
    return results


def analyze(receipts, contract, *, owner_elapsed_s=None, allow_synthetic=False):
    """Return observations and a conservative confirmed area-gain claim, if justified."""
    rows = validate_many(receipts, contract, allow_synthetic=allow_synthetic)
    costs = [row["complete_wall_s"] for row in rows if row.get("complete_wall_s") is not None]
    summed = math.fsum(costs)
    cost_complete = all(row["status"] != "rejected" and row.get("complete_wall_s") is not None
                        and row.get("cost_final") for row in rows)
    if owner_elapsed_s is not None:
        owner_elapsed_s = _number(owner_elapsed_s, "owner_elapsed_s", minimum=0)
        if owner_elapsed_s + 1e-6 < summed:
            raise ValidationError("owner elapsed cannot be less than the serial sum of observed trial walls")
    summary = {"schema": "auto_vlsi_r9_analysis_v1", "validation_scope": "audited_receipt_policy_only",
               "native_evidence_replayed": False, "statuses": dict(Counter(r["status"] for r in rows)),
               "rows": rows, "complete_trial_wall_sum_s": summed,
               "cost_accounting_final": cost_complete, "owner_elapsed_s": owner_elapsed_s,
               "owner_nontrial_wall_s": None if owner_elapsed_s is None else owner_elapsed_s - summed,
               "cpu_seconds": None, "confirmed_gain_fraction": None, "target_status": "unconfirmed",
               "claim_limit": "Policy validity assumes separately audited native evidence; it does not prove it."}
    cpu = [row.get("measured_cpu_s") for row in rows]
    if cpu and all(value is not None for value in cpu):
        summary["cpu_seconds"] = math.fsum(cpu)
    usable = [r for r in rows if r["status"] == "valid_feasible" and r["fresh_execution"]]
    original = contract.get("original_variant_id", "original")
    baseline_rows = [r for r in usable if r["candidate"]["variant_id"] == original
                     and r["candidate"]["recipe_id"] in contract["baseline_recipes"] and r["role"] == "baseline"]
    if not baseline_rows:
        summary["reason"] = "no fresh qualified predeclared original-RTL baseline"
        return summary
    baseline = min(baseline_rows, key=lambda r: (r["area_library_area"], r["candidate"]["recipe_id"], r["run_id"]))
    baseline_recipe = baseline["candidate"]["recipe_id"]
    baseline_repeat = [r for r in baseline_rows if r["candidate"]["recipe_id"] == baseline_recipe]
    baseline_area = min(r["area_library_area"] for r in baseline_repeat)
    summary["baseline"] = {"recipe_id": baseline_recipe, "minimum_area": baseline_area,
                           "fresh_repeat_count": len(baseline_repeat),
                           "distinct_raw_evidence_count": len({r["raw_evidence_sha256"] for r in baseline_repeat}),
                           "run_ids": [r["run_id"] for r in baseline_repeat]}
    candidates = [r for r in usable if r["role"] in ("search", "confirmation")]
    if candidates:
        best = min(candidates, key=lambda r: (r["area_library_area"], r["run_id"]))
        summary["observed_best"] = {"candidate": best["candidate"], "area_library_area": best["area_library_area"],
                                    "gain_fraction": (baseline_area - best["area_library_area"]) / baseline_area,
                                    "run_id": best["run_id"], "claim": "unconfirmed observation"}
    count = contract.get("required_repeat_count", 2)
    qualified_baseline_recipes = {r["candidate"]["recipe_id"] for r in rows
                                 if r["status"] in ("valid_feasible", "valid_infeasible")
                                 and r["fresh_execution"] and r["role"] == "baseline"
                                 and r["candidate"]["variant_id"] == original}
    missing_baselines = sorted(set(contract["baseline_recipes"]) - qualified_baseline_recipes)
    if missing_baselines:
        summary["reason"] = "predeclared baseline recipe qualification incomplete"
        summary["missing_baseline_recipes"] = missing_baselines
        return summary
    selected_baseline_attempts = [r for r in rows if r.get("role") == "baseline"
                                 and r.get("fresh_execution")
                                 and r.get("candidate", {}).get("variant_id") == original
                                 and r.get("candidate", {}).get("recipe_id") == baseline_recipe]
    if any(r["status"] != "valid_feasible" for r in selected_baseline_attempts):
        summary["reason"] = "selected baseline has an unqualified or infeasible fresh repeat"
        return summary
    if len({r["raw_evidence_sha256"] for r in baseline_repeat}) < count:
        summary["reason"] = "selected strongest baseline lacks required fresh repeats"
        return summary
    groups = defaultdict(list)
    for row in candidates:
        c = row["candidate"]
        groups[(c["variant_id"], c["recipe_id"], c["sources_sha256"], c["recipe_sha256"])].append(row)
    confirmed = []
    for key, group in groups.items():
        all_attempts = [r for r in rows if r.get("fresh_execution") and r.get("role") in ("search", "confirmation")
                        and tuple(r.get("candidate", {}).get(k) for k in
                                  ("variant_id", "recipe_id", "sources_sha256", "recipe_sha256")) == key]
        if any(r["status"] != "valid_feasible" for r in all_attempts):
            continue
        if (len({r["raw_evidence_sha256"] for r in group}) < count
                or not any(r["role"] == "confirmation" for r in group)):
            continue
        maximum = max(r["area_library_area"] for r in group)
        confirmed.append({"candidate": group[0]["candidate"], "maximum_repeat_area": maximum,
                          "fresh_repeat_count": len(group), "run_ids": [r["run_id"] for r in group],
                          "distinct_raw_evidence_count": len({r["raw_evidence_sha256"] for r in group}),
                          "gain_fraction": (baseline_area - maximum) / baseline_area})
    if not confirmed:
        summary["reason"] = "no candidate has required fresh repeats including independent confirmation"
        return summary
    selected = min(confirmed, key=lambda r: (r["maximum_repeat_area"], r["candidate"]["variant_id"], r["candidate"]["recipe_id"]))
    gain = selected["gain_fraction"]
    summary.update(confirmed_candidate=selected, confirmed_gain_fraction=gain,
                   target_status="stretch_met" if gain >= contract.get("target_gain_stretch", .03)
                   else "target_met" if gain >= contract.get("target_gain_min", .01)
                   else "below_target", reason="conservative min-baseline / max-candidate repeat comparison")
    if any(r.get("synthetic") for r in rows):
        summary["target_status"] = "synthetic_demonstration_only"
        summary["native_performance_claim"] = False
    if any(r["status"] == "rejected" for r in rows):
        summary["target_status"] = "unconfirmed"
        summary["confirmed_gain_fraction"] = None
        summary["reason"] = "rejected records require independent audit before a campaign-level confirmed claim"
    return summary


def _strict_json(text):
    def fail(value):
        raise ValidationError("non-standard JSON numeric constant: " + value)
    return json.loads(text, parse_constant=fail)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "analyze"))
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--receipts", type=Path, required=True, help="JSONL audited receipt input")
    parser.add_argument("--owner-elapsed-s", type=float)
    parser.add_argument("--allow-synthetic", action="store_true", help="test/example mode; never native claims")
    args = parser.parse_args(argv)
    try:
        contract = _strict_json(args.contract.read_text())
        receipts = [_strict_json(line) for line in args.receipts.read_text().splitlines() if line.strip()]
        result = (validate_many(receipts, contract, allow_synthetic=args.allow_synthetic)
                  if args.command == "validate" else
                  analyze(receipts, contract, owner_elapsed_s=args.owner_elapsed_s, allow_synthetic=args.allow_synthetic))
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        rows = result if isinstance(result, list) else result["rows"]
        return 2 if any(row["status"] == "rejected" for row in rows) else 0
    except (ValidationError, OSError, json.JSONDecodeError, TypeError, KeyError) as error:
        print(json.dumps({"status": "rejected", "reason": str(error), "native_tools_launched": 0}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
