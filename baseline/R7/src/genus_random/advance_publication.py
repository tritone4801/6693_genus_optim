"""One-process v3 publication: transport, external commit, exchange, then observed promotion."""
from pathlib import Path
import hashlib
import io
import contextlib
import os
import json
import math
import shutil
import time
import zipfile

from .advance_evidence import sha, ref, relative, finite
from .advance_export import (SCHEMA, PUBLICATION, COMMIT, EXCHANGE, prepare_advance_export,
                             audit_export_v3, budget_report, load, public, implementation_identity, _extract)
from .closure_budget import ClosureBudget, phase_spec
from .ledger import atomic_json, FileLock, _sync_directory
from .packaging import build_payload
from .recovery_publication import _write_transport, _atomic_bytes, _guard
from .cadpc_protocol import publication_tail
from .deadlines import deadline_scope, check_deadline, tighten_deadline


def _same(reference, path):
    if sha(path) != reference.get("sha256") or Path(path).stat().st_size != reference.get("bytes"):
        raise ValueError("Exact published object changed: " + str(path))


def unpack_delivery(bundle, output, *, input_format="auto", transport_commit=None):
    """Only declared ZIP members; exchange never needs an original current pointer."""
    bundle = Path(bundle); output = Path(output)
    if input_format not in {"auto", "transport", "exchange"}: raise ValueError("Unknown delivery input format")
    with zipfile.ZipFile(bundle) as archive:
        names = archive.namelist()
    exchange = input_format == "exchange" or (input_format == "auto" and "transport_commit.json" in names)
    if exchange:
        with zipfile.ZipFile(bundle) as archive:
            if archive.testzip() is not None: raise ValueError("Exchange CRC mismatch")
            raw = archive.read("transport_commit.json"); commit = json.loads(raw)
            name = relative(commit["transport"]["path"])
            if len(names) != 3 or set(names) != {name, "transport_commit.json", "README_ZH.md"}:
                raise ValueError("Exchange member set is not the minimal declared portable handoff")
        _extract(bundle, output / "exchange")
        transport = output / "exchange" / name; commit_path = output / "exchange/transport_commit.json"
        if transport_commit is not None and Path(transport_commit).read_bytes() != raw:
            raise ValueError("Explicit commit contradicts exchange commit")
        _same(commit["transport"], transport)
    else:
        transport = bundle; commit_path = Path(transport_commit) if transport_commit is not None else None
    directory = output / "canonical"; _extract(transport, directory)
    return {"directory": directory, "transport": transport, "commit": commit_path,
            "exchange": bundle if exchange else None}


def write_candidate(directory, payload, *, repair_root, validation, deadline_utc):
    directory = Path(directory); repair = Path(repair_root); _guard(deadline_utc)
    source = Path(validation["_source_root"]); manifest = load(source / "evidence_manifest.json")
    if manifest.get("schema") != SCHEMA or validation.get("artifact_closure_valid") is not True:
        raise ValueError("Current v3 fully verified payload required")
    envelope = load(repair / "envelope.json")
    required = [p["phase_id"] for p in envelope["phases"]]
    budget = budget_report(repair / "envelope.json", repair / "ledger.jsonl", repair / "publication_ledger.jsonl", required=required)
    owners = [(pid, row) for pid, row in budget["phases"].items() if phase_spec(envelope, pid)["role"] == "publication"]
    if len(owners) != 1: raise ValueError("Exactly one frozen publication owner required")
    pid, row = owners[0]
    reserve = publication_tail(envelope)
    if row.get("conservative_tail_charge_s") != reserve or row["status"] != "sealed_for_publication":
        raise ValueError("Closed v3 checkpoint with the exact protocol's inside-phase reserve required")
    target = directory / "publication_ledger.jsonl"
    if target.exists() or (directory / "publication.json").exists(): raise ValueError("Immutable candidate already exists")
    shutil.copy2(repair / "publication_ledger.jsonl", target)
    sidecar = {"schema": PUBLICATION, "status": "candidate_verified", "delivery_status": "candidate_verified",
               "phase_id": pid, "checkpoint_utc": row["ended_utc"],
               "tail_deadline_utc": min(row["ended_utc"] + reserve, row["original_deadline_utc"]),
               "manifest_sha256": payload["manifest_sha256"], "payload": {"path": "evidence_payload.zip", "sha256": payload["sha256"], "bytes": payload["bytes"]},
               "parent_sha256": manifest["parent"]["sha256"],
               "scientific_ledger": ref(repair / "ledger.jsonl", repair.parent.parent),
               "publication_ledger": {"path": target.name, "sha256": sha(target), "bytes": target.stat().st_size},
               "cost": {k: row.get(k, 0) for k in ("measured_elapsed_s", "prestart_measured_charge_s", "conservative_tail_charge_s", "charged_s")},
               "validation": {"artifact_closure_valid": True, "manifest_sha256": validation["manifest_sha256"],
                              "verification_implementation": validation["verification_implementation"]},
               "statuses": validation["statuses"], "created_utc": time.time()}
    atomic_json(directory / "publication.json", sidecar); _guard(deadline_utc)
    return sidecar


def validate_candidate(directory, report, manifest):
    directory = Path(directory); value = load(directory / "publication.json")
    if value.get("schema") != PUBLICATION or value.get("status") != "candidate_verified" or value.get("delivery_status") != "candidate_verified":
        raise ValueError("Sidecar may only declare the verified candidate, not its future publication")
    _same(value["payload"], directory / "evidence_payload.zip")
    _same(value["publication_ledger"], directory / "publication_ledger.jsonl")
    if value["manifest_sha256"] != report["manifest_sha256"] or value["parent_sha256"] != manifest["parent"]["sha256"]:
        raise ValueError("Candidate describes different manifest/parent")
    entries = {r["path"]: r for r in manifest["entries"]}
    tested = value["validation"]["verification_implementation"]
    if not tested or not all(entries.get(k, {}).get("sha256") == v for k, v in tested.items()):
        raise ValueError("Original publication validator must bind actual archived source bytes")
    source = Path(report["_source_root"]); repair = source / relative(manifest["repair_root"])
    if value["scientific_ledger"].get("path") != manifest["repair_root"] + "/ledger.jsonl":
        raise ValueError("Scientific ledger path differs")
    _same(value["scientific_ledger"], repair / "ledger.jsonl")
    envelope = load(repair / "envelope.json")
    budget = budget_report(repair / "envelope.json", repair / "ledger.jsonl", directory / "publication_ledger.jsonl", required=[p["phase_id"] for p in envelope["phases"]])
    row = budget["phases"][value["phase_id"]]
    reserve = publication_tail(envelope)
    if phase_spec(envelope, value["phase_id"])["role"] != "publication" or row.get("status") != "sealed_for_publication" or row.get("conservative_tail_charge_s") != reserve:
        raise ValueError("Candidate publication owner/reserve invalid")
    if value["checkpoint_utc"] != row["ended_utc"] or value["tail_deadline_utc"] != min(row["ended_utc"] + reserve, row["original_deadline_utc"]):
        raise ValueError("Candidate deadline/checkpoint differs")
    if value["cost"] != {k: row.get(k, 0) for k in ("measured_elapsed_s", "prestart_measured_charge_s", "conservative_tail_charge_s", "charged_s")}:
        raise ValueError("Measured/prestart/reserved cost differs from actual ledger")
    # payload_audit has already freshly checked all immutable bytes and either
    # reparsed science or used a process-local exact-archive/source/PDK cache.
    statuses = dict(report['statuses'])
    if value["statuses"] != report["statuses"] or value["statuses"] != statuses:
        raise ValueError("Saved science labels differ from raw re-evaluation")
    return {"sidecar": value, "budget": budget, "statuses": statuses}


def validate_transport_commit(transport, commit_path, sidecar, *, exchange=None,
                              promotion_observation=None, expected_statuses=None):
    transport = Path(transport)
    if commit_path is None: raise FileNotFoundError("New v3 transport requires its actual external commit")
    commit_path = Path(commit_path); value = load(commit_path)
    if value.get("schema") != COMMIT or value.get("status") != "committed": raise ValueError("Actual v3 commit required")
    if value["transport"].get("path") != transport.name: raise ValueError("Transport name/commit differs")
    _same(value["transport"], transport)
    with zipfile.ZipFile(transport) as archive:
        if archive.testzip() is not None: raise ValueError("Canonical transport CRC failed")
        for key in ("publication", "publication_ledger", "full_payload_audit", "final_audit"):
            reference = value[key]
            if hashlib.sha256(archive.read(relative(reference["member"]))).hexdigest() != reference["sha256"]:
                raise ValueError("Commit member changed: " + key)
        if json.loads(archive.read(value["publication"]["member"])) != sidecar: raise ValueError("Commit sidecar mismatch")
        audit = json.loads(archive.read(value["final_audit"]["member"]))
        if audit.get("status") != "candidate_verified" or audit.get("artifact_closure_valid") is not True:
            raise ValueError("Actual final audit missing")
        if expected_statuses is not None and audit.get("statuses") != expected_statuses: raise ValueError("Final audit science status differs")
    for key, expected in (("payload_sha256", sidecar["payload"]["sha256"]), ("manifest_sha256", sidecar["manifest_sha256"]),
                          ("checkpoint_utc", sidecar["checkpoint_utc"]), ("tail_deadline_utc", sidecar["tail_deadline_utc"])):
        if value.get(key) != expected: raise ValueError("Commit candidate binding differs: " + key)
    if value["publication_ledger"]["sha256"] != sidecar["publication_ledger"]["sha256"]: raise ValueError("Commit ledger differs")
    observed = value["transport_observations"]
    if observed.get("sha256") != value["transport"]["sha256"] or observed.get("bytes") != value["transport"]["bytes"]:
        raise ValueError("Canonical observed identity differs")
    times = [value["checkpoint_utc"], observed["closed_utc"], observed["crc_completed_utc"], observed["sha256_completed_utc"], value["commit_prepared_utc"], value["tail_deadline_utc"]]
    if not all(finite(v) for v in times) or times != sorted(times): raise ValueError("Canonical completion late/invalid")
    result = {"transport_status": "committed", "promotion_status": "not_supplied", "transport_sha256": sha(transport), "commit_sha256": sha(commit_path), "exchange_status": "not_supplied"}
    if exchange is not None:
        exchange = Path(exchange)
        with zipfile.ZipFile(exchange) as archive:
            if archive.testzip() is not None or len(archive.namelist()) != 3 or set(archive.namelist()) != {transport.name, "transport_commit.json", "README_ZH.md"}:
                raise ValueError("Exchange CRC/member set differs")
            if hashlib.sha256(archive.read(transport.name)).hexdigest() != result["transport_sha256"] or archive.read("transport_commit.json") != commit_path.read_bytes():
                raise ValueError("Exchange contains foreign transport/commit")
        result.update(exchange_status="committed", exchange_sha256=sha(exchange))
    if promotion_observation is not None:
        observation_path = Path(promotion_observation)
        if (observation_path.parent / "publication_failure.json").is_file(): raise ValueError("Publisher recorded failure")
        observation = load(observation_path)
        if (observation.get("schema") != "advance_promotion_observation_v3" or observation.get("status") != "published"
                or observation.get("transport_sha256") != result["transport_sha256"] or observation.get("commit_sha256") != result["commit_sha256"]
                or (exchange is not None and observation.get("exchange_sha256") != result["exchange_sha256"])):
            raise ValueError("Promotion observation belongs to another delivery")
        times = [value["commit_prepared_utc"], observation["commit_persisted_observed_utc"], observation["exchange_completed_observed_utc"], observation["pointer_observed_utc"], observation["observation_prepared_utc"], value["tail_deadline_utc"]]
        if not all(finite(v) for v in times) or times != sorted(times) or observation.get("pointer_readback_matched") is not True:
            raise ValueError("Promotion not observed complete within original tail")
        result["promotion_status"] = "observed_timely"
    return result


def _nested_capacity(parent):
    """Unique archive DAG metadata; no duplicated R1 expansion estimate."""
    seen = set(); total = 0
    def visit(raw):
        nonlocal total
        key = hashlib.sha256(raw).hexdigest()
        if key in seen: return
        seen.add(key)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            for item in archive.infolist():
                total += item.file_size
                if item.filename.endswith(".zip"):
                    visit(archive.read(item))
    visit(Path(parent).read_bytes())
    return {"unique_archive_count": len(seen), "unique_nested_uncompressed_bytes": total}


def _promote(pointer, output, transport, commit, exchange, times, deadline, clock):
    pointer = Path(pointer); output = Path(output)
    pointer.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(pointer.with_name("." + pointer.name + ".lock")):
        before = pointer.read_bytes() if pointer.exists() else None
        replaced = False
        try:
            _guard(deadline, clock, margin=1)
            value = {"schema": "advance_current_v3", "status": "published",
                     "transport": {"path": str(transport), "sha256": sha(transport)},
                     "transport_commit": {"path": str(commit), "sha256": sha(commit)},
                     "exchange": {"path": str(exchange), "sha256": sha(exchange)}, "prepared_utc": clock()}
            atomic_json(pointer, value); replaced = True; _guard(deadline, clock)
            readback = load(pointer)
            if readback != value: raise ValueError("Actual pointer readback differs")
            observation = {"schema": "advance_promotion_observation_v3", "status": "published",
                           "transport_sha256": value["transport"]["sha256"], "commit_sha256": value["transport_commit"]["sha256"],
                           "exchange_sha256": value["exchange"]["sha256"], "pointer_sha256": sha(pointer),
                           **times, "pointer_observed_utc": clock(), "pointer_readback_matched": True,
                           "observation_prepared_utc": clock(), "tail_deadline_utc": deadline,
                           "durability_boundary": "OS accepted file fsync, atomic replace and POSIX directory fsync; no power-loss/reboot test"}
            atomic_json(output / "publisher_promotion_observation.json", observation); _guard(deadline, clock)
            if load(output / "publisher_promotion_observation.json") != observation: raise ValueError("Promotion observation readback differs")
            return {**observation,'_previous_pointer_bytes':before,'_promoted_pointer_sha256':sha(pointer)}
        except Exception:
            try:
                replaced=replaced or (pointer.read_bytes()!=before if pointer.exists() else before is not None)
            except OSError:replaced=True
            rollback = {"attempted": replaced, "previous_pointer_existed": before is not None, "restored_observed": not replaced}
            if replaced:
                try:
                    if before is None: pointer.unlink(); _sync_directory(pointer.parent)
                    else: _atomic_bytes(pointer, before)
                    rollback["restored_observed"] = pointer.read_bytes() == before if before is not None else not pointer.exists()
                except Exception as failure:
                    rollback.update(restored_observed=False, error=repr(failure))
            atomic_json(output / "pointer_rollback_observation.json", {**rollback, "observed_utc": time.time()})
            raise


def publish_advance(root, *, repair_root, parent_bundle, technology_root, output_dir, current_pointer,
                    status_paths, science_context=None, readiness_claims=None, parent_commit=None,
                    parent_promotion=None, clock=time.time):
    budget=ClosureBudget(repair_root,clock=clock)
    owners=[p['phase_id'] for p in budget.envelope['phases'] if p['role']=='publication']
    if len(owners)!=1:raise ValueError('Exactly one publication owner required')
    phase=budget.active(owners[0])
    deadline=min(phase['original_deadline_utc'],time.time()+budget.remaining(owners[0]))
    with deadline_scope(deadline):
        return _publish_advance(root,repair_root=repair_root,parent_bundle=parent_bundle,
            technology_root=technology_root,output_dir=output_dir,current_pointer=current_pointer,
            status_paths=status_paths,science_context=science_context,readiness_claims=readiness_claims,
            parent_commit=parent_commit,parent_promotion=parent_promotion,clock=clock)


def _publish_advance(root, *, repair_root, parent_bundle, technology_root, output_dir, current_pointer,
                    status_paths, science_context=None, readiness_claims=None, parent_commit=None,
                    parent_promotion=None, clock=time.time):
    wall_clock=clock
    root = Path(root).resolve(); repair = Path(repair_root).resolve(); output = Path(output_dir).resolve()
    if output.exists() or not output.is_relative_to(root): raise ValueError("Unique new controller-local publication output required")
    budget = ClosureBudget(repair, clock=clock)
    if budget.envelope.get("schema") != "sha256_execution_budget_v3": raise ValueError("Legacy execution is read-only")
    owners = [p["phase_id"] for p in budget.envelope["phases"] if p["role"] == "publication"]
    if len(owners) != 1: raise ValueError("Exactly one publication owner required")
    pid = owners[0]; phase = budget.active(pid); reserve = budget.reserve_s(pid)
    if reserve != publication_tail(budget.envelope) or budget.remaining(pid) <= reserve:
        raise ValueError("Exact protocol publication tail unavailable")
    preseal_deadline=min(phase['original_deadline_utc'],clock()+budget.remaining(pid))-reserve
    with deadline_scope(preseal_deadline):
        capacity = _nested_capacity(parent_bundle)
        current = sum(p.stat().st_size for name in ("src", "tools", "flow", "config", "docs", "tests", "verification", "repair") for p in (root / name).rglob("*") if p.is_file())
    capacity.update(required_peak_bytes=3 * capacity["unique_nested_uncompressed_bytes"] + 8 * Path(parent_bundle).stat().st_size + 4 * current + 1073741824,
                    filesystem_free_bytes=shutil.disk_usage(root).free, controller_quota_status="unknown; actual writes/sync/readback required")
    if capacity["filesystem_free_bytes"] < capacity["required_peak_bytes"]: raise ValueError("Controller assembly headroom insufficient")
    output.mkdir(parents=True); work = output / "work"; work.mkdir(); sealed = False; deadline = None; promoted=None
    try:
        atomic_json(output / "controller_capacity_observation.json", capacity)
        before = min(phase["original_deadline_utc"], clock() + budget.remaining(pid)) - reserve
        with deadline_scope(before):
            prepare_advance_export(root, work / "payload", repair_root=repair, parent_bundle=parent_bundle, status_paths=status_paths,
                                   science_context=science_context, readiness_claims=readiness_claims, parent_commit=parent_commit, parent_promotion=parent_promotion)
        payload = build_payload(work / "payload", output / "evidence_payload.zip", deadline_utc=before)
        began = clock(); validation = audit_export_v3(bundle=payload["path"], scope="payload", offline=True, technology_root=technology_root, out=work / "full_payload_audit",deadline_utc=before)
        elapsed = clock() - began
        if not validation.get("artifact_closure_valid"): raise ValueError("Full declared semantic evidence audit failed")
        began = clock(); probe = audit_export_v3(bundle=payload["path"], scope="payload", offline=True, technology_root=technology_root,
                                                out=work / "live_probe", validated_payload=validation,deadline_utc=before)
        probe_elapsed = clock() - began
        # Probe measures integrity; allow conservatively for three output objects, commit and promotion.
        estimated_tail = 3 * probe_elapsed + 20
        if not probe.get("semantic_validation_reused") or estimated_tail >= reserve or implementation_identity() != validation["verification_implementation"]:
            raise ValueError("Complete transport/commit/exchange/promotion tail cannot fit frozen reserve")
        _guard(before, clock)
        budget.record(pid, {"event": "payload_semantically_verified", "payload_sha256": payload["sha256"], "full_semantic_elapsed_s": elapsed,
                            "integrity_probe_elapsed_s": probe_elapsed, "estimated_complete_tail_s": estimated_tail})
        terminal = budget.finish(pid, "sealed_for_publication", {"payload_sha256": payload["sha256"]}, publication_commit=True); sealed = True
        deadline = min(terminal["ended_utc"] + reserve, terminal["original_deadline_utc"])
        tighten_deadline(deadline)
        monotonic_deadline=min(terminal['ended_monotonic']+reserve,phase['original_deadline_monotonic'])
        def checked_clock():
            if time.monotonic()>=monotonic_deadline:raise TimeoutError('Original boot-scoped publication tail exhausted')
            return wall_clock()
        clock=checked_clock
        sidecar = write_candidate(output, payload, repair_root=repair, validation=validation, deadline_utc=deadline)
        checked = audit_export_v3(bundle=payload["path"], scope="payload", offline=True, technology_root=technology_root,
                                  out=work / "sealed_integrity", validated_payload=probe,deadline_utc=deadline)
        if not checked.get("artifact_closure_valid") or not checked.get("semantic_validation_reused"): raise ValueError("Sealed payload integrity failed")
        manifest = load(Path(checked["_source_root"]) / "evidence_manifest.json")
        candidate = validate_candidate(output, checked, manifest)
        from .decision_brief import build_decision_brief
        decision_brief=build_decision_brief(output,candidate['statuses'],candidate['budget'],
            source_root=Path(checked['_source_root']),manifest=manifest,deadline_utc=deadline)
        final = {"schema": "advance_final_candidate_audit_v3", "status": "candidate_verified", "artifact_closure_valid": True,
                 "statuses": candidate["statuses"], "budget": candidate["budget"], "payload_sha256": payload["sha256"],
                 "manifest_sha256": payload["manifest_sha256"], "verification_implementation": validation["verification_implementation"],
                 "observed_utc": clock(), "full_semantic_elapsed_s": elapsed, "cached_integrity_probe_elapsed_s": probe_elapsed}
        atomic_json(output / "final_delivery_audit.json", final)
        shutil.copy2(work / "full_payload_audit/audit.json", output / "full_payload_audit.json")
        (output / "README_ZH.md").write_text("# R3 canonical transport\n\n完整消费需外部 transport_commit.json；推荐使用包含二者的 exchange。科学状态与交付状态分别报告。\n", encoding="utf-8")
        members = {"evidence_payload.zip": output / "evidence_payload.zip", "publication.json": output / "publication.json",
                   "publication_ledger.jsonl": output / "publication_ledger.jsonl", "audit/final_delivery_audit.json": output / "final_delivery_audit.json",
                   "audit/full_payload_audit.json": output / "full_payload_audit.json", "README_ZH.md": output / "README_ZH.md"}
        protocol = budget.envelope["protocol_id"]
        transport, observations = _write_transport(output, members, protocol + "_TRANSPORT.zip", deadline, clock)
        commit = {"schema": COMMIT, "status": "committed", "transport": {"path": transport.name, "sha256": observations["sha256"], "bytes": observations["bytes"]},
                  "payload_sha256": payload["sha256"], "manifest_sha256": payload["manifest_sha256"], "checkpoint_utc": terminal["ended_utc"],
                  "tail_deadline_utc": deadline, "transport_observations": observations, "commit_prepared_utc": clock(),
                  **{key: {"member": member, "sha256": sha(members[member])} for key, member in
                     (("publication", "publication.json"), ("publication_ledger", "publication_ledger.jsonl"), ("final_audit", "audit/final_delivery_audit.json"), ("full_payload_audit", "audit/full_payload_audit.json"))}}
        commit_path = output / "transport_commit.json"; _guard(deadline, clock); atomic_json(commit_path, commit)
        commit_observed = clock(); _guard(deadline, clock)
        if load(commit_path) != commit: raise ValueError("Commit readback differs")
        validate_transport_commit(transport, commit_path, sidecar, expected_statuses=candidate["statuses"])
        exchange_readme = output / "EXCHANGE_README_ZH.md"
        exchange_readme.write_text("# Portable exchange\n\n使用公开 audit-export --input-format exchange --offline。仅此 exchange 和显式技术目录即可消费；promotion observation 可选且位于包外。\n", encoding="utf-8")
        exchange, exchange_observations = _write_transport(output, {transport.name: transport, "transport_commit.json": commit_path, "README_ZH.md": exchange_readme}, protocol + "_EXCHANGE.zip", deadline, clock)
        validate_transport_commit(transport, commit_path, sidecar, exchange=exchange, expected_statuses=candidate["statuses"])
        # Actual public CLI entry in a clean directory, in this verified live
        # process. No disk token restores semantic trust and no new process
        # is misrepresented as having replayed the entire history in 120s.
        relocated = output / 'relocated_portable'; relocated.mkdir()
        moved_exchange = relocated / exchange.name
        with exchange.open('rb') as src, moved_exchange.open('xb') as dst:
            shutil.copyfileobj(src,dst,1024*1024); dst.flush(); os.fsync(dst.fileno())
        _sync_directory(relocated); _guard(deadline,clock)
        if sha(moved_exchange) != sha(exchange): raise ValueError('Relocated exchange bytes changed')
        argv = ['audit-export','--bundle',str(moved_exchange),'--input-format','exchange','--scope','delivery','--offline','--out',str(relocated/'consumer')]
        if technology_root is not None: argv += ['--technology-root',str(technology_root)]
        from .__main__ import main
        captured=io.StringIO(); cli_started=clock()
        with contextlib.redirect_stdout(captured): code=main(argv)
        cli_ended=clock(); relocated_result=load(relocated/'consumer/audit.json')
        if code not in (0,2) or not relocated_result.get('artifact_closure_valid') or relocated_result.get('delivery',{}).get('exchange_status')!='committed':
            raise ValueError('Actual public CLI relocated exchange validation failed')
        atomic_json(output/'portable_cli_observation.json',{'schema':'same_process_public_cli_observation_v3','argv':argv,
            'pid':os.getpid(),'started_utc':cli_started,'ended_utc':cli_ended,'returncode':code,
            'artifact_closure_valid':True,'semantic_validation_reused':relocated_result.get('semantic_validation_reused',False),
            'new_process_full_replay_repeated':False,'exchange_sha256':sha(moved_exchange)})
        _guard(deadline,clock)
        observed = _promote(current_pointer, output, transport, commit_path, exchange,
                            {"commit_persisted_observed_utc": commit_observed, "exchange_completed_observed_utc": clock()}, deadline, clock)
        promoted=observed
        _guard(deadline, clock)
        ready = (candidate['statuses'].get('overall_status') == 'fixed_validation_complete'
                 and candidate['statuses'].get('software_admission_status') == 'passed'
                 and candidate['statuses'].get('resource_gate_status') == 'ready'
                 and candidate['statuses'].get('technology_qualification_status') in {'qualified_equivalent','qualified_revised'}
                 and candidate['statuses'].get('baseline_admission') == 'passed')
        return {"status": "published", "transport": str(transport), "transport_commit": str(commit_path), "exchange": str(exchange),
                "publication_owner": {"phase_id": pid, "repair_root": str(repair)}, "readiness_eligible": ready,
                "validated_status_documents":manifest['status_documents'],
                "validated_model_id":validation['science_facts']['model'].get('model_id'),
                "validated_science_context":manifest.get('science_context'),
                "decision_brief":str(decision_brief),
                "promotion_observation": str(output / "publisher_promotion_observation.json"), "tail_deadline_utc": deadline,
                "statuses": {**candidate["statuses"], "transport_status": "committed", "promotion_status": "observed_timely"},
                "full_semantic_elapsed_s": elapsed, "tail_actual_observed_s": clock() - terminal["ended_utc"], "conservative_tail_charge_s": reserve}
    except Exception as error:
        if promoted is not None:
            pointer=Path(current_pointer);restored=False;rollback_error=None
            try:
                with FileLock(pointer.with_name('.'+pointer.name+'.lock')):
                    if pointer.exists() and sha(pointer)==promoted['_promoted_pointer_sha256']:
                        previous=promoted['_previous_pointer_bytes']
                        if previous is None:pointer.unlink();_sync_directory(pointer.parent)
                        else:_atomic_bytes(pointer,previous)
                        restored=pointer.read_bytes()==previous if previous is not None else not pointer.exists()
                    else:rollback_error='Pointer changed by another actor; not overwritten'
            except Exception as rollback_failure:rollback_error=repr(rollback_failure)
            atomic_json(output/'pointer_rollback_observation.json',{'attempted':True,'restored_observed':restored,
                'error':rollback_error,'observed_utc':wall_clock(),'reason':'Failure after promotion before publisher return'})
        rollback = load(output / "pointer_rollback_observation.json") if (output / "pointer_rollback_observation.json").is_file() else None
        atomic_json(output / "publication_failure.json", {"status": "publication_failed", "reason": repr(error), "observed_utc": wall_clock(),
                    "checkpoint_closed": sealed, "transport_exists": any(output.glob("*_TRANSPORT.zip")), "commit_exists": (output / "transport_commit.json").is_file(),
                    "exchange_exists": any(output.glob("*_EXCHANGE.zip")), "rollback_observation": rollback, "phase_reopened": False,
                    "actual_overrun_s": max(0, wall_clock() - deadline) if deadline is not None else 0,
                    "actual_monotonic_overrun_s":max(0,time.monotonic()-monotonic_deadline) if sealed else 0})
        raise
