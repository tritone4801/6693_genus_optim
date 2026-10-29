"""Fail-closed R9.1 campaign completion, over independently parsed native records.

Unlike evidence.analyze, this checks actual local artifact bytes, execution
identities, ledger completeness, phase budgets and final-phase 3+1. It does not
run EDA or assert that an arbitrary JSON declaration is a native proof parser.
The adapter must create native_validation from the qualified raw parsers.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import evidence
from native.identity import precheck_key, digest

SCHEMA = "auto_vlsi_r9_1_completion_contract_v1"
CONTENT_KEYS = ("technology_sha256", "producer_sha256", "sdc_sha256",
                "proof_policy_sha256", "catalog_sha256", "toolchain_sha256")
STATES = ("planned", "admitted", "running", "terminal", "validated", "classified")
PHASES = {"qualification": (3600, 2), "baseline": (5400, 5),
          "screen_and_refine": (14400, 18), "confirmation": (5400, 4)}
COMMON = ("operation_id", "owner_id", "epoch_id", "campaign_id", "phase", "role",
          "content", "started_at", "ended_at", "deadline", "terminal",
          "cleanup_complete", "process", "proof_precheck", "stages",
          "native_started_at", "native_ended_at")
CANDIDATE_KEYS = ("variant_id", "sources_sha256", "recipe_id", "recipe_sha256")


class GateError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise GateError(message)


def number(value, name, minimum=0):
    return evidence._number(value, name, minimum=minimum)


def digest_file(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def process_key(process, host):
    evidence._integer(process.get("pid"), "PID", minimum=1)
    ticks = process.get("start_ticks")
    require((type(ticks) is int and ticks > 0) or
            (isinstance(ticks, str) and ticks.isascii() and ticks.isdecimal() and int(ticks) > 0),
            "process birth ticks missing or invalid")
    require(isinstance(process.get("boot_id"), str) and process["boot_id"], "process boot identity missing")
    return host, process["boot_id"], process["pid"], int(ticks)


def artifact_files(items, root):
    """Reject symlink escapes, duplicated kinds, omitted files and changed bytes."""
    require(isinstance(items, list) and items, "native artifact list missing")
    root = Path(root).resolve()
    result = {}
    paths = set()
    for item in items:
        kind = evidence._token(item.get("kind"), "artifact.kind")
        evidence._hash(item.get("sha256"), "artifact.sha256")
        require(kind not in result, "duplicate artifact kind: " + kind)
        path = (root / item["path"]).resolve()
        require(path.is_relative_to(root), "artifact escapes evidence root")
        require(path not in paths, "one artifact reused for different evidence roles")
        require(path.is_file(), "missing artifact: " + str(path))
        require(digest_file(path) == item["sha256"], "changed artifact: " + kind)
        result[kind] = (path, item["sha256"])
        paths.add(path)
    return result


def validate_contract(contract):
    require(contract.get("schema") == SCHEMA, "wrong completion contract schema")
    evidence._reject_nonfinite(contract)
    base = evidence.validate_contract(contract["evidence_contract"])
    require(base["baseline_recipes"] == ["MMM", "MME", "HHE"], "three baseline recipes are fixed")
    require(base["expected_output_bits"] == 33, "complete sha256 wrapper needs 33 output bits")
    require(base.get("target_gain_min", .01) == .01, "target cannot be relaxed")
    for key in ("campaign_id", "epoch_id", "owner_id"):
        evidence._token(contract.get(key), key)
    number(contract.get("frozen_at"), "frozen_at")
    for key in CONTENT_KEYS:
        evidence._hash(contract.get("content", {}).get(key), key)
    require(contract["content"]["sdc_sha256"] == base["identity"]["constraints_sha256"],
            "effective SDC binding disagrees with evidence contract")
    require(contract["content"]["proof_policy_sha256"] == base["proof_assumptions_sha256"],
            "proof policy binding disagrees with evidence contract")
    require(contract.get("repeat_set") == "all_comparable_fresh_in_epoch", "repeat set must include all fresh comparable runs")
    require(contract.get("failure_policy") == "strict_nonpassing_repeat", "strict repeat failure policy is required")
    fixtures = contract.get("qualification_fixtures", {})
    require(isinstance(fixtures, dict) and len(fixtures) <= 2, "at most two predeclared qualification fixtures")
    for fixture_id, fixture in fixtures.items():
        evidence._token(fixture_id, "fixture_id")
        require(fixture.get("expected_proof_status") in ("pass", "fail"), "fixture expected result missing")
        evidence._hash(fixture.get("candidate_sources_sha256"), "fixture source identity")
    hme = contract.get("hme_diagnostic")
    if hme is not None:
        require(hme.get("recipe_id") == "HME", "wrong HME diagnostic recipe")
        require(hme.get("recipe_sha256") == base["recipes"].get("HME"), "HME recipe identity mismatch")
        evidence._hash(hme.get("action_sha256"), "HME action identity")
        require(isinstance(hme.get("trigger_conditions"), str) and hme["trigger_conditions"], "HME trigger must be frozen")
    return base


def check_owner(contract, owner, recovery=None):
    for key in ("owner_id", "campaign_id", "epoch_id"):
        require(owner.get(key) == contract[key], "owner identity mismatch: " + key)
    start = number(owner.get("started_at"), "owner start")
    end = number(owner.get("ended_at"), "owner end")
    deadline = number(owner.get("deadline"), "owner deadline")
    if recovery is None:
        require(contract["frozen_at"] <= start, "owner began before contract freeze without authorized lineage")
    else:
        require(start == recovery['original_started_at'] and deadline == recovery['owner_deadline'],
                "recovery owner changed inherited accounting start/deadline")
        require(recovery['original_ended_at'] <= contract['frozen_at'] <= end,
                "recovery freeze does not follow the terminated original epoch")
    require(start <= end <= deadline <= start + 28800, "owner interval/deadline invalid")
    require(owner.get("status") == "closed", "owner is not terminal/closed")
    require(owner.get("cost_final") is True, "owner cost is unresolved")
    require(abs(number(owner.get("complete_wall_s"), "owner wall") - (end - start)) <= 1e-6,
            "owner wall is inconsistent")
    windows = owner.get("phase_windows", {})
    require(set(windows).issubset(PHASES), "unknown owner phase")
    previous_end = start
    for phase in PHASES:
        if phase not in windows:
            continue
        window = windows[phase]
        a, b, d = [number(window.get(k), phase + "." + k)
                   for k in ("started_at", "ended_at", "deadline")]
        require(previous_end <= a <= b <= d <= min(a + PHASES[phase][0], deadline),
                "phase overlap/deadline exceeded: " + phase)
        require(b <= end, "phase ends after owner")
        if recovery is not None and phase == 'qualification':
            require(d <= recovery['qualification_deadline'], "replacement Q exceeds original absolute Q deadline")
        previous_end = b
    return start, end, deadline, windows


def check_execution(receipt, contract, root):
    native = receipt.get("native", {})
    for key in ("owner_id", "epoch_id", "campaign_id", "content"):
        require(native.get(key) == contract[key], "native binding mismatch: " + key)
    evidence._token(native.get("operation_id"), "operation_id")
    require(native.get("phase") in PHASES, "unknown execution phase")
    require(native.get("role") == receipt["role"], "receipt role differs from execution")
    require(native.get("terminal") is True and native.get("cleanup_complete") is True,
            "execution or cleanup is not terminal")
    require(receipt.get("fresh_execution") is True, "cached execution cannot count as a trial")
    process = native.get("process", {})
    require(process.get("host") == "cadpc12.ee.columbia.edu", "native host differs from fixed contract")
    process_key(process, process["host"])
    start = number(native.get("started_at"), "execution start")
    end = number(native.get("ended_at"), "execution end")
    deadline = number(native.get("deadline"), "execution deadline")
    require(start <= end <= deadline, "execution ran outside its deadline")
    actual_start = number(native.get("native_started_at"), "native execution start")
    actual_end = number(native.get("native_ended_at"), "native execution end")
    require(start <= actual_start <= actual_end <= end, "full trial excludes actual native execution")
    require(abs(receipt["timing"]["complete_wall_s"] - (end - start)) <= 1e-6,
            "execution interval differs from finalized cost")
    files = artifact_files(native.get("artifacts"), root)
    raw_identity = digest(sorted(({"kind": a["kind"], "sha256": a["sha256"]}
                                 for a in native["artifacts"]), key=lambda a: a["kind"]))
    if receipt["execution_status"] == "completed":
        require(receipt.get("audit", {}).get("raw_evidence_sha256") == raw_identity,
                "raw evidence aggregate does not bind actual artifact set")
    require({"execution", "native_validation", "worker_result"}.issubset(files), "execution/parser/worker artifacts are missing")
    execution = read_json(files["execution"][0])
    require(execution.get("run_id") == receipt["run_id"], "run ID does not match actual execution receipt")
    for key in COMMON:
        require(execution.get(key) == native.get(key), "execution receipt mismatch: " + key)
    for key in ("fixture_id", "diagnostic_action_sha256", "trigger_evidence", "contract_drift", "outcome"):
        require(execution.get(key) == native.get(key), "execution diagnostic mismatch: " + key)
    parsed = read_json(files["native_validation"][0])
    require(parsed.get("raw_replay_validated") is True, "raw parser replay was not completed")
    worker_ref = parsed.get("worker_result", {})
    require(worker_ref.get("sha256") == files["worker_result"][1]
            and worker_ref.get("bytes") == files["worker_result"][0].stat().st_size,
            "raw parser worker-result binding mismatch")
    for key in ("run_id", "candidate", "identity", "execution_status", "measurement", "proof"):
        require(parsed.get(key) == receipt.get(key), "raw parser record mismatch: " + key)
    require(parsed.get("content") == native["content"], "parser producer/input identity mismatch")
    require(parsed.get("proof_precheck") == native.get("proof_precheck"), "parser precheck mismatch")
    if receipt["execution_status"] == "completed" and receipt.get("measurement") is not None:
        require({"final_netlist", "synthesis_log", "final_proof_log", "leaf_areas"}.issubset(files),
                "complete trial lacks raw mapped evidence")
        require(files["final_netlist"][1] == receipt["netlist_sha256"], "stale final netlist")
        leaves = read_json(files["leaf_areas"][0])
        require(isinstance(leaves, list) and leaves, "leaf-cell table missing")
        instances = set()
        areas = []
        for leaf in leaves:
            require(isinstance(leaf.get("instance"), str) and leaf["instance"]
                    and leaf["instance"] != "END_NATIVE_TABLE", "invalid leaf instance")
            require(leaf["instance"] not in instances, "duplicate leaf instance")
            instances.add(leaf["instance"])
            require(isinstance(leaf.get("cell_type"), str) and leaf["cell_type"], "leaf cell type missing")
            areas.append(number(leaf.get("area_library_area"), "leaf area"))
        total = math.fsum(areas)
        require(math.isclose(total, receipt["measurement"]["area_library_area"], abs_tol=1e-6, rel_tol=1e-9),
                "independent leaf-area summation mismatch")
    return native, files


def check_stages(receipt, files, seen_processes):
    native = receipt["native"]
    stages = native.get("stages")
    require(isinstance(stages, list), "native stage receipts missing")
    named = {}
    previous_end = native["native_started_at"]
    for stage in stages:
        name = stage.get("name")
        require(name in ("synthesis", "precheck", "final_proof") and name not in named, "unknown or duplicate native stage")
        named[name] = stage
        key = process_key(stage.get("process", {}), native["process"]["host"])
        require(key not in seen_processes, "native subprocess birth receipt replay")
        seen_processes.add(key)
        a = number(stage.get("started_at"), "stage start")
        b = number(stage.get("ended_at"), "stage end")
        d = number(stage.get("deadline"), "stage deadline")
        require(previous_end <= a <= b <= native["native_ended_at"] and b <= d <= native["deadline"],
                "stage timing not inside native operation")
        require(abs(number(stage.get("elapsed_s"), "stage elapsed") - (b-a)) < .05,
                "stage wall interval mismatch")
        require(b-a <= (1800 if name == "synthesis" else 900), "native stage cap exceeded")
        require(stage.get("terminal") is True, "native subprocess remains active")
        previous_end = b
        evidence._hash(stage.get("log_sha256"), "stage log hash")
        artifact_kind = {"synthesis": "synthesis_log", "precheck": "precheck_log", "final_proof": "final_proof_log"}[name]
        require(artifact_kind in files and files[artifact_kind][1] == stage["log_sha256"], "stage log receipt mismatch")
        if name == "final_proof":
            require(stage.get("netlist_sha256") == receipt.get("netlist_sha256"), "final proof subprocess used stale netlist")
    if receipt["execution_status"] == "completed" and receipt.get("measurement") is not None:
        require({"synthesis", "final_proof"}.issubset(named), "fresh synthesis/final proof process receipts missing")
        for name in ("synthesis", "final_proof"):
            require(named[name].get("exit_code") == 0 and named[name].get("execution_status") == "completed", "completed result lacks successful native subprocess")
    if native["proof_precheck"].get("status") == "pass":
        require("precheck" in named and named["precheck"].get("exit_code") == 0, "RTL precheck pass lacks fresh native subprocess")
    if native["phase"] == "qualification":
        stage=named.get("precheck", {})
        proof=receipt.get("proof", {})
        ordinary=(native.get("fixture_id")!="negative_control" and stage.get("exit_code")==0
                  and stage.get("execution_status")=="completed")
        expected_negative=(native.get("fixture_id")=="negative_control"
            and proof.get("status")=="fail" and proof.get("normal_completion") is True
            and proof.get("expected_negative_control") is True and proof.get("native_exit_code")==16
            and proof.get("completion_basis")=="declared_error_output_noneq_only_exit16_full_reports_v1"
            and stage.get("exit_code")==16 and stage.get("execution_status")=="tool_error")
        require(ordinary or expected_negative, "qualification fixture lacks completed native proof subprocess")
    require(sum(s["elapsed_s"] for name, s in named.items() if name != "synthesis") <= 900,
            "actual cumulative proof time exceeds cap")
    require(sum(s["elapsed_s"] for s in stages) <= receipt["timing"]["complete_wall_s"] + .05,
            "native stage cost exceeds complete wall")
    costs = receipt["timing"].get("native_stage_wall_s", {})
    require(abs(costs.get("genus", 0) - sum(s["elapsed_s"] for n, s in named.items() if n == "synthesis")) < .05,
            "declared synthesis cost differs from actual subprocesses")
    proof_cost = sum(v for k, v in costs.items() if k.startswith("proof") or k == "conformal")
    require(abs(proof_cost - sum(s["elapsed_s"] for n, s in named.items() if n != "synthesis")) < .05,
            "declared proof cost differs from actual subprocesses")
    return named


def qualification_receipt(receipt, base, *, allow_synthetic):
    """Proof-only fixtures cannot enter the ordinary PPA receipt classifier."""
    require(receipt.get("schema") == "auto_vlsi_r9_1_qualification_receipt_v1", "qualification schema missing")
    evidence._reject_nonfinite(receipt)
    require(receipt.get("role") == "diagnostic" and receipt.get("measurement") is None, "qualification cannot contain PPA")
    require(type(receipt.get("synthetic")) is bool, "qualification synthetic flag missing")
    require(allow_synthetic or receipt["synthetic"] is False, "synthetic fixture is not native evidence")
    require(receipt.get("identity") == base["identity"], "qualification contract identity mismatch")
    candidate = receipt.get("candidate", {})
    for category, name, checksum in (("variants", "variant_id", "sources_sha256"), ("recipes", "recipe_id", "recipe_sha256")):
        require(base[category].get(candidate.get(name)) == candidate.get(checksum) and candidate.get(checksum) is not None,
                "qualification candidate/recipe identity mismatch")
    proof = receipt.get("proof", {})
    require(proof.get("scope") == "original_rtl_to_candidate_rtl", "qualification proof scope wrong")
    require(proof.get("golden_sources_sha256") == base["identity"]["golden_sources_sha256"]
            and proof.get("candidate_sources_sha256") == candidate["sources_sha256"]
            and proof.get("assumptions_sha256") == base["proof_assumptions_sha256"], "qualification proof binding mismatch")
    require(receipt.get("execution_status") == "completed" and proof.get("status") in ("pass", "fail"),
            "qualification tool did not complete with a conclusive proof")
    require(proof.get("normal_completion") is True, "qualification proof lacks normal completion")
    if proof["status"] == "pass":
        for flag in ("full_top", "reset_contract_preserved", "normal_completion"):
            require(proof.get(flag) is True, "qualification full-top proof flag missing")
        for field in ("blackboxes", "cutpoints", "unmapped_points"):
            require(type(proof.get(field)) is int and proof[field] == 0, "qualification proof scope omitted state")
        require(proof.get("covered_public_output_bits") == 33, "qualification public output coverage missing")
    return {"run_id": evidence._token(receipt.get("run_id"), "qualification run_id"),
            "status": "diagnostic_expected_result", "eligible": False, "role": "diagnostic",
            "candidate": candidate, "fresh_execution": receipt.get("fresh_execution"),
            "synthetic": receipt["synthetic"], **evidence._timing(receipt)}


def check_precheck(receipt, contract):
    native = receipt["native"]
    pre = native.get("proof_precheck", {})
    base = contract["evidence_contract"]
    golden = base["identity"]["golden_sources_sha256"]
    candidate = receipt["candidate"]["sources_sha256"]
    # A failed precheck is a charged trial and may legitimately lack final LEC.
    if pre.get("status") in ("fail", "unknown", "not_run"):
        require((receipt.get("proof") or {}).get("status") != "pass", "final pass with unsuccessful precheck")
        return
    require(pre.get("golden_sources_sha256") == golden and pre.get("candidate_sources_sha256") == candidate,
            "precheck source identity mismatch")
    expected_key = precheck_key({"sha256": golden}, {"sha256": candidate}, contract["content"])
    require(pre.get("cache_key") == expected_key, "precheck full identity/cache key mismatch")
    if candidate == golden:
        require(pre.get("status") in ("identity", "pass", "cached"), "original precheck missing")
    else:
        require(pre.get("status") in ("pass", "cached"), "non-original candidate requires qualified RTL proof")
    if pre.get("status") == "cached":
        require(isinstance(pre.get("source_operation_id"), str), "cached precheck lacks first execution identity")


def candidate_key(candidate):
    return tuple(candidate.get(k) for k in CANDIDATE_KEYS)


def check_ledger(receipts, ledger):
    require(isinstance(ledger, list), "ledger must be an ordered event list")
    groups = defaultdict(list)
    for event in ledger:
        groups[evidence._token(event.get("operation_id"), "ledger operation")].append(event)
    native_by_id = {r["native"]["operation_id"]: r for r in receipts}
    require(len(native_by_id) == len(receipts), "operation receipt reused")
    require(set(groups) == set(native_by_id), "ledger/receipt operation mismatch; a failure or operation was omitted")
    for operation_id, events in groups.items():
        require([e.get("state") for e in events] == list(STATES), "incomplete or illegal lifecycle: " + operation_id)
        receipt = native_by_id[operation_id]
        native = receipt["native"]
        times = []
        for event in events:
            times.append(number(event.get("at"), "ledger timestamp"))
            for key in ("owner_id", "epoch_id", "phase"):
                require(event.get(key) == native[key], "ledger binding mismatch: " + key)
            require(event.get("run_id") == receipt["run_id"], "ledger run identity mismatch")
        require(times == sorted(times), "ledger time went backwards")
        require(times[0] == native["started_at"] and times[2] == native["native_started_at"]
                and times[3] == native["ended_at"], "ledger full/native execution interval mismatch")
        for event in events:
            if "observed_at" in event:
                require(number(event["observed_at"], "observation timestamp") >= event["at"], "event observed before occurrence")
        terminal = events[3]
        require(terminal.get("cost_final") is True, "ledger cost unresolved")
        require(terminal.get("complete_wall_s") == receipt["timing"]["complete_wall_s"], "ledger cost mismatch")
        execution_sha = next(a["sha256"] for a in native["artifacts"] if a["kind"] == "execution")
        require(terminal.get("execution_sha256") == execution_sha, "ledger execution receipt mismatch")


def _evaluate(contract, receipts, ledger, owner, root, allow_synthetic):
    base = validate_contract(contract)
    from protocol.recovery_lineage import validate_recovery_lineage
    recovery = validate_recovery_lineage(contract, root)
    start, end, owner_deadline, windows = check_owner(contract, owner, recovery)
    require(isinstance(receipts, list) and receipts, "no native attempts")
    require(not owner.get("unresolved_rejections"), "unresolved rejected evidence")
    rows, runs, identities, intervals, seen_exec = [], set(), set(), [], set()
    seen_stages, seen_fixtures = set(), set()
    if recovery is not None:
        identities.update(tuple(key) for key in recovery['original_process_identities'])
        seen_stages.update(tuple(key) for key in recovery['original_stage_process_identities'])
    counts = Counter()
    for receipt in receipts:
        is_qualification = receipt.get("native", {}).get("phase") == "qualification"
        row = (qualification_receipt(receipt, base, allow_synthetic=allow_synthetic) if is_qualification
               else evidence.validate_receipt(receipt, base, allow_synthetic=allow_synthetic))
        require(row["run_id"] not in runs, "run_id replay")
        runs.add(row["run_id"])
        require(row["cost_final"] is True, "nonterminal trial cost")
        native, files = check_execution(receipt, contract, root)
        if recovery is not None:
            require(native['started_at'] >= contract['frozen_at'], "new epoch trial predates new producer freeze")
            require(native['operation_id'] not in recovery['original_operation_ids']
                    and receipt['run_id'] not in recovery['original_run_ids'], "old Q cannot be replayed as new qualification")
        check_precheck(receipt, contract)
        check_stages(receipt, files, seen_stages)
        phase = native["phase"]
        require(phase in windows, "execution has no owner phase window")
        window = windows[phase]
        a, b = native["started_at"], native["ended_at"]
        limit = min(window["deadline"], owner_deadline - 600)
        require(window["started_at"] <= a <= b <= window["ended_at"], "trial outside recorded phase")
        require(native["deadline"] <= min(a + (900 if phase == "qualification" else 3000), limit),
                "trial deadline exceeds child/phase/owner minimum")
        require(limit - a >= (0 if phase == "qualification" else 1200), "launch lacked minimum execution allowance")
        require(b <= limit, "owner final reserve or phase deadline consumed")
        process = native["process"]
        execution_key = process_key(process, process["host"])
        require(execution_key not in identities, "process birth receipt replay")
        identities.add(execution_key)
        require(files["execution"][1] not in seen_exec, "execution artifact reused")
        seen_exec.add(files["execution"][1])
        intervals.append((a, b))
        counts[phase] += 1
        stages = receipt["timing"].get("native_stage_wall_s", {})
        require(stages.get("genus", 0) <= 1800, "Genus stage cap exceeded")
        require(sum(v for k, v in stages.items() if k.startswith("proof") or k == "conformal") <= 900,
                "aggregate proof cap exceeded")
        require(stages.get("cleanup", 0) <= 60, "cleanup cap exceeded")
        if phase == "qualification":
            require(native.get("fixture_id") not in seen_fixtures, "qualification fixture execution repeated")
            seen_fixtures.add(native.get("fixture_id"))
            fixture = contract.get("qualification_fixtures", {}).get(native.get("fixture_id"))
            require(fixture is not None and receipt["role"] == "diagnostic", "qualification was not predeclared proof-only fixture")
            require(stages.get("genus", 0) == 0, "PPA evaluation in qualification")
            require(receipt["candidate"]["sources_sha256"] == fixture["candidate_sources_sha256"], "qualification fixture changed")
            require((receipt.get("proof") or {}).get("status") == fixture["expected_proof_status"], "qualification fixture result unexpected")
        elif phase == "baseline":
            require(receipt["role"] == "baseline" and receipt["candidate"]["variant_id"] == base.get("original_variant_id", "original"),
                    "nonbaseline trial in baseline phase")
        elif phase == "confirmation":
            require(receipt["role"] in ("baseline", "confirmation"), "wrong final-phase role")
        else:
            require(receipt["role"] in ("search", "diagnostic"), "wrong screening role")
        row.update(phase=phase, native=native)
        rows.append(row)
    intervals.sort()
    require(all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:])), "concurrent native operations")
    for phase, count in counts.items():
        require(count <= PHASES[phase][1], "attempt cap exceeded: " + phase)
    require(sum(counts[p] for p in PHASES if p != "qualification") <= 27, "owner attempt cap exceeded")
    check_ledger(receipts, ledger)
    # A cache is valid only when its first proof is present with matching identity
    # and earlier termination. Reusing a final proof is never permitted.
    by_operation = {r["native"]["operation_id"]: r for r in receipts}
    for receipt in receipts:
        pre = receipt["native"]["proof_precheck"]
        if pre.get("status") == "cached":
            source = by_operation.get(pre["source_operation_id"])
            require(source is not None, "precheck cache first-cost record omitted")
            original = source["native"]["proof_precheck"]
            require(original.get("status") == "pass" and original.get("cache_key") == pre["cache_key"], "unqualified precheck cache")
            require(source["native"]["ended_at"] <= receipt["native"]["started_at"], "cache came from future execution")
    result = {"schema": "auto_vlsi_r9_1_completion_result_v1", "status": "partial_unconfirmed",
              "winner_confirmed": False, "target_met": False, "confirmed_gain_fraction": None,
              "attempt_counts": dict(counts), "all_costs_final": True,
              "complete_trial_wall_sum_s": math.fsum(r["complete_wall_s"] for r in rows),
              "owner_elapsed_s": end-start, "rows": [{k: v for k, v in r.items() if k != "native"} for r in rows],
              "checked_artifact_bytes": True, "scope": "native_synthesis_campaign_completion",
              "postroute_claim": False, "reasons": []}
    if recovery is not None:
        total_q = recovery['prior_qualification_attempts'] + counts['qualification']
        require(total_q <= recovery['total_qualification_attempt_cap'], "parent plus replacement Q exceeds authorized four")
        result['recovery_lineage'] = recovery
        result['qualification_attempts_including_lineage'] = total_q
        result['complete_trial_wall_sum_including_lineage_s'] = (
            result['complete_trial_wall_sum_s'] + recovery['prior_qualification_trial_wall_sum_s'])
        result['owner_elapsed_includes_lineage_and_recovery'] = True
    if seen_fixtures != set(contract.get("qualification_fixtures", {})):
        result["status"] = "blocked_qualification"
        result["reasons"].append("predeclared proof qualification fixtures are incomplete")
        return result
    hmes = [r for r in rows if r["candidate"]["recipe_id"] == "HME"]
    if hmes:
        require(contract.get("hme_diagnostic") is not None and len(hmes) <= 1, "unregistered or repeated HME diagnostic")
        hme = hmes[0]
        require(hme["phase"] == "screen_and_refine" and hme["role"] == "diagnostic", "HME changed optimization domain")
        require(hme["native"].get("diagnostic_action_sha256") == contract["hme_diagnostic"]["action_sha256"], "HME action binding mismatch")
        require(hme["native"].get("trigger_evidence"), "HME trigger evidence missing")
    initial = [r for r in rows if r["phase"] == "baseline"]
    original = base.get("original_variant_id", "original")
    qualified = {r["candidate"]["recipe_id"] for r in initial if r["status"] in ("valid_feasible", "valid_infeasible")}
    if qualified != set(base["baseline_recipes"]):
        result["status"] = "blocked_qualification"
        result["reasons"].append("MMM/MME/HHE do not all have qualified native results")
        return result
    lock = contract.get("baseline_lock", {})
    selected = lock.get("recipe_id")
    require(selected in base["baseline_recipes"], "selected baseline lock missing")
    lock_time = number(lock.get("locked_at"), "baseline lock time")
    selection = lock.get("selection_run_ids", [])
    require(isinstance(selection, list) and len(selection) == 3 and len(set(selection)) == 3, "baseline selection must bind three initial controls")
    selection_rows = [r for r in initial if r["run_id"] in selection]
    require({r["candidate"]["recipe_id"] for r in selection_rows} == set(base["baseline_recipes"]), "baseline lock omitted a recipe")
    require(all(r["native"]["ended_at"] <= lock_time for r in selection_rows), "baseline lock predates controls")
    feasible_controls = [r for r in selection_rows if r["status"] == "valid_feasible"]
    require(feasible_controls, "no qualified feasible baseline")
    min_area = min(r["area_library_area"] for r in feasible_controls)
    require(any(r["candidate"]["recipe_id"] == selected and r["area_library_area"] == min_area for r in feasible_controls), "baseline denominator is not strongest measured control")
    chosen_b = [r for r in initial if r["candidate"]["recipe_id"] == selected]
    if len(chosen_b) != 3 or len(initial) != 5:
        result["reasons"].append("selected baseline requires two additional baseline-phase repeats")
        return result
    require(all(r["run_id"] in selection or r["native"]["started_at"] >= lock_time for r in initial), "baseline repeats began before selection lock")
    comparable_baseline = [r for r in rows if r["phase"] != "qualification" and r["candidate"]["variant_id"] == original and r["candidate"]["recipe_id"] == selected]
    if any(r["status"] != "valid_feasible" for r in comparable_baseline):
        result["reasons"].append("strict policy: nonpassing selected-baseline repeat")
        return result
    baseline_area = min(r["area_library_area"] for r in comparable_baseline)
    result["baseline"] = {"recipe_id": selected, "minimum_area": baseline_area,
                          "run_ids": [r["run_id"] for r in comparable_baseline]}
    if hmes and (hmes[0]["native"].get("contract_drift") is True or
                 (hmes[0]["status"] == "valid_feasible" and hmes[0]["area_library_area"] < baseline_area)):
        result["status"] = "partial_rebaseline_required"
        result["reasons"].append("HME diagnostic found stronger original control or contract drift")
        return result
    winner = contract.get("winner_lock")
    if winner is None:
        stop = contract.get("study_stop", {})
        closure = owner.get("study_closure", {})
        require(stop.get("registered_at", math.inf) <= contract["frozen_at"], "no-gain stop was not predeclared")
        require(closure.get("condition_id") == stop.get("condition_id") and stop.get("condition_id"), "no-gain stop condition mismatch")
        require(closure.get("evidence_run_ids") and set(closure["evidence_run_ids"]).issubset(runs), "no-gain stop evidence missing")
        # The finite stop class is deliberately executable, not a user-supplied
        # stop_condition_met=true. Native observations determine its outcome.
        require(stop.get("kind") == "bounded_screen_closed", "unsupported stop predicate")
        screen = [r for r in rows if r["phase"] == "screen_and_refine"]
        minimum = evidence._integer(stop.get("minimum_screen_attempts"), "minimum screen attempts", minimum=1)
        require(len(screen) >= minimum, "screen stop threshold not reached")
        required = set(stop.get("required_variants", []))
        require(required and required.issubset({r["candidate"]["variant_id"] for r in screen}), "predeclared pilot scope incomplete")
        require(all(r["run_id"] in closure["evidence_run_ids"] for r in screen), "no-gain closure omitted screen attempts")
        result["status"] = "complete_no_gain"
        result["reasons"].append("predeclared bounded study closed without confirmed gain")
        return result
    key = candidate_key(winner.get("candidate", {}))
    require(key[0] != original, "winner must be an independently bound candidate")
    selection = winner.get("selection_run_ids", [])
    require(selection and len(set(selection)) == len(selection) and set(selection).issubset(runs), "winner selection evidence invalid")
    lock_time = number(winner.get("locked_at"), "winner lock time")
    require("confirmation" in windows and lock_time <= windows["confirmation"]["started_at"], "winner was not locked before confirmation phase")
    require(winner.get("content") == contract["content"], "winner content lock mismatch")
    selected_rows = [r for r in rows if r["run_id"] in selection]
    require(all(r["native"]["ended_at"] <= lock_time and r["phase"] != "confirmation" for r in selected_rows), "winner selection uses future/final data")
    require(any(candidate_key(r["candidate"]) == key and r["status"] == "valid_feasible" for r in selected_rows), "winner lacked qualified selection evidence")
    comparable = [r for r in rows if r["phase"] != "qualification" and candidate_key(r["candidate"]) == key]
    if any(r["status"] != "valid_feasible" for r in comparable):
        result["reasons"].append("strict policy: nonpassing comparable winner attempt")
        return result
    final_w = [r for r in comparable if r["phase"] == "confirmation" and r["role"] == "confirmation"]
    final_b = [r for r in comparable_baseline if r["phase"] == "confirmation" and r["role"] == "baseline"]
    if len(final_w) != 3 or len(final_b) != 1 or counts["confirmation"] != 4:
        result["reasons"].append("final phase requires three fresh locked-winner trials and one selected baseline")
        return result
    worst = max(r["area_library_area"] for r in comparable)
    gain = (baseline_area - worst) / baseline_area
    result.update(winner_confirmed=True, confirmed_gain_fraction=gain,
                  target_met=gain >= .01, stretch_met=gain >= .03,
                  winner={"candidate": winner["candidate"], "maximum_area": worst,
                          "run_ids": [r["run_id"] for r in comparable]},
                  status="complete_target_met" if gain >= .01 else "complete_below_target")
    return result


def evaluate_campaign(contract, receipts, ledger, owner, evidence_root, *, allow_synthetic=False):
    """Return a fail-closed decision. Synthetic unit fixtures never give a native status."""
    try:
        result = _evaluate(contract, receipts, ledger, owner, evidence_root, allow_synthetic)
    except (GateError, evidence.ValidationError, KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
        result = {"schema": "auto_vlsi_r9_1_completion_result_v1", "status": "invalid_evidence",
                  "winner_confirmed": False, "target_met": False, "confirmed_gain_fraction": None,
                  "reasons": [str(exc)], "postroute_claim": False}
    if allow_synthetic:
        result["evaluated_status"] = result["status"]
        result["status"] = "synthetic_fixture_only"
        result["native_completion_claim_permitted"] = False
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("contract", "receipts", "ledger", "owner", "evidence-root", "output"):
        parser.add_argument("--" + flag, required=True, type=Path)
    args = parser.parse_args()
    def jsonl(path):
        return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    result = evaluate_campaign(read_json(args.contract), jsonl(args.receipts), jsonl(args.ledger),
                               read_json(args.owner), args.evidence_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("status", "winner_confirmed", "target_met")}))
    return 0 if result["status"].startswith("complete_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
