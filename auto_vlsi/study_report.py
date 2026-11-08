"""Read-only four-arm accounting and figures from authoritative receipts."""
from collections import Counter
from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

from .common import ContractError, check_ref, file_ref, identity, read_json, write_json
from .report import _csv, read_sealed, report, trial_record
from .study import ARM_BUDGET, _checked, load_manifest, protocol_for
from auto_vlsi_postlock.analysis_ledger import analyze


def _verify_ledger(root, metadata, events, result):
    opens = [e["payload"] for e in events if e["kind"] == "COLD_COMPARISON_SPACE"]
    reserves = [e["payload"] for e in events if e["kind"] == "ACTION_RESERVED"]
    if len(opens) != 1 or (reserves and reserves[0]["action_id"] != opens[0]["baseline"]):
        raise ContractError("Sealed arm did not initialize from its own original/MHH baseline")
    catalog = opens[0]["action_ids"]
    trial_by_id = {t["trial_id"]: t for t in result["trials"]}
    observed = {e["payload"]["trial_id"]: e["payload"]["acceptance"] for e in events if e["kind"] == "ACCEPTANCE_OBSERVED"}
    transactions = {e["sequence"]: e["payload"] for e in events if e["kind"] == "VALIDATED_ACCEPTANCE"}
    reserved_actions = [r["action_id"] for r in reserves]
    if len(set(reserved_actions)) != len(reserves) or not set(reserved_actions) <= set(catalog):
        raise ContractError("Sealed reservations include duplicate or illegal actions")
    with closing(sqlite3.connect((root/"campaign.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        for row in db.execute("SELECT * FROM trials ORDER BY trial_id"):
            record, accept = trial_record(root, row)
            item = trial_by_id[row["trial_id"]]
            if (record, accept, json.loads(row["specification"]), row["action_id"]) != (
                    item["record"], item["acceptance"], item["request"], item["action_id"]):
                raise ContractError("Sealed result differs from its authoritative row")
            if item["acceptance"].get("eligible_for_incumbent"):
                event = observed[row["trial_id"]]
                source = transactions[accept["authoritative_acceptance_event_sequence"]]
                if (check_ref(root, event["observation"]).read_bytes() != check_ref(root,
                        json.loads(row["acceptance"])["observation"]).read_bytes() or
                        source["validation"] != accept["validation"] or
                        source["trial_id"] != row["trial_id"] or
                        not accept["evidence_durable"] or not accept["observed_after_durable_commit"] or
                        any(accept["clock"][k] != metadata["clock"][k] for k in ("started_utc", "deadline_utc", "boot_id"))):
                    raise ContractError("Eligible point lacks its in-clock durable acceptance chain")
    return opens[0], len(reserves)


def _point(trial):
    if not trial:
        return None
    record = trial["record"]
    measurement = record["measurement"] if record else {}
    return {"trial_id": trial["trial_id"], "action_id": trial["action_id"],
            "forward_id": trial["request"]["forward_id"], "inverse_id": trial["request"]["inverse_id"],
            "recipe": trial["request"]["recipe"], "acceptance": trial["acceptance"],
            "area_decimal": measurement.get("area_decimal"), "area_unit": measurement.get("area_unit"),
            "setup_wns_ps": measurement.get("setup_wns_ps"), "setup_tns_ps": measurement.get("setup_tns_ps"),
            "netlist_sha256": record["identity"]["netlist_sha256"] if record else None}


def report_study(study_root, out):
    root, out = Path(study_root).resolve(), Path(out).resolve()
    if out.is_relative_to(root):
        raise ContractError("Study reporting needs a fresh destination outside the sealed arms")
    reference = read_json(root/"study_binding.json")
    manifest = load_manifest(_checked(reference))
    out.mkdir(parents=True, exist_ok=False)
    arms, figure_rows = {}, []
    for arm in manifest["arms"]:
        method = arm["method"]
        location = root/method
        if not (location/"sealed_result.json").is_file():
            continue
        metadata, events, result = read_sealed(location)
        protocol = read_json(location/"protocol.json")
        if (protocol != protocol_for(reference, manifest, method) or
                metadata["protocol_sha256"] != identity("auto_vlsi.protocol.v1", protocol) or
                metadata["campaign_id"] != arm["campaign_id"] or metadata["clock"]["budget_s"] != ARM_BUDGET):
            raise ContractError("Arm violated its frozen common contract: "+method)
        space, attempted = _verify_ledger(location, metadata, events, result)
        if len(space["action_ids"]) != manifest["candidate_space_counts"][method] or space["method"] != method:
            raise ContractError("Cold action space differs from the precommitted method")
        stats = analyze(result, events)
        by_id = {t["trial_id"]: t for t in result["trials"]}
        baseline = by_id.get(result["baseline_trial_id"])
        eligible = [t for t in result["trials"] if t["acceptance"].get("eligible_for_incumbent")]
        best = min(eligible, key=lambda t: (Decimal(t["record"]["measurement"]["area_decimal"]),
                   t["acceptance"]["authoritative_acceptance_event_sequence"]), default=None)
        if not stats["baseline_valid_and_in_budget"]:
            best = None
        if (best["trial_id"] if best else None) != result["winner_trial_id"]:
            raise ContractError("Sealed winner does not match exact independently ordered eligibility")
        stages = [read_json(p) for p in sorted((location/"stages").glob("*/receipt.json"))]
        if any(s["resource_profile_sha256"] != manifest["resource_profile_sha256"] or s["remaining_owned"] for s in stages):
            raise ContractError("A native stage escaped its frozen profile or ownership closure")
        waits = [e["payload"] for e in events if e["kind"] == "NATIVE_ADMISSION_WAIT_ENDED"]
        rejected = [{"trial_id": t["trial_id"], "disposition": t["acceptance"]["disposition"],
                     "reasons": t["record"]["validation_reasons"] if t["record"] else [],
                     "c2_diagnostic": t["record"]["proofs"]["c2"].get("diagnostic") if t["record"] else None}
                    for t in result["trials"] if t["trial_id"] not in result["eligible_trial_ids"]]
        item = {"campaign_id": arm["campaign_id"], "policy": arm["policy"], "clock": result["clock"],
                "terminal": result["campaign_status"], "legal_actions": len(space["action_ids"]), "proposed_actions": attempted,
                "baseline": _point(baseline), "winner": _point(best), "target": result["main_target"],
                "gain_percent_decimal": result["exact_gain_percent"], "anytime": stats, "exclusions": rejected,
                "native_starts": dict(Counter(r["kind"] for r in stages if r.get("native_started_utc") is not None)),
                "stage_states": dict(Counter(r["state"] for r in stages)), "c2_retries": 0,
                "verified_measurements": stats["dispositions"].get("ELIGIBLE", 0)+stats["dispositions"].get("VERIFIED_INFEASIBLE", 0),
                "native_checkout_failures": sum(e["kind"] == "NATIVE_LICENSE_CHECKOUT_FAILED" for e in events),
                "native_admission_waits": waits,
                "license_wait_state_wall_s": sum(w["wall_s"] for w in waits if any(reason.startswith("LICENSE") for reason in w["reasons"])),
                "actual_stage_costs_s_by_kind": {k: [r["service_wall_s"] for r in stages if r["kind"] == k]
                    for k in ("C0", "C1", "GENUS", "C2")},
                "native_inputs": [file_ref(location/p) for p in ("campaign.sqlite3", "protocol.json", "sealed_result.json")]}
        if stats["time_to_strict_3_percent_s"] == "NOT_REACHED":
            stats["time_to_strict_3_percent_s"] = "NOT_REACHED_BY_18000"
        arms[method] = item
        arm_out = out/method
        report(location, arm_out, plots=False)
        write_json(arm_out/"comparison_metrics.json", item)
        for step in stats["normalized_improvement"]:
            figure_rows.append({"method": method, **step})

    eligible_terminal = {"SEALED", "EXHAUSTED_SPACE", "NO_ADMISSIBLE_PATH_AT_HORIZON"}
    complete = len(arms) == 4
    comparable = complete and all(a["winner"] and a["terminal"] in eligible_terminal for a in arms.values())
    confirmation_path = root/"locked_2x2/confirmation_report.json"
    summary = {"schema_version": "auto_vlsi.continuation.study_report.v1", "study_id": manifest["study_id"],
               "manifest": reference, "execution": "FOUR_ARMS_TERMINAL" if complete else "PARTIAL" if arms else "NOT_RUN",
               "comparability": "VALID_COMMON_CONTRACT" if comparable else "INVALID_OR_INCOMPLETE",
               "terminal_methods": list(arms), "arms": arms, "primary_method": "JOINT_GUIDED",
               "confirmation": read_json(confirmation_path) if confirmation_path.is_file() else {"status": "NOT_RUN"},
               "claim_scope": "descriptive single seed, source Liberty whole-top cell area"}
    write_json(out/"COMPARISON_REPORT.json", summary)
    _csv(out/"aligned_steps.csv", ["method", "elapsed_s", "improvement_fraction", "trial_id", "area_decimal"], figure_rows)
    return summary


def render_summary(report_path, destination):
    """Render source-area and normalized step curves from the sealed export."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    data = read_json(report_path)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), layout="constrained")
    for method, arm in data["arms"].items():
        stats = arm["anytime"]
        for ax, steps, time_key, value_key, scale in (
                (axes[0], stats["best_so_far"], "accepted_elapsed_s", "area_decimal", 1),
                (axes[1], stats["normalized_improvement"], "elapsed_s", "improvement_fraction", 100)):
            if steps:
                elapsed = [float(s[time_key])/60 for s in steps]
                value = [scale*float(s[value_key]) for s in steps]
                ax.step(elapsed+[ARM_BUDGET/60], value+[value[-1]], where="post", label=method)
    for ax, ylabel in zip(axes, ("Best verified whole-top cell area (library_area)", "Best verified improvement (%)")):
        ax.set(xlim=(0, 300), xlabel="Elapsed minutes within each cold arm", ylabel=ylabel)
        ax.grid(alpha=.25)
    axes[1].axhline(3, color=".4", linestyle="--", linewidth=.9, label="Strict target > 3%")
    axes[1].legend(loc="best", fontsize=8)
    for extension in ("svg", "png"):
        fig.savefig(destination/("comparison_anytime."+extension), dpi=180)
    plt.close(fig)
