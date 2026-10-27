"""C0: preserve and index original SHA256 evidence; never rewrite original receipts.

This bounded project recovery utility reads only the named parent experiment and
its supplied archive. It does not contact SSH or launch any EDA executable.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import time
import zipfile

REPAIR = "repair/closure_20261024_r1"
SOURCE_DIRS = ("src", "tools", "tests", "flow", "config", "verification", "docs", "sources", "source_fetch_receipts")
ROOT_FILES = ("experiment.lock.json", "search_plan.lock.json", "baseline_receipt.json", "run.sh", "CODEX_TASK.md", "MIGRATION.md", "PACK_PREPARATION.json", "README.md", "README_ZH.md")
INVALID = ("seed_11_random_09", "seed_29_random_02", "seed_29_random_06", "seed_47_random_01")
_HASH_CACHE = {}


def sha(path):
    path = Path(path)
    stat = path.stat()
    key = (str(path.resolve()), stat.st_size, stat.st_mtime_ns)
    if key in _HASH_CACHE:
        return _HASH_CACHE[key]
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    result = h.hexdigest()
    _HASH_CACHE[key] = result
    return result


def jread(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.write_text(data, encoding="utf-8")


def regulars(directory):
    return sorted(p for p in directory.rglob("*") if p.is_file() and not p.is_symlink()
                  and "__pycache__" not in p.parts and p.suffix != ".pyc")


def preserve(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if sha(source) != sha(target):
            raise ValueError("Refuse overwrite of immutable recovery: " + str(target))
    else:
        shutil.copy2(source, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    root, parent, archive = args.root.resolve(), args.parent.resolve(), args.archive.resolve()
    if root == parent:
        raise ValueError("Use the separate repair root")
    repair = root / REPAIR
    snapshot = jread(repair / "taskpack/evidence/INPUT_SNAPSHOT.json")
    when = time.time()
    archive_hash = sha(archive)
    if archive_hash != snapshot["archive"]["sha256"]:
        raise ValueError("Supplied parent archive differs from taskpack identity")
    history = repair / "history/source"
    source_rows = []
    for rel in ROOT_FILES:
        if (parent / rel).is_file():
            preserve(parent / rel, history / rel)
    for directory in SOURCE_DIRS:
        for path in regulars(parent / directory):
            rel = path.relative_to(parent)
            preserve(path, history / rel)
    for path in regulars(history):
        source_rows.append({"path": path.relative_to(history).as_posix(), "sha256": sha(path), "bytes": path.stat().st_size})
    revision_hash = hashlib.sha256(json.dumps(source_rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    preserve(archive, repair / "history" / archive.name)

    entries = {}
    claims = defaultdict(set)
    external = {}
    source_mapping = {r["path"]: f"{REPAIR}/history/source/{r['path']}" for r in source_rows}
    zipped = {}
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if not info.is_dir():
                zipped[info.filename] = {"sha256": hashlib.sha256(z.read(info)).hexdigest(), "bytes": info.file_size}
    differences = []
    for rel, row in sorted(zipped.items()):
        p = parent / rel
        actual = sha(p) if p.is_file() else None
        if actual != row["sha256"]:
            differences.append({"path": rel, "archive_sha256": row["sha256"], "workspace_sha256": actual,
                                "status": "workspace_changed" if actual else "missing_in_workspace"})
    selected_snapshot = []
    for row in snapshot["selected_source_file_hashes"]:
        p = parent / row["path"]
        actual = sha(p) if p.is_file() else None
        selected_snapshot.append({**row, "actual_sha256": actual, "matches_snapshot": actual == row["sha256"]})
    write(repair / "assessments/source_diff.json", {
        "schema": "closure_parent_source_difference_v1", "observed_utc": when,
        "archive_sha256": archive_hash, "archive_file_count": len(zipped),
        "archive_workspace_differences": differences, "selected_snapshot_checks": selected_snapshot,
        "actual_source_revision": "sha256:" + revision_hash, "revision_basis": "sorted path,size,sha256 of preserved parent code/config/docs/root authorities; no git revision invented",
        "source_files": source_rows, "source_files_not_in_archive": [r["path"] for r in source_rows if r["path"] not in zipped],
    })

    def add(rel, claim, original_rel=None):
        rel = str(rel).replace("\\", "/")
        original_rel = original_rel or rel
        if rel not in entries:
            path = root / rel
            original = parent / original_rel
            path.resolve().relative_to(root)
            original.resolve().relative_to(parent)
            # Recover exact receipt-linked originals omitted from the initial
            # working copy, for example the approved continuation proposal.
            if not path.exists() and original.is_file():
                preserve(original, path)
            actual = sha(path) if path.is_file() else None
            previous = sha(original) if original.is_file() else None
            zip_hash = zipped.get(original_rel, {}).get("sha256")
            status = "missing" if actual is None else ("contradiction" if previous is not None and actual != previous else
                     "present_verified" if zip_hash == actual else "recovered_verified")
            entries[rel] = {"evidence_id": rel, "path": rel, "original_path": str(original),
                            "sha256": actual, "bytes": path.stat().st_size if path.is_file() else None,
                            "status": status, "source": "original_parent_workspace",
                            "parent_workspace_sha256": previous, "parent_archive_sha256": zip_hash,
                            "observed_utc": when, "claim_ids": []}
        if claim not in entries[rel]["claim_ids"]:
            entries[rel]["claim_ids"].append(claim)
        claims[claim].add(rel)

    def add_tree(rel, claim):
        for path in regulars(parent / rel):
            add(path.relative_to(parent).as_posix(), claim)

    for row in source_rows:
        add(source_mapping[row["path"]], "historical_source_and_contract", row["path"])
    for rel in ("experiment.lock.json", "search_plan.lock.json", "baseline_receipt.json", "runs/ledger.jsonl"):
        add(rel, "historical_identity_and_terminal_cost")
    # Every retained operation's source, request, process history, reports and raw
    # logs form the operation dependency set. No extension whitelist is used.
    for directory in sorted((parent / "runs/remote").iterdir()):
        if directory.is_dir():
            add_tree(directory.relative_to(parent), "native_operation:" + directory.name)
    for rel, claim in (
        ("runs/remote_control", "historical_operation_observations"),
        ("runs/admission", "historical_admission_and_resolutions"),
        ("runs/functional_001", "original_rtl_functional"),
        ("runs/final_functional_47", "required_final_functional"),
        ("runs/reproduction", "historical_fixed_reproductions"),
        ("runs/evaluations", "historical_trial_execution"),
        ("results", "historical_reported_results"),
        ("runs/software_validation", "historical_software_validation"),
    ):
        add_tree(rel, claim)
    for path in regulars(parent / "runs/deployment"):
        if path.name != "bootstrap_payload.tar.gz":
            add(path.relative_to(parent).as_posix(), "historical_native_launch_inputs")
    for rel in ("runs/bootstrap.json", "runs/control_plane.json"):
        add(rel, "historical_native_launch_inputs")
    for path in sorted((parent / "runs").glob("*tests*.log")):
        add(path.relative_to(parent).as_posix(), "historical_software_validation")
    for path in regulars(parent / "vendor/tutorial_genus/sources"):
        add(path.relative_to(parent).as_posix(), "original_pinned_rtl")
    for rel in ("vendor/orfs_smoke/gcd.v",):
        add(rel, "historical_smoke_rtl")

    trials = []
    for path in sorted((parent / "results/trials").glob("*.json")):
        trial = jread(path)
        name = trial["run_id"]
        claim = "trial:" + name
        deps = {path.relative_to(parent).as_posix(), "experiment.lock.json", "search_plan.lock.json", "baseline_receipt.json", "runs/ledger.jsonl"}
        for key in ("synthesis_execution", "proof_execution"):
            op = (trial.get(key) or {}).get("operation_id")
            if op:
                deps |= claims["native_operation:" + op]
        for rel in deps:
            add(rel, claim)
        trials.append({"run_id": name, "role": trial.get("role"), "eligible": trial.get("eligible"),
                       "evidence_status": trial.get("evidence_status"), "preservation_status": trial.get("preservation_status"),
                       "required_paths": sorted(deps)})

    def relative(raw):
        if not isinstance(raw, str):
            return None
        value = raw.replace("\\", "/")
        tag = parent.name + "/"
        if tag in value:
            tail = value.split(tag, 1)[1]
            if tail.startswith("operations/"):
                tail = "runs/remote/" + tail[len("operations/"):]
            return source_mapping.get(tail, tail)
        if not value.startswith("/") and not re.match(r"^[A-Za-z]:/", value) and (parent / value).is_file():
            return source_mapping.get(value, value)
        return None

    bindings = []
    def walk(node, source, location="$", recurse=True):
        if isinstance(node, dict):
            if isinstance(node.get("path"), str) and re.fullmatch("[0-9a-f]{64}", str(node.get("sha256", ""))):
                raw, expected = node["path"], node["sha256"]
                rel = relative(raw)
                if rel is not None:
                    add(rel, "hash_binding:" + source, original_rel=(rel.split("history/source/", 1)[1] if "history/source/" in rel else rel))
                    actual = entries[rel]["sha256"]
                    bindings.append({"receipt": source, "field": location, "path": rel, "expected_sha256": expected,
                                     "actual_sha256": actual, "matches": actual == expected})
                else:
                    external[raw] = {"path_provenance": raw, "sha256": expected, "status": "external_dependency",
                                     "required_for": "exact native reproduction; retained evidence analysis uses corresponding raw readbacks",
                                     "preparation_mapping_required": True}
            for key, value in node.items():
                walk(value, source, location + "." + str(key))
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, source, location + "[" + str(i) + "]")
    # Follow explicit path/hash bindings from the authorities and receipts.
    json_sources = [parent / "experiment.lock.json", parent / "search_plan.lock.json", parent / "baseline_receipt.json"]
    json_sources += sorted((parent / "results/trials").glob("*.json"))
    json_sources += sorted((parent / "runs/admission").glob("*.json"))
    for rel in ("runs/functional_001", "runs/final_functional_47"):
        json_sources += [p for p in regulars(parent / rel) if p.suffix == ".json" and "obj" not in p.parts]
    for path in json_sources:
        walk(jread(path), path.relative_to(parent).as_posix())

    # Technology files remain explicit externally prepared dependencies in the
    # export even when this working directory contains the existing copies.
    for directory in (parent / "vendor/tutorial_genus/lib", parent / "vendor/tutorial_genus/lef", parent / "vendor/tutorial_genus/techlef", parent / "vendor/tutorial_genus/qrc"):
        for path in regulars(directory):
            rel = path.relative_to(parent).as_posix()
            external[rel] = {"path_provenance": str(path), "relative_mapping": rel, "sha256": sha(path),
                             "bytes": path.stat().st_size, "status": "external_dependency", "category": "technology_input",
                             "preparation_mapping_required": True}
            if rel in entries:
                entries[rel]["status"] = "external_dependency"
                entries[rel]["export_as_external"] = True
    write(repair / "assessments/historical_bindings.json", {
        "schema": "historical_explicit_path_hash_binding_check_v1", "observed_utc": when,
        "binding_count": len(bindings), "mismatches": [x for x in bindings if not x["matches"]],
        "bindings": bindings,
        "note": "Older admission snapshots can intentionally bind pre-repair source versions; mismatches are preserved for claim-specific disposition, never silently retargeted.",
    })

    # Fold the exact original phase events, including atomic search/finalize
    # transitions. No current time is used to fabricate a historical end.
    phases, errors, reservations = {}, [], {}
    events = [json.loads(x) for x in (parent / "runs/ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    for number, event in enumerate(events, 1):
        rows = [event["finished"], event["started"]] if event.get("event") == "phase_transition" else [event]
        for row in rows:
            kind = row.get("event")
            if kind == "phase_started":
                key = row.get("phase_id") or row.get("session_id") or row.get("phase")
                if key in phases:
                    errors.append("duplicate_phase:" + key)
                phases[key] = {"phase_id": key, "phase": row["phase"], "started_utc": row["started_utc"],
                               "deadline_utc": row["deadline_utc"], "allowance_s": row["allowance_s"],
                               "start_ledger_line": number, "status": "unknown"}
            elif kind == "phase_finished":
                key = row["phase_id"]
                if key not in phases or "ended_utc" in phases[key]:
                    errors.append("invalid_finish:" + key)
                    continue
                p = phases[key]
                p.update(ended_utc=row["ended_utc"], status=row["status"], end_ledger_line=number,
                         charged_s=row["ended_utc"]-p["started_utc"], accounting_basis="original_retained_phase_events")
                if p["charged_s"] < 0 or row["original_deadline_utc"] != p["deadline_utc"]:
                    errors.append("invalid_interval:" + key)
        if event.get("event") == "synthesis_reserved":
            reservations[event["attempt_id"]] = {"disposition": "unknown"}
        if event.get("event") in ("synthesis_started", "synthesis_prevented"):
            reservations[event["attempt_id"]]["disposition"] = event["event"]
        if event.get("event") == "attempt_completed":
            reservations[event["attempt_id"]]["completed"] = True
    unknown_phases = [key for key, p in phases.items() if "ended_utc" not in p]
    terminal_total = sum(p.get("charged_s", 0) for p in phases.values()) if not unknown_phases and not errors else None
    native = []
    for path in sorted((parent / "runs/remote").glob("*/state.json")):
        state = jread(path)
        native.append({"operation_id": path.parent.name, "status": state.get("status"), "ended_utc": state.get("ended_utc"),
                       "returncode": state.get("returncode"), "remaining_owned_after_termination": state.get("remaining_owned_after_termination"),
                       "cpu_seconds": state.get("cpu_user_seconds", 0)+state.get("cpu_system_seconds", 0),
                       "elapsed_seconds": state.get("elapsed_seconds"), "path": path.relative_to(parent).as_posix(),
                       "fresh_process_liveness": "not_observed_by_this_offline_recovery"})
    costs = {"schema": "historical_terminal_cost_recovery_v1", "observed_utc": when,
             "ledger": {"path": "runs/ledger.jsonl", "sha256": sha(parent / "runs/ledger.jsonl"), "event_count": len(events)},
             "phases": list(phases.values()), "unknown_phases": unknown_phases, "errors": errors,
             "terminal_total_charged_s": terminal_total, "admission_charged_s": sum(p.get("charged_s", 0) for p in phases.values() if p["phase"] == "admission"),
             "summary_snapshot_charged_s": snapshot["historical_cost_snapshot"]["charged_s"],
             "post_summary_snapshot_charged_s": terminal_total-snapshot["historical_cost_snapshot"]["charged_s"] if terminal_total is not None else None,
             "native_cpu_seconds_observed_sum": sum(n["cpu_seconds"] for n in native),
             "native_cpu_scope": "each unique retained operation state once; nested breakdown only, not added to wall phase totals",
             "known_native_operations": native, "search_reservations": reservations,
             "budget_terminal_status": "closed_verified" if terminal_total is not None else "evidence_incomplete"}
    write(repair / "assessments/historical_costs.json", costs)

    invalid = []
    for name in INVALID:
        rel = f"runs/remote/{name}_syn/native/design_rules.rpt"
        txt = (parent / rel).read_text(encoding="utf-8") if (parent / rel).is_file() else ""
        headers = re.findall(r"^Max_.*$", txt, re.M)
        invalid.append({"run_id": name, "trial_path": f"results/trials/{name}.json", "trial_sha256": sha(parent / f"results/trials/{name}.json"),
                        "report_path": rel, "report_sha256": sha(parent / rel) if txt else None, "report_headers_observed": headers,
                        "completion_marker_present": (parent / f"runs/remote/{name}_syn/native/native_complete.txt").is_file(),
                        "scope": "C0 raw observation only; repaired parser assessment is C2", "original_receipt_unchanged": True})
    write(repair / "assessments/invalid_raw_recovery.json", {"observed_utc": when, "runs": invalid})
    # Inventory the archive as immutable parent evidence after checking its ID.
    archive_rel = f"{REPAIR}/history/{archive.name}"
    entries[archive_rel] = {"evidence_id": archive_rel, "path": archive_rel, "original_path": str(archive), "sha256": archive_hash,
                            "bytes": archive.stat().st_size, "status": "present_verified", "source": "supplied_parent_archive",
                            "observed_utc": when, "claim_ids": ["parent_archive_identity"]}
    claims["parent_archive_identity"].add(archive_rel)
    dependency_index = {"schema": "closure_historical_dependency_index_v1", "observed_utc": when,
                        "claims": [{"claim_id": key, "required_paths": sorted(value)} for key, value in sorted(claims.items())],
                        "trial_dependencies": trials, "external_dependencies": list(external.values()),
                        "historical_source_path_map": source_mapping,
                        "original_path_prefixes": [str(parent), "/mnt/d/Cadence_projects/" + parent.name,
                                                   "/user/stud/fall25/sh4801/codex-runs/" + parent.name,
                                                   "/homes/user/stud/fall25/sh4801/codex-runs/" + parent.name],
                        "native_operation_path_rewrite": {"original_prefix": "operations/", "artifact_prefix": "runs/remote/"},
                        "excluded_original_transport": [{"path": "runs/deployment/bootstrap_payload.tar.gz", "reason": "redundant transport archive; original extracted source/technology identities retained; do not duplicate bundled technology in evidence payload"}],
                        "publication_dependencies_not_yet_required": True}
    write(repair / "assessments/historical_dependencies.json", dependency_index)
    inventory = {"schema": "closure_historical_evidence_inventory_v1", "observed_utc": when,
                 "scope": "named SHA256 parent only; original bytes copied to isolated repair root",
                 "entries": [entries[k] for k in sorted(entries)], "status_counts": dict(Counter(e["status"] for e in entries.values())),
                 "sha256_scope": "parent and claim dependencies explicitly requested by closure contract, no unrelated audit",
                 "missing_or_contradictory": [e for e in entries.values() if e["status"] in ("missing", "contradiction")],
                 "binding_mismatch_count": sum(not b["matches"] for b in bindings)}
    write(repair / "evidence_inventory.json", inventory)
    write(repair / "assessments/historical_evidence_inventory.json", {"schema": "inventory_pointer_v1", "path": f"{REPAIR}/evidence_inventory.json", "sha256": sha(repair / "evidence_inventory.json"), "status_counts": inventory["status_counts"]})
    write(repair / "parent.json", {"schema": "closure_parent_binding_v1", "observed_utc": when, "parent_archive": {"path": archive_rel, "sha256": archive_hash, "bytes": archive.stat().st_size},
                                 "original_protocol": snapshot["protocol"], "experiment_hash": snapshot["experiment_hash"], "search_plan_hash": snapshot["search_plan_hash"],
                                 "actual_source_revision": "sha256:" + revision_hash, "historical_source_snapshot": f"{REPAIR}/history/source",
                                 "original_ledger_sha256": sha(parent / "runs/ledger.jsonl"), "recovery_python": platform.python_version(),
                                 "recovery_implementation": {"path": "tools/closure_recover.py", "sha256": sha(Path(__file__))}})
    print(json.dumps({"inventory_entries": len(entries), "status_counts": inventory["status_counts"], "binding_mismatches": inventory["binding_mismatch_count"],
                      "archive_workspace_differences": differences, "historical_total_charged_s": terminal_total, "unknown_phases": unknown_phases,
                      "new_native_launches": 0, "out": str(repair)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
