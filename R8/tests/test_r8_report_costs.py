"""Focused report integration checks. No rendering, EDA or report publication."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("r8_report",ROOT/"tools/r8_build_report.py")
report=importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

def fixture():
    return {"schema":"r8_delivery_costs_v1",
        "phases":[
            {"phase_id":"done","name":"done","status":"complete","allowance_s":5700,
             "charged_s":1000.25,"unused_s":4699.75,"conservative_tail_charge_s":300},
            {"phase_id":"active","name":"active","status":"active","allowance_s":3900,
             "charged_s":None,"unused_s":None},
            {"phase_id":"future","name":"future","status":"not_started","allowance_s":300,
             "charged_s":None,"unused_s":None}],
        "R8_closed_phase_charge_s":1000.25,"R8_owner_charge_is_final":False,
        "R8_closed_phase_conservative_tail_charge_s":300,"R8_closed_phase_prestart_charge_s":5.5,
        "native_wall":{"known_sum":80,"known_count":1,"record_count":2,"unknown_count":1,"total":None},
        "native_cpu":{"known_sum":40,"known_count":1,"record_count":2,"unknown_count":1,"total":None},
        "trial_full_wall":{"known_sum":95,"known_count":1,"record_count":2,"unknown_count":1,"total":None},
        "failed_or_ineligible_trials":{"count":1,"full_wall":{"known_sum":12,"total":12}},
        "history":{"R7_B":{"charged_s":4605.025825594519,"native_elapsed_nested_s":None,"native_cpu_s":None},
                   "R6_B":{"charged_s":910.2480656532904,"native_elapsed_nested_s":None,"native_cpu_s":None},
                   "A":{"charged_s":3136.633381303797,"native_elapsed_nested_s":None,"native_cpu_s":None}}}

class ReportCosts(unittest.TestCase):
    def setUp(self):
        self.base=(ROOT/"reports/build/test_r8_report_costs").resolve()
        self.base.mkdir(parents=True,exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(prefix="cost-",dir=self.base)
        self.root=Path(self.tmp.name).resolve()
        self.assertTrue(self.root.is_relative_to(self.base))
    def tearDown(self):
        self.assertTrue(self.root.resolve().is_relative_to(self.base))
        self.tmp.cleanup()
    def write(self,value,name="costs.json"):
        p=self.root/name
        p.write_text(json.dumps(value),encoding="utf-8")
        return p
    def test_finalizer_snapshot_preserves_nulls_and_all_coverage(self):
        source=fixture()
        phases,detail=report.read_costs(self.write(source))
        self.assertEqual(detail,source)
        self.assertIsNone(phases[1]["charged_s"])
        self.assertIsNone(phases[2]["unused_s"])
        self.assertIsNone(detail["native_wall"]["total"])
        prose=" ".join(report.cost_paragraphs(detail))
        self.assertIn("owner account is not final",prose)
        self.assertIn("complete total unavailable",prose)
        self.assertIn("1/2 records",prose)
        self.assertIn("Separate historical R7_B",prose)
    def test_final_owner_label_only_when_source_says_final(self):
        source=fixture()
        source["R8_owner_charge_is_final"]=True
        self.assertIn("All declared phase charges are final.",
                      " ".join(report.cost_paragraphs(source)))
    def test_legacy_phase_list_remains_supported(self):
        phases,detail=report.read_costs(self.write(fixture()["phases"][:1]))
        self.assertEqual(phases[0]["charged_s"],1000.25)
        self.assertEqual(detail["schema"],"legacy_phase_list")
    def test_unknown_schema_and_nonfinite_cost_are_rejected(self):
        bad=fixture();bad["schema"]="invented"
        with self.assertRaises(ValueError):
            report.read_costs(self.write(bad))
        bad=fixture();bad["phases"][0]["charged_s"]=float("nan")
        with self.assertRaises(ValueError):
            report.read_costs(self.write(bad))
    def test_missing_charge_is_not_converted_to_zero(self):
        bad=fixture();del bad["phases"][1]["charged_s"]
        with self.assertRaises(ValueError):
            report.read_costs(self.write(bad))
    def test_partial_campaign_requires_explicit_option_and_keeps_hme_out_of_curves(self):
        state={"controls":[],"random_trials":[],"status":"incomplete"}
        summary={"schema":"r8_pilot_summary_v1","status":"partial","unresolved_intents":[],
                 "methods":{key:copy.deepcopy(state) for key in report.LABELS}}
        config={"budget":{"search_work_s":5400},"period_s":1e-9,"selection":{},"methods":list(report.LABELS)}
        sp=self.write(summary,"summary.json");cp=self.write(config,"config.json")
        with self.assertRaises(ValueError):
            report.load_results(sp,cp)
        hp=self.write({"run_id":"hme_fixture","eligible":True,"terminal":True,"evidence_status":"valid",
                       "preservation_status":"pass","area_unit":"library_area","area_library_area":1200.0,
                       "worst_setup_slack_s":0.0,"preservation":{"compare_points":10,"status":"pass"}},"hme.json")
        result=report.load_results(sp,cp,self.write(fixture()),allow_partial=True,hme_path=hp)
        self.assertEqual(result["status"],"partial")
        self.assertTrue(result["hme_prelude"]["excluded_from_method_training_and_curves"])
        self.assertTrue(all(not method["curve"] and method["trial_count"]==0 for method in result["methods"]))
    def test_pending_intent_remains_blocked_even_with_partial_option(self):
        sp=self.write({"schema":"r8_pilot_summary_v1","status":"partial","unresolved_intents":["live"]},"summary.json")
        cp=self.write({},"config.json")
        with self.assertRaises(ValueError):
            report.load_results(sp,cp,allow_partial=True)

class SearchBestTiming(unittest.TestCase):
    @staticmethod
    def row(run,area,t,role="random",eligible=True):
        return {"run_id":run,"area_library_area":area,"cumulative_search_elapsed_s":t,
                "role":role,"eligible":eligible}
    def test_first_equal_minimum_not_last_or_confirmation_or_fixed(self):
        controls=[self.row("control",15,100,"fresh_control")]
        trials=[self.row("first",14,200),self.row("tie",14,450),
                self.row("confirmation",13,10,"confirmation"),self.row("HME",12,5,"fixed")]
        got=report.search_best_timing(controls,trials)
        self.assertEqual(got["first_best_search_elapsed_s"],200)
        self.assertEqual(got["first_best_search_run_id"],"first")
        self.assertTrue(got["best_improves_fresh_MMM"])
    def test_new_snapshot_minimum_changes_target_time(self):
        controls=[self.row("control",15,100,"fresh_control")]
        first=[self.row("earlier",14,200)]
        self.assertEqual(report.search_best_timing(controls,first)["first_best_search_elapsed_s"],200)
        later=first+[self.row("new_minimum",13,350),self.row("worse",14,500)]
        self.assertEqual(report.search_best_timing(controls,later)["first_best_search_elapsed_s"],350)
    def test_no_improvement_keeps_control_completion_time(self):
        got=report.search_best_timing([self.row("MMM",15,100,"fresh_control")],
                                     [self.row("tie",15,250),self.row("worse",16,400)])
        self.assertEqual(got["first_best_search_elapsed_s"],100)
        self.assertTrue(got["first_best_is_control"])
        self.assertFalse(got["best_improves_fresh_MMM"])
    def test_empty_or_no_eligible_search_has_null_time(self):
        for controls,trials in [([],[]),([self.row("bad",10,100,"fresh_control",False)],[])]:
            got=report.search_best_timing(controls,trials)
            self.assertIsNone(got["first_best_search_elapsed_s"])
            self.assertIsNone(got["best_improves_fresh_MMM"])

if __name__=="__main__":
    unittest.main()

