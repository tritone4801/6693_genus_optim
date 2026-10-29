"""Shared, stdlib-only resource policy decisions; no files, SSH or processes.

The caller supplies independently validated owner/request bindings and fresh
host facts. A client receipt is never a substitute for the locked server's
new sample. Predictions describe one operation and are not debited here.
"""
from copy import deepcopy
import hashlib
import json
import math
import re
import time

SCHEMA = "cadpc_resource_decision_v3"
QUOTA_SCHEMA = "cadpc_quota_observation_v3"
_HASH = re.compile(r"[0-9a-f]{64}")
BINDING_KEYS = ("host", "uid", "boot_id", "canonical_root", "mount_identity", "quota_domain",
                "policy_sha256", "implementation_sha256", "owner_phase_id", "owner_phase_start",
                "owner_envelope_sha256", "owner_deadline_utc", "operation_id", "request_sha256",
                "owner_protocol_id", "owner_budget_policy_sha256", "mount_namespace")
FIXED_PROTOCOLS = {'SHA256_ASAP7_R9_2_EPOCH1_20261029', 'SHA256_ASAP7_R9_2_PHYSICAL_20261029', 'SHA256_ASAP7_R9_1_EPOCH2_20261028', 'SHA256_ASAP7_R9_1_20261028', 'SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5', 'GENUS_ASAP7_SHA256_RANDOM_V2_CADPC_R1', 'SHA256_ASAP7_THREE_METHOD_PILOT_R8'}


def _fixed_profile(context):
    return (context.get('resource_profile') == 'cadpc12_fixed_user'
            and context.get('owner_protocol_id') in FIXED_PROTOCOLS)


def _binding_keys(context):
    return BINDING_KEYS + (('resource_profile',) if _fixed_profile(context) else ())


def _xfs_noquota(mount):
    options = set((mount.get('options', '')+','+mount.get('super_options', '')).split(','))
    quota_flags = {'quota','uquota','usrquota','uqnoenforce','gquota','grpquota','gqnoenforce',
                   'pquota','prjquota','pqnoenforce','qnoenforce'}
    return (mount.get('fstype') == 'xfs' and str(mount.get('source','')).startswith('/dev/')
            and 'noquota' in options and not options.intersection(quota_flags))


def _integer(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def parse_quota(stdout, stderr, returncode, *, argv, scope, subject,
                block_unit_bytes=1024, zero_limits_confirmed_unlimited=False):
    """Parse captured quota-tools ``-v -w -p`` output, including rc=1 over-soft.

    Empty/error/human-readable/truncated output is unknown. Explicit zero
    limits need independent interpretation; an absent record is not unlimited.
    """
    result = {"schema": QUOTA_SCHEMA, "status": "unknown", "scope": scope, "subject": subject,
              "applicable": "unknown", "records": [], "diagnostics": [],
              "raw": {"stdout": stdout, "stderr": stderr, "returncode": returncode, "argv": list(argv)},
              "block_unit_bytes": block_unit_bytes}
    def unknown(reason):
        result["diagnostics"].append(reason)
        return result
    if scope not in {"user", "group", "project"} or not isinstance(subject, str) or not subject:
        return unknown("unknown_quota_subject_or_scope")
    if (not isinstance(stdout, str) or not isinstance(stderr, str) or stderr.strip()
            or isinstance(returncode, bool) or returncode not in (0, 1)):
        return unknown("quota_command_or_RPC_failure")
    if block_unit_bytes != 1024:
        return unknown("unqualified_quota_block_unit")
    if any(arg in ("-s", "--human-readable") for arg in argv):
        return unknown("human_readable_quota_is_not_exact")
    if not any(arg in ("-p", "--raw-grace") for arg in argv):
        return unknown("quota_raw_grace_not_established")
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    header = re.fullmatch(r"Disk quotas for (user|group|project) (.+?)(?: \((uid|gid|projectid) (\d+)\))?:", lines[0]) if lines else None
    if len(lines) < 3 or header is None:
        return unknown("missing_quota_record")
    if header[1] != scope or header[2] != subject:
        return unknown("quota_subject_or_scope_mismatch")
    if not re.fullmatch(r"Filesystem\s+blocks\s+quota\s+limit\s+grace\s+files\s+quota\s+limit\s+grace", lines[1]):
        return unknown("unrecognized_quota_columns")
    body = lines[2:]; records = []; seen = set(); index = 0
    while index < len(body):
        words = body[index].split(); index += 1
        # Older non-wrapped snapshots can put only the filesystem on this line.
        if len(words) == 1 and index < len(body):
            words += body[index].split(); index += 1
        if len(words) != 9 or not all(re.fullmatch(r"\d+\*?", token) for token in words[1:]):
            return unknown("truncated_or_noninteger_quota_row")
        filesystem = words[0]
        if filesystem in seen:
            return unknown("duplicate_quota_filesystem")
        seen.add(filesystem)
        used, soft, hard, grace_b, files, soft_i, hard_i, grace_i = [int(token.rstrip("*")) for token in words[1:]]
        record = {"status": "known", "scope": scope, "subject": subject, "applicable": True,
                  "subject_id": int(header[4]) if header[4] else None,
                  "filesystem": filesystem, "used_bytes": used * 1024,
                  "byte_soft_limit": soft * 1024, "byte_hard_limit": hard * 1024,
                  "used_inodes": files, "inode_soft_limit": soft_i, "inode_hard_limit": hard_i,
                  "raw_grace_bytes": grace_b, "raw_grace_inodes": grace_i,
                  "zero_limits_confirmed_unlimited": zero_limits_confirmed_unlimited is True,
                  "over_soft_bytes": soft > 0 and used > soft, "over_soft_inodes": soft_i > 0 and files > soft_i,
                  "raw_used_blocks": words[1], "raw_used_inodes": words[5]}
        if any(value == 0 for value in (soft, hard, soft_i, hard_i)) and zero_limits_confirmed_unlimited is not True:
            record["status"] = "unknown"
            record["diagnostics"] = ["zero_quota_limit_interpretation_unverified"]
        records.append(record)
    if not records:
        return unknown("missing_quota_record")
    result.update(records=records, applicable=True)
    if len(records) == 1:
        result.update(records[0])
    result["status"] = "known" if all(row["status"] == "known" for row in records) else "unknown"
    return result


def _normal_limit(soft, hard, zero_confirmed):
    if not _integer(soft) or not _integer(hard):
        raise ValueError("invalid_quota_limit")
    if (soft == 0 or hard == 0) and zero_confirmed is not True:
        raise ValueError("zero_quota_limit_interpretation_unverified")
    positive = [value for value in (soft, hard) if value > 0]
    return min(positive) if positive else None


def _bindings(context):
    return {key: deepcopy(context.get(key)) for key in _binding_keys(context)}


def _evaluate(policy, facts, context, *, now=None, expected_context=None, gate="client", monotonic_now=None):
    """Return an admitted/denied receipt from one snapshot and one prediction.

    ``expected_context`` comes from the caller's independently checked owner,
    frozen request and actual source hashes. Omitting it is a denial. The
    exact policy UTF-8 bytes are in ``context.policy_source_utf8``. Native
    admission checks the loaded implementation/sampler source hashes itself.
    """
    now = time.time() if now is None else now
    reasons = []
    def deny(code, detail=""):
        reasons.append({"code": code, "detail": detail})
    result = {"schema": SCHEMA, "status": "denied", "admitted": False, "gate": gate,
              "evaluated_utc": now, "evaluated_monotonic": monotonic_now, "reasons": reasons, "reason_codes": [],
              "facts": deepcopy(facts), "context": deepcopy(context),
              "predictions_debited": 0, "prediction_scope": "one operation; shared across client/worker/manager, not cumulative debit"}
    if not all(isinstance(item, dict) for item in (policy, facts, context)):
        deny("invalid_resource_input"); result["reason_codes"] = [row["code"] for row in reasons]; return result
    result["bindings"] = _bindings(context)
    if not _finite(now): deny("invalid_observation_clock")
    if gate not in {"client", "remote_locked"}: deny("invalid_resource_gate")
    if policy.get("schema") != "cadpc_resource_policy_v3": deny("unknown_resource_policy")
    if not isinstance(expected_context, dict):
        expected_context = {}; deny("trusted_expected_context_missing")
    fixed = _fixed_profile(context)
    if (context.get('resource_profile') is not None and not fixed
            or context.get('owner_protocol_id') in FIXED_PROTOCOLS and not fixed):
        deny('fixed_profile_protocol_mismatch')
    if fixed and (context.get('uid') != 35234 or facts.get('uid') != 35234
            or facts.get('resource_profile') != 'cadpc12_fixed_user'
            or context.get('mount_namespace') != {'fixed_host_profile':'cadpc12_fixed_user','namespace_attestation':'not_required'}):
        deny('fixed_profile_identity_mismatch')
    for key in _binding_keys(context):
        if context.get(key) is None or expected_context.get(key) is None or context.get(key) != expected_context.get(key):
            deny("binding_mismatch", key)
    for key in ("host", "boot_id", "canonical_root", "quota_domain", "owner_phase_id"):
        if not isinstance(context.get(key), str) or not context[key]: deny("invalid_identity_binding", key)
    if not _integer(context.get("uid")) or not _integer(expected_context.get("uid")):
        deny("invalid_uid_binding")
    for key in ("policy_sha256", "implementation_sha256", "owner_envelope_sha256", "request_sha256"):
        if not isinstance(context.get(key), str) or not _HASH.fullmatch(context[key]): deny("invalid_hash_binding", key)
    try:
        raw_policy = context["policy_source_utf8"]
        if not isinstance(raw_policy, str) or hashlib.sha256(raw_policy.encode("utf-8")).hexdigest() != context["policy_sha256"] or json.loads(raw_policy) != policy:
            deny("policy_content_hash_mismatch")
    except (KeyError, ValueError, TypeError): deny("policy_source_bytes_missing_or_invalid")
    for key in ("host", "uid", "boot_id", "canonical_root", "mount_identity", "quota_domain", "mount_namespace"):
        if facts.get(key) is None or facts.get(key) != context.get(key): deny("fresh_identity_mismatch", key)
    if context.get('operation_class')=='workspace_bootstrap':
        planned=context.get('bootstrap_manifest',{}).get('parent_identity')
        if not planned or planned!=expected_context.get('bootstrap_manifest',{}).get('parent_identity') or facts.get('anchor_identity')!=planned:
            deny('bootstrap_parent_identity_mismatch')
    elif (not context.get('workspace_identity') or context.get('workspace_identity')!=expected_context.get('workspace_identity')
            or facts.get('workspace_exists') is not True or facts.get('workspace_identity')!=context.get('workspace_identity')):
        deny('workspace_identity_mismatch')
    if facts.get("host") != policy.get("host") or facts.get("user") != policy.get("user"):
        deny("wrong_host_or_user")
    if not _integer(facts.get("uid")): deny("invalid_uid")
    if (not isinstance(facts.get("canonical_root"), str) or not facts["canonical_root"].startswith("/")
            or ".." in facts["canonical_root"].split("/")):
        deny("invalid_canonical_root")
    mount = facts.get("mount_identity")
    if (not isinstance(mount, dict) or any(not isinstance(mount.get(key), str) or not mount[key] for key in ("target", "source", "fstype"))
            or not _integer(mount.get("dev"))):
        deny("mount_identity_unknown")
    if not isinstance(facts.get("quota_domain"), str) or not facts["quota_domain"]:
        deny("quota_domain_unknown")
    observed = facts.get("observed_utc")
    max_age = policy.get("admission", {}).get("observation_max_age_s", 60)
    if (not _finite(observed) or not _finite(now) or not _finite(max_age) or max_age < 0
            or observed > now or now - observed > min(60, max_age)):
        deny("stale_or_future_resource_observation")
    if facts.get('observation_complete') is not True or facts.get('errors'):
        deny('resource_observation_incomplete')
    first=facts.get('earliest_observed_monotonic');last=facts.get('sampling_completed_monotonic')
    if not _finite(first) or not _finite(last) or last<first or last-first>25:
        deny('resource_sample_time_unknown_or_exceeded')
    if gate=='remote_locked':
        used=time.monotonic() if monotonic_now is None else monotonic_now
        result['evaluated_monotonic']=used
        if not _finite(first) or used<first or used-first>60:
            deny('locked_earliest_fact_stale')
    start = context.get("owner_phase_start"); deadline = context.get("owner_deadline_utc")
    if (not _finite(start) or not _finite(deadline) or not _finite(now)
            or start > now or now >= deadline or start >= deadline): deny("owner_window_invalid_or_expired")
    if _finite(start) and _finite(observed) and observed < start: deny("resource_sample_predates_owner")
    if not isinstance(context.get("operation_id"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", context["operation_id"]):
        deny("invalid_operation_identity")
    prediction = context.get("prediction")
    if not isinstance(prediction, dict) or not all(_integer(prediction.get(key)) for key in ("bytes", "inodes")):
        deny("incremental_peak_prediction_unknown"); prediction = {"bytes": 0, "inodes": 0}
    if expected_context.get("prediction") != context.get("prediction"): deny("prediction_binding_mismatch")
    result["prediction"] = deepcopy(context.get("prediction"))
    storage = policy.get("storage", {})
    required_b = max(5368709120, storage.get("minimum_byte_headroom", 0), 2 * prediction["bytes"])
    required_i = max(10000, storage.get("minimum_inode_headroom", 0), 2 * prediction["inodes"])
    result['per_operation_required_headroom']={'bytes':required_b,'inodes':required_i}
    retained=context.get('retained_growth')
    if (not isinstance(retained,dict) or any(not _integer(retained.get(k)) for k in ('bytes','inodes'))
            or retained!=expected_context.get('retained_growth')):
        deny('retained_plan_growth_unknown');retained={'bytes':0,'inodes':0}
    required_b+=retained['bytes'];required_i+=retained['inodes']
    result['retained_growth']=deepcopy(retained)
    result["required_headroom"] = {"bytes": required_b, "inodes": required_i}
    cpu = policy.get("native", {}); preferred = cpu.get("preferred_cpu_ids")
    if cpu.get("max_concurrent_jobs") != 1: deny("single_native_job_policy_required")
    allowed = facts.get("allowed_cpu_ids"); allocated = facts.get("allocated_cpu_ids")
    if (not isinstance(preferred, list) or preferred != list(range(8))
            or not isinstance(allowed, list) or not isinstance(allocated, list)
            or any(not _integer(x) for x in allowed + allocated) or len(set(allocated)) != len(allocated)
            or allocated != preferred or not set(allocated).issubset(set(allowed)) or len(allocated) > min(8, cpu.get("max_logical_cpus", 0))):
        deny("cpu_affinity_not_frozen_0_to_7")
    topology=facts.get('cpu_topology',[])
    if (len(topology)!=8 or {r.get('cpu') for r in topology}!=set(range(8))
            or len({(r.get('package'),r.get('core')) for r in topology})!=8
            or any(r.get('package') is None or r.get('core') is None for r in topology)):
        deny('physical_core_topology_unverified')
    memory = facts.get("mem_available_bytes"); minimum_memory = max(8589934592, policy.get("memory", {}).get("min_MemAvailable_bytes", 0))
    if not _integer(memory) or memory < minimum_memory: deny("memory_insufficient_or_unknown")
    if facts.get("operation_observation_complete") is not True or not isinstance(facts.get("pending_operations"), list):
        deny("operation_state_unknown")
    elif facts["pending_operations"]: deny("pending_or_live_native_operation")
    if gate == "remote_locked":
        lock = facts.get("lock"); expected_lock = expected_context.get("shared_lock")
        if (not isinstance(lock, dict) or lock.get("held") is not True or not isinstance(expected_lock, dict)
                or any(lock.get(key) != expected_lock.get(key) or lock.get(key) is None for key in ("path", "dev", "ino"))):
            deny("shared_project_lock_not_verified")
        if facts.get("sampled_under_lock") is not True: deny("final_locked_fresh_resample_missing")
    heads_b = []; heads_i = []
    # The frozen sampler grounds output/TMPDIR/control in one project quota
    # domain. A second df counter cannot establish another domain's quotas.
    if facts.get("additional_filesystems"):
        deny("additional_filesystem_quota_scope_unverified")
    filesystems = [facts.get("filesystem")] + facts.get("additional_filesystems", []) if isinstance(facts.get("additional_filesystems", []), list) else []
    if not filesystems: deny("filesystem_scope_unknown")
    for filesystem in filesystems:
        if not isinstance(filesystem, dict) or not _integer(filesystem.get("available_bytes")) or not _integer(filesystem.get("available_inodes")):
            deny("filesystem_headroom_unknown"); continue
        heads_b.append(filesystem["available_bytes"]); heads_i.append(filesystem["available_inodes"])
    complete = facts.get("quota_scope_completeness", {})
    if not isinstance(complete, dict) or any(complete.get(key) is not True for key in ("user", "group", "project")):
        deny("applicable_quota_scope_unknown")
    quotas = facts.get("quotas"); seen_scopes = set(); normal = []
    if not isinstance(quotas, list) or not quotas: deny("quota_observations_missing"); quotas = []
    seen_records = set()
    for quota in quotas:
        if not isinstance(quota, dict): deny("quota_observation_invalid"); continue
        scope = quota.get("scope"); seen_scopes.add(scope)
        if scope not in {"user", "group", "project"}: deny("quota_scope_unknown"); continue
        if quota.get('status') in {'not_applicable_confirmed','unlimited_confirmed'}:
            authority=quota.get('authority',{})
            if fixed and authority.get('kind') == 'linux_xfs_noquota':
                if (quota['status'] != 'not_applicable_confirmed' or quota.get('applicable') is not False
                        or not _xfs_noquota(mount) or authority.get('mount_identity') != mount
                        or authority.get('quota_domain') != facts.get('quota_domain')
                        or quota.get('filesystem') != facts.get('quota_domain')
                        or authority.get('subject_id') != quota.get('subject_id')
                        or scope == 'user' and quota.get('subject_id') != facts.get('uid')
                        or scope == 'group' and quota.get('subject_id') != facts.get('billing_gid')):
                    deny('local_xfs_noquota_basis_unproven',scope)
                continue
            entries=[e for e in context.get('quota_applicability',[]) if e.get('scope')==scope and e.get('subject_id')==quota.get('subject_id')]
            if (len(entries)!=1 or entries[0].get('status')!=quota['status'] or not authority
                    or authority.get('sha256')!=entries[0].get('source',{}).get('sha256')
                    or authority.get('quota_domain')!=facts.get('quota_domain')
                    or authority.get('subject_id')!=quota.get('subject_id')
                    or not _finite(authority.get('valid_until_utc')) or now>=authority['valid_until_utc']
                    or authority.get('kind') not in {'site_policy','administrative_reply'}):
                deny('quota_non_applicability_or_unlimited_unproven',scope)
            continue
        if quota.get('status')!='known' or quota.get('applicable') is not True:
            deny('applicable_quota_unknown',scope);continue
        records = quota.get("records", [quota])
        if not isinstance(records, list) or not records: deny("quota_record_missing", scope); continue
        for record in records:
            if not isinstance(record, dict): deny("quota_record_invalid", scope); continue
            key = (scope, record.get("subject"), record.get("filesystem"))
            if key in seen_records: deny("duplicate_quota_record", str(key)); continue
            seen_records.add(key)
            if record.get("filesystem") != facts.get("quota_domain"):
                deny("quota_domain_mismatch", str(key)); continue
            if scope == "user" and (record.get("subject") != facts.get("user")
                    or (record.get("subject_id") is not None and record["subject_id"] != facts.get("uid"))):
                deny("quota_user_identity_mismatch", str(key)); continue
            if scope=='group' and record.get('subject_id')!=facts.get('billing_gid'):
                deny('quota_billing_group_mismatch');continue
            if record.get('zero_limits_confirmed_unlimited'):
                authority=quota.get('authority',{})
                entries=[e for e in context.get('quota_applicability',[]) if e.get('scope')==scope and e.get('subject_id')==record.get('subject_id')]
                if (len(entries)!=1 or entries[0].get('zero_limits_mean_unlimited') is not True
                        or authority.get('sha256')!=entries[0].get('source',{}).get('sha256')
                        or authority.get('quota_domain')!=facts.get('quota_domain')
                        or authority.get('subject_id')!=record.get('subject_id')
                        or not _finite(authority.get('valid_until_utc')) or now>=authority['valid_until_utc']):
                    deny('zero_quota_limit_interpretation_unverified');continue
            try:
                if record.get("status") != "known" or not _integer(record.get("used_bytes")) or not _integer(record.get("used_inodes")):
                    raise ValueError("quota_usage_unknown")
                limit_b = _normal_limit(record.get("byte_soft_limit"), record.get("byte_hard_limit"), record.get("zero_limits_confirmed_unlimited"))
                limit_i = _normal_limit(record.get("inode_soft_limit"), record.get("inode_hard_limit"), record.get("zero_limits_confirmed_unlimited"))
                head_b = limit_b - record["used_bytes"] if limit_b is not None else None
                head_i = limit_i - record["used_inodes"] if limit_i is not None else None
                if head_b is not None: heads_b.append(head_b)
                if head_i is not None: heads_i.append(head_i)
                normal.append({"scope": scope, "subject": record.get("subject"), "byte_normal_limit": limit_b,
                               "inode_normal_limit": limit_i, "byte_headroom": head_b, "inode_headroom": head_i})
                if ((record["byte_soft_limit"] > 0 and record["used_bytes"] > record["byte_soft_limit"])
                        or (record["inode_soft_limit"] > 0 and record["used_inodes"] > record["inode_soft_limit"])):
                    deny("over_soft_quota_even_with_grace", str(key))
            except (TypeError, ValueError) as error: deny(str(error), str(key))
    if not _integer(facts.get('billing_gid')):deny('billing_group_unknown')
    if not {"user", "group", "project"}.issubset(seen_scopes): deny("quota_scope_record_omitted")
    head_b = min(heads_b) if heads_b else None; head_i = min(heads_i) if heads_i else None
    result["normal_quota_limits"] = normal
    result["effective_headroom"] = {"bytes": head_b, "inodes": head_i}
    result["deficit"] = {"bytes": max(0, required_b - head_b) if head_b is not None else None,
                         "inodes": max(0, required_i - head_i) if head_i is not None else None}
    if head_b is None or head_b < required_b: deny("byte_headroom_insufficient_or_unknown")
    if head_i is None or head_i < required_i: deny("inode_headroom_insufficient_or_unknown")
    result["reason_codes"] = [row["code"] for row in reasons]
    result.update(admitted=not reasons, status="admitted" if not reasons else "denied")
    return result


def evaluate(policy, facts, context, *, now=None, expected_context=None, gate="client", monotonic_now=None):
    """Public fail-closed wrapper; malformed input returns denial, never a write."""
    try:
        return _evaluate(policy, facts, context, now=now, expected_context=expected_context, gate=gate, monotonic_now=monotonic_now)
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError) as error:
        return {"schema": SCHEMA, "status": "denied", "admitted": False, "gate": gate,
                "evaluated_utc": now, "reason_codes": ["malformed_resource_input"],
                "reasons": [{"code": "malformed_resource_input", "detail": str(error)}],
                "facts": deepcopy(facts), "context": deepcopy(context), "predictions_debited": 0}


def validate_receipt(receipt, expected_context, *, now, policy, monotonic_now=None):
    """Recompute a timely positive receipt; still never authorizes no-resample launch."""
    if not isinstance(receipt, dict) or receipt.get("schema") != SCHEMA or receipt.get("admitted") is not True or receipt.get("status") != "admitted":
        raise ValueError("A positive bound resource receipt is required")
    actual = evaluate(policy, receipt.get("facts"), receipt.get("context"), now=now,
                      expected_context=expected_context, gate=receipt.get("gate"), monotonic_now=monotonic_now)
    if actual["admitted"] is not True or receipt.get("bindings") != actual.get("bindings"):
        raise ValueError("Resource receipt is stale/foreign/invalid: " + ",".join(actual["reason_codes"]))
    return actual


def replay_decision(receipt, expected_context):
    """Historical evidence replay, including honest denials, never fresh admission."""
    if not isinstance(receipt,dict) or receipt.get('schema')!=SCHEMA:
        raise ValueError('Not a v3 resource decision')
    actual=evaluate(receipt['context']['policy'],receipt['facts'],receipt['context'],
        now=receipt['evaluated_utc'],monotonic_now=receipt.get('evaluated_monotonic'),
        expected_context=expected_context,gate=receipt['gate'])
    for key in ('admitted','status','reason_codes','effective_headroom','required_headroom','bindings'):
        if receipt.get(key)!=actual.get(key):raise ValueError('Resource decision contradiction: '+key)
    return dict(actual,historical_replay=True,fresh_admission=False)
