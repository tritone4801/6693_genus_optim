"""Pure admission boundaries; native quota fixture plus explicit software facts."""
from tests.fixture_paths import TASKPACK
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
import time
from unittest.mock import patch

from genus_random import resource_gate as gate

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = TASKPACK/'config/resource_policy.json'
NOW = 1800000010.0
DOMAIN = "kamino.ee.columbia.edu:/userHome"


def quota_text(used=1048576, soft=31457280, hard=41943040, files=1000, soft_i=200000, hard_i=300000, grace=0):
    return ("Disk quotas for user sh4801 (uid 35234):\n"
            "Filesystem blocks quota limit grace files quota limit grace\n"
            f"{DOMAIN} {used} {soft} {hard} {grace} {files} {soft_i} {hard_i} {grace}\n")


def parsed(text=None, **kwargs):
    return gate.parse_quota(quota_text() if text is None else text, "", 0,
                            argv=["quota", "-v", "-w", "-p", "-u", "sh4801"],
                            scope="user", subject="sh4801", **kwargs)


def fixture():
    raw = POLICY_PATH.read_bytes().decode("utf-8"); policy = json.loads(raw)
    mount = {"target": "/homes", "source": DOMAIN, "fstype": "nfs4", "options": "rw", "fsroot": "/", "dev": 57}
    context = {"host": policy["host"], "uid": 35234, "boot_id": "software_fixture_boot",
               "canonical_root": "/homes/user/stud/fall25/sh4801/codex-runs/software_resource_fixture",
               "mount_identity": mount, "quota_domain": DOMAIN,
               "policy_source_utf8": raw, "policy_sha256": hashlib.sha256(raw.encode()).hexdigest(),
               "implementation_sha256": hashlib.sha256(Path(gate.__file__).read_bytes()).hexdigest(),
               "owner_phase_id": "P3_model", "owner_phase_start": NOW - 10,
               "owner_envelope_sha256": "e" * 64, "owner_deadline_utc": NOW + 600,
               "operation_id": "software_resource_fixture_001", "request_sha256": "a" * 64,
               "prediction": {"bytes": 32 * 1024 * 1024, "inodes": 100},
               "shared_lock": {"path": "/homes/user/stud/fall25/sh4801/codex-runs/fixture.lock", "dev": 57, "ino": 123}}
    not_applicable = lambda scope: {"scope": scope, "applicable": False, "status": "confirmed_not_applicable",
                                  "evidence": {"reason": "Explicit software fixture of independently established non-applicability", "sha256": "b" * 64}}
    facts = {"observed_utc": NOW, "host": context["host"], "user": "sh4801", "uid": 35234,
             "boot_id": context["boot_id"], "canonical_root": context["canonical_root"],
             "mount_identity": deepcopy(mount), "quota_domain": DOMAIN,
             "allowed_cpu_ids": list(range(16)), "allocated_cpu_ids": list(range(8)),
             "mem_available_bytes": 32 * 1024 ** 3,
             "filesystem": {"available_bytes": 50 * 1024 ** 3, "available_inodes": 1000000},
             "quotas": [parsed(), not_applicable("group"), not_applicable("project")],
             "quota_scope_completeness": {"user": True, "group": True, "project": True},
             "operation_observation_complete": True, "pending_operations": []}
    context.update(policy=deepcopy(policy),owner_protocol_id='SHA256_ASAP7_ADVANCE_20261025_R3',
        owner_budget_policy_sha256='c'*64,mount_namespace={'dev':4,'ino':5},retained_growth={'bytes':0,'inodes':0},quota_applicability=[],
        workspace_identity={'dev':57,'ino':12345,'uid':35234})
    mono=time.monotonic()
    facts.update(mount_namespace=deepcopy(context['mount_namespace']),observation_complete=True,errors=[],billing_gid=17001,
        workspace_exists=True,workspace_identity=deepcopy(context['workspace_identity']),
        earliest_observed_monotonic=mono,sampling_completed_monotonic=mono,
        cpu_topology=[{'cpu':i,'core':str(i),'package':'0'} for i in range(8)])
    for i,scope in enumerate(('group','project'),1):
        row=deepcopy(facts['quotas'][0]['records'][0]);row.update(scope=scope,subject=scope+'_fixture',subject_id=17001 if scope=='group' else 5)
        facts['quotas'][i]=row
    return policy, facts, context


class QuotaParserTests(unittest.TestCase):
    def test_actual_rc1_over_soft_is_known_exact_usage_not_command_failure(self):
        captured = json.loads((ROOT / "tests/fixtures/resource_gate/captured_over_soft.json").read_text())
        q = captured["quota"]
        value = gate.parse_quota(q["stdout"], q["stderr"], q["returncode"], argv=q["argv"], scope="user", subject="sh4801")
        self.assertEqual(value["status"], "known")
        self.assertEqual(value["used_bytes"], 85556788 * 1024)
        self.assertEqual(value["byte_soft_limit"] - value["used_bytes"], -1710804992)
        self.assertEqual(value["raw_grace_bytes"], 0)
        self.assertTrue(value["over_soft_bytes"]); self.assertTrue(value["over_soft_inodes"])

    def test_empty_rpc_human_truncated_or_duplicate_is_unknown(self):
        cases = [("", "", 1, []), (quota_text(), "RPC: unable to contact server", 1, []),
                 (quota_text().replace("1048576", "1024M", 1), "", 0, []),
                 (quota_text().rsplit("300000", 1)[0], "", 0, []),
                 (quota_text() + quota_text().splitlines()[-1] + "\n", "", 0, []),
                 (quota_text(), "", 0, ["-s"])]
        for stdout, stderr, code, extra in cases:
            with self.subTest(stdout=stdout[:20], stderr=stderr, extra=extra):
                value = gate.parse_quota(stdout, stderr, code, argv=["quota", "-v", "-w", "-p"] + extra, scope="user", subject="sh4801")
                self.assertEqual(value["status"], "unknown")

    def test_wrong_subject_scope_or_unqualified_unit_is_unknown(self):
        for kwargs in ({"subject": "other_user", "scope": "user"}, {"subject": "sh4801", "scope": "group"},
                       {"subject": "sh4801", "scope": "user", "block_unit_bytes": 4096}):
            with self.subTest(kwargs=kwargs):
                result = gate.parse_quota(quota_text(), "", 0, argv=["quota", "-v", "-w", "-p"], **kwargs)
                self.assertEqual(result["status"], "unknown")

    def test_zero_limits_require_explicit_interpretation(self):
        text = quota_text(soft=0, hard=0, soft_i=0, hard_i=0)
        self.assertEqual(parsed(text)["status"], "unknown")
        self.assertEqual(parsed(text, zero_limits_confirmed_unlimited=True)["status"], "known")

    def test_missing_raw_grace_flag_cannot_guess_zero_or_infinite_grace(self):
        result = gate.parse_quota(quota_text(), "", 0, argv=["quota", "-v", "-w"], scope="user", subject="sh4801")
        self.assertEqual(result["status"], "unknown")


class ResourceDecisionTests(unittest.TestCase):
    def evaluate(self, policy, facts, context, expected=None, **kwargs):
        return gate.evaluate(policy, facts, context, now=NOW,
                             expected_context=deepcopy(context) if expected is None else expected, **kwargs)

    def test_complete_fixture_admits_with_floors_and_no_mutation(self):
        policy, facts, context = fixture(); before = deepcopy((policy, facts, context))
        result = self.evaluate(policy, facts, context)
        self.assertTrue(result["admitted"], result["reasons"])
        self.assertEqual(result["required_headroom"], {"bytes": 5368709120, "inodes": 10000})
        self.assertEqual((policy, facts, context), before)

    def test_filesystem_free_does_not_override_quota_or_negative_deficit(self):
        policy, facts, context = fixture(); facts["quotas"][0] = parsed(quota_text(used=85556788, soft=83886080, hard=157286400, files=141143, soft_i=138000, hard_i=238000))
        result = self.evaluate(policy, facts, context)
        self.assertFalse(result["admitted"])
        self.assertEqual(result["effective_headroom"], {"bytes": -1710804992, "inodes": -3143})
        self.assertEqual(result["deficit"], {"bytes": 7079514112, "inodes": 13143})

    def test_bytes_sufficient_but_inode_quota_insufficient(self):
        policy, facts, context = fixture(); facts["quotas"][0] = parsed(quota_text(files=195001))
        result = self.evaluate(policy, facts, context)
        self.assertFalse(result["admitted"]); self.assertIn("inode_headroom_insufficient_or_unknown", result["reason_codes"])
        self.assertGreater(result["effective_headroom"]["bytes"], 5368709120)

    def test_all_over_soft_grace_states_still_deny(self):
        for grace in (0, int(NOW) - 100, int(NOW) + 10000):
            with self.subTest(grace=grace):
                policy, facts, context = fixture(); facts["quotas"][0] = parsed(quota_text(used=31457281, grace=grace))
                result = self.evaluate(policy, facts, context)
                self.assertFalse(result["admitted"]); self.assertIn("over_soft_quota_even_with_grace", result["reason_codes"])

    def test_unknown_group_or_project_or_omitted_scope_blocks(self):
        for scope in ("group", "project"):
            with self.subTest(scope=scope):
                policy, facts, context = fixture(); facts["quotas"] = [q for q in facts["quotas"] if q["scope"] != scope]
                result = self.evaluate(policy, facts, context)
                self.assertFalse(result["admitted"]); self.assertIn("quota_scope_record_omitted", result["reason_codes"])
                facts["quotas"].append({"scope": scope, "status": "unknown", "applicable": "unknown"})
                self.assertIn("applicable_quota_unknown", self.evaluate(policy, facts, context)["reason_codes"])

    def test_explicit_unlimited_differs_from_unknown_and_is_still_fs_limited(self):
        policy, facts, context = fixture(); text = quota_text(soft=0, hard=0, soft_i=0, hard_i=0)
        facts["quotas"][0] = parsed(text)
        self.assertFalse(self.evaluate(policy, facts, context)["admitted"])
        facts["quotas"][0] = parsed(text, zero_limits_confirmed_unlimited=True)
        facts['quotas'][0]['authority']={'sha256':'d'*64,'quota_domain':DOMAIN,'subject_id':35234,'valid_until_utc':NOW+600,'kind':'site_policy'}
        context['quota_applicability']=[{'scope':'user','subject_id':35234,'status':'limited','source':{'sha256':'d'*64},'zero_limits_mean_unlimited':True}]
        result = self.evaluate(policy, facts, context); self.assertTrue(result["admitted"], result["reasons"])
        self.assertIsNone(result["normal_quota_limits"][0]["byte_normal_limit"])
        facts["filesystem"]["available_bytes"] = 1
        self.assertFalse(self.evaluate(policy, facts, context)["admitted"])

    def test_stale_future_or_pre_owner_sample_is_rejected(self):
        for observed in (NOW - 121, NOW + .001, NOW - 11):
            policy, facts, context = fixture(); facts["observed_utc"] = observed
            self.assertFalse(self.evaluate(policy, facts, context)["admitted"])

    def test_host_uid_boot_root_mount_or_quota_domain_mismatch_denies(self):
        for key, changed in (("host", "other_host"), ("uid", 1), ("boot_id", "otherboot"),
                             ("canonical_root", "/other/root"), ("mount_identity", {"source": "other"}),
                             ("quota_domain", "otherQuota")):
            with self.subTest(key=key):
                policy, facts, context = fixture(); facts[key] = changed
                self.assertIn("fresh_identity_mismatch", self.evaluate(policy, facts, context)["reason_codes"])

    def test_policy_implementation_request_owner_envelope_and_prediction_binding_denies(self):
        for key, value in (("policy_sha256", "1" * 64), ("implementation_sha256", "2" * 64),
                           ("request_sha256", "3" * 64), ("operation_id", "changed_id"),
                           ("owner_phase_id", "S4_fixed"), ("owner_phase_start", NOW - 9),
                           ("owner_deadline_utc", NOW + 599), ("owner_envelope_sha256", "4" * 64),
                           ("prediction", {"bytes": 0, "inodes": 0})):
            with self.subTest(key=key):
                policy, facts, context = fixture(); expected = deepcopy(context); context[key] = value
                self.assertFalse(self.evaluate(policy, facts, context, expected)["admitted"])

    def test_exact_policy_bytes_bind_the_actual_policy_values(self):
        policy, facts, context = fixture(); policy["memory"]["min_MemAvailable_bytes"] = 0
        self.assertIn("policy_content_hash_mismatch", self.evaluate(policy, facts, context)["reason_codes"])

    def test_missing_expected_context_closed_owner_or_unknown_prediction_denies(self):
        policy, facts, context = fixture()
        self.assertFalse(gate.evaluate(policy, facts, context, now=NOW)["admitted"])
        context["owner_deadline_utc"] = NOW
        self.assertFalse(self.evaluate(policy, facts, context)["admitted"])
        context["owner_deadline_utc"] = NOW + 600; context["prediction"]["inodes"] = None
        self.assertFalse(self.evaluate(policy, facts, context)["admitted"])

    def test_cpu_memory_and_unobserved_or_pending_operation_denies(self):
        for key, value in (("allocated_cpu_ids", list(range(8, 16))), ("allocated_cpu_ids", list(range(9))),
                           ("mem_available_bytes", 8589934591), ("operation_observation_complete", False),
                           ("pending_operations", [{"operation_id": "uncertain_previous"}])):
            with self.subTest(key=key, value=value):
                policy, facts, context = fixture(); facts[key] = value
                self.assertFalse(self.evaluate(policy, facts, context)["admitted"])

    def test_remote_locked_gate_requires_new_under_lock_sample_and_exact_lock(self):
        policy, facts, context = fixture()
        self.assertTrue(self.evaluate(policy, facts, context)["admitted"])
        self.assertFalse(self.evaluate(policy, facts, context, gate="remote_locked")["admitted"])
        facts.update(lock=dict(context["shared_lock"], held=True), sampled_under_lock=True)
        result = self.evaluate(policy, facts, context, gate="remote_locked")
        self.assertTrue(result["admitted"], result["reasons"])
        facts["lock"]["ino"] += 1
        self.assertFalse(self.evaluate(policy, facts, context, gate="remote_locked")["admitted"])

    def test_early_pass_does_not_override_lock_time_resource_loss(self):
        policy, facts, context = fixture(); early = self.evaluate(policy, facts, context)
        self.assertTrue(early["admitted"])
        facts.update(lock=dict(context["shared_lock"], held=True), sampled_under_lock=True, mem_available_bytes=1)
        self.assertFalse(self.evaluate(policy, facts, context, gate="remote_locked")["admitted"])

    def test_another_filesystem_df_counter_does_not_prove_its_quota(self):
        policy, facts, context = fixture()
        facts["additional_filesystems"] = [{"available_bytes": 100 * 1024 ** 3, "available_inodes": 1000000}]
        result = self.evaluate(policy, facts, context)
        self.assertFalse(result["admitted"])
        self.assertIn("additional_filesystem_quota_scope_unverified", result["reason_codes"])

    def test_repeated_decisions_do_not_triple_debit_a_prediction(self):
        policy, facts, context = fixture(); context["prediction"] = {"bytes": 4 * 1024 ** 3, "inodes": 12000}
        results = [self.evaluate(policy, facts, context) for _ in range(3)]
        self.assertTrue(all(x["admitted"] for x in results))
        self.assertEqual([x["required_headroom"] for x in results], [{"bytes": 8 * 1024 ** 3, "inodes": 24000}] * 3)
        self.assertEqual([x["predictions_debited"] for x in results], [0, 0, 0])

    def test_receipt_revalidation_rejects_forged_binding_or_stale_receipt(self):
        policy, facts, context = fixture(); receipt = self.evaluate(policy, facts, context)
        self.assertTrue(gate.validate_receipt(receipt, context, now=NOW + 1, policy=policy)["admitted"])
        receipt["bindings"]["request_sha256"] = "f" * 64
        with self.assertRaises(ValueError): gate.validate_receipt(receipt, context, now=NOW, policy=policy)
        receipt = self.evaluate(policy, facts, context)
        with self.assertRaises(ValueError): gate.validate_receipt(receipt, context, now=NOW + 121, policy=policy)

    def test_malformed_unknowns_fail_closed_without_files_or_processes(self):
        policy, facts, context = fixture(); facts["additional_filesystems"] = "unknown"
        with patch("builtins.open", side_effect=AssertionError("Evaluator must not read or write files")), \
                patch("subprocess.Popen", side_effect=AssertionError("Evaluator must not spawn")):
            self.assertFalse(self.evaluate(policy, facts, context)["admitted"])
            bad = deepcopy(policy); bad["memory"] = None
            self.assertFalse(self.evaluate(bad, facts, context)["admitted"])


if __name__ == "__main__": unittest.main()
