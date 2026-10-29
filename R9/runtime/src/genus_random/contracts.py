"""Resolve and freeze this experiment's small, evidence-backed contract.

inspect_contract(root) -> current task/source/runtime bindings and discrepancies.
resolve_contract(root, qualification, selected_period_s, functional_receipt,
                 proof_scope=None) -> resolved project_contract dictionary.
validate_output_load_policy(root, measurement, nominal_load_F,
                            path_mappings=None) -> actual native numeric policy.
freeze(root, qualification, calibration, references, legal_configs,
       functional_receipt, caps) -> {experiment, search_plan, baseline}.
check_frozen(root) -> the same three dictionaries, or ContractError on drift.

The files are ROOT/experiment.lock.json, ROOT/search_plan.lock.json and
ROOT/baseline_receipt.json. experiment_hash = digest(experiment['inputs']);
search_plan_hash and baseline_hash hash their whole file except their own hash.
Only the baseline contains measured PPA, reference receipts and run timestamps.
No process, connection, budget session or EDA job is started by this module.

qualification supplies library_paths, lef_paths, path_mappings (prefix dict),
unit_manifest, capabilities.probes, smokes.{combinational,sequential,gcd},
checker_controls.{positive,negative}, dont_use_policy, effective_settings.
Each probe has attribute/requested/actual/stage/execution and evidence path+sha.
Trials have run_id,measurement,preservation,synthesis_execution,proof_execution,
elapsed_seconds. The native reports and proof log are independently reparsed.
calibration has selected_period_s and attempts; references has exactly 3 trials.
caps is the exact budget.resolved_stage_caps result. Optional resolved_contract
is accepted only if it is identical to the resolver's fixed-field semantics.
"""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, InvalidOperation
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics

from .budget import resolved_stage_caps
from .functional import verify_receipt as verify_functional_receipt
from .ledger import FileLock, PROTOCOL, atomic_json, canonical_json, digest
from .metrics import (assess_ppa, native_policy_facts, parse_discovery, parse_native_run,
                      representable_load, validate_unit_manifest, _native_table)
from .preservation import POLICY, parse_receipt as parse_preservation_receipt
from .proposal import ProposalPlan
from .technology import resolve_tutorial_profile


class ContractError(ValueError):
    pass


LOCKS = ("experiment.lock.json", "search_plan.lock.json", "baseline_receipt.json")
EFFORTS = ("syn_generic_effort", "syn_map_effort", "syn_opt_effort")
MEDIUM = {key: "medium" for key in EFFORTS}
HIGH = {key: "high" for key in EFFORTS}
REQUIRED = (
    "technology.resolved_profile", "technology.actual_library_headers_and_hashes",
    "technology.actual_loaded_library_objects", "technology.actual_voltage_V",
    "technology.actual_temperature_C", "technology.actual_interconnect_mode",
    "technology.actual_wire_estimation_settings", "technology.actual_dont_use_policy",
    "technology.unit_manifest", "tools.actual_genus_executable_and_build",
    "tools.actual_equivalence_tool", "tools.actual_rtl_simulator",
    "tools.actual_python_and_crypto_provider", "tools.actual_host_and_environment_fingerprint",
    "tools.actual_fixed_cores", "clock_calibration.resolved_period_s",
    "constraints.output_load.reference_capacitance_F",
    "constraints.output_load.resolved_load_per_output_F", "constraints.output_load.nominal_output_load_F",
    "constraints.output_load.effective_output_load_F", "constraints.output_load.numerical_representation",
    "constraints.output_load.quantization_provenance", "constraints.resolved_constraint_file_hashes",
    "constraints.resolved_path_coverage_and_exceptions", "verification.resolved_rtl_receipt",
    "verification.resolved_proof_scope_and_assumptions",
    "fixed_transformations.auto_ungroup_and_other_effective_settings",
)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _number(value, name, *, positive=False):
    if isinstance(value, bool):
        raise ContractError("Invalid numeric " + name)
    try:
        result = float(value)
    except (ValueError, TypeError) as error:
        raise ContractError("Missing numeric " + name) from error
    if not math.isfinite(result) or (positive and result <= 0):
        raise ContractError("Invalid numeric " + name)
    return result


def _load(value, root=None, mappings=None):
    if isinstance(value, dict) and "path" not in value:
        return deepcopy(value)
    if isinstance(value, dict):
        return json.loads(_ref(value, root, mappings).read_text(encoding="utf-8"))
    return json.loads(_path(value, root, mappings).read_text(encoding="utf-8"))


def _path(value, root=None, mappings=None):
    value = str(value).replace("\\", "/")
    for old, new in sorted((mappings or {}).items(), key=lambda pair: -len(pair[0])):
        old = str(old).replace("\\", "/").rstrip("/")
        if value == old or value.startswith(old + "/"):
            return Path(new) / value[len(old):].lstrip("/")
    result = Path(value)
    return result if result.is_absolute() or root is None else Path(root) / result


def _bound(path, root=None):
    path = Path(path).resolve()
    label = str(path)
    if root is not None:
        try:
            label = path.relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            pass
    return {"path": label, "sha256": _sha(path)}


def _ref(value, root=None, mappings=None):
    if not isinstance(value, dict) or not {"path", "sha256"} <= set(value):
        raise ContractError("Exact evidence path and sha256 are required")
    path = _path(value["path"], root, mappings)
    if not path.is_file() or _sha(path) != value["sha256"]:
        raise ContractError("Evidence bytes changed/missing: " + str(path))
    return path


def _get(value, name):
    for key in name.split("."):
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return value


def _set(value, name, replacement):
    parts = name.split(".")
    for key in parts[:-1]:
        value = value[key]
    value[parts[-1]] = replacement


def _paths(value):
    """Flatten actual Tcl path words; the fixed project does not use spaces."""
    import re
    words = re.findall(r"\{([^{}]*)\}|([^\s{}]+)", value)
    return [a or b for a, b in words]


def inspect_contract(root):
    root = Path(root).resolve()
    draft = _load(root / "config/project_contract.json")
    locked = _load(root / "sources/SOURCE_LOCK.json")
    required = set(draft["design"]["rtl_paths"] + draft["technology"]["default_paths"] + [draft["design"]["smoke_design"]["path"]])
    sources, errors = [], []
    by_name = {item["local_path"]: item for item in locked["files"]}
    for name in sorted(required):
        file, source = root / name, by_name.get(name)
        if source is None or not file.is_file():
            errors.append("Missing required source-lock input: " + name)
            continue
        data = file.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if (source.get("sha256") not in (None, actual) or source.get("git_blob") != blob
                or source.get("size_bytes") != len(data)):
            errors.append("Original source identity differs: " + name)
        sources.append({"path": name, "sha256": actual, "git_blob": blob, "bytes": len(data),
                        "repository": source["repository"], "commit": source["commit"]})
    names = ["CODEX_TASK.md", "sources/SOURCE_LOCK.json", "config/project_contract.json",
             "config/search_space.json", "config/budget_policy.json", "config/reporting_runtime.json", "docs/ACCEPTANCE.md",
             "docs/CONSTRAINTS_AND_METRICS.md", "docs/VERIFICATION.md"]
    for directory, suffixes in (("src/genus_random", {".py"}), ("flow", {".tcl", ".do"}),
                                ("verification", {".py", ".sv"}), ("tools", {".py"})):
        base = root / directory
        names.extend(path.relative_to(root).as_posix() for path in base.rglob("*")
                     if path.is_file() and path.suffix in suffixes and "__pycache__" not in path.parts)
    fixed = []
    for name in sorted(set(names)):
        file = root / name
        if not file.is_file():
            errors.append("Missing task/runtime input: " + name)
        else:
            fixed.append(_bound(file, root))
    current = {"sources": sources, "task_and_implementation": fixed,
               "ordered_rtl_paths": draft["design"]["rtl_paths"],
               "technology_paths": draft["technology"]["default_paths"]}
    return {"schema": "sha256_contract_inspection_v1", "protocol": PROTOCOL,
            "status": "valid" if not errors else "unresolved", "inputs": current,
            "current_binding_hash": digest(current), "discrepancies": errors}


def _execution(execution, name, *, positive=True):
    if not isinstance(execution, dict):
        raise ContractError("Missing actual execution: " + name)
    if execution.get("remaining_owned") != [] or execution.get("terminal") is False:
        raise ContractError("Nonterminal process ownership: " + name)
    if not (execution.get("accepted_before_deadline") is True or execution.get("committed_before_deadline") is True):
        raise ContractError("Late native evidence: " + name)
    if positive and (execution.get("execution_status") != "completed" or execution.get("exit_code") != 0):
        raise ContractError("Native process did not complete: " + name)
    return _number(execution.get("elapsed_seconds", execution.get("elapsed_s")), name + " elapsed", positive=True)


def _selected_paths(root, qualification):
    if qualification.get("selected_profile_paths") is not None:
        selected = [_ref(ref, root, qualification.get("path_mappings"))
                    for ref in qualification["selected_profile_paths"]]
        if len(selected) != 10 or len({str(p.resolve()) for p in selected}) != 10:
            raise ContractError("Exact five Liberty/four LEF/one QRC selected profile required")
        if sum(p.suffix == '.lib' for p in selected) != 5 or sum(p.suffix == '.lef' for p in selected) != 4:
            raise ContractError("Selected physical profile roles differ")
        return selected
    draft = _load(Path(root) / "config/project_contract.json")
    selected = [Path(root) / p for p in draft["technology"]["default_paths"]]
    mappings = qualification.get("path_mappings", {})
    for key, suffix in (("library_paths", ".lib"), ("lef_paths", ".lef")):
        expected = [p for p in selected if p.suffix == suffix]
        actual = [_path(p, root, mappings) for p in qualification[key]]
        if len(actual) != len(expected) or [_sha(p) for p in actual] != [_sha(p) for p in expected]:
            raise ContractError("Selected profile/order differs: " + key)
    return selected


def _functional(root, receipt, mappings):
    workflow = _load(receipt, root, mappings)
    if (workflow.get("schema") != "sha256_public_functional_workflow_v1" or workflow.get("status") != "passed"
            or workflow.get("evidence_status") != "valid" or workflow.get("committed_before_deadline") is not True):
        raise ContractError("Native RTL functional workflow is unresolved/late")
    prepared = _ref(workflow["prepared"], root, mappings)
    _ref(workflow["built_prepared"], root, mappings)
    positive = verify_functional_receipt(_ref(workflow["positive"], root, mappings), path_mappings=mappings)
    negative = verify_functional_receipt(_ref(workflow["negative"], root, mappings), path_mappings=mappings)
    if positive.get("functional_status") != "pass" or negative.get("status") != "negative_control_detected":
        raise ContractError("Independent positive and corrupted-answer negative evidence is required")
    if positive["prepared_inputs"] != negative["prepared_inputs"]:
        raise ContractError("Functional positive/negative use different prepared inputs")
    draft = _load(Path(root) / "config/project_contract.json")
    rtl = positive["prepared_inputs"]["rtl"]
    if set(rtl) != set(draft["design"]["rtl_paths"]) or any(rtl[name]["sha256"] != _sha(Path(root) / name) for name in rtl):
        raise ContractError("Functional suite did not exercise the exact original SHA RTL")
    manifest = _load(positive["prepared_inputs"]["manifest"], root, mappings)
    return {"workflow": workflow, "positive": positive, "negative": negative,
            "manifest": manifest, "prepared": _bound(prepared, root)}


def _proof_command(root, binding, execution, mappings):
    """Separate the supervised Python process from its recorded LEC child."""
    if "output_dir" not in execution:
        if execution.get("argv") != binding["argv"] or execution.get("native_state"):
            raise ContractError("Proof has no bound operation directory")
        return deepcopy(execution), None
    directory = _path(execution["output_dir"], root, mappings)
    state = execution.get("native_state", {})
    worker_run = ((directory / "actual_command.json").is_file()
                  or any(str(arg).endswith("/worker.py") for arg in state.get("argv", [])))
    if not worker_run:
        if execution.get("argv") != binding["argv"]:
            raise ContractError("Direct native proof argv differs from bound proof")
        return deepcopy(execution), None
    from datetime import datetime
    from .engine import WORKER
    from .remote import NATIVE_PYTHON
    request = _load(directory / "request.json")
    raw_state = _load(directory / "state.json")
    job = _load(directory / "job.json")
    command = _load(directory / "actual_command.json")
    environment = _load(directory / "native_environment.json")
    before = _load(directory / "input_before.json")
    after = _load(directory / "input_after.json")
    native_dir = execution["native_output_dir"]
    supervisor = [NATIVE_PYTHON, native_dir + "/worker.py", native_dir]
    if (_path(native_dir, root, mappings).resolve() != directory.resolve()
            or request.get("argv") != [NATIVE_PYTHON, "{run_dir}/worker.py", "{run_dir}"]
            or state.get("argv") != supervisor or execution.get("argv") not in (supervisor, binding["argv"])
            or command.get("argv") != binding["argv"]):
        raise ContractError("Recorded supervisor/actual LEC command does not match bound proof")
    if (request.get("protocol") != PROTOCOL or request.get("synthesis_launch") is not False
            or request.get("operation_id") != state.get("operation_id") or state.get("operation_id") != execution.get("operation_id")
            or request.get("client_spec_hash") != execution.get("client_spec_hash")
            or request.get("deadline_utc") != execution.get("operation_deadline")
            # The retained direct replay uses an empty override; this proof
            # worker takes every actual input from job.json/argv. Only the
            # ordinary redundant SHA_ROOT override or no override is allowed.
            or request.get("environment") not in ({}, {"SHA_ROOT": native_dir.rsplit("/operations/", 1)[0]})):
        raise ContractError("Native proof request identity/deadline/environment changed")
    if ({key: value for key, value in state.items() if key not in {"manager_alive_now", "native_leader_alive_now", "owned_alive_now"}} != raw_state
            or state.get("manager_alive_now") is not False or state.get("native_leader_alive_now") is not False
            or state.get("owned_alive_now") != [] or state.get("remaining_owned_after_termination") != []
            or state.get("returncode") != execution.get("exit_code")):
        raise ContractError("Supervised proof native state/ownership differs from actual receipt")
    submitted = request["input_text_files"]
    if (set(submitted) != {"worker.py", "job.json", "preservation.py", "flow/prove_template.do"}
            or submitted["worker.py"] != WORKER
            or (directory / "worker.py").read_text() != WORKER
            or json.loads(submitted["job.json"]) != job):
        raise ContractError("Actual proof worker/job is not the bound production worker")
    for name in ("preservation.py", "flow/prove_template.do"):
        if submitted[name] != (directory / name).read_text():
            raise ContractError("Actual proof submitted parser/template bytes changed")
    if (job.get("kind") != "proof" or job.get("top") != binding["top"] or job.get("role") != binding["role"]
            or before != after or before != [dict(ref, actual_sha256=ref["sha256"]) for ref in job["input_bindings"]]):
        raise ContractError("Native proof job/before-after frozen inputs disagree")
    expected = [*binding["golden_sources"], *binding["libraries"], binding["netlist"]]
    tools = job.get("tool_bindings", [])
    if tools:
        if (not isinstance(tools, list) or len(tools) != 3
                or len({ref.get('path') for ref in tools}) != 3
                or not any(ref.get('path') == binding['argv'][0] for ref in tools)):
            raise ContractError("Exact actual Genus/LEC/Python tool bindings required")
        for ref in tools:
            _ref(ref, root, mappings)
        expected += tools
    actual_inputs = job["input_bindings"]
    if (len(actual_inputs) != len(expected) or any(
            _path(a["path"], root, mappings).resolve() != _ref(b, root, mappings).resolve() or a["sha256"] != b["sha256"]
            for a, b in zip(actual_inputs, expected))):
        raise ContractError("Native proof before-after inventory omits/substitutes a bound input")
    for key, expected_paths in (("golden_sources", [r["path"] for r in binding["golden_sources"]]),
                                ("libraries", [r["path"] for r in binding["libraries"]]), ("netlist", [binding["netlist"]["path"]])):
        paths = job[key] if isinstance(job[key], list) else [job[key]]
        if [_path(p, root, mappings).resolve() for p in paths] != [_path(p, root, mappings).resolve() for p in expected_paths]:
            raise ContractError("Proof worker did not use the exact bound " + key)
    if (environment.get("host") != execution.get("actual_host") or environment.get("user") != execution.get("actual_user")
            or environment.get("cpu_ids") != execution.get("allocated_cpu_ids") or environment.get("python") != NATIVE_PYTHON
            or not environment.get("startup_fingerprints") or not environment.get("relevant_environment")):
        raise ContractError("Proof startup/environment/CPU binding is incomplete or foreign")
    start = datetime.fromisoformat(state["started_utc"].replace("Z", "+00:00")).timestamp()
    end = datetime.fromisoformat(state["ended_utc"].replace("Z", "+00:00")).timestamp()
    if not start <= _number(command["started_utc"], "actual LEC child start") <= end:
        raise ContractError("Actual LEC command timestamp is outside supervised execution")
    child = deepcopy(execution)
    child["argv"] = command["argv"]
    supervisor_execution = deepcopy(execution)
    supervisor_execution["argv"] = supervisor
    provenance = {"supervisor_execution": supervisor_execution, "evidence": [_bound(directory / name, root) for name in
        ("request.json", "state.json", "worker.py", "job.json", "actual_command.json", "input_before.json", "input_after.json", "native_environment.json")]}
    return child, provenance


def _proof(root, receipt, execution, mappings):
    old = _load(receipt, root, mappings)
    execution = execution or old.get("execution")
    binding = old.get("binding")
    if not isinstance(binding, dict):
        raise ContractError("Missing actual preservation binding")
    template = Path(root) / ("flow/prove_sha_state_mapping.do" if binding.get("top") == "sha256" else "flow/prove_template.do")
    if (binding.get("policy") != POLICY
            or binding.get("template", {}).get("sha256") != _sha(template)
            or binding.get("implementation", {}).get("sha256") != _sha(Path(root) / "src/genus_random/preservation.py")):
        raise ContractError("Proof uses a foreign template/parser/policy")
    assumptions = binding.get("semantics", {})
    for key, wanted in (("input_constraints", []), ("reset_case_analysis", False),
                        ("seq_constant_x_to", False), ("undriven_to_zero", False),
                        ("functional_blackboxes", False), ("hierarchical_cuts", False)):
        if assumptions.get(key) != wanted:
            raise ContractError("Unsupported weakening of proof assumptions: " + key)
    # Bind the actual executed script to the unmodified public template rather
    # than treating a self-reported dofile hash as proof of the generation rule.
    from .preservation import _quote
    dofile = _ref(binding["dofile"], root, mappings)
    original_out = str(binding["dofile"]["path"]).replace("\\", "/").rsplit("/", 1)[0]
    expected_script = template.read_text()
    substitutions = {"@NATIVE_LOG@": _quote(original_out + "/conformal.log"), "@TOP@": _quote(binding["top"]),
        "@READ_LIBRARIES@": "read_library " + " ".join(_quote(ref["path"]) for ref in binding["libraries"]) + " -liberty -both",
        "@READ_GOLDEN@": "read_design " + " ".join(_quote(ref["path"]) for ref in binding["golden_sources"]) + " -sv09 -noelaborate -Golden",
        "@READ_REVISED@": "read_design " + _quote(binding["netlist"]["path"]) + " -verilog95 -noelaborate -Revised",
        "@GOLDEN_EXPORT@": _quote(binding["generated_evidence"]["golden_export"]),
        "@REVISED_EXPORT@": _quote(binding["generated_evidence"]["revised_export"])}
    for key, value in substitutions.items():
        expected_script = expected_script.replace(key, value)
    if dofile.read_text() != expected_script:
        raise ContractError("Actual proof dofile differs from exact qualified flat template")
    # A source-bound native failed point remains a scientific failure even
    # when the native engine exits nonzero; the parser decides that first.
    _execution(execution, "preservation checker", positive=False)
    proof_execution, provenance = _proof_command(root, binding, execution, mappings)
    log = _ref(old["log"], root, mappings)
    if binding.get("top") == "sha256":
        from .preservation_merge import parse_receipt as parse_sha_receipt
        actual = parse_sha_receipt(log, binding, proof_execution, path_mappings=mappings)
    else:
        actual = parse_preservation_receipt(log, binding, proof_execution, path_mappings=mappings)
    if actual.get("evidence_status") != "valid":
        raise ContractError("Native proof cannot be reproduced: " + str(actual.get("diagnostics")))
    actual.setdefault("execution", proof_execution)
    if provenance is not None:
        actual["execution_provenance"] = provenance
    return actual


def _trial(root, raw, qualification, *, top=None, period=None, required_feasible=True, proof=True):
    raw = _load(raw, root, qualification.get("path_mappings"))
    from .preservation_hold import effective_trial
    raw = effective_trial(root, raw, qualification)
    mappings = qualification.get("path_mappings", {})
    if not raw.get("run_id"):
        raise ContractError("A unique trial run_id is required")
    syn_s = _execution(raw.get("synthesis_execution"), raw["run_id"] + " synthesis")
    stored = _load(raw["measurement"], root, mappings)
    directory = _path(stored["native_evidence"]["directory"], root, mappings)
    scalars = stored["native_evidence"]["scalars"]
    ordered = _paths(scalars["ordered_sources"])
    loaded = ordered + _paths(scalars["loaded_libraries"]) + _paths(scalars["loaded_lefs"]) + _paths(scalars["loaded_qrc"])
    selected = _selected_paths(root, qualification)
    for key, suffix in (("loaded_libraries", ".lib"), ("loaded_lefs", ".lef"), ("loaded_qrc", None)):
        expected_views = [p for p in selected if p.suffix == suffix] if suffix else [p for p in selected if p.suffix not in (".lib", ".lef")]
        actual_views = [_path(p, root, mappings) for p in _paths(scalars[key])]
        if len(actual_views) != len(expected_views) or [_sha(p) for p in actual_views] != [_sha(p) for p in expected_views]:
            raise ContractError("Actual loaded profile differs: " + key)
    expected = {"top": top or stored["top"], "configuration": raw.get("configuration", stored["configuration"]),
                "period_s": period if period is not None else _number(scalars["clock_period"], "native clock") * 1e-12,
                "output_load_F": qualification["output_load_F"],
                "ordered_sources": ordered, "input_bindings": [dict(_bound(_path(p, root, mappings)), path=p) for p in loaded]}
    if top == "sha256":
        draft = _load(root / "config/project_contract.json")
        locked_sources = [root / p for p in draft["design"]["rtl_paths"]]
        if [_sha(_path(p, root, mappings)) for p in ordered] != [_sha(p) for p in locked_sources]:
            raise ContractError("Trial Golden synthesis sources differ from exact ordered original SHA RTL")
    libraries = [str(_path(p, root, mappings)) for p in qualification["library_paths"]]
    lefs = [str(_path(p, root, mappings)) for p in qualification["lef_paths"]]
    measurement = parse_native_run(directory, expected_identity=expected, library_paths=libraries,
                                   lef_paths=lefs, path_mappings=mappings)
    assessment = assess_ppa(measurement)
    if required_feasible and assessment.get("ppa_feasible") is not True:
        raise ContractError("Trial is not fully PPA feasible: " + raw["run_id"])
    preservation, proof_s = None, 0.0
    if proof:
        proof_s = _execution(raw.get("proof_execution"), raw["run_id"] + " proof")
        preservation = _proof(root, raw["preservation"], raw["proof_execution"], mappings)
        binding = preservation["binding"]
        if (preservation.get("qualified") is not True or preservation.get("preservation_status") != "pass"
                or preservation["artifact_sha256"] != measurement["artifacts"]["netlist"]["sha256"]):
            raise ContractError("Trial exact artifact preservation did not pass: " + raw["run_id"])
        if binding["top"] != measurement["top"] or binding.get("role") == "negative_control":
            raise ContractError("Foreign/diagnostic proof cannot qualify this trial")
        if [ref["sha256"] for ref in binding["golden_sources"]] != [_sha(_path(p, root, mappings)) for p in ordered]:
            raise ContractError("Proof Golden source order differs from measured synthesis")
        if [ref["sha256"] for ref in binding["libraries"]] != [_sha(p) for p in libraries]:
            raise ContractError("Proof libraries differ from measured profile")
    elapsed = _number(raw.get("elapsed_seconds"), "complete trial elapsed", positive=True)
    if elapsed + 1e-6 < syn_s + proof_s:
        raise ContractError("Complete trial cost omits native stage time")
    evidence_bindings = [_bound(p, root) for p in sorted(directory.iterdir())
                         if p.is_file() and p.suffix in {".tsv", ".rpt", ".txt", ".v", ".sdc"}]
    for stage in ("synthesis_execution", "proof_execution"):
        if raw.get(stage):
            env = _path(raw[stage]["output_dir"], root, mappings) / "native_environment.json"
            if env.is_file():
                evidence_bindings.append(_bound(env, root))
    return {"run_id": raw["run_id"], "measurement": measurement, "preservation": preservation,
            "synthesis_execution": raw["synthesis_execution"], "proof_execution": raw.get("proof_execution"),
            "elapsed_seconds": elapsed, "synthesis_s": syn_s, "proof_s": proof_s,
            "assessment": assessment, "raw_evidence_bindings": evidence_bindings,
            "proof_supplement": raw.get("proof_supplement")}


def _evidence_policy(root, value, mappings, name):
    if not isinstance(value, dict) or not value.get("evidence"):
        raise ContractError(name + " needs actual evidence and effective values")
    refs = value["evidence"] if isinstance(value["evidence"], list) else [value["evidence"]]
    for ref in refs:
        _ref(ref, root, mappings)
    if not value.get("values"):
        raise ContractError(name + " effective values are unresolved")
    return deepcopy(value)


def validate_output_load_policy(root, measurement, nominal_load_F, *, path_mappings=None):
    """Qualify numerical representation from complete, independently read data.

    ``nominal_load_F`` is the unchanged 4*Cref command input. The effective
    value is a separate native observation, never a replacement input or a
    generic capacitance tolerance. This helper launches nothing and cannot
    qualify an incomplete measurement or a self-reported policy dictionary.
    """
    root = Path(root).resolve()
    try:
        if (measurement.get("schema") != "native_measurement_v1"
                or measurement.get("evidence_status") != "valid"
                or measurement.get("execution_status") != "completed"
                or measurement.get("identity_verified") is not True
                or measurement.get("settings_verified") is not True):
            raise ContractError("Complete native-qualified measurement is required for output load policy")
        directory = _path(measurement["native_evidence"]["directory"], root, path_mappings)
        completion = directory / "native_complete.txt"
        if completion.read_text().strip() != "SHA_NATIVE_MEASUREMENT_COMPLETE":
            raise ContractError("Output load policy native completion evidence is missing")
        rows = _native_table(directory / "scalars.tsv", ["key", "value"])
        scalars = {row["key"]: row["value"] for row in rows}
        if len(scalars) != len(rows) or scalars.get("execution") != "completed":
            raise ContractError("Output load policy native scalars are incomplete/duplicated")
        if scalars.get("change_cap_precision") != "true" or Decimal(scalars["capacitance_quantum_F"]) != Decimal("1e-18"):
            raise ContractError("Actual fine 0.001fF native capacitance precision is unqualified")
        nominal = Decimal(str(nominal_load_F))
        if not nominal.is_finite() or nominal <= 0 or Decimal(scalars["nominal_output_load_F"]) != nominal:
            raise ContractError("Native nominal output load differs from unchanged 4*Cref input")
        for key in ("execution", "change_cap_precision", "capacitance_quantum_F", "nominal_output_load_F"):
            if measurement["native_evidence"]["scalars"].get(key) != scalars[key]:
                raise ContractError("Stored output load scalars differ from actual raw readbacks")
        settings = _native_table(directory / "effective_settings.tsv", ["stage", "scope", "attribute", "status", "value"])
        for stage in ("syn_generic", "syn_map", "syn_opt"):
            observed = [row for row in settings if row["stage"] == stage and row["scope"] == "root"
                        and row["attribute"] == "change_cap_precision"]
            if len(observed) != 1 or observed[0]["status"] != "0" or observed[0]["value"] not in {"true", "1"}:
                raise ContractError("Fine capacitance precision was not read back at every synthesis stage")
        ports = _native_table(directory / "ports.tsv", ["port", "direction", "category", "input_transition", "output_load"])
        if (not ports or len({row["port"] for row in ports}) != len(ports)
                or len(ports) != measurement["native_evidence"]["port_count"]):
            raise ContractError("Output load raw native port inventory is incomplete/duplicated")
        outputs = [row for row in ports if row["category"] == "output"]
        if not outputs or any(len(row["output_load"].split()) != 2 for row in outputs):
            raise ContractError("Every output requires both actual native load readbacks")
        representation = representable_load(nominal, [value for row in outputs for value in row["output_load"].split()])
        if measurement.get("output_load_representation") != representation:
            raise ContractError("Stored output load policy differs from independent exact raw reduction")
        evidence = {name: _bound(directory / name, root) for name in
                    ("scalars.tsv", "ports.tsv", "effective_settings.tsv", "native_complete.txt")}
        return {"schema": "native_output_load_policy_v1", "status": "qualified", "native_qualified": True,
                **representation, "provenance": {"tool_build": measurement["tool_build"],
                    "precision_readback": "true at syn_generic, syn_map and syn_opt; quantum exactly 1e-18 F",
                    "validation": "metrics.representable_load; exact Decimal nearest grid, every output rise/fall; no relative tolerance",
                    "output_readbacks": [{"port": row["port"], "raw_fF": row["output_load"].split()} for row in outputs],
                    "evidence": evidence}}
    except (KeyError, TypeError, OSError, ValueError, InvalidOperation) as error:
        if isinstance(error, ContractError):
            raise
        raise ContractError("Unqualified native output load representation: " + str(error)) from error


def _load_policy_core(policy):
    return {key: deepcopy(value) for key, value in policy.items() if key != "provenance"}


def resolve_contract(root, qualification, selected_period_s, functional_receipt, proof_scope=None):
    root = Path(root).resolve()
    draft = _load(root / "config/project_contract.json")
    qualification = deepcopy(qualification)
    mappings = qualification.get("path_mappings", {})
    _selected_paths(root, qualification)
    profile = resolve_tutorial_profile(root)
    if qualification.get("technology_profile") is not None and qualification["technology_profile"] != profile:
        raise ContractError("Supplied technology profile differs from actual selected file headers")
    cap = profile["reference_capacitance"]
    qualification["output_load_F"] = cap["resolved_load_per_output_F"]
    functional = _functional(root, functional_receipt, mappings)
    gcd = _trial(root, qualification["smokes"]["gcd"], qualification, top="gcd")
    measurement = gcd["measurement"]
    scalars = measurement["native_evidence"]["scalars"]
    load_policy = validate_output_load_policy(root, measurement, cap["resolved_load_per_output_F"], path_mappings=mappings)
    if qualification.get("output_load_policy") is not None and qualification["output_load_policy"] != load_policy:
        raise ContractError("Supplied output load policy differs from actual qualified native data")
    positive = _proof(root, qualification["checker_controls"]["positive"], None, mappings)
    negative = _proof(root, qualification["checker_controls"]["negative"], None, mappings)
    if (positive.get("qualified") is not True or positive.get("role") not in ("positive_reference", "technology_discovery")
            or negative.get("role") != "negative_control" or negative.get("expected_negative_control") is not True
            or negative.get("status") != "mismatch" or not negative.get("failed_points")):
        raise ContractError("Qualified unchanged-positive and observable-mutation-negative checker controls required")
    if any(positive["binding"][key] != negative["binding"][key] for key in ("top", "golden_sources", "libraries", "tool", "semantics")):
        raise ContractError("Checker positive/negative do not share the same Golden/library/tool assumptions")
    if [r["sha256"] for r in positive["binding"]["libraries"]] != [_sha(_path(p, root, mappings)) for p in qualification["library_paths"]]:
        raise ContractError("Checker controls use a different technology profile")
    binding = positive["binding"]
    scope = {"policy": POLICY, "semantics": binding["semantics"], "tool": binding["tool"],
             "template": binding["template"], "implementation": binding["implementation"],
             "public_outputs": "all original public output bits including constant error", "sequential_state_required": True}
    if proof_scope is not None and proof_scope != scope:
        raise ContractError("Requested proof scope differs from actual qualified checker")
    context_source = qualification.get("native_context", root / "runs/admission/native_context.json")
    context = _load(context_source, root, mappings)
    for key in ("host", "user", "relevant_environment", "startup_fingerprints", "executables"):
        if not context.get(key):
            raise ContractError("Missing native environment fingerprint: " + key)
    cpu = gcd["synthesis_execution"].get("allocated_cpu_ids")
    if cpu is None:
        state = gcd["synthesis_execution"].get("native_state", {})
        cpu = state.get("allocated_cpu_ids")
    if not isinstance(cpu, list) or not 1 <= len(cpu) <= 8 or len(set(cpu)) != len(cpu):
        raise ContractError("Actual fixed CPU allocation is unresolved")
    effective = _evidence_policy(root, qualification.get("effective_settings"), mappings, "effective_settings")
    dont_use = _evidence_policy(root, qualification.get("dont_use_policy"), mappings, "dont_use_policy")
    policy_directory = Path(measurement["native_evidence"]["directory"])
    policy_facts = native_policy_facts(policy_directory, [_path(p, root, mappings) for p in qualification["library_paths"]])
    expected_dont_use = {key: policy_facts[key] for key in ("dont_use_cells", "scan_policy")}
    if "cells" in dont_use["values"]:
        expected_dont_use["cells"] = policy_facts["cells"]
    if effective["values"] != policy_facts["effective_settings"] or dont_use["values"] != expected_dont_use:
        raise ContractError("Supplied fixed policies differ from independent actual native getter reduction")
    for metadata, name in ((effective, "effective_settings.tsv"), (dont_use, "dont_use_readbacks.tsv")):
        references = metadata["evidence"] if isinstance(metadata["evidence"], list) else [metadata["evidence"]]
        if _sha(policy_directory / name) not in {ref["sha256"] for ref in references}:
            raise ContractError("Fixed policy evidence does not bind its actual native getter table")
    units = validate_unit_manifest(qualification["unit_manifest"])
    fixed = deepcopy(draft)
    fixed["state"] = "resolved_before_search"
    tech = fixed["technology"]
    tech.update(resolved_profile=profile, actual_library_headers_and_hashes=profile["libraries"],
                actual_loaded_library_objects=sorted(measurement["native_evidence"]["units"]),
                actual_voltage_V=profile["libraries"][0]["operating_conditions"]["voltage_V"],
                actual_temperature_C=profile["libraries"][0]["operating_conditions"]["temperature_C"],
                actual_interconnect_mode={"root": scalars["root_interconnect_mode"], "report_label": measurement["report_interconnect_label"]},
                actual_wire_estimation_settings={"root_wireload_mode": scalars["root_wireload_mode"], "loaded_qrc": scalars["loaded_qrc"]},
                actual_dont_use_policy=dont_use, unit_manifest=units)
    positive_inputs = functional["positive"]["prepared_inputs"]
    environment = {key: context[key] for key in ("host", "user", "relevant_environment", "startup_fingerprints")}
    syn_dir = _path(gcd["synthesis_execution"]["output_dir"], root, mappings)
    observed_environment = _load(syn_dir / "native_environment.json")
    for key in ("host", "user", "relevant_environment", "startup_fingerprints"):
        if not observed_environment.get(key):
            raise ContractError("Missing actual per-process environment: " + key)
    if observed_environment["host"] != context["host"] or observed_environment["user"] != context["user"]:
        raise ContractError("Native measured host/user differs from observed authority")
    environment = {key: observed_environment[key] for key in ("host", "user", "relevant_environment", "startup_fingerprints")}
    fixed["tools"].update(actual_genus_executable_and_build={"executable": context["executables"]["genus"]["path"], "build": measurement["tool_build"]},
                          actual_equivalence_tool=binding["tool"], actual_rtl_simulator=positive_inputs["simulator"],
                          actual_python_and_crypto_provider=functional["manifest"]["oracle"],
                          actual_host_and_environment_fingerprint=environment, actual_fixed_cores=len(cpu),
                          fixed_cpu_ids=cpu)
    fixed["fixed_transformations"]["auto_ungroup_and_other_effective_settings"] = effective
    fixed["clock_calibration"]["resolved_period_s"] = _number(selected_period_s, "selected period", positive=True)
    fixed["constraints"]["output_load"].update(reference_capacitance_F=cap["reference_capacitance_F"],
        # Existing Engine and metrics APIs use this as the nominal command
        # input; feeding effective back would silently change nominal 4*Cref.
        resolved_load_per_output_F=cap["resolved_load_per_output_F"],
        nominal_output_load_F=load_policy["nominal_output_load_F"],
        effective_output_load_F=load_policy["effective_output_load_F"],
        numerical_representation=_load_policy_core(load_policy),
        quantization_provenance=load_policy["provenance"])
    fixed["constraints"]["resolved_constraint_file_hashes"] = [_bound(root / "flow/synthesize.tcl", root)]
    fixed["constraints"]["resolved_path_coverage_and_exceptions"] = {
        "semantic_source": _bound(root / "flow/synthesize.tcl", root),
        "policy": {key: draft["constraints"][key] for key in ("reset_timing_exception", "reset_data_path_treatment", "clock_only_electrical_exclusion", "native_object_policy")},
        "coverage_required": "all functional endpoints; actual per-trial inventory is mandatory"}
    fixed["verification"].update(resolved_rtl_receipt=functional["workflow"], resolved_proof_scope_and_assumptions=scope)
    supplied = qualification.get("resolved_contract")
    if supplied is not None and supplied != fixed:
        raise ContractError("Supplied resolved_contract differs from evidence-based fixed resolution")
    _validate_resolved(fixed)
    return fixed


def _validate_resolved(contract):
    missing = [name for name in REQUIRED if _get(contract, name) is None
               or _get(contract, name) == "resolve_and_freeze_not_search_dimensions"]
    if missing:
        raise ContractError("Unresolved required fields: " + ", ".join(missing))
    if contract.get("protocol") != PROTOCOL or contract["design"]["top"] != "sha256":
        raise ContractError("Wrong experiment protocol/top")


def _domain(root, qualification, legal_configs):
    space = _load(Path(root) / "config/search_space.json")
    mappings = qualification.get("path_mappings", {})
    probes = qualification.get("capabilities", {}).get("probes", [])
    aliases = qualification.get("capabilities", {}).get("aliases", {})
    admitted = {key: set() for key in EFFORTS}
    evidence = []
    for probe in probes:
        attr = probe.get("attribute")
        if attr not in admitted:
            raise ContractError("Unknown capability attribute")
        stage = attr.removesuffix("_effort")
        if probe.get("stage") != stage:
            raise ContractError("Capability probe associated stage differs")
        _execution(probe.get("execution"), "setting probe")
        path = _ref(probe["evidence"], root, mappings)
        discovery = parse_discovery(path)
        rows = discovery["rows"]
        requested, actual = probe.get("requested"), probe.get("actual")
        declared = next(d["proposed_values"] for d in space["dimensions"] if d["attribute"] == attr)
        if requested not in declared or not actual:
            raise ContractError("Capability value outside predeclared proposed domain")
        if sum(row["kind"] == "attribute_help" and row["name"] == attr and row["status"] == "ok" for row in rows) != 1:
            raise ContractError("Installed attribute documentation is missing")
        explicit_request = (sum(row["kind"] == "required" and row["name"] == "requested_" + attr and row["status"] == "ok" for row in rows) == 1
                            and sum(row["kind"] == "requested_setting" and row["name"] == attr and row["status"] == "ok" and row["value"] == requested for row in rows) == 1)
        # The retained original medium probe predates the parametrized request
        # label. Its explicit final reference setter and consumed readback are
        # equivalent evidence; do not rewrite that immutable native TSV.
        reference_request = (requested == actual == "medium"
            and sum(row["kind"] == "required" and row["name"] == "reference_" + attr and row["status"] == "ok" and row["value"] == "1 medium" for row in rows) == 1
            and sum(row["kind"] == "proposed_set" and row["name"] == attr + "=medium" and row["status"] == "ok" and row["value"] == "1 medium" for row in rows) == 1
            and sum(row["kind"] == "proposed_readback" and row["name"] == attr + "=medium" and row["status"] == "ok" and row["value"] == "medium" for row in rows) == 1)
        if not (explicit_request or reference_request):
            raise ContractError("Native requested/reference setter and readback did not succeed")
        wanted = [("required", "stage_start_" + stage, actual)]
        for kind, name, value in wanted:
            if sum(row["kind"] == kind and row["name"] == name and row["status"] == "ok" and row["value"] == value for row in rows) != 1:
                raise ContractError("Capability requested/readback native evidence differs")
        if requested != actual and aliases.get(attr, {}).get(requested) != actual:
            raise ContractError("Undeclared/non-demonstrated alias")
        admitted[attr].add(actual)
        evidence.append({"attribute": attr, "requested": requested, "actual": actual, "stage": stage, "evidence": _bound(path, root)})
    for attr, values in aliases.items():
        for requested, actual in values.items():
            if not any(p["attribute"] == attr and p["requested"] == requested and p["actual"] == actual for p in probes):
                raise ContractError("Alias lacks its native-stage demonstration")
    legal = sorted((dict(zip(EFFORTS, values)) for values in itertools.product(*(sorted(admitted[key]) for key in EFFORTS))), key=canonical_json)
    supplied = sorted(legal_configs, key=canonical_json)
    if len(legal) < 8 or supplied != legal:
        raise ContractError("Legal domain must be complete admitted Cartesian product, at least eight, without PPA filtering")
    normalize = lambda c: {key: aliases.get(key, {}).get(value, value) for key, value in c.items()}
    controls = {"reference_medium": normalize(MEDIUM), "strong_high": normalize(HIGH)}
    if controls["reference_medium"] == controls["strong_high"] or any(c not in legal for c in controls.values()):
        raise ContractError("Both fixed controls must remain legal and distinct after aliases")
    return legal, controls, {"probes": evidence, "aliases": aliases, "admitted_values": {key: sorted(value) for key, value in admitted.items()}}


def _input_projection(inspection, resolved, functional):
    fixed = deepcopy(resolved)
    fixed["verification"].pop("resolved_rtl_receipt", None)
    # Keep the fixed nominal/effective numerical rule in the experiment hash.
    # Raw report bytes and per-smoke output names are derived evidence, bound
    # separately by baseline.evidence_guards; they cannot make a hash cycle.
    fixed["constraints"]["output_load"].pop("quantization_provenance", None)
    # Generated simulator binary/build receipts are outcomes. The fixed inputs
    # and simulator/runtime bytes, harness, oracle and vector identities remain.
    prep = functional["positive"]["prepared_inputs"]
    functional_inputs = {key: prep[key] for key in ("manifest", "vector_file", "negative_manifest", "negative_vector_file", "harness", "implementation", "rtl", "simulator")}
    return {"protocol": PROTOCOL, "source_task_runtime": inspection["inputs"],
            "resolved_fixed_contract": fixed, "functional_inputs": functional_inputs}


def _guard_references(value, root, mappings):
    """Retain exact evidence byte guards separately from input fingerprints."""
    found = {}
    def visit(item):
        if isinstance(item, dict):
            if isinstance(item.get("path"), str) and isinstance(item.get("sha256"), str):
                path = _ref(item, root, mappings)
                bound = _bound(path, root)
                found[bound["path"]] = bound
            for child in item.values():
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)
    visit(value)
    return [found[key] for key in sorted(found)]


def _consistent_trial(root, trial, resolved, mappings):
    """Each admitted trial uses the same actual host, process inputs and tools."""
    expected_env = resolved["tools"]["actual_host_and_environment_fingerprint"]
    expected_cpu = resolved["tools"]["fixed_cpu_ids"]
    if trial["measurement"]["tool_build"] != resolved["tools"]["actual_genus_executable_and_build"]["build"]:
        raise ContractError("Native Genus build changed across admission trials")
    load = resolved["constraints"]["output_load"]
    actual_policy = validate_output_load_policy(root, trial["measurement"], load["nominal_output_load_F"], path_mappings=mappings)
    if _load_policy_core(actual_policy) != load["numerical_representation"]:
        raise ContractError("Native output load representation changed across admitted trials")
    for stage in ("synthesis_execution", "proof_execution"):
        execution = trial[stage]
        cpu = execution.get("allocated_cpu_ids", execution.get("native_state", {}).get("allocated_cpu_ids"))
        if cpu != expected_cpu:
            raise ContractError("Fixed CPU allocation changed across admitted trials")
        directory = _path(execution["output_dir"], root, mappings)
        observed = _load(directory / "native_environment.json")
        if any(observed.get(key) != value for key, value in expected_env.items()):
            raise ContractError("Host/startup/environment changed across admission trials")
    proof_tool = trial["preservation"]["binding"]["tool"]
    if proof_tool != resolved["tools"]["actual_equivalence_tool"]:
        raise ContractError("Native preservation tool changed across admission trials")
    if trial["measurement"]["top"] == "sha256":
        selected = [Path(root) / p for p in resolved["technology"]["default_paths"] if p.endswith(".lib")]
        facts = native_policy_facts(trial["measurement"]["native_evidence"]["directory"], selected)
        expected = resolved["technology"]["actual_dont_use_policy"]["values"]
        if any(facts[key] != value for key, value in expected.items()) or facts["effective_settings"] != resolved["fixed_transformations"]["auto_ungroup_and_other_effective_settings"]["values"]:
            raise ContractError("Actual dont-use/transformation/ungroup policy changed across SHA references")


def reference_repeatability(references):
    """Pure reduction of independently reparsed MMM records, no freeze/ladder.

    Public callers that start with receipts must use science_validation first.
    Netlist hashes may repeat; actual native executions may not.
    """
    if len(references) != 3:
        raise ContractError("Exactly three independent MMM references required")
    if len({r['run_id'] for r in references}) != 3:
        raise ContractError("Reference actual run IDs are not independent")
    for stage in ('synthesis_execution', 'proof_execution'):
        identities = [r[stage].get('native_output_dir', r[stage].get('output_dir')) for r in references]
        if None in identities or len(set(identities)) != 3:
            raise ContractError("References must have three distinct native stage directories")
        operations = [r[stage].get('operation_id') for r in references]
        if any(operations) and (None in operations or len(set(operations)) != 3):
            raise ContractError("References reuse an actual operation")
    if any(r['measurement']['configuration'] != MEDIUM for r in references):
        raise ContractError("Reference recipe must be medium/medium/medium")
    areas = [_number(r['measurement']['mapped_standard_cell_area'], 'reference area', positive=True) for r in references]
    slacks = [_number(r['measurement']['worst_setup_slack_s'], 'reference slack') for r in references]
    median = statistics.median(areas)
    area_spread = (max(areas)-min(areas))/median
    slack_spread = max(slacks)-min(slacks)
    return {'areas': areas, 'worst_setup_slacks_s': slacks, 'median_area': median,
            'area_spread_fraction': area_spread, 'setup_slack_spread_s': slack_spread,
            'passed': area_spread <= .001 and slack_spread <= 5e-12,
            'meaning': 'repeatability admission thresholds; not statistical confidence'}


def freeze(root, qualification, calibration, references, legal_configs, functional_receipt, caps):
    root = Path(root).resolve()
    try:
        with FileLock(root / "runs/.contract_freeze.lock"):
            from .preservation_hold import assert_no_preservation_hold
            assert_no_preservation_hold(root)
            inspection = inspect_contract(root)
            if inspection["status"] != "valid":
                raise ContractError("; ".join(inspection["discrepancies"]))
            period = _number(calibration.get("selected_period_s"), "selected calibration period", positive=True)
            resolved = resolve_contract(root, qualification, period, functional_receipt)
            qual = deepcopy(qualification)
            qual["output_load_F"] = resolved["constraints"]["output_load"]["resolved_load_per_output_F"]
            mappings = qual.get("path_mappings", {})
            functional = _functional(root, functional_receipt, mappings)
            legal, controls, capabilities = _domain(root, qual, legal_configs)
            smokes = {}
            for name in ("combinational", "sequential", "gcd"):
                smokes[name] = _trial(root, qual["smokes"][name], qual, top="gcd" if name == "gcd" else None)
            draft = _load(root / "config/project_contract.json")
            mandatory = draft["clock_calibration"]["mandatory_course_period_ps"]
            ladder = [mandatory * 1e-12] if mandatory is not None else [p * 1e-12 for p in draft["clock_calibration"]["period_ladder_ps"]]
            selected_index = next((i for i, p in enumerate(ladder) if math.isclose(p, period, rel_tol=1e-12, abs_tol=0)), None)
            if selected_index is None or len(calibration.get("attempts", [])) != selected_index + 1:
                raise ContractError("Calibration must evidence the exact first-passing bounded clock ladder")
            attempts = []
            for index, raw in enumerate(calibration["attempts"]):
                trial = _trial(root, raw, qual, top="sha256", period=ladder[index], required_feasible=False)
                if trial["measurement"]["configuration"] != MEDIUM:
                    raise ContractError("Calibration must use explicit medium/medium/medium")
                assessment = trial["assessment"]
                if index < selected_index and not (assessment.get("electrical_feasible") is True and assessment.get("timing_feasible") is False):
                    raise ContractError("Only isolated setup infeasibility may advance calibration")
                if index == selected_index and assessment.get("ppa_feasible") is not True:
                    raise ContractError("Selected calibration clock is not fully feasible")
                attempts.append(trial)
            if len(references) != 3:
                raise ContractError("Exactly three independent complete references are required")
            refs = [_trial(root, raw, qual, top="sha256", period=period) for raw in references]
            for trial in [*smokes.values(), *attempts, *refs]:
                _consistent_trial(root, trial, resolved, mappings)
            if len({r["run_id"] for r in refs}) != 3:
                raise ContractError("Reference run IDs are not independent")
            for stage in ("synthesis_execution", "proof_execution"):
                identities = [r[stage].get("native_output_dir", r[stage].get("output_dir")) for r in refs]
                if None in identities or len(set(identities)) != 3:
                    raise ContractError("References must have three distinct fresh native stage directories")
            if any(r["measurement"]["configuration"] != MEDIUM for r in refs):
                raise ContractError("Reference recipe must remain medium/medium/medium")
            areas = [r["measurement"]["mapped_standard_cell_area"] for r in refs]
            slacks = [r["measurement"]["worst_setup_slack_s"] for r in refs]
            median_area = statistics.median(areas)
            area_spread = (max(areas) - min(areas)) / median_area
            slack_spread = max(slacks) - min(slacks)
            if area_spread > .001 or slack_spread > 5e-12:
                raise ContractError("Unqualified reference instability; bounded investigation required before freeze")
            actual_caps = resolved_stage_caps([{"synthesis_s": r["synthesis_s"], "proof_s": r["proof_s"]} for r in refs])
            if caps != actual_caps:
                raise ContractError("Stage caps differ from the predeclared three-reference formula")
            experiment_inputs = _input_projection(inspection, resolved, functional)
            experiment = {"schema": "sha256_experiment_lock_v1", "protocol": PROTOCOL,
                          "experiment_hash": digest(experiment_inputs), "inputs": experiment_inputs,
                          "resolved_contract": resolved, "selected_period_s": period}
            proposals = ProposalPlan(root).freeze(legal, controls)
            budget_policy = _load(root / "config/budget_policy.json")
            plan = {"schema": "sha256_search_plan_lock_v1", "protocol": PROTOCOL,
                    "experiment_hash": experiment["experiment_hash"], "caps": caps,
                    "proposals": proposals, "random_cap": proposals["random_cap"],
                    "legal_configs": legal, "controls": controls, "capabilities": capabilities,
                    "budget_policy": budget_policy}
            plan["search_plan_hash"] = digest(plan)
            canonical = next(r for r in refs if r["measurement"]["mapped_standard_cell_area"] == median_area)
            baseline = {"schema": "sha256_baseline_receipt_v1", "protocol": PROTOCOL,
                        "experiment_hash": experiment["experiment_hash"], "search_plan_hash": plan["search_plan_hash"],
                        "reference_median_area": median_area, "reference_complete_median_s": statistics.median(r["elapsed_seconds"] for r in refs),
                        "canonical_reference": canonical, "reference_area_spread_fraction": area_spread,
                        "reference_setup_slack_spread_s": slack_spread, "references": refs,
                        "calibration": attempts, "smokes": smokes, "functional": functional,
                        "qualification": {"unit_manifest": resolved["technology"]["unit_manifest"], "capabilities": capabilities,
                            "output_load_policy": validate_output_load_policy(root, smokes["gcd"]["measurement"],
                                resolved["constraints"]["output_load"]["nominal_output_load_F"], path_mappings=mappings)}}
            baseline["evidence_guards"] = _guard_references([baseline, qual.get("checker_controls"), qual.get("effective_settings"), qual.get("dont_use_policy")], root, mappings)
            baseline["baseline_hash"] = digest(baseline)
            result = {"experiment": experiment, "search_plan": plan, "baseline": baseline}
            for name, value in zip(LOCKS, result.values()):
                file = root / name
                if file.exists() and _load(file) != value:
                    raise ContractError("Immutable lock already exists with different contents: " + name)
            for name, value in zip(LOCKS, result.values()):
                if not (root / name).exists():
                    atomic_json(root / name, value)
            return result
    except (KeyError, TypeError, OSError) as error:
        raise ContractError("Unresolved/missing admission evidence: " + str(error)) from error


def check_frozen(root):
    root = Path(root).resolve()
    try:
        experiment, plan, baseline = [_load(root / name) for name in LOCKS]
        if any(value.get("protocol") != PROTOCOL for value in (experiment, plan, baseline)):
            raise ContractError("Frozen protocol changed")
        if experiment["experiment_hash"] != digest(experiment["inputs"]):
            raise ContractError("Experiment lock input identity changed")
        for value, key in ((plan, "search_plan_hash"), (baseline, "baseline_hash")):
            if value[key] != digest({k: v for k, v in value.items() if k != key}):
                raise ContractError("Frozen " + key + " changed")
        if (plan["experiment_hash"] != experiment["experiment_hash"] or baseline["experiment_hash"] != experiment["experiment_hash"]
                or baseline["search_plan_hash"] != plan["search_plan_hash"]):
            raise ContractError("Frozen documents refer to different experiments")
        _validate_resolved(experiment["resolved_contract"])
        if _input_projection(inspect_contract(root), experiment["resolved_contract"], baseline["functional"]) != experiment["inputs"]:
            raise ContractError("Task/source/runtime/fixed inputs changed after freeze")
        if experiment["resolved_contract"]["verification"]["resolved_rtl_receipt"] != baseline["functional"]["workflow"]:
            raise ContractError("Functional certificate changed independently of baseline")
        load = experiment["resolved_contract"]["constraints"]["output_load"]
        policy = validate_output_load_policy(root, baseline["smokes"]["gcd"]["measurement"], load["nominal_output_load_F"])
        if (policy != baseline["qualification"]["output_load_policy"]
                or _load_policy_core(policy) != load["numerical_representation"]
                or policy["provenance"] != load["quantization_provenance"]):
            raise ContractError("Frozen nominal/effective output load policy or provenance changed")
        for ref in baseline["evidence_guards"]:
            _ref(ref, root)
        if ProposalPlan(root).load() != plan["proposals"]:
            raise ContractError("Persisted seeded proposal plan changed")
        return {"experiment": experiment, "search_plan": plan, "baseline": baseline}
    except (KeyError, TypeError, OSError) as error:
        raise ContractError("Missing/invalid frozen document: " + str(error)) from error
