"""Harmless local subprocess lifecycle checks; never invoke Cadence."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
if sys.platform=='linux':
    from native import worker

@unittest.skipUnless(sys.platform=='linux','Native process ownership uses Linux /proc')
class WorkerLifecycleTests(unittest.TestCase):
    def test_negative_partial_mismatch_does_not_qualify_after_timeout(self):
        pre={'status':'mismatch','validation':{'expected_negative_control':True,'normal_completion':False}}
        stage={'name':'precheck','terminal':True,'execution_status':'trial_timeout','exit_code':-15}
        self.assertFalse(worker.qualification_satisfied('negative_control',pre,[stage]))
        pre['validation']['normal_completion']=True
        self.assertFalse(worker.qualification_satisfied('negative_control',pre,[stage]))
        stage.update(execution_status='completed',exit_code=0)
        self.assertFalse(worker.qualification_satisfied('negative_control',pre,[stage]))
        stage.update(execution_status='tool_error',exit_code=16)
        self.assertFalse(worker.qualification_satisfied('negative_control',pre,[stage]))
        pre['validation'].update(completion_basis='declared_error_output_noneq_only_exit16_full_reports_v1',
                                 native_exit_code=16,public_output_bits=33)
        self.assertTrue(worker.qualification_satisfied('negative_control',pre,[stage]))
        stage['terminal']=False
        self.assertFalse(worker.qualification_satisfied('negative_control',pre,[stage]))

    def test_completed_subprocess_has_bound_birth_and_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            row=worker.run_stage(Path(tmp),'synthesis',[sys.executable,'-c','print("local lifecycle fixture")'],time.time()+10)
            self.assertEqual(row['execution_status'],'completed')
            self.assertTrue(row['terminal'])
            self.assertEqual(row['remaining_stage_owned'],[])
            self.assertGreater(int(row['process']['start_ticks']),0)
            self.assertEqual(len(row['log_sha256']),64)

    def test_timed_out_child_is_terminated_without_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            row=worker.run_stage(Path(tmp),'precheck',[sys.executable,'-c','import time; time.sleep(15)'],time.time()+.2)
            self.assertEqual(row['execution_status'],'trial_timeout')
            self.assertTrue(row['terminal'])
            self.assertFalse(worker.same_process(row['process']))
            self.assertLess(row['elapsed_s'],3)

    def test_original_positive_fixture_still_generates_real_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            operation=Path(tmp)
            (operation/'flow').mkdir()
            shutil.copy2(ROOT.parent/'R8/flow/prove_sha_state_mapping.do',operation/'flow/prove_template.do')
            libraries=[]
            for i in range(5):
                path=operation/('lib%d.lib'%i);path.write_text('local preparation fixture only')
                libraries.append(path)
            sources=[str(ROOT/'golden'/name) for name in worker.verify_manifest.__globals__['SOURCE_ORDER']]
            job={'candidate_sources':sources,'golden_sources':sources,
                 'candidate_manifest':{'sha256':'a'*64},'diagnostic_role':'positive_reference'}
            bound=worker.prepare_rtl_precheck(operation,job,libraries)
            text=Path(bound['dofile']['path']).read_text()
            self.assertIn(' -sv09 -noelaborate -Revised',text)
            self.assertIn(' -sv09 -noelaborate -Golden',text)
            self.assertEqual(bound['role'],'positive_reference')
            self.assertEqual(bound['expected_output_bits'][-1],'error')
            self.assertEqual(len(bound['expected_output_bits']),33)

if __name__=='__main__':unittest.main()
