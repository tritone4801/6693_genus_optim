"""Owner-bounded claim-driven R0 replay, excluding unrelated historical random trials."""
import hashlib
import io
import json
from pathlib import Path
import time
import zipfile

from .advance_evidence import EvidenceResolver, relative, sha
from .advance_export import CLAIMS, REQUIRED_CLAIMS, SCHEMA, load, _extract, _guard, public
from .closure_budget import ClosureBudget
from .cadpc_protocol import RANDOM as CADPC_RANDOM, NATIVE as CADPC_NATIVE, repair_cost_binding


def _dependency(source, reference, *, output, deadline, containers=None):
    """Materialize exactly a frozen member chain, never its surrounding history tree."""
    _guard(deadline)
    chain = reference.get("archive_chain")
    if not chain:
        return EvidenceResolver(source).bound(reference)
    containers={} if containers is None else containers
    first = chain[0]
    if first['sha256'] not in containers:
        containers[first['sha256']]=EvidenceResolver(source).bound(first).read_bytes()
    raw = containers[first['sha256']]
    parent_digest=first['sha256'];edges=containers.setdefault('_verified_edges',set())
    for entry in chain[1:]:
        _guard(deadline)
        edge=(parent_digest,entry['member'],entry['sha256'])
        if edge not in edges:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                member = relative(entry["member"])
                info = archive.getinfo(member)
                if info.file_size > 1024 * 1024 * 1024 or (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Unsafe/oversize readiness member")
                child = archive.read(member)
            if entry['sha256'] in containers:
                correct=child==containers[entry['sha256']]
            else:correct=hashlib.sha256(child).hexdigest()==entry['sha256']
            if not correct:
                raise ValueError("Readiness archive chain identity changed")
            containers[entry['sha256']]=child
            edges.add(edge)
        raw=containers[entry['sha256']]
        parent_digest=entry['sha256']
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        member = relative(reference["path"]); info = archive.getinfo(member)
        if info.file_size > 1024 * 1024 * 1024: raise ValueError("Readiness member too large")
        raw = archive.read(member)
    if hashlib.sha256(raw).hexdigest() != reference["sha256"] or ("bytes" in reference and len(raw) != reference["bytes"]):
        raise ValueError("Required transitive readiness evidence changed")
    destination = Path(output) / relative(reference["materialize_as"])
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.read_bytes() != raw: raise ValueError("Conflicting readiness destination")
    if not destination.exists(): destination.write_bytes(raw)
    _guard(deadline)
    return destination


def _binding(owner, required_claims):
    binding_path = owner.root / "binding.json"
    # ClosureBudget has already checked the raw v3 envelope/binding at active().
    value = load(binding_path)
    expected = value.get("required_claims", {}).get("sha256", value.get("readiness_claims_sha256", value.get("readiness", {}).get("required_claims", {}).get("sha256")))
    if expected != sha(required_claims): raise ValueError("Caller readiness claims are not the immutable owner binding")
    return value


def _fresh_resource(owner,phase,owner_phase,owner_envelope,requested,base):
    resolver=EvidenceResolver(owner.root,{str(owner.root):str(owner.root)})
    observations=[r for r in owner.events() if r.get('phase_id')==owner_phase and r.get('event')=='readiness_fresh_resource_observed']
    if not observations or len({r.get('receipt',{}).get('sha256') for r in observations})!=1:
        raise ValueError('Actual fresh resource receipt absent/contradictory in R0 ledger')
    fresh=resolver.load(observations[-1]['receipt']);scope=requested.get('fresh_resource_scope',{})
    if not scope or scope!=base.get('fresh_resource_scope') or fresh.get('owner_phase_id')!=owner_phase:
        raise ValueError('Frozen fresh observer/owner obligations differ')
    decision=resolver.load(fresh['decision']);expected=resolver.load(fresh['expected_context']);policy=resolver.load(fresh['policy'])
    from .native_admission import validate_request
    if validate_request(fresh['request'],now=decision['evaluated_utc'])!=expected:
        raise ValueError('Fresh expected context not independently request-derived')
    if (expected.get('owner_phase_id')!=owner_phase or expected.get('owner_envelope_sha256')!=sha(owner_envelope)
            or expected.get('owner_phase_start')!=phase['started_utc'] or fresh['policy']['sha256']!=scope.get('policy_sha256')
            or expected.get('implementation_sha256')!=scope.get('implementation_sha256')):
        raise ValueError('Fresh resource source/policy/owner identity differs')
    from .resource_gate import validate_receipt
    checked=time.time()
    result=validate_receipt(decision,expected,now=checked,policy=policy,monotonic_now=time.monotonic())
    return {'decision':result,'verified_utc':checked,'scope':'Fresh R0 startup evidence; never a persistent native admission token'}


def audit_readiness(*, bundle, technology_root, out, input_format, transport_commit,
                    required_claims, owner_envelope, owner_phase):
    from .advance_publication import unpack_delivery, validate_transport_commit
    from .functional import verify_receipt
    from .model_validation import validate_model_qualification
    from .science_validation import validate_fixed_evidence, validate_equivalent_reuse
    from .resource_gate import replay_decision
    if required_claims is None or owner_envelope is None or owner_phase is None:
        raise ValueError("Readiness requires a frozen claim set and exact active owner")
    owner_envelope = Path(owner_envelope).resolve()
    owner = ClosureBudget(owner_envelope.parent)
    if sha(owner_envelope) != sha(owner.root / "envelope.json"): raise ValueError("Wrong owner envelope path")
    phase = owner.active(owner_phase); spec = owner.spec(owner_phase)
    if spec.get("role") != "readiness" or spec.get("wall_cap_s", spec.get("allowance_s")) != 600:
        raise ValueError("Readiness must use its frozen 600-second owner")
    deadline = min(phase["original_deadline_utc"], time.time() + owner.remaining(owner_phase))
    try:
        _guard(deadline); binding = _binding(owner, required_claims)
        requested = load(required_claims)
        if requested.get("schema") != CLAIMS or set(requested.get("required_claim_ids", [])) != REQUIRED_CLAIMS:
            raise ValueError("Readiness caller may not omit mandatory current science claims")
        delivery = unpack_delivery(bundle, Path(out) / "delivery", input_format=input_format, transport_commit=transport_commit)
        if delivery.get("exchange") is None: raise ValueError("Random readiness requires actual exact parent exchange")
        payload = delivery["directory"] / "evidence_payload.zip"
        with zipfile.ZipFile(payload) as archive:
            manifest_bytes = archive.read("evidence_manifest.json"); manifest = json.loads(manifest_bytes)
        if manifest.get("schema") != SCHEMA: raise ValueError("Current v3 parent required")
        sidecar = load(delivery["directory"] / "publication.json")
        transaction = validate_transport_commit(delivery["transport"], delivery["commit"], sidecar, exchange=delivery["exchange"])
        # The current parent is exact and its commit is real; this does not assert its publisher has returned.
        observed = [r for r in owner.events() if r.get('phase_id') == owner_phase and r.get('event') == 'parent_handoff_artifacts_observed']
        if len(observed) != 1 or observed[0].get('parent_return_call_id') != binding.get('parent_publisher_call_id'):
            raise ValueError('Readiness requires the actual owner-scoped publisher-return observation')
        parent_ref = observed[0]['references']
        for key, actual in (("transport", transaction["transport_sha256"]), ("transport_commit", transaction["commit_sha256"]), ("exchange", transaction["exchange_sha256"])):
            if parent_ref.get(key,{}).get('sha256') != actual: raise ValueError("Readiness parent differs from actual observed handoff")
        claim_ref = manifest.get("readiness_claims")
        if not claim_ref: raise FileNotFoundError("Parent did not freeze the readiness claim closure")
        with zipfile.ZipFile(payload) as archive:
            base_raw = archive.read(relative(claim_ref["path"]))
        if hashlib.sha256(base_raw).hexdigest() != claim_ref["sha256"] or requested.get("parent_claim_set_sha256") != claim_ref["sha256"]:
            raise ValueError("Frozen parent readiness claim set changed")
        base = json.loads(base_raw)
        for key in ("schema", "required_claim_ids", "dependencies", "claims", "science_context", "model", "fixed", "software", "deployment", "plan", "budget"):
            if requested.get(key) != base.get(key): raise ValueError("Readiness frozen obligations omitted/replaced: " + key)
        if set(base.get("claims", {})) != REQUIRED_CLAIMS or not base.get("dependencies"):
            raise ValueError("Incomplete schema-derived current claim set")
        fresh_resource=_fresh_resource(owner,phase,owner_phase,owner_envelope,requested,base)
        by_id = {r["id"]: r for r in base["dependencies"]}
        if len(by_id) != len(base["dependencies"]) or set().union(*(set(v) for v in base["claims"].values())) != set(by_id):
            raise ValueError("Required dependency closure has omitted/undeclared objects")
        direct = {r["path"] for r in by_id.values() if not r.get("archive_chain")}
        direct |= {"evidence_manifest.json", claim_ref["path"]}
        direct.update(chain[0]["path"] for r in by_id.values() if (chain := r.get("archive_chain")))
        source = Path(out) / "selected_current"; _extract(payload, source, selected=direct, deadline=deadline)
        entries = {r["path"]: r for r in manifest["entries"]}
        for name in direct - {"evidence_manifest.json"}:
            row = entries.get(name)
            if row is None: raise FileNotFoundError("Readiness current dependency omitted from parent manifest")
            EvidenceResolver(source).bound(row)
        mappings = {};containers={}
        for reference in by_id.values():
            path = _dependency(source, reference, output=source, deadline=deadline,containers=containers)
            if reference.get("original_path"): mappings[reference["original_path"]] = str(path)
        resolver = EvidenceResolver(source, mappings, external_roots=([technology_root] if technology_root else []))
        from .advance_export import science_context
        context=science_context(source,{**manifest,'science_context':base['science_context']},technology_root=technology_root)
        context["path_mappings"].update(mappings)
        _guard(deadline)
        from .advance_export import validate_software_admission
        software = validate_software_admission(source, base["software"], path_mappings=mappings)
        model = validate_model_qualification(source, base["model"], path_mappings=context["path_mappings"], external_roots=([technology_root] if technology_root else []))
        if not software["passed"] or not model["qualified"]: raise ValueError("Current software/model readiness unresolved")
        fixed_receipt = resolver.load(base["fixed"])
        fixed = (validate_equivalent_reuse(source, context, fixed_receipt["obligations"], path_mappings=context["path_mappings"])
                 if model["status"] == "qualified_equivalent" else
                 validate_fixed_evidence(source, context, fixed_receipt["sequence"], fixed_receipt["receipts"], path_mappings=context["path_mappings"]))
        if fixed.get("baseline_admission") != "passed" or fixed.get("fixed_validation_status",fixed.get("status")) not in {"fixed_validation_complete", "complete", "reused_equivalent_evidence"}:
            raise ValueError("Current fixed obligations/baseline not complete")
        from .contracts import _functional
        functional = _functional(source,context['functional_receipt'],context['path_mappings'])
        # Deployment, budget and proposal identity are required actual bound documents, not labels.
        from .advance_export import validate_deployment_evidence
        deployment=validate_deployment_evidence(source,base['deployment'],model_id=model['model_id'],path_mappings=context['path_mappings'])
        plan = resolver.load(base["plan"])
        for reference in plan.get("frozen_inputs", []): resolver.bound(reference)
        if not plan.get("frozen_inputs") or plan.get("model_id") != model["model_id"]: raise ValueError("Current frozen research identity missing")
        from .science_validation import PROPOSAL_SHA256,validate_claim_semantics
        if sha(resolver.bound(plan['proposal_lock']))!=PROPOSAL_SHA256:
            raise ValueError('Readiness proposals differ from exact task precommit')
        precommit=resolver.load(plan['proposal_precommit_event'])
        if precommit.get('event')!='proposal_precommitted' or precommit.get('proposal_sha256')!=PROPOSAL_SHA256:
            raise ValueError('Readiness proposal precommit source missing')
        validate_claim_semantics(plan.get('claim_semantics',{}))
        budget_ref = resolver.load(base["budget"])
        from .advance_export import budget_report
        # Publication ledger is an actual commit-bound canonical member. It
        # cannot be a future hash dependency of the pre-seal science payload.
        parent_budget = budget_report(resolver.bound(budget_ref["envelope"]), resolver.bound(budget_ref["scientific_ledger"]), delivery['directory']/'publication_ledger.jsonl')
        cadpc=owner.envelope['protocol_id']==CADPC_RANDOM
        parent_key='parent_native_charged_s' if cadpc else 'parent_R3_charged_s'
        repair_cost=0
        if cadpc:
            if manifest.get('protocol_id')!=CADPC_NATIVE:
                raise ValueError('C readiness requires the exact B publication protocol')
            parent_owner=source/relative(manifest['repair_root'])
            parent_binding=load(parent_owner/'binding.json')
            parent_repair=repair_cost_binding(parent_owner,parent_binding)
            child_repair=repair_cost_binding(owner.root,binding,expected=parent_repair)
            repair_cost=child_repair['charged_s']
        if (binding.get(parent_key)!=parent_budget['charged_s'] or binding.get('aggregate_wall_cap_s')!=(60600 if cadpc else 53100)
                or not isinstance(repair_cost,(int,float)) or isinstance(repair_cost,bool) or not 0<=repair_cost<=7200):
            raise ValueError('Separate/aggregate parent-child cost binding differs')
        _guard(deadline)
        return {"schema": "advance_offline_validation_v3", "scope": "readiness", "artifact_closure_valid": True,
                "missing": [], "contradictions": [], "native_jobs": 0, "network_access": False,
                "validation_status": "valid", "readiness_qualified": True, "readiness_admitted": True,
                "statuses": {"overall_status": "fixed_validation_complete",'artifact_integrity_status':'valid',
                    'software_admission_status':software['status'],'technology_qualification_status':model['status'],
                    "baseline_admission": "passed", "fixed_validation_status": "complete", "resource_gate_status": "ready",
                    'deployment_status':deployment['status'],'random_campaign_status':'not_started','budget_terminal_status':parent_budget['status'],
                    'transport_status':transaction['transport_status'],'promotion_status':transaction['promotion_status']},
                "required_claim_ids": sorted(REQUIRED_CLAIMS), "replayed_dependency_count": len(by_id),
                "unrelated_historical_random_semantics_replayed": False, "parent_delivery": transaction,
                "model": model, "fixed": fixed, "parent_budget": parent_budget, "fresh_resource":fresh_resource,"owner_phase": owner_phase,
                "owner_deadline_utc": deadline, "completed_utc": time.time()}
    except Exception:
        # The real coordinator owns process reaping/readback and terminal charge.
        # A consumer rejection cannot close its owner before that work returns.
        raise
