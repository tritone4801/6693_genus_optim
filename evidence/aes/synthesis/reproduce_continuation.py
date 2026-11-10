"""Rebuild the accepted-arm metrics from an expanded native evidence mirror."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import sys


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, required=True, help="expanded SOURCE_CAPSULE.tar")
    cli.add_argument("--evidence", type=Path, required=True, help="expanded native_evidence.tar.gz")
    cli.add_argument("--out", type=Path, required=True, help="new review directory")
    cli.add_argument("--figures", action="store_true", help="render SVG and PNG using Matplotlib")
    cli.add_argument("--catalog", type=Path, default=Path(__file__).parent/"QUALIFIED_CATALOG.json")
    args = cli.parse_args()
    source, root, out = (p.resolve() for p in (args.source, args.evidence, args.out))
    if out.is_relative_to(root) or out.is_relative_to(source) or out.exists():
        raise ValueError("Review output must be new and outside the bound input folders")
    sys.path.insert(0, str(source))
    from auto_vlsi.common import ContractError, file_ref, identity, read_json, write_json
    from auto_vlsi.report import read_sealed
    from auto_vlsi.study_report import _verify_ledger, render_summary
    from auto_vlsi_postlock.analysis_ledger import analyze
    from replay_decisions import verify_policy

    study = root/"study"
    ref = read_json(study/"study_binding.json")
    manifest_path = root/"frozen_study/study_manifest.json"
    manifest = read_json(manifest_path)
    if file_ref(manifest_path)["sha256"] != ref["sha256"]:
        raise ContractError("Mirrored study manifest differs from the bound original")
    body = {k: v for k, v in manifest.items() if k != "identity"}
    if identity(manifest["schema_version"], body) != manifest["identity"]:
        raise ContractError("Frozen study identity changed")
    base_path = root/"common_protocol.json"
    common = read_json(base_path)
    if file_ref(base_path)["sha256"] != manifest["common_protocol"]["sha256"]:
        raise ContractError("Mirrored common protocol differs from the frozen contract")
    catalog = read_json(args.catalog)
    if file_ref(args.catalog)["sha256"] != common["catalog"]["manifest"]["sha256"]:
        raise ContractError("Mirrored provider catalog differs from the frozen catalog")
    qualification = root/"frozen_study/common_qualification_receipt.json"
    if file_ref(qualification)["sha256"] != manifest["qualification"]["sha256"]:
        raise ContractError("Mirrored common qualification receipt changed")
    remote_source = Path(common["original_source_root"]).parents[2]
    for implementation in common["implementation_files"]:
        relative = Path(implementation["path"]).relative_to(remote_source)
        local = file_ref(source/relative)
        if (local["sha256"], local["bytes"]) != (implementation["sha256"], implementation["bytes"]):
            raise ContractError("Source capsule differs at "+relative.as_posix())

    rows, arms = [], {}
    for arm in manifest["arms"]:
        method = arm["method"]
        location = study/method
        if not (location/"sealed_result.json").is_file():
            continue
        meta, events, result = read_sealed(location)
        protocol = read_json(location/"protocol.json")
        descriptor = {"manifest": ref, "study_identity": manifest["identity"], "method": method,
                      "ordinal": arm["ordinal"], "role": "SEARCH"}
        expected = dict(common, configuration_state="FROZEN_COMPARISON_QUALIFIED",
            search=dict(common["search"], method=method, policy=arm["policy"], seed=manifest["seed"]),
            continuation_receipt=manifest["qualification"], comparison=descriptor)
        if (protocol != expected or meta["protocol_sha256"] != identity("auto_vlsi.protocol.v1", protocol) or
                meta["clock"]["budget_s"] != 18000 or meta["campaign_id"] != arm["campaign_id"]):
            raise ContractError("Arm contract differs from its bound method: "+method)
        space, attempted = _verify_ledger(location, meta, events, result)
        if len(space["action_ids"]) != manifest["candidate_space_counts"][method]:
            raise ContractError("Arm's realized action space changed: "+method)
        statistics = analyze(result, events)
        if statistics["time_to_strict_3_percent_s"] == "NOT_REACHED":
            statistics["time_to_strict_3_percent_s"] = "NOT_REACHED_BY_18000"
        arm_stats = {"anytime": statistics, "terminal": result["campaign_status"], "attempts": attempted,
                     "winner_trial_id": result["winner_trial_id"], "target": result["main_target"],
                     "gain_percent_decimal": result["exact_gain_percent"],
                     "policy_replay": verify_policy(location, events, result, catalog)}
        for step in statistics["normalized_improvement"]:
            rows.append({"method": method, **step})
        arms[method] = arm_stats

    native_report = root/"report/COMPARISON_REPORT.json"
    if native_report.is_file():
        comparison = read_json(native_report)
        for method, reproduced in arms.items():
            native = comparison["arms"][method]
            if (native["anytime"] != reproduced["anytime"] or native["target"] != reproduced["target"] or
                    native["gain_percent_decimal"] != reproduced["gain_percent_decimal"] or
                    (native["winner"]["trial_id"] if native["winner"] else None) != reproduced["winner_trial_id"]):
                raise ContractError("Native report differs from read-only ledger derivation for "+method)
    out.mkdir(parents=True, exist_ok=False)
    output = out/"REPRODUCED_SUMMARY.json"
    write_json(output, {"study_id": manifest["study_id"], "arms": arms,
                       "source_manifest_verified": True, "matched_native_report": native_report.is_file()})
    with (out/"reproduced_aligned_steps.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["method", "elapsed_s", "improvement_fraction", "trial_id", "area_decimal"])
        writer.writeheader()
        writer.writerows(rows)
    if args.figures:
        render_summary(output, out)
    print("Reproduced sealed arms", len(arms), "of", len(manifest["arms"]))
    for method, arm in arms.items():
        average = arm["anytime"]["average_verified_improvement_fraction"]
        print(method, arm["target"], arm["gain_percent_decimal"],
              str(100*Decimal(average)) if average is not None else "UNAVAILABLE")


if __name__ == "__main__":
    main()
