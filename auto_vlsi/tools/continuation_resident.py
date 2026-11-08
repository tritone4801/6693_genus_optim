"""One finite continuation workload on cadpc12, detached from the SSH client."""
import argparse
import os
from pathlib import Path
import re
import sys
import time
import traceback

from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.continuation_qualification import (HISTORICAL_PROTOCOL_SHA256, resolve_base,
                                                  original_failed_attempt, run as qualify_common, software_suite)
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity, same_process
from auto_vlsi.state import BoundedExecutionClock
from auto_vlsi.study import freeze, run as run_study
from auto_vlsi.study_report import report_study
from auto_vlsi_postlock import physical_prequalification, physical_workflow


def run(root, *, correction=False):
    root = Path(root).resolve()
    checkout = Path(__file__).parents[2]
    prior = root.parent/"AUTO_VLSI_NATIVE_20261104_15"
    historical = prior/"frozen_protocol/protocol.json"
    inputs = root/"correction_inputs" if correction else root
    expected_source = root/("source_correction_01" if correction else "source")
    source = read_json(inputs/"SOURCE_REVISION.json")
    if (root.name != "AUTO_VLSI_CONTINUATION_20261108_R1" or checkout != expected_source or
            not re.fullmatch(r"[0-9a-f]{40}", source["revision"]) or
            file_ref(historical)["sha256"] != HISTORICAL_PROTOCOL_SHA256):
        raise ContractError("Continuation scratch root, source revision or historical binding differs")
    for item in source["transport_files"]:
        actual = file_ref(inputs/item["name"])
        if (actual["sha256"], actual["bytes"]) != (item["sha256"], item["bytes"]):
            raise ContractError("Continuation transfer identity changed: "+item["name"])
    tests = inputs/"SOFTWARE_REGRESSION_02.xml"
    software_suite(file_ref(tests))
    tag = "resident_correction_01" if correction else "resident"
    status_path = root/(tag+"_status.json")
    status = {"schema_version": "auto_vlsi.continuation.resident.v1", "phase": "INITIALIZING",
              "root": str(root), "source_revision": source["revision"], "owner_process": process_identity(os.getpid()),
              "native_mode": "headless Genus, Conformal and independent Innovus",
              "bounds_s": {"common": 7200, "physical_prequalification": 7200, "per_arm": 18000,
                           "locked_2x2": 7200, "matched_pair": 21600, "total_native": 115200}}
    if correction:
        first = read_json(root/"resident_status.json")
        if (same_process(first["owner_process"]) or first["phase"] != "NEEDS_RECONCILIATION"
                or first.get("failed_phase") != "COMMON_NATIVE_QUALIFICATION" or (root/"study").exists()):
            raise ContractError("The initial execution is still active or a study already started")
        prior_failure = original_failed_attempt(root)
        if BoundedExecutionClock(prior_failure["clock"]).remaining() <= 0:
            raise ContractError("The original common qualification time expired")
        status["common_correction"] = prior_failure
    write_json(status_path, status)

    def publish(phase, **fields):
        status.update(phase=phase, observed_utc=time.time(), **fields)
        write_json(status_path, status, replace=True)
        print({"phase": phase, **fields}, flush=True)

    try:
        protocol = resolve_base(checkout, root, read_json(historical))
        docs = [file_ref(root/name) for name in ("INNOVUS_TRACK_COMMANDS_READONLY.json", "INNOVUS_UNIT_COMMANDS_READONLY.json")]
        physical_root = root/"physical_qualification"
        prequal = None
        if correction:
            physical_ref = file_ref(physical_root/"physical_result.json")
            if physical_ref != first["physical_evidence"]:
                raise ContractError("Independent physical result changed during common correction")
            prequal = read_json(physical_ref["path"])
            publish("PHYSICAL_PREQUALIFICATION_TERMINAL", physical_prequalification=prequal["status"],
                    physical_evidence=physical_ref)
        else:
            publish("PHYSICAL_PREQUALIFICATION")
            try:
                with LegacyHostLease(protocol["resource_profile"]["shared_lock"]) as lease:
                    prequal = physical_prequalification.run(physical_root, protocol,
                        prior/"AUTO_VLSI_MAIN_20261104_01", docs, lease.fd)
                publish("PHYSICAL_PREQUALIFICATION_TERMINAL", physical_prequalification=prequal["status"],
                        physical_evidence=file_ref(physical_root/"physical_result.json"))
            except (OSError, ValueError, KeyError, TypeError) as error:
                # Any uncertain descendants still hold the same exclusion inode.
                # The common context must obtain it and reconcile the prior actor.
                publish("PHYSICAL_PREQUALIFICATION_FAILED", physical_prequalification="INCOMPLETE",
                        physical_exception=type(error).__name__+": "+str(error))
        publish("COMMON_NATIVE_QUALIFICATION")
        request = qualify_common(checkout, root, historical, tests, source["revision"], correction=correction)
        config = root/"study_request.json"
        write_json(config, {"schema_version": "auto_vlsi.continuation.study_request.v1",
                           "qualification_request": file_ref(request), "output_root": str(root/"study")})
        publish("FREEZING_COMPARISON")
        freeze(config, root/"frozen_study")
        manifest = root/"frozen_study/study_manifest.json"
        publish("FOUR_ARM_COMPARISON", study_manifest=file_ref(manifest))
        study = run_study(manifest, root/"study")
        publish("LOCKED_ATTRIBUTION_TERMINAL", study=study)
        pair = "NOT_RUN"
        if prequal and prequal["status"] == "QUALIFIED_API_AND_TECHNOLOGY":
            attribution = root/"study/locked_2x2"
            report = attribution/"confirmation_report.json"
            if report.is_file() and read_json(report)["all_corners_feasible"]:
                publish("MATCHED_PHYSICAL_CONFIRMATION")
                with LegacyHostLease(protocol["resource_profile"]["shared_lock"]) as lease:
                    result = physical_workflow.run(root/"study/JOINT_GUIDED", attribution, root/"physical_confirmation",
                        lease.fd, prequalification=file_ref(physical_root/"physical_result.json"))
                pair = result["status"]
            else:
                pair = "BLOCKED_PARENT_EVIDENCE"
        elif prequal:
            pair = prequal["status"]
        publish("EXPORTING_SEALED_EVIDENCE", physical_pair=pair)
        report = report_study(root/"study", root/"report")
        publish("TERMINAL", report=file_ref(root/"report/COMPARISON_REPORT.json"),
                comparability=report["comparability"])
    except BaseException as error:
        failed = status["phase"]
        write_json(root/(tag+"_failure.json"), {"phase": failed, "error": type(error).__name__+": "+str(error),
                                                "traceback": traceback.format_exc()})
        publish("NEEDS_RECONCILIATION", failed_phase=failed, error=type(error).__name__+": "+str(error))
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--correction", action="store_true")
    args = parser.parse_args()
    if os.name != "posix" or sorted(os.sched_getaffinity(0)) != [10, 11, 12, 13]:
        sys.exit("Run inside the declared cadpc12 pool")
    run(args.root, correction=args.correction)
