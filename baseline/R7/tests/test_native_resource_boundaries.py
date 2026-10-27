"""Observable v3 gate effects. Local controlled files/facts only; zero SSH/EDA."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT/'src'))
from genus_random import native_admission as admission
from genus_random import resource_sampler
from genus_random.remote import SSHTransport, RemoteRunner, RemoteObservationPending, TransportError, HOST, USER
from genus_random.engine import Engine
from genus_random.ledger import atomic_json
import resource_v3_support as v3


class ResourceFixture:
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='.resource_boundary_',dir=PROJECT/'tests')
        self.folder=Path(self.tmp.name);self.root,self.context=v3.setup(self.folder)
        self.now=time.time();self.request=self.make_request();self.facts=self.make_facts(self.request)

    def tearDown(self):
        self.tmp.cleanup()

    def make_request(self,context=None,operation='fixture_probe',kind='model_tiny_probe'):
        ctx=copy.deepcopy(context or self.context)
        request={'operation_id':operation,'argv':['/tools/cadence/GENUS/21.16/bin/genus','-batch','-files','{run_dir}/probe.tcl'],
            'input_text_files':{'probe.tcl':'# SOFTWARE FIXTURE ONLY\nexit\n'},
            'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':30,
            'deadline_utc':self.now+300,'client_phase_deadline':self.now+600}
        return admission.bind_request(request,ctx,kind)

    def make_facts(self,request):
        return v3.facts(request['resource_admission']['context'])

    def with_early(self,request=None):
        request=copy.deepcopy(request or self.request)
        request['resource_admission']['early_receipt']=admission.evaluate_facts(request,self.make_facts(request))
        return request

    def denied_facts(self):
        facts=copy.deepcopy(self.facts)
        facts['quotas'][0]['used_bytes']=101*1024**3
        return facts

    def transport(self,facts=None):
        outer=self
        class FactsTransport(SSHTransport):
            def __init__(self):
                super().__init__(copy.deepcopy(outer.context));self.calls=[];self.uploaded=[];self.launches=0
            def _python(self,source,*args,**kwargs):
                self.calls.append((source,args))
                if 's.collect_facts' in source:return json.dumps(facts or outer.facts).encode()
                self.uploaded.append(args)
                raise AssertionError('Unexpected remote write in denial fixture')
            def inspect(self,operation_id):return {'exists':False,'state':None,'request':None,'host':HOST,'user':USER}
            def _exec(self,*args,**kwargs):self.launches+=1;raise AssertionError('Unexpected remote execution')
        return FactsTransport()


@unittest.skipUnless(sys.platform=='linux','Linux canonical-path resource fixtures; no SSH/native EDA')
class BoundaryFixture(ResourceFixture,unittest.TestCase):
    def test_direct_upload_without_context_has_no_observation_or_write(self):
        transport=SSHTransport();transport._python=Mock()
        with self.assertRaises(admission.AdmissionDenied):transport.upload('fixture_probe',self.request)
        transport._python.assert_not_called()

    def test_direct_launch_without_context_does_not_create_manager(self):
        transport=SSHTransport();transport._exec=Mock();transport._python=Mock()
        with self.assertRaises(admission.AdmissionDenied):transport.launch('fixture_probe')
        transport._exec.assert_not_called();transport._python.assert_not_called()

    def test_resource_rpc_failure_is_known_no_launch_without_remote_write(self):
        transport=SSHTransport(copy.deepcopy(self.context));transport._python=Mock(side_effect=TransportError('FIXTURE quota RPC unavailable'))
        transport._exec=Mock()
        with self.assertRaises(admission.AdmissionDenied) as error:transport.upload('fixture_probe',self.request)
        self.assertEqual(error.exception.receipt['status'],'denied')
        self.assertIn('resource_observation_incomplete',error.exception.receipt['reason_codes'])
        self.assertIn('read_only_transport_unavailable',error.exception.receipt['facts']['errors'][0])
        self.assertFalse(error.exception.receipt['facts']['native_started'])
        self.assertEqual(transport._python.call_count,1);transport._exec.assert_not_called()

    def test_direct_upload_quota_denial_never_opens_remote_request(self):
        transport=self.transport(self.denied_facts())
        with self.assertRaises(admission.AdmissionDenied):transport.upload('fixture_probe',self.request)
        self.assertEqual(len(transport.calls),1)
        self.assertEqual(transport.uploaded,[])
        self.assertEqual(list((self.root/'operations').iterdir()),[])

    def test_admitted_direct_upload_keeps_bound_control_in_memory(self):
        outer=self
        class LocalFactsTransport(SSHTransport):
            def _python(self,source,*args,**kwargs):
                if 's.collect_facts' in source:return json.dumps(outer.facts).encode()
                raise AssertionError('Upload must not allocate remote controls')
        transport=LocalFactsTransport(self.context);request=copy.deepcopy(self.request)
        receipt=transport.upload('fixture_probe',request)
        self.assertEqual(receipt['remote_writes'],0)
        saved=transport._requests['fixture_probe']
        self.assertTrue(saved['resource_admission']['early_receipt']['admitted'])
        admission.validate_request(saved,require_early=True)
        self.assertEqual(list((self.root/'runs/deployment').iterdir()),[])

    def test_runner_records_terminal_no_start_for_resource_denial(self):
        transport=self.transport(self.denied_facts())
        runner=RemoteRunner(self.root,transport=transport,admission_context=self.context)
        receipt=runner.run('fixture_probe',self.request['argv'],self.request['input_text_files'],{},self.now+600,30)
        self.assertEqual(receipt['execution_status'],'resource_denied')
        self.assertTrue(receipt['terminal']);self.assertFalse(receipt['started'])
        self.assertEqual(transport.uploaded,[]);self.assertEqual(transport.launches,0)
        self.assertTrue((self.root/'runs/remote_control/fixture_probe/admission_denied.json').is_file())

    def test_pending_old_id_prevents_new_id_even_if_resources_would_deny(self):
        atomic_json(self.root/'runs/remote_control/active.json',{'operation_id':'old_unknown','terminal':False})
        transport=self.transport(self.denied_facts());runner=RemoteRunner(self.root,transport=transport,admission_context=self.context)
        with self.assertRaises(RemoteObservationPending) as error:
            runner.run('new_id',self.request['argv'],{}, {},self.now+600,30)
        self.assertEqual(error.exception.receipt['resume_operation_id'],'old_unknown')
        self.assertEqual(transport.calls,[]);self.assertEqual(transport.launches,0)

    def test_engine_deployment_and_execution_without_context_stop_before_transport(self):
        engine=Engine(self.root);engine.remote.transport._python=Mock();engine.budget=Mock()
        path=self.root/'runs/deployment/input.v';path.write_text('module x; endmodule\n')
        with self.assertRaises(admission.AdmissionDenied):engine.deploy_text(path)
        with self.assertRaises(admission.AdmissionDenied):engine._run('new',{}, {},'P3_model',30)
        engine.budget.phase.assert_not_called();engine.remote.transport._python.assert_not_called()

    def test_changed_request_or_source_or_staging_prediction_rejects(self):
        changed=copy.deepcopy(self.request);changed['input_text_files']['probe.tcl']='changed'
        with self.assertRaisesRegex(admission.AdmissionDenied,'content differs'):admission.validate_request(changed)
        ctx=copy.deepcopy(self.context);ctx['sampler_sha256']='0'*64
        with self.assertRaisesRegex(admission.AdmissionDenied,'implementation changed'):admission.validate_request(self.make_request(ctx))
        ctx=copy.deepcopy(self.context);ctx['prediction']={'bytes':1,'inodes':1}
        with self.assertRaisesRegex(admission.AdmissionDenied,'underestimates'):admission.validate_request(self.make_request(ctx))

    def test_stale_and_foreign_early_receipts_cannot_authorize_final(self):
        for field,value in [('observed_utc',self.now-121),('host','other.example')]:
            request=self.with_early();request['resource_admission']['early_receipt']['facts'][field]=value
            with self.assertRaisesRegex(admission.AdmissionDenied,'Early resource receipt'):
                admission.validate_request(request,require_early=True)

    def test_output_and_tmp_escape_reject_before_any_remote_call(self):
        for key,value in [('SHA_OUT','/tmp/unbound/native'),('TMPDIR','/tmp')]:
            raw=copy.deepcopy(self.request);raw['environment'][key]=value
            ctx=raw.pop('resource_admission')['context'];raw=admission.bind_request(raw,ctx,'model_tiny_probe')
            with self.assertRaises(admission.AdmissionDenied):admission.validate_request(raw)

    def test_s4_stage_and_deployment_require_exact_claimed_child(self):
        ctx=copy.deepcopy(self.context)
        ctx.update(owner_phase_id='P4_fixed',owner_role='fixed_validation')
        claim={'reproduction_id':'repro_fixture','plan_sha256':'b'*64,'owner_phase_id':'P4_fixed',
            'owner_phase_start':ctx['owner_phase_start'],'owner_envelope_sha256':ctx['owner_envelope_sha256'],
            'operation_class':'fixed_sha_trial','worker_identity':{'pid':123,'birth':'456','boot_id':'FIXTURE_CONTROLLER_BOOT'},'status':'claimed'}
        ctx['parent_claim']=claim
        raw={'operation_id':'repro_fixture_lec','argv':[],'input_text_files':{},
             'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':30,'deadline_utc':self.now+300,
             'deployment':{'path':str(self.root/'runs/deployment/negative.v'),'bytes':10,'sha256':'c'*64}}
        with self.assertRaisesRegex(admission.AdmissionDenied,'child admission'):
            admission.validate_request(admission.bind_request(raw,ctx,'input_deployment'))
        ctx['child_admission']={'operation_id':'repro_fixture_lec','kind':'proof','stage_cap_s':900,
            'effective_deadline_utc':self.now+300,'parent_plan_sha256':claim['plan_sha256'],
            'parent_reproduction_id':claim['reproduction_id'],'worker_identity':claim['worker_identity'],'status':'admitted'}
        admission.validate_request(admission.bind_request(raw,ctx,'input_deployment'))
        ctx['child_admission']['operation_id']='different_id'
        with self.assertRaisesRegex(admission.AdmissionDenied,'differs'):
            admission.validate_request(admission.bind_request(raw,ctx,'input_deployment'))

    def test_mapping_setup_and_preflight_denial_allocate_no_remote_tree(self):
        context=copy.deepcopy(self.context);context['operation_id']='workspace_fixture'
        path=self.folder/'context.json';atomic_json(path,context)
        facts=self.denied_facts();calls=[]
        class LocalFactsTransport(SSHTransport):
            def _python(self,source,*args,**kwargs):
                calls.append(source)
                if 's.collect_facts' not in source:
                    raise AssertionError('Denied preparation attempted remote allocation')
                return json.dumps(facts).encode()
        def load_tool(name):
            spec=importlib.util.spec_from_file_location('r2_'+name+'_fixture',PROJECT/'tools'/('closure_'+name+'.py'))
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
        native=load_tool('native');preflight=load_tool('preflight')
        budget=Mock(envelope_sha256=context['owner_envelope_sha256'])
        budget.active.return_value={'started_utc':context['owner_phase_start'],'original_deadline_utc':self.now+600}
        budget.remaining.return_value=600
        with patch.object(native,'ClosureBudget',return_value=budget) as owner,patch.object(native.remote,'SSHTransport',LocalFactsTransport):
            chosen_repair=self.folder/'explicit_repair'
            with self.assertRaises(admission.AdmissionDenied):native.setup(path,repair=chosen_repair)
            owner.assert_not_called()
        with patch.object(preflight,'SSHTransport',LocalFactsTransport):
            self.assertEqual(preflight.run(path,self.folder/'local_denial.json'),2)
        self.assertEqual(len(calls),1)
        self.assertEqual(list((self.root/'operations').iterdir()),[])
        self.assertEqual(list((self.root/'transfer').iterdir()),[])

    def test_missing_managed_inventory_and_live_terminal_marker_remain_pending(self):
        operations=self.root/'operations'
        for i,status in enumerate(['complete','tool_error','environment_error','budget_cutoff','trial_timeout']):
            folder=operations/('terminal_'+str(i));folder.mkdir()
            atomic_json(folder/'state.json',{'status':status,'ended_utc':'HISTORICAL_FIXTURE',
                'boot_id':'FIXTURE_BOOT','manager_pid':99999999,'manager_birth':'not_live',
                'process_view':resource_sampler.process_view(),
                'owned_processes':[],'remaining_owned_after_termination':[]})
        complete,pending,rows=resource_sampler._operations([str(self.root)],'FIXTURE_BOOT')
        self.assertTrue(complete);self.assertEqual(pending,[]);self.assertEqual(len(rows),5)
        missing=self.folder/'missing_managed_root'
        complete,pending,_=resource_sampler._operations([str(missing)],'FIXTURE_BOOT')
        self.assertFalse(complete);self.assertTrue(pending)
        observed=resource_sampler._process(os.getpid())
        atomic_json(operations/'terminal_0/state.json',{'status':'complete','ended_utc':'FIXTURE',
            'boot_id':'FIXTURE_BOOT','manager_pid':os.getpid(),'manager_birth':observed['birth'],
            'process_view':resource_sampler.process_view(),
            'owned_processes':[],'remaining_owned_after_termination':[]})
        _,pending,_=resource_sampler._operations([str(self.root)],'FIXTURE_BOOT')
        self.assertEqual(pending[0]['operation_id'],'terminal_0')


@unittest.skipUnless(sys.platform=='linux','Linux flock and supervisor fixtures; no SSH/native EDA')
class LockedSupervisorBoundaries(ResourceFixture,unittest.TestCase):
    def setUp(self):
        super().setUp()
        spec=importlib.util.spec_from_file_location('r2_remote_operation_fixture',PROJECT/'tools/remote_operation.py')
        self.supervisor=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.supervisor)

    def final_facts(self,context,parser,lock=None):
        return dict(self.denied_facts(),lock=lock,sampled_under_lock=lock is not None)

    def test_final_denial_preserves_control_but_creates_no_operation_or_log(self):
        request=self.with_early();path=self.root/'runs/deployment/fixture_probe.json';atomic_json(path,request)
        before=path.read_bytes()
        for entry in (self.supervisor.run,self.supervisor.launch):
            with patch('genus_random.resource_sampler.collect_facts',side_effect=self.final_facts) as sample, \
                 patch.object(self.supervisor.subprocess,'Popen') as popen:
                result=entry(path,self.root)
            self.assertFalse(result['admitted']);self.assertFalse(result['native_started'])
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(list((self.root/'operations').iterdir()),[])
            self.assertEqual(list((self.root/'transfer').iterdir()),[])
            self.assertEqual(sample.call_count,1);popen.assert_not_called()

    def test_direct_supervisor_without_admission_is_zero_write(self):
        path=self.root/'runs/deployment/missing.json';atomic_json(path,{'operation_id':'missing'})
        with patch.object(self.supervisor.subprocess,'Popen') as popen:
            for entry in (self.supervisor.run,self.supervisor.launch):
                result=entry(path,self.root);self.assertFalse(result['admitted'])
        self.assertEqual(list((self.root/'operations').iterdir()),[]);popen.assert_not_called()

    def test_late_cpu_or_stage_expiry_refuses_before_workload_allocation(self):
        directory=self.root/'operations/fixture_probe'
        with patch.object(self.supervisor.os,'sched_getaffinity',return_value={0}), \
             patch.object(self.supervisor.subprocess,'Popen') as popen:
            with self.assertRaises(admission.AdmissionDenied):
                self.supervisor._run_admitted(self.request,self.root,directory,self.facts,{'admitted':True})
        self.assertFalse(directory.exists());popen.assert_not_called()
        request=copy.deepcopy(self.request);request['deadline_utc']=time.time()-1
        with patch.object(self.supervisor.os,'sched_getaffinity',return_value=set(range(8))), \
             patch.object(self.supervisor.os,'sched_setaffinity') as affinity, \
             patch.object(self.supervisor.subprocess,'Popen') as popen:
            with self.assertRaises(admission.AdmissionDenied):
                self.supervisor._run_admitted(request,self.root,directory,self.facts,{'admitted':True})
        self.assertFalse(directory.exists());affinity.assert_not_called();popen.assert_not_called()

    def test_changed_lock_inode_refuses_without_replacement_or_popen(self):
        lock=Path(self.context['shared_lock']['path']);lock.rename(lock.with_suffix('.old'));lock.touch()
        replacement=lock.stat().st_ino
        request=self.with_early();path=self.root/'runs/deployment/fixture_probe.json';atomic_json(path,request)
        with patch.object(self.supervisor.subprocess,'Popen') as popen:
            result=self.supervisor.launch(path,self.root)
        self.assertFalse(result['admitted']);self.assertEqual(lock.stat().st_ino,replacement);popen.assert_not_called()

    def test_two_workspace_and_maintenance_lock_contend_on_same_inode(self):
        ctx=copy.deepcopy(self.context);other=self.folder/'other'/'SHA256_ASAP7_RECOVERY_20261024_R2';other.mkdir(parents=True)
        otherlock=other/'.expensive_job.lock';otherlock.touch();st=otherlock.stat()
        ctx['workspace_lock']={'path':str(otherlock),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid}
        original=Path(ctx['shared_lock']['path']).stat().st_ino
        with admission.existing_project_locks(self.context):
            with self.assertRaises(admission.AdmissionDenied):
                with admission.existing_project_locks(ctx):pass
        with admission.existing_project_locks(ctx):pass
        self.assertEqual(Path(ctx['shared_lock']['path']).stat().st_ino,original)

    def test_passed_final_gate_reaches_existing_execution_only_after_locked_resample(self):
        request=self.with_early();path=self.root/'runs/deployment/fixture_probe.json';atomic_json(path,request)
        def facts(context,parser,lock=None):return dict(self.facts,lock=lock,sampled_under_lock=True)
        with patch('genus_random.resource_sampler.collect_facts',side_effect=facts) as sample, \
             patch.object(self.supervisor,'_run_admitted',return_value={'SOFTWARE_FIXTURE_ONLY':True}) as execute:
            result=self.supervisor.run(path,self.root)
        self.assertTrue(result['SOFTWARE_FIXTURE_ONLY']);sample.assert_called_once();execute.assert_called_once()
        self.assertEqual(list((self.root/'operations').iterdir()),[])


if __name__=='__main__':unittest.main()
