#!/usr/bin/env python3
"""Offline, append-only assessments of the four retained V1 parser failures.

The CLI writes only under the repair assessments directory during C2. It
reparses all native measurement inputs and never launches a tool or a proof.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from genus_random import metrics
from genus_random.ledger import atomic_json

REPAIR = "repair/closure_20261024_r1"
TRIALS = ("seed_11_random_09", "seed_29_random_02", "seed_29_random_06", "seed_47_random_01")


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _ref(root, path):
    path = Path(path).resolve()
    return {"path": path.relative_to(root).as_posix(), "sha256": _sha(path)}


def _relative_values(value, root):
    if isinstance(value, dict):
        return {key: _relative_values(item, root) for key, item in value.items()}
    if isinstance(value, list):
        return [_relative_values(item, root) for item in value]
    if isinstance(value, str):
        prefix = str(root).replace("\\", "/") + "/"
        if value.replace("\\", "/").startswith(prefix):
            return value.replace("\\", "/")[len(prefix):]
    return value


def assessment(root, trial_id):
    """Return a new assessment; original receipts and ledgers are read-only."""
    root = Path(root).resolve()
    if trial_id not in TRIALS:
        raise ValueError("Only the four predeclared historical parser failures are in scope")
    started = time.time()
    trial_path = root / "results/trials" / (trial_id + ".json")
    original = _load(trial_path)
    initial_path = root / REPAIR / "assessments/parser_recovery_initial.json"
    initial = next(row for row in _load(initial_path)["assessments"] if row["original_trial_id"] == trial_id)
    if _sha(trial_path) != initial["original_trial_sha256"]:
        raise ValueError("Original historical trial differs from the retained C0 assessment")
    outcome = {
        "schema": "parser_recovery_assessment_v1", "repair_id": "closure_20261024_r1", "owner_phase": "C2",
        "original_trial_id": trial_id, "original_trial": _ref(root, trial_path),
        "original_trial_sha256": _sha(trial_path), "original_experiment_hash": original["experiment_hash"],
        "original_search_plan_hash": original["search_plan_hash"], "configuration": original["configuration"],
        "historical_status": "invalid_metrics", "historical_receipt": {
            key: original.get(key) for key in ("evidence_status", "ppa_feasible", "preservation_status", "eligible", "diagnostics")},
        "recovery_status": "unknown", "evidence_status": "invalid", "ppa_feasible": None,
        "proof_status": "not_run", "eligible": False, "eligibility_scope": "repair_overlay_only",
        "original_anytime_curve_backfilled": False, "new_synthesis_launches": 0, "new_proof_launches": 0,
        "technology_qualification_status": "unresolved", "physical_model_scope": "historical_V1_only",
        "PPA_promotion_allowed": False, "measurement": None, "diagnostics": [],
        "parser_revision": _sha(root / "src/genus_random/metrics.py"),
        "parser_implementation": _ref(root, root / "src/genus_random/metrics.py"),
        "parser_dependency": _ref(root, root / "src/genus_random/technology.py"),
        "assessment_implementation": _ref(root, Path(__file__)), "initial_assessment": _ref(root, initial_path),
    }
    try:
        qualification_path = root / REPAIR / "qualification/technology_qualification.json"
        qualification = _load(qualification_path)
        outcome["technology_qualification_status"] = qualification["status"]
        outcome["technology_qualification"] = _ref(root, qualification_path)
        lock_path = root / "experiment.lock.json"; lock = _load(lock_path)
        if lock["experiment_hash"] != original["experiment_hash"]:
            raise ValueError("Original trial/experiment identity differs")
        op = root / "runs/remote" / (trial_id + "_syn"); native = op / "native"
        job = _load(op / "job.json"); request = _load(op / "request.json")
        before = _load(op / "input_before.json"); after = _load(op / "input_after.json")
        expected_rows = [dict(row, actual_sha256=row["sha256"]) for row in job["input_bindings"]]
        if before != after or before != expected_rows:
            raise ValueError("Actual before/after native input guards disagree with the original job")
        state = _load(op / "state.json")
        if (state.get("status") != "complete" or state.get("returncode") != 0
                or state.get("remaining_owned_after_termination") != []
                or state.get("operation_id") != trial_id + "_syn"):
            raise ValueError("Original native execution did not durably complete")
        execution = original["synthesis_execution"]
        if execution.get("execution_status") != "completed" or execution.get("exit_code") != 0 or execution.get("remaining_owned") != []:
            raise ValueError("Historical native execution receipt is incomplete")
        environment = request["environment"]; remote_root = environment["SHA_ROOT"]
        if not remote_root.startswith("/user/"):
            raise ValueError("Unrecognized retained native project mapping")
        mappings = {remote_root: str(root), "/homes" + remote_root: str(root)}
        selected = []
        for row in job["input_bindings"]:
            path = metrics._mapped_path(row["path"], mappings)
            if _sha(path) != row["sha256"]:
                raise ValueError("Retained input bytes differ: " + row["path"])
            selected.append(path)
        period = lock["selected_period_s"]
        load = lock["resolved_contract"]["constraints"]["output_load"]["resolved_load_per_output_F"]
        expected = {"top": lock["resolved_contract"]["design"]["top"], "configuration": original["configuration"],
                    "period_s": period, "output_load_F": load, "input_bindings": job["input_bindings"],
                    "artifact_sha256": initial["raw_evidence"]["final.v"]["sha256"]}
        if (environment["SHA_TOP"] != expected["top"] or float(environment["SHA_PERIOD_S"]) != period
                or environment["SHA_LOAD_F"] != str(load)
                or {"syn_generic_effort": environment["SHA_GENERIC"], "syn_map_effort": environment["SHA_MAP"],
                    "syn_opt_effort": environment["SHA_OPT"]} != expected["configuration"]):
            raise ValueError("Original request differs from the frozen measurement contract")
        libraries = [path for path in selected if path.suffix == ".lib"]
        lefs = [path for path in selected if path.suffix == ".lef"]
        measurement = metrics.parse_native_run(native, expected_identity=expected, library_paths=libraries,
                                               lef_paths=lefs, path_mappings=mappings)
        ppa = metrics.assess_ppa(measurement)
        outcome.update(measurement=_relative_values(measurement, root), evidence_status="valid",
            recovery_status="valid_feasible_unproved" if ppa["ppa_feasible"] else "valid_infeasible",
            ppa_feasible=ppa["ppa_feasible"], ppa_assessment=ppa,
            proof_required_for_infeasibility=False,
            proof_required_before_any_candidate_adoption=bool(ppa["ppa_feasible"]),
            native_report_sha256=_sha(native / "design_rules.rpt"),
            original_measurement_contract=_ref(root, lock_path), expected_identity=expected,
            input_guards={name: _ref(root, op / name) for name in ("job.json", "request.json", "state.json", "input_before.json", "input_after.json", "synthesize.tcl")},
            bound_input_files=[_ref(root, path) for path in selected],
            raw_evidence={path.name: _ref(root, path) for path in sorted(native.iterdir())
                          if path.is_file() and (path.suffix in (".tsv", ".rpt", ".sdc", ".txt") or path.name == "final.v")},
            relocated_input_mapping={prefix: "." for prefix in mappings},
            original_parser=_ref(root, root / REPAIR / "history/source/src/genus_random/metrics.py"))
    except (metrics.MetricsError, ValueError, OSError, KeyError, StopIteration) as error:
        outcome["diagnostics"].append(str(error))
    outcome.update(assessed_at_utc=datetime.now(timezone.utc).isoformat(), assessed_epoch_utc=time.time(),
                   elapsed_seconds=time.time() - started, cost_scope="offline recovery nested in C2; no added EDA")
    if _sha(trial_path) != outcome["original_trial_sha256"]:
        raise ValueError("Historical trial changed during offline assessment")
    return outcome


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv); root = args.root.resolve()
    output = (args.output or root / REPAIR / "assessments").resolve()
    if not output.is_relative_to(root / REPAIR / "assessments"):
        parser.error("Recovery output must remain under this repair assessments directory")
    from genus_random.closure_budget import ClosureBudget
    budget = ClosureBudget(root / REPAIR); phase = budget.active("C2")
    ledger = root / "runs/ledger.jsonl"; original_ledger_hash = _sha(ledger)
    started = time.time(); results = []
    for trial_id in TRIALS:
        budget.active("C2")
        destination = output / (trial_id + ".json")
        if destination.exists(): raise FileExistsError("Assessment already exists; retain its original timestamp: " + str(destination))
        result = assessment(root, trial_id); budget.active("C2")
        atomic_json(destination, result); results.append(_ref(root, destination))
    if _sha(ledger) != original_ledger_hash:
        raise ValueError("Historical ledger changed during recovery")
    summary = {"schema": "parser_recovery_summary_v1", "owner_phase": "C2", "phase_deadline_utc": phase["original_deadline_utc"],
        "assessments": results, "historical_ledger": _ref(root, ledger), "original_history_modified": False,
        "elapsed_seconds": time.time() - started, "completed_utc": time.time(), "new_native_jobs": 0,
        "valid_infeasible_count": sum(_load(root / ref["path"])["recovery_status"] == "valid_infeasible" for ref in results)}
    atomic_json(output / "parser_recovery_summary.json", summary)
    print(json.dumps(summary, sort_keys=True)); return 0 if summary["valid_infeasible_count"] == 4 else 2


if __name__ == "__main__":
    raise SystemExit(main())
