"""Packaging cannot replace a live/old owner with a completed-looking index."""
from pathlib import Path
import importlib.util
import json
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[1]/'package_delivery_r9_2.py'
spec=importlib.util.spec_from_file_location('r9_2_delivery_test_target',SOURCE)
delivery=importlib.util.module_from_spec(spec);spec.loader.exec_module(delivery)


class DeliveryGates(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'R9';self.root.mkdir()
        self.state={'execution_profile':'r9_2','contract_path':'control/frozen/r9_2_epoch1/contract.json'}
        self.put(self.state['contract_path'],{'execution_profile':'r9_2','owner_id':'R9_2_EPOCH1','epoch_id':'r9_2_epoch1'})
        self.put('control/owner_r9_2_epoch1/keeper_return.json',{'status':'closed','ended_utc':20,'phases':{'B':{'status':'complete'}}})
        self.put('results/r9_2_epoch1/completion_owner.json',{'status':'closed','owner_id':'R9_2_EPOCH1','epoch_id':'r9_2_epoch1','cost_final':True,'unresolved_rejections':[]})
        self.ledger=self.root/'control/owner_r9_2_epoch1/ledger.jsonl'
        self.ledger.write_text('')
        self.returns=self.put('control/r9_2_development/main_exec_returns.json',{
            'schema':'r9_2_main_exec_returns_v1','protocol_id':delivery.PROTOCOL,
            'owner_id':'R9_2_EPOCH1','epoch_id':'r9_2_epoch1',
            'keeper':{'terminal':True,'exit_code':0,'exec_session_id':1},
            'controller':{'terminal':True,'exit_code':0,'exec_session_id':2}})

    def put(self,relative,value):
        path=self.root/relative;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(value),encoding='utf-8');return path

    def test_normalized_owner_without_unsupported_operations_field_accepted(self):
        value=delivery.require_main(self.state,self.returns,self.root)
        self.assertEqual(value['controller_exit_code'],0)
        self.assertEqual(value['finalized_owner'],'R9/results/r9_2_epoch1/completion_owner.json')

    def partial_owner(self):
        # project_owner's actual normalized shape has closed/cost_final and
        # rejection state; scientific partial does not mean an active owner.
        return self.put('results/r9_2_epoch1/partial_owner.json',{
            'status':'closed','cost_final':True,'unresolved_rejections':[],
            'owner_id':'R9_2_EPOCH1','epoch_id':'r9_2_epoch1',
            'campaign_id':'SYNTHETIC_DELIVERY_UNIT','started_at':0,'ended_at':20,
            'complete_wall_s':20})

    def test_finalized_partial_selected_only_when_completion_absent(self):
        (self.root/'results/r9_2_epoch1/completion_owner.json').unlink()
        partial=self.partial_owner()
        returned=json.loads(self.returns.read_text());returned['controller']['exit_code']=2
        self.returns.write_text(json.dumps(returned))
        self.ledger.write_text(''.join(json.dumps(event)+'\n' for event in [
            {'event':'native_admitted','operation_id':'settled'},
            {'event':'native_terminal','operation_id':'settled'}]))
        value=delivery.require_main(self.state,self.returns,self.root)
        self.assertEqual(value['finalized_owner'],'R9/results/r9_2_epoch1/partial_owner.json')
        self.assertEqual(value['controller_exit_code'],2)
        owner=json.loads(partial.read_text());owner['unresolved_operations']=['unsettled']
        partial.write_text(json.dumps(owner))
        with self.assertRaisesRegex(ValueError,'unresolved operations'):
            delivery.require_main(self.state,self.returns,self.root)

    def test_present_invalid_completion_never_falls_back_to_valid_partial(self):
        self.partial_owner()
        completion=self.root/'results/r9_2_epoch1/completion_owner.json'
        value=json.loads(completion.read_text());value['cost_final']=False
        completion.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'costs/operations'):
            delivery.require_main(self.state,self.returns,self.root)
        completion.write_text('{invalid JSON')
        with self.assertRaises(json.JSONDecodeError):
            delivery.require_main(self.state,self.returns,self.root)
        value['cost_final']=True;completion.write_text(json.dumps(value))
        self.assertEqual(delivery.require_main(self.state,self.returns,self.root)['finalized_owner'],
                         'R9/results/r9_2_epoch1/completion_owner.json')

    def test_historical_state_and_active_new_keeper_rejected(self):
        with self.assertRaises(ValueError):delivery.require_main(dict(self.state,execution_profile='r9_1'),self.returns,self.root)
        self.put('control/owner_r9_2_epoch1/keeper_return.json',{'status':'active','ended_utc':None})
        with self.assertRaises(ValueError):delivery.require_main(self.state,self.returns,self.root)

    def test_missing_actual_exec_return_and_boolean_exit_rejected(self):
        value=json.loads(self.returns.read_text());value['controller']['exit_code']=True
        self.returns.write_text(json.dumps(value))
        with self.assertRaises(ValueError):delivery.require_main(self.state,self.returns,self.root)
        self.returns.unlink()
        with self.assertRaises(OSError):delivery.require_main(self.state,self.returns,self.root)

    def test_unsettled_admission_cannot_hide_in_normalized_owner(self):
        self.ledger.write_text(json.dumps({'event':'native_admitted','operation_id':'unsettled'})+'\n')
        with self.assertRaisesRegex(ValueError,'no terminal'):delivery.require_main(self.state,self.returns,self.root)

    def test_old_physical_disposition_cannot_substitute_new_one(self):
        path=self.put('physical/final_disposition.json',{'terminal':True,'status':'complete','basis':'old','unresolved_operations':[]})
        with self.assertRaises(ValueError):delivery.require_physical(path,self.root)


if __name__=='__main__':unittest.main()
