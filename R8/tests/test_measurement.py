"""Research-critical boundaries; actual discovery fixtures are not DUT PPA."""
from pathlib import Path
import tempfile
import unittest

from genus_random.metrics import (MetricsError, assess_ppa, normalize_quantity,
    parse_design_rules_report, parse_discovery, parse_qor_report,
    parse_worst_timing_report, validate_unit_manifest, representable_load)
from genus_random.technology import TechnologyError, extract_reference_capacitance


FIXTURES = Path(__file__).parent / "fixtures" / "native_discovery_002"
ROOT = Path(__file__).resolve().parents[1]


class CapturedNativeMeasurementTests(unittest.TestCase):
    def test_discovery_is_not_a_qualified_measurement(self):
        record = parse_discovery(FIXTURES)
        self.assertEqual(record["status"], "complete")
        self.assertFalse(record["technology_qualified"])
        self.assertFalse(record["setting_domain_qualified"])
        self.assertFalse(record["sha256_measurement"])
        self.assertTrue(any(x["name"] == "get_units" for x in record["unsupported_queries"]))

    def test_truncated_discovery_cannot_complete(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            path = Path(directory) / "discovery.tsv"
            path.write_text((FIXTURES / path.name).read_text().split("completion\tdiscovery")[0])
            with self.assertRaises(MetricsError):
                parse_discovery(path)

    def test_actual_native_qor_and_explicit_no_rule(self):
        result = parse_qor_report((FIXTURES / "discovery_qor.rpt").read_text())
        self.assertEqual(result["leaf_count"], 27)
        self.assertEqual(result["cell_area_native"], 59.953)
        self.assertEqual(result["area_report_mode"], "physical library")
        self.assertEqual(result["groups"]["clk"]["critical_path_slack_raw"], 470.1)
        rules = parse_design_rules_report((FIXTURES / "discovery_rules.rpt").read_text())["rules"]
        self.assertEqual(rules["transition"]["violation_count"], 0)
        self.assertIsNone(rules["fanout"]["violation_count"])
        self.assertEqual(rules["fanout"]["status"], "no_constraints")

    def test_truncated_qor_or_missing_rule_does_not_become_zero(self):
        qor = (FIXTURES / "discovery_qor.rpt").read_text().split("Hostname")[0]
        with self.assertRaises(MetricsError): parse_qor_report(qor)
        rules = (FIXTURES / "discovery_rules.rpt").read_text().replace("Max_capacitance design rule: no violations.", "")
        with self.assertRaises(MetricsError): parse_design_rules_report(rules)

    def test_rounded_negative_native_headline_cannot_pass(self):
        text = (FIXTURES / "discovery_timing.rpt").read_text().split("Path 2:")[0]
        self.assertAlmostEqual(parse_worst_timing_report(text)["slack_s"], 470e-12)
        text = text.replace("Path 1: MET (470 ps)", "Path 1: VIOLATED (-0 ps)").replace("Slack:=     470", "Slack:=       0")
        with self.assertRaises(MetricsError): parse_worst_timing_report(text)

    def test_dimensional_mismatch_requires_native_probe(self):
        # Explicit synthetic physical-unit boundary; not native qualification.
        manifest = {"schema": "native_unit_manifest_v1", "input_time_unit": "1ns",
                    "database_time_unit": "1ps", "report_time_unit": "1ps",
                    "input_capacitance_unit": "1pF", "database_capacitance_unit": "1fF",
                    "report_capacitance_unit": "1fF", "unit_sources": {}}
        for field in tuple(manifest):
            if field.endswith("_unit"): manifest["unit_sources"][field] = "synthetic unit boundary"
        manifest["observations"] = {
            "clock_period": {"expected_SI": 1e-9, "input_value": 1.0, "database_value": 1000, "native_source": "synthetic clock"},
            "input_transition": {"expected_SI": 50e-12, "input_value": .05, "database_value": 50, "native_source": "synthetic slew"},
            "output_load": {"expected_SI": 1e-15, "input_value": .001, "database_value": 1, "native_source": "synthetic load"}}
        self.assertTrue(validate_unit_manifest(manifest)["validated"])
        manifest["database_time_unit"] = "1ns"
        with self.assertRaises(MetricsError): validate_unit_manifest(manifest)
        with self.assertRaises(MetricsError): normalize_quantity(0, "ps", "time")

    def test_actual_locked_reference_pin_capacitance(self):
        path = ROOT / "vendor/tutorial_genus/lib/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib"
        if not path.exists(): self.skipTest("locked technology not downloaded")
        result = extract_reference_capacitance(path)
        self.assertEqual(result["selected_raw_value"], .643178)
        self.assertAlmostEqual(result["resolved_load_per_output_F"] / 1e-15, 2.572712)
        self.assertFalse(result["native_cell_availability_qualified"])
        with self.assertRaises(TechnologyError): extract_reference_capacitance(path, cell="missing_cell")

    def test_signed_negative_nan_missing_and_electrical_exclusion(self):
        # Synthetic evaluator-boundary metrics only.
        record = dict(schema="native_measurement_v1", evidence_status="valid", area_unit="library_area",
                      mapped_standard_cell_area=1.0, worst_setup_slack_s=1e-12, setup_tns_s=0.0,
                      setup_violations=0, max_transition_violations=0, max_capacitance_violations=0,
                      fanout_violations=0, unclassified_functional_endpoints=0, unresolved_cells=0,
                      unintended_latches=0, coverage_complete=True, settings_verified=True,
                      identity_verified=True, signed_slack_precision_qualified=True,
                      electrical_inventory_complete=True, leaf_area_crosschecked=True)
        self.assertTrue(assess_ppa(record)["ppa_feasible"])
        self.assertFalse(assess_ppa({**record, "worst_setup_slack_s": -1e-24, "setup_tns_s": -1e-24, "setup_violations": 1})["ppa_feasible"])
        self.assertFalse(assess_ppa({**record, "max_transition_violations": 1})["ppa_feasible"])
        for change in ({"worst_setup_slack_s": float("nan")}, {"setup_tns_s": None}, {"coverage_complete": False}, {"setup_violations": None}):
            with self.assertRaises(MetricsError): assess_ppa({**record, **change})

    def test_declared_native_capacitance_grid_is_exact_and_not_one_percent_tolerance(self):
        # Software boundary for the installed native change_cap_precision policy.
        result = representable_load(2.572712e-15, ["2.573", "2.573"])
        self.assertEqual(result["effective_output_load_F"], 2.573e-15)
        self.assertAlmostEqual(result["absolute_residual_F"] / 1e-15, .000288)
        for values in (["2.6", "2.6"], ["2.572712", "2.572712"], [], ["NaN"]):
            with self.assertRaises(MetricsError): representable_load(2.572712e-15, values)
        with self.assertRaises(MetricsError): representable_load(2.572712e-15, ["2.6"], 1e-16)


if __name__ == "__main__": unittest.main()
