"""Offline actual-log replay and deliberately corrupted derivatives only."""
import ast
import copy
import importlib.util
import json
import re
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


parser=module('repair_parser',HERE/'candidate/native/scientific/preservation_merge.py')
gate=module('repair_gate',HERE/'candidate/protocol/completion.py')
worker_ast=ast.parse((HERE/'candidate/native/worker.py').read_text())
function=next(n for n in worker_ast.body if isinstance(n,ast.FunctionDef) and n.name=='qualification_satisfied')
namespace={}
exec(compile(ast.Module(body=[function],type_ignores=[]),'<candidate-worker-function>','exec'),namespace)
qualification_satisfied=namespace['qualification_satisfied']


def actual(index):
    folder=ROOT/f'runs/remote/r9_705aa47d1cd2_Q_proof_{index:02d}_fixture'
    binding=json.loads((folder/'precheck/binding.json').read_text())
    stage=json.loads((folder/'precheck.execution.json').read_text())
    log=folder/'precheck.stdout.log'
    if parser.sha(log)!=stage['log_sha256']:
        raise ValueError('Original actual log changed')
    derived=json.loads((folder/'gzip_derivations.json').read_text())
    external={r['decoded']['path']:r['decoded']['sha256'] for r in derived}
    if {r['path']:r['sha256'] for r in binding['libraries']}!=external:
        raise ValueError('Actual bound library derivation mismatch')
    remote=binding['dofile']['path'].rsplit('/precheck/',1)[0]
    execution=dict(stage,remaining_owned=[],committed_before_deadline=stage['ended_at']<=stage['deadline'])
    return dict(log=log,binding=binding,execution=execution,
                path_mappings={remote:str(folder)},verified_external=external)


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.request=actual(2)
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-log-mutation-',dir=HERE)
        self.addCleanup(self.temp.cleanup)

    def result(self):return parser.parse_receipt(**self.request)

    def reject(self):
        r=self.result()
        self.assertFalse(r.get('normal_completion',False),r)
        self.assertFalse(r.get('qualified',False),r)
        self.assertFalse(qualification_satisfied('negative_control',
            {'status':'mismatch','validation':r},[self.request['execution']]),r)

    def alter_log(self,old,new):
        raw=self.request['log'].read_text()
        self.assertTrue(old in raw,'Mutation anchor absent: '+old)
        path=Path(self.temp.name)/'SYNTHETIC_MUTATED_LOG.txt'
        path.write_text(raw.replace(old,new,1))
        self.request['log']=path

    def test_actual_positive_retains_full_33_output_pass(self):
        request=actual(1);r=parser.parse_receipt(**request)
        self.assertTrue(r['qualified'],r)
        self.assertEqual(r['public_output_bits'],33)
        self.assertTrue(qualification_satisfied('positive_reference',{'status':'pass','validation':r},[request['execution']]))

    def test_actual_negative_completed_exit16_is_expected_rejection_not_equivalence(self):
        r=self.result()
        self.assertTrue(r.get('normal_completion'),r)
        self.assertEqual(r['preservation_status'],'mismatch')
        self.assertFalse(r['qualified'])
        self.assertEqual(r['public_output_bits'],33)
        self.assertEqual(r['native_counts']['failed'],1)
        self.assertEqual(r['failed_points'][0]['golden'][4],'/error')
        self.assertTrue(qualification_satisfied('negative_control',{'status':'mismatch','validation':r},[self.request['execution']]))
        self.assertEqual(r['execution']['exit_code'],16)
        self.assertEqual(r['execution']['execution_status'],'tool_error')

    def test_exit_mask_other_bits_never_qualify(self):
        for code in (0,1,2,4,8,17,18,20,24,32,48,64,80,255,-9):
            with self.subTest(code=code):
                self.request['execution']['exit_code']=code
                self.reject()

    def test_timeout_even_with_full_saved_log_rejected(self):
        self.request['execution']['execution_status']='trial_timeout';self.reject()

    def test_unterminated_stage_rejected(self):
        self.request['execution']['terminal']=False;self.reject()

    def test_descendants_remaining_rejected(self):
        self.request['execution']['remaining_stage_owned']=[{'pid':123}];self.reject()

    def test_late_native_return_rejected(self):
        self.request['execution']['committed_before_deadline']=False;self.reject()

    def test_declared_timely_but_actual_after_deadline_rejected(self):
        self.request['execution']['ended_at']=self.request['execution']['deadline']+1;self.reject()

    def test_missing_completion_marker_rejected(self):
        self.alter_log('\nSHA_LEC_PROOF_COMPLETE\n','\nREMOVED_MARKER\n');self.reject()

    def test_missing_final_exit_rejected(self):
        self.alter_log('// Command: exit -f','// NO TERMINAL EXIT');self.reject()

    def test_aborted_count_rejected(self):
        self.alter_log('Number of Aborted compare points:                         0',
                       'Number of Aborted compare points:                         1');self.reject()

    def test_uncompared_count_rejected(self):
        self.alter_log('Number of Uncompared compare points :                     0',
                       'Number of Uncompared compare points :                     1');self.reject()

    def test_partial_verification_frame_rejected(self):
        self.alter_log('\nSHA_LEC_REPORT_END verification\n','\nMISSING_REPORT_END\n');self.reject()

    def test_fatal_diagnostic_with_exit16_rejected(self):
        self.alter_log('// Command: exit -f','FATAL internal error after reports\n// Command: exit -f');self.reject()

    def test_script_error_with_exit16_rejected(self):
        self.alter_log('// Command: exit -f','Error: invalid Tcl command\n// Command: exit -f');self.reject()

    def test_undeclared_failed_output_rejected(self):
        raw=self.request['log'].read_text()
        anchor=re.search(r'Compared points are: Non-equivalent[^\n]*\n[^\n]*/error',raw).group()
        self.alter_log(anchor,anchor.replace('/error','/unexpected_error'));self.reject()

    def test_positive_role_cannot_accept_exit16(self):
        self.request['binding']['role']='positive_reference';self.reject()

    def test_changed_golden_content_rejected(self):
        self.request['binding']['golden_sources'][0]['sha256']='f'*64;self.reject()

    def test_original_receipt_is_unchanged_failed_evidence(self):
        r=json.loads((ROOT/'results/trials/r9_705aa47d1cd2_Q_proof_02.json').read_text())
        self.assertEqual(r['execution_status'],'tool_error')
        self.assertFalse(r['proof']['normal_completion'])
        self.assertEqual(r['native']['stages'][0]['exit_code'],16)

    def test_candidate_gate_only_accepts_versioned_negative_completion(self):
        r=json.loads((ROOT/'results/trials/r9_705aa47d1cd2_Q_proof_02.json').read_text())
        corrected=self.result()
        r['proof'].update(normal_completion=True,expected_negative_control=True,native_exit_code=16,
                          completion_basis=corrected['completion_basis'])
        files=gate.artifact_files(r['native']['artifacts'],ROOT)
        gate.check_stages(r,files,set())
        del r['proof']['completion_basis']
        with self.assertRaises(gate.GateError):gate.check_stages(r,files,set())


if __name__=='__main__':unittest.main(verbosity=2)
