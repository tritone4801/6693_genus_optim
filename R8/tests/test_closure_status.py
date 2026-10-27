"""Acceptance D: actual status consumers and finalization/publication boundary.

Only external functional execution and reporting are mocked. No EDA, SSH,
plotting or archive creation occurs, and no historical receipt is modified.
"""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from genus_random.campaign import Campaign
from genus_random.closure_status import derive_selection, derive_status, workspace_status
from genus_random.ledger import atomic_json

PROJECT = Path(__file__).resolve().parents[1]


def complete_gates():
    return {"campaign_execution": {"status": "completed"},
            "technology_qualification": {"status": "qualified_equivalent"},
            "original_rtl_validation": {"status": "passed"},
            "selected_artifact_preservation": {"status": "passed"},
            "required_final_checks": {"status": "passed"},
            "evidence_closure": {"status": "complete"},
            "budget_terminal": {"status": "closed_verified"},
            "archive_validation": {"status": "passed"},
            "seed_winner_confirmed": {"11": True, "29": True, "47": True}}


class StudyStatusTests(unittest.TestCase):
    def status(self, gates, publication=None, **kwargs):
        return derive_status(gates, study_id="software_status_fixture", physical_model_id="fixture_model",
                             publication_result=publication, **kwargs)

    def test_all_required_gates_and_publication_can_complete(self):
        status = self.status(complete_gates(), {"status": "published"})
        self.assertEqual(status["overall_status"], "complete")
        self.assertEqual(status["unmet_required_gates"], [])

    def test_three_confirmed_seeds_do_not_replace_missing_or_failed_final_functional(self):
        for value in (None, {"status": "unknown"}, {"status": "failed"}):
            with self.subTest(final=value):
                gates = complete_gates(); gates["required_final_checks"] = value
                status = self.status(gates, {"status": "published"})
                self.assertEqual(status["seed_winner_confirmed"], {"11": True, "29": True, "47": True})
                self.assertEqual(status["overall_status"], "evidence_incomplete")
                self.assertIn("required_final_checks_status", status["unmet_required_gates"])

    def test_unknown_budget_terminal_cannot_complete(self):
        gates = complete_gates(); gates["budget_terminal"] = {"status": "unknown"}
        status = self.status(gates, {"status": "published"})
        self.assertEqual(status["overall_status"], "evidence_incomplete")
        self.assertIn("budget_terminal_status", status["unmet_required_gates"])

    def test_pending_or_missing_publication_does_not_become_complete(self):
        for publication in (None, {"status": "pending_publication"}, {"status": "missing_sidecar"}):
            with self.subTest(publication=publication):
                status = self.status(complete_gates(), publication)
                self.assertEqual(status["historical_study_status"], "complete")
                self.assertEqual(status["overall_status"], "pending_publication")
                self.assertIn("delivery_status", status["unmet_required_gates"])

    def test_unresolved_technology_is_not_overridden_by_complete_repair_or_published_report(self):
        gates = complete_gates(); gates["technology_qualification"] = {"status": "unresolved"}
        status = self.status(gates, {"status": "published"}, repair_status="software_repairs_delivered")
        self.assertEqual(status["delivery_status"], "published")
        self.assertEqual(status["repair_task_status"], "software_repairs_delivered")
        self.assertEqual(status["technology_qualification_status"], "unresolved")
        self.assertEqual(status["overall_status"], "evidence_incomplete")
        self.assertFalse(status["published_blocking_report_is_study_complete"])

    def test_revised_model_qualification_is_retained_when_baseline_is_infeasible(self):
        gates = complete_gates()
        gates.update(technology_qualification={"status": "qualified_revised"},
                     baseline_admission={"status": "infeasible"},
                     campaign_execution={"status": "not_run_baseline_infeasible"},
                     required_final_checks={"status": "not_run"})
        status = self.status(gates)
        self.assertEqual(status["technology_qualification_status"], "qualified_revised")
        self.assertEqual(status["gate_evidence"]["baseline_admission"]["status"], "infeasible")
        self.assertEqual(status["overall_status"], "evidence_incomplete")

    def test_live_workspace_summaries_are_not_verified_full_study_evidence(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / "tests", prefix=".status_fixture_") as temp:
            root = Path(temp)
            atomic_json(root / "repair/closure_20261024_r1/qualification/technology_qualification.json",
                        {"status": "qualified_equivalent", "physical_model_id": "fixture_model"})
            atomic_json(root / "runs/functional_001/functional.json", {"status": "passed"})
            atomic_json(root / "runs/final_functional_47/functional.json", {"status": "passed"})
            status = workspace_status(root, [{"seed": seed, "confirmed": True} for seed in (11, 29, 47)])
            self.assertEqual(status["overall_status"], "evidence_incomplete")
            self.assertEqual(status["original_rtl_validation_status"], "reported_passed")
            self.assertEqual(status["budget_terminal_status"], "unknown")
            self.assertEqual(status["delivery_status"], "pending_publication")


class SelectionCertificationTests(unittest.TestCase):
    def trial(self):
        return {"run_id": "software_selection_fixture", "configuration": {"syn_opt_effort": "high"}, "eligible": True,
                "measurement": {"evidence_status": "valid", "ppa_feasible": True, "eligible": False,
                                "identity_verified": True, "coverage_complete": True,
                                "artifacts": {"netlist": {"path": "fixture/final.v", "sha256": "a" * 64}}},
                "preservation": {"qualified": True, "preservation_status": "pass", "artifact_sha256": "a" * 64}}

    def selection(self, trial):
        return derive_selection(trial, {"path": "fixture/proof.json", "sha256": "b" * 64},
                                model_id="fixture_model", experiment_id="fixture_experiment",
                                historical_receipt_ref={"path": "fixture/trial.json", "sha256": "c" * 64})

    def test_preproof_measurement_and_final_certification_remain_separate(self):
        trial = self.trial(); before = deepcopy(trial); selected = self.selection(trial)
        self.assertFalse(selected["measurement"]["eligible"])
        self.assertTrue(selected["certification"]["eligible"])
        self.assertEqual(selected["certification"]["netlist_sha256"], "a" * 64)
        self.assertEqual(selected["certification"]["proof_receipt_sha256"], "b" * 64)
        self.assertEqual(selected["certification"]["physical_model_id"], "fixture_model")
        self.assertEqual(trial, before)

    def test_unproved_trial_or_wrong_exact_artifact_is_rejected(self):
        for change in ("unproved", "wrong_artifact"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                trial = self.trial()
                if change == "unproved": trial["eligible"] = False
                else: trial["preservation"]["artifact_sha256"] = "d" * 64
                self.selection(trial)


class FinalizeBoundaryTests(unittest.TestCase):
    def run_finalize(self, root, functional_status, *, cached=False):
        events = []
        class OwnerBudget:
            def __init__(self): self.status = "active"
            def phase(self, phase):
                if phase != "finalize_47": raise AssertionError("Unexpected owner")
                return {"status": self.status, "deadline_utc": time.time() + 600}
            def remaining(self, phase): return 600
            def snapshot(self): return {"phases": {"finalize_47": {"status": self.status}}}
            def close_phase(self, phase, status):
                events.append(("close_phase", phase, status)); self.status = status
        owner = OwnerBudget()
        campaign = object.__new__(Campaign); campaign.root = root; campaign.budget = owner
        campaign.engine = SimpleNamespace(sources=[], prove=Mock(side_effect=AssertionError("No EDA permitted")))
        campaign.frozen = lambda: [{}, {}, {"reference_complete_median_s": 1}]
        atomic_json(root / "results/trials/measured.json", {"eligible": True, "run_id": "measured",
                    "configuration_id": "fixture", "elapsed_seconds": 1,
                    "measurement": {"mapped_standard_cell_area": 1}})
        campaign.save({"seed": 47, "attempts": ["measured"], "confirmed": True, "selected_run_id": "measured"})
        receipt = root / "runs/final_functional_47/functional.json"
        if cached: atomic_json(receipt, {"status": functional_status, "software_fixture_only": True})
        def functional_run(actual_root, output, *, phase_id):
            self.assertEqual(actual_root, root); self.assertEqual(phase_id, "finalize_47")
            self.assertEqual(owner.phase(phase_id)["status"], "active")
            self.assertEqual(output, receipt.parent)
            events.append(("functional", phase_id, functional_status))
            result = {"status": functional_status, "software_fixture_only": True}; atomic_json(receipt, result)
            return result
        runner = Mock(side_effect=functional_run)
        module = SimpleNamespace(run=runner)
        spec = SimpleNamespace(loader=SimpleNamespace(exec_module=Mock()))
        with patch("importlib.util.spec_from_file_location", return_value=spec), \
                patch("importlib.util.module_from_spec", return_value=module), \
                patch("genus_random.reporting.write_seed_report") as seed_report, \
                patch("genus_random.reporting.aggregate", side_effect=AssertionError("Reporting belongs after scientific closure")) as aggregate, \
                patch("genus_random.packaging.build", side_effect=AssertionError("Publication belongs to C4")) as packaging:
            result = campaign.finalize(47, aggregate=True)
            aggregate.assert_not_called(); packaging.assert_not_called()
        self.assertTrue(result["confirmed"]); self.assertTrue(result["seed_winner_confirmed"])
        self.assertEqual(result["delivery_status"], "pending_publication")
        self.assertTrue(result["post_scientific_reporting_required"])
        self.assertNotEqual(result["overall_status"], "complete")
        self.assertEqual(campaign.seed(47), result)
        self.assertEqual(events[-1][0], "close_phase")
        if cached: runner.assert_not_called()
        else: runner.assert_called_once(); self.assertEqual(events[0][0], "functional")
        campaign.engine.prove.assert_not_called()
        return result

    def test_actual_finalize_pass_defers_reporting_and_publication_to_c4(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / "tests", prefix=".finalize_status_") as temp:
            result = self.run_finalize(Path(temp), "passed")
            self.assertEqual(result["finalization_status"], "confirmed")
            self.assertEqual(result["required_final_checks_status"], "passed")

    def test_actual_finalize_functional_failure_retains_confirmation_without_complete(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / "tests", prefix=".finalize_status_") as temp:
            result = self.run_finalize(Path(temp), "failed")
            self.assertEqual(result["finalization_status"], "finalization_incomplete")
            self.assertEqual(result["required_final_checks_status"], "failed")

    def test_existing_failed_final_receipt_is_preserved_without_free_retry(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / "tests", prefix=".finalize_status_") as temp:
            result = self.run_finalize(Path(temp), "failed", cached=True)
            self.assertEqual(result["required_final_checks_status"], "failed")


if __name__ == "__main__": unittest.main()
