"""Focused delivery behavior; no owner clocks, remote calls or real packaging."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('r8_finalize',ROOT/'tools/r8_finalize.py')
finalize=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(finalize)


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding='utf-8')


def result(run_id='r8_random_s11_MMM'):
    return {'run_id':run_id,'method':'random','role':'fresh_control','seed':11,'index':0,
        'configuration':{k:'medium' for k in finalize.PARAMETERS},
        'terminal':True,'execution_status':'completed','evidence_status':'valid',
        'preservation_status':'pass','lec_qualified':True,'ppa_feasible':True,'eligible':True,
        'area_library_area':100.,'area_unit':'library_area','worst_setup_slack_s':0.,
        'complete_wall_s':200.,'native_wall_s':170.,'native_cpu_s':190.}


class FinalizerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='finalizer_test_',dir=ROOT/'tests')
        self.root=Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_partial_actual_result_does_not_promote_summary_winner(self):
        raw=result();raw['terminal']=False;raw['eligible']=False;raw['native_cpu_s']=None
        path=self.root/'results/trials'/f"{raw['run_id']}.json";write(path,raw)
        overlay=result();overlay['cumulative_search_elapsed_s']=211.
        diagnostics=[]
        rows=finalize.collect_trials(self.root,{'methods':{'random':{'controls':[overlay]}}},diagnostics)
        self.assertFalse(rows[0]['eligible'])
        self.assertEqual(rows[0]['cumulative_search_elapsed_s'],211.)
        self.assertIsNone(rows[0]['native_cpu_s'])
        self.assertTrue(any('disagreement: eligible' in d for d in diagnostics))

    def test_missing_result_is_retained_but_ineligible(self):
        overlay=result();overlay['source_result']=str(self.root/'missing.json')
        diagnostics=[]
        rows=finalize.collect_trials(self.root,{'methods':{'random':{'controls':[overlay]}}},diagnostics)
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]['eligible'])
        self.assertEqual(rows[0]['classification'],'actual_result_unavailable')
        self.assertTrue(diagnostics)

    def test_owner_nested_cost_and_unknown_active_phase_are_separate(self):
        owner=self.root/'owner'
        write(owner/'envelope.json',{'phases':[{'phase_id':'search','wall_cap_s':5700,'role':'search'},
            {'phase_id':'confirm','wall_cap_s':3900,'role':'confirmation'}]})
        write(owner/'parent_R6_costs.json',{'B_charged_s':910.,'B_native_cpu_seconds':15.})
        write(owner/'parent_A_return.json',{'charged_s':3136.})
        events=[{'event':'phase_started','phase_id':'search','started_utc':1.,'allowance_s':5700.,'prestart_measured_charge_s':8.},
            {'event':'native_admitted','operation_id':'trial1','phase_id':'search'},
            {'event':'native_terminal','operation_id':'trial1','phase_id':'search','terminal':True,
                'native_elapsed_s':170.,'cpu_user_plus_system_s':None},
            {'event':'phase_finished','phase_id':'search','charged_s':218.,'status':'complete',
                'measured_elapsed_s':210.,'prestart_measured_charge_s':8.,'conservative_tail_charge_s':0.,
                'native_elapsed_nested_s':170.,'cpu_user_plus_system_s':None},
            {'event':'phase_started','phase_id':'confirm','started_utc':219.,'allowance_s':3900.}]
        (owner/'ledger.jsonl').write_text('\n'.join(json.dumps(e) for e in events),encoding='utf-8')
        row=finalize.trial_row(result(),'test');row['eligible']=False;row['native_cpu_s']=None
        c=finalize.cost_summary(owner,[row],{'B_charged_s':4605.},[])
        self.assertEqual(c['R8_closed_phase_charge_s'],218.)
        self.assertEqual(c['native_wall']['known_sum'],170.)
        self.assertIsNone(c['native_cpu']['total'])
        self.assertEqual(c['native_cpu']['unknown_count'],1)
        self.assertFalse(c['R8_owner_charge_is_final'])
        self.assertIsNone(c['phases'][1]['charged_s'])
        self.assertIsNone(c['phases'][1]['unused_s'])
        self.assertEqual(c['history']['A']['charged_s'],3136.)
        self.assertEqual(c['failed_or_ineligible_trials']['native_cpu']['unknown_count'],1)

    def test_nonfinite_and_malformed_source_fail_without_fabrication(self):
        path=self.root/'bad.json';path.write_text('{"area":NaN}',encoding='utf-8')
        diagnostics=[]
        self.assertEqual(finalize.load(path,diagnostics),{})
        self.assertTrue(diagnostics)

    def test_empty_partial_delivery_writes_reports_with_unknowns(self):
        diagnostics=[]
        summary,costs=finalize.delivery_summary(self.root,self.root/'r7',self.root/'owner',diagnostics)
        finalize.write_reports(self.root,summary,costs)
        self.assertEqual(summary['status'],'partial')
        self.assertEqual(summary['LEC']['R8_pass'],0)
        self.assertTrue((self.root/'REPORT_ZH.md').is_file())
        self.assertIn('未获得',(self.root/'REPORT_ZH.md').read_text(encoding='utf-8'))
        self.assertIn('不是跨机器完全独立',(self.root/'README.md').read_text(encoding='utf-8'))
        self.assertEqual(json.loads((self.root/'reports/costs_summary.json').read_text(encoding='utf-8'))['phases'],[])

    def test_report_retains_actual_owner_clock_and_distinct_confirmation(self):
        raw=result();overlay={'cumulative_search_elapsed_s':211.,'confirmation_elapsed_s':None}
        row=finalize.trial_row(raw,'test',overlay=overlay)
        self.assertNotEqual(row['complete_wall_s'],row['cumulative_search_elapsed_s'])
        confirm=result('r8_random_s11_confirmation');confirm['role']='confirmation'
        row=finalize.trial_row(confirm,'test',overlay={'confirmation_elapsed_s':217.})
        self.assertEqual(row['confirmation_elapsed_s'],217.)
        self.assertIsNone(row['cumulative_search_elapsed_s'])

    def test_package_rules_keep_bound_inputs_without_PDK_or_nested_generated_archives(self):
        for name in ('config/proposals.lock.json','runs/remote/a/native/final.v','src/genus_random/r8_bo.py',
                     'reports/source/final_report_data.json','reports/output/PROJECT_REPORT_EN.pdf',
                     'dependencies/functional_parent/experiment.lock.json'):
            self.assertTrue(finalize.package_allowed(Path(name)),name)
        for name in ('model/lib.lib.gz','model/tech.lef','decoded_libraries/cells.txt','pdk/cells.v',
                     'reports/old.zip','reports/build/preseal/report_page-1.png',
                     'control/ledger.jsonl.lock','src/__pycache__/a.pyc'):
            self.assertFalse(finalize.package_allowed(Path(name)),name)
        self.assertTrue(finalize.functional_package_allowed(Path('references/nist/shabytetestvectors.zip')))
        self.assertFalse(finalize.functional_package_allowed(Path('references/nist/other.zip')))
        self.assertIn('verification/tb_sha256_public.sv',finalize.FUNCTIONAL_PARENT_SOURCES)
        self.assertIn('src/genus_random/functional.py',finalize.FUNCTIONAL_PARENT_SOURCES)

    def test_expired_tail_is_rejected_without_creating_archive(self):
        with self.assertRaises(TimeoutError):
            finalize.package_project(self.root,self.root/'never.zip',self.root/'absent.zip',{},[],deadline_utc=1.)
        self.assertFalse((self.root/'never.zip').exists())

    def test_first_best_uses_actual_search_time_and_can_be_a_control(self):
        control=result();control['cumulative_search_elapsed_s']=211.
        tied=dict(result('proposal'),role='random',area_library_area=100.,cumulative_search_elapsed_s=805.)
        confirmed=dict(result('confirmation'),role='confirmation',area_library_area=90.,cumulative_search_elapsed_s=80.)
        fixed=dict(result('hme'),role='fixed',area_library_area=80.,cumulative_search_elapsed_s=20.)
        actual=finalize.first_best_observation([tied,confirmed,fixed,control],100.)
        self.assertEqual(actual['first_best_search_elapsed_s'],211.)
        self.assertTrue(actual['first_best_is_control'])
        self.assertFalse(actual['best_improves_fresh_MMM'])
        tied['area_library_area']=99.
        actual=finalize.first_best_observation([control,tied],100.)
        self.assertEqual(actual['first_best_search_run_id'],'proposal')
        self.assertTrue(actual['best_improves_fresh_MMM'])

    def test_equal_best_and_same_prefix_conclusions_are_source_conditional(self):
        methods={name:{'observed_best':{'area_library_area':100.},'first_best_search_elapsed_s':t,
            'proposal_codes':order} for name,t,order in (
                ('random',4700.,['LML']),('bo',2900.,['LLM','MMH']),('cost_aware',2920.,['LLM','MMH']))}
        notes=' '.join(finalize.observed_comparison(methods))
        self.assertIn('最优搜索面积相同',notes)
        self.assertIn('早 1800.000 s',notes)
        self.assertIn('顺序完全相同',notes)
        self.assertIn('未观察到',notes)
        methods['cost_aware']['observed_best']['area_library_area']=99.
        notes=' '.join(finalize.observed_comparison(methods))
        self.assertNotIn('最优搜索面积相同',notes)
        self.assertNotIn('未观察到',notes)


if __name__=='__main__':unittest.main()
