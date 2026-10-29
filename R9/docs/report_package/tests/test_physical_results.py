"""Temporary synthetic reporting fixtures; never actual experiment data."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import physical_results as report


class PhysicalReportTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.snapshot=self.root/'snapshot';self.snapshot.mkdir()
        self.output=self.root/'output';self.sha='1'*64
        self.index={'physical_results':None,'published_completion':{'baseline':{'area_library_area':999},'winner':{'area_library_area':.01}}}
        self.save_index()

    def save_index(self):
        (self.snapshot/'evidence_index.json').write_text(json.dumps(self.index))

    def fixture(self):
        rows=[];sources={}
        for index,(role,synthesis,routed) in enumerate([('baseline_pilot',111,110),('confirmed_winner',88,100),('baseline_repeat',111,108)]):
            run='physical_fixture_'+str(index);main_run='r9_fixture_'+str(index)
            candidate={'variant_id':'rotate16' if role=='confirmed_winner' else 'original','recipe_id':'MMM'}
            ref={'path':'never_read_source_'+str(index),'bytes':100+index,'sha256':str(index+2)*64}
            main={'run_id':main_run,'candidate':candidate,'receipt':ref,'contract':{'sha256':self.sha}}
            rows.append({'run_id':run,'role':role,'qualified':True,'execution_status':'completed','main':main,
                'measurement':{'area_library_area':routed,'coordinate_cell_area':routed*16,
                    'coordinate_core_area':10000,'coordinate_die_area':12000,
                    'stages':{'route':{'setup':{'worst_reported_slack_ps':35},'hold':{'worst_reported_slack_ps':3},
                        'geometry_check':{'violations':0},'connectivity_check':{'violations':0}}}},
                'final_proof':{'status':'pass','qualified':True,'normal_completion':True,'public_output_bits':33},
                'raw_evidence':[{'path':'fixture.log','sha256':'9'*64,'bytes':1}]})
            sources[run]={'run_id':main_run,'candidate':candidate,'measurement':{'area_library_area':synthesis},'source_ref':ref}
        return {'schema':'r9_1_physical_analysis_snapshot_v1','source_bindings_valid':True,'comparison_qualified':True,
            'physical_contract':{'schema':'r9_physical_contract_v1','synthetic':False,'main_contract':{'sha256':self.sha}},
            'projection':{'schema':'r9_physical_result_projection_v1','status':'comparison_complete','cost_final':True,
                'synthetic':False,'uses_synthesis_area_as_postroute':False,'signoff_claim':False,'attempts':rows},
            'final_disposition':{'terminal':True,'status':'comparison_complete','postroute_comparison_qualified':True,'unresolved_operations':[]},
            'synthesis_sources':sources,'diagnostics':[]}

    def save(self,value):
        raw=json.dumps(value).encode();(self.snapshot/'physical_results.json').write_bytes(raw)
        self.index['physical_results']={'path':'physical_results.json','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        self.save_index()

    def build(self,**kw):
        return report.build_physical_report(self.snapshot,self.output,main_contract_sha256=self.sha,**kw)

    def test_absent_data_explicitly_unrun_and_no_plot_import_or_output(self):
        result=self.build()
        self.assertEqual(result['status'],'unrun');self.assertIn('**unrun**',result['markdown'])
        self.assertEqual(result['figures'],[]);self.assertFalse(result['comparison_qualified']);self.assertFalse(self.output.exists())

    def test_snapshot_bytes_are_bound_and_cannot_escape(self):
        self.save(self.fixture());path=self.snapshot/'physical_results.json';path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'bytes differ'):self.build(plot=False)
        self.index['physical_results']['path']='../outside.json';self.save_index()
        with self.assertRaisesRegex(ValueError,'escapes'):self.build(plot=False)

    def test_foreign_contract_or_unbound_projection_has_no_comparison_or_table(self):
        value=self.fixture();value['physical_contract']['main_contract']['sha256']='f'*64;self.save(value)
        result=self.build();self.assertEqual(result['status'],'main_contract_mismatch');self.assertFalse(result['comparison_qualified'])
        self.assertNotIn('| Attempt',result['markdown']);self.assertEqual(result['figures'],[])
        value=self.fixture();value['source_bindings_valid']=False;value['diagnostics']=['changed actual receipt'];self.save(value)
        result=self.build();self.assertEqual(result['status'],'unbound');self.assertIn('changed actual receipt',result['markdown'])

    def test_actual_tables_preserve_unknowns_and_gate_failure(self):
        value=self.fixture();value['comparison_qualified']=False
        row=value['projection']['attempts'][1];row.update(qualified=False,execution_status='trial_timeout',measurement=None,final_proof=None)
        self.save(value);result=self.build(plot=False)
        self.assertFalse(result['comparison_qualified']);self.assertIn('unknown/unknown',result['markdown'])
        self.assertIn('unqualified; trial_timeout',result['markdown']);self.assertIn('Figure 4 is omitted',result['markdown'])

    def test_exact_synthesis_pairing_never_uses_campaign_extrema(self):
        self.save(self.fixture())
        with patch.object(report,'_plot',return_value={'number':4,'png':str(self.output/'figures/f.png'),'caption':'fixture'}) as draw:
            result=self.build()
        self.assertTrue(result['comparison_qualified']);self.assertIn('7.41% smaller',result['markdown'])
        pairs=draw.call_args.args[0]
        self.assertEqual([p['synthesis_area_library_area'] for p in pairs],[111,88,111])
        self.assertEqual([p['routed_area_library_area'] for p in pairs],[110,100,108])
        self.assertNotIn(999,[p['synthesis_area_library_area'] for p in pairs])

    def test_mismatched_or_missing_main_receipt_cannot_supply_plot(self):
        value=self.fixture();source=value['synthesis_sources']['physical_fixture_1'];source['source_ref']=dict(source['source_ref'],sha256='f'*64)
        self.save(value)
        with patch.object(report,'_plot') as draw:result=self.build()
        draw.assert_not_called();self.assertEqual(result['figures'],[])
        self.assertIn('Exact baseline/winner synthesis-input pairing is unavailable',result['markdown'])

    def test_provisional_actual_pair_can_be_shown_without_qualifying_retention(self):
        value=self.fixture();value['comparison_qualified']=False;value['projection'].update(cost_final=False,status='running')
        value['final_disposition']=None;self.save(value)
        with patch.object(report,'_plot',return_value={'number':4,'png':str(self.output/'figures/f.png'),'caption':'provisional'}) as draw:
            result=self.build()
        self.assertFalse(result['comparison_qualified']);self.assertFalse(draw.call_args.args[2])
        self.assertNotIn('7.41%',result['markdown']);self.assertIn('retention is not qualified',result['markdown'])

    def test_saved_gate_without_complete_physical_cohort_does_not_qualify(self):
        value=self.fixture();value['projection']['attempts'].pop();self.save(value)
        result=self.build(plot=False);self.assertFalse(result['comparison_qualified'])
        self.assertIn('no independent numerical RC calibration',result['markdown'])
        self.assertIn('One winner observation and a baseline repeat',result['markdown'])


if __name__=='__main__':unittest.main()
