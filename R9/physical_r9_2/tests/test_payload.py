"""Prepared bundle -> authenticated payload integration, no native operation."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'adapter')]
import test_prepare
from freeze import source_rows
from identity import source_manifest
from payload import make_payload,bundle_inventory
from identity import file_ref

class PayloadTests(unittest.TestCase):
    def setUp(self):
        test_prepare.PreparationTests.setUp(self)
        self.environment_path=self.root/'SYNTHETIC_environment.json'
        self.environment_path.write_text(json.dumps({'schema':'r9_physical_environment_sources_v1',
            'synthetic_unit':True,'tools':[{'path':p,'sha256':'a'*64,'bytes':1} for p in
                ['/tools/cadence/INNOVUS/21.16/bin/innovus','/tools/cadence/CONFRML/21.20/bin/lec']],
            'startup_files':[]}),encoding='utf-8')
    tearDown=test_prepare.PreparationTests.tearDown
    file=test_prepare.PreparationTests.file
    build=test_prepare.PreparationTests.build
    def contract(self):
        bundle=self.root/'bundle'
        return {'producer_sources':source_rows(),'golden_manifest':source_manifest(ROOT.parent/'golden'),'owner_id':'synthetic-never-launched',
          'attempts':[{'role':'baseline_pilot','bundle_directory':str(bundle),'plan':file_ref(bundle/'plan.json'),'bundle_files':bundle_inventory(bundle),
                       'environment':file_ref(self.environment_path)}],
          'preparation':dict(file_ref(ROOT.parent/'config/native_inputs/preparation.json'),path='config/native_inputs/preparation.json')}
    def env(self):return json.loads(self.environment_path.read_text(encoding='utf-8'))
    def test_bundle_full_bytes_and_original_proof_sources_are_bound(self):
        self.request['power_grid_def']=None
        plan=self.build()
        files,env,job=make_payload(self.root/'bundle',self.env(),self.contract(),'physical_fixture_01','/synthetic',time.time()+7140)
        self.assertEqual(json.loads(files['job.json']),job)
        self.assertEqual(job['kind'],'physical_trial');self.assertEqual(len(job['golden_sources']),4)
        self.assertIn('bundle/inputs/mapped_netlist',files)
        self.assertIn('bundle/sdc_export.tcl',files)
        self.assertIn('flow/prove_template.do',files)
        self.assertEqual(job['plan'],plan)
        bound={r['path'] for r in job['input_bindings']}
        self.assertIn('/synthetic/operations/physical_fixture_01/admission.py',bound)
        self.assertIn('/tools/cadence/INNOVUS/21.16/bin/innovus',bound)
        self.assertFalse(plan['execution_admitted'])
        for name,body in files.items():
            if name.startswith('bundle/'):
                self.assertEqual(body.encode(),(self.root/name).read_bytes())
    def test_source_change_and_unbound_launcher_fail_before_payload(self):
        self.build();contract=self.contract()
        next(r for r in contract['producer_sources'] if r['name']=='worker.py')['sha256']='0'*64
        with self.assertRaises(ValueError):make_payload(self.root/'bundle',self.env(),contract,'physical_fixture_02','/synthetic',time.time()+7140)
        env=self.env();env['tools'][0]['path']='/unknown/wrapper'
        with self.assertRaises(ValueError):make_payload(self.root/'bundle',env,self.contract(),'physical_fixture_02','/synthetic',time.time()+7140)
    def test_complete_bundle_rejects_post_freeze_edit_and_extra_script(self):
        self.build();contract=self.contract();p=self.root/'bundle/inputs.tcl';original=p.read_bytes()
        p.write_bytes(original+b'\nset r9(period) 2000\n')
        with self.assertRaises(ValueError):make_payload(self.root/'bundle',self.env(),contract,'physical_fixture_03','/synthetic',time.time()+7140)
        p.write_bytes(original);(self.root/'bundle/extra.tcl').write_text('exit0')
        with self.assertRaises(ValueError):make_payload(self.root/'bundle',self.env(),contract,'physical_fixture_03','/synthetic',time.time()+7140)

if __name__=='__main__':unittest.main()
