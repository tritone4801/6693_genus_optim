"""Synthetic fail-closed completion tests; nothing here is native evidence."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import completion
from test_protocol import example_contract, example_receipt, checksum


class CampaignFixture:
    def __init__(self, root):
        self.root = Path(root)
        self.receipts = []
        self.ledger = []
        base = example_contract()
        self.contract = {
            "schema": completion.SCHEMA, "evidence_contract": base,
            "campaign_id": "test_campaign", "epoch_id": "test_epoch", "owner_id": "test_owner",
            "frozen_at": 900, "content": {k: checksum(k) for k in completion.CONTENT_KEYS},
            "repeat_set": "all_comparable_fresh_in_epoch", "failure_policy": "strict_nonpassing_repeat",
            "qualification_fixtures": {},
            "baseline_lock": {"recipe_id": "MME", "locked_at": 1155,
                              "selection_run_ids": ["b_MMM", "b_MME", "b_HHE"]},
            "study_stop": {"registered_at": 900, "condition_id": "pilot_complete",
                           "kind": "bounded_screen_closed", "minimum_screen_attempts": 1,
                           "required_variants": ["candidate1"]}}
        self.contract["content"]["sdc_sha256"] = base["identity"]["constraints_sha256"]
        self.contract["content"]["proof_policy_sha256"] = base["proof_assumptions_sha256"]
        self.owner = {"owner_id": "test_owner", "epoch_id": "test_epoch", "campaign_id": "test_campaign",
                      "started_at": 1000, "ended_at": 2500, "deadline": 29800,
                      "status": "closed", "cost_final": True, "complete_wall_s": 1500,
                      "phase_windows": {
                          "qualification": {"started_at": 1000, "ended_at": 1100, "deadline": 4600},
                          "baseline": {"started_at": 1100, "ended_at": 1600, "deadline": 6500},
                          "screen_and_refine": {"started_at": 1600, "ended_at": 2000, "deadline": 16000},
                          "confirmation": {"started_at": 2000, "ended_at": 2400, "deadline": 7400}}}
        for i, (recipe, area) in enumerate((("MMM", 101), ("MME", 100), ("HHE", 102))):
            self.add("b_" + recipe, recipe=recipe, area=area, start=1100 + i * 20)
        self.add("b_repeat1", recipe="MME", area=100.1, start=1160)
        self.add("b_repeat2", recipe="MME", area=100.2, start=1180)
        self.add("search", variant="candidate1", recipe="MME", area=98, role="search", phase="screen_and_refine", start=1600)
        winner = copy.deepcopy(self.receipts[-1]["candidate"])
        self.contract["winner_lock"] = {"candidate": winner, "locked_at": 1900,
                                       "content": copy.deepcopy(self.contract["content"]),
                                       "selection_run_ids": ["search"]}
        for i in range(3):
            self.add("w_final" + str(i), variant="candidate1", recipe="MME", area=98 + i * .1,
                     role="confirmation", phase="confirmation", start=2000 + i * 20)
        self.add("b_final", recipe="MME", area=100.1, phase="confirmation", start=2060)

    def add(self, run, *, variant="original", recipe="MMM", area=100, role="baseline", phase="baseline", start=1100):
        receipt = example_receipt(run, variant=variant, recipe=recipe, area=area, role=role)
        golden = self.contract["evidence_contract"]["identity"]["golden_sources_sha256"]
        candidate = receipt["candidate"]["sources_sha256"]
        content = self.contract["content"]
        cache_key = completion.precheck_key({"sha256": golden}, {"sha256": candidate}, content)
        receipt["native"] = {
            "operation_id": "op_" + run, "owner_id": self.contract["owner_id"], "epoch_id": self.contract["epoch_id"],
            "campaign_id": self.contract["campaign_id"], "phase": phase, "role": role,
            "content": copy.deepcopy(content), "started_at": start, "ended_at": start + 10,
            "native_started_at": start+1, "native_ended_at": start+9,
            "deadline": min(start + 3000, self.owner["phase_windows"][phase]["deadline"]),
            "terminal": True, "cleanup_complete": True, "stages": [],
            "process": {"host": "cadpc12.ee.columbia.edu", "pid": 100 + len(self.receipts),
                        "boot_id": "synthetic-test-boot", "start_ticks": 10000 + len(self.receipts)},
            "proof_precheck": {"status": "identity" if variant == "original" else "pass",
                               "golden_sources_sha256": golden, "candidate_sources_sha256": candidate, "cache_key": cache_key}}
        self.receipts.append(receipt)
        self.refresh(receipt)
        return receipt

    def refresh(self, receipt):
        native = receipt["native"]
        folder = self.root / receipt["run_id"]
        folder.mkdir(parents=True, exist_ok=True)
        artifacts = []
        def write(kind, value):
            path = folder / (kind + ".json" if not isinstance(value, str) else kind + ".txt")
            path.write_text(value if isinstance(value, str) else json.dumps(value, sort_keys=True), encoding="utf-8")
            artifacts.append({"kind": kind, "path": path.relative_to(self.root).as_posix(),
                              "sha256": completion.digest_file(path)})
            return artifacts[-1]["sha256"]
        if receipt["execution_status"] == "completed" and receipt.get("measurement"):
            checksum_net = write("final_netlist", "SYNTHETIC NETLIST " + receipt["run_id"])
            receipt["netlist_sha256"] = checksum_net
            if receipt.get("proof"):
                receipt["proof"]["revised_netlist_sha256"] = checksum_net
            synth_hash = write("synthesis_log", "SYNTHETIC GENUS " + receipt["run_id"])
            proof_hash = write("final_proof_log", "SYNTHETIC PROOF " + receipt["run_id"])
            native["stages"] = []
            a = native["native_started_at"]
            stage_names = ["synthesis", "final_proof"]
            stage_hashes = [synth_hash, proof_hash]
            if native["proof_precheck"]["status"] == "pass":
                stage_names.insert(0, "precheck")
                stage_hashes.insert(0, write("precheck_log", "SYNTHETIC PRECHECK " + receipt["run_id"]))
            for index, (name, log_hash) in enumerate(zip(stage_names, stage_hashes)):
                process = copy.deepcopy(native["process"])
                process["pid"] += (index+1)*1000
                native["stages"].append({"name": name, "process": process, "started_at": a+index*2,
                                         "ended_at": a+index*2+1, "deadline": native["deadline"],
                                         "elapsed_s": 1, "terminal": True, "exit_code": 0,
                                         "execution_status": "completed", "log_sha256": log_hash,
                                         "netlist_sha256": checksum_net if name == "final_proof" else None})
            write("leaf_areas", [{"instance": "u1", "cell_type": "SYNTHETIC_CELL",
                                  "area_library_area": receipt["measurement"]["area_library_area"]}])
        elif native["phase"] == "qualification":
            log_hash = write("precheck_log", "SYNTHETIC QUALIFICATION " + receipt["run_id"])
            native["stages"] = [{"name": "precheck", "process": dict(native["process"], pid=native["process"]["pid"]+1000),
                                 "started_at": native["native_started_at"], "ended_at": native["native_started_at"]+2,
                                 "elapsed_s": 2, "deadline": native["deadline"], "terminal": True,
                                 "exit_code": 0, "execution_status": "completed", "log_sha256": log_hash}]
        execution = {k: native[k] for k in completion.COMMON}
        receipt["timing"]["native_stage_wall_s"] = {
            "genus": sum(s["elapsed_s"] for s in native["stages"] if s["name"] == "synthesis"),
            "proof": sum(s["elapsed_s"] for s in native["stages"] if s["name"] != "synthesis")}
        execution["run_id"] = receipt["run_id"]
        for key in ("fixture_id", "diagnostic_action_sha256", "trigger_evidence", "contract_drift"):
            if key in native:
                execution[key] = native[key]
        execution_hash = write("execution", execution)
        validation = {k: receipt.get(k) for k in ("run_id", "candidate", "identity", "execution_status", "measurement", "proof")}
        validation.update(content=native["content"], proof_precheck=native["proof_precheck"])
        worker_hash = write("worker_result", {"synthetic": True, "run_id": receipt["run_id"]})
        worker_path = folder / "worker_result.json"
        validation.update(raw_replay_validated=True, worker_result={"sha256": worker_hash,
                          "bytes": worker_path.stat().st_size})
        write("native_validation", validation)
        native["artifacts"] = artifacts
        receipt["audit"]["raw_evidence_sha256"] = completion.digest(sorted(
            ({"kind": a["kind"], "sha256": a["sha256"]} for a in artifacts), key=lambda a: a["kind"]))
        self.ledger[:] = [e for e in self.ledger if e["operation_id"] != native["operation_id"]]
        a, b = native["started_at"], native["ended_at"]
        for state, when in zip(completion.STATES, (a, a+.5, native["native_started_at"], b, b+1, b+2)):
            event = {k: native[k] for k in ("operation_id", "owner_id", "epoch_id", "phase")}
            event.update(run_id=receipt["run_id"], state=state, at=when)
            if state == "terminal":
                event.update(cost_final=True, complete_wall_s=receipt["timing"]["complete_wall_s"], execution_sha256=execution_hash)
            self.ledger.append(event)

    def evaluate(self):
        return completion.evaluate_campaign(self.contract, self.receipts, self.ledger, self.owner, self.root, allow_synthetic=True)


class CompletionTests(unittest.TestCase):
    def setUp(self):
        work = Path(__file__).resolve().parents[1] / "work"
        work.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="completion-test-", dir=work)
        self.addCleanup(self.temp.cleanup)
        self.fixture = CampaignFixture(self.temp.name)

    def result(self):
        return self.fixture.evaluate()

    def assert_invalid(self):
        result = self.result()
        self.assertEqual(result["evaluated_status"], "invalid_evidence", result)
        self.assertFalse(result["target_met"])

    def test_valid_final_three_plus_one_conservative_gain(self):
        result = self.result()
        self.assertEqual(result["evaluated_status"], "complete_target_met", result)
        self.assertAlmostEqual(result["confirmed_gain_fraction"], .018)
        self.assertFalse(result["native_completion_claim_permitted"])
        self.assertEqual(result["status"], "synthetic_fixture_only")

    def test_synthetic_forbidden_by_production_api(self):
        f = self.fixture
        result = completion.evaluate_campaign(f.contract, f.receipts, f.ledger, f.owner, f.root)
        self.assertEqual(result["status"], "invalid_evidence")

    def negative_qualification(self):
        f = self.fixture
        r = f.add("q_negative", variant="candidate1", recipe="MME", role="diagnostic", phase="qualification", start=1020)
        r["schema"] = "auto_vlsi_r9_1_qualification_receipt_v1"
        r["measurement"] = None
        r["proof"].update(status="fail", scope="original_rtl_to_candidate_rtl")
        r["timing"]["native_stage_wall_s"] = {"proof_precheck": 2}
        r["native"].update(deadline=1900, fixture_id="negative")
        r["native"]["proof_precheck"]["status"] = "fail"
        f.contract["qualification_fixtures"]["negative"] = {
            "expected_proof_status": "fail", "candidate_sources_sha256": r["candidate"]["sources_sha256"]}
        f.refresh(r)
        return r

    def test_negative_qualification_expected_rejection_is_not_candidate_failure(self):
        self.negative_qualification()
        self.assertEqual(self.result()["evaluated_status"], "complete_target_met", self.result())

    def test_interrupted_negative_qualification_does_not_establish_expected_failure(self):
        r = self.negative_qualification()
        r["proof"]["normal_completion"] = False
        self.fixture.refresh(r)
        self.assert_invalid()
        self.assertIn("qualification proof lacks normal completion", self.result()["reasons"][0])

    def test_qualification_fixture_not_predeclared_is_invalid(self):
        f = self.fixture
        r = f.add("q_unregistered", role="diagnostic", phase="qualification", start=1020)
        r["schema"] = "auto_vlsi_r9_1_qualification_receipt_v1"
        r["measurement"] = None
        r["proof"]["scope"] = "original_rtl_to_candidate_rtl"
        r["timing"]["native_stage_wall_s"] = {"proof_precheck": 2}
        r["native"].update(deadline=1900, fixture_id="unregistered")
        r["native"]["proof_precheck"]["status"] = "pass"
        f.refresh(r)
        self.assert_invalid()

    def test_missing_predeclared_qualification_fixture_blocks_completion(self):
        f = self.fixture
        f.contract["qualification_fixtures"]["missing_positive"] = {
            "expected_proof_status": "pass", "candidate_sources_sha256": f.receipts[0]["candidate"]["sources_sha256"]}
        result = self.result()
        self.assertEqual(result["evaluated_status"], "blocked_qualification", result)
        self.assertFalse(result["target_met"])

    def test_stage_cost_cannot_be_declared_lower_than_retained_process(self):
        self.fixture.receipts[-1]["timing"]["native_stage_wall_s"]["genus"] = 0
        self.assert_invalid()
        self.assertIn("declared synthesis cost", self.result()["reasons"][0])

    def test_qualified_infeasible_hhe_is_a_valid_control(self):
        f = self.fixture
        r = f.receipts[2]
        r["measurement"].update(setup_wns_s=-1e-12, setup_tns_s=-1e-12, setup_violations=1)
        f.refresh(r)
        result = self.result()
        self.assertEqual(result["evaluated_status"], "complete_target_met", result)
        self.assertEqual(result["rows"][2]["status"], "valid_infeasible")

    def test_final_proof_subprocess_cannot_be_replayed(self):
        f = self.fixture
        r = f.receipts[-1]
        source = f.receipts[-2]
        target_stage = next(s for s in r["native"]["stages"] if s["name"] == "final_proof")
        source_stage = next(s for s in source["native"]["stages"] if s["name"] == "final_proof")
        target_stage["process"] = copy.deepcopy(source_stage["process"])
        artifact = next(a for a in r["native"]["artifacts"] if a["kind"] == "execution")
        path = f.root / artifact["path"]
        execution = json.loads(path.read_text())
        execution["stages"] = copy.deepcopy(r["native"]["stages"])
        path.write_text(json.dumps(execution))
        artifact["sha256"] = completion.digest_file(path)
        terminal = next(e for e in f.ledger if e["operation_id"] == r["native"]["operation_id"] and e["state"] == "terminal")
        terminal["execution_sha256"] = artifact["sha256"]
        r["audit"]["raw_evidence_sha256"] = completion.digest(sorted(
            ({"kind": a["kind"], "sha256": a["sha256"]} for a in r["native"]["artifacts"]), key=lambda a:a["kind"]))
        self.assert_invalid()
        self.assertIn("subprocess birth receipt replay", self.result()["reasons"][0])

    def test_renaming_run_does_not_make_fresh_execution(self):
        self.fixture.receipts[-1]["run_id"] = "renamed"
        self.assert_invalid()

    def test_owner_phase_relabeling_against_execution_receipt(self):
        for field, value in (("owner_id", "another_owner"), ("phase", "screen_and_refine")):
            with self.subTest(field=field):
                original = self.fixture.receipts[-1]["native"][field]
                self.fixture.receipts[-1]["native"][field] = value
                self.assert_invalid()
                self.fixture.receipts[-1]["native"][field] = original

    def test_process_receipt_replay_detected_even_with_new_run_and_operation(self):
        r = self.fixture.receipts[-1]
        r["native"]["process"] = copy.deepcopy(self.fixture.receipts[0]["native"]["process"])
        self.fixture.refresh(r)
        self.assert_invalid()

    def test_three_total_winner_runs_but_one_in_final_is_insufficient(self):
        f = self.fixture
        for index in (6, 7):
            r = f.receipts[index]
            r["role"] = r["native"]["role"] = "search"
            r["native"].update(phase="screen_and_refine", started_at=1650+index*20, ended_at=1660+index*20)
            r["native"].update(native_started_at=1651+index*20, native_ended_at=1659+index*20)
            r["native"]["deadline"] = r["native"]["started_at"] + 3000
            f.refresh(r)
        result = self.result()
        self.assertEqual(result["evaluated_status"], "partial_unconfirmed", result)
        self.assertFalse(result["winner_confirmed"])

    def test_early_failed_winner_blocks_later_three_plus_one(self):
        f = self.fixture
        r = f.add("failed_search", variant="candidate1", recipe="MME", role="search", phase="screen_and_refine", start=1700)
        r["execution_status"] = "timeout"
        r["proof"] = None
        r["measurement"] = None
        r["native"]["proof_precheck"]["status"] = "unknown"
        r["native"]["stages"] = []
        f.refresh(r)
        result = self.result()
        self.assertEqual(result["evaluated_status"], "partial_unconfirmed", result)
        self.assertIn("nonpassing comparable winner", result["reasons"][0])

    def test_missing_hhe_is_blocked_not_weaker_denominator(self):
        f = self.fixture
        r = f.receipts[2]
        r["execution_status"] = "tool_error"
        r["measurement"] = r["proof"] = None
        r["native"]["proof_precheck"]["status"] = "unknown"
        r["native"]["stages"] = []
        f.refresh(r)
        self.assertEqual(self.result()["evaluated_status"], "blocked_qualification")

    def test_failure_deleted_from_receipts_is_detected_by_ledger(self):
        self.fixture.receipts.pop()
        self.assert_invalid()

    def test_stale_netlist_rejected(self):
        f = self.fixture
        artifact = next(a for a in f.receipts[-1]["native"]["artifacts"] if a["kind"] == "final_netlist")
        (f.root / artifact["path"]).write_text("stale netlist", encoding="utf-8")
        self.assert_invalid()

    def test_candidate_cannot_be_used_as_golden(self):
        r = self.fixture.receipts[5]
        r["proof"]["golden_sources_sha256"] = r["candidate"]["sources_sha256"]
        self.fixture.refresh(r)
        self.assert_invalid()

    def test_same_model_name_changed_technology_content_rejected(self):
        r = self.fixture.receipts[5]
        r["native"]["content"]["technology_sha256"] = checksum("different technology, same name")
        self.fixture.refresh(r)
        self.assert_invalid()

    def test_actual_producer_change_invalidates_precheck_cache(self):
        f = self.fixture
        f.contract["content"]["producer_sha256"] = checksum("new producer")
        for r in f.receipts:
            r["native"]["content"] = copy.deepcopy(f.contract["content"])
            f.refresh(r)
        self.assert_invalid()

    def test_unterminated_operation_rejected(self):
        self.fixture.receipts[-1]["native"]["terminal"] = False
        self.assert_invalid()

    def test_unknown_cost_does_not_become_zero(self):
        self.fixture.receipts[-1]["timing"]["cost_final"] = False
        self.assert_invalid()

    def test_deadline_overrun_rejected(self):
        r = self.fixture.receipts[-1]
        r["native"]["deadline"] = r["native"]["ended_at"] - 1
        self.fixture.refresh(r)
        self.assert_invalid()

    def test_no_gain_closure_is_not_target_met(self):
        f = self.fixture
        f.contract["winner_lock"] = None
        final_ids = {r["native"]["operation_id"] for r in f.receipts if r["native"]["phase"] == "confirmation"}
        f.receipts[:] = [r for r in f.receipts if r["native"]["operation_id"] not in final_ids]
        f.ledger[:] = [e for e in f.ledger if e["operation_id"] not in final_ids]
        f.owner["study_closure"] = {"condition_id": "pilot_complete", "evidence_run_ids": ["search"]}
        result = self.result()
        self.assertEqual(result["evaluated_status"], "complete_no_gain", result)
        self.assertFalse(result["winner_confirmed"])
        self.assertFalse(result["target_met"])
        self.assertIsNone(result["confirmed_gain_fraction"])

    def test_no_gain_cannot_use_posthoc_stop_condition(self):
        f = self.fixture
        f.contract["winner_lock"] = None
        f.contract["study_stop"]["registered_at"] = 1600
        self.assert_invalid()

    def test_unregistered_hme_rejected(self):
        f = self.fixture
        f.contract["evidence_contract"]["recipes"]["HME"] = checksum("HME")
        r = f.receipts[5]
        r["candidate"].update(recipe_id="HME", recipe_sha256=checksum("HME"))
        f.refresh(r)
        self.assert_invalid()

    def test_leaf_sum_recomputed_independently(self):
        f = self.fixture
        r = f.receipts[-1]
        artifact = next(a for a in r["native"]["artifacts"] if a["kind"] == "leaf_areas")
        path = f.root / artifact["path"]
        leaves = json.loads(path.read_text())
        leaves[0]["area_library_area"] += 1
        path.write_text(json.dumps(leaves))
        artifact["sha256"] = completion.digest_file(path)
        r["audit"]["raw_evidence_sha256"] = completion.digest(sorted(
            ({"kind": a["kind"], "sha256": a["sha256"]} for a in r["native"]["artifacts"]), key=lambda a:a["kind"]))
        self.assert_invalid()
        self.assertIn("leaf-area summation", self.result()["reasons"][0])

    def test_invalid_numeric_fields_never_hidden(self):
        r = self.fixture.receipts[-1]
        for value in (float("nan"), float("inf"), True):
            with self.subTest(value=value):
                r["measurement"]["area_library_area"] = value
                self.assert_invalid()


if __name__ == "__main__":
    unittest.main()
