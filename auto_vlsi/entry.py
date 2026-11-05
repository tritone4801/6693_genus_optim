"""Artifact-driven native entry gate. No editable READY/PASS flag authorizes work."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict
import json
import os
from pathlib import Path
import sqlite3
import time
import xml.etree.ElementTree as ET
from .acceptance import EvidenceConsumer, verify_admission
from .common import ContractError, check_ref, file_ref, identity, read_json, sha256, write_json
from .contracts import DesignSpec, G0, RECIPES
from .emitted_check import consume_target_c0
from .frontend import ElaboratedDesign
from .leaf_check import Icarus
from .mutations import SOURCE_MUTATIONS, mutate_sources
from .native import platform_refs, unique_refs
from .proof import consume_native_proof
from .state import BoundedExecutionClock
from .technology_store import TechnologyStore


POSITIVE_CASES = {"c1_original_clone", "c1_canright", "c2_original"}
NEGATIVE_CASES = set(SOURCE_MUTATIONS)|{"c2_corrupt", "missing_models", "missing_module"}


def checked(reference):
    if file_ref(reference["path"]) != reference:
        raise ContractError("Qualification evidence identity changed: "+reference["path"])
    return Path(reference["path"])


def verify_terminal_stage(receipt_ref):
    receipt = read_json(checked(receipt_ref))
    spec = read_json(checked(receipt["specification"]))
    if (spec.get("synthetic_fixture") is True or receipt["remaining_owned"] or
            receipt["inputs_before"] != receipt["inputs_after"] or receipt["inputs_before"] != spec["inputs"] or
            receipt["input_key"] != spec["input_key"] or receipt["campaign_id"] != spec["campaign_id"] or
            receipt["confinement"]["cpu_ids"] != spec["cpu_ids"] or len(spec["cpu_ids"]) != 2 or
            not receipt["confinement"]["no_new_privileges"] or receipt["observed_nice"] < 10 or
            receipt["confinement"]["cleanup"] != "unreaped_direct_child_session_anchor_v1"):
        raise ContractError("Native qualification ownership/resource/input closure failed")
    unique_refs(receipt["inputs_before"])
    checked(receipt["stdout"])
    verify_admission(spec["admission"], spec, spec["resource_profile"])
    verify_admission(receipt["launch_admission"], spec, spec["resource_profile"])
    return spec, receipt


def verify_settings(case):
    spec, receipt = verify_terminal_stage(case["receipt"])
    table = checked(case["table"])
    if (receipt["state"] != "SUCCEEDED" or receipt["exit_code"] != 0 or case["script"] not in spec["inputs"] or
            case["script"] != file_ref(Path(__file__).parent/"native/qualify_settings.tcl") or
            spec["environment"].get("AV_SETTINGS_TABLE") != str(table)):
        raise ContractError("Actual native effort getter probe did not complete")
    checked(case["script"])
    lines = table.read_text().splitlines()
    if not lines or lines[0] != "recipe\tgeneric\tmap\topt\tcpus" or lines[-1] != "END_NATIVE_SETTINGS":
        raise ContractError("Effort getter table is incomplete")
    rows = [line.split("\t") for line in lines[1:-1]]
    expected = [[r.code, r.generic, r.map, r.opt, "2"] for r in RECIPES]
    if rows != expected:
        raise ContractError("The complete requested recipe domain was not read back exactly")
    if "AUTO_VLSI_SETTINGS_COMPLETE" not in Path(receipt["stdout"]["path"]).read_text():
        raise ContractError("Actual native settings completion is absent")
    return [r.code for r in RECIPES]


def verify_source_fault(case, binding, original_manifest):
    if case not in SOURCE_MUTATIONS:
        return
    golden = {r["path"]: Path(r["path"]).read_bytes() for r in binding["golden_sources"]}
    logical = {r["path"]: Path(next(p for p in golden if p.endswith('/'+r["path"]))).read_bytes() for r in original_manifest["files"]}
    changed = mutate_sources(logical, case)
    observed = {r["path"]: Path(r["path"]).read_bytes() for r in binding["revised_sources"]}
    if len(observed) != len(changed) or any(not any(p.endswith('/'+name) and raw == value for p, raw in observed.items()) for name, value in changed.items()):
        raise ContractError("Native negative fixture is not the exact fixed original-source mutation")


class ReadOnlyQualification:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.db = sqlite3.connect((self.root/"campaign.sqlite3").as_uri()+"?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row
        metadata = self.metadata()
        if metadata["context_kind"] != "QUALIFICATION" or not metadata["sealed"]:
            raise ContractError("Integrated entry evidence must be a separately sealed qualification context")
        self.clock = BoundedExecutionClock(metadata["clock"])
    def metadata(self):
        return {r["key"]: json.loads(r["value"]) for r in self.db.execute("SELECT * FROM metadata")}


def verify_qualification(request_path, out):
    """Reparse actual native cases and the integrated accepted trial."""
    request_path, out = Path(request_path).resolve(), Path(out).resolve()
    request = read_json(request_path)
    if request["schema_version"] != "auto_vlsi.entry_request.v1":
        raise ContractError("Unknown native entry evidence contract")
    required = {'implementation_files','resolved_protocol','native_guard','native_settings','native_proofs','target_c0_matrix',
                'software_tests','integration_root','integrated_trial_id','qualification_started_utc','qualification_deadline_utc'}
    if not required <= request.keys():
        raise ContractError('Native entry requires actual closed qualification artifacts, not an edited ready marker')
    out.mkdir(parents=True, exist_ok=False)
    unique_refs(request["implementation_files"])
    protocol = read_json(checked(request["resolved_protocol"]))
    platform_refs(protocol["platform"])
    catalog = read_json(checked(protocol["catalog"]["manifest"]))
    if (catalog["sha256"] != protocol["catalog"]["sha256"] or len([e for e in catalog["entries"] if e["direction"] == "forward"]) != 6 or
            len([e for e in catalog["entries"] if e["direction"] == "inverse"]) != 3):
        raise ContractError("The complete statically selected catalog is not frozen")
    guard_spec, guard_receipt = verify_terminal_stage(request['native_guard'])
    guard = json.loads(Path(guard_receipt['stdout']['path']).read_text())
    if (guard_receipt['state']!='SUCCEEDED' or guard_receipt['exit_code']!=0 or
            guard_spec['argv'][1:3]!=['-m','auto_vlsi.tools.native_guard_fixture'] or
            file_ref(Path(__file__).parent/'tools/native_guard_fixture.py') not in guard_spec['inputs'] or
            guard['before']!=protocol['resource_profile']['lane_masks'][0] or guard['after']!=guard['before'] or guard['widened'] or guard['escaped']):
        raise ContractError('Actual-host affinity/session/descendant guard did not qualify')
    if verify_settings(request["native_settings"]) != protocol["qualified_recipes"] or protocol["recipes"] != [asdict(r) for r in RECIPES]:
        raise ContractError("Frozen recipe domain differs from actual native support")
    proof_cases = {c["case_id"]: c for c in request["native_proofs"]}
    if set(proof_cases) != POSITIVE_CASES|NEGATIVE_CASES or len(proof_cases)!=len(request['native_proofs']):
        raise ContractError("Required native positive/negative cases are missing or duplicated")
    verdicts, observed = {}, {}
    qualified_original = ElaboratedDesign(protocol['original_source_root'],DesignSpec(**protocol['design_spec'])).inventory()
    for name, case in proof_cases.items():
        binding = read_json(checked(case["binding"]))
        spec, receipt = verify_terminal_stage(case["receipt"])
        if spec["argv"] != binding["argv"]:
            raise ContractError("Native proof did not run its declared invocation")
        p = binding["profile"]
        from .qualification_replay import verify_case_binding
        replay = verify_case_binding(case['binding']['path'],case=name,original_inventory=qualified_original,protocol=protocol)
        write_json(out/(name+'_command_rederivation.json'),replay)
        if (p["x_handling"] != protocol["proof_profile"]["x_handling"] or p["flatten_model"] != protocol["proof_profile"]["flatten_model"] or
                p["tool"] != protocol["proof_profile"]["tool"] or p["assumptions"] or binding["contract"] != protocol["equivalence_contract"]):
            raise ContractError("Native qualification used a different proof scope/model")
        if name in SOURCE_MUTATIONS:
            verify_source_fault(name, binding, protocol["original_sources"])
        result = consume_native_proof(case["binding"]["path"], receipt, receipt["stdout"]["path"], campaign_id=binding["campaign_id"])
        if name in POSITIVE_CASES and result["status"] != "PASS_PROVEN":
            raise ContractError("Required full native proof did not close: "+name+" "+str(result["reasons"]))
        if name in NEGATIVE_CASES and (result["status"] in ("PASS_PROVEN", "PASS_IDENTITY", "TIMEOUT") or receipt["state"] == "TIMEOUT"):
            raise ContractError("Required native fault was accepted or did not finish: "+name)
        if name in ("wrong_leaf_bit", "swapped_byte", "c2_corrupt") and result["status"] != "NEQ":
            raise ContractError("A functional counterexample must be complete: "+name)
        if "license" in Path(receipt["stdout"]["path"]).read_text().lower() and any("license" in d.lower() for d in receipt["diagnostics"]):
            raise ContractError("A native infrastructure/license failure is not a negative proof fixture")
        write_json(out/(name+".json"), result)
        verdicts[name] = result["status"]
        observed.setdefault(spec["kind"], []).append(receipt)
    matrix = read_json(checked(request["target_c0_matrix"]))
    matrix_root = Path(request["target_c0_matrix"]["path"]).parent
    original_spec = DesignSpec(**protocol["design_spec"])
    original = ElaboratedDesign(matrix_root/"original", original_spec).inventory()
    if len(matrix["records"]) != 18 or len({r['candidate'] for r in matrix['records']})!=18:
        raise ContractError("Incomplete actual-target C0 matrix")
    for row in matrix["records"]:
        candidate_root = matrix_root/row["candidate"]
        candidate = read_json(candidate_root/"candidate.json")
        consume_target_c0(row["receipt"], campaign_id="LOCAL_TARGET_INTEGRATION_QUALIFICATION", original_root=matrix_root/"original",
            original_spec=original_spec, original_inventory=original, candidate_root=candidate_root, candidate=candidate,
            catalog=catalog, compiler=Icarus(**protocol["icarus"]), started_utc=request["qualification_started_utc"], deadline_utc=request["qualification_deadline_utc"])
    suite = ET.parse(checked(request["software_tests"]["xml"])).getroot().find("testsuite")
    if suite is None or int(suite.attrib["tests"]) < 60 or any(int(suite.attrib[k]) for k in ("failures", "errors", "skipped")):
        raise ContractError("Required meaningful software/fault test evidence is incomplete")
    tests_receipt = read_json(checked(request["software_tests"]["execution"]))
    for ref in tests_receipt['inputs']:
        check_ref(Path(__file__).parents[1], ref)
    test_root = Path(request['software_tests']['execution']['path']).parent
    check_ref(test_root, tests_receipt['stdout'])
    if (tests_receipt["schema_version"] != "auto_vlsi.software_qualification.v1" or tests_receipt["exit_code"] != 0 or
            file_ref(check_ref(test_root,tests_receipt['xml'])) != request["software_tests"]["xml"] or not tests_receipt["argv"][1:4] == ["-m", "pytest", "auto_vlsi_tests"]):
        raise ContractError("The actual software/fault test command did not complete")
    integrated = ReadOnlyQualification(request["integration_root"])
    try:
        store_protocol = file_ref(integrated.root/"protocol.json", logical_path="protocol.json")
        store_context = file_ref(integrated.root/"context.json", logical_path="context.json")
        consumer = EvidenceConsumer(integrated, store_protocol, store_context, TechnologyStore(protocol["technology_store_path"]))
        row = integrated.db.execute("SELECT * FROM trials WHERE trial_id=?", (request["integrated_trial_id"],)).fetchone()
        trial_request = json.loads(row["specification"])
        if (trial_request["forward_id"], trial_request["inverse_id"]) != ("forward:canright", "inverse:original"):
            raise ContractError("Integrated positive qualification did not exercise the intended nonidentity RTL")
        accepted = consumer.committer.reconcile(request["integrated_trial_id"])
        if accepted["disposition"] not in ("ELIGIBLE", "VERIFIED_INFEASIBLE"):
            raise ContractError("Integrated independent acceptance did not produce a verified trial")
        record = deepcopy(read_json(check_ref(integrated.root, accepted["validation"]))["record"])
        consumer.consumption = out/"independent_integration_recheck"
        consumer.consumption.mkdir()
        consumer.paths, consumer.stage_receipts = set(), {}
        consumer._validate(trial_request, record)
        for stage_id, receipt in consumer.stage_receipts.items():
            observed.setdefault(receipt["kind"], []).append(receipt)
        write_json(out/"integrated_trial_recheck.json", record)
    finally:
        integrated.db.close()
    profile = protocol["resource_profile"]
    for kind in ("C0", "C1", "GENUS", "C2"):
        p, samples = profile["stage_profiles"][kind], observed.get(kind, [])
        if not samples or p["cap_s"] < max(r["service_wall_s"] for r in samples)*1.5+10 or p["memory_bound_bytes"] < max(r["memory_peak_sampled_rss_sum_bytes"] for r in samples)*1.5+128*1024**2:
            raise ContractError("Declared conservative stage profile lacks actual qualification margin: "+kind)
    receipt = {"schema_version": "auto_vlsi.entry_receipt.v1", "request": file_ref(request_path),
        "resolved_protocol": request["resolved_protocol"], "implementation_files": request["implementation_files"],
        "checker_sha256": sha256(__file__), "verdicts": verdicts, "catalog_sha256": catalog["sha256"],
        "qualified_recipes": protocol["qualified_recipes"], "software_tests": int(suite.attrib["tests"]),
        "resource_profile_sha256": identity("auto_vlsi.resource_profile.v1", profile), "observed_utc": time.time(),
        "status": "QUALIFIED", "scope": "complete flat proof and serial runtime; no hierarchical or multi-lane authority"}
    write_json(out/"entry_receipt.json", receipt)
    return receipt


def verify_entry_receipt(reference, authority=None):
    receipt = read_json(checked(reference))
    if receipt["schema_version"] != "auto_vlsi.entry_receipt.v1" or receipt["status"] != "QUALIFIED" or receipt["checker_sha256"] != sha256(__file__):
        raise ContractError("Entry evidence is not the current independently qualified implementation")
    unique_refs(receipt["implementation_files"])
    checked(receipt["request"])
    if authority and (receipt["implementation_files"] != authority["implementation_files"] or receipt["resource_profile_sha256"] != authority["resource_profile_sha256"]):
        raise ContractError("Native experiment differs from qualified code/resource authority")
    return receipt


def verify_frozen_protocol(protocol, *, context_kind, recheck=False):
    receipt = verify_entry_receipt(protocol["entry_receipt"])
    base = read_json(checked(receipt["resolved_protocol"]))
    expected = dict(base, entry_receipt=protocol["entry_receipt"], configuration_state="FROZEN_QUALIFIED")
    if protocol != expected or context_kind not in ("MAIN", "CONFIRMATION"):
        raise ContractError("Frozen protocol differs from the independently qualified resolved configuration")
    if protocol["resource_profile"]["unknown_license_policy"] != "qualified_single_no_wait_attempt":
        raise ContractError("Formal native execution lacks its qualified single-checkout fallback")
    if recheck:
        location = Path(protocol["entry_recheck_root"])/("entry_%s_%d" % (time.time_ns(), os.getpid()))
        verify_qualification(receipt["request"]["path"], location)
    return receipt


def freeze(config_path, qualification_request, out):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    receipt = verify_qualification(qualification_request, out/"qualification_recheck")
    if receipt["resolved_protocol"] != file_ref(config_path):
        raise ContractError("Qualification bound a different resolved configuration")
    protocol = read_json(config_path)
    protocol.update(configuration_state="FROZEN_QUALIFIED", entry_receipt=file_ref(out/"qualification_recheck/entry_receipt.json"))
    verify_frozen_protocol(protocol, context_kind="MAIN")
    write_json(out/"protocol.json", protocol)
    return protocol
