"""v3 offline consumers. Exact archives, current raw science, and delivery are separate claims."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import secrets
import re
import shutil
import time
import zipfile
from functools import wraps

from .advance_evidence import EvidenceResolver, relative, sha, ref
from .ledger import Ledger, atomic_json
from .closure_budget import ClosureBudget, phase_spec, validate_budget_records
from .recovery_export import implementation_identity
from .deadlines import check_deadline, deadline_scope
from .cadpc_protocol import is_random, RANDOM as CADPC_RANDOM, NATIVE as CADPC_NATIVE, repair_cost_binding

SCHEMA = "advance_evidence_manifest_v3"
PUBLICATION = "advance_publication_v3"
COMMIT = "advance_transport_commit_v3"
EXCHANGE = "advance_exchange_v3"
CLAIMS = "sha256_readiness_claims_v3"
REQUIRED_CLAIMS = {"task_contract", "model", "fixed", "functional", "budget", "deployment", "plan", "resource"}
_CACHE = {}
_PARENTS = {}
_ARCHIVES = {}
MAX_MEMBER = 1024 * 1024 * 1024


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _guard(deadline=None):
    check_deadline(deadline)
    if deadline is not None and time.time() >= deadline:
        raise TimeoutError("Original readiness/publication owner deadline exhausted")


def _extract(archive, target, *, deadline=None, selected=None):
    """Finite safe archive read; symlinks/duplicates/traversal are never materialized."""
    target = Path(target); target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as source:
        names = set()
        for info in source.infolist():
            _guard(deadline)
            key = relative(info.filename.rstrip("/"))
            if key in names or (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Duplicate or symlink archive member")
            names.add(key)
            if info.is_dir() or (selected is not None and key not in selected):
                continue
            if info.file_size > MAX_MEMBER:
                raise ValueError("Declared member exceeds bounded consumer limit")
            destination = target / key
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source.open(info) as src, destination.open("xb") as dst:
                while data := src.read(1024 * 1024):
                    _guard(deadline); dst.write(data)
        if selected is not None and not set(selected) <= names:
            raise FileNotFoundError("Required archive member missing")


def _parent_binding(value):
    return {"file_name": value.get("file_name", value.get("archive_name")),
            "bytes": value.get("bytes", value.get("archive_bytes")),
            "sha256": value.get("sha256", value.get("archive_sha256")),
            "payload_sha256": value["payload_sha256"], "manifest_sha256": value["manifest_sha256"]}


def budget_report(envelope_path, scientific_ledger, publication_ledger=None, *, required=None):
    envelope = load(envelope_path)
    events = Ledger(scientific_ledger).events()
    if publication_ledger is not None:
        events += Ledger(publication_ledger).events()
    rows = validate_budget_records(envelope, events, envelope_sha256=sha(envelope_path), require_terminal=True)
    if required and not set(required) <= set(rows):
        raise ValueError("Required owner is absent; absence is not a skip")
    if envelope.get("schema") == "sha256_execution_budget_v3":
        caps = {g["group_id"]: g["wall_cap_s"] for g in envelope["groups"]}
        total = envelope["total_wall_cap_s"]
    else:
        caps = envelope["group_caps_s"]; total = envelope["total_cap_s"]
    groups = {key: 0.0 for key in caps}
    for pid, row in rows.items():
        groups[phase_spec(envelope, pid)["budget_group"]] += row["charged_s"]
        if row["charged_s"] > row["allowance_s"] or row.get("overrun_s", 0) > 0:
            raise ValueError("Owner budget exceeded")
    if any(groups[k] > caps[k] for k in groups) or sum(groups.values()) > total:
        raise ValueError("Group/global budget exceeded")
    return {"status": "closed_verified", "phases": rows, "groups_charged_s": groups,
            **{key: sum(row.get(key, 0) for row in rows.values()) for key in
               ("charged_s", "measured_elapsed_s", "prestart_measured_charge_s", "conservative_tail_charge_s")}}


def prepare_advance_export(root, staging_dir, *, repair_root, parent_bundle, status_paths,
                           science_context=None, readiness_claims=None, parent_commit=None,
                           parent_promotion=None, embed_parent=True):
    root = Path(root).resolve(); repair = Path(repair_root).resolve(); stage = Path(staging_dir).resolve()
    if not repair.is_relative_to(root) or stage.exists() or stage.is_relative_to(repair):
        raise ValueError("New separate staging and current repair inside root required")
    contract_path = repair / "taskpack/config/task_contract.json"; contract = load(contract_path)
    envelope = load(repair / 'envelope.json'); parent = Path(parent_bundle).resolve()
    if envelope.get('protocol_id') in (CADPC_NATIVE,CADPC_RANDOM):
        repair_cost_binding(repair,load(repair/'binding.json'))
    if is_random(envelope.get('protocol_id')):
        observations = [r for r in Ledger(repair/'ledger.jsonl').events() if r.get('event')=='parent_handoff_artifacts_observed']
        if len(observations)!=1: raise ValueError('Actual exact parent R3 handoff references required')
        refs=observations[0]['references']
        if sha(parent)!=refs['exchange']['sha256']: raise ValueError('Random direct parent is not the actual observed R3 exchange')
        with zipfile.ZipFile(parent) as archive:
            raw_commit=archive.read('transport_commit.json'); commit=json.loads(raw_commit)
        if hashlib.sha256(raw_commit).hexdigest()!=refs['transport_commit']['sha256'] or commit['transport']['sha256']!=refs['transport']['sha256']:
            raise ValueError('Random parent exchange/commit handoff differs')
        expected={'file_name':parent.name,'bytes':parent.stat().st_size,'sha256':sha(parent),
                  'payload_sha256':commit['payload_sha256'],'manifest_sha256':commit['manifest_sha256'],'input_format':'exchange'}
    else:
        expected = _parent_binding(contract["parent"])
    if sha(parent) != expected["sha256"] or parent.stat().st_size != expected["bytes"]:
        raise ValueError("Exact declared direct parent required")
    files = set()
    for name in ("src", "tools", "flow", "config", "docs", "tests", "verification", "vendor/tutorial_genus/sources", 'runs', 'results'):
        for path in (root / name).rglob("*"):
            if path.is_file() and not any(p.startswith(".") or p == "__pycache__" for p in path.relative_to(root).parts):
                files.add(path)
    forbidden = {"publication_ledger.jsonl", "publication.json", "publication_failure.json", "publisher_promotion_observation.json"}
    for path in repair.rglob("*"):
        if path.is_file() and path.name not in forbidden and not path.name.endswith(".lock") and not any(p.startswith(".") or p == "__pycache__" for p in path.relative_to(repair).parts):
            files.add(path)
    for name in ("AGENTS.md", "README.md", "README_ZH.md", "CLOSURE_README.md", "DECISION_REPORT_ZH.md", "run.sh", "baseline_receipt.json", "experiment.lock.json", "search_plan.lock.json"):
        if (root / name).is_file(): files.add(root / name)
    statuses = {}
    for key, value in status_paths.items():
        path = Path(value)
        if not path.is_absolute(): path = repair / path
        path = path.resolve()
        if not path.is_relative_to(repair) or not path.is_file():
            raise FileNotFoundError("Actual current status evidence missing: " + key)
        files.add(path); statuses[key] = ref(path, root)
    optional = {}
    for key, path in (("science_context", science_context), ("readiness_claims", readiness_claims),
                      ("parent_commit", parent_commit), ("parent_promotion", parent_promotion)):
        if path is not None:
            path = Path(path).resolve()
            if not path.is_relative_to(root): raise ValueError("Explicit local copy of provenance required")
            files.add(path); optional[key] = ref(path, root)
    # Follow current local bound JSON references. A context file alone is not
    # its physical contract/sequence/obligations/proof dependency closure.
    # Outside original workspaces are never used as an implicit fallback.
    pending=list(files);scanned=set()
    while pending:
        path=pending.pop()
        if path in scanned or path.suffix.lower()!='.json':continue
        scanned.add(path)
        try:document=load(path)
        except (ValueError,UnicodeError):continue
        def walk(value):
            if isinstance(value,dict):
                if isinstance(value.get('path'),str) and isinstance(value.get('sha256'),str):
                    candidate=Path(value['path'])
                    if not candidate.is_absolute():candidate=root/candidate
                    candidate=candidate.resolve()
                    if candidate.is_relative_to(root) and candidate.is_file() and candidate.name not in forbidden and candidate not in files:
                        files.add(candidate);pending.append(candidate)
                for nested in value.values():walk(nested)
            elif isinstance(value,list):
                for nested in value:walk(nested)
        walk(document)
    parent_key = relative("parents/" + expected["file_name"])
    # References may discover the already selected direct parent. It has one
    # canonical manifest entry, rather than a second generic dependency entry.
    for path in tuple(files):
        if path == parent:
            files.remove(path)
        elif path.relative_to(root).as_posix() == parent_key:
            if path.stat().st_size != expected['bytes'] or sha(path) != expected['sha256']:
                raise ValueError('Canonical direct-parent path contains different bytes')
            files.remove(path)
        elif path.stat().st_size == expected['bytes'] and sha(path) == expected['sha256']:
            raise ValueError('Direct parent archive cannot be embedded under another path')
    stage.mkdir(parents=True); entries = []
    for path in sorted(files):
        row = {**ref(path, root), "required": True, "status": "present_verified"}
        destination = stage / row["path"]; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination); entries.append(row)
    if embed_parent:
        destination = stage / parent_key; destination.parent.mkdir(exist_ok=True)
        shutil.copy2(parent, destination)
        entries.append({"path": parent_key, "sha256": expected["sha256"], "bytes": expected["bytes"],
                        "required": True, "status": "present_verified", "kind": "exact_parent_archive"})
    aliases=[str(root).replace('\\','/')]
    if root.drive:
        aliases.append('/mnt/'+root.drive[0].lower()+'/'+str(root).replace('\\','/')[3:])
    elif str(root).startswith('/mnt/') and len(root.parts)>3:
        aliases.append(root.parts[2].upper()+':/'+ '/'.join(root.parts[3:]))
    manifest = {"schema": SCHEMA, "task_id": contract["task_id"], "protocol_id": envelope["protocol_id"],
                "created_utc": time.time(), "repair_root": repair.relative_to(root).as_posix(), "entries": entries,
                "task_contract": ref(contract_path, root), "parent": {**expected, "path": parent_key if embed_parent else None},
                "status_documents": statuses, **optional,
                "required_scientific_phases": [p["phase_id"] for p in envelope["phases"] if p["role"] != "publication"],
                "history_policy": "One exact direct parent; recursive ancestors resolved by unique content identity; historical bytes immutable",
                "search_enabled": envelope.get("search_enabled", False), "original_root_aliases":aliases,
                "future_publication_not_payload_dependency": True}
    atomic_json(stage / "evidence_manifest.json", manifest)
    return {"staging": str(stage), "manifest_sha256": sha(stage / "evidence_manifest.json"), "embedded_parent_copies": int(embed_parent)}


def _parent_path(root, manifest, explicit):
    expected = manifest["parent"]
    if expected.get("path") is not None:
        parent = root / relative(expected["path"])
    elif explicit is not None:
        parent = Path(explicit)
    else:
        raise FileNotFoundError("Delta requires exact explicit parent; no old-root/network fallback")
    if sha(parent) != expected["sha256"] or parent.stat().st_size != expected["bytes"]:
        raise ValueError("Direct parent identity changed")
    return parent


def _tech_identity(technology_root, manifests):
    result = {}
    for manifest in manifests:
        for row in manifest.get("entries", []):
            if row.get("status") != "external_dependency": continue
            if technology_root is None: raise FileNotFoundError("Explicit technology root required")
            key = relative(row["external_relative_path"]); path = Path(technology_root) / key
            actual = sha(path)
            if actual != row["sha256"]: raise ValueError("External technology changed: " + key)
            result[key] = actual
    return result


def _parent_semantics(parent, manifest, technology_root, out, *, deadline=None):
    """Schema dispatch; one full replay per unique archive/scope/live implementation."""
    from . import closure_export as legacy
    from . import recovery_export as old
    identity = implementation_identity(); expected = manifest["parent"]
    if expected.get('input_format') == 'exchange':
        key=(sha(parent),'all',json.dumps(identity,sort_keys=True))
        if key in _PARENTS:
            saved=_PARENTS[key];_tech_identity(technology_root,saved['manifests'])
            return deepcopy(saved['report']),saved['manifests'],True
        result=audit_export_v3(bundle=parent,input_format='exchange',scope='delivery',offline=True,technology_root=technology_root,out=Path(out)/'parent_all')
        if not result.get('artifact_closure_valid'): raise ValueError('Exact current parent R3 semantic closure failed')
        parent_manifest=load(Path(result['_source_root'])/'evidence_manifest.json')
        if result['manifest_sha256']!=expected['manifest_sha256'] or result['payload_sha256']!=expected['payload_sha256']:
            raise ValueError('Exact current parent R3 payload identity differs')
        result['validated_status_documents']=parent_manifest['status_documents']
        manifests=[parent_manifest]+result.get('_ancestor_manifests',[])
        _PARENTS[key]={'report':deepcopy(result),'manifests':manifests}
        return result,manifests,False
    transaction = None
    if manifest.get('parent_commit') is not None:
        resolver = EvidenceResolver(manifest['_current_source_root'])
        commit_path = resolver.bound(manifest['parent_commit'])
        promotion = resolver.bound(manifest['parent_promotion']) if manifest.get('parent_promotion') else None
        with zipfile.ZipFile(parent) as archive:
            parent_sidecar = json.loads(archive.read('publication.json'))
        from .recovery_publication import validate_transport_commit
        transaction = validate_transport_commit(parent, commit_path, parent_sidecar, promotion_observation=promotion)
    key = (sha(parent), "all", json.dumps(identity, sort_keys=True))
    if key in _PARENTS:
        saved = _PARENTS[key]
        _tech_identity(technology_root, saved["manifests"])
        result=deepcopy(saved['report'])
        result['parent_transport_status'] = transaction['delivery_status'] if transaction else 'unverified_missing_commit'
        result['parent_promotion_status'] = transaction['publisher_promotion_status'] if transaction else 'not_supplied'
        return result, saved["manifests"], True
    _guard(deadline); directory = Path(out) / "parent_delivery"; _extract(parent, directory, deadline=deadline)
    payload = directory / "evidence_payload.zip"
    if sha(payload) != expected["payload_sha256"]: raise ValueError("Direct parent payload differs")
    with zipfile.ZipFile(payload) as archive:
        raw = archive.read("evidence_manifest.json")
    if hashlib.sha256(raw).hexdigest() != expected["manifest_sha256"]: raise ValueError("Direct parent manifest differs")
    parent_manifest = json.loads(raw); schema = parent_manifest.get("schema")
    if schema == "recovery_evidence_manifest_v2":
        result = old.audit_export_v2(bundle=payload, scope="payload", offline=True, technology_root=technology_root, out=Path(out) / "parent_all")
        if not result.get("artifact_closure_valid"): raise ValueError("Parent raw evidence incomplete: " + str(result.get("contradictions")) + str(result.get("missing")))
        candidate = old.validate_publication_candidate(directory, result, parent_manifest)
        result["statuses"] = candidate["statuses"]
        result["parent_transport_status"] = "unverified_missing_commit"
        manifests = [parent_manifest, result.get("_parent_manifest", {})]
    elif schema == "closure_evidence_manifest_v1":
        result = legacy._audit_export_v1(bundle=directory, scope="delivery", offline=True, technology_root=technology_root, out=Path(out) / "parent_all")
        manifests = [parent_manifest]
    else:
        raise ValueError("Unknown parent schema; no fixed R1 verifier fallback")
    if not result.get("artifact_closure_valid"): raise ValueError("Parent semantic evidence closure failed")
    # Original commit is optional historical provenance. A supplied mismatch is never treated as missing.
    if transaction is not None:
        result["parent_transport_status"] = transaction["delivery_status"]
        result["parent_promotion_status"] = transaction["publisher_promotion_status"]
    else:
        result["parent_promotion_status"] = "not_supplied"
    _guard(deadline); _tech_identity(technology_root, manifests)
    _PARENTS[key] = {"report": deepcopy(result), "manifests": manifests}
    return result, manifests, False


def validate_software_admission(root, receipt, *, path_mappings=None, acceptance_contract=None):
    resolver = EvidenceResolver(root, path_mappings)
    value = resolver.load(receipt)
    if value.get("schema") != "sha256_software_admission_v3": raise ValueError("v3 software evidence required")
    if value.get("status") in {"blocked", "incomplete"}:
        if not value.get("reason") or not value.get("evidence"): raise ValueError("Software blocker needs actual evidence")
        for item in value["evidence"]: resolver.bound(item)
        return {"status": value["status"], "passed": False}
    if value.get("status") != "passed" or not value.get("test_receipts"):
        raise ValueError("Software passed label without actual tests")
    covered = set()
    for reference in value["test_receipts"]:
        test = resolver.load(reference)
        if test.get("returncode", test.get("exit_code")) != 0 or test.get("passed") is not True or test.get("tests_run", test.get("test_count", 0)) < 1:
            raise ValueError("Software test execution did not pass")
        if not test.get("command") or not test.get("environment") or not test.get("source_bindings"):
            raise ValueError("Actual test command/environment/current source bindings required")
        bound_names=[str(name).replace('\\','/') for name in test['source_bindings']]
        if not any(name.startswith('tests/') and name.endswith('.py') for name in bound_names) or not any(name.startswith('src/genus_random/') and name.endswith('.py') for name in bound_names):
            raise ValueError('Software proof must bind actual test and production source, not only a harness')
        for source, digest in test["source_bindings"].items():
            if sha(resolver.path(source)) != digest: raise ValueError("Software tested different implementation")
        stdout=resolver.bound(test['stdout']).read_text(encoding='utf-8')
        stderr=resolver.bound(test['stderr']).read_text(encoding='utf-8')
        log=stdout+'\n'+stderr
        summaries=re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s$',log)
        if summaries!=[str(test.get('tests_run',test.get('test_count')))] or not re.search(r'(?m)^OK(?: \(skipped=\d+\))?$',log):
            raise ValueError('Actual raw unittest completion/count does not support software passed claim')
        if test.get('source_bindings_after',test['source_bindings'])!=test['source_bindings']:
            raise ValueError('Tested source changed during software validation')
        if not test.get("started_utc", 0) < test.get("ended_utc", 0): raise ValueError("Actual software test time observations required")
        covered.update(test.get("acceptance_cases", []))
    required = set(value.get("required_acceptance_cases", []))
    if acceptance_contract is not None:
        actual_contract=resolver.load(acceptance_contract)
        frozen={case['id'] for case in actual_contract['cases']}
        if value.get('acceptance_contract',{}).get('sha256')!=acceptance_contract['sha256'] or required!=frozen:
            raise ValueError('Software caller omitted/changed frozen acceptance obligations')
    if not required or not required <= covered: raise ValueError("Required acceptance cases lack actual tests")
    return {"status": "passed", "passed": True, "acceptance_cases": sorted(covered)}


def _resource(root, reference, *, path_mappings=None):
    resolver = EvidenceResolver(root,path_mappings); value = resolver.load(reference)
    if value.get("schema") != "sha256_resource_assessment_v3": raise ValueError("v3 resource assessment required")
    if value.get("status") == "not_attempted":
        if not value.get("reason") or not value.get("evidence"): raise ValueError("Unattempted resource gate lacks evidence")
        for item in value["evidence"]: resolver.bound(item)
        return {"status": "not_attempted", "admitted": False}
    from .resource_gate import replay_decision
    decision = resolver.load(value["decision"]); expected = resolver.load(value["expected_context"])
    request=value.get('request')
    if request is None:raise ValueError('Resource expected context requires the exact actual request')
    if isinstance(request,dict) and 'path' in request and 'sha256' in request:request=resolver.load(request)
    from .native_admission import validate_request,validate_observation_request
    if request.get('observation_only') is True:
        if decision.get('admitted') is not False:raise ValueError('Read-only unknown-input observation cannot authorize admission')
        independently_expected=validate_observation_request(request,now=decision['evaluated_utc'])
    else:
        independently_expected=validate_request(request,now=decision['evaluated_utc'])
    if independently_expected!=expected:raise ValueError('Self-labelled resource expected context differs from actual request/owner policy')
    actual = replay_decision(decision, expected)
    return {"status": "ready" if actual.get("admitted") else "blocked", "admitted": actual.get("admitted") is True, "decision": actual}


def science_context(root, manifest, *, technology_root=None, ancestors=()):
    """Replace only declared provenance roots; unknown absolute paths are denied."""
    root=Path(root).resolve();context=EvidenceResolver(root).load(manifest['science_context'])
    mappings={str(root).replace('\\','/'):str(root)}
    for prefix in manifest.get('original_root_aliases',[]):mappings[prefix]=str(root)
    for old,target in context.get('path_mappings',{}).items():
        value=str(target).replace('\\','/')
        actual=None
        for prefix in sorted(mappings,key=len,reverse=True):
            if value==prefix or value.startswith(prefix+'/'):
                actual=Path(mappings[prefix])/value[len(prefix):].lstrip('/');break
        if actual is None:
            p=Path(value)
            if not p.is_absolute() and ':' not in value:actual=root/relative(value)
            elif technology_root and p.resolve().is_relative_to(Path(technology_root).resolve()):actual=p
            else:raise ValueError('Science mapping targets an undeclared original working directory')
        mappings[old]=str(actual)
    if technology_root is not None:
        for ancestor in ancestors:
            for row in ancestor.get('entries',[]):
                if row.get('status')!='external_dependency':continue
                actual=Path(technology_root)/relative(row['external_relative_path'])
                if sha(actual)!=row['sha256']:raise ValueError('Explicit scientific technology bytes changed')
                mappings[row['path']]=str(actual)
                for prefix in list(manifest.get('original_root_aliases',[]))+ancestor.get('original_path_prefixes',[]):
                    mappings[prefix.rstrip('/')+'/'+row['path']]=str(actual)
    # contracts/functional parsers honor longest-prefix mappings. These deny
    # implicit absolute-path fallback even when an old workstation still exists.
    mappings['/']=str(root/'__undeclared_absolute_path__')
    for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz':
        mappings[letter+':']=str(root/'__undeclared_drive__'/letter)
    context['path_mappings']=mappings
    return context


def validate_deployment_evidence(root, reference, *, model_id, path_mappings=None):
    """Independent exact minimal-runtime/readback and lock-scope replay."""
    resolver=EvidenceResolver(root,path_mappings);value=resolver.load(reference)
    if value.get('schema')!='sha256_deployment_evidence_v3' or value.get('model_id')!=model_id:
        raise ValueError('Current model-bound deployment evidence required')
    context=resolver.load(value['context']);manifest=resolver.load(value['manifest']);receipt=resolver.load(value['receipt']);lock=resolver.load(value['lock_probe'])
    from .bounded_workspace import bundle_sha256
    if (manifest.get('bundle_sha256')!=bundle_sha256(manifest) or receipt.get('status')!='complete'
            or receipt.get('operation_id')!=manifest.get('operation_id') or receipt.get('canonical_root')!=context.get('canonical_root')
            or receipt.get('bundle_sha256')!=manifest.get('bundle_sha256') or receipt.get('workspace_identity')!=context.get('workspace_identity')):
        raise ValueError('Actual deployment identity/readbacks differ from frozen bundle')
    expected_files={r['path']:{'sha256':r['sha256'],'bytes':r['bytes']} for r in manifest['files']}
    if not expected_files or receipt.get('files')!=expected_files:raise ValueError('Actual deployed file readbacks differ')
    expected={r['path']:r for r in [context['shared_lock']]+context.get('additional_locks',[])+([context['workspace_lock']] if context.get('workspace_lock') else [])}
    if (lock.get('result')!='passed' or lock.get('before')!=lock.get('after') or set(lock.get('before',{}))!=set(expected)
            or lock.get('while_held',{}).get('acquired') is not False or lock.get('after_release',{}).get('acquired') is not True
            or lock.get('production_source_sha256')!=context.get('admission_implementation_sha256')
            or any(lock.get(k)!=0 for k in ('new_inodes','content_writes','native_EDA_launches'))):
        raise ValueError('Actual lock exclusion/release/source or zero-content-write scope failed')
    for path,row in lock['before'].items():
        if any(row.get(k)!=expected[path].get(k) for k in ('dev','ino','uid')):raise ValueError('Actual stable lock identity changed')
    if not value.get('worker_inputs'):raise ValueError('Frozen prepared worker/model inputs are absent')
    for item in value['worker_inputs']:resolver.bound(item)
    return {'status':'verified','model_id':model_id,'minimal_remote_runtime_verified':True,'prepared_local_input_count':len(value['worker_inputs']),
            'future_full_worker_staging_verified':False}


def science_statuses(root, manifest, budget, *, parent_report=None, technology_root=None, ancestors=()):
    from .model_validation import validate_model_qualification
    aliases={prefix:str(Path(root).resolve()) for prefix in manifest.get('original_root_aliases',[])}
    resolver = EvidenceResolver(root,aliases); docs = manifest["status_documents"]
    repair_facts=None
    if manifest.get('protocol_id') in (CADPC_NATIVE,CADPC_RANDOM):
        repair=Path(root)/relative(manifest['repair_root']);binding=load(repair/'binding.json')
        repair_facts=repair_cost_binding(repair,binding)
        dependency=(repair/binding['repair_owner_return']['path']).relative_to(root).as_posix()
        entries={row['path']:row for row in manifest['entries']}
        if dependency not in entries or entries[dependency]['sha256']!=repair_facts['sha256']:
            raise ValueError('Archived A return missing from publication dependency closure')
    acceptance_key=str(Path(manifest['task_contract']['path']).parent/'acceptance_contract.json').replace('\\','/')
    acceptance=next((row for row in manifest['entries'] if row['path']==acceptance_key),None)
    software = validate_software_admission(root, docs["software"],path_mappings=aliases,acceptance_contract=acceptance)
    resource = _resource(root, docs["resource"],path_mappings=aliases)
    random_protocol=is_random(manifest.get('protocol_id'))
    if random_protocol:
        inherited=resolver.load(docs['technology'])
        if (inherited.get('schema')!='sha256_inherited_model_v3' or parent_report is None
                or inherited.get('parent_exchange_sha256')!=manifest['parent']['sha256']
                or inherited.get('original_receipt',{}).get('sha256')!=parent_report.get('validated_status_documents',{}).get('technology',{}).get('sha256')):
            raise ValueError('Random model inheritance requires exact independently reparsed parent model evidence')
        model=deepcopy(parent_report['science_facts']['model'])
        if not model.get('qualified') or model.get('model_id')!=inherited.get('model_id'):
            raise ValueError('Random model identity differs from qualified parent')
    else:
        model_aliases=dict(aliases)
        if manifest.get('science_context'):
            model_aliases.update(science_context(root,manifest,technology_root=technology_root,ancestors=ancestors)['path_mappings'])
        model = validate_model_qualification(root, docs["technology"],path_mappings=model_aliases,external_roots=([technology_root] if technology_root else []))
    fixed = resolver.load(docs["fixed"])
    fixed_phases = [row for pid, row in budget["phases"].items() if phase_spec(load(Path(root) / manifest["repair_root"] / "envelope.json"), pid)["role"] == "fixed_validation"]
    if len(fixed_phases) != (0 if random_protocol else 1): raise ValueError("Explicit fixed owner role differs")
    fact = {"status": "not_admitted", "baseline_admission": "not_admitted"}
    if random_protocol:
        if (fixed.get('schema')!='sha256_inherited_fixed_v3' or fixed.get('parent_exchange_sha256')!=manifest['parent']['sha256']
                or fixed.get('original_receipt',{}).get('sha256')!=parent_report.get('validated_status_documents',{}).get('fixed',{}).get('sha256')):
            raise ValueError('Random baseline/fixed obligations require exact reparsed parent evidence')
        fact=deepcopy(parent_report['science_facts']['fixed'])
        if fact.get('baseline_admission')!='passed' or fact.get('fixed_validation_status')!='complete':
            raise ValueError('Parent fixed obligations are incomplete')
    elif fixed.get("status") in {"skipped", "blocked", "not_admitted"}:
        if not fixed.get("reason") or not fixed.get("gate_evidence"):
            raise ValueError("Blocked fixed claim requires exact actual gate evidence")
        for evidence in fixed["gate_evidence"]: resolver.bound(evidence)
        if fixed_phases[0].get("status") not in {"skipped", "blocked", "not_admitted"}:
            raise ValueError("Fixed skipped/blocked document conflicts with actual owner terminal")
        if resource["admitted"] and model["qualified"]:
            raise ValueError("Fixed skip has no resource/model blocking gate")
        fact["status"] = fixed["status"]
    else:
        if not model["qualified"] or not resource["admitted"] or not software["passed"]:
            raise ValueError("Science-ready labels conflict with independently checked prerequisites")
        from .science_validation import validate_fixed_evidence, validate_equivalent_reuse
        context = science_context(root,manifest,technology_root=technology_root,ancestors=ancestors)
        physical=EvidenceResolver(root,context['path_mappings'],external_roots=([technology_root] if technology_root else [])).load(context['physical_contract'])
        if physical.get('model_id')!=model['model_id'] or physical.get('technology_status')!=model['status']:
            raise ValueError('Raw trial physical contract differs from independently qualified model')
        if physical.get('qualification',{}).get('sha256')!=docs['technology']['sha256']:
            raise ValueError('Physical contract qualification is not the independently checked model receipt')
        if model["status"] == "qualified_equivalent":
            fact = validate_equivalent_reuse(root, context, fixed["obligations"], path_mappings=context.get("path_mappings"))
        else:
            fact = validate_fixed_evidence(root, context, fixed["sequence"], fixed["receipts"], path_mappings=context.get("path_mappings"))
    fixed_status = fact.get('fixed_validation_status', fact.get('status', 'incomplete'))
    complete = fixed_status in {"fixed_validation_complete", "complete", "reused_equivalent_evidence"} and fact.get("baseline_admission") == "passed"
    statuses = {"artifact_integrity_status": "valid", "software_admission_status": software["status"],
                "resource_gate_status": resource["status"], "technology_qualification_status": model["status"],
                "baseline_admission": fact.get("baseline_admission", "not_admitted"),
                "fixed_validation_status": fixed_status, "random_campaign_status": "not_admitted",
                "budget_terminal_status": budget["status"], "transport_status": "candidate_verified", "promotion_status": "not_supplied",
                "overall_status": "fixed_validation_complete" if complete else "science_blocked",
                "search_enabled": bool(manifest.get("search_enabled")), "old_random_measurements_requalified": False}
    random_fact=None
    if random_protocol:
        binding=load(Path(root)/manifest['repair_root']/'binding.json')
        is_cadpc=manifest.get('protocol_id')==CADPC_RANDOM
        cap=60600 if is_cadpc else 53100
        parent_key='parent_native_charged_s' if is_cadpc else 'parent_R3_charged_s'
        if is_cadpc:
            if parent_report.get('science_facts',{}).get('repair_owner_cost')!=repair_facts:
                raise ValueError('C archived A return differs from independently replayed B source')
        repair_cost=repair_facts['charged_s'] if is_cadpc else 0
        if (not isinstance(repair_cost,(int,float)) or isinstance(repair_cost,bool) or not 0<=repair_cost<=7200
                or binding.get(parent_key)!=parent_report['budget']['charged_s']
                or binding.get('aggregate_wall_cap_s')!=cap or budget['charged_s']+parent_report['budget']['charged_s']+repair_cost>cap):
            raise ValueError('Separate R3/Random and aggregate cost bindings differ')
        document=resolver.load(docs['random'])
        if document.get('schema')!='sha256_random_campaign_assessment_v3': raise ValueError('Explicit current random assessment required')
        if not document.get('trial_receipts'):
            if not document.get('reason') or not document.get('gate_evidence'): raise ValueError('Unadmitted random study needs actual gate evidence')
            for reference in document['gate_evidence']: resolver.bound(reference)
            random_fact={'random_campaign_status':'not_admitted','trials':[]}
        else:
            from .science_validation import validate_random_history
            context=science_context(root,manifest,technology_root=technology_root,ancestors=ancestors)
            physical=EvidenceResolver(root,context['path_mappings'],external_roots=([technology_root] if technology_root else [])).load(context['physical_contract'])
            if physical.get('model_id')!=model['model_id']:raise ValueError('Random trials use a different model')
            random_fact=validate_random_history(root,context,document['plan'],document['trial_receipts'],path_mappings=context.get('path_mappings'))
        statuses['random_campaign_status']=random_fact['random_campaign_status']
        statuses['overall_status']=('completed_improvement' if any(s.get('confirmed_random_improvement',0)>0 for s in random_fact.get('seeds',{}).values()) else 'completed_no_improvement') if random_fact['random_campaign_status']=='complete' else 'science_blocked'
    facts={"software": software, "resource": resource, "model": model, "fixed": fact}
    if repair_facts is not None:facts['repair_owner_cost']=repair_facts
    if random_fact is not None:facts['random']=random_fact
    return statuses, facts


def payload_audit(source, manifest, *, technology_root, parent_bundle, out, validated_payload=None, deadline=None):
    source = Path(source); identity = implementation_identity(); checksum = sha(source / "evidence_manifest.json")
    entries = {r["path"]: r for r in manifest["entries"]}
    if len(entries) != len(manifest["entries"]): raise ValueError("Duplicate manifest entries")
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    if actual != set(entries) | {"evidence_manifest.json"}: raise ValueError("Payload files differ from complete declaration")
    resolver = EvidenceResolver(source)
    for row in entries.values(): _guard(deadline); resolver.bound(row)
    for reference in [manifest["task_contract"], *manifest["status_documents"].values()]:
        if entries.get(reference["path"], {}).get("sha256") != reference["sha256"]:
            raise ValueError("Required claim reference omitted or relabeled")
    parent = _parent_path(source, manifest, parent_bundle)
    cache = _CACHE.get((validated_payload or {}).get("_process_validation_token"))
    reuse = bool(cache and cache["manifest_sha256"] == checksum and cache["verification_implementation"] == identity and cache["parent_sha256"] == sha(parent))
    if reuse:
        _tech_identity(technology_root, cache["_ancestor_manifests"])
        parent_result = deepcopy(cache["parent_validation"]); ancestors = cache["_ancestor_manifests"]
    else:
        current = {**manifest, "_current_source_root": str(source)}
        parent_result, ancestors, _ = _parent_semantics(parent, current, technology_root, out, deadline=deadline)
    repair = source / relative(manifest["repair_root"])
    budget = budget_report(repair / "envelope.json", repair / "ledger.jsonl", required=manifest["required_scientific_phases"])
    if reuse:
        statuses, facts = deepcopy(cache['statuses']), deepcopy(cache['science_facts'])
    else:
        statuses, facts = science_statuses(source, manifest, budget, parent_report=parent_result,technology_root=technology_root,ancestors=ancestors)
    report = {"schema": "advance_offline_validation_v3", "scope": "payload", "artifact_closure_valid": True,
              "validation_status": "valid", "missing": [], "contradictions": [], "native_jobs": 0, "network_access": False,
              "observed_utc": time.time(), "manifest_sha256": checksum, "parent_sha256": sha(parent),
              "verification_implementation": identity, "parent_validation": parent_result,
              "budget": budget, "statuses": statuses, "science_facts": facts,
              "semantic_validation_reused": reuse, "_ancestor_manifests": ancestors, "_source_root": str(source)}
    token = secrets.token_hex(24); report["_process_validation_token"] = token; _CACHE[token] = deepcopy(report)
    return report


def public(value):
    if isinstance(value, dict): return {k: public(v) for k, v in value.items() if not k.startswith("_")}
    if isinstance(value, list): return [public(v) for v in value]
    return value


def _bounded_export(function):
    @wraps(function)
    def call(**kwargs):
        deadline=kwargs.get('deadline_utc')
        if kwargs.get('scope')=='readiness' and kwargs.get('owner_envelope') and kwargs.get('owner_phase'):
            owner=ClosureBudget(Path(kwargs['owner_envelope']).parent)
            row=owner.active(kwargs['owner_phase'])
            own=min(row['original_deadline_utc'],time.time()+owner.remaining(kwargs['owner_phase']))
            deadline=own if deadline is None else min(deadline,own)
        with deadline_scope(deadline):
            return function(**kwargs)
    return call


@_bounded_export
def audit_export_v3(*, bundle, technology_root=None, scope="delivery", offline=False, out,
                    validated_payload=None, parent_bundle=None, transport_commit=None,
                    promotion_observation=None, input_format="auto", required_claims=None,
                    owner_envelope=None, owner_phase=None, deadline_utc=None):
    if not offline or scope not in {"payload", "delivery", "readiness"}: raise ValueError("Explicit offline valid scope required")
    bundle = Path(bundle).resolve(); out = Path(out).resolve()
    if out.exists() or out == bundle or (bundle.is_dir() and out.is_relative_to(bundle)): raise ValueError("New separate audit output required")
    out.mkdir(parents=True); report = None
    try:
        if scope == "readiness":
            from .advance_readiness import audit_readiness
            report = audit_readiness(bundle=bundle, technology_root=technology_root, out=out, input_format=input_format,
                                     transport_commit=transport_commit, required_claims=required_claims,
                                     owner_envelope=owner_envelope, owner_phase=owner_phase)
        else:
            directory = bundle; archive = None
            if scope == "delivery":
                from .advance_publication import unpack_delivery
                delivery = unpack_delivery(bundle, out / "delivery", input_format=input_format, transport_commit=transport_commit)
                directory = delivery["directory"]; archive = directory / "evidence_payload.zip"
            elif bundle.is_file(): archive = bundle
            source = directory
            archive_hash = sha(archive) if archive is not None else None
            archive_key = (archive_hash, json.dumps(implementation_identity(),sort_keys=True), 'all')
            trusted = _CACHE.get(_ARCHIVES.get(archive_key)) if archive_hash is not None else None
            if archive is not None:
                cached_source = Path(trusted['_source_root']) if trusted and trusted.get('_source_root') else None
                if cached_source is not None and cached_source.is_dir():
                    # Only a live process registry, fresh archive SHA and current
                    # implementation can reuse an extraction. Every declared
                    # file, parent and external input is still rehashed below.
                    if sha(cached_source / 'evidence_manifest.json') != trusted['manifest_sha256']:
                        raise ValueError('Live cached extraction manifest changed')
                    source = cached_source
                else:
                    source = out / "payload"; _extract(archive, source)
            manifest = load(source / "evidence_manifest.json")
            if manifest.get("schema") != SCHEMA: raise ValueError("Explicit v3 evidence manifest required")
            if validated_payload is None and archive_hash is not None:
                if trusted is not None: validated_payload = trusted
            report = payload_audit(source, manifest, technology_root=technology_root, parent_bundle=parent_bundle, out=out, validated_payload=validated_payload)
            if archive is not None:
                report['payload_sha256'] = archive_hash
                if report.get('artifact_closure_valid'): _ARCHIVES[archive_key] = report['_process_validation_token']
            if scope == "delivery":
                from .advance_publication import validate_candidate, validate_transport_commit
                candidate = validate_candidate(directory, report, manifest)
                transaction = validate_transport_commit(delivery["transport"], delivery["commit"], candidate["sidecar"],
                            exchange=delivery.get("exchange"), promotion_observation=promotion_observation, expected_statuses=candidate["statuses"])
                report.update(delivery=transaction, statuses=candidate["statuses"], budget=candidate["budget"])
                report["statuses"].update(transport_status=transaction["transport_status"], promotion_status=transaction["promotion_status"])
            report["scope"] = scope
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile) as error:
        report = report or {"schema": "advance_offline_validation_v3", "scope": scope, "missing": [], "contradictions": [], "native_jobs": 0, "network_access": False}
        report["artifact_closure_valid"] = False
        report["missing" if isinstance(error, FileNotFoundError) else "contradictions"].append(str(error))
        report["validation_status"] = "incomplete" if isinstance(error, FileNotFoundError) else "contradiction"
        if "statuses" in report:
            report["statuses"].update(transport_status="publication_failed", promotion_status="not_verified", overall_status="evidence_incomplete")
    report["exit_code"] = 3 if report.get("contradictions") else 0 if report.get("artifact_closure_valid") and report.get("statuses", {}).get("overall_status") in {"fixed_validation_complete", "completed_no_improvement", "completed_improvement"} else 2
    atomic_json(out / "audit.json", public(report))
    return report
