"""Reports only inside the owning persisted finalization allowance.

No simulation, proposal, selection-state mutation or new budget is performed.
Absent native outcomes remain absent. SVG plots use only certified points.
"""
from __future__ import annotations

import csv
import html
import io
import json
import math
from pathlib import Path
import statistics
import time

from .budget import Budget
from .ledger import atomic_json, canonical_json

SEEDS = (11, 29, 47)


def _read(path, default=None):
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else default


def _number(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def _guard(root, seed, snapshot=None):
    budget = Budget(root)
    row = budget.phase("finalize_" + str(seed))
    if row["status"] != "active" or time.time() >= row["deadline_utc"]:
        raise ValueError("Reporting requires the original active finalization deadline")
    if snapshot:
        supplied = snapshot.get("phases", {}).get(row["phase_id"], snapshot if snapshot.get("phase_id") == row["phase_id"] else None)
        if supplied and supplied.get("deadline_utc") != row["deadline_utc"]:
            raise ValueError("Caller reporting deadline differs from the ledger")
    return budget.snapshot()


def _write(root, seed, path, text):
    _guard(root, seed)
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".reporting.tmp")
    if isinstance(text, bytes): temporary.write_bytes(text)
    else: temporary.write_text(text, encoding="utf-8", newline="\n")
    _guard(root, seed)
    temporary.replace(path)
    _guard(root, seed)


def _certified(row):
    measurement = row.get("measurement") or {}
    proof = row.get("preservation") or {}
    artifact = measurement.get("artifacts", {}).get("netlist", {}).get("sha256")
    return bool(row.get("eligible") is True and row.get("evidence_status") == "valid"
                and measurement.get("ppa_feasible") is True and proof.get("qualified") is True
                and measurement.get("identity_verified") is True and measurement.get("coverage_complete") is True
                and proof.get("preservation_status") == "pass" and artifact
                and proof.get("artifact_sha256") == artifact
                and all((row.get(key) or {}).get("accepted_before_deadline") is True for key in ("synthesis_execution", "proof_execution")))


def _area(row):
    value = (row.get("measurement") or {}).get("mapped_standard_cell_area")
    return float(value) if _number(value) and value > 0 else None


def _duration(execution):
    value = (execution or {}).get("elapsed_seconds", (execution or {}).get("elapsed_s"))
    return float(value) if _number(value) and value >= 0 else 0.0


def _taxonomy(row):
    if _certified(row): return "eligible"
    if row.get("execution_status") not in {"completed", None}: return row["execution_status"]
    if any((row.get(k) or {}).get("accepted_before_deadline") is False for k in ("synthesis_execution", "proof_execution")): return "late_excluded"
    if row.get("evidence_status") != "valid": return "invalid_or_missing_metrics"
    if row.get("preservation_status") == "mismatch": return "preservation_mismatch"
    if row.get("ppa_feasible") is False: return "PPA_infeasible"
    return "preservation_or_eligibility_unknown"


def _gain(reference, area):
    return 100.0 * (reference - area) / reference if reference and area else None


def _seed(root, seed, budget_snapshot):
    root = Path(root)
    state = _read(root / "results" / "seeds" / (str(seed) + ".json"), {})
    records, missing = [], []
    for run_id in state.get("attempts", []):
        record = _read(root / "results" / "trials" / (run_id + ".json"))
        if record is None: missing.append(run_id)
        elif record.get("run_id") != run_id or record.get("seed") not in {None, seed}: raise ValueError("Foreign seed trial identity")
        else: records.append(record)
    phases = budget_snapshot["phases"]
    search = phases.get("search_" + str(seed), {})
    start, deadline = search.get("started_utc"), search.get("deadline_utc")
    completed = [r for r in records if _certified(r) and _area(r) is not None and _number(r.get("ended_utc"))
                 and _number(start) and _number(deadline) and start <= r["ended_utc"] <= deadline]
    completed.sort(key=lambda r: (r["ended_utc"], r["run_id"]))
    timeline, best = [], None
    for row in completed:
        key = (_area(row), row["elapsed_seconds"], canonical_json(row["configuration"]))
        if best is None or key < best:
            best = key
            timeline.append({"charged_search_s": row["ended_utc"] - start, "area": key[0], "run_id": row["run_id"], "role": row.get("role")})
    controls = [r for r in completed if r.get("role") in {"reference_medium", "strong_high"}]
    medium = next((r for r in controls if r.get("role") == "reference_medium"), None)
    control_area = min((_area(r) for r in controls), default=None)
    medium_area = _area(medium) if medium else None
    selected_id, repeat_id = state.get("selected_run_id"), state.get("confirmation_run_id")
    selected = _read(root / "results/trials" / (selected_id + ".json")) if selected_id else None
    repeat = _read(root / "results/trials" / (repeat_id + ".json")) if repeat_id else None
    replay = state.get("proof_replay") or {}
    # Campaign.finalize persists the preservation receipt directly. Earlier
    # report-state drafts wrapped that same receipt in {"receipt": ...}.
    replay_receipt = replay.get("receipt", replay) if isinstance(replay, dict) else {}
    if isinstance(replay_receipt, str): replay_receipt = _read(replay_receipt, {})
    if not isinstance(replay_receipt, dict): replay_receipt = {}
    original_hash = ((selected or {}).get("measurement") or {}).get("artifacts", {}).get("netlist", {}).get("sha256")
    replay_valid = bool(original_hash and replay_receipt.get("qualified") is True and replay_receipt.get("preservation_status") == "pass" and replay_receipt.get("artifact_sha256") == original_hash)
    area_spread = slack_spread = None
    if selected and repeat and _area(selected) is not None and _area(repeat) is not None:
        areas = [_area(selected), _area(repeat)]
        area_spread = (max(areas)-min(areas))/statistics.median(areas)
        slacks = [(r.get("measurement") or {}).get("worst_setup_slack_s") for r in (selected, repeat)]
        if all(_number(x) for x in slacks): slack_spread = max(slacks)-min(slacks)
    spread_triggered = area_spread is not None and slack_spread is not None and (area_spread > .001 or slack_spread > 5e-12)
    confirmed = bool(state.get("confirmed") is True and selected and repeat and _certified(selected) and _certified(repeat) and replay_valid and not spread_triggered)
    taxonomy = {}
    for row in records: taxonomy[_taxonomy(row)] = taxonomy.get(_taxonomy(row), 0) + 1
    measured = [r for r in records if r.get("evidence_status") == "valid" and r.get("measurement")]
    denominator = len(records) + len(missing)
    counts = {"attempted": denominator, "records_present": len(records), "missing_records": len(missing),
              "completed": sum(r.get("execution_status") == "completed" for r in records), "PPA_measured": len(measured),
              "timing_feasible": sum(_number(r["measurement"].get("worst_setup_slack_s")) and r["measurement"]["worst_setup_slack_s"] >= 0 and r["measurement"].get("setup_violations") == 0 for r in measured),
              "electrical_feasible": sum(all(r["measurement"].get(k) == 0 for k in ("max_transition_violations", "max_capacitance_violations", "fanout_violations")) for r in measured),
              "eligible": len(completed), "denominator": "all attempted search/control trials including missing receipts"}
    first_gain = next((r["ended_utc"]-start for r in completed if r.get("role") == "random" and control_area is not None and _area(r) < control_area), None)
    synthesis = sum(_duration(r.get("synthesis_execution")) for r in records)
    proof = sum(_duration(r.get("proof_execution")) for r in records)
    total_trials = sum(r.get("elapsed_seconds", 0) for r in records if _number(r.get("elapsed_seconds")))
    charged = budget_snapshot.get("phase_charged_s", {})
    search_charge = charged.get("search_" + str(seed), 0.0)
    finalize_charge = charged.get("finalize_" + str(seed), 0.0)
    summary = {"seed": seed, "status": state.get("phase", "not_started"), "stop_reason": state.get("stop_reason"),
               "search_status": search.get("status", "not_started"), "finalization_status": phases.get("finalize_" + str(seed), {}).get("status", "not_started"),
               "confirmed": confirmed, "confirmation_claimed": state.get("confirmed", False), "proof_replay_valid": replay_valid,
               "selected_run_id": selected_id, "confirmation_run_id": repeat_id,
               "selected_area": _area(selected) if selected else None, "repeat_area": _area(repeat) if repeat else None,
               "confirmed_area": _area(selected) if confirmed else None, "area_unit": "library_area",
               "fresh_medium_area": medium_area, "best_eligible_control_area": control_area,
               "gain_vs_reference_percent": _gain(medium_area, _area(selected) if confirmed else None),
               "gain_vs_controls_percent": _gain(control_area, _area(selected) if confirmed else None),
               "time_to_first_verified_random_improvement_s": first_gain, "counts": counts, "failure_taxonomy": taxonomy,
               "reference_or_winner_repeat_area_range_over_median": area_spread, "repeat_setup_slack_range_s": slack_spread,
               "repeat_spread_investigation_triggered": spread_triggered,
               "unique_measured_netlists": len({r["measurement"].get("artifacts", {}).get("netlist", {}).get("sha256") for r in measured} - {None}),
               "timeline": timeline, "controls": [{"run_id": r["run_id"], "role": r.get("role"), "area": _area(r), "eligible": _certified(r),
                   "charged_search_s": r["ended_utc"]-start if _number(start) and _number(r.get("ended_utc")) else None} for r in records if r.get("role") in {"reference_medium", "strong_high"}],
               "missing_run_ids": missing, "charged_search_s": search_charge, "charged_finalization_s": finalize_charge,
               "unused_search_s": max(0, 7200-search_charge), "unused_finalization_s": max(0, 3600-finalize_charge),
               "search_component_costs_s": {"synthesis": synthesis, "proof": proof, "trial_adapter_and_handling": max(0, total_trials-synthesis-proof), "sum_complete_trial_wall": total_trials},
               "cost_note": "Phase ledger is authoritative. Stage/trial components are nested diagnostics and are not added again.",
               "partial": not confirmed, "limitations": ["TT synthesis contract only", "library_area", "pre-CTS hold diagnostic; no routed or worst-corner signoff"]}
    return summary, records


def _csv(records):
    stream = io.StringIO(newline="")
    fields = ["run_id", "role", "configuration", "execution_status", "evidence_status", "preservation_status", "area_library_area", "worst_setup_slack_s", "max_transition_violations", "max_capacitance_violations", "ppa_feasible", "eligible", "elapsed_seconds"]
    writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader()
    for row in records:
        m = row.get("measurement") or {}
        writer.writerow({"run_id": row["run_id"], "role": row.get("role"), "configuration": canonical_json(row["configuration"]),
                         "execution_status": row.get("execution_status"), "evidence_status": row.get("evidence_status"), "preservation_status": row.get("preservation_status"),
                         "area_library_area": _area(row), "worst_setup_slack_s": m.get("worst_setup_slack_s"),
                         "max_transition_violations": m.get("max_transition_violations"), "max_capacitance_violations": m.get("max_capacitance_violations"),
                         "ppa_feasible": row.get("ppa_feasible"), "eligible": _certified(row), "elapsed_seconds": row.get("elapsed_seconds")})
    return stream.getvalue()


def write_seed_report(root, seed, phase_snapshot):
    if seed not in SEEDS: raise ValueError("Unknown seed")
    snapshot = _guard(root, seed, phase_snapshot)
    summary, rows = _seed(root, seed, snapshot)
    directory = Path(root) / "results" / "seed_reports" / str(seed)
    _guard(root, seed); atomic_json(directory / "summary.json", summary); _guard(root, seed)
    _write(root, seed, directory / "trials.csv", _csv(rows))
    text = f"# Seed {seed}\n\nConfirmed: {summary['confirmed']}. Stop: {summary['stop_reason']}.\n\n"
    text += f"Eligible search/control trials: {summary['counts']['eligible']}/{summary['counts']['attempted']}. Area: {summary['confirmed_area']} library_area.\n\n"
    text += f"Charged search/finalization: {summary['charged_search_s']:.3f}/{summary['charged_finalization_s']:.3f} s (live reporting snapshot).\n\nTT pre-CTS synthesis contract; no routed/worst-corner signoff.\n"
    _write(root, seed, directory / "REPORT.md", text)
    return summary


def _baseline_area(baseline):
    for key in ("reference_median_area", "median_area", "area_median", "A_ref", "mapped_standard_cell_area_median"):
        if _number((baseline or {}).get(key)): return baseline[key]
    value = (baseline or {}).get("statistics", {}).get("area", {}).get("median")
    return value if _number(value) else None


def _plot_csv(summaries, baseline_area):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=["kind", "seed", "run_id", "role", "charged_search_s", "area_library_area", "eligible"])
    writer.writeheader()
    for summary in summaries:
        for point in summary["timeline"]:
            writer.writerow({"kind": "certified_incumbent", "seed": summary["seed"], "run_id": point["run_id"],
                "role": point["role"], "charged_search_s": point["charged_search_s"], "area_library_area": point["area"], "eligible": True})
        for control in summary["controls"]:
            writer.writerow({"kind": "control", "seed": summary["seed"], "run_id": control["run_id"],
                "role": control["role"], "charged_search_s": control["charged_search_s"],
                "area_library_area": control["area"], "eligible": control["eligible"]})
    if baseline_area is not None:
        writer.writerow({"kind": "admission_reference_median", "area_library_area": baseline_area})
    return stream.getvalue()


def _svg(summaries, baseline_area):
    colors = ("#1457a6", "#ad3c27", "#208149")
    values = [point["area"] for s in summaries for point in s["timeline"]]
    values += [control["area"] for s in summaries for control in s["controls"] if control["eligible"] and control["area"] is not None]
    if baseline_area is not None: values.append(baseline_area)
    width, height, left, top, right, bottom = 1000, 560, 105, 55, 35, 85
    lo, hi = (min(values), max(values)) if values else (0.0, 1.0)
    margin = max((hi-lo)*.1, hi*.01, .01); lo -= margin; hi += margin
    x = lambda value: left + value / 7200 * (width-left-right)
    y = lambda value: height-bottom - (value-lo)/(hi-lo)*(height-top-bottom)
    items = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', '<rect width="100%" height="100%" fill="white"/>', '<g font-family="sans-serif" font-size="14" fill="#222">', '<text x="105" y="28">Best verified feasible mapped cell area</text>']
    for tick in range(0, 7201, 1200):
        items += [f'<path d="M{x(tick):.2f},{top}V{height-bottom}" stroke="#ddd"/>', f'<text x="{x(tick):.2f}" y="{height-bottom+28}" text-anchor="middle">{tick}</text>']
    for index in range(6):
        value = lo+(hi-lo)*index/5
        items += [f'<path d="M{left},{y(value):.2f}H{width-right}" stroke="#ddd"/>', f'<text x="{left-12}" y="{y(value)+5:.2f}" text-anchor="end">{value:.5g}</text>']
    if baseline_area is not None:
        items.append(f'<path d="M{left},{y(baseline_area):.2f}H{width-right}" stroke="#777" stroke-dasharray="7 5"/><text x="{left+5}" y="{y(baseline_area)-7:.2f}">admission reference median</text>')
    for index, summary in enumerate(summaries):
        points = summary["timeline"]; color = colors[index]
        legend = f"seed {summary['seed']}" + (" (no certified point)" if not points else "")
        items.append(f'<text x="{left+index*275}" y="{height-16}" fill="{color}">{html.escape(legend)}</text>')
        if not points: continue
        commands = [f"M{x(points[0]['charged_search_s']):.2f},{y(points[0]['area']):.2f}"]
        for point in points[1:]: commands.append(f"H{x(point['charged_search_s']):.2f}V{y(point['area']):.2f}")
        commands.append(f"H{x(min(7200, max(summary['charged_search_s'], points[-1]['charged_search_s']))):.2f}")
        items.append(f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for point in points:
            items.append(f'<circle cx="{x(point["charged_search_s"]):.2f}" cy="{y(point["area"]):.2f}" r="4" fill="{color}"><title>{html.escape(point["run_id"] + ": " + point["role"])}</title></circle>')
        for control in summary["controls"]:
            if control["eligible"] and control["area"] is not None and control["charged_search_s"] is not None:
                items.append(f'<rect x="{x(control["charged_search_s"])-5:.2f}" y="{y(control["area"])-5:.2f}" width="10" height="10" fill="white" stroke="{color}"><title>{html.escape(control["role"])}</title></rect>')
    if not any(s["timeline"] for s in summaries): items.append('<text x="300" y="270">No certified native area observations available</text>')
    items += [f'<text x="{width/2}" y="{height-43}" text-anchor="middle">Charged elapsed search wall time (s), including controls and proof</text>', '<text transform="translate(22 330) rotate(-90)">Area (library_area)</text>', '</g></svg>']
    return "\n".join(items) + "\n"


def aggregate(root, phase_snapshot, baseline=None):
    snapshot = _guard(root, 47, phase_snapshot)
    root = Path(root)
    if baseline is None: baseline = _read(root / "results/baseline_receipt.json", {})
    pairs = [_seed(root, seed, snapshot) for seed in SEEDS]
    summaries = [pair[0] for pair in pairs]; rows = [row for pair in pairs for row in pair[1]]
    confirmed = [s for s in summaries if s["confirmed"]]
    winner = min(confirmed, key=lambda s: (s["confirmed_area"], s["seed"])) if confirmed else None
    areas = [s["confirmed_area"] for s in confirmed]
    load_policies = {canonical_json(r["measurement"]["output_load_representation"]) for r in rows
                     if r.get("measurement") and r["measurement"].get("output_load_representation")}
    if len(load_policies) > 1:
        raise ValueError("Compared trials have inconsistent nominal/effective load representation policies")
    load_policy = json.loads(next(iter(load_policies))) if load_policies else (baseline or {}).get("output_load_representation")
    proposal_plan = _read(root / "config/proposals.lock.json", {})
    legal_ids = proposal_plan.get("inputs", {}).get("legal_configuration_ids")
    result = {"protocol": "GENUS_ASAP7_SHA256_RANDOM_V1", "status": "seed_winners_confirmed" if len(confirmed) == 3 else "finalization_incomplete",
              "status_scope": "seed winner confirmation; caller separately gates once-only final RTL, reproduction and assembly",
              "seeds": summaries, "confirmed_seed_count": len(confirmed), "planned_seed_count": 3,
              "project_wide_best": {"seed": winner["seed"], "run_id": winner["selected_run_id"], "area": winner["confirmed_area"]} if winner else None,
              "confirmed_seed_area_median": statistics.median(areas) if areas else None,
              "confirmed_seed_area_range": [min(areas), max(areas)] if areas else None,
              "median_range_denominator": "confirmed seeds only; all three planned seed statuses remain listed",
              "admission_reference_median_area": _baseline_area(baseline), "area_unit": "library_area",
              "legal_setting_count": len(legal_ids) if isinstance(legal_ids, list) else None,
              "output_load_representation": load_policy,
              "admission_charged_s": snapshot["admission_charged_s"], "aggregate_all_phase_charged_s": snapshot["total_charged_s"],
              "phase_charged_s": snapshot["phase_charged_s"], "cost_snapshot_utc": time.time(),
              "cost_status": "live inside seed 47 finalization; stage costs are nested, not added to phase ledger",
              "historical_costs": "Previous experiment ledgers remain separate; no old PPA enters these curves",
              "claim": "feasible under the frozen ASAP7 synthesis contract; TT only, no worst-corner or physical signoff"}
    from .closure_status import workspace_status
    result.update(workspace_status(root, summaries))
    _write(root, 47, root / "results/trials.csv", _csv(rows))
    figures = root / "results/figures"
    _write(root, 47, figures / "verified_area_vs_charged_time.svg", _svg(summaries, _baseline_area(baseline)))
    _guard(root, 47); atomic_json(figures / "verified_area_data.json", {
        "seeds": summaries, "baseline": baseline, "baseline_area": _baseline_area(baseline)}); _guard(root, 47)
    _write(root, 47, figures / "verified_area_points.csv", _plot_csv(summaries, _baseline_area(baseline)))
    from . import plotting
    source = figures / "plot_verified_area.py"
    _write(root, 47, source, Path(plotting.__file__).read_text(encoding="utf-8"))
    _write(root, 47, figures / "reporting_runtime.json", (root / "config/reporting_runtime.json").read_text(encoding="utf-8"))
    _guard(root, 47)
    staged = figures / ".rendering"
    rendered = plotting.run_export(figures / "verified_area_data.json", staged, root / "config/reporting_runtime.json",
        deadline_utc=snapshot["phases"]["finalize_47"]["deadline_utc"], source_path=source)
    _guard(root, 47)
    for extension in ("png", "pdf"):
        name = "verified_area_vs_charged_time." + extension
        _write(root, 47, figures / name, (staged / name).read_bytes())
    _guard(root, 47); atomic_json(figures / "plot_runtime.json", rendered); _guard(root, 47)
    result["figure_exports"] = {"formats": ["svg", "png", "pdf"], "data": "figures/verified_area_data.json",
        "csv": "figures/verified_area_points.csv", "source": "figures/plot_verified_area.py", "runtime": rendered}
    _guard(root, 47); atomic_json(root / "results/summary.json", result); _guard(root, 47)
    lines = ["# SHA256 / ASAP7 random search", "", f"Seed confirmation: **{result['status']}**. Overall study: **{result['overall_status']}**. Confirmed seeds: {len(confirmed)}/3. Technology: {result['technology_qualification_status']}.", "",
             "All figures and areas use the fixed LVT/TT synthesis contract and `library_area`. Pre-CTS hold is diagnostic; these are not routed or worst-corner signoff results.", "",
             "| Seed | Stop | Eligible / attempted | Confirmed area | Gain vs medium (%) | Gain vs best control (%) |", "|---|---|---:|---:|---:|---:|"]
    for s in summaries:
        show = lambda value: "unavailable" if value is None else f"{value:.6g}" if _number(value) else str(value)
        lines.append(f"| {s['seed']} | {s['stop_reason']} | {s['counts']['eligible']}/{s['counts']['attempted']} | {show(s['confirmed_area'])} | {show(s['gain_vs_reference_percent'])} | {show(s['gain_vs_controls_percent'])} |")
    lines += ["", "| Seed | Fresh control | Measured area (library_area) | Eligible |", "|---|---|---:|---|"]
    for s in summaries:
        for c in s["controls"]: lines.append(f"| {s['seed']} | {c['role']} | {c['area']} | {c['eligible']} |")
    lines += ["", "![Verified area versus charged search time](figures/verified_area_vs_charged_time.svg)", "",
              "Standalone [PNG](figures/verified_area_vs_charged_time.png) / [PDF](figures/verified_area_vs_charged_time.pdf); [plotting source](figures/plot_verified_area.py), [JSON data](figures/verified_area_data.json), [CSV data](figures/verified_area_points.csv) and [fixed runtime](figures/reporting_runtime.json) are delivered alongside the SVG.", "",
              f"Admission charged: {snapshot['admission_charged_s']:.3f} s; all three seeds plus admission: {snapshot['total_charged_s']:.3f} s at this live finalization snapshot. Component synthesis/proof times are diagnostic subsets and are not added again.", "",
              "Unconfirmed or missing seeds remain visible. No point precedes its required proof. Tiny gains must be read with the retained reference and winner repeat spreads. Exact selected and repeat run IDs, proof replay, failure denominators, unique-netlist counts and unused phase allowances are in `summary.json`.", "",
              "Use the delivered reproduction recipe in the frozen authorized environment. Its successful validation, final RTL regression and final assembly must be evidenced within seed 47 finalization; this report does not manufacture those receipts."]
    if load_policy:
        lines += ["", f"Load representation: nominal 4×Cref = {load_policy['nominal_output_load_F']:.12g} F; actual nearest-grid load = {load_policy['effective_output_load_F']:.12g} F. Native quantum = {load_policy['quantum_F']:.12g} F; absolute residual = {load_policy['absolute_residual_F']:.12g} F (at most half a quantum). These are distinct physical quantities; no 1% tolerance or slack tolerance is applied."]
    _write(root, 47, root / "results/REPORT.md", "\n".join(lines) + "\n")
    return result
