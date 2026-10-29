"""Synthetic policy tests only. No Cadence, SSH, PDK, or native proof is used."""
import copy
import hashlib
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol.evidence import ValidationError, analyze, validate_many, validate_receipt


def checksum(value):
    return hashlib.sha256(value.encode()).hexdigest()


def example_contract():
    return {
        "schema": "auto_vlsi_r9_evidence_contract_v1",
        "description": "SYNTHETIC TEST FIXTURE; not project hashes or native evidence",
        "identity": {"golden_sources_sha256": checksum("test-original"),
                     "constraints_sha256": checksum("test-sdc"),
                     "model_id": "SYNTHETIC_MODEL", "toolchain_id": "SYNTHETIC_TOOLCHAIN"},
        "recipes": {name: checksum("test-recipe-" + name) for name in ("MMM", "MME", "HHE", "NEW")},
        "variants": {"original": checksum("test-original"), "candidate1": checksum("test-candidate1")},
        "original_variant_id": "original", "baseline_recipes": ["MMM", "MME", "HHE"],
        "expected_output_bits": 33, "required_repeat_count": 2,
        "target_gain_min": .01, "target_gain_stretch": .03,
        "proof_assumptions_sha256": checksum("test-no-extra-assumptions")}


def example_receipt(run="example_baseline_1", *, variant="original", recipe="MMM", area=100., role="baseline"):
    contract = example_contract()
    netlist = checksum("test-netlist-" + variant + "-" + recipe)
    return {
        "schema": "auto_vlsi_r9_receipt_v1", "run_id": run, "synthetic": True,
        "fresh_execution": True, "role": role, "execution_status": "completed",
        "identity": copy.deepcopy(contract["identity"]),
        "candidate": {"variant_id": variant, "sources_sha256": contract["variants"][variant],
                      "recipe_id": recipe, "recipe_sha256": contract["recipes"][recipe]},
        "netlist_sha256": netlist,
        "audit": {"audited": True, "audit_id": "SYNTHETIC_AUDIT",
                  "raw_evidence_sha256": checksum("synthetic-evidence-" + run)},
        "timing": {"complete_wall_s": 10., "cost_final": True,
                   "native_stage_wall_s": {"genus": 6., "conformal": 2.}},
        "measurement": {"area_library_area": area, "area_basis": "source_liberty_leaf_sum",
                        "setup_wns_s": 0., "setup_tns_s": 0., "setup_violations": 0,
                        "setup_coverage_complete": True, "electrical_coverage_complete": True,
                        "sdc_audit_pass": True, "area_consistency_pass": True,
                        "electrical_applicability": {"transition": True, "capacitance": True, "fanout": False},
                        "electrical_violations": {"transition": 0, "capacitance": 0, "fanout": None}},
        "proof": {"status": "pass", "scope": "original_rtl_to_final_netlist",
                  "golden_sources_sha256": contract["identity"]["golden_sources_sha256"],
                  "candidate_sources_sha256": contract["variants"][variant],
                  "revised_netlist_sha256": netlist,
                  "assumptions_sha256": contract["proof_assumptions_sha256"],
                  "full_top": True, "reset_contract_preserved": True, "normal_completion": True,
                  "blackboxes": 0, "cutpoints": 0, "unmapped_points": 0, "covered_public_output_bits": 33}}


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.contract = example_contract()
        self.receipt = example_receipt()

    def validate(self, receipt):
        return validate_receipt(receipt, self.contract, allow_synthetic=True)

    def analyze(self, receipts, **kwargs):
        return analyze(receipts, self.contract, allow_synthetic=True, **kwargs)

    def test_zero_wns_is_feasible_without_positive_margin(self):
        result = self.validate(self.receipt)
        self.assertEqual(result["status"], "valid_feasible")
        self.assertFalse(result["positive_setup_margin"])
        self.assertIsNone(result["measured_cpu_s"])

    def test_valid_timing_failure_is_not_an_execution_failure(self):
        self.receipt["measurement"].update(setup_wns_s=-1e-12, setup_tns_s=-1e-12, setup_violations=1)
        result = self.validate(self.receipt)
        self.assertEqual(result["status"], "valid_infeasible")
        self.assertFalse(result["eligible"])

    def test_nonzero_electrical_violations_fail_feasibility(self):
        self.receipt["measurement"]["electrical_violations"]["transition"] = 1
        self.assertEqual(self.validate(self.receipt)["status"], "valid_infeasible")

    def test_unknown_coverage_is_rejected_not_infeasible(self):
        self.receipt["measurement"]["electrical_coverage_complete"] = False
        with self.assertRaises(ValidationError):
            self.validate(self.receipt)

    def test_all_frozen_identities_are_checked(self):
        for key in self.contract["identity"]:
            with self.subTest(key=key):
                receipt = copy.deepcopy(self.receipt)
                receipt["identity"][key] = checksum("wrong") if key.endswith("sha256") else "WRONG"
                with self.assertRaises(ValidationError):
                    self.validate(receipt)

    def test_candidate_and_recipe_bindings_are_checked(self):
        for key in ("sources_sha256", "recipe_sha256"):
            with self.subTest(key=key):
                receipt = copy.deepcopy(self.receipt)
                receipt["candidate"][key] = checksum("wrong")
                with self.assertRaises(ValidationError):
                    self.validate(receipt)

    def test_missing_original_proof_is_unknown_and_never_eligible(self):
        self.receipt.pop("proof")
        result = self.validate(self.receipt)
        self.assertEqual(result["status"], "proof_unknown")
        self.assertFalse(result["eligible"])
        self.assertNotIn("area_library_area", result)

    def test_candidate_only_proof_is_rejected(self):
        self.receipt["proof"]["scope"] = "candidate_rtl_to_final_netlist"
        with self.assertRaises(ValidationError):
            self.validate(self.receipt)

    def test_all_proof_source_and_assumption_bindings_are_checked(self):
        for key in ("golden_sources_sha256", "candidate_sources_sha256", "revised_netlist_sha256", "assumptions_sha256"):
            with self.subTest(key=key):
                receipt = copy.deepcopy(self.receipt)
                receipt["proof"][key] = checksum("wrong")
                with self.assertRaises(ValidationError):
                    self.validate(receipt)

    def test_blackboxes_cuts_unmapped_and_output_loss_are_rejected(self):
        for key, value in (("blackboxes", 1), ("cutpoints", 1), ("unmapped_points", 1), ("covered_public_output_bits", 32)):
            with self.subTest(key=key):
                receipt = copy.deepcopy(self.receipt)
                receipt["proof"][key] = value
                with self.assertRaises(ValidationError):
                    self.validate(receipt)

    def test_proof_counterexample_has_separate_status(self):
        self.receipt["proof"]["status"] = "fail"
        result = self.validate(self.receipt)
        self.assertEqual(result["status"], "proof_failed")
        self.assertFalse(result["eligible"])

    def test_bool_nan_and_infinity_are_not_measurements(self):
        for field in ("area_library_area", "setup_wns_s", "setup_tns_s"):
            for value in (True, float("nan"), float("inf"), -float("inf")):
                with self.subTest(field=field, value=value):
                    receipt = copy.deepcopy(self.receipt)
                    receipt["measurement"][field] = value
                    with self.assertRaises(ValidationError):
                        self.validate(receipt)

    def test_bool_nan_negative_wall_are_rejected(self):
        for value in (True, float("nan"), -1.):
            with self.subTest(value=value):
                receipt = copy.deepcopy(self.receipt)
                receipt["timing"]["complete_wall_s"] = value
                with self.assertRaises(ValidationError):
                    self.validate(receipt)

    def test_nonapplicable_electrical_limit_needs_null(self):
        self.receipt["measurement"]["electrical_violations"]["fanout"] = 0
        with self.assertRaises(ValidationError):
            self.validate(self.receipt)

    def test_all_error_classes_retain_real_observed_wall(self):
        receipts = []
        for index, status in enumerate(("tool_error", "timeout", "incomplete")):
            receipt = example_receipt("error_" + str(index))
            receipt["execution_status"] = status
            receipt["timing"]["cost_final"] = status != "incomplete"
            receipt.pop("measurement")
            receipt.pop("proof")
            receipts.append(receipt)
        result = self.analyze(receipts, owner_elapsed_s=35.)
        self.assertEqual(result["complete_trial_wall_sum_s"], 30.)
        self.assertEqual(result["owner_nontrial_wall_s"], 5.)
        self.assertFalse(result["cost_accounting_final"])
        self.assertEqual(result["statuses"], {"tool_error": 1, "timeout": 1, "incomplete": 1})

    def test_nested_stage_times_cannot_be_added_as_extra_credit(self):
        self.receipt["timing"]["native_stage_wall_s"]["genus"] = 9.
        with self.assertRaises(ValidationError):
            self.validate(self.receipt)

    def test_owner_interval_must_enclose_trial(self):
        self.receipt["timing"].update(owner_start_elapsed_s=100., owner_end_elapsed_s=105.)
        with self.assertRaises(ValidationError):
            self.validate(self.receipt)

    def test_owner_total_cannot_be_below_serial_trial_sum(self):
        with self.assertRaises(ValidationError):
            self.analyze([self.receipt], owner_elapsed_s=9.)

    def comparison(self):
        return [example_receipt("baseline_" + recipe + "_" + str(i), recipe=recipe, area=area)
                for recipe, values in (("MMM", (100., 98.)), ("MME", (95., 96.)), ("HHE", (94., 94.2)))
                for i, area in enumerate(values)] + [
                    example_receipt("search_1", variant="candidate1", recipe="NEW", area=91., role="search"),
                    example_receipt("confirm_1", variant="candidate1", recipe="NEW", area=93., role="confirmation")]

    def test_strongest_baseline_min_and_winner_max_are_used(self):
        result = self.analyze(self.comparison())
        self.assertEqual(result["baseline"]["recipe_id"], "HHE")
        self.assertEqual(result["baseline"]["minimum_area"], 94.)
        self.assertEqual(result["confirmed_candidate"]["maximum_repeat_area"], 93.)
        self.assertAlmostEqual(result["confirmed_gain_fraction"], 1. / 94.)
        self.assertAlmostEqual(result["observed_best"]["gain_fraction"], 3. / 94.)
        self.assertEqual(result["target_status"], "synthetic_demonstration_only")
        self.assertFalse(result["native_performance_claim"])

    def test_fewer_than_two_repeats_cannot_confirm(self):
        result = self.analyze(self.comparison()[:-1])
        self.assertIsNone(result["confirmed_gain_fraction"])
        self.assertEqual(result["target_status"], "unconfirmed")

    def test_freshest_strongest_baseline_needs_its_own_repeat(self):
        rows = self.comparison()
        rows = [row for row in rows if row["run_id"] != "baseline_HHE_1"]
        result = self.analyze(rows)
        self.assertIsNone(result["confirmed_gain_fraction"])
        self.assertIn("baseline", result["reason"])

    def test_two_search_rows_without_confirmation_do_not_confirm(self):
        rows = self.comparison()
        rows[-1]["role"] = "search"
        self.assertIsNone(self.analyze(rows)["confirmed_gain_fraction"])

    def test_relabelled_evidence_cannot_create_independent_repeats(self):
        rows = self.comparison()
        rows[-1]["audit"]["raw_evidence_sha256"] = rows[-2]["audit"]["raw_evidence_sha256"]
        self.assertIsNone(self.analyze(rows)["confirmed_gain_fraction"])

    def test_recipe_only_improvement_is_not_excluded(self):
        rows = self.comparison()
        for index, role in ((-2, "search"), (-1, "confirmation")):
            rows[index] = example_receipt("flow_" + role, variant="original", recipe="NEW", area=92., role=role)
        self.assertAlmostEqual(self.analyze(rows)["confirmed_gain_fraction"], 2. / 94.)

    def test_duplicate_run_id_is_rejected(self):
        result = validate_many([self.receipt, self.receipt], self.contract, allow_synthetic=True)
        self.assertEqual(result[-1]["status"], "rejected")

    def test_synthetic_data_requires_explicit_opt_in(self):
        with self.assertRaises(ValidationError):
            validate_receipt(self.receipt, self.contract)

    def test_rejected_record_cost_is_retained_and_claim_blocked(self):
        rows = self.comparison()
        bad = example_receipt("bad_identity")
        bad["identity"]["model_id"] = "WRONG"
        result = self.analyze(rows + [bad])
        self.assertEqual(result["complete_trial_wall_sum_s"], 90.)
        self.assertFalse(result["cost_accounting_final"])
        self.assertIsNone(result["confirmed_gain_fraction"])
        self.assertEqual(result["target_status"], "unconfirmed")

    def test_cpu_cost_is_not_inferred_from_cores_times_wall(self):
        result = self.analyze(self.comparison())
        self.assertIsNone(result["cpu_seconds"])

    def test_old_cached_results_do_not_supply_fresh_confirmation(self):
        rows = self.comparison()
        rows[-1]["fresh_execution"] = False
        self.assertIsNone(self.analyze(rows)["confirmed_gain_fraction"])

    def test_missing_hhe_cannot_be_hidden_behind_weaker_baseline(self):
        rows = [r for r in self.comparison() if r["candidate"]["recipe_id"] != "HHE"]
        result = self.analyze(rows)
        self.assertIsNone(result["confirmed_gain_fraction"])
        self.assertEqual(result["missing_baseline_recipes"], ["HHE"])

    def test_failed_repeat_cannot_be_dropped_from_confirmation(self):
        rows = self.comparison()
        failed = example_receipt("confirm_failure", variant="candidate1", recipe="NEW", area=91., role="confirmation")
        failed["measurement"].update(setup_wns_s=-1e-12, setup_tns_s=-1e-12, setup_violations=1)
        self.assertIsNone(self.analyze(rows + [failed])["confirmed_gain_fraction"])


if __name__ == "__main__":
    unittest.main()
