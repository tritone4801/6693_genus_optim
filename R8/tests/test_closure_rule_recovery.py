"""Captured nonzero Genus reports and narrow offline failure boundaries."""
from pathlib import Path
import csv
import hashlib
import json
import tempfile
import unittest

from genus_random.metrics import (MetricsError, parse_design_rules_report, parse_native_run,
                                 _crosscheck_rule_inventory)
from tools.recover_rule_metrics import assessment, TRIALS

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/closure_rules"


class CapturedRuleReportTests(unittest.TestCase):
    def setUp(self):
        self.real = (FIXTURES / "seed_11_random_09.rpt").read_text()
        self.zero = (FIXTURES / "zero_and_no_constraints.rpt").read_text()

    def test_all_four_original_formats_and_exact_source_bindings(self):
        provenance = json.loads((FIXTURES / "provenance.json").read_text())
        for row in provenance["fixtures"]:
            path = ROOT / row["fixture"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row["sha256"])
        for trial in TRIALS:
            with self.subTest(trial=trial):
                rules = parse_design_rules_report((FIXTURES / (trial + ".rpt")).read_text())["rules"]
                transition = rules["transition"]
                self.assertEqual(transition["state"], "nonzero_violations")
                self.assertEqual(transition["native_reported_violation_count"], 124)
                self.assertEqual(transition["listed_violation_objects"], 113)
                self.assertEqual(len({row["object"] for row in transition["rows"]}), 113)
                self.assertEqual({row["other_violations_on_net"] for row in transition["rows"]}, {123})
                self.assertFalse(transition["other_violations_annotations_are_additive"])
                self.assertEqual(rules["capacitance"]["state"], "zero_violations")
                self.assertEqual(rules["fanout"]["state"], "no_applicable_constraint")
                self.assertIsNone(rules["fanout"]["violation_count"])

    def test_actual_zero_is_explicit_and_no_constraint_is_not_zero(self):
        rules = parse_design_rules_report(self.zero)["rules"]
        self.assertEqual(rules["transition"]["state"], "zero_violations")
        self.assertEqual(rules["transition"]["violation_count"], 0)
        self.assertIsNone(rules["fanout"]["violation_count"])

    def test_missing_duplicate_contradictory_or_unknown_section_is_rejected(self):
        first = "Max_transition design rule (violation total = 124)"
        cases = [self.real.replace(first, ""),
                 self.real + "\nMax_transition design rule: no violations.\n",
                 self.real.replace(first, first + "\nMax_transition design rule: no violations."),
                 self.real.replace(first, "Max_transition design rule: unsupported summary.")]
        for text in cases:
            with self.subTest(text=text[:35]), self.assertRaises(MetricsError):
                parse_design_rules_report(text)

    def test_truncated_table_or_missing_tail_rule_cannot_become_zero(self):
        cases = [self.real.split("Max_capacitance")[0],
                 self.real.replace("Pin                                                Slew           Max     Violation", "Pin Slew"),
                 self.real.replace("201           200             1", "201           200", 1),
                 self.real.replace("violation total = 124", "violation total = 1")]
        for text in cases:
            with self.subTest(text=text[:35]), self.assertRaises(MetricsError):
                parse_design_rules_report(text)

    def test_duplicate_row_or_orphan_annotation_is_rejected(self):
        lines = self.real.splitlines()
        for text in (self.real.replace(lines[18], lines[18] + "\n" + lines[18], 1),
                     self.real.replace(lines[17], lines[17] + "\n" + lines[19], 1)):
            with self.assertRaises(MetricsError): parse_design_rules_report(text)

    def test_complete_inventory_resolves_rounded_nonzero_without_equating_counts(self):
        parsed = parse_design_rules_report(self.real)
        path = ROOT / "runs/remote/seed_11_random_09_syn/native/electrical.tsv"
        electrical = list(csv.DictReader(path.read_text().splitlines()[:-1], delimiter="\t"))
        check = _crosscheck_rule_inventory(parsed, electrical)
        self.assertEqual(check["transition"]["checked_object_violations"], 113)
        self.assertEqual(check["transition"]["native_reported_violations"], 124)
        self.assertEqual(check["fanout"]["applicable_object_count"], 0)
        self.assertEqual(check["fanout"]["state"], "no_applicable_constraint")

    def test_dropped_detail_wrong_precision_or_zero_contradiction_is_rejected(self):
        parsed = parse_design_rules_report(self.real)
        electrical = list(csv.DictReader((ROOT / "runs/remote/seed_11_random_09_syn/native/electrical.tsv").read_text().splitlines()[:-1], delimiter="\t"))
        changed = json.loads(json.dumps(parsed)); changed["rules"]["transition"]["rows"].pop()
        with self.assertRaises(MetricsError): _crosscheck_rule_inventory(changed, electrical)
        changed = json.loads(json.dumps(parsed)); changed["rules"]["transition"]["rows"][0]["actual_raw"] = "202"
        with self.assertRaises(MetricsError): _crosscheck_rule_inventory(changed, electrical)
        with self.assertRaises(MetricsError): _crosscheck_rule_inventory(parse_design_rules_report(self.zero), electrical)

    def test_missing_required_transition_limit_is_not_a_feasible_no_constraint(self):
        text = self.zero.replace("Max_transition design rule: no violations.", "Max_transition design rule: no constraints.")
        parsed = parse_design_rules_report(text)
        self.assertIsNone(parsed["rules"]["transition"]["violation_count"])
        with self.assertRaises(MetricsError): _crosscheck_rule_inventory(parsed, [])

    def test_missing_original_marker_stays_missing_and_rejects(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "repair/closure_20261024_r1/tests") as temp:
            directory = Path(temp)
            with self.assertRaises((MetricsError, OSError)): parse_native_run(directory)
            self.assertFalse((directory / "native_complete.txt").exists())


class CompleteRecoveryTests(unittest.TestCase):
    def test_four_complete_actual_reparses_are_infeasible_and_do_not_change_history(self):
        tracked = [ROOT / "runs/ledger.jsonl"] + [ROOT / "results/trials" / (name + ".json") for name in TRIALS]
        before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked}
        for trial in TRIALS:
            with self.subTest(trial=trial):
                result = assessment(ROOT, trial)
                self.assertEqual(result["recovery_status"], "valid_infeasible", result["diagnostics"])
                self.assertEqual(result["evidence_status"], "valid")
                self.assertFalse(result["ppa_feasible"])
                self.assertFalse(result["eligible"])
                self.assertEqual(result["proof_status"], "not_run")
                self.assertEqual(result["technology_qualification_status"], "unresolved")
                measurement = result["measurement"]
                self.assertTrue(measurement["identity_verified"])
                self.assertTrue(measurement["coverage_complete"])
                self.assertEqual(measurement["max_transition_violations"], 113)
                self.assertGreater(measurement["worst_setup_slack_s"], 0)
                self.assertEqual(measurement["electrical_rule_states"]["fanout"], "no_applicable_constraint")
                self.assertFalse(Path(measurement["native_evidence"]["directory"]).is_absolute())
        self.assertEqual(before, {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked})


if __name__ == "__main__": unittest.main()
