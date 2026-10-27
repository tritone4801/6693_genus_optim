"""DEL v3 production boundaries. All archives/science in this file are software fixtures."""
from tests.fixture_paths import TASKPACK
from copy import deepcopy
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT / 'tests'))
from genus_random import closure_export as legacy
from genus_random import advance_export as export
from genus_random import advance_publication as publisher
from genus_random.advance_evidence import ref, sha
from genus_random.closure_budget import ClosureBudget
from genus_random.cadpc_protocol import NATIVE as CADPC_NATIVE
from genus_random.ledger import atomic_json, Ledger
from genus_random.packaging import build_payload
from genus_random.packaging import write_recovery_publication,write_publication
from genus_random import recovery_export as v2
import test_recovery_publication as legacy_fixture


class AdvanceDeliveryTests(unittest.TestCase):
    def setUp(self):
        temporary_root = ROOT / 'repair/advance_20261025_r3/tests'
        temporary_root.mkdir(parents=True, exist_ok=True)
        persistent=getattr(self,'persistent_root',None)
        if persistent is not None:
            persistent=Path(persistent).resolve();persistent.mkdir(parents=True,exist_ok=False)
            self.temp=SimpleNamespace(name=str(persistent),cleanup=lambda:None)
        else:
            self.temp = tempfile.TemporaryDirectory(prefix='.advance_fixture_', dir=temporary_root)
        self.root = Path(self.temp.name); self.repair = self.root / 'repair/advance_20261025_r3'
        self.repair.mkdir(parents=True); self.serial = 0
        self.parent, old = legacy_fixture.RecoveryPublicationTests.make_parent(SimpleNamespace(root=self.root, ledger=legacy_fixture.RecoveryPublicationTests.ledger))
        self.parent_binding = {'file_name': self.parent.name, 'bytes': old['archive_bytes'], 'sha256': old['archive_sha256'],
                               'payload_sha256': old['payload_sha256'], 'manifest_sha256': old['manifest_sha256']}
        for name in ('src', 'tools'):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns('__pycache__'))
        task = self.repair / 'taskpack/config'; task.mkdir(parents=True)
        cadpc=getattr(self,'protocol',None)==CADPC_NATIVE
        if cadpc:
            from tests.cadpc_fixture import a_return
            atomic_json(self.repair/'parent_A_return.json',a_return())
            atomic_json(self.repair/'binding.json',{'schema':'execution_binding_v3','protocol_id':CADPC_NATIVE,
                'repair_owner_return':ref(self.repair/'parent_A_return.json',self.repair)})
        policy = ROOT/'config/cadpc_r5/recovery_budget.json' if cadpc else TASKPACK/'config/recovery_budget.json'
        shutil.copy2(policy, task / 'recovery_budget.json'); shutil.copy2(policy, self.repair / 'envelope.json')
        atomic_json(task / 'task_contract.json', {'schema': 'sha256_advance_task_contract_v3', 'task_id': 'SOFTWARE_FIXTURE_ONLY', 'parent': self.parent_binding})
        self.contract = ref(task / 'task_contract.json', self.root)
        (self.repair / 'evidence.txt').write_text('SOFTWARE FIXTURE ONLY; no remote or native run\n', encoding='utf-8')
        evidence = ref(self.repair / 'evidence.txt', self.root)
        (self.repair / 'stdout.log').write_text('SOFTWARE FIXTURE ONLY\nRan 1 test in 0.001s\n\nOK\n', encoding='utf-8')
        (self.repair / 'stderr.log').write_bytes(b'')
        (self.root/'tests').mkdir();shutil.copy2(ROOT/'tests/test_advance_delivery.py',self.root/'tests/test_advance_delivery.py')
        receipt = {'passed': True, 'returncode': 0, 'tests_run': 1, 'command': ['synthetic-software-fixture'],
                   'environment': {'fixture': True}, 'source_bindings': {'src/genus_random/advance_export.py': sha(self.root / 'src/genus_random/advance_export.py'),
                       'tests/test_advance_delivery.py':sha(self.root/'tests/test_advance_delivery.py')},
                   'started_utc': time.time()-2, 'ended_utc': time.time()-1, 'acceptance_cases': ['DEL-FIXTURE'],
                   'stdout': ref(self.repair / 'stdout.log', self.root), 'stderr': ref(self.repair / 'stderr.log', self.root)}
        atomic_json(self.repair / 'software_test.json', receipt)
        documents = {
            'software': {'schema': 'sha256_software_admission_v3', 'status': 'passed', 'required_acceptance_cases': ['DEL-FIXTURE'], 'test_receipts': [ref(self.repair / 'software_test.json', self.root)]},
            'resource': {'schema': 'sha256_resource_assessment_v3', 'status': 'not_attempted', 'reason': 'Synthetic resource denial', 'evidence': [evidence]},
            'technology': {'schema': 'sha256_model_qualification_v3', 'status': 'unresolved', 'reason': 'Synthetic no qualified physical model', 'evidence': [evidence]},
        }
        for key, value in documents.items(): atomic_json(self.repair / (key + '.json'), value)
        atomic_json(self.repair / 'fixed.json', {'status': 'skipped', 'reason': 'Synthetic blocked resource/model',
                                               'gate_evidence': [ref(self.repair / 'resource.json', self.root), ref(self.repair / 'technology.json', self.root)]})
        self.status_paths = {key: key + '.json' for key in ('software', 'resource', 'technology', 'fixed')}
        now = [time.time()-20]; mono = [time.monotonic()-20]
        budget = ClosureBudget(self.repair, clock=lambda: now[0], monotonic_clock=lambda: mono[0])
        prefix=('B1_resources',) if cadpc else ('P0_evidence','P1_software','P2_resources')
        model_phase='B2_model' if cadpc else 'P3_model'
        for pid in (prefix if getattr(self,'prepare_model',False) else prefix+(model_phase,)):
            budget.start(pid); now[0] += 1; mono[0] += 1; budget.finish(pid, 'fixture_terminal')
        if getattr(self,'prepare_model',False):
            budget.start(model_phase);self.model_budget=budget;self.model_clock=now;self.model_monotonic=mono
        else:
            budget.skip('B3_fixed' if cadpc else 'P4_fixed', 'Synthetic blocked resource/model', {'path': 'fixed.json'})
            budget.start('B4_publish' if cadpc else 'P5_publish')
        self.pointer = self.root / 'CURRENT.json'; self.pointer.write_bytes(b'PREVIOUS_POINTER\n')

    def tearDown(self): self.temp.cleanup()

    def stage(self, **kwargs):
        self.serial += 1; path = self.root / ('stage_' + str(self.serial))
        export.prepare_advance_export(self.root, path, repair_root=self.repair, parent_bundle=self.parent,
                                      status_paths=self.status_paths, **kwargs)
        return path

    def audit(self, path, scope='payload', **kwargs):
        self.serial += 1
        with patch('subprocess.Popen', side_effect=AssertionError('Offline consumer cannot launch subprocess/SSH/EDA')):
            return legacy.audit_export(bundle=path, scope=scope, offline=True, out=self.root / ('audit_' + str(self.serial)), **kwargs)

    def publish(self, **kwargs):
        with patch('subprocess.Popen', side_effect=AssertionError('Publisher cannot launch subprocess/SSH/EDA')):
            return publisher.publish_advance(self.root, repair_root=self.repair, parent_bundle=self.parent, technology_root=None,
                                              output_dir=self.root / 'delivery', current_pointer=self.pointer, status_paths=self.status_paths, **kwargs)

    def make_v2_parent(self):
        """Construct old *read-only records*, never execute a v2 budget owner."""
        source=self.root/'synthetic_R2_source';repair=source/'repair/storage_mapping_20261024_r2'
        (repair/'taskpack/config').mkdir(parents=True)
        for name in ('src','tools'):shutil.copytree(ROOT/name,source/name,ignore=shutil.ignore_patterns('__pycache__'))
        old_binding={'archive_name':self.parent.name,'archive_sha256':sha(self.parent),'archive_bytes':self.parent.stat().st_size,
                     'payload_sha256':self.parent_binding['payload_sha256'],'manifest_sha256':self.parent_binding['manifest_sha256']}
        atomic_json(repair/'taskpack/config/task_contract.json',{'task_id':'SOFTWARE_FIXTURE_ONLY_R2','parent':old_binding})
        ids=['S0_inventory','S1_storage','S2_software','S3_mapping','S4_fixed','S5_delivery']
        roles=['inventory','storage_recovery','software','model_qualification','fixed_validation','publication']
        specs={pid:{'role':role,'budget_group':'maintenance','allowance_s':1800,'depends_on':ids[:i],
                    'native_operations':{}} for i,(pid,role) in enumerate(zip(ids,roles))}
        start=time.time()-30
        envelope={'schema':'recovery_budget_envelope_v2','phase_specs':specs,'group_caps_s':{'maintenance':10800},
                  'total_cap_s':10800,'reserves_s':{'S5_delivery_conservative_tail':120,'S3_mapping_cleanup':60},
                  'created_utc':start,'initial_charge_owner':'S0_inventory','initial_contract_read_measured_s':0}
        atomic_json(repair/'envelope.json',envelope);checksum=sha(repair/'envelope.json')
        raw=[];publication=[]
        for i,pid in enumerate(ids):
            spec=specs[pid];at=start+2*i
            beginning={'event':'phase_started','phase_id':pid,'started_utc':at,'original_deadline_utc':at+1800,
                       **{k:spec[k] for k in ('role','budget_group','allowance_s','native_operations')},'envelope_sha256':checksum}
            end={'event':'phase_finished','phase_id':pid,'ended_utc':at+1,'original_deadline_utc':at+1800,
                 'status':'sealed_for_publication' if i==5 else 'complete','measured_elapsed_s':1,'prestart_measured_charge_s':0,
                 'conservative_tail_charge_s':120 if i==5 else 0,'charged_s':121 if i==5 else 1,'envelope_sha256':checksum}
            if i==4:
                beginning['conditional_skip']=True;end.update(status='skipped',details={'reason':'Synthetic model blocked','gate_evidence':{'path':'fixed/fixed_validation.json'}})
            (publication if i==5 else raw).extend([beginning,end])
        for path,rows in ((repair/'ledger.jsonl',raw),(repair/'publication_ledger.jsonl',publication)):
            path.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        for path,value in (
            ('storage/storage_recovery.json',{'storage_status':'fixture_blocked','resource_gate_status':'blocked'}),
            ('assessments/software_admission.json',{'status':'passed'}),
            ('qualification/technology_qualification.json',{'status':'unresolved'}),
            ('fixed/fixed_validation.json',{'status':'skipped','baseline_admission':'not_admitted','reason':'Synthetic model blocked'})):
            atomic_json(repair/path,value)
        stage=self.root/'R2_stage';v2.prepare_recovery_export(source,stage,repair_root=repair,parent_bundle=self.parent)
        directory=self.root/'R2_delivery'
        payload=build_payload(stage,directory/'evidence_payload.zip',deadline_utc=time.time()+60)
        validation=v2.audit_export_v2(bundle=payload['path'],scope='payload',offline=True,out=self.root/'R2_validation')
        self.assertTrue(validation['artifact_closure_valid'],validation)
        sidecar=write_recovery_publication(directory,payload,repair_root=repair,validation=validation,deadline_utc=time.time()+60)
        (directory/'full_payload_audit.json').write_text(json.dumps(export.public(validation)),encoding='utf-8')
        atomic_json(directory/'final_delivery_audit.json',{'status':'candidate_verified','artifact_closure_valid':True,
                    'manifest_sha256':payload['manifest_sha256'],'payload_sha256':payload['sha256'],'statuses':validation['statuses']})
        members={'evidence_payload.zip':directory/'evidence_payload.zip','publication.json':directory/'publication.json',
                 'publication_ledger.jsonl':directory/'publication_ledger.jsonl','audit/final_delivery_audit.json':directory/'final_delivery_audit.json',
                 'audit/full_payload_audit.json':directory/'full_payload_audit.json'}
        transport,observed=publisher._write_transport(directory,members,'SOFTWARE_FIXTURE_R2.zip',sidecar['tail_deadline_utc'],time.time)
        commit={'schema':'recovery_transport_commit_v2','status':'committed','transport':{'path':transport.name,'sha256':sha(transport),'bytes':transport.stat().st_size},
                'payload_sha256':payload['sha256'],'manifest_sha256':payload['manifest_sha256'],'checkpoint_utc':sidecar['checkpoint_utc'],
                'tail_deadline_utc':sidecar['tail_deadline_utc'],'transport_observations':observed,'commit_prepared_utc':time.time(),
                **{k:{'member':member,'sha256':sha(members[member])} for k,member in (
                    ('publication','publication.json'),('publication_ledger','publication_ledger.jsonl'),('final_audit','audit/final_delivery_audit.json'),('full_payload_audit','audit/full_payload_audit.json'))}}
        commit_path=self.root/'parents/original_R2_commit.json';atomic_json(commit_path,commit)
        self.parent=transport;self.parent_binding={'file_name':transport.name,'bytes':transport.stat().st_size,'sha256':sha(transport),
                                                'payload_sha256':payload['sha256'],'manifest_sha256':payload['manifest_sha256']}
        atomic_json(self.repair/'taskpack/config/task_contract.json',{'task_id':'SOFTWARE_FIXTURE_ONLY','parent':self.parent_binding})
        return commit_path

    def test_blocked_delivery_is_integrity_valid_not_scientific_success(self):
        stage = self.stage(); value = self.audit(stage)
        self.assertTrue(value['artifact_closure_valid'], value)
        self.assertEqual(value['statuses']['overall_status'], 'science_blocked')
        self.assertEqual(value['statuses']['baseline_admission'], 'not_admitted')
        self.assertEqual(value['exit_code'], 2)
        self.assertEqual(value['parent_validation']['parent_promotion_status'], 'not_supplied')
        entries = legacy.load(stage / 'evidence_manifest.json')['entries']
        self.assertEqual(sum(r.get('kind') == 'exact_parent_archive' for r in entries), 1)
        self.assertFalse((stage / 'native').exists())

    def test_ready_labels_without_native_raw_model_are_rejected(self):
        value = legacy.load(self.repair / 'technology.json'); value['status'] = 'qualified_revised'
        atomic_json(self.repair / 'technology.json', value)
        checked = self.audit(self.stage())
        self.assertFalse(checked['artifact_closure_valid'])
        self.assertNotEqual(checked.get('statuses', {}).get('overall_status'), 'fixed_validation_complete')

    def test_wrong_parent_and_changed_source_are_rejected_without_fallback(self):
        stage = self.stage(); row = next(r for r in legacy.load(stage / 'evidence_manifest.json')['entries'] if r.get('kind') == 'exact_parent_archive')
        (stage / row['path']).write_bytes(b'changed parent')
        self.assertFalse(self.audit(stage)['artifact_closure_valid'])
        stage = self.stage(); (stage / 'src/genus_random/advance_export.py').write_text('changed source')
        self.assertFalse(self.audit(stage)['artifact_closure_valid'])

    def test_saved_json_cannot_recreate_process_local_semantic_trust(self):
        stage = self.stage(); first = self.audit(stage)
        export._CACHE.clear(); export._PARENTS.clear()
        with patch.object(export, '_parent_semantics', wraps=export._parent_semantics) as actual:
            second = self.audit(stage, validated_payload=json.loads(json.dumps(export.public(first))))
        self.assertTrue(second['artifact_closure_valid'], second)
        self.assertFalse(second['semantic_validation_reused']); self.assertEqual(actual.call_count, 1)

    def test_R2_schema_parent_and_original_commit_missing_present_or_mismatched(self):
        commit=self.make_v2_parent()
        missing=self.audit(self.stage())
        self.assertTrue(missing['artifact_closure_valid'],missing)
        self.assertEqual(missing['parent_validation']['parent_transport_status'],'unverified_missing_commit')
        correct=self.audit(self.stage(parent_commit=commit))
        self.assertTrue(correct['artifact_closure_valid'],correct)
        self.assertEqual(correct['parent_validation']['parent_transport_status'],'transport_committed')
        changed=legacy.load(commit);changed['transport']['sha256']='0'*64
        atomic_json(commit,changed)
        wrong=self.audit(self.stage(parent_commit=commit))
        self.assertFalse(wrong['artifact_closure_valid']);self.assertTrue(wrong['contradictions'])

    def test_tail_insufficient_does_not_seal_or_update_pointer(self):
        actual=publisher.audit_export_v3;clock=[time.time()]
        def slow_probe(**kwargs):
            result=actual(**kwargs)
            if str(kwargs['out']).endswith('live_probe'):clock[0]+=40
            return result
        with patch.object(publisher,'audit_export_v3',side_effect=slow_probe):
            with self.assertRaisesRegex(ValueError,'tail'):self.publish(clock=lambda:clock[0])
        self.assertEqual(ClosureBudget(self.repair).phases()['P5_publish']['status'],'active')
        self.assertEqual(self.pointer.read_bytes(),b'PREVIOUS_POINTER\n')

    def test_public_cli_same_process_cache_cannot_skip_changed_archive_or_source(self):
        result=self.publish();observation=legacy.load(self.root/'delivery/portable_cli_observation.json')
        self.assertTrue(observation['semantic_validation_reused']);self.assertFalse(observation['new_process_full_replay_repeated'])
        value=legacy.load(self.root/'delivery/work/full_payload_audit/audit.json')
        export._CACHE.clear();export._PARENTS.clear();export._ARCHIVES.clear()
        # A saved JSON's old token is not enough even after a real publication.
        moved=self.root/'fresh';moved.mkdir();shutil.copy2(result['exchange'],moved/Path(result['exchange']).name)
        with patch.object(export,'_parent_semantics',wraps=export._parent_semantics) as actual:
            checked=self.audit(moved/Path(result['exchange']).name,scope='delivery',input_format='exchange',validated_payload=value)
        self.assertTrue(checked['artifact_closure_valid'],checked);self.assertEqual(actual.call_count,1)

    def test_DEL04_external_technology_change_rejects_live_cached_consumer(self):
        tech=self.root/'explicit_technology';(tech/'lib').mkdir(parents=True)
        library=tech/'lib/fixture.lib';library.write_bytes(b'Explicit software external-identity fixture\n')
        manifest=legacy.load(self.root/'legacy_stage/evidence_manifest.json')
        manifest['entries'].append({'path':'vendor/tutorial_genus/lib/fixture.lib','external_relative_path':'lib/fixture.lib',
            'status':'external_dependency','required':True,'sha256':sha(library),'bytes':library.stat().st_size,'claim_ids':['SOFTWARE_FIXTURE_ONLY']})
        stage=self.root/'external_parent_stage';legacy.stage_payload(self.root/'legacy_source',manifest,stage)
        directory=self.root/'external_parent_delivery';payload=build_payload(stage,directory/'evidence_payload.zip',deadline_utc=time.time()+60)
        validation=legacy.audit_export(bundle=payload['path'],scope='payload',offline=True,technology_root=tech,out=self.root/'external_parent_check')
        self.assertTrue(validation['artifact_closure_valid'],validation)
        write_publication(directory,payload,work_ledger=self.root/'legacy_source/repair/closure_20261024_r1/ledger.jsonl',
            publication_ledger=self.root/'legacy_publication.jsonl',validation=validation,deadline_utc=time.time()+60)
        parent=self.root/'parents/external_fixture_R1.zip'
        with zipfile.ZipFile(parent,'x') as archive:
            for name in ('evidence_payload.zip','publication.json','publication_ledger.jsonl'):archive.write(directory/name,name)
        self.parent=parent
        self.parent_binding={'file_name':parent.name,'bytes':parent.stat().st_size,'sha256':sha(parent),
            'payload_sha256':payload['sha256'],'manifest_sha256':payload['manifest_sha256']}
        atomic_json(self.repair/'taskpack/config/task_contract.json',{'task_id':'SOFTWARE_FIXTURE_ONLY','parent':self.parent_binding})
        current=self.stage();first=self.audit(current,technology_root=tech)
        self.assertTrue(first['artifact_closure_valid'],first)
        library.write_bytes(b'Changed external technology bytes\n')
        rejected=self.audit(current,technology_root=tech,validated_payload=first)
        self.assertFalse(rejected['artifact_closure_valid']);self.assertTrue(rejected['contradictions'])

    def test_explicit_software_premise_cannot_qualify_real_model(self):
        from genus_random.model_validation import validate_model_qualification
        for flag in ({'software_fixture_only':True},{'actual_historical_technology_status':'unresolved'}):
            with self.subTest(flag=flag),self.assertRaisesRegex(ValueError,'software/unresolved'):
                validate_model_qualification(self.root,{'schema':'sha256_model_qualification_v3','status':'qualified_equivalent',**flag})

    def test_unique_parent_scope_replays_once_in_same_process(self):
        stage = self.stage()
        export._PARENTS.clear()
        with patch.object(legacy, '_audit_export_v1', wraps=legacy._audit_export_v1) as actual:
            self.assertTrue(self.audit(stage)['artifact_closure_valid'])
            self.assertTrue(self.audit(stage)['artifact_closure_valid'])
        self.assertEqual(actual.call_count, 1)

    def test_exchange_alone_moves_and_public_cli_consumes_it(self):
        result = self.publish(); self.assertFalse(result['readiness_eligible'])
        moved = self.root / 'moved'; moved.mkdir(); exchange = moved / Path(result['exchange']).name
        shutil.copy2(result['exchange'], exchange)
        checked = self.audit(exchange, scope='delivery', input_format='exchange')
        self.assertTrue(checked['artifact_closure_valid'], checked)
        self.assertEqual(checked['statuses']['transport_status'], 'committed')
        self.assertEqual(checked['statuses']['promotion_status'], 'not_supplied')
        self.assertEqual(checked['exit_code'], 2)
        out = moved / 'cli_result'
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), PYTHONUTF8='1')
        command = [sys.executable, '-m', 'genus_random', 'audit-export', '--bundle', str(exchange), '--input-format', 'exchange', '--scope', 'delivery', '--offline', '--out', str(out)]
        actual = subprocess.run(command, env=env, cwd=moved, capture_output=True, text=True, timeout=60)
        self.assertEqual(actual.returncode, 2, actual.stderr + actual.stdout)
        self.assertTrue(json.loads(actual.stdout)['artifact_closure_valid'])

    def test_missing_new_commit_and_tampered_exchange_do_not_promote(self):
        result = self.publish()
        checked = self.audit(Path(result['transport']), scope='delivery', input_format='transport')
        self.assertFalse(checked['artifact_closure_valid'])
        wrong = self.root / 'wrong_exchange.zip'
        with zipfile.ZipFile(result['exchange']) as src, zipfile.ZipFile(wrong, 'x') as dst:
            for name in src.namelist(): dst.writestr(name, b'wrong' if name == 'transport_commit.json' else src.read(name))
        self.assertFalse(self.audit(wrong, scope='delivery', input_format='exchange')['artifact_closure_valid'])

    def test_exchange_failure_retains_commit_but_old_pointer(self):
        actual = publisher._write_transport
        def fail(directory, members, name, deadline, clock):
            if name.endswith('_EXCHANGE.zip'): raise OSError('synthetic exchange failure')
            return actual(directory, members, name, deadline, clock)
        with patch.object(publisher, '_write_transport', side_effect=fail):
            with self.assertRaises(OSError): self.publish()
        self.assertEqual(self.pointer.read_bytes(), b'PREVIOUS_POINTER\n')
        failure = legacy.load(self.root / 'delivery/publication_failure.json')
        self.assertTrue(failure['transport_exists']); self.assertTrue(failure['commit_exists']); self.assertFalse(failure['exchange_exists'])
        self.assertEqual(ClosureBudget(self.repair).phases()['P5_publish']['status'], 'sealed_for_publication')

    def test_pointer_observation_failure_has_actual_verified_rollback(self):
        actual = publisher.atomic_json
        def fail(path, value):
            if Path(path).name == 'publisher_promotion_observation.json': raise OSError('synthetic readback failure')
            return actual(path, value)
        with patch.object(publisher, 'atomic_json', side_effect=fail):
            with self.assertRaises(OSError): self.publish()
        self.assertEqual(self.pointer.read_bytes(), b'PREVIOUS_POINTER\n')
        rollback = legacy.load(self.root / 'delivery/pointer_rollback_observation.json')
        self.assertTrue(rollback['attempted']); self.assertTrue(rollback['restored_observed'])

    def test_cli_legacy_execution_refuses_before_any_old_campaign(self):
        from genus_random.__main__ import main
        with patch('genus_random.campaign.Campaign', side_effect=AssertionError('legacy execution reached')):
            for name in ('run-all', 'clock-ladder', 'qualify', 'freeze'):
                with self.subTest(command=name), self.assertRaisesRegex(ValueError, 'disabled'):
                    main(['--root', str(self.root), name])

    def test_readiness_flags_are_really_forwarded_and_missing_owner_rejects(self):
        from genus_random.__main__ import main
        seen = {}
        def consumer(**kwargs): seen.update(kwargs); return {'exit_code': 2, 'readiness_admitted': False}
        with patch('genus_random.closure_export.audit_export', side_effect=consumer), contextlib.redirect_stdout(io.StringIO()):
            main(['audit-export', '--bundle', 'exchange.zip', '--input-format', 'exchange', '--scope', 'readiness', '--offline', '--required-claims', 'claims.json', '--owner-envelope', 'envelope.json', '--owner-phase', 'R0_freeze', '--out', 'new'])
        self.assertEqual(seen['scope'], 'readiness'); self.assertEqual(seen['input_format'], 'exchange')
        self.assertEqual(seen['owner_phase'], 'R0_freeze'); self.assertEqual(seen['required_claims'], Path('claims.json'))
        self.assertFalse(self.audit(self.stage(), scope='readiness')['artifact_closure_valid'])


if __name__ == '__main__': unittest.main()
