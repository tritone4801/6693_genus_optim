"""Bind terminal readback, replay, resources, and locked attribution to the local mirror."""

import argparse
from collections import Counter
from decimal import Decimal
import json
from math import isclose
from pathlib import Path, PurePosixPath
from statistics import median
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def check_bytes(path, ref, file_ref):
    actual = file_ref(path)
    require(all(actual[key] == ref[key] for key in ("sha256", "bytes")), f"Identity mismatch at {path}")
    return actual


def read_confirmation(root, comparison, common, manifest, file_ref, identity, read_json, read_sealed):
    parent = root/"study/JOINT_GUIDED"
    here = root/"study/locked_2x2"
    q = read_json(here/"confirmation_report.json")
    require(q == comparison["confirmation"], "Native comparison and attribution report disagree")
    require(q["status"] == "SUPPORTED" and q["all_corners_feasible"] and not q["winner_reselected"],
            "Locked attribution is incomplete or changed parent")
    parent_id = comparison["arms"]["JOINT_GUIDED"]["campaign_id"]
    winner = comparison["arms"]["JOINT_GUIDED"]["winner"]
    require(q["parent_campaign_id"] == parent_id and q["locked_winner_trial_id"] == winner["trial_id"],
            "Wrong attribution parent")
    refs = {PurePosixPath(r["path"]).name: r for r in q["parent_references"]}
    require(set(refs) == {"campaign.sqlite3", "protocol.json", "sealed_result.json"}, "Parent references incomplete")
    for name, ref in refs.items():
        require(PurePosixPath(ref["path"]).parent.name == "JOINT_GUIDED", "Unexpected parent evidence path")
        check_bytes(parent/name, ref, file_ref)

    protocol = read_json(here/"protocol.json")
    guided = read_json(parent/"protocol.json")
    descriptor = dict(guided["comparison"], role="LOCKED_ATTRIBUTION")
    require(protocol == dict(guided, comparison=descriptor), "Attribution settings differ from the frozen guided arm")
    meta, events, seal = read_sealed(here)
    require(seal == read_json(here/"sealed_result.json"), "Confirmation export differs from SQLite seal")
    require(meta["protocol_sha256"] == identity("auto_vlsi.protocol.v1", protocol)
            and protocol["comparison"]["study_identity"] == manifest["identity"]
            and meta["campaign_id"] == q["confirmation_run_id"]
            and meta["context_kind"] == "COMPARISON_CONFIRMATION"
            and seal["campaign_status"] == "FINITE_CONFIRMATION_COMPLETE"
            and seal["clock"]["last_elapsed_s"] <= meta["clock"]["budget_s"] == common["confirmation_budget_s"] == 7200,
            "Unexpected confirmation clock, identity or terminal state")
    observed = {e["payload"]["trial_id"]: e["payload"]["acceptance"]
                for e in events if e["kind"] == "ACCEPTANCE_OBSERVED"}
    validated = {e["sequence"]: e["payload"] for e in events if e["kind"] == "VALIDATED_ACCEPTANCE"}
    baseline = comparison["arms"]["JOINT_GUIDED"]["baseline"]
    trials = {t["trial_id"]: t for t in seal["trials"]}
    require(set(trials) == set(seal["eligible_trial_ids"]) and len(trials) == q["distinct_fresh_configurations"] == 4
            and set(q["corners"]) == {"A00", "A01", "A10", "A11"}, "Four eligible distinct corners required")
    corners = {}
    for corner, ref in sorted(q["corners"].items()):
        t = trials[ref["trial_id"]]
        row, acceptance = t["record"], t["acceptance"]
        m, c1, c2 = row["measurement"], row["proofs"]["c1"], row["proofs"]["c2"]
        rtl = baseline if corner[1] == "0" else winner
        recipe = baseline["recipe"] if corner[2] == "0" else winner["recipe"]
        require(all(t["request"][k] == rtl[k] for k in ("forward_id", "inverse_id")) and t["request"]["recipe"] == recipe,
                f"Wrong locked inputs for {corner}")
        obs = observed[t["trial_id"]]
        source = validated[acceptance["authoritative_acceptance_event_sequence"]]
        require(ref["action_id"] == t["action_id"] and source["trial_id"] == t["trial_id"]
                and acceptance["validation"] == source["validation"] == ref["acceptance"]["validation"]
                and acceptance["evidence_durable"] and acceptance["observed_after_durable_commit"]
                and acceptance["accepted_elapsed_s"] == obs["accepted_elapsed_s"] == ref["acceptance"]["accepted_elapsed_s"]
                and 0 <= acceptance["accepted_elapsed_s"] <= 7200, f"Unbound durable acceptance for {corner}")
        require(m["valid"] and m["hard_constraints_pass"] and m["timing_coverage_valid"]
                and m["area_unit"] == "library_area" and m["setup_wns_ps"] >= 0 and m["setup_tns_ps"] == 0
                and row["semantic_validation_complete"] and c1["coverage_complete"] and c2["coverage_complete"]
                and c1["status"] in {"PASS_IDENTITY", "PASS_PROVEN"} and c2["status"] == "PASS_PROVEN" and not c2["reused"],
                f"Unqualified corner {corner}")
        fresh = {a["kind"] for a in row["stage_attempts"]
                 if a["state"] == "SUCCEEDED" and a["stage_id"].startswith(t["trial_id"] + "_")}
        require({"GENUS", "C2"} <= fresh, f"No fresh mapped attempt and C2 for {corner}")
        corners[corner] = {"trial_id": t["trial_id"], "action_id": t["action_id"], "recipe": recipe,
                           "area_decimal": m["area_decimal"], "setup_wns_ps": m["setup_wns_ps"],
                           "setup_tns_ps": m["setup_tns_ps"], "c1": c1["status"], "c1_reused": c1["reused"],
                           "c2": c2["status"], "accepted_elapsed_s": acceptance["accepted_elapsed_s"],
                           "netlist_sha256": row["identity"]["netlist_sha256"]}
    require(len({c["action_id"] for c in corners.values()}) == 4, "Duplicate locked corner actions")
    a00, a01, a10, a11 = (Decimal(corners[n]["area_decimal"]) for n in ("A00", "A01", "A10", "A11"))
    derived = {"joint_gain": str(1-a11/a00), "parameter_gain_at_original_rtl": str(1-a01/a00),
               "RTL_gain_at_G0": str(1-a10/a00), "RTL_gain_at_final_recipe": str(1-a11/a01),
               "interaction_area": str(a10+a01-a00-a11), "strict_3_percent_persists": 100*a11 < 97*a00,
               "corner_areas_decimal": {k: v["area_decimal"] for k, v in corners.items()}}
    require(derived == q["attribution"], "Attribution arithmetic differs from eligible ledger points")
    return {"status": q["status"], "locked_parent_trial": winner["trial_id"], "clock": seal["clock"],
            "corners": corners, "attribution": derived, "parameter_saving_at_locked_rtl": str(a10-a11)}


def account_arm(root, method, arm, manifest, profile, file_ref, read_json):
    location = root/"study"/method
    for ref in arm["native_inputs"]:
        check_bytes(location/PurePosixPath(ref["path"]).name, ref, file_ref)
    seal = read_json(location/"sealed_result.json")
    costs = read_json(root/"report"/method/"resource_accounting.json")
    receipts = [read_json(p) for p in sorted((location/"stages").glob("*/receipt.json"))]
    require(receipts and all(s["campaign_id"] == arm["campaign_id"]
                            and s["resource_profile_sha256"] == manifest["resource_profile_sha256"]
                            and s["shared_lock"] == profile["shared_lock"] and not s["remaining_owned"]
                            for s in receipts), f"Stage resource and ownership binding failed for {method}")
    services = {kind: [s["service_wall_s"] for s in receipts if s["kind"] == kind]
                for kind in ("C0", "C1", "GENUS", "C2")}
    require(services == arm["actual_stage_costs_s_by_kind"], f"Stage cost list differs for {method}")
    require(isclose(sum(costs["serial_wall_costs_s"].values()), costs["campaign_elapsed_s"], abs_tol=0.01)
            and isclose(sum(sum(v) for v in services.values()), costs["service_wall_s_sum_not_elapsed"], abs_tol=0.01),
            f"Wall/service reconciliation differs for {method}")
    changes, available = [], []
    pool = set(profile["cpu_pool"])
    for s in receipts:
        if s["native_started_utc"] is None:
            continue
        cpus = s["confinement"]["cpu_ids"]
        f = s["launch_admission"]["facts"]
        topology = {r["cpu"]: (r["socket"], r["core"]) for r in f["topology"] if r["online"]}
        require(cpus in profile["lane_masks"] and len({topology[c] for c in pool}) == 4
                and len({topology[c] for c in cpus}) == 2 and set(f["helper_affinity"]) <= pool,
                f"Physical-core scope differs for {s['stage_id']}")
        changes.extend(((s["native_started_utc"], len(cpus)), (s["native_exit_or_stop_observed_utc"], -len(cpus))))
        available.extend([f["available_memory_bytes"], *(r["available_bytes"] for r in s["resource_samples"])])
    active = maximum = 0
    for _, delta in sorted(changes):
        active += delta
        maximum = max(maximum, active)
    require(active == 0 and maximum == 2 and min(available) >= profile["system_reserve_bytes"],
            f"Single-lane or sampled memory reserve failed for {method}")
    reserves, observed, probes = {}, {}, Counter()
    with (location/"events.jsonl").open(encoding="utf-8") as f:
        for line in f:
            event = json.loads(line)
            payload = event["payload"]
            if event["kind"] == "ACTION_RESERVED":
                reserves[payload["trial_id"]] = (event["elapsed_s"], payload["decision"]["complete_incremental_cost_s"])
            elif event["kind"] == "ACCEPTANCE_OBSERVED":
                observed[payload["trial_id"]] = payload["acceptance"]["accepted_elapsed_s"]
            elif event["kind"] == "ADMISSION_OBSERVED":
                probes.update(r["source"] for r in payload["admission"]["facts"]["licenses"].values())
    paired = [(estimate, observed[t]-started) for t, (started, estimate) in reserves.items()
              if t in observed and estimate is not None]
    rejected = {e["trial_id"] for e in arm["exclusions"]}
    return {"seal_elapsed_s": costs["campaign_elapsed_s"], "service_wall_s": costs["service_wall_s_sum_not_elapsed"],
            "stage_service_s": {k: sum(v) for k, v in services.items()}, "native_cpu_s": costs["native_cpu_seconds"],
            "supervisor_cpu_s": costs["supervisor_cpu_seconds"], "controller_cpu_s": costs["controller_cpu_seconds"],
            "reserved_core_s": costs["reserved_core_seconds"], "native_physical_cores_max": maximum,
            "memory_peak_rss_bytes_sampled": costs["memory_sampled_peak_rss_sum_bytes"],
            "available_memory_floor_bytes_sampled": min(available), "distinct_recipes": len({
                tuple(sorted(t["request"]["recipe"].items())) for t in seal["trials"]}),
            "rejected_action_service_s": sum(s["service_wall_s"] for s in receipts if s["trial_id"] in rejected),
            "c2_retries": arm["c2_retries"], "resource_admission_wait_s": sum(w["wall_s"] for w in arm["native_admission_waits"]),
            "no_admissible_path_wait_s": costs["serial_wall_costs_s"]["no_admissible_path_wait"],
            "late_or_unfinished_action_service_s": sum(s["service_wall_s"] for s in receipts if s["timeout_censored"]),
            "controller_advisory_sources": dict(probes),
            "advisory_probe_wall_s_within_admission": costs["advisory_license_query_wall_s_subset_of_admission"],
            "estimate_pairs": len(paired), "median_estimate_s": median(p[0] for p in paired),
            "median_reservation_to_acceptance_s": median(p[1] for p in paired)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="expanded frozen source capsule")
    parser.add_argument("--delivery", required=True, type=Path)
    parser.add_argument("--readback", type=Path, help="directory containing the reproduced summary")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    from auto_vlsi.common import file_ref, identity, read_json, write_json
    from auto_vlsi.report import read_sealed

    delivery = args.delivery.resolve()
    root = delivery/"raw_study_mirror"
    readback = (args.readback or delivery/"final_readback").resolve()
    result_path = readback/"TERMINAL_READBACK_RECEIPT.json"
    require(not readback.is_relative_to(root) and not result_path.exists(), "Readback needs a fresh receipt outside the mirror")
    snapshot = read_json(delivery/"NATIVE_SNAPSHOT.json")
    remote = snapshot["resident"]
    path = root/"report/COMPARISON_REPORT.json"
    native_report = check_bytes(path, remote["report"], file_ref)
    comparison = read_json(path)
    manifest = read_json(root/"frozen_study/study_manifest.json")
    common = read_json(root/"common_protocol.json")
    replay = read_json(readback/"REPRODUCED_SUMMARY.json")
    order = [a["method"] for a in manifest["arms"]]
    require(remote["phase"] == "TERMINAL" and not snapshot["resident_alive"] and snapshot["failure"] is None
            and comparison["execution"] == "FOUR_ARMS_TERMINAL"
            and comparison["comparability"] == "VALID_COMMON_CONTRACT"
            and comparison["terminal_methods"] == order and set(replay["arms"]) == set(order)
            and replay["matched_native_report"] and replay["source_manifest_verified"], "Incomplete terminal readback")
    confirmation = read_confirmation(root, comparison, common, manifest, file_ref, identity, read_json, read_sealed)
    resources = {m: account_arm(root, m, comparison["arms"][m], manifest, common["resource_profile"], file_ref, read_json)
                 for m in order}
    winner = read_json(delivery/"locked_guided_winner/WINNER.json")
    point = comparison["arms"]["JOINT_GUIDED"]["winner"]
    require(winner["trial_id"] == point["trial_id"] and winner["netlist_sha256"] == point["netlist_sha256"]
            and winner["recipe"] == point["recipe"], "Delivered winner differs from native guided lock")
    for ref in winner["artifacts"]:
        check_bytes(delivery/"locked_guided_winner"/ref["path"], ref, file_ref)
    physical_path = delivery/"PHYSICAL_PREQUALIFICATION_RESULT.json"
    physical_ref = check_bytes(physical_path, remote["physical_evidence"], file_ref)
    physical = read_json(physical_path)
    require(physical["status"] == remote["physical_pair"] == "BLOCKED_TECHNOLOGY_CONTRACT"
            and physical["completed_within_declared_budget"] and physical["clock"]["last_elapsed_s"] <= 7200,
            "Physical disposition differs from the qualified budget or native terminal result")
    write_json(result_path, {
        "schema_version": "auto_vlsi.continuation.terminal_readback.v1", "study_id": comparison["study_id"],
        "source_revision": remote["source_revision"], "resident_identity": remote["owner_process"],
        "native_report": native_report, "terminal_methods": order, "resources": resources,
        "confirmation": confirmation, "physical": {"status": physical["status"], "evidence": physical_ref},
    })
    print("Verified the native report, four resource ledgers, locked winner, fresh corners and physical disposition.")


if __name__ == "__main__":
    main()
