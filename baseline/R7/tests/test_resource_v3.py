"""RES-01..10 actual v3 entry/helper regression; local fixtures, zero SSH/EDA."""
from tests.fixture_paths import TASKPACK
import copy, hashlib, importlib.util, json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import Mock, patch
from genus_random import resource_sampler as s, resource_gate as g, native_admission as a, bounded_workspace as b
from genus_random.remote import SSHTransport, RemoteRunner, RemoteObservationPending, TransportError
import resource_v3_support as f
ROOT=f.ROOT

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
supervisor=module('v3_supervisor','tools/remote_operation.py')
probe=module('v3_lock_probe','tools/recovery_lock_probe.py')

class RES(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.res_v3_',dir=ROOT/'tests');self.folder=Path(self.temp.name)
        self.root,self.ctx=f.setup(self.folder)
    def tearDown(self):self.temp.cleanup()
    def bound_facts(self,req,lock=None):
        facts=f.facts(req['resource_admission']['context']);facts['lock']=lock;facts['sampled_under_lock']=bool(lock)
        return facts,a.evaluate_facts(req,facts,gate='final' if lock else 'client',require_early=bool(lock))
    def sampler(self,req,**kwargs):return self.bound_facts(req,kwargs.get('lock'))
    def mount(self,fd,path,**kwargs):return self.ctx['mount_identity'],self.ctx['mount_namespace'],{}
    def mutation(self,bootstrap=False,op='fixture_mutation'):
        ctx=copy.deepcopy(self.ctx);ctx['owner_phase_id']='P2_resources';ctx['owner_role']='resource_deployment';ctx['operation_class']='bounded_deployment'
        manifest={'operation_id':op,'canonical_root':str(self.root),'directories':[],
            'files':[{'path':'runs/deployment/input.v','bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}],'max_bytes':262144,'max_inodes':20}
        files={'runs/deployment/input.v':'x'}
        if bootstrap:
            newroot=self.folder/'new_leaf';ctx['canonical_root']=str(newroot);ctx['tmp_root']=str(newroot/'tmp');ctx['workspace_identity']=None
            ctx['managed_roots']=[ctx['managed_roots'][0],str(newroot)];ctx.pop('workspace_lock',None)
            ctx['workspace_authority']['canonical_root']=str(newroot);ctx['operation_class']='workspace_bootstrap'
            manifest.update(canonical_root=str(newroot),parent=str(self.folder),parent_identity=ctx['workspace_authority']['parent_identity'],basename='new_leaf',directories=['operations','runs','runs/deployment','tmp'],files=[])
            ctx['bootstrap_manifest']={k:copy.deepcopy(manifest[k]) for k in ('parent','parent_identity','basename','directories')};files={}
        manifest['bundle_sha256']=b.bundle_sha256(manifest)
        req=a.bind_request({'operation_id':op,'argv':[],'input_text_files':files,'environment':{'TMPDIR':ctx['tmp_root']},
            'timeout_seconds':120,'deadline_utc':time.time()+120,'workspace_manifest':manifest},ctx,ctx['operation_class'])
        return f.early(req)
    def execute(self,req):
        ctx=req['resource_admission']['context']
        with patch.object(b,'sample_and_evaluate',side_effect=self.sampler),patch.object(b,'observe_mount',return_value=(ctx['mount_identity'],ctx['mount_namespace'],{})):
            return b.execute(req)

    def test_RES01_captured_stack_exact_fd_not_order_or_maxid(self):
        captured=json.loads((TASKPACK/'fixtures/resource_mount_replay.json').read_bytes())['results'][0]['captured_rows']
        rows=[dict(x,fsroot='/') for x in captured]  # explicit synthetic new-column supplement
        raw='1 0 8:1 / / rw - ext4 /dev/root rw\n743 1 0:52 / /homes rw - autofs auto.homes rw\n579 743 0:57 / /homes rw - nfs4 kamino.ee.columbia.edu:/userHome rw\n'
        for ordered in [rows,rows[::-1]]:
            result=s.select_active_mount('/homes/user/x',os.makedev(0,57),'mnt_id:\t579\n',raw,{'filesystems':ordered})
            self.assertEqual(result['mount_id'],579);self.assertEqual(result['parent_id'],743)
        with self.assertRaisesRegex(ValueError,'columns incomplete'):
            s.select_active_mount('/homes/user/x',57,'mnt_id:579\n',raw,{'filesystems':captured})
        with self.assertRaises(ValueError):s.select_active_mount('/homes/user/x',57,'',raw,{'filesystems':rows})

    def test_RES01_observe_actual_local_fd_and_exact_findmnt_columns(self):
        fd,identity=s.open_directory(str(self.root))
        try:
            mount,namespace,raw=s.observe_mount(fd,str(self.root),deadline=time.monotonic()+10)
            self.assertEqual(mount['dev'],identity['dev']);self.assertEqual(namespace,s.namespace_identity())
            self.assertEqual(raw['findmnt']['argv'][-1],'ID,MAJ:MIN,TARGET,SOURCE,FSTYPE,OPTIONS,FSROOT')
            self.assertIn('mnt_id:',raw['fdinfo'])
        finally:os.close(fd)

    def test_RES04_applicability_consumed_by_actual_sampler(self):
        self.ctx['workspace_identity']={k:getattr(self.root.stat(),'st_'+k) for k in ('dev','ino','uid','gid','mode')}
        source=self.folder/'actual_fixture_source.txt';source.write_text('Fixture site statement: group and project quotas do not apply on fixture:/homes; new files use effective_gid.')
        for scope,subject in [('group',os.getgid()),('project',None)]:
            self.ctx['quota_applicability'].append({'scope':scope,'subject_id':subject,'status':'not_applicable_confirmed',
                'host':a.HOST,'quota_domain':self.ctx['quota_domain'],'valid_from_utc':0,'valid_until_utc':time.time()+120,
                'source_excerpt':'group and project quotas do not apply',
                'source':{'path':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'kind':'site_policy','issuer':'fixture site','issuer_uid':os.getuid()+1}})
        self.ctx['gid_inheritance']=dict(self.ctx['quota_applicability'][0],rule='effective_gid',source_excerpt='new files use effective_gid')
        real_lstat=Path.lstat
        def meta(path,*args,**kwargs):
            original=real_lstat(path,*args,**kwargs)
            if path==source:
                values=list(original);values[4]=os.getuid()+1;values[0]&=~0o022;return os.stat_result(values)
            return original
        def command(argv,**kwargs):
            text=''
            if '-u' in argv:
                text='Disk quotas for user sh4801 (uid %d):\nFilesystem blocks quota limit grace files quota limit grace\nfixture:/homes 1048576 104857600 157286400 0 1000 1000000 1500000 0\n'%os.getuid()
            return {'argv':argv,'stdout':text,'stderr':'','returncode':0 if text else 1}
        class User:pw_name='sh4801'
        with patch.object(Path,'lstat',meta),patch.object(s,'observe_mount',side_effect=self.mount),patch.object(s,'_command',side_effect=command),patch.object(s.socket,'getfqdn',return_value=a.HOST),patch.object(s.pwd,'getpwuid',return_value=User()):
            facts=s.collect_facts(self.ctx,g.parse_quota)
        self.assertTrue(facts['observation_complete'],facts['errors'])
        self.assertEqual([q['status'] for q in facts['quotas']],['known','not_applicable_confirmed','not_applicable_confirmed'])
        self.assertEqual(facts['billing_gid'],self.root.stat().st_gid)
        # Hardware topology is not claimed by this authority fixture; use the
        # frozen local software CPU facts for the pure evaluator only.
        facts.update({k:f.facts(self.ctx)[k] for k in ('allowed_cpu_ids','allocated_cpu_ids','cpu_topology','mem_available_bytes')})
        req=f.request(self.ctx);result=a.evaluate_facts(req,facts);self.assertTrue(result['admitted'])

    def test_RES02_same_device_bind_escape_nested_dev_and_ancestry(self):
        raw='1 0 8:1 / / rw - ext4 /dev/root rw\n579 1 0:57 / /homes rw - nfs4 server:/home rw\n900 579 0:57 /alternate /homes/sub\\040dir rw - nfs4 server:/home rw\n'
        row={'id':'900','maj:min':'0:57','target':'/homes/sub dir','source':'server:/home','fstype':'nfs4','options':'rw','fsroot':'/alternate'}
        result=s.select_active_mount('/homes/sub dir/file',57,'mnt_id:900\n',raw,{'filesystems':[row]})
        self.assertEqual(result['fsroot'],'/alternate')
        for path,dev,fdinfo in [('/homes/sub directory',57,'mnt_id:900\n'),('/homes/sub dir/file',52,'mnt_id:900\n'),('/homes/sub dir/file',57,'mnt_id:579\n')]:
            with self.subTest(path=path,dev=dev,fdinfo=fdinfo),self.assertRaises(ValueError):s.select_active_mount(path,dev,fdinfo,raw,{'filesystems':[row]})

    def test_RES03_quota_rc1_overlimit_empty_rpc_and_zero(self):
        cap=json.loads((ROOT/'tests/fixtures/resource_gate/captured_over_soft.json').read_bytes())['quota']
        parsed=g.parse_quota(cap['stdout'],cap['stderr'],1,argv=cap['argv'],scope='user',subject='sh4801')
        self.assertEqual(parsed['status'],'known');self.assertEqual(parsed['byte_soft_limit']-parsed['used_bytes'],-1710804992)
        for text,err in [('', ''),(cap['stdout'],'RPC failed')]:
            self.assertEqual(g.parse_quota(text,err,1,argv=cap['argv'],scope='user',subject='sh4801')['status'],'unknown')
        req=f.request(self.ctx);facts=f.facts(self.ctx);facts['quotas'][0]['used_bytes']=101*1024**3
        outcome=g.evaluate(self.ctx['policy'],facts,req['resource_admission']['context'],expected_context=a.validate_request(req))
        self.assertFalse(outcome['admitted']);self.assertLess(outcome['effective_headroom']['bytes'],0)

    def test_RES04_no_self_issued_authority_wrong_subject_expired(self):
        source=self.folder/'site_policy.txt';source.write_text('project quotas are not applicable for this fixture domain')
        entry={'scope':'project','subject_id':None,'status':'not_applicable_confirmed','host':a.HOST,'quota_domain':self.ctx['quota_domain'],
            'valid_from_utc':0,'valid_until_utc':time.time()+100,'source_excerpt':'project quotas are not applicable',
            'source':{'path':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'kind':'site_policy','issuer':'site','issuer_uid':os.getuid()}}
        with self.assertRaisesRegex(ValueError,'self-issued'):s._authority(entry,self.ctx,f.facts(self.ctx),time.time())
        # Emulate independently protected site evidence metadata only; bytes are
        # really read and checked. This is a provenance fixture, not site proof.
        observed=source.stat();foreign=list(observed);foreign[4]=os.getuid()+1;foreign[0]&=~0o022;st=os.stat_result(foreign)
        entry['source']['issuer_uid']=st.st_uid
        with patch.object(Path,'lstat',return_value=st):
            verified=s._authority(entry,self.ctx,f.facts(self.ctx),time.time());self.assertEqual(verified['sha256'],entry['source']['sha256'])
            for change in [{'quota_domain':'wrong'},{'subject_id':5},{'valid_until_utc':1},{'source_excerpt':'invented'}, {'source':dict(entry['source'],sha256='0'*64)}]:
                bad=copy.deepcopy(entry);bad.update(change)
                with self.subTest(change=change),self.assertRaises(ValueError):s._authority(bad,self.ctx,f.facts(self.ctx),time.time())
        facts=f.facts(self.ctx);facts['quotas'][1]={'scope':'group','status':'unknown','applicable':'unknown'}
        with self.assertRaises(a.AdmissionDenied):a.evaluate_facts(f.request(self.ctx),facts)

    def test_RES04_setgid_billing_identity_not_all_groups(self):
        identity={'gid':987,'mode':0o42750};mount={'fstype':'nfs4','options':'rw','super_options':'rw'}
        self.assertEqual(s.billing_group(identity,mount,123,self.ctx,{},time.time()),(987,'parent_setgid'))
        identity['mode']=0o40700
        with self.assertRaises(ValueError):s.billing_group(identity,mount,123,self.ctx,{},time.time())
        mount['fstype']='ext4';self.assertEqual(s.billing_group(identity,mount,123,self.ctx,{},time.time())[0],123)

    def test_RES05_actual_bounded_bootstrap_then_existing_root(self):
        req=self.mutation(bootstrap=True);result=self.execute(req)
        self.assertEqual(result['status'],'complete',result)
        root=Path(result['canonical_root']);self.assertTrue(root.is_dir());self.assertEqual(set(p.name for p in root.iterdir()),{'.bootstrap_intent.json','.bootstrap_receipt.json','.expensive_job.lock','operations','runs','tmp'})
        ctx=copy.deepcopy(req['resource_admission']['context']);ctx['workspace_identity']=result['workspace_identity'];ctx['workspace_lock']=result['workspace_lock'];ctx['operation_class']='bounded_deployment'
        a.validate_context(ctx)
        again=self.execute(req);self.assertNotEqual(again['status'],'complete');self.assertEqual(again['remote_writes'],0)
        reconciliation=b.reconcile(req);self.assertEqual(reconciliation['status'],'complete');self.assertEqual(reconciliation['remote_writes'],0)

    def test_RES05_unknown_resource_and_lock_create_nothing(self):
        req=self.mutation(bootstrap=True)
        with patch.object(b,'sample_and_evaluate',side_effect=a.AdmissionDenied('unknown quota')):
            result=b.execute(req)
        self.assertEqual(result['remote_writes'],0);self.assertFalse(Path(req['workspace_manifest']['canonical_root']).exists())
        with a.existing_project_locks(req['resource_admission']['context']):
            result=b.execute(req)
        self.assertEqual(result['remote_writes'],0)

    def test_RES06_parent_symlink_or_identity_swap_has_zero_mutation(self):
        req=self.mutation(bootstrap=True);bad=copy.deepcopy(req)
        bad['resource_admission']['context']['bootstrap_manifest']['parent_identity']['ino']+=1
        bad=a.bind_request(bad,bad['resource_admission']['context'],'workspace_bootstrap')
        # Corrupting only one of the independent parent bindings rejects before
        # any remote allocation; it cannot self-certify a replacement parent.
        with self.assertRaises(a.AdmissionDenied):b.validate_manifest(bad)
        link=self.folder/'link';link.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError):s.open_directory(str(link))
        req=self.mutation();expected=req['resource_admission']['context']['workspace_identity'];saved=self.root.with_name(self.root.name+'_old');self.root.rename(saved);self.root.mkdir()
        result=self.execute(req);self.assertEqual(result['remote_writes'],0);self.assertEqual(list(self.root.iterdir()),[])

    def test_RES06_stale_clock_namespace_and_missing_root_deny(self):
        req=f.request(self.ctx)
        for field,value in [('observed_utc',time.time()-61),('mount_namespace',{'dev':1,'ino':1}),('boot_id','different')]:
            facts=f.facts(self.ctx);facts[field]=value
            with self.subTest(field=field),self.assertRaises(a.AdmissionDenied):a.evaluate_facts(req,facts)
        facts=f.facts(self.ctx);facts.update(lock=dict(self.ctx['shared_lock'],held=True),sampled_under_lock=True);facts['earliest_observed_monotonic']-=61;facts['sampling_completed_monotonic']-=61
        with self.assertRaises(a.AdmissionDenied):a.evaluate_facts(req,facts,gate='final')
        facts=f.facts(self.ctx);facts['workspace_exists']=False
        with self.assertRaises(a.AdmissionDenied):a.evaluate_facts(req,facts)

    def test_RES06_sampler_total_and_command_remaining_deadline(self):
        ctx=copy.deepcopy(self.ctx);ctx['owner_deadline_utc']=time.time()+.05
        with patch.object(s.os,'sched_getaffinity',return_value=set(range(8))),patch.object(s.os,'sched_setaffinity') as affinity,patch.object(s,'_collect_facts',side_effect=lambda *args,**kwargs:time.sleep(.5)):
            start=time.monotonic();result=s.collect_facts(ctx,g.parse_quota)
        self.assertFalse(result['observation_complete']);self.assertLess(time.monotonic()-start,.3)
        self.assertIn('deadline',result['errors'][0]);self.assertEqual(affinity.call_args.args[1],set(range(8)))
        with patch.object(s.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'','')) as command:
            s._command(['fixture'],deadline=time.monotonic()+.04)
        self.assertGreater(command.call_args.kwargs['timeout'],0);self.assertLessEqual(command.call_args.kwargs['timeout'],.04)

    def test_RES06_BUD02_missing_mismatched_namespace_or_boot_is_pending(self):
        directory=self.root/'operations/ns_fixture';directory.mkdir()
        state={'status':'complete','ended_utc':'FIXTURE','manager_pid':99999999,'manager_birth':'absent',
            'boot_id':'fixture_boot','owned_processes':[],'remaining_owned_after_termination':[]}
        for change in ({},{'process_view':dict(s.process_view(),procfs_dev=-1)}, {'process_view':s.process_view(),'boot_id':'other_boot'}):
            (directory/'state.json').write_text(json.dumps(dict(state,**change)))
            complete,pending,rows=s._operations([str(self.root)],'fixture_boot')
            self.assertFalse(complete);self.assertEqual(len(pending),1);self.assertFalse(rows[0]['terminal_verified'])
        (directory/'state.json').write_text(json.dumps(dict(state,process_view=s.process_view())))
        complete,pending,_=s._operations([str(self.root)],'fixture_boot');self.assertTrue(complete);self.assertEqual(pending,[])
        (directory/'owned_processes.json').write_text(json.dumps({'boot_id':'fixture_boot','members':[]}))
        complete,pending,_=s._operations([str(self.root)],'fixture_boot');self.assertFalse(complete);self.assertIn('ownership process view',pending[0]['error'])

    def test_RES06_BUD02_actual_inspect_does_not_turn_hidden_pid_into_dead(self):
        from genus_random.remote import _confirmed_terminal
        directory=self.root/'operations/ns_inspect';directory.mkdir()
        state={'status':'complete','ended_utc':'FIXTURE','manager_pid':99999999,'manager_birth':'absent',
            'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'owned_processes':[],
            'native_process':{'pid':99999998,'birth':'absent'},'remaining_owned_after_termination':[]}
        class LocalInspector(SSHTransport):
            def _python(inner,source,*args,**kwargs):
                result=subprocess.run([sys.executable,'-B','-c','import socket,getpass\n'+source,*args],capture_output=True,timeout=5)
                self.assertEqual(result.returncode,0,result.stderr.decode());return result.stdout
        transport=LocalInspector(self.ctx)
        for view in (None,dict(s.process_view(),procfs_dev=-1)):
            changed=dict(state)
            if view is not None:changed['process_view']=view
            (directory/'state.json').write_text(json.dumps(changed));observation=transport.inspect('ns_inspect')
            self.assertIsNone(observation['state']['manager_alive_now']);self.assertFalse(_confirmed_terminal(observation))
        (directory/'state.json').write_text(json.dumps(dict(state,process_view=s.process_view())))
        self.assertTrue(_confirmed_terminal(transport.inspect('ns_inspect')))

    def test_RES06_BUD02_final_process_view_change_is_zero_workload_write(self):
        req=f.early(f.request(self.ctx));facts=f.facts(self.ctx);facts['process_view']['procfs_dev']=-1
        destination=self.root/'operations/fixture_probe'
        with patch.object(supervisor.os,'sched_getaffinity',return_value=set(range(8))),patch.object(supervisor.os,'sched_setaffinity') as affinity,patch.object(supervisor.subprocess,'Popen') as popen:
            with self.assertRaises(a.AdmissionDenied):supervisor._run_admitted(req,self.root,destination,facts,{'admitted':True})
        self.assertFalse(destination.exists());affinity.assert_not_called();popen.assert_not_called()

    def test_RES07_shell_mutations_no_ssh_scp_or_python(self):
        spy=self.folder/'bin';spy.mkdir();log=self.folder/'calls'
        for name in ('ssh','scp','python3'):
            path=spy/name;path.write_text('#!/bin/sh\necho '+name+' >> "'+str(log)+'"\nexit 99\n');path.chmod(0o700)
        for mode in ('bootstrap','put','run-stdin','submit','context','fetch-file'):
            result=subprocess.run(['/bin/bash',str(ROOT/'tools/transport.sh'),mode,'x','y'],env=dict(os.environ,PATH=str(spy)+':/usr/bin:/bin'),capture_output=True,text=True)
            self.assertEqual(result.returncode,2,(mode,result.stderr))
        self.assertFalse(log.exists())

    def test_RES07_direct_transport_and_worker_without_bound_context(self):
        transport=SSHTransport();transport._python=Mock();transport._exec=Mock()
        for action in (lambda:transport.upload('x',{'operation_id':'x'}),lambda:transport.launch('x'),lambda:transport.deploy_text('/x',b'x','x')):
            with self.assertRaises(a.AdmissionDenied):action()
        transport._python.assert_not_called();transport._exec.assert_not_called()
        req=f.early(f.request(self.ctx));req['resource_admission']['context']['owner_phase_id']='P1_software'
        with patch.object(supervisor.subprocess,'Popen') as popen:
            result=supervisor.launch(req,self.root)
        self.assertFalse(result['admitted']);popen.assert_not_called();self.assertEqual(list((self.root/'operations').iterdir()),[])

    def test_RES08_real_deployment_locked_recheck_and_readback(self):
        req=self.mutation();result=self.execute(req)
        self.assertEqual(result['status'],'complete',result);self.assertEqual((self.root/'runs/deployment/input.v').read_bytes(),b'x')
        self.assertEqual(result['files']['runs/deployment/input.v']['sha256'],hashlib.sha256(b'x').hexdigest())
        req=self.mutation(op='other');before=sorted(str(x) for x in self.root.rglob('*'))
        with patch.object(b,'sample_and_evaluate',side_effect=a.AdmissionDenied('fresh quota fell')):
            result=b.execute(req)
        self.assertEqual(result['remote_writes'],0);self.assertEqual(before,sorted(str(x) for x in self.root.rglob('*')))

    def test_RES08_native_final_deny_before_input_or_popen(self):
        req=f.early(f.request(self.ctx))
        with patch.object(supervisor,'sample_and_evaluate',side_effect=a.AdmissionDenied('fresh memory below floor')),patch.object(supervisor.subprocess,'Popen') as popen:
            result=supervisor.launch(req,self.root)
        self.assertFalse(result['admitted']);popen.assert_not_called();self.assertEqual(list((self.root/'operations').iterdir()),[])

    def test_RES08_partial_bootstrap_is_preserved_no_recreate(self):
        req=self.mutation(bootstrap=True)
        original=b._write_exclusive
        def fail(fd,path,data):
            if path=='.expensive_job.lock':raise OSError('EDQUOT fixture')
            return original(fd,path,data)
        with patch.object(b,'_write_exclusive',side_effect=fail):result=self.execute(req)
        self.assertEqual(result['status'],'partial_failure');self.assertGreater(result['remote_writes'],0)
        root=Path(result['canonical_root']);self.assertTrue(root.exists());identity=root.stat().st_ino
        self.assertEqual(b.reconcile(req)['status'],'pending');self.assertEqual(root.stat().st_ino,identity)
        transport=SSHTransport(req['resource_admission']['context']);transport.mutation_control_root=self.folder/'partial_controls'
        transport.admit=Mock(side_effect=lambda request:a.evaluate_facts(request,f.facts(request['resource_admission']['context'])))
        transport._python=Mock(return_value=json.dumps(result).encode())
        with self.assertRaises(a.AdmissionDenied):transport._mutate(req)
        other=self.mutation(bootstrap=True,op='new_partial_id')
        with self.assertRaises(RemoteObservationPending):transport._mutate(other)
        self.assertEqual(transport._python.call_count,1)

    def test_RES08_controller_preserves_partial_failure_and_writes(self):
        controller=module('v3_closure_native','tools/closure_native.py');budget=Mock()
        budget.admit_mutation.return_value={'effective_deadline_utc':time.time()+120}
        manifest=self.folder/'controller_manifest.json';manifest.write_text(json.dumps({'operation_id':'partial_controller'}))
        denied={'status':'partial_failure','admitted':False,'terminal':True,'remote_writes':3}
        with patch.object(controller,'ClosureBudget',return_value=budget),patch.object(controller,'live_context',return_value=copy.deepcopy(self.ctx)),patch.object(controller.remote,'SSHTransport') as transport:
            transport.return_value.bootstrap_workspace.side_effect=a.AdmissionDenied('partial fixture',denied)
            result=controller.mutate(self.folder/'unused_context',manifest,self.folder/'owner',bootstrap=True)
        self.assertEqual(result['status'],'partial_failure');self.assertEqual(result['remote_writes'],3)
        self.assertEqual(budget.record.call_args.args[1]['status'],'partial_failure')

    def test_RES07_production_transport_keeps_exact_request_through_runner(self):
        from test_remote_runner import FakeTransport
        backend=FakeTransport(['missing','complete','complete','complete']);outer=self
        class RoutedTransport(SSHTransport):
            def _python(self,source,*args,**kwargs):
                if 's.collect_facts' not in source:raise AssertionError('unexpected write route')
                context=json.loads(kwargs['data']);return json.dumps(f.facts(context)).encode()
            def _exec(self,command,data=None,timeout=30):
                outer.assertIn('--launch-stdin',command);outer.assertIn('-B',command)
                backend.request=json.loads(data);return json.dumps({'manager_pid':101,'admitted':True}).encode()
            def inspect(self,operation_id):return backend.inspect(operation_id)
            def fetch(self,operation_id,output_dir):return backend.fetch(operation_id,output_dir)
        transport=RoutedTransport(self.ctx);runner=RemoteRunner(self.root,transport=transport,admission_context=self.ctx,poll_s=.001,observe_timeout_s=2)
        result=runner.run('fixture_pipeline',['/fixed/tool','a b','$(literal)'],{'probe.tcl':'exit\n'}, {},time.time()+600,30)
        self.assertTrue(result['terminal']);self.assertEqual(result['execution_status'],'completed')
        original=json.loads((self.root/'runs/remote_control/fixture_pipeline/native_request.json').read_text())
        self.assertEqual(backend.request,original)
        self.assertEqual(list((self.root/'runs/deployment').iterdir()),[])

    def test_RES08_transport_timeout_pending_same_id_reconcile_only(self):
        req=self.mutation();ctx=req['resource_admission']['context'];transport=SSHTransport(ctx)
        transport.mutation_control_root=self.folder/'mutation_controls'
        transport.admit=Mock(side_effect=lambda request:a.evaluate_facts(request,f.facts(request['resource_admission']['context'])))
        transport._python=Mock(side_effect=TransportError('local fixture timeout'))
        with self.assertRaises(RemoteObservationPending):transport._mutate(req)
        self.assertEqual(transport._python.call_count,1)
        other=self.mutation(op='changed_id')
        with self.assertRaises(RemoteObservationPending):transport._mutate(other)
        self.assertEqual(transport._python.call_count,1)
        transport._python=Mock(return_value=json.dumps({'status':'pending','terminal':False,'remote_writes':0}).encode())
        result=transport._mutate(req);self.assertFalse(result['terminal'])
        packet=json.loads(transport._python.call_args.kwargs['data']);self.assertEqual(packet['action'],'reconcile')

    def test_RES08_frozen_remote_packet_executes_production_gate_locally(self):
        req=self.mutation();transport=SSHTransport(req['resource_admission']['context'])
        program,data=transport._mutation_packet(req,'execute')
        # Genuine source loader, process and ordinary final sampler, on this
        # local Linux host: its real host/mount cannot match the fake cadpc
        # fixture, so no write is permitted. No SSH method is invoked.
        p=subprocess.run([sys.executable,'-B','-c',program],input=data,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr.decode());result=json.loads(p.stdout)
        self.assertEqual(result['remote_writes'],0);self.assertFalse(result['admitted'])
        self.assertFalse((self.root/'runs/deployment/input.v').exists())

    def test_RES09_R0_fresh_adapter_exact_child_owner_readonly(self):
        raw=(f.TP/'random_budget.json').read_bytes();envelope=self.folder/'child_envelope.json';envelope.write_bytes(raw)
        budget=Mock();budget.root=self.folder;budget.envelope_path=envelope;budget.envelope=json.loads(raw);budget.envelope_sha256=hashlib.sha256(raw).hexdigest()
        start=time.time()-1;budget.active.return_value={'started_utc':start,'original_deadline_utc':time.time()+500}
        budget.spec.return_value={'role':'readiness'};budget.remaining.return_value=500
        calls=[]
        def observed(transport,source,*args,**kwargs):
            context=json.loads(kwargs['data']);calls.append(context)
            return json.dumps(f.facts(context)).encode()
        with patch.object(SSHTransport,'_python',observed):
            result=a.fresh_resource_check(budget,self.ctx,{'bytes':896409600,'inodes':3950,'basis':'frozen maximum plan'},out=self.folder/'fresh.json')
        self.assertTrue(result['admitted']);self.assertEqual(len(calls),1)
        self.assertEqual(calls[0]['owner_phase_id'],'R0_freeze');self.assertEqual(calls[0]['owner_protocol_id'],'GENUS_ASAP7_SHA256_RANDOM_V2')
        self.assertEqual(budget.record.call_args.args[1]['event'],'readiness_fresh_resource_observed')
        self.assertEqual(result['receipt']['sha256'],hashlib.sha256((self.folder/'fresh.json').read_bytes()).hexdigest())
        bound={name:json.loads(Path(result[name]['path']).read_bytes()) for name in ('decision','expected_context','policy')}
        self.assertTrue(g.validate_receipt(bound['decision'],bound['expected_context'],now=time.time(),policy=bound['policy'])['admitted'])
        for name in bound:self.assertEqual(result[name]['sha256'],hashlib.sha256(Path(result[name]['path']).read_bytes()).hexdigest())
        req=copy.deepcopy(result['request']);req['argv']=['/not/executed/fixture'];ctx=req.pop('resource_admission')['context']
        req=f.early(a.bind_request(req,ctx,'resource_observation'))
        with patch.object(supervisor.subprocess,'Popen') as popen:
            rejected=supervisor.launch(req,self.root)
        self.assertFalse(rejected['admitted']);popen.assert_not_called()

    def test_RES09_retained_plan_floor_and_no_double_debit(self):
        ctx=copy.deepcopy(self.ctx);ctx['retained_growth']['bytes']=100;req=f.request(ctx);facts=f.facts(ctx)
        for q in facts['quotas']:q['byte_soft_limit']=q['used_bytes']+5*1024**3
        expected=a.validate_request(req);out=g.evaluate(ctx['policy'],facts,req['resource_admission']['context'],expected_context=expected)
        self.assertEqual(out['per_operation_required_headroom']['bytes'],5*1024**3);self.assertEqual(out['required_headroom']['bytes'],5*1024**3+100);self.assertFalse(out['admitted'])
        ctx['retained_growth']['bytes']=0;req=f.request(ctx);out=g.evaluate(ctx['policy'],facts,req['resource_admission']['context'],expected_context=a.validate_request(req));self.assertTrue(out['admitted'],out['reason_codes'])

    def test_RES10_exact_production_lock_flags_and_independent_contender(self):
        flags=[];real=os.open
        def opened(path,mode,*args,**kwargs):
            if str(path).endswith('.expensive_job.lock'):flags.append(mode)
            return real(path,mode,*args,**kwargs)
        with patch.object(a.os,'open',side_effect=opened):receipt=probe.probe(self.ctx)
        self.assertEqual(receipt['result'],'passed');self.assertTrue(flags)
        for value in flags:
            self.assertEqual(value & os.O_ACCMODE,os.O_RDWR);self.assertTrue(value & os.O_NOFOLLOW);self.assertFalse(value & (os.O_CREAT|os.O_TRUNC))
        self.assertEqual(receipt['before'],receipt['after']);self.assertEqual(receipt['content_writes'],0)

    def test_RES10_same_inode_deduplicated_and_inherited_lifetime(self):
        ctx=copy.deepcopy(self.ctx);ctx['additional_locks']=[ctx['shared_lock'],ctx['workspace_lock']]
        with a.existing_project_locks(ctx) as locks:
            self.assertEqual(len(locks['fds']),2)
            inherited=[os.dup(fd) for fd in locks['fds']]
            with a.existing_project_locks(ctx,inherited_fds=inherited):pass
            with self.assertRaises(a.AdmissionDenied):
                with a.existing_project_locks(ctx):pass
        with a.existing_project_locks(ctx):pass

    def test_RES08_replay_decision_recomputes_not_label(self):
        req=f.request(self.ctx);facts=f.facts(self.ctx);facts['mem_available_bytes']=1
        expected=a.validate_request(req);out=g.evaluate(self.ctx['policy'],facts,req['resource_admission']['context'],expected_context=expected)
        self.assertFalse(g.replay_decision(out,expected)['admitted']);out['admitted']=True
        with self.assertRaises(ValueError):g.replay_decision(out,expected)

if __name__=='__main__':unittest.main(verbosity=2)
