"""Synthetic current-main handoff boundaries, no SSH, owner keeper or EDA."""
from contextlib import ExitStack
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

REAL=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REAL),str(REAL.parent)]
from control_runtime import config as cfg,owner
from genus_random.closure_budget import ClosureBudget

class R92HandoffTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.project=Path(temporary.name)/'R9';self.project.mkdir()
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(cfg,'PROJECT_ROOT',self.project))
        self.stack.enter_context(patch.dict(os.environ,R9_EXECUTION_PROFILE='r9_2'))
        self.paths=owner.main_paths();main_owner=self.paths['owner'];main_owner.mkdir(parents=True)
        self.write('policy.json',{'synthetic_unit':True});self.write('authorization.json',{'synthetic_unit':True})
        raw=(REAL.parent/'config/r9_2_budget.json').read_bytes()
        self.write_bytes('config/r9_2_budget.json',raw);self.write_bytes('control/owner_r9_2_epoch1/envelope.json',raw)
        self.main={'execution_profile':'r9_2','owner_id':'R9_2_EPOCH1','epoch_id':'r9_2_epoch1',
            'campaign_id':'SYNTHETIC_HANDOFF_UNIT','synthetic':False,
            'inputs':{'budget':dict(owner.reference(self.project/'config/r9_2_budget.json'),path='R9/config/r9_2_budget.json')}}
        self.write('control/frozen/r9_2_epoch1/contract.json',self.main)
        self.binding={'protocol_id':'SHA256_ASAP7_R9_2_EPOCH1_20261029','contract':owner.reference(self.paths['contract']),
                      'execution_policy':owner.reference(self.project/'policy.json'),'user_authorization':owner.reference(self.project/'authorization.json')}
        self.write('control/owner_r9_2_epoch1/binding.json',self.binding)
        budget=ClosureBudget(main_owner);budget.start('Q_resources');budget.finish('Q_resources','complete')
        self.phases=budget.phases();phase=self.phases['Q_resources']
        self.terminal={'status':'closed','started_utc':phase['started_utc'],'ended_utc':phase['ended_utc'],
                       'envelope_sha256':hashlib.sha256(raw).hexdigest(),'phases':self.phases}
        self.write('control/owner_r9_2_epoch1/keeper_return.json',self.terminal)
        normalized={'status':'closed','cost_final':True,'unresolved_rejections':[],
            'owner_id':self.main['owner_id'],'epoch_id':self.main['epoch_id'],
            'campaign_id':self.main['campaign_id'],'started_at':self.terminal['started_utc'],
            'ended_at':self.terminal['ended_utc'],'complete_wall_s':self.terminal['ended_utc']-self.terminal['started_utc']}
        self.write('results/r9_2_epoch1/partial_owner.json',normalized)
        self.returns={'schema':'r9_2_main_exec_returns_v1','owner_id':self.main['owner_id'],'epoch_id':self.main['epoch_id'],
            'protocol_id':self.binding['protocol_id'],'keeper':{'exec_session_id':69077,'terminal':True,'exit_code':0},
            'controller':{'exec_session_id':18263,'terminal':True,'exit_code':2}}
        self.write('exec_returns.json',self.returns)
        self.handoff={'schema':'r9_physical_quiescent_handoff_v1','main_quiescent':True,'handoff_token':'SYNTHETIC_UNIT_ONLY',
            'main_contract':owner.reference(self.paths['contract']),
            'owner_return':owner.reference(main_owner/'keeper_return.json'),
            'ledger':owner.reference(main_owner/'ledger.jsonl'),
            'main_owner':owner.reference(self.paths['results']/'partial_owner.json'),
            'exec_returns':owner.reference(self.project/'exec_returns.json')}
        self.physical={'main_contract':self.handoff['main_contract'],'attempts':[{'role':'baseline_pilot'}]}
    def write_bytes(self,relative,raw):
        p=self.project/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);return p
    def write(self,relative,value):return self.write_bytes(relative,(json.dumps(value)+'\n').encode())
    def check(self):
        path=self.write('handoff.json',self.handoff)
        return owner.verify_handoff(path,self.physical)
    def replace(self,key,value):
        path=self.project/self.handoff[key]['path'];path.write_bytes((json.dumps(value)+'\n').encode())
        self.handoff[key]=owner.reference(path)
    def test_terminal_partial_baseline_allows_only_actual_returned_sessions(self):
        self.assertEqual(self.check()['main_owner'],self.handoff['main_owner'])
    def test_old_main_contract_cannot_substitute_for_current_epoch(self):
        bad=dict(self.main,epoch_id='r9_1_epoch2');self.replace('main_contract',bad)
        self.physical['main_contract']=self.handoff['main_contract']
        self.binding['contract']=self.handoff['main_contract'];self.write('control/owner_r9_2_epoch1/binding.json',self.binding)
        with self.assertRaisesRegex(ValueError,'R9.2 main identities'):self.check()
    def test_status_or_close_marker_cannot_replace_actual_keeper_return(self):
        self.replace('owner_return',dict(self.terminal,status='active'))
        with self.assertRaisesRegex(ValueError,'terminal main'):self.check()
    def test_pending_main_marker_denies_even_after_close_record(self):
        self.write('control/r9_2_epoch1/pending_operation.json',{'terminal':False})
        with self.assertRaisesRegex(ValueError,'still pending'):self.check()
    def test_sdk_operation_must_have_terminal_observation(self):
        self.write('runs/remote_control/active.json',{'terminal':False})
        with self.assertRaisesRegex(ValueError,'SDK operation'):self.check()
    def test_unknown_session_exit_never_counts_as_returned(self):
        bad=copy.deepcopy(self.returns);bad['controller']['exit_code']=None;self.replace('exec_returns',bad)
        with self.assertRaisesRegex(ValueError,'actually returned'):self.check()
    def test_missing_session_receipt_is_not_a_terminal_process(self):
        self.handoff.pop('exec_returns')
        with self.assertRaisesRegex(ValueError,'exec-session return references'):self.check()
    def test_nonterminal_keeper_session_denies_handoff(self):
        bad=copy.deepcopy(self.returns);bad['keeper']['terminal']=False;self.replace('exec_returns',bad)
        with self.assertRaisesRegex(ValueError,'actually returned'):self.check()
    def test_unrelated_session_cannot_substitute_for_current_controller(self):
        bad=copy.deepcopy(self.returns);bad['controller']['exec_session_id']=18264;self.replace('exec_returns',bad)
        with self.assertRaisesRegex(ValueError,'actually returned'):self.check()
    def test_finalized_owner_requires_explicit_no_unresolved_rejections(self):
        v=json.loads(owner.read_reference(self.handoff['main_owner']));v.pop('unresolved_rejections');self.replace('main_owner',v)
        with self.assertRaisesRegex(ValueError,'costs'):self.check()
    def test_unsettled_main_costs_denies_handoff(self):
        v=json.loads(owner.read_reference(self.handoff['main_owner']));v['cost_final']=False;self.replace('main_owner',v)
        with self.assertRaisesRegex(ValueError,'costs'):self.check()
    def test_omitted_real_ledger_bytes_denies_handoff(self):
        raw=owner.read_reference(self.handoff['ledger']);p=self.write_bytes('truncated.jsonl',raw.splitlines(keepends=True)[0])
        self.handoff['ledger']=owner.reference(p)
        with self.assertRaisesRegex(ValueError,'open phase'):self.check()
    def test_comparison_requires_successful_both_session_returns(self):
        self.physical['attempts'].append({'role':'confirmed_winner'})
        with self.assertRaisesRegex(ValueError,'both successful'):self.check()
    def test_old_project_state_has_no_effect_on_current_pending_guard(self):
        self.write('PROJECT_STATE.json',{'status':'complete_below_target','pending':[]})
        self.write('control/r9_2_epoch1/pending_operation.json',{'terminal':False})
        with self.assertRaisesRegex(ValueError,'still pending'):self.check()

if __name__=='__main__':unittest.main()
