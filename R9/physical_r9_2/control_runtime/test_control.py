"""Offline physical control integration; temporary fixtures only, no SSH/EDA."""
from contextlib import ExitStack
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from . import config as cfg
from . import owner,context,stage_package,mutation
from genus_random.closure_budget import ClosureBudget,validate_budget_records
from genus_random.ledger import atomic_json
from genus_random.native_admission import bind_request,validate_request,source_bindings,AdmissionDenied

REAL_ROOT=cfg.ROOT
REAL_PROJECT=cfg.PROJECT_ROOT


@unittest.skipUnless(sys.platform=='linux','Uses actual Linux boot identity; never EDA')
class ControlTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/'R9';self.physical=self.root/'physical_r9_2'
        self.physical.mkdir(parents=True)
        stack=ExitStack();self.addCleanup(stack.close)
        # This class isolates physical owner/request mechanics with synthetic
        # main records. Exact R9.2 main-boundary checks are exercised separately
        # in tests/test_handoff_r9_2.py and are not disabled in production.
        stack.enter_context(patch.object(owner,'verify_r9_2_main_boundary',return_value=None))
        for name,value in {'PROJECT_ROOT':self.root,'ROOT':self.physical,
            'OWNER':self.physical/'control/owner','BUDGET_FILE':self.physical/'config/budget.json',
            'RESOURCE_POLICY':self.physical/'config/resource_policy.json',
            'MAIN_EXEC_HANDLES':self.physical/'config/main_exec_handles.json',
            'MANAGED_ROOTS':self.physical/'control/managed_roots.json',
            'PRESTART_FACTS':self.physical/'control/prestart_facts.json'}.items():
            stack.enter_context(patch.object(cfg,name,value))
        for name in ('budget.json','resource_policy.json','main_exec_handles.json'):
            target=self.physical/'config'/name;target.parent.mkdir(exist_ok=True)
            shutil.copyfile(REAL_ROOT/'config'/name,target)
        inherited=json.loads((REAL_PROJECT.parent/'R8/control/owner_r8/deploy_context.json').read_bytes())['managed_roots']
        self.write('control/owner_r9_2_epoch1/managed_roots.json',inherited)
        self.write('physical_r9_2/control/managed_roots.json',list(dict.fromkeys(inherited+[cfg.NATIVE_ROOT])))
        facts={'canonical_root':cfg.NATIVE_ROOT,'workspace_exists':False,
            'parent_identity':{'dev':10,'ino':20,'uid':35234}}
        self.write('physical_r9_2/control/prestart_facts.json',facts)
        self.write('main_contract.json',{'synthetic_unit':True})
        self.write('main_return.json',{'status':'closed','started_utc':1,'ended_utc':2,'phases':{'B':{'status':'complete'}}})
        (self.root/'main_ledger.jsonl').write_text('\n'.join(json.dumps(v) for v in [
            {'event':'phase_started','phase_id':'B'},{'event':'native_admitted','operation_id':'B1'},
            {'event':'native_terminal','operation_id':'B1','terminal':True},{'event':'phase_finished','phase_id':'B'}])+'\n')
        self.write('bundle.json',{'synthetic_unit':True});self.write('receipt.json',{'synthetic_unit':True})
        self.write('baseline_lock.json',{'synthetic_unit':True});self.write('producer.py','synthetic unit')
        self.write('golden/sha.v','synthetic original bytes')
        gr=owner.reference(self.root/'golden/sha.v')
        self.contract={'schema':'r9_physical_contract_v1','protocol_id':cfg.PROTOCOL,
            'native_started':False,'synthetic':False,'baseline_bundle':owner.reference(self.root/'bundle.json'),
            'baseline_main_receipt':owner.reference(self.root/'receipt.json'),
            'main_contract':owner.reference(self.root/'main_contract.json'),
            'main_baseline_lock':owner.reference(self.root/'baseline_lock.json'),
            'producer_sources':[owner.reference(self.root/'producer.py')],
            'golden_manifest':{'provenance_directory':str(self.root/'golden'),
                'files':[{'name':'sha.v','sha256':gr['sha256'],'bytes':gr['bytes']}]}}
        self.contract_path=self.write('contract.json',self.contract)
        self.handoff={'schema':'r9_physical_quiescent_handoff_v1','main_quiescent':True,'handoff_token':'synthetic_unit_only',
            'main_contract':owner.reference(self.root/'main_contract.json'),
            'owner_return':owner.reference(self.root/'main_return.json'),'ledger':owner.reference(self.root/'main_ledger.jsonl')}
        self.handoff_path=self.write('handoff.json',self.handoff)
        self.assertFalse(owner.prepare(self.contract_path,self.handoff_path)['owner_started'])
        self.budget=ClosureBudget(cfg.OWNER)
        atomic_json(cfg.OWNER/'keeper_identity.json',owner.make_keeper_identity(self.budget,time.time(),time.monotonic(),owner.process_identity()))

    def write(self,path,value):
        target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(value)+'\n');return target

    def open_P(self):
        self.budget.start('setup');self.budget.finish('setup','complete');return self.budget.start('P')

    def admission(self,name='unit1',cap=1800):
        p=self.budget.active('P');now=time.time()
        plan={'reproduction_id':name,'owner_phase_id':'P','owner_phase_start':p['started_utc'],
            'owner_envelope_sha256':self.budget.envelope_sha256,'model_id':'unit_model','experiment_id':'unit_experiment',
            'input_set_sha256':'b'*64,'plan_sha256':'c'*64,
            'execution_deadline_utc':now+cap-62,'child_deadline_utc':now+cap-2}
        return self.budget.admit_native('P','physical_sha_trial',name,cap,bindings=plan)

    def seed(self):
        seed=json.loads((REAL_PROJECT.parent/'R8/control/owner_r8/deploy_context.json').read_bytes())
        seed.update(canonical_root=cfg.NATIVE_ROOT,tmp_root=cfg.NATIVE_ROOT+'/tmp',
            owner_envelope_sha256=self.budget.envelope_sha256,owner_binding_reference=owner.reference(self.budget.binding_path))
        seed['workspace_authority'].update(canonical_root=cfg.NATIVE_ROOT,parent=cfg.PARENT)
        seed['managed_roots']=owner.load(cfg.OWNER/'managed_roots.json')
        seed['physical_managed_roots']=owner.managed_roots_binding(self.budget)
        return self.write('seed.json',seed)

    def test_prepare_does_not_start_and_refuses_replacement(self):
        self.assertEqual(self.budget.events(),[])
        with self.assertRaisesRegex(ValueError,'already prepared'):owner.prepare(self.contract_path,self.handoff_path)

    def test_unresolved_main_operation_denies_handoff(self):
        text=(self.root/'main_ledger.jsonl').read_text().splitlines()
        (self.root/'main_ledger.jsonl').write_text('\n'.join(v for v in text if 'native_terminal' not in v))
        self.handoff['ledger']=owner.reference(self.root/'main_ledger.jsonl');self.write('handoff.json',self.handoff)
        with self.assertRaisesRegex(ValueError,'unresolved'):owner.verify_handoff(self.handoff_path,self.contract)

    def test_active_main_owner_denies_handoff(self):
        self.write('main_return.json',{'status':'active','started_utc':1,'ended_utc':2})
        self.handoff['owner_return']=owner.reference(self.root/'main_return.json');self.write('handoff.json',self.handoff)
        with self.assertRaisesRegex(ValueError,'terminal main'):owner.verify_handoff(self.handoff_path,self.contract)

    def test_producer_or_golden_change_denies_existing_owner(self):
        self.write('golden/sha.v','changed')
        with self.assertRaisesRegex(ValueError,'changed'):owner.verify_binding(self.budget)

    def test_real_budget_and_native_request_path(self):
        self.open_P();guard=self.admission()
        ctx=context.refreshed_execution_context(self.seed(),self.budget,guard,'unit1','unit1_trial','c'*64)
        request=bind_request({'operation_id':'unit1_trial','argv':['python','worker.py'],
            'input_text_files':{'job.json':json.dumps({'kind':'physical_trial'})},
            'environment':{'TMPDIR':ctx['tmp_root'],'TMP':ctx['tmp_root'],'TEMP':ctx['tmp_root']},
            'timeout_seconds':1800,'deadline_utc':guard['bindings']['execution_deadline_utc']},ctx,'physical_trial')
        validate_request(request)
        self.assertEqual(ctx['parent_claim']['operation_class'],'physical_sha_trial')
        self.assertEqual(self.budget.reserve_s('P'),600)
        with self.assertRaisesRegex(AdmissionDenied,'already claimed'):
            context.refreshed_execution_context(self.seed(),self.budget,guard,'unit1','unit1_trial','c'*64)
        bad=copy.deepcopy(request);bad['timeout_seconds']=7201
        bad=bind_request(bad,ctx,'physical_trial')
        with self.assertRaisesRegex(AdmissionDenied,'cap/deadline'):validate_request(bad)

    def test_pending_attempt_blocks_new_slot_and_fourth_attempt_denied(self):
        self.open_P();self.admission('one')
        with self.assertRaisesRegex(ValueError,'pending reconciliation'):self.admission('two')
        for name in ('one','two','three'):
            if name!='one':self.admission(name)
            self.budget.record('P',{'event':'native_terminal','operation_id':name,'terminal':True,
                'native_executed':False,'native_elapsed_s':0,'cpu_user_plus_system_s':0})
        with self.assertRaisesRegex(ValueError,'allowance exhausted'):self.admission('four')

    def test_phase_clock_cannot_restart_and_reserve_blocks_late_trial(self):
        now=time.time();mono=time.monotonic();clock=[now];mclock=[mono]
        self.budget=ClosureBudget(cfg.OWNER,clock=lambda:clock[0],monotonic_clock=lambda:mclock[0])
        atomic_json(cfg.OWNER/'keeper_identity.json',owner.make_keeper_identity(self.budget,now,mono,owner.process_identity()))
        self.budget.start('setup');clock[0]+=40;mclock[0]+=40;self.budget.finish('setup','complete')
        clock[0]+=200;mclock[0]+=200;phase=self.budget.start('P')
        self.assertEqual(phase['original_deadline_utc'],now+21600)
        self.assertEqual(phase['prestart_measured_charge_s'],200)
        self.assertEqual(self.budget.remaining('P'),21600-240)
        clock[0]=now+20000;mclock[0]=mono+20000
        with self.assertRaisesRegex(ValueError,'Insufficient complete trial'):
            self.budget.admit_native('P','physical_sha_trial','late',1800,bindings={})
        clock[0]=now+21601;mclock[0]=mono+21601
        with self.assertRaisesRegex(ValueError,'expired'):self.budget.active('P')
        with self.assertRaises(ValueError):self.budget.start('setup')

    def test_boot_change_and_tampered_phase_clock_denied(self):
        self.open_P()
        rows=self.budget.events();rows[-1]['physical_owner_clock']['started_utc']+=10
        with self.assertRaises(ValueError):validate_budget_records(self.budget.envelope,rows,envelope_sha256=self.budget.envelope_sha256)
        identity=owner.load(cfg.OWNER/'keeper_identity.json');identity['boot_id']='changed'
        atomic_json(cfg.OWNER/'keeper_identity.json',identity)
        with self.assertRaisesRegex(ValueError,'boot changed'):owner.owner_window(self.budget)

    def test_context_owner_reserve_cannot_be_relaxed(self):
        self.open_P();guard=self.admission();ctx=context.refreshed_execution_context(self.seed(),self.budget,guard,'unit1','unit1_trial','c'*64)
        ctx['owner_deadline_utc']=ctx['physical_owner_clock']['deadline_utc']-1
        with self.assertRaisesRegex(AdmissionDenied,'final reserve'):context.validate_context(ctx)

    def setup_manifests(self):
        for relative in stage_package.CORE:
            target=self.physical/'runtime'/relative;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(REAL_ROOT/'runtime'/relative,target)
        return stage_package.prepare()

    def facts(self,exists):
        seed=owner.load(self.seed())
        result={key:seed.get(key) for key in context.FACT_FIELDS}
        result.update(schema='r7_resource_context_facts_v1',real_remote_observation=True,synthetic=False,
            observed_utc=time.time(),canonical_root=cfg.NATIVE_ROOT,workspace_exists=exists,
            managed_roots=owner.load(cfg.OWNER/'managed_roots.json'),
            allowed_cpu_ids=list(range(8)),parent_identity={'dev':10,'ino':20,'uid':35234},
            workspace_identity={'dev':10,'ino':30,'uid':35234} if exists else None)
        if exists:result['workspace_lock']={'path':cfg.NATIVE_ROOT+'/.expensive_job.lock','dev':10,'ino':31,'uid':35234}
        return result

    def test_one_shot_setup_with_real_context_validation_and_mocked_transport(self):
        prepared=self.setup_manifests();self.assertEqual(prepared['native_EDA_launches'],0)
        self.budget.start('setup');calls=[]
        class Transport:
            def __init__(inner,ctx):context.validate_context(ctx);inner.ctx=ctx
            def bootstrap_workspace(inner,manifest):
                self.assertEqual(manifest['canonical_root'],cfg.NATIVE_ROOT)
                calls.append('bootstrap');return {'terminal':True,'status':'complete','remote_writes':1,
                    **{k:manifest[k] for k in ('operation_id','canonical_root','bundle_sha256')}}
            def deploy_bundle(inner,manifest,contents):
                self.assertEqual(len(contents),len(stage_package.CORE))
                calls.append('deploy');return {'terminal':True,'status':'complete','remote_writes':len(contents),
                    **{k:manifest[k] for k in ('operation_id','canonical_root','bundle_sha256')}}
        with patch.object(mutation,'observe',side_effect=[self.facts(False),self.facts(True)]),patch.object(mutation.remote,'SSHTransport',Transport):
            result=mutation.setup()
        self.assertEqual(result['status'],'complete');self.assertEqual(calls,['bootstrap','deploy'])
        self.assertEqual(len([e for e in self.budget.events() if e.get('event')=='mutation_admitted']),2)
        self.assertEqual(self.budget.phases()['setup']['native_elapsed_nested_s'],0)
        validate_budget_records(self.budget.envelope,self.budget.events(),envelope_sha256=self.budget.envelope_sha256)
        with self.assertRaises(ValueError):mutation.setup()

    def test_unknown_setup_preserves_pending_and_never_relaunches(self):
        self.setup_manifests();self.budget.start('setup')
        pending={'terminal':False,'status':'pending','remote_writes':None}
        with patch.object(mutation,'observe',return_value=self.facts(False)),patch.object(mutation.remote,'SSHTransport') as transport:
            transport.return_value.bootstrap_workspace.return_value=pending
            with self.assertRaises(mutation.remote.RemoteObservationPending):mutation.setup()
            with self.assertRaisesRegex(ValueError,'Partial physical setup'):mutation.setup()
            self.assertEqual(transport.return_value.bootstrap_workspace.call_count,1)
        rows=[e for e in self.budget.events() if e.get('event')=='mutation_terminal']
        self.assertFalse(rows[0]['terminal']);self.assertIsNone(rows[0]['remote_writes'])
        with self.assertRaisesRegex(ValueError,'pending reconciliation'):
            self.budget.admit_mutation('setup','bounded_deployment','cannot_deploy',120)

    def test_stale_or_foreign_facts_rejected_before_mutation(self):
        self.setup_manifests();self.budget.start('setup');facts=self.facts(False)
        facts['observed_utc']-=61
        path=self.write('facts.json',facts)
        with self.assertRaisesRegex(AdmissionDenied,'60 seconds'):
            context.build(path,cfg.OWNER/'allocation.json',cfg.OWNER,'setup','workspace_bootstrap')
        facts['observed_utc']=time.time();facts['canonical_root']+='_wrong';self.write('facts.json',facts)
        with self.assertRaisesRegex(AdmissionDenied,'intended leaf'):
            context.build(path,cfg.OWNER/'allocation.json',cfg.OWNER,'setup','workspace_bootstrap')

    def test_keeper_pid_reuse_is_not_live_owner(self):
        identity=owner.load(cfg.OWNER/'keeper_identity.json');identity['birth']='0'
        atomic_json(cfg.OWNER/'keeper_identity.json',identity)
        with self.assertRaisesRegex(ValueError,'process identity'):owner.owner_window(self.budget)

    def test_managed_root_list_cannot_silently_drop_existing_workspaces(self):
        atomic_json(cfg.OWNER/'managed_roots.json',[cfg.NATIVE_ROOT])
        with self.assertRaisesRegex(ValueError,'identity copy changed|omit actual main'):owner.verify_binding(self.budget)

    def test_truncated_roots_rejected_before_new_owner_creation(self):
        destination=self.physical/'control/rejected_owner'
        atomic_json(cfg.MANAGED_ROOTS,[cfg.NATIVE_ROOT,str(Path(cfg.SHARED_LOCK).parent)])
        with patch.object(cfg,'OWNER',destination):
            with self.assertRaisesRegex(ValueError,'omit actual main'):
                owner.prepare(self.contract_path,self.handoff_path)
        self.assertFalse(destination.exists())

    def test_truncated_roots_rejected_before_any_remote_observation(self):
        path=self.write('truncated_roots.json',[cfg.NATIVE_ROOT,str(Path(cfg.SHARED_LOCK).parent)])
        with patch('genus_random.remote.SSHTransport') as transport:
            with self.assertRaisesRegex(AdmissionDenied,'omit actual main'):context.observe(path)
        transport.assert_not_called()

    def test_runtime_denies_context_that_drops_historical_root(self):
        self.open_P();guard=self.admission('roots1')
        ctx=context.refreshed_execution_context(self.seed(),self.budget,guard,'roots1','roots1_trial','c'*64)
        ctx['managed_roots']=[cfg.NATIVE_ROOT]
        with self.assertRaisesRegex(AdmissionDenied,'omits bound main/historical'):context.validate_context(ctx)

    def test_bound_main_root_list_cannot_change_after_owner_preparation(self):
        path=owner.main_paths()['owner']/'managed_roots.json'
        atomic_json(path,owner.load(path)+['/synthetic_added_after_preparation'])
        with self.assertRaisesRegex(ValueError,'Bound physical input changed'):owner.verify_binding(self.budget)

    def test_actual_late_terminal_preserves_original_unknown_cost_and_no_new_attempt(self):
        self.open_P();self.admission('one')
        owner.record_terminal(self.budget,{'event':'native_terminal','operation_id':'one','terminal':False,
            'native_executed':None,'native_elapsed_s':None,'cpu_user_plus_system_s':None})
        terminal=self.budget.finish('P','budget_exhausted',{'synthetic_unit':True})
        self.assertIsNone(terminal['native_elapsed_nested_s']);self.assertEqual(terminal['native_pending_count'],1)
        owner.record_terminal(self.budget,{'event':'native_terminal','operation_id':'one','terminal':True,
            'native_executed':True,'native_elapsed_s':10,'cpu_user_plus_system_s':2})
        rows=self.budget.events();self.assertIn(terminal,rows)
        self.assertTrue(rows[-1]['late_reconciliation']['no_new_launch'])
        self.assertEqual(self.budget.phases()['P']['unresolved_operations_after_reconciliation'],[])
        self.assertIsNone(self.budget.phases()['P']['native_elapsed_nested_s'])
        with self.assertRaises(ValueError):self.admission('two')
        with self.assertRaises(ValueError):self.budget.start('P')
        bad=copy.deepcopy(rows);bad[-1]['late_reconciliation']['original_phase_finished_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'Late physical terminal'):
            validate_budget_records(self.budget.envelope,bad,envelope_sha256=self.budget.envelope_sha256)


if __name__=='__main__':unittest.main()
