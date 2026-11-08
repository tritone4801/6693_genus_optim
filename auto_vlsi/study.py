"""Precommit and execute one cold, serial four-arm comparison block."""
from contextlib import closing
from pathlib import Path
import sqlite3
import json

from .common import ContractError, file_ref, identity, read_json, write_json
from .policies import GUIDED_POLICY, METHODS, REFERENCE_POLICY, STUDY_SEED, method_order
from .resources import validate_profile

STUDY_ID = "AUTO_VLSI_COMPARISON_V1_SEED20261108"
ARM_BUDGET = 18000
CONFIRMATION_BUDGET = 7200
SCHEMA = "auto_vlsi.continuation.study.v1"


def _checked(reference):
    if file_ref(reference["path"]) != reference:
        raise ContractError("Immutable comparison input changed: "+reference["path"])
    return Path(reference["path"])


def arm_specs(root):
    return [{"method": method, "ordinal": i, "campaign_id": STUDY_ID+"_"+method,
             "root": str(root/method), "budget_s": ARM_BUDGET,
             "policy": GUIDED_POLICY if method == "JOINT_GUIDED" else REFERENCE_POLICY}
            for i, method in enumerate(method_order(STUDY_SEED))]


def load_manifest(path):
    manifest = read_json(path)
    body = {k: v for k, v in manifest.items() if k != "identity"}
    if (manifest["schema_version"] != SCHEMA or manifest["identity"] != identity(SCHEMA, body)
            or manifest["study_id"] != STUDY_ID or manifest["seed"] != STUDY_SEED
            or manifest["arms"] != arm_specs(Path(manifest["output_root"]))
            or manifest["confirmation_budget_s"] != CONFIRMATION_BUDGET
            or manifest["confirmation_parent"] != "JOINT_GUIDED" or manifest["total_search_budget_s"] != 4*ARM_BUDGET):
        raise ContractError("Comparison block differs from its frozen seed, order or bounds")
    return manifest


def freeze(config_path, out):
    from .continuation_qualification import verify_common
    config_path, out = Path(config_path).resolve(), Path(out).resolve()
    config = read_json(config_path)
    if config["schema_version"] != "auto_vlsi.continuation.study_request.v1":
        raise ContractError("Expected an actual continuation qualification request")
    root = Path(config["output_root"]).resolve()
    if root.exists() or out.exists() or out.is_relative_to(root) or root.is_relative_to(out):
        raise ContractError("Frozen manifests and cold result namespaces need separate fresh destinations")
    common = verify_common(_checked(config["qualification_request"]))
    if common["study_output_root"] != str(root):
        raise ContractError("Native qualification was not bound to the requested study namespace")
    out.mkdir(parents=True, exist_ok=False)
    receipt_path = out/"common_qualification_receipt.json"
    write_json(receipt_path, common)
    body = {"schema_version": SCHEMA, "study_id": STUDY_ID, "seed": STUDY_SEED,
            "configuration_state": "FROZEN_NATIVE_QUALIFIED",
            "study_request": file_ref(config_path), "qualification": file_ref(receipt_path),
            "common_protocol": common["common_protocol"], "resource_profile_sha256": common["resource_profile_sha256"],
            "implementation_revision": common["implementation_revision"],
            "output_root": str(root), "arms": arm_specs(root), "total_search_budget_s": 4*ARM_BUDGET,
            "confirmation_parent": "JOINT_GUIDED", "confirmation_budget_s": CONFIRMATION_BUDGET,
            "candidate_space_counts": {"P_ONLY": 12, "RTL_ONLY": 18, "JOINT_RANDOM": 216, "JOINT_GUIDED": 216},
            "objective": "100*A_best < 97*A0 on whole-top source Liberty area with earliest eligible durable tie",
            "cross_arm_reuse": "immutable catalog and technology plus shared frozen qualification latency only"}
    manifest = dict(body, identity=identity(SCHEMA, body))
    write_json(out/"study_manifest.json", manifest)
    return manifest


def context_descriptor(manifest_ref, manifest, method, *, confirmation=False):
    arm = next(a for a in manifest["arms"] if a["method"] == method)
    descriptor = {"manifest": manifest_ref, "study_identity": manifest["identity"],
                  "method": method, "ordinal": arm["ordinal"], "role": "SEARCH"}
    if confirmation:
        descriptor["role"] = "LOCKED_ATTRIBUTION"
    return descriptor


def protocol_for(manifest_ref, manifest, method, *, confirmation=False):
    base = read_json(_checked(manifest["common_protocol"]))
    arm = next(a for a in manifest["arms"] if a["method"] == method)
    return dict(base, configuration_state="FROZEN_COMPARISON_QUALIFIED",
                search=dict(base["search"], method=method, policy=arm["policy"], seed=manifest["seed"]),
                continuation_receipt=manifest["qualification"],
                comparison=context_descriptor(manifest_ref, manifest, method, confirmation=confirmation))


def verify_registration(descriptor, root, campaign_id, context_kind, budget):
    if not descriptor:
        raise ContractError("New native context has no frozen study role")
    manifest = load_manifest(_checked(descriptor["manifest"]))
    method = descriptor["method"]
    if method not in METHODS:
        raise ContractError("Method is outside the frozen comparative block")
    arm = next(a for a in manifest["arms"] if a["method"] == method)
    attribution = context_kind == "COMPARISON_CONFIRMATION"
    expected = context_descriptor(descriptor["manifest"], manifest, method, confirmation=attribution)
    expected_id, expected_root, expected_budget = arm["campaign_id"], Path(arm["root"]), ARM_BUDGET
    if attribution:
        if method != "JOINT_GUIDED":
            raise ContractError("Only the new guided result can parent fresh attribution")
        expected_id += "_LOCKED_2X2"
        expected_root = Path(manifest["output_root"])/"locked_2x2"
        expected_budget = CONFIRMATION_BUDGET
    if descriptor != expected or (campaign_id, Path(root).resolve(), budget) != (expected_id, expected_root, expected_budget):
        raise ContractError("Native comparison context ID, root, role or bound changed")
    return manifest, arm


def _sealed_metadata(root, expected_id):
    path = Path(root)/"campaign.sqlite3"
    if not path.is_file():
        raise ContractError("Precommitted preceding context has no original clock")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
        keys = ("campaign_id", "context_kind", "sealed", "clock")
        metadata = {k: json.loads(v) for k, v in db.execute(
            "SELECT key,value FROM metadata WHERE key IN (?,?,?,?)", keys)}
    if metadata["campaign_id"] != expected_id or metadata["context_kind"] != "COMPARISON" or not metadata["sealed"]:
        raise ContractError("Precommitted preceding arm is not independently sealed")
    return metadata


def verify_arm(protocol, root, campaign_id, context_kind, parent, *, resume=False):
    from .native import unique_refs
    attribution = context_kind == "COMPARISON_CONFIRMATION"
    descriptor = protocol["comparison"]
    manifest, arm = verify_registration(descriptor, root, campaign_id, context_kind,
        CONFIRMATION_BUDGET if attribution else ARM_BUDGET)
    expected = protocol_for(descriptor["manifest"], manifest, arm["method"], confirmation=attribution)
    if protocol != expected:
        raise ContractError("Method protocol differs from the frozen common protocol and policy")
    receipt = read_json(_checked(protocol["continuation_receipt"]))
    if (receipt["schema_version"] != "auto_vlsi.continuation.common_qualification_receipt.v1"
            or receipt["resource_profile_sha256"] != validate_profile(protocol["resource_profile"])
            or receipt["implementation_files"] != protocol["implementation_files"]):
        raise ContractError("Comparison lacks matching common native qualification")
    unique_refs(protocol["implementation_files"]+protocol["native_tools"])
    preceding = manifest["arms"] if attribution else manifest["arms"][:arm["ordinal"]]
    for prior in preceding:
        _sealed_metadata(prior["root"], prior["campaign_id"])
    if attribution:
        from .report import read_sealed
        _, _, locked = read_sealed(arm["root"])
        references = [file_ref(Path(arm["root"])/p) for p in ("campaign.sqlite3", "protocol.json", "sealed_result.json")]
        expected_parent = {"campaign_id": arm["campaign_id"], "sealed": True,
                           "locked_winner_trial_id": locked["winner_trial_id"], "references": references}
        if parent != expected_parent or not locked["winner_trial_id"]:
            raise ContractError("Fresh attribution is not bound to the sealed guided incumbent")
    elif parent is not None:
        raise ContractError("A cold comparative arm may not inherit target evidence")
    if not attribution and any(Path(a["root"]).exists() for a in manifest["arms"][arm["ordinal"]+1:]):
        raise ContractError("A later arm already has a namespace before this arm closed")


def verify_authorized_stage(authority):
    actor = authority["registry_actor"]
    manifest, arm = verify_registration(authority["comparison"], actor["campaign_root"],
        authority["campaign_id"], authority["context_kind"], authority["execution_budget_s"])
    receipt = read_json(_checked(authority["entry_receipt"]))
    if (authority["entry_receipt"] != manifest["qualification"] or
            authority["resource_profile_sha256"] != manifest["resource_profile_sha256"] or
            authority["resource_profile_sha256"] != receipt["resource_profile_sha256"] or
            authority["implementation_files"] != receipt["implementation_files"]):
        raise ContractError("Native stage authority differs from common profile qualification")


def run(manifest_path, out, *, resume=False):
    from .controller import Session
    from .report import read_sealed, seal
    from .resources import LegacyHostLease
    from auto_vlsi_postlock.confirmation_adapter import confirm
    path, out = Path(manifest_path).resolve(), Path(out).resolve()
    ref = file_ref(path)
    manifest = load_manifest(path)
    if out != Path(manifest["output_root"]):
        raise ContractError("Execution may only use the precommitted output root")
    base = read_json(_checked(manifest["common_protocol"]))
    with LegacyHostLease(base["resource_profile"]["shared_lock"]):
        # Session opens its own exclusion. Release this probe before opening
        # any session and use a separate suite writer lock below.
        if not resume:
            out.mkdir(parents=True, exist_ok=False)
            write_json(out/"study_binding.json", ref)
        elif read_json(out/"study_binding.json") != ref:
            raise ContractError("Resume must use the original study binding")
    import fcntl
    with (out/"study_writer.lock").open("ab") as writer:
        fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
        results = []
        for arm in manifest["arms"]:
            root = Path(arm["root"])
            if root.exists() and (root/"sealed_result.json").is_file():
                meta, _, result = read_sealed(root)
                if meta["campaign_id"] != arm["campaign_id"]:
                    raise ContractError("Sealed result belongs to a different cold arm")
            else:
                if root.exists():
                    if not resume:
                        raise ContractError("A started arm needs its original clock recovery")
                    session = Session(root)
                else:
                    config = out/(arm["method"]+"_protocol.json")
                    expected = protocol_for(ref, manifest, arm["method"])
                    if config.exists():
                        if read_json(config) != expected:
                            raise ContractError("Prepared arm configuration changed before start")
                    else:
                        write_json(config, expected)
                    session = Session(root, config, create=True, campaign_id=arm["campaign_id"], context_kind="COMPARISON")
                try:
                    if len(session.policy.actions) != manifest["candidate_space_counts"][arm["method"]]:
                        raise ContractError("Cold materialization did not match the frozen legal action count")
                    result = seal(session, session.run_search())
                finally:
                    session.close()
            results.append({"method": arm["method"], "campaign_id": result["campaign_id"],
                            "terminal_state": result["campaign_status"]})
            write_json(out/"study_status.json", {"phase": "ARM_TERMINAL", "terminal_methods": results},
                       replace=(out/"study_status.json").exists())
        guided = out/"JOINT_GUIDED"
        _, _, locked = read_sealed(guided)
        attribution = out/"locked_2x2"
        if not locked["winner_trial_id"]:
            confirmation = {"status": "BLOCKED", "cause": "Guided arm has no eligible locked winner"}
        elif (attribution/"confirmation_report.json").is_file():
            confirmation = read_json(attribution/"confirmation_report.json")
        elif attribution.exists():
            raise ContractError("Attribution already started; preserve its original bounded clock and evidence")
        else:
            config = out/"LOCKED_2X2_protocol.json"
            expected = protocol_for(ref, manifest, "JOINT_GUIDED", confirmation=True)
            if config.exists():
                if read_json(config) != expected:
                    raise ContractError("Prepared attribution configuration changed")
            else:
                write_json(config, expected)
            confirmation = confirm(guided, attribution, comparison_protocol=config)
        status = {"phase": "FOUR_ARMS_TERMINAL", "terminal_methods": results, "confirmation": confirmation["status"]}
        write_json(out/"study_status.json", status, replace=True)
        return status
