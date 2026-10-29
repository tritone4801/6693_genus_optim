"""Exercise actual retained evidence plus negative qualification boundaries."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import build_r9_2_catalog as catalog


class QualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=Path(os.environ.get('R9_2_REGRESSION_REPORT',str(ROOT/'evidence/r9_2_local/rtl_regression_final.json')))
        cls.report=catalog.load(cls.path)
        cls.base,cls.gen,cls.original=catalog._base_catalog(ROOT)

    def setUp(self):
        parent=ROOT/'work/test_tmp';parent.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='qualification_',dir=parent)
        self.addCleanup(self.temp.cleanup);self.directory=Path(self.temp.name)

    def report_copy(self,value):
        path=self.directory/'report.json';path.write_text(json.dumps(value),encoding='utf-8');return path

    def altered_execution(self,result,change):
        result=copy.deepcopy(result)
        change(result)
        stored={k:v for k,v in result.items() if k not in ('execution','detected')}
        # Original stored record omits any outer negative-control verdict.
        path=self.directory/'execution.json';path.write_text(json.dumps(stored),encoding='utf-8')
        result['execution']=catalog.regression.file_ref(path,ROOT)
        return result

    def test_actual_complete_evidence_qualifies_local_only(self):
        table=catalog.build_local_qualification_table(ROOT,self.path)
        value=catalog.build_r9_2_catalog(ROOT,table)
        self.assertEqual((len(value['variants']),len(value['actions'])),(9,27))
        self.assertTrue(all(v['qualification']['locally_checked'] for v in value['variants']))
        self.assertTrue(all(not v['qualification']['native_proof_qualified'] and not v['qualification']['admitted'] for v in value['variants']))
        self.assertFalse(value['native_authorization'])

    def test_described_catalog_has_no_invented_local_or_native_pass(self):
        value=catalog.build_r9_2_catalog(ROOT)
        self.assertEqual(len(value['variants']),9)
        self.assertTrue(all(not v['qualification']['locally_checked'] for v in value['variants']))

    def test_local_report_cannot_claim_native_proof(self):
        report=copy.deepcopy(self.report);report['native_proof_qualified']=True
        with self.assertRaisesRegex(ValueError,'cannot claim native'):catalog.build_local_qualification_table(ROOT,self.report_copy(report))

    def test_local_report_cannot_claim_native_ppa_or_launches(self):
        for key,value in [('formal_status','pass'),('native_ppa_status','pass'),('native_tools_launched',1),('admitted',True)]:
            with self.subTest(key=key):
                report=copy.deepcopy(self.report);report[key]=value
                with self.assertRaisesRegex(ValueError,'cannot claim native'):catalog.build_local_qualification_table(ROOT,self.report_copy(report))

    def test_omitted_candidate_cannot_qualify(self):
        report=copy.deepcopy(self.report);report['results'].pop()
        with self.assertRaisesRegex(ValueError,'Incomplete or duplicate'):catalog.build_local_qualification_table(ROOT,self.report_copy(report))

    def test_positive_top_cannot_disable_state_comparison(self):
        row=self.report['results'][0]
        result=self.altered_execution(row['top'],lambda x:x['compile']['argv'].append('-DR9_2_DIAGNOSTIC'))
        candidate=self.gen.transform(self.original,row['spec']['transforms'])
        with self.assertRaisesRegex(ValueError,'forbidden for production'):catalog._execution(ROOT,self.report,result,self.original,candidate,'top')

    def test_exact_compiler_and_simulator_probes_are_required(self):
        for keys in ((),('iverilog',),('vvp',)):
            with self.subTest(keys=keys):
                report=copy.deepcopy(self.report);report['simulator_probe']={k:report['simulator_probe'][k] for k in keys}
                with self.assertRaisesRegex(ValueError,'Both exact simulator probes'):catalog.build_local_qualification_table(ROOT,self.report_copy(report))

    def test_compile_argv_must_bind_top_sources_include_and_output(self):
        row=self.report['results'][0];candidate=self.gen.transform(self.original,row['spec']['transforms'])
        for role in ('entrypoint','source','include','output','compiler'):
            with self.subTest(role=role):
                def change(value):
                    args=value['compile']['argv']
                    if role=='entrypoint':args[args.index('-s')+1]='different_top'
                    elif role=='source':args[-1]=str(self.directory/'different_source.v')
                    elif role=='include':args[args.index('-I')+1]=str(self.directory)
                    elif role=='output':args[args.index('-o')+1]=str(self.directory/'different_artifact.vvp')
                    else:args[0]='different_compiler'
                result=self.altered_execution(row['top'],change)
                with self.assertRaisesRegex(ValueError,'Compile argv does not bind'):catalog._execution(ROOT,self.report,result,self.original,candidate,'top')

    def test_simulation_must_execute_the_bound_artifact(self):
        row=self.report['results'][0];candidate=self.gen.transform(self.original,row['spec']['transforms'])
        result=self.altered_execution(row['top'],lambda x:x['simulation']['argv'].__setitem__(-1,str(self.directory/'other.vvp')))
        with self.assertRaisesRegex(ValueError,'Simulation argv does not execute'):catalog._execution(ROOT,self.report,result,self.original,candidate,'top')

    def test_compile_failure_is_not_successful_negative_detection(self):
        result=self.altered_execution(self.report['negative_control']['top'],lambda x:x['compile'].update(returncode=1))
        with self.assertRaisesRegex(ValueError,'Compilation failure'):catalog._execution(ROOT,self.report,result,self.original,self.original,'top',negative=True)

    def test_changed_copied_artifact_is_rejected(self):
        path=self.directory/'artifact.vvp';path.write_bytes(b'actual')
        ref=catalog.regression.file_ref(path,ROOT);path.write_bytes(b'wrong!')
        with self.assertRaisesRegex(ValueError,'bytes changed'):catalog.read_bound(ROOT,ref)

    def test_relocation_maps_only_recorded_root_and_confines_result(self):
        self.assertEqual(catalog.resolve_recorded(ROOT,'/original/R9/work/run/log','/original/R9'),ROOT/'work/run/log')
        for path in ('/original/R9_extra/work/run/log','/original/R9/../outside','../outside'):
            with self.subTest(path=path),self.assertRaises(ValueError):catalog.resolve_recorded(ROOT,path,'/original/R9')

    def test_changed_qualification_table_cannot_grant_native_or_hide_sources(self):
        table=catalog.build_local_qualification_table(ROOT,self.path)
        table['candidates'][0]['native_proof_qualified']=True
        with self.assertRaisesRegex(ValueError,'differs from actual'):catalog.build_r9_2_catalog(ROOT,table)


if __name__=='__main__':unittest.main()
