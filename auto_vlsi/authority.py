"""Bounded native qualification or independently qualified experiment authority.

Controlled budgets are stop limits, not invented AES performance predictions.
The user permits adapting system resources to actual availability and requires
the observed resources in the report. Proof/measurement/deadline gates remain.
"""
from __future__ import annotations
from pathlib import Path
from .common import ContractError, file_ref, identity, read_json
from .native import unique_refs
from .resources import validate_profile


def verify_authority(reference, *, campaign_id, context_kind, resource_profile, registry_actor):
    if file_ref(reference["path"]) != reference:
        raise ContractError("Native execution authority changed")
    value = read_json(reference["path"])
    if (value["schema_version"] != "auto_vlsi.execution_authority.v1" or value["campaign_id"] != campaign_id or
            value["context_kind"] != context_kind or value["resource_profile_sha256"] != validate_profile(resource_profile) or
            value["registry_actor"] != registry_actor):
        raise ContractError("Native authority context/profile/host generation differs")
    unique_refs(value["implementation_files"] + value["tools"])
    if context_kind == "QUALIFICATION":
        if (value["scope"] != "CONTROLLED_QUALIFICATION_ONLY" or
                value["main_campaign_permission"] is not False or value["bounds_are_calibrated_predictions"] is not False or
                not value["qualification_purpose"] or not 0 < value["execution_budget_s"] < 7*86400):
            raise ContractError("Controlled qualification authority is incomplete")
    elif context_kind in ("COMPARISON", "COMPARISON_CONFIRMATION"):
        if value["scope"] != "QUALIFIED_COMPARISON" or value["comparison"] != registry_actor["comparison"]:
            raise ContractError("Comparison authority differs from its precommitted context")
        from .study import verify_authorized_stage
        verify_authorized_stage(value)
    else:
        if value["scope"] != "QUALIFIED_EXPERIMENT" or not value.get("entry_receipt"):
            raise ContractError("Main/confirmation needs independent native entry qualification")
        # The independent entry checker must be implemented and frozen before
        # this branch can authorize a formal experiment.
        from .entry import verify_entry_receipt
        verify_entry_receipt(value["entry_receipt"], value)
    return value


def verify_stage_authority(spec):
    profile, actor = spec["resource_profile"], spec["registry_actor"]
    value = verify_authority(spec["execution_authority"], campaign_id=spec["campaign_id"], context_kind=spec["context_kind"],
        resource_profile=profile, registry_actor=actor)
    if spec["resource_profile_sha256"] != identity("auto_vlsi.resource_profile.v1", profile):
        raise ContractError("Stage resource-profile key changed")
    registry = read_json(spec["host_registry_path"])
    if registry["active_context"] != actor:
        raise ContractError("A stale native owner may not launch another process")
    if (spec["cpu_ids"] != profile["lane_masks"][spec["lane"]] or spec["stage_cap_s"] != profile["stage_profiles"][spec["kind"]]["cap_s"] or
            spec["memory_watchdog_bytes"] != profile["stage_profiles"][spec["kind"]]["memory_bound_bytes"] or
            spec["system_memory_reserve_bytes"] != profile["system_reserve_bytes"] or spec["nice_increment"] != 10):
        raise ContractError("Stage limits differ from the declared native envelope")
    if spec["argv"][0] not in {r["path"] for r in value["tools"]}:
        raise ContractError("Native executable is outside the frozen qualification/experiment set")
    if spec["argv"][1:2] == ["-m"] and spec["argv"][2] not in value["allowed_python_modules"]:
        raise ContractError("Native helper module is not frozen in this authority")
    return value
