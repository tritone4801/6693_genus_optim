"""Finite fresh locked-winner 2x2 confirmation in a separate bounded context."""
from decimal import Decimal
from pathlib import Path
import time
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.controller import Session
from auto_vlsi.report import read_sealed, seal
from auto_vlsi.search import Action
from auto_vlsi.contracts import G0, Recipe


def confirm(parent, out, *, inherited_lock_fd=None, comparison_protocol=None):
    parent, out = Path(parent).resolve(), Path(out).resolve()
    if out == parent or out.is_relative_to(parent):
        raise ContractError("Confirmation must not write inside the sealed parent")
    meta, _, locked = read_sealed(parent)
    continuation = comparison_protocol is not None
    if meta["context_kind"] != ("COMPARISON" if continuation else "MAIN") or not locked["winner_trial_id"]:
        raise ContractError("Fresh confirmation needs the sealed main campaign and a locked eligible winner")
    parent_refs = [file_ref(parent/p) for p in ("campaign.sqlite3", "protocol.json", "sealed_result.json")]
    winner = next(t for t in locked["trials"] if t["trial_id"] == locked["winner_trial_id"])
    path = Path(comparison_protocol) if continuation else parent/"protocol.json"
    protocol = read_json(path)
    context_id = meta["campaign_id"]+("_LOCKED_2X2" if continuation else "_confirmation_"+str(time.time_ns()))
    session = Session(out, path, create=True, campaign_id=context_id,
        context_kind="COMPARISON_CONFIRMATION" if continuation else "CONFIRMATION",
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
                remaining = session.store.clock.remaining()
                estimate = session.required_path(action)
                if continuation and (estimate is None or estimate > remaining):
                    session.store.append_event("CONFIRMATION_CORNER_NOT_ADMITTED", {"corner": corner,
                        "action_id": action.action_id, "path": session.completion_path(action), "remaining_s": remaining})
                    corners[corner] = {"action_id": action.action_id, "trial_id": None, "reason": "NO_COMPLETE_PATH"}
                    continue
                action, decision = session.policy.reserve(action, "locked_confirmation_corner", estimate, remaining=remaining)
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
        "physical_confirmation": "NOT_YET_QUALIFIED", "method_comparison": "LOCKED_PARENT" if continuation else "NOT_RUN",
        "scope": "fresh diagonal replays and each distinct off-diagonal; no statistical confidence interval"}
    if continuation and any(not c["trial_id"] for c in corners.values()):
        report["status"] = "INCOMPLETE"
    if eligible:
        area = {k: Decimal(records[c["trial_id"]]["record"]["measurement"]["area_decimal"]) for k, c in corners.items()}
        report["attribution"] = {"joint_gain": str(1-area["A11"]/area["A00"]),
            "RTL_gain_at_final_recipe": str(1-area["A11"]/area["A01"]),
            "interaction_area": str(area["A10"]+area["A01"]-area["A00"]-area["A11"]),
            "strict_3_percent_persists": 100*area["A11"] < 97*area["A00"]}
        if continuation:
            report["attribution"].update(parameter_gain_at_original_rtl=str(1-area["A01"]/area["A00"]),
                RTL_gain_at_G0=str(1-area["A10"]/area["A00"]),
                corner_areas_decimal={k: str(v) for k, v in area.items()})
        if locked["main_target"] == "PASS_STRICTLY_ABOVE_3_PERCENT" and not report["attribution"]["strict_3_percent_persists"]:
            report["status"] = "DISCREPANT"
    write_json(out/"confirmation_report.json", report)
    return report
