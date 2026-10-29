"""Synthetic setup recovery only: no SSH, remote writes, EDA or real owner."""
from contextlib import ExitStack
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT.parent)]
from control_runtime import config as cfg,mutation,owner
from control_runtime import test_control as control_fixture
from genus_random import remote
from genus_random.native_admission import AdmissionDenied,request_sha256


def complete(manifest):
    return {'schema':'workspace_mutation_receipt_v3','terminal':True,'status':'complete','remote_writes':3,
        **{k:manifest[k] for k in ('operation_id','canonical_root','bundle_sha256')}}


class SDKReadOnlyTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)
        self.manifest={'operation_id':'original_bootstrap','canonical_root':'/synthetic_leaf','bundle_sha256':'b'*64}
        self.ctx={'canonical_root':'/synthetic_leaf','host':'cadpc12.ee.columbia.edu','user':'sh4801','uid':35234,
            'boot_id':'synthetic_boot','owner_protocol_id':cfg.PROTOCOL,'owner_envelope_sha256':'a'*64,
            'owner_phase_id':'setup','owner_phase_start':0,'owner_binding_reference':{'path':'synthetic_binding'},
            'operation_class':'workspace_bootstrap'}
        self.request={'operation_id':self.manifest['operation_id'],'workspace_manifest':self.manifest,
            'argv':[],'input_text_files':{},'environment':{},'timeout_seconds':120,'deadline_utc':1,
            'resource_admission':{'context':self.ctx}}
        self.ctx['request_sha256']=request_sha256(self.request)
        self.original=copy.deepcopy(self.request)
        self.transport=remote.SSHTransport(copy.deepcopy(self.ctx));self.transport.mutation_control_root=self.path
        self.control,self.active=remote.workspace_mutation_control_paths(self.manifest['operation_id'],
            'workspace_bootstrap',control_root=self.path)
        self.control.write_text(json.dumps({'schema':'workspace_mutation_intent_v3','request':self.request,
            'terminal':False,'receipt':{'status':'pending','terminal':False,'remote_writes':None}}))
    def call(self):
        return self.transport.reconcile_workspace(self.manifest['operation_id'],'workspace_bootstrap',
            manifest=self.manifest,admission_deadline_utc=2)
    def test_expired_original_unknown_replays_only_read_action_without_apply(self):
        seen=[]
        def observation(source,**kwargs):
            packet=json.loads(kwargs['data']);seen.append(packet)
            return json.dumps({'schema':'workspace_reconciliation_v3','operation_id':self.manifest['operation_id'],
                'terminal':False,'status':'pending','remote_writes':0}).encode()
        with patch.object(self.transport,'_python',side_effect=observation), \
             patch.object(self.transport,'admit',side_effect=AssertionError('new admission')), \
             patch.object(self.transport,'_workspace_request',side_effect=AssertionError('new request')), \
             patch.object(self.transport,'_mutate',side_effect=AssertionError('second apply')):
            self.assertFalse(self.call()['terminal']);self.assertFalse(self.call()['terminal'])
        self.assertEqual([p['action'] for p in seen],['reconcile','reconcile'])
        self.assertTrue(all(p['request']==self.original for p in seen))
        saved=json.loads(self.control.read_bytes());self.assertEqual(saved['request'],self.original)
        self.assertEqual(saved['initial_receipt']['remote_writes'],None)
        self.assertEqual(len(saved['reconciliation_observations']),2)
    def test_complete_is_cached_without_second_rpc_and_keeps_original_binding(self):
        proof=complete(self.manifest);proof['request_sha256']=self.ctx['request_sha256']
        result={'schema':'workspace_reconciliation_v3','operation_id':self.manifest['operation_id'],
            'terminal':True,'status':'complete','original_receipt':proof}
        with patch.object(self.transport,'_python',return_value=json.dumps(result).encode()) as rpc:
            self.assertTrue(self.call()['terminal']);self.assertTrue(self.call()['terminal'])
        self.assertEqual(rpc.call_count,1)
        self.assertEqual(json.loads(self.control.read_bytes())['request'],self.original)
    def test_missing_intent_never_contacts_remote_or_reconstructs_request(self):
        self.control.unlink()
        with patch.object(self.transport,'_python',side_effect=AssertionError('remote call')):
            result=self.call()
        self.assertFalse(result['terminal']);self.assertIn('intent missing',result['reason'])
        self.assertFalse(self.control.exists())
    def test_wrong_deadline_or_completed_identity_cannot_settle(self):
        with patch.object(self.transport,'_python',side_effect=AssertionError('remote call')):
            with self.assertRaisesRegex(AdmissionDenied,'deadline'):
                self.transport.reconcile_workspace(self.manifest['operation_id'],'workspace_bootstrap',
                    manifest=self.manifest,admission_deadline_utc=.5)
        proof=complete(self.manifest);proof.update(request_sha256=self.ctx['request_sha256'],bundle_sha256='c'*64)
        result={'schema':'workspace_reconciliation_v3','operation_id':self.manifest['operation_id'],
            'terminal':True,'status':'complete','original_receipt':proof}
        with patch.object(self.transport,'_python',return_value=json.dumps(result).encode()):
            with self.assertRaisesRegex(AdmissionDenied,'receipt differs'):self.call()
        self.assertFalse(json.loads(self.control.read_bytes())['terminal'])


@unittest.skipUnless(sys.platform=='linux','Actual local Linux boot fixture, never EDA')
class SetupReconcileTests(unittest.TestCase):
    write=control_fixture.ControlTests.write;seed=control_fixture.ControlTests.seed
    facts=control_fixture.ControlTests.facts;setup_manifests=control_fixture.ControlTests.setup_manifests
    def setUp(self):
        control_fixture.ControlTests.setUp(self);self.setup_manifests();self.budget.start('setup')
        self.extra=ExitStack();self.addCleanup(self.extra.close)
        self.sdk=self.root/'synthetic_sdk'
        real=remote.workspace_mutation_control_paths
        self.extra.enter_context(patch.object(remote,'workspace_mutation_control_paths',
            side_effect=lambda op,kind,control_root=None:real(op,kind,control_root=control_root or self.sdk)))
    def unknown_bootstrap(self):
        manifest=owner.load(cfg.OWNER/'bootstrap_manifest.json')
        pending={'operation_id':manifest['operation_id'],'status':'pending','terminal':False,'remote_writes':None}
        with patch.object(mutation,'observe',return_value=self.facts(False)),patch.object(remote,'SSHTransport') as transport:
            transport.return_value.bootstrap_workspace.return_value=pending
            with self.assertRaises(remote.RemoteObservationPending):mutation.setup()
        return manifest
    def settle_bootstrap(self,manifest):
        receipt={'schema':'workspace_reconciliation_v3','operation_id':manifest['operation_id'],
            'status':'complete','terminal':True,'remote_writes':0,'original_receipt':complete(manifest)}
        with patch.object(remote,'SSHTransport') as transport:
            transport.return_value.reconcile_workspace.return_value=receipt
            mutation.reconcile('bootstrap');again=mutation.reconcile('bootstrap')
            self.assertEqual(transport.return_value.reconcile_workspace.call_count,1)
        self.assertTrue(again['already_settled'])
    def test_unknown_reconcile_and_resume_never_repeat_consumed_apply(self):
        manifest=self.unknown_bootstrap();original=(cfg.OWNER/'resources/workspace_bootstrap'/manifest['operation_id']/'receipt.json').read_bytes()
        pending={'operation_id':manifest['operation_id'],'status':'pending','terminal':False,'remote_writes':0}
        with patch.object(remote,'SSHTransport') as transport,patch.object(mutation,'observe') as observe:
            transport.return_value.reconcile_workspace.return_value=pending
            self.assertFalse(mutation.reconcile('bootstrap')['terminal']);self.assertFalse(mutation.reconcile('bootstrap')['terminal'])
            with self.assertRaises(remote.RemoteObservationPending):mutation.resume_setup()
            observe.assert_not_called();transport.return_value.bootstrap_workspace.assert_not_called()
            transport.return_value.deploy_bundle.assert_not_called()
        self.assertEqual(len([e for e in self.budget.events() if e.get('event')=='mutation_admitted']),1)
        self.assertEqual((cfg.OWNER/'resources/workspace_bootstrap'/manifest['operation_id']/'receipt.json').read_bytes(),original)
    def test_settled_bootstrap_allows_only_first_predeclared_deploy(self):
        manifest=self.unknown_bootstrap();start=copy.deepcopy(self.budget.phases()['setup']);self.settle_bootstrap(manifest)
        calls=[]
        class FirstDeploy:
            def __init__(inner,ctx):pass
            def bootstrap_workspace(inner,value):raise AssertionError('second bootstrap apply')
            def deploy_bundle(inner,value,contents):calls.append(value['operation_id']);return complete(value)
        with patch.object(mutation,'observe',return_value=self.facts(True)),patch.object(remote,'SSHTransport',FirstDeploy):
            self.assertEqual(mutation.resume_setup()['status'],'complete')
            with self.assertRaises(ValueError):mutation.resume_setup()
        self.assertEqual(calls,['physical_r9_2_deploy_001'])
        phase=self.budget.phases()['setup'];self.assertEqual(phase['started_utc'],start['started_utc'])
        self.assertEqual(phase['original_deadline_utc'],start['original_deadline_utc'])
        self.assertEqual(len([e for e in self.budget.events() if e.get('event')=='mutation_admitted']),2)
    def test_orphan_deploy_intent_denies_before_observe_or_new_admission(self):
        manifest=self.unknown_bootstrap();self.settle_bootstrap(manifest)
        deploy=owner.load(cfg.OWNER/'deployment_manifest.json');control,_=remote.workspace_mutation_control_paths(deploy['operation_id'],'bounded_deployment')
        control.parent.mkdir(parents=True);control.write_text(json.dumps({'terminal':False,'orphan_fixture_only':True}))
        with patch.object(mutation,'observe') as observe,patch.object(remote,'SSHTransport') as transport:
            with self.assertRaisesRegex(ValueError,'SDK intent/receipt'):mutation.resume_setup()
            observe.assert_not_called();transport.assert_not_called()
        self.assertEqual(len([e for e in self.budget.events() if e.get('event')=='mutation_admitted']),1)
    def test_admitted_deploy_missing_sdk_intent_stays_pending(self):
        manifest=self.unknown_bootstrap();self.settle_bootstrap(manifest)
        class UnknownDeploy:
            def __init__(inner,ctx):pass
            def deploy_bundle(inner,value,contents):return {'operation_id':value['operation_id'],'status':'pending','terminal':False,'remote_writes':None}
        with patch.object(mutation,'observe',return_value=self.facts(True)),patch.object(remote,'SSHTransport',UnknownDeploy):
            with self.assertRaises(remote.RemoteObservationPending):mutation.resume_setup()
        with patch.object(remote.SSHTransport,'_python',side_effect=AssertionError('missing intent must not contact remote')):
            result=mutation.reconcile('deploy')
        self.assertFalse(result['terminal']);self.assertIn('intent missing',result['reason'])
        with patch.object(mutation,'observe') as observe:
            with self.assertRaises(remote.RemoteObservationPending):mutation.resume_setup()
            observe.assert_not_called()
        self.assertEqual(len([e for e in self.budget.events() if e.get('event')=='mutation_admitted']),2)
    def test_active_symlink_denies_before_observe_or_new_admission(self):
        manifest=self.unknown_bootstrap();self.settle_bootstrap(manifest)
        deploy=owner.load(cfg.OWNER/'deployment_manifest.json')
        _,active=remote.workspace_mutation_control_paths(deploy['operation_id'],'bounded_deployment')
        active.parent.mkdir(parents=True)
        foreign=self.write('foreign_terminal_sdk_record.json',{'operation_id':'other','terminal':True,'status':'complete'})
        original=foreign.read_bytes();active.symlink_to(foreign)
        with patch.object(mutation,'observe') as observe,patch.object(remote,'SSHTransport') as transport:
            with self.assertRaisesRegex(ValueError,'active symlink'):mutation.resume_setup()
            observe.assert_not_called();transport.assert_not_called()
        self.assertEqual(foreign.read_bytes(),original)
        self.assertEqual(len([e for e in self.budget.events() if e.get('event')=='mutation_admitted']),1)
    def test_late_reconciliation_cannot_reopen_or_extend_setup(self):
        manifest=self.unknown_bootstrap();closed=self.budget.finish('setup','budget_exhausted')
        self.settle_bootstrap(manifest)
        self.assertIn(closed,self.budget.events())
        self.assertEqual(self.budget.phases()['setup']['status'],'budget_exhausted')
        self.assertEqual(self.budget.phases()['setup']['unresolved_operations_after_reconciliation'],[])
        with patch.object(mutation,'observe') as observe:
            with self.assertRaises(ValueError):mutation.resume_setup()
            observe.assert_not_called()

if __name__=='__main__':unittest.main()
