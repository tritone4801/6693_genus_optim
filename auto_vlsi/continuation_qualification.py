"""One bounded common native qualification, using the sealed source as a pin."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from .common import ContractError, file_ref, read_json, sha256, write_json
from .completion import MARGINS, MINIMUM, RELATIVE_MARGIN, VERSION, WINDOW, margin
from .configuration import implementation_files
from .contracts import G0
from .entry import (NEGATIVE_CASES, POSITIVE_CASES, checked, verify_settings,
                    verify_source_fault, verify_terminal_stage)
from .license_probe import frozen_query
from .native import platform_refs, unique_refs
from .proof import consume_native_proof
from .qualification_replay import same_content, verify_case_binding
from .report import read_sealed, seal
from .resources import LegacyHostLease, lock_identity, validate_profile
from .search import Action
from .state import BoundedExecutionClock
from .technology_store import TechnologyStore

BUDGET_S = 7200
HISTORICAL_PROTOCOL_SHA256 = "83e19bb338fbe225264d2dcd96275c4896b177d8008d4e546ba1447adcce0e65"
CAPS = {"C0": 180, "C1": 300, "GENUS": 2065, "C2": 300}
QUALIFICATION_ID = "AUTO_VLSI_CONTINUATION_COMMON_20261108_R1"
CORRECTIVE_ID = QUALIFICATION_ID+"_CORRECTION_01"


def software_suite(reference):
    path = checked(reference)
    tree = ET.parse(path)
    suites = [tree.getroot()] if tree.getroot().tag == "testsuite" else list(tree.getroot().findall("testsuite"))
    tests = sum(int(s.attrib["tests"]) for s in suites)
    if not tests or any(int(s.get(k, "0")) for s in suites for k in ("errors", "failures")):
        raise ContractError("The continuation needs actual passing software regression evidence")
    return tests


def estimator_settings(priors):
    return {"id": VERSION, "minimum_completed_samples": MINIMUM, "window_completed_samples": WINDOW,
            "relative_margin": RELATIVE_MARGIN, "absolute_margin_s": MARGINS, "prior_upper_s": priors,
            "grouping": "pooled_stage_with_frozen_effective_native_profile",
            "censoring_scope": "same_arm_exact_action_or_C1_semantic_obligation"}


def resolve_base(checkout, root, historical):
    base = deepcopy(historical)
    profile = base["resource_profile"]
    if ({k: profile["stage_profiles"][k]["cap_s"] for k in CAPS} != CAPS or
            base["acceptance_cleanup_allowance_s"] != 90 or profile["cleanup_allowance_s"] != 15 or
            profile["lane_masks"] != [[10, 11]] or profile["cpu_pool"] != [10, 11, 12, 13] or
            lock_identity(profile["shared_lock"]["path"]) != profile["shared_lock"]):
        raise ContractError("The exact serial runtime, cap, or shared-lock authority changed")
    st = root.stat()
    profile.update(execution_context="COMPARISON", writable_root=str(root),
        writable_root_identity={"path": str(root), "dev": st.st_dev, "ino": st.st_ino, "uid": st.st_uid},
        license_probe=frozen_query(profile["lmutil"], os.environ.get("CDS_LIC_FILE", "")))
    profile["stage_profiles"]["GUARD"] = dict(profile["stage_profiles"]["C0"], cap_s=20)
    base["configuration_state"] = "RESOLVED_CONTINUATION"
    base.pop("entry_receipt")
    base["continuation_qualification"] = True
    base["original_source_root"] = str(checkout/"auto_vlsi/vendor/secworks_aes")
    base["technology_store_path"] = str(root/"technology_store")
    base["entry_recheck_root"] = str(root/"entry_rechecks")
    base["implementation_files"] = implementation_files(checkout) + [
        file_ref(p) for p in sorted((checkout/"auto_vlsi_postlock").rglob("*"))
        if p.is_file() and p.suffix in (".py", ".tcl", ".json")]
    for record, key, new in (
        (base["genus_profile"], "producer", checkout/"auto_vlsi/native/synthesize.tcl"),
        (base["proof_profile"], "template", checkout/"auto_vlsi/native/prove_template.do"),
    ):
        ref = file_ref(new)
        if not same_content(ref, record[key]):
            raise ContractError("The original native synthesis/proof command changed")
        record[key] = ref
    if file_ref(sys.executable) != base["python"]["file"]:
        raise ContractError("Common qualification uses a different Python executable")
    unique_refs(base["implementation_files"]+base["native_tools"])
    platform_refs(base["platform"])
    catalog = read_json(checked(base["catalog"]["manifest"]))
    if len(catalog["entries"]) != 9 or catalog["sha256"] != base["catalog"]["sha256"] or len(base["qualified_recipes"]) != 12:
        raise ContractError("The immutable qualified provider/recipe catalog changed")
    base["completion_estimator"] = estimator_settings({})
    base["c2_retry"] = {"enabled": False, "maximum_attempts": 1, "aggregate_cap_s": CAPS["C2"],
                        "reason": "No semantics-preserving higher-effort solver profile qualified for this block"}
    base["confirmation_budget_s"] = 7200
    base["optional"]["method_comparison"] = True
    return base


def bind_decoded_models(profile, libraries):
    """Rebind identical decoded Liberty bytes in their selected ordered store."""
    current = [file_ref(path) for path in libraries]
    previous = profile["models"]
    if len(current) != len(previous) or any(not same_content(a, b) for a, b in zip(current, previous)):
        raise ContractError("Resolved proof libraries changed ordered Liberty content")
    return dict(profile, models=current)


def original_failed_attempt(root):
    """A single corrective attempt can share the initial two-hour anchor."""
    prior = Path(root)/"common_qualification"
    meta, _, result = read_sealed(prior)
    if (meta["campaign_id"] != QUALIFICATION_ID or meta["context_kind"] != "QUALIFICATION" or
            meta["clock"]["budget_s"] != BUDGET_S or result["campaign_status"] != "COMMON_NATIVE_QUALIFICATION_FAILED"
            or len(result["trials"]) != 1 or result["trials"][0]["record"]["validation_reasons"] !=
            ["ContractError: C1/C2 functional models differ from the selected source technology"]):
        raise ContractError("The recorded common failure is outside the declared binding correction")
    return {"result": file_ref(prior/"sealed_result.json"), "clock": meta["clock"],
            "failed_elapsed_s": result["clock"]["last_elapsed_s"],
            "scope": "same original common-qualification clock with prior failed evidence sealed"}


def retained_proofs(historical, protocol, original, directory):
    prior_entry = read_json(checked(historical["entry_receipt"]))
    prior = read_json(checked(prior_entry["request"]))
    cases = {row["case_id"]: row for row in prior["native_proofs"]}
    if set(cases) != POSITIVE_CASES | NEGATIVE_CASES or len(cases) != len(prior["native_proofs"]):
        raise ContractError("The retained real native proof matrix is incomplete")
    directory.mkdir()
    results = {}
    for name, case in cases.items():
        replay = verify_case_binding(checked(case["binding"]), case=name, original_inventory=original, protocol=protocol)
        spec, receipt = verify_terminal_stage(case["receipt"])
        binding = read_json(case["binding"]["path"])
        if spec["argv"] != binding["argv"]:
            raise ContractError("A retained negative invocation differs from its exact proof binding")
        verify_source_fault(name, binding, protocol["original_sources"])
        result = consume_native_proof(case["binding"]["path"], receipt, receipt["stdout"]["path"],
                                      campaign_id=binding["campaign_id"])
        verdict = result["status"]
        if (name in POSITIVE_CASES and verdict != "PASS_PROVEN" or
                name in NEGATIVE_CASES and verdict in ("PASS_PROVEN", "PASS_IDENTITY", "TIMEOUT") or
                name in ("wrong_leaf_bit", "swapped_byte", "c2_corrupt") and verdict != "NEQ"):
            raise ContractError("The retained native proof does not close its declared qualification case: "+name)
        path = directory/(name+".json")
        write_json(path, {"source_case": case, "derivation": replay, "certificate": result})
        results[name] = file_ref(path)
    return results


def _check_guard(reference, profile):
    spec, receipt = verify_terminal_stage(reference)
    guard = json.loads(Path(receipt["stdout"]["path"]).read_text())
    if (receipt["state"] != "SUCCEEDED" or receipt["exit_code"] != 0 or
            spec["argv"][1:3] != ["-m", "auto_vlsi.tools.native_guard_fixture"] or
            guard["before"] != profile["lane_masks"][0] or guard["after"] != guard["before"] or
            guard["widened"] or guard["escaped"]):
        raise ContractError("Actual CPU confinement, child session, or cleanup guard failed")
    return guard


def run(checkout, root, historical_protocol, software_xml, revision, *, inherited_lock_fd=None, correction=False):
    from .controller import Session
    checkout, root = Path(checkout).resolve(), Path(root).resolve()
    historical_protocol = Path(historical_protocol).resolve()
    software_suite(file_ref(software_xml))
    if sha256(historical_protocol) != HISTORICAL_PROTOCOL_SHA256:
        raise ContractError("Original frozen protocol does not match the historical delivery")
    historical = read_json(historical_protocol)
    lease = LegacyHostLease(historical["resource_profile"]["shared_lock"])
    if inherited_lock_fd is None:
        lease.acquire()
    else:
        lease.fd = os.dup(inherited_lock_fd)
        lease.check()
    session = None
    try:
        previous = original_failed_attempt(root) if correction else None
        clock = BoundedExecutionClock(previous["clock"]) if correction else BoundedExecutionClock.start_bounded(BUDGET_S)
        if clock.remaining() <= 0:
            raise ContractError("The original qualification envelope already ended")
        protocol = resolve_base(checkout, root, historical)
        platform = protocol["platform"]
        resolved = TechnologyStore(protocol["technology_store_path"]).resolve(
            [r["path"] for r in platform["libraries"]], [r["path"] for r in platform["lefs"]],
            protocol["technology_interpretation"])
        protocol["proof_profile"] = bind_decoded_models(protocol["proof_profile"], resolved["libraries"])
        path = root/("qualification_protocol_correction_01.json" if correction else "qualification_protocol.json")
        write_json(path, protocol)
        context = root/("common_qualification_correction_01" if correction else "common_qualification")
        session = Session(context, path, create=True, campaign_id=CORRECTIVE_ID if correction else QUALIFICATION_ID,
            context_kind="QUALIFICATION", bounded_seconds=BUDGET_S, inherited_lock_fd=os.dup(lease.fd),
            qualification_clock=clock)
        work = session.root
        def stage(stage_id, kind, argv, inputs, *, environment=None):
            result = session.execute(stage_id, "qualification", kind,
                {"argv": argv, "inputs": inputs, "input_key": inputs[0]["sha256"], "binding_path": str(path),
                 "cwd": str(work), "environment": environment or {}},
                remaining_path=protocol["resource_profile"]["stage_profiles"][kind]["cap_s"]+30)
            if result["state"] != "SUCCEEDED" or result["exit_code"] != 0:
                raise ContractError("Fresh actual-host qualification stage failed: "+stage_id)
            return file_ref(work/"stages"/stage_id/"receipt.json")
        guard_source = file_ref(checkout/"auto_vlsi/tools/native_guard_fixture.py")
        guard = stage("runtime_guard", "GUARD", [sys.executable, "-m", "auto_vlsi.tools.native_guard_fixture"], [guard_source])
        _check_guard(guard, protocol["resource_profile"])
        settings_script = file_ref(checkout/"auto_vlsi/native/qualify_settings.tcl")
        table = work/"settings.tsv"
        settings = {"script": settings_script, "receipt": stage("native_settings", "GENUS",
            [protocol["genus_profile"]["tool"]["executable"], "-no_gui", "-batch", "-files", settings_script["path"]],
            [settings_script], environment={"AV_SETTINGS_TABLE": str(table)}), "table": file_ref(table)}
        verify_settings(settings)
        retained = retained_proofs(historical, protocol, session.original, work/"retained_proof_rechecks")
        original = session.policy.original
        canright = session.policy.by_pair[("forward:canright", "inverse:original")]
        for rtl in (original, canright):
            action = Action(rtl, G0)
            _, decision = session.policy.reserve(action, "fixed_common_qualification",
                session.required_path(action), remaining=session.store.clock.remaining())
            accepted = session.run_trial(session.reserve(action, decision))
            if accepted["disposition"] not in ("ELIGIBLE", "VERIFIED_INFEASIBLE"):
                raise ContractError("Fresh integrated qualification did not independently prove and measure "+rtl.forward_id)
        if clock.remaining() <= 0:
            raise ContractError("Common qualification expired before independent sealing")
        seal(session, "COMMON_NATIVE_QUALIFICATION_COMPLETE")
        request = {"schema_version": "auto_vlsi.continuation.common_qualification_request.v1",
            "revision": revision, "software_xml": file_ref(software_xml), "guard": guard, "settings": settings,
            "retained_proofs": retained, "historical_protocol": file_ref(historical_protocol),
            "qualification_root": str(work), "qualification_protocol": file_ref(path),
            "study_output_root": str(root/"study"), "previous_failed_attempt": previous}
        target = root/"common_qualification_request.json"
        write_json(target, request)
        return target
    except (OSError, ValueError, KeyError, TypeError) as error:
        if session is not None and not session.store.metadata()["sealed"] and not session.runner.active_resources():
            session.store.append_event("COMMON_QUALIFICATION_FAILED", {"error": str(error)})
            seal(session, "COMMON_NATIVE_QUALIFICATION_FAILED")
        raise
    finally:
        if session is not None:
            session.close()
        lease.close()


def verify_common(request_path):
    """Independently derive calibration from successful, current in-clock receipts."""
    request = read_json(request_path)
    if request["schema_version"] != "auto_vlsi.continuation.common_qualification_request.v1":
        raise ContractError("Unexpected continuation native qualification request")
    root = Path(request["qualification_root"])
    protocol = read_json(checked(request["qualification_protocol"]))
    profile = protocol["resource_profile"]
    meta, events, result = read_sealed(root)
    seal_event = events[-1]
    previous = request.get("previous_failed_attempt")
    expected_id = CORRECTIVE_ID if previous else QUALIFICATION_ID
    if previous:
        if (previous != original_failed_attempt(root.parent) or
                any(meta["clock"][k] != previous["clock"][k] for k in
                    ("started_utc", "deadline_utc", "started_boottime", "boot_id", "budget_s"))):
            raise ContractError("The corrective attempt did not share the sealed failure's original clock")
    if (meta["campaign_id"] != expected_id or meta["context_kind"] != "QUALIFICATION" or
            meta["clock"]["budget_s"] != BUDGET_S or result["campaign_status"] != "COMMON_NATIVE_QUALIFICATION_COMPLETE" or
            seal_event["kind"] != "CAMPAIGN_SEALED" or seal_event["elapsed_s"] > BUDGET_S or
            read_json(root/"protocol.json") != protocol or
            sha256(checked(request["historical_protocol"])) != HISTORICAL_PROTOCOL_SHA256):
        raise ContractError("Common qualification is not closed inside its one original bounded context")
    tests = software_suite(request["software_xml"])
    _check_guard(request["guard"], profile)
    if verify_settings(request["settings"]) != protocol["qualified_recipes"]:
        raise ContractError("Fresh native settings disagree with the formal recipes")
    if set(request["retained_proofs"]) != POSITIVE_CASES | NEGATIVE_CASES:
        raise ContractError("Native positive/negative coverage matrix is incomplete")
    for ref in request["retained_proofs"].values():
        checked(ref)
    if (len(result["trials"]) != 2 or [t["request"]["forward_id"] for t in result["trials"]] != ["forward:original", "forward:canright"] or
            any(t["acceptance"]["disposition"] not in ("ELIGIBLE", "VERIFIED_INFEASIBLE") for t in result["trials"])):
        raise ContractError("The actual fresh identity and nonidentity trial pair is absent")
    stage_receipts, timings = {}, {}
    for event in events:
        if event["kind"] == "COMPLETION_ESTIMATOR_UPDATED":
            for sample in event["payload"]["samples"]:
                if sample["disposition"] == "COMPLETED":
                    kind = sample["kind"]
                    if kind != "acceptance":
                        ref = file_ref(root/"stages"/sample["sample_id"]/"receipt.json")
                        spec, receipt = verify_terminal_stage(ref)
                        limit = profile["stage_profiles"][kind]
                        if (spec["resource_profile"] != profile or receipt["campaign_id"] != expected_id or
                                receipt["service_wall_s"] != sample["seconds"] or receipt["state"] != "SUCCEEDED" or
                                receipt["memory_peak_sampled_rss_sum_bytes"] > limit["memory_bound_bytes"]):
                            raise ContractError("Calibrating sample disagrees with its native receipt")
                        stage_receipts[sample["sample_id"]] = ref
                    timings.setdefault(kind, []).append(sample["seconds"])
    if set(timings) != {*CAPS, "acceptance"}:
        raise ContractError("Every stage needs current in-clock positive qualification timings")
    priors = {kind: margin(kind, max(values)) for kind, values in timings.items()}
    if any(value > (CAPS | {"acceptance": 90})[kind] for kind, value in priors.items()):
        raise ContractError("Current successful durations lack the frozen admission margin")
    protocol["completion_estimator"] = estimator_settings(priors)
    native_root = Path(request["study_output_root"]).parent
    common_path = native_root/"common_protocol.json"
    if common_path.exists():
        if read_json(common_path) != protocol:
            raise ContractError("Previously derived common protocol differs")
    else:
        write_json(common_path, protocol)
    return {"schema_version": "auto_vlsi.continuation.common_qualification_receipt.v1",
        "implementation_revision": request["revision"], "implementation_files": protocol["implementation_files"],
        "request": file_ref(request_path), "common_protocol": file_ref(common_path),
        "qualification_result": file_ref(root/"sealed_result.json"), "qualification_clock": meta["clock"],
        "consumed_wall_s": seal_event["elapsed_s"], "study_output_root": request["study_output_root"],
        "resource_profile_sha256": validate_profile(profile), "successful_stage_receipts": stage_receipts,
        "successful_timings_s": timings, "frozen_priors_s": priors, "software_test_count": tests,
        "solver_retry": protocol["c2_retry"], "previous_failed_attempt": previous,
        "mode": "native_headless_serial_two_core"}
