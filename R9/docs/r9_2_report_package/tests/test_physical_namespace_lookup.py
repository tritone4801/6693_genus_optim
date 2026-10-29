"""Reporting-only namespace fixtures; copied R9.1 bytes are not R9.2 runs."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

PACKAGE=Path(__file__).resolve().parents[1]
ROOT=PACKAGE.parents[1]
sys.path.insert(0,str(ROOT/'analysis'))
from build_results import Snapshot
from physical_snapshot import capture,native_failure,physical_root_from_bound_contract


class PhysicalNamespaceLookupTests(unittest.TestCase):
    def setUp(self):
        base=(PACKAGE/'tests/.tmp').resolve();base.mkdir(parents=True,exist_ok=True)
        assert base.is_relative_to(PACKAGE)
        self.temp=tempfile.TemporaryDirectory(prefix='physical_namespace_fixture_',dir=base)
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.root=self.base/'project/R9';self.root.mkdir(parents=True)
        self.snapshot=Snapshot(self.root,None,0,routes={'OWNER':self.root/'owner',
            'RESULTS':self.root/'results/r9_2_epoch1'})
        old=ROOT/'physical/runs/remote/physical_01_baseline_pilot_physical'
        self.stdout=(old/'innovus.stdout.log').read_bytes()
        self.worker=(old/'worker_result.json').read_bytes()
        self.operation='fixture_baseline_physical'

    def raw(self,relative,value):
        path=self.root/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(value)
        return {'path':relative,'bytes':len(value),'sha256':hashlib.sha256(value).hexdigest()}

    def put(self,relative,value):return self.raw(relative,json.dumps(value,sort_keys=True).encode())

    def fixture(self,namespace='physical_r9_2',contract_relative=None):
        contract_relative=contract_relative or namespace+'/control/frozen_contract.json'
        contract=self.put(contract_relative,{'schema':'r9_physical_contract_v1','synthetic':False})
        out=self.raw(namespace+'/runs/remote/'+self.operation+'/innovus.stdout.log',self.stdout)
        worker=self.raw(namespace+'/runs/remote/'+self.operation+'/worker_result.json',self.worker)
        receipt={'run_id':'fixture_baseline','operation_id':self.operation,'role':'baseline_pilot',
          'qualified':False,'terminal':True,'cost_final':True,'raw_replay_validated':True,
          'execution_status':'tool_error','worker_result':dict(worker,path='worker_result.json'),
          'admission':{'measurement':None,'final_proof':None,
                       'native_evidence':[dict(out,path='innovus.stdout.log')]}}
        receipt_ref=self.put(namespace+'/results/trials/fixture_baseline.json',receipt)
        row={k:receipt.get(k) for k in ('run_id','role','qualified','execution_status','main')}
        row.update(measurement=None,final_proof=None,raw_evidence=receipt['admission']['native_evidence'])
        projection={'schema':'r9_physical_result_projection_v1','status':'running','cost_final':False,
          'uses_synthesis_area_as_postroute':False,'signoff_claim':False,'attempts':[row],
          'source_refs':{'physical_contract':contract,'attempts':[receipt_ref]}}
        return contract,receipt,projection

    def run_capture(self,projection):
        self.put('results/r9_2_epoch1/physical/postroute.json',projection)
        output=self.root/'snapshot';output.mkdir()
        result=capture(self.snapshot,output)
        value=json.loads((output/'physical_results.json').read_bytes())
        self.assertFalse(value['report_is_completion_authority'])
        return result,value

    def test_new_namespace_is_selected_only_by_the_bound_contract(self):
        contract,receipt,projection=self.fixture()
        # A different old-namespace log must never be guessed as a fallback.
        self.raw('physical/runs/remote/'+self.operation+'/innovus.stdout.log',
                 self.stdout.replace(b'TCLCMD-981',b'TCLCMD-000'))
        result,value=self.run_capture(projection)
        self.assertTrue(result['source_bindings_valid'])
        self.assertFalse(result['comparison_qualified'])
        self.assertEqual(len(value['native_failures']),1)
        failure=value['native_failures'][0]
        self.assertEqual((failure['stage'],failure['diagnostic_code'],failure['command']),
                         ('import','TCLCMD-981','write_sdc'))
        self.assertTrue(failure['stdout_source']['path'].startswith('physical_r9_2/runs/remote/'))
        self.assertTrue(failure['stdout_source']['binding_verified'])
        self.assertEqual(value['projection']['source_refs']['physical_contract'],contract)
        self.assertFalse(receipt['qualified'])
        self.assertFalse(any(k.startswith('physical/runs/') for k in self.snapshot.index))

    def test_real_legacy_failure_still_uses_the_old_default(self):
        actual=json.loads((ROOT/'physical/results/trials/physical_01_baseline_pilot.json').read_bytes())
        snapshot=Snapshot(ROOT,None,0)
        result=native_failure(snapshot,actual)
        self.assertEqual(result['diagnostic_code'],'TCLCMD-981')
        self.assertTrue(result['stdout_source']['path'].startswith('physical/runs/remote/'))
        self.assertFalse(result['qualification_changed'])

    def test_legacy_frozen_subdirectory_layout_is_unambiguous(self):
        _,_,projection=self.fixture('physical','physical/control/frozen/contract.json')
        result,value=self.run_capture(projection)
        self.assertTrue(result['source_bindings_valid'])
        self.assertTrue(value['native_failures'][0]['stdout_source']['path'].startswith('physical/runs/remote/'))

    def test_changed_stdout_bytes_are_rejected_in_the_new_namespace(self):
        contract,receipt,_=self.fixture()
        _,path=self.snapshot.bound_input(contract,'physical_contract')
        self.raw('physical_r9_2/runs/remote/'+self.operation+'/innovus.stdout.log',self.stdout+b'\nchanged\n')
        with self.assertRaisesRegex(ValueError,'source differs'):
            native_failure(self.snapshot,receipt,physical_contract_path=path)

    def test_changed_worker_bytes_are_rejected_in_the_new_namespace(self):
        contract,receipt,_=self.fixture()
        _,path=self.snapshot.bound_input(contract,'physical_contract')
        self.raw('physical_r9_2/runs/remote/'+self.operation+'/worker_result.json',self.worker+b'\n')
        with self.assertRaisesRegex(ValueError,'source differs'):
            native_failure(self.snapshot,receipt,physical_contract_path=path)

    def test_changed_contract_cannot_fall_back_to_any_raw_directory(self):
        contract,_,projection=self.fixture()
        self.put(contract['path'],{'schema':'changed_contract'})
        result,value=self.run_capture(projection)
        self.assertFalse(result['source_bindings_valid'])
        self.assertEqual(value['native_failures'],[])
        self.assertFalse(any(v.get('kind','').startswith('physical_failure_') for v in self.snapshot.index.values()))

    def test_existing_but_unbound_contract_path_cannot_select_a_namespace(self):
        contract,receipt,_=self.fixture()
        path=self.root/contract['path'];self.snapshot.read(path,'physical_contract')
        with self.assertRaisesRegex(ValueError,'verified byte binding'):
            native_failure(self.snapshot,receipt,physical_contract_path=path)

    def test_outside_contract_is_rejected_even_with_a_forged_index_entry(self):
        path=self.base/'outside/control/frozen_contract.json';path.parent.mkdir(parents=True)
        path.write_text('{}',encoding='utf-8')
        self.snapshot.index[self.snapshot.relative(path)]={'kind':'physical_contract','binding_verified':True}
        with self.assertRaisesRegex(ValueError,'outside the current R9'):
            physical_root_from_bound_contract(self.snapshot,path)

    def test_ambiguous_and_project_root_contract_layouts_fail_closed(self):
        for relative in ('physical_r9_2/frozen_contract.json',
                         'physical_r9_2/control/more/contract.json',
                         'control/frozen_contract.json','control/frozen/contract.json'):
            with self.subTest(path=relative):
                reference=self.put(relative,{'schema':'r9_physical_contract_v1','synthetic':False})
                _,path=self.snapshot.bound_input(reference,'physical_contract')
                with self.assertRaises(ValueError):physical_root_from_bound_contract(self.snapshot,path)

    def test_receipt_paths_are_not_followed_or_rewritten(self):
        contract,receipt,_=self.fixture()
        _,path=self.snapshot.bound_input(contract,'physical_contract')
        receipt['worker_result']['path']='../../unbound/worker_result.json'
        before=copy.deepcopy(receipt)
        result=native_failure(self.snapshot,receipt,physical_contract_path=path)
        self.assertEqual(result['native_exit_code'],1)
        self.assertEqual(receipt,before)
        self.assertTrue(all(k.startswith('physical_r9_2/') for k in self.snapshot.index))

    def test_relocated_byte_bound_contract_uses_its_resolved_current_path(self):
        contract,_,projection=self.fixture()
        self.snapshot.lookup_aliases=['/mnt/d/original/R9']
        projection['source_refs']['physical_contract']=dict(contract,path='/mnt/d/original/R9/'+contract['path'])
        original=copy.deepcopy(projection)
        result,value=self.run_capture(projection)
        self.assertTrue(result['source_bindings_valid'])
        self.assertTrue(value['native_failures'][0]['stdout_source']['path'].startswith('physical_r9_2/'))
        self.assertEqual(value['projection'],original)
        self.assertEqual(projection,original)


if __name__=='__main__':unittest.main()
