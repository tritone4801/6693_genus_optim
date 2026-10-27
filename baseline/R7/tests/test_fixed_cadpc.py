"""Fixed cadpc resource/process checks; explicit software facts, no SSH/EDA."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch

from genus_random import native_admission as a, resource_gate as g, resource_sampler as s
from genus_random.remote import SSHTransport, _confirmed_terminal
from tests import resource_v3_support as f

spec=importlib.util.spec_from_file_location('fixed_cadpc_supervisor',f.ROOT/'tools/remote_operation.py')
supervisor=importlib.util.module_from_spec(spec);spec.loader.exec_module(supervisor)


def context(folder):
    root, ctx = f.setup(folder)
    raw = (f.ROOT/'config/cadpc_r5/recovery_budget.json').read_text()
    ctx.update(resource_profile='cadpc12_fixed_user', uid=35234,
        owner_protocol_id='SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5',
        owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=hashlib.sha256(raw.encode()).hexdigest(),
        owner_phase_id='B2_model', owner_role='model_qualification')
    ctx['owner_envelope_sha256'] = ctx['owner_budget_policy_sha256']
    ctx['shared_lock']['uid'] = 35234
    ctx['workspace_authority']['uid'] = 35234
    ctx['mount_namespace'] = s.mount_observation_identity(ctx)
    return root, ctx


def state(status='complete', boot='fixed_boot'):
    value = {'operation_id':'legacy', 'host':a.HOST, 'boot_id':boot,
        'manager_pid':12345, 'manager_birth':'100', 'native_process':{'pid':12346,'birth':'101'},
        'owned_processes':[{'pid':12347,'birth':'102'}], 'status':status,
        'remaining_owned_after_termination':[]}
    if status=='complete':value['ended_utc']=123456
    return value


class FixedCadpc(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='.fixed_cadpc_',dir=f.ROOT/'tests')
        self.folder=Path(self.temp.name)
        self.root,self.ctx=context(self.folder)
    def tearDown(self):self.temp.cleanup()

    def test_explicit_profile_never_reads_pid1_or_namespace(self):
        with (patch.object(s.os,'stat',side_effect=AssertionError('namespace stat forbidden')),
             patch.object(s.os,'readlink',side_effect=AssertionError('namespace readlink forbidden'))):
            self.assertEqual(s.process_view(self.ctx)['resource_profile'],'cadpc12_fixed_user')
            self.assertEqual(s.mount_observation_identity(self.ctx)['namespace_attestation'],'not_required')
            self.assertTrue(s.verify_process_view(state(),'fixed_boot',s.process_view(self.ctx),self.ctx))

    def test_actual_mount_observation_does_not_require_namespace(self):
        fd,_=s.open_directory(str(self.root))
        try:
            with patch.object(s,'namespace_identity',side_effect=AssertionError('namespace forbidden')):
                mount,identity,raw=s.observe_mount(fd,str(self.root),deadline=time.monotonic()+10,context=self.ctx)
            self.assertEqual(identity,s.mount_observation_identity(self.ctx))
            self.assertEqual(mount['dev'],self.root.stat().st_dev)
            self.assertIn('mountinfo',raw)
        finally:os.close(fd)

    def test_legacy_completed_state_reconciles_without_process_view(self):
        original=state();before=copy.deepcopy(original)
        result=s.reconcile_owned_state(original,{'boot_id':'fixed_boot','members':[]},'fixed_boot',self.ctx,
                                       observer=lambda pid,uid:None)
        self.assertTrue(result['process_terminal_verified'])
        self.assertTrue(result['legacy_process_view_missing'])
        self.assertFalse(result['scientific_success_inferred'])
        self.assertEqual(original,before)

    def test_production_inventory_returns_appendable_reconciliation_without_changing_source(self):
        operation=self.root/'operations/legacy';operation.mkdir()
        state_path=operation/'state.json';state_path.write_text(json.dumps(state()))
        original=state_path.read_bytes()
        # Local fixture ownership differs from the explicitly modeled remote UID.
        def read_fixture(path,uid=35234):
            self.assertEqual(uid,35234)
            return Path(path).read_bytes()
        with (patch.object(s,'read_owned_record',side_effect=read_fixture),
              patch.object(s,'_owned_process',return_value=None),
              patch.object(s,'namespace_identity',side_effect=AssertionError('namespace forbidden'))):
            complete,pending,observations=s._operations([str(self.root)],'fixed_boot',context=self.ctx)
        self.assertTrue(complete);self.assertEqual(pending,[])
        reconciliation=observations[0]['reconciliation']
        self.assertEqual(reconciliation['source_state_sha256'],hashlib.sha256(original).hexdigest())
        self.assertFalse(reconciliation['scientific_success_inferred'])
        self.assertEqual(state_path.read_bytes(),original)
        self.assertEqual(list(operation.iterdir()),[state_path])

    def test_plain_owned_record_checks_owner_and_refuses_symlink(self):
        source=self.folder/'record.json';source.write_text('{}')
        self.assertEqual(s.read_owned_record(source,os.getuid()),b'{}')
        with self.assertRaises(ValueError):s.read_owned_record(source,os.getuid()+1)
        alias=self.folder/'alias';alias.symlink_to(source)
        with self.assertRaises(OSError):s.read_owned_record(alias,os.getuid())

    def test_reboot_clears_liveness_but_preserves_incomplete_science(self):
        original=state('running','old_boot');before=copy.deepcopy(original)
        observer=Mock(side_effect=AssertionError('Do not inspect new-boot PID reuse'))
        result=s.reconcile_owned_state(original,None,'new_boot',self.ctx,observer=observer)
        self.assertTrue(result['process_terminal_verified'])
        self.assertEqual(result['recorded_status'],'running')
        self.assertFalse(result['scientific_success_inferred'])
        self.assertEqual(original,before);observer.assert_not_called()
        self.assertFalse(_confirmed_terminal({'state':dict(original,manager_alive_now=False,
            native_leader_alive_now=False,owned_alive_now=[])}))

    def test_matching_live_pid_blocks_even_a_recorded_complete_state(self):
        def observe(pid,uid):
            return {'pid':pid,'birth':'101','uid':uid,'state':'S'} if pid==12346 else None
        result=s.reconcile_owned_state(state(),None,'fixed_boot',self.ctx,observer=observe)
        self.assertFalse(result['process_terminal_verified'])
        self.assertEqual([x['pid'] for x in result['live_identities']],[12346])

    def test_reused_pid_is_not_killed_or_claimed_owned(self):
        with (patch.object(s.os,'kill',side_effect=AssertionError('Never kill while reconciling')),
             patch.object(s.os,'killpg',side_effect=AssertionError('Never kill while reconciling'))):
            result=s.reconcile_owned_state(state(),None,'fixed_boot',self.ctx,
                observer=lambda pid,uid:{'pid':pid,'birth':'new_birth','uid':uid,'state':'S'})
        self.assertTrue(result['process_terminal_verified']);self.assertEqual(result['live_identities'],[])
        self.assertTrue(all(x['disposition']=='pid_reused_or_foreign' for x in result['identities']))

    def test_actual_termination_does_not_signal_a_live_wrong_birth(self):
        child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'],start_new_session=True)
        try:
            tracker=supervisor.OwnedDescendants(child.pid,'wrong_birth',fixed_profile=True)
            with (patch.object(supervisor,'proc_snapshot',side_effect=AssertionError('No global process scan')),
                  patch.object(supervisor.os,'killpg',side_effect=AssertionError('No group signal')),
                  patch.object(supervisor.os,'kill',side_effect=AssertionError('No signal to wrong identity'))):
                self.assertEqual(tracker.terminate(wait_seconds=.1),[])
            self.assertIsNone(child.poll())
        finally:
            child.terminate();child.wait(timeout=5)

    def test_fixed_owned_child_termination_uses_actual_identity_without_global_scan(self):
        child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'],start_new_session=True)
        try:
            tracker=supervisor.OwnedDescendants(child.pid,supervisor.birth(child.pid),fixed_profile=True)
            with (patch.object(supervisor,'proc_snapshot',side_effect=AssertionError('No global process scan')),
                  patch.object(supervisor.os,'killpg',side_effect=AssertionError('No group signal'))):
                self.assertEqual(tracker.terminate(wait_seconds=2),[])
            child.wait(timeout=5)
            self.assertIsNotNone(child.returncode)
        finally:
            if child.poll() is None:child.kill();child.wait(timeout=5)

    def test_unknown_current_terminal_and_incomplete_identity_block(self):
        result=s.reconcile_owned_state(state('running'),None,'fixed_boot',self.ctx,observer=lambda pid,uid:None)
        self.assertFalse(result['process_terminal_verified'])
        bad=state();bad.pop('manager_birth')
        with self.assertRaisesRegex(ValueError,'PID/birth'):s.reconcile_owned_state(bad,None,'fixed_boot',self.ctx)
        with self.assertRaisesRegex(ValueError,'boot identities'):
            s.reconcile_owned_state(state(),{'boot_id':'wrong','members':[]},'fixed_boot',self.ctx)

    def test_profile_cannot_be_used_for_legacy_or_foreign_host_uid(self):
        for key,value in [('owner_protocol_id','SHA256_ASAP7_ADVANCE_20261025_R3'),('uid',1000),
                          ('host','other.example'),('resource_profile','other')]:
            bad=copy.deepcopy(self.ctx);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):s.process_view(bad)
        with self.assertRaisesRegex(ValueError,'process_view_missing'):
            s.verify_process_view(state(),'fixed_boot',{})

    def test_new_exact_owner_native_admission_binds_profile(self):
        req=f.request(self.ctx);expected=a.validate_request(req)
        self.assertEqual(expected['resource_profile'],'cadpc12_fixed_user')
        for key,value in [('resource_profile',None),('uid',0)]:
            bad=copy.deepcopy(self.ctx);bad[key]=value
            with self.subTest(key=key),self.assertRaises(a.AdmissionDenied):a.validate_request(f.request(bad))

    def xfs_facts(self):
        ctx=copy.deepcopy(self.ctx)
        mount=dict(ctx['mount_identity'],fstype='xfs',source='/dev/nvme0n1p4',options='rw',super_options='rw,noquota')
        ctx['mount_identity']=mount;ctx['quota_domain']=mount['source']
        ctx['workspace_authority']['quota_domain']=mount['source']
        facts=f.facts(ctx);facts['resource_profile']='cadpc12_fixed_user';facts['quotas']=[]
        for scope,subject in [('user',35234),('group',os.getgid()),('project',None)]:
            facts['quotas'].append({'scope':scope,'subject_id':subject,'filesystem':mount['source'],
                'status':'not_applicable_confirmed','applicable':False,
                'authority':{'kind':'linux_xfs_noquota','quota_domain':mount['source'],
                    'subject_id':subject,'mount_identity':copy.deepcopy(mount)}})
        return ctx,facts

    def test_local_xfs_noquota_uses_physical_headroom_and_never_nfs_semantics(self):
        ctx,facts=self.xfs_facts();req=f.request(ctx)
        self.assertTrue(a.evaluate_facts(req,facts)['admitted'])
        for fstype,source,options in [('nfs4','server:/home','rw,noquota'),('xfs','/dev/test','rw,uquota'),
                                      ('xfs','/dev/test','rw,noquota,pquota')]:
            changed=copy.deepcopy(facts);changed['mount_identity'].update(fstype=fstype,source=source,super_options=options)
            changed_ctx=copy.deepcopy(ctx);changed_ctx['mount_identity']=changed['mount_identity']
            changed_ctx['quota_domain']=source;changed_ctx['workspace_authority']['quota_domain']=source
            changed['quota_domain']=source
            for q in changed['quotas']:
                q['filesystem']=source;q['authority'].update(quota_domain=source,mount_identity=changed['mount_identity'])
            decision=g.evaluate(ctx['policy'],changed,f.request(changed_ctx)['resource_admission']['context'],
                expected_context=a.validate_request(f.request(changed_ctx)))
            self.assertIn('local_xfs_noquota_basis_unproven',decision['reason_codes'])
        low=copy.deepcopy(facts);low['filesystem']['available_bytes']=1
        with self.assertRaises(a.AdmissionDenied):a.evaluate_facts(req,low)

    def test_actual_sampler_fixed_profile_has_no_namespace_or_quota_command_dependency(self):
        ctx,_=self.xfs_facts();mount=ctx['mount_identity'];marker=s.mount_observation_identity(ctx)
        class User:pw_name='sh4801'
        with (patch.object(s,'observe_mount',return_value=(mount,marker,{})),
             patch.object(s,'namespace_identity',side_effect=AssertionError('namespace forbidden')),
             patch.object(s,'_command',side_effect=AssertionError('noquota must not query unrelated NFS quotas')),
             patch.object(s.socket,'getfqdn',return_value=a.HOST),patch.object(s.pwd,'getpwuid',return_value=User()),
             patch.object(s.os,'geteuid',return_value=35234)):
            facts=s.collect_facts(ctx,g.parse_quota)
        self.assertTrue(facts['observation_complete'],facts['errors'])
        self.assertEqual(len(facts['quotas']),3)
        self.assertEqual(facts['pending_operations'],[])

    def test_user_saved_admin_reply_requires_independent_bound_provenance_not_root_owner(self):
        message=self.folder/'original_reply.json';proof=self.folder/'issuer_receipt.json'
        message.write_text(json.dumps({'sender':'site@example.edu','message_id':'original-123',
                                      'body':'project quota not applicable on the named workspace'}))
        source={'kind':'administrative_reply','path':str(message),
            'sha256':hashlib.sha256(message.read_bytes()).hexdigest(),'issuer':'site@example.edu','message_id':'original-123'}
        proof.write_text(json.dumps({'source_sha256':source['sha256'],'issuer':source['issuer'],
                                    'message_id':source['message_id']}))
        source['issuer_receipt']={'path':str(proof),'sha256':hashlib.sha256(proof.read_bytes()).hexdigest()}
        binding={k:source[k] for k in ('path','sha256','issuer','message_id')}
        entry={'source':source,'host':a.HOST,'quota_domain':self.ctx['quota_domain'],
            'valid_from_utc':0,'valid_until_utc':time.time()+60,'scope':'project','subject_id':None,
            'source_excerpt':'project quota not applicable'}
        facts={'host':a.HOST,'quota_domain':self.ctx['quota_domain'],'uid':os.getuid()}
        self.ctx['workspace_authority']['external_evidence']=[binding]
        with self.assertRaisesRegex(ValueError,'provenance'):
            s._authority(entry,self.ctx,facts,time.time())
        bound=dict(binding,issuer_receipt=source['issuer_receipt'],
            provenance_kind='authenticated_original_reply',provenance_reference='SYNTHETIC provider receipt for local test')
        self.ctx['workspace_authority']['external_evidence']=[bound]
        authority=s._authority(entry,self.ctx,facts,time.time())
        self.assertEqual(authority['provenance_kind'],'authenticated_original_reply')
        source['issuer']='forged@example.edu'
        with self.assertRaises(ValueError):s._authority(entry,self.ctx,facts,time.time())


if __name__=='__main__':unittest.main()
