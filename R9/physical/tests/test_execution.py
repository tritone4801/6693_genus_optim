"""Physical scheduling/process/payload checks; never runs Cadence."""
from pathlib import Path
import copy
import json
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from campaign import next_intent,verify_sources
from derive_geometry import derive
from worker import lef_metadata,run_stage
from identity import file_ref

class PhysicalPolicy(unittest.TestCase):
    def setUp(self):
        self.contract={'attempts':[{'role':r} for r in ('baseline_pilot','confirmed_winner','baseline_repeat')]}
    def receipt(self,role,**kw):return dict(role=role,terminal=True,cost_final=True,qualified=True,**kw)
    def test_baseline_first_failure_stops_without_retry(self):
        self.assertEqual(next_intent(self.contract,[],21000)['role'],'baseline_pilot')
        bad={'role':'baseline_pilot','terminal':True,'cost_final':True,'qualified':False}
        self.assertEqual(next_intent(self.contract,[bad],21000)['status'],'physical_unqualified')
    def test_three_attempt_cap_and_order(self):
        receipts=[self.receipt(r['role']) for r in self.contract['attempts']]
        self.assertEqual(next_intent(self.contract,receipts,2000)['status'],'comparison_complete')
        with self.assertRaises(ValueError):next_intent(self.contract,receipts+[receipts[0]],21000)
        with self.assertRaises(ValueError):next_intent(self.contract,[receipts[1]],21000)
    def test_pending_blocks_and_finite_reserve(self):
        self.assertEqual(next_intent(self.contract,[],21000,pending=True)['action'],'reconcile')
        self.assertEqual(next_intent(self.contract,[],1860)['status'],'physical_incomplete_budget')
        self.assertEqual(next_intent(self.contract,[],6000)['trial_cap_s'],5400)
    def test_baseline_only_does_not_claim_comparison(self):
        c={'attempts':[self.contract['attempts'][0]]}
        self.assertEqual(next_intent(c,[self.receipt('baseline_pilot')],10000)['status'],'baseline_qualified_only')
    def test_unsettled_cost_cannot_start_next(self):
        r=self.receipt('baseline_pilot');r['cost_final']=False
        self.assertEqual(next_intent(self.contract,[r],10000)['action'],'reconcile')
    def test_geometry_deterministic_fixed_and_rejects_foreign_cells(self):
        facts={'schema':'r9_physical_lef_geometry_v1','native_qualification':False,'source':{},
          'sites':{'asap7sc7p5t':[.216,1.08]},'cells':{'BUF_ASAP7_75t_L':[1.08,1.08]}}
        leaves=[{'instance':'i'+str(i),'cell_type':'BUF_ASAP7_75t_L'} for i in range(1000)]
        a=derive(leaves,facts);self.assertEqual(a,derive(leaves,facts));self.assertEqual(len(a['pins']),77)
        self.assertEqual(len({r['name'] for r in a['pins']}),77)
        from adapter.build_plan import validate_geometry
        validate_geometry(a['geometry'],a['pins'])
        with self.assertRaises(ValueError):derive(leaves+[leaves[0]],facts)
        bad=copy.deepcopy(leaves);bad[0]['cell_type']='BUF_ASAP7_75t_R'
        with self.assertRaises(ValueError):derive(bad,facts)

class PhysicalFiles(unittest.TestCase):
    def setUp(self):
        scratch=ROOT/'tests/.test_tmp';scratch.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=scratch);self.path=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_source_via_layers_and_macro_class(self):
        p=self.path/'example.lef';p.write_text('VIA V1 DEFAULT\n LAYER M1 ;\n LAYER V1 ;\n LAYER M2 ;\nEND V1\nMACRO BUF\n CLASS CORE ;\n SIZE 1 BY 2 ;\nEND BUF\n')
        vias,classes=lef_metadata([p]);self.assertEqual(vias,{'V1':['M1','V1','M2']});self.assertEqual(classes,{'BUF':'CORE'})
        p.write_text('VIA V1 DEFAULT\n LAYER M1 ;\nEND V1\n')
        with self.assertRaises(ValueError):lef_metadata([p])
    def test_fanout_absence_requires_source_lexing_not_comment_hits(self):
        from admission import derive_electrical_applicability
        libraries=[]
        for i in range(5):
            p=self.path/('source'+str(i)+'.lib');p.write_text('/* max_fanout : 4; */ library(x) { default_max_transition : 1; cell(x) { string : "max_fanout : 4"; max_capacitance: 2; } }');libraries.append(p)
        sdc=self.path/'emitted.sdc';sdc.write_text('# set_max_fanout 4 [all_outputs]\ncreate_clock -name primary -period 1000 [get_ports clk]\n')
        result=derive_electrical_applicability(libraries,sdc)['checks']
        self.assertEqual(result['max_fanout'],{'liberty_declarations':0,'sdc_declarations':0,'source_applicable':False})
        self.assertTrue(result['max_transition']['source_applicable']);self.assertTrue(result['max_capacitance']['source_applicable'])
        sdc.write_text('create_clock -name primary -period 1000 [get_ports clk]\nset_max_fanout 4 [all_outputs]\n')
        self.assertTrue(derive_electrical_applicability(libraries,sdc)['checks']['max_fanout']['source_applicable'])
    def test_frozen_source_mutation_rejected(self):
        p=self.path/'producer.py';p.write_text('one')
        ref=dict(file_ref(p),path=p.relative_to(ROOT.parent).as_posix());c={'producer_sources':[ref],'attempts':[]}
        verify_sources(c);p.write_text('two')
        with self.assertRaises(ValueError):verify_sources(c)
    def test_tool_failure_retained_without_final_proof_or_retry(self):
        import worker
        from identity import canonical,source_manifest
        operation=self.path/'physical_fixture';operation.mkdir();(operation/'bundle').mkdir();(operation/'golden').mkdir()
        for name in ('sha256_k_constants.v','sha256_w_mem.v','sha256_core.v','sha256.v'):
            (operation/'golden'/name).write_text('// synthetic test only\n')
        plan={'role':'baseline_pilot'};(operation/'bundle/plan.json').write_bytes(canonical(plan))
        job={'schema':'r9_physical_job_v1','kind':'physical_trial','operation_directory':str(operation.resolve()),
          'operation_id':operation.name,'execution_deadline':time.time()+1300,'bundle_directory':'bundle',
          'plan_sha256':file_ref(operation/'bundle/plan.json')['sha256'],'input_bindings':[],
          'golden_manifest':source_manifest(operation/'golden'),'owner_id':'synthetic'}
        (operation/'job.json').write_bytes(canonical(job))
        def failed(*args,**kwargs):return {'execution_status':'tool_error','terminal':True,'committed_before_deadline':True}
        old=Path.cwd()
        try:
            with patch.object(worker,'process_identity',return_value={'pid':1,'start_ticks':'2','boot_id':'fixture'}), \
                 patch.object(worker,'check_startup'),patch.object(worker,'source_facts',return_value=([],{})), \
                 patch.object(worker,'run_stage',side_effect=failed) as launch, \
                 patch.object(worker.preservation_merge,'prepare_proof') as proof:
                result=worker.execute(operation)
                self.assertEqual(result['execution_status'],'tool_error');self.assertEqual(launch.call_count,1)
                proof.assert_not_called();self.assertTrue((operation/'worker_result.json').is_file())
                with self.assertRaises(ValueError):worker.execute(operation)
                self.assertEqual(launch.call_count,1)
        finally:os.chdir(old)
    @unittest.skipUnless(sys.platform=='linux','Linux process ownership test')
    def test_native_free_stage_process_exit_and_timeout(self):
        result=run_stage(self.path,'plain',[sys.executable,'-c','print("fixture")'],time.time()+5)
        self.assertEqual(result['execution_status'],'completed');self.assertEqual(result['remaining_owned'],[])
        self.assertTrue(result['committed_before_deadline']);self.assertTrue(result['process']['start_ticks'])
        result=run_stage(self.path,'timeout',[sys.executable,'-c','import time;time.sleep(20)'],time.time()+.4)
        self.assertEqual(result['execution_status'],'trial_timeout');self.assertEqual(result['remaining_owned'],[])
        self.assertTrue(result['terminal'])

if __name__=='__main__':unittest.main()
