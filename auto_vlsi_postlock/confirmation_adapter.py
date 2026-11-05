"""Finite fresh locked-winner 2x2 confirmation in a separate bounded context."""
from decimal import Decimal
from pathlib import Path
import time
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.controller import Session
from auto_vlsi.report import read_sealed, seal
from auto_vlsi.search import Action
from auto_vlsi.contracts import G0, Recipe


def confirm(parent, out, *, inherited_lock_fd=None):
    parent, out = Path(parent).resolve(), Path(out).resolve()
    if out == parent or out.is_relative_to(parent):
        raise ContractError("Confirmation must not write inside the sealed parent")
    meta, _, locked = read_sealed(parent)
    if meta["context_kind"] != "MAIN" or not locked["winner_trial_id"]:
        raise ContractError("Fresh confirmation needs the sealed main campaign and a locked eligible winner")
    parent_refs = [file_ref(parent/p) for p in ("campaign.sqlite3", "protocol.json", "sealed_result.json")]
    winner = next(t for t in locked["trials"] if t["trial_id"] == locked["winner_trial_id"])
    protocol = read_json(parent/"protocol.json")
    context_id = meta["campaign_id"]+"_confirmation_"+str(time.time_ns())
    session = Session(out, parent/"protocol.json", create=True, campaign_id=context_id, context_kind="CONFIRMATION",
        bounded_seconds=protocol["confirmation_budget_s"], inherited_lock_fd=inherited_lock_fd, parent_campaign={"campaign_id": meta["campaign_id"], "sealed": True,
            "locked_winner_trial_id": locked["winner_trial_id"], "references": parent_refs})
    corners, distinct = {}, {}
    try:
        original = session.policy.original
        selected = session.policy.by_pair[(winner["request"]["forward_id"], winner["request"]["inverse_id"])]
        recipe = Recipe(**winner["request"]["recipe"])
        for corner, rtl, g in (("A00", original, G0), ("A01", original, recipe), ("A10", selected, G0), ("A11", selected, recipe)):
            action = Action(rtl, g)
            if action.action_id not in distinct:
                action, decision = session.policy.reserve(action, "locked_confirmation_corner", session.required_path(action), remaining=session.store.clock.remaining())
                trial_id = session.reserve(action, decision)
                accepted = session.run_trial(trial_id)
                distinct[action.action_id] = {"trial_id": trial_id, "acceptance": accepted}
            corners[corner] = dict(distinct[action.action_id], action_id=action.action_id)
        result = seal(session, "FINITE_CONFIRMATION_COMPLETE")
    finally:
        session.close()
    if parent_refs != [file_ref(r["path"]) for r in parent_refs]:
        raise ContractError("Sealed parent changed during confirmation")
    records = {t["trial_id"]: t for t in result["trials"]}
    eligible = all(c["trial_id"] in result["eligible_trial_ids"] for c in corners.values())
    report = {"schema_version": "auto_vlsi.confirmation.v1", "confirmation_run_id": context_id, "parent_campaign_id": meta["campaign_id"],
        "parent_references": parent_refs, "locked_winner_trial_id": locked["winner_trial_id"], "corners": corners,
        "distinct_fresh_configurations": len(distinct), "all_corners_feasible": eligible, "winner_reselected": False,
        "status": "SUPPORTED" if eligible else "DISCREPANT", "attribution": None,
        "physical_confirmation": "NOT_YET_QUALIFIED", "method_comparison": "NOT_RUN",
        "scope": "fresh diagonal replays and each distinct off-diagonal; no statistical confidence interval"}
    if eligible:
        area = {k: Decimal(records[c["trial_id"]]["record"]["measurement"]["area_decimal"]) for k, c in corners.items()}
        report["attribution"] = {"joint_gain": str(1-area["A11"]/area["A00"]),
            "RTL_gain_at_final_recipe": str(1-area["A11"]/area["A01"]),
            "interaction_area": str(area["A10"]+area["A01"]-area["A00"]-area["A11"]),
            "strict_3_percent_persists": 100*area["A11"] < 97*area["A00"]}
        if locked["main_target"] == "PASS_STRICTLY_ABOVE_3_PERCENT" and not report["attribution"]["strict_3_percent_persists"]:
            report["status"] = "DISCREPANT"
    write_json(out/"confirmation_report.json", report)
    return report
