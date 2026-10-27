"""R2 real filesystem/consumer boundaries; all science data are synthetic."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random import closure_export as legacy
from genus_random import recovery_export as export
from genus_random import recovery_publication as publication
from genus_random.packaging import build_payload,write_publication
from genus_random.ledger import atomic_json,Ledger
from genus_random.closure_budget import ClosureBudget


class RecoveryPublicationTests(unittest.TestCase):
    def setUp(self):
        parent=ROOT/'repair/storage_mapping_20261024_r2/tests';parent.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='.publication_fixture_',dir=parent)
        self.root=Path(self.temp.name);self.serial=0
        self.repair=self.root/'repair/storage_mapping_20261024_r2';self.repair.mkdir(parents=True)
        self.pointer=self.root/'current.json';self.pointer.write_bytes(b'UNCHANGED_PREVIOUS_POINTER\n')
        self.parent,self.parent_binding=self.make_parent()
        self.make_recovery()

    def tearDown(self):self.temp.cleanup()

    @staticmethod
    def ledger(phase,start,allowance,elapsed,reserve=0):
        return ''.join(json.dumps(row)+'\n' for row in [
            {'event':'phase_started','phase_id':phase,'started_utc':start,'original_deadline_utc':start+allowance,'allowance_s':allowance},
            {'event':'phase_finished','phase_id':phase,'ended_utc':start+elapsed,'original_deadline_utc':start+allowance,
             'status':'complete','measured_elapsed_s':elapsed,'conservative_tail_charge_s':reserve,'charged_s':elapsed+reserve}])

    def make_parent(self):
        source=self.root/'legacy_source';repair=source/'repair/closure_20261024_r1';repair.mkdir(parents=True)
        (source/'runs').mkdir();(source/'runs/ledger.jsonl').write_text(self.ledger('finalize_47',10,60,1))
        (source/'native').mkdir();(source/'native/native_complete.txt').write_text('SOFTWARE_FIXTURE_ONLY\n')
        (source/'history/source/src').mkdir(parents=True);(source/'history/source/src/old.py').write_text('unchanged historical source\n')
        (source/'src/genus_random').mkdir(parents=True);(source/'src/genus_random/old_verifier.py').write_text('SOFTWARE_FIXTURE_ONLY historical verifier bytes\n')
        (repair/'ledger.jsonl').write_text(self.ledger('C3',100,1000,1))
        atomic_json(repair/'envelope.json',{'phase_allocations_s':{'C3':1000,'C4':3600},'repair_cap_s':4600,
            'conditional_campaign_cap_s':0,'total_cap_s':4600})
        entries=[{'path':p.relative_to(source).as_posix(),'sha256':legacy.sha(p),'bytes':p.stat().st_size,
            'required':True,'status':'present_verified','claim_ids':['SOFTWARE_FIXTURE_ONLY']} for p in source.rglob('*') if p.is_file()]
        manifest={'schema':'closure_evidence_manifest_v1','parent':{'protocol':'SOFTWARE_FIXTURE_ONLY'},
            'repair_root':'repair/closure_20261024_r1','entries':entries,'native_checks':[],
            'required_scientific_phases':[],'original_path_prefixes':['/absent/original_parent'],
            'historical_source_path_map':{'src/old.py':'history/source/src/old.py'},'runtime_path_map':{}}
        stage=self.root/'legacy_stage';legacy.stage_payload(source,manifest,stage)
        delivery=self.root/'legacy_delivery';payload=build_payload(stage,delivery/'evidence_payload.zip',deadline_utc=time.time()+60)
        checked=legacy.audit_export(bundle=payload['path'],scope='payload',offline=True,out=self.root/'legacy_check')
        pub=self.root/'legacy_publication.jsonl';pub.write_text(self.ledger('C4',time.time()-2,3600,1,60))
        write_publication(delivery,payload,work_ledger=repair/'ledger.jsonl',publication_ledger=pub,
            validation=checked,deadline_utc=time.time()+60)
        parents=self.root/'parents';parents.mkdir();outer=parents/'fixture_R1.zip'
        with zipfile.ZipFile(outer,'x') as archive:
            for name in ('evidence_payload.zip','publication.json','publication_ledger.jsonl'):archive.write(delivery/name,name)
        return outer,{'archive_name':outer.name,'archive_bytes':outer.stat().st_size,'archive_sha256':legacy.sha(outer),
            'payload_sha256':payload['sha256'],'manifest_sha256':payload['manifest_sha256']}

    def make_recovery(self):
        policy=legacy.load(ROOT/'repair/storage_mapping_20261024_r2/taskpack/config/budget_policy.json')
        envelope=deepcopy(policy);start=time.time()-30
        envelope.update(created_utc=start,initial_charge_owner='S0_inventory',initial_contract_read_measured_s=5,
            task_goal_observed_start_utc=start-5,search_enabled=False)
        taskpack=self.repair/'taskpack/config';taskpack.mkdir(parents=True)
        atomic_json(taskpack/'budget_policy.json',policy)
        atomic_json(taskpack/'task_contract.json',{'task_id':'SOFTWARE_FIXTURE_ONLY','parent':self.parent_binding})
        atomic_json(self.repair/'envelope.json',envelope)
        checksum=legacy.sha(self.repair/'envelope.json');spec=envelope['phase_specs']['S0_inventory']
        Ledger(self.repair/'ledger.jsonl').append(dict(event='phase_started',phase_id='S0_inventory',started_utc=start,
            original_deadline_utc=start+895,prestart_measured_charge_s=5,**{k:spec[k] for k in ('allowance_s','role','budget_group','native_operations')}))
        clock=[start+1];budget=ClosureBudget(self.repair,clock=lambda:clock[0]);budget.finish('S0_inventory','fixture_inventory')
        for pid in ('S1_storage','S2_software','S3_mapping'):
            clock[0]+=1;budget.start(pid);clock[0]+=1;budget.finish(pid,'fixture_terminal')
        for key,path,value in [
            ('storage','storage/storage_recovery.json',{'storage_status':'insufficient_eligible_reclaim','resource_gate_status':'blocked','reclaimed_bytes':0,'reclaimed_inodes':0}),
            ('software','assessments/software_admission.json',{'software_admission_status':'passed','software_fixture_only':True}),
            ('technology','qualification/technology_qualification.json',{'status':'unresolved','software_fixture_only':True}),
            ('fixed','fixed/fixed_validation.json',{'status':'skipped','reason':'Fixture resource/model gate blocked','baseline_admission':'not_admitted'})]:
            atomic_json(self.repair/path,value)
        clock[0]+=1;budget.skip('S4_fixed','Fixture resource/model gate blocked',{'storage':'storage/storage_recovery.json'})
        ClosureBudget(self.repair).start('S5_delivery')

    def prepare(self,embed=True):
        self.serial+=1;stage=self.root/('stage'+str(self.serial))
        export.prepare_recovery_export(self.root,stage,repair_root=self.repair,parent_bundle=self.parent,embed_parent=embed)
        return stage

    def audit(self,bundle,scope='payload',**kwargs):
        self.serial+=1
        with patch('subprocess.Popen',side_effect=AssertionError('Offline export must not launch any subprocess')):
            return legacy.audit_export(bundle=bundle,scope=scope,offline=True,out=self.root/('audit'+str(self.serial)),**kwargs)

    def publish(self,**kwargs):
        return publication.publish_recovery(self.root,repair_root=self.repair,parent_bundle=self.parent,
            technology_root=None,output_dir=self.root/'new_delivery',current_pointer=self.pointer,**kwargs)

    def test_v2_shared_budget_accepts_prestart_once_and_rejects_omission(self):
        value=export.budget_report(self.repair/'envelope.json',self.repair/'ledger.jsonl',required=['S0_inventory','S4_fixed'])
        self.assertEqual(value['prestart_measured_charge_s'],5)
        rows=Ledger(self.repair/'ledger.jsonl').events()
        next(row for row in rows if row.get('event')=='phase_finished' and row['phase_id']=='S0_inventory')['charged_s']-=5
        path=self.repair/'bad_ledger.jsonl';path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        with self.assertRaises(ValueError):export.budget_report(self.repair/'envelope.json',path)

    def test_parent_is_embedded_exactly_once_without_expanded_history(self):
        stage=self.prepare();manifest=legacy.load(stage/legacy.MANIFEST)
        entries=[r for r in manifest['entries'] if r.get('kind')=='exact_parent_archive']
        self.assertEqual(len(entries),1);self.assertEqual(legacy.sha(stage/entries[0]['path']),self.parent_binding['archive_sha256'])
        self.assertFalse((stage/'native/native_complete.txt').exists())
        checked=self.audit(stage)
        self.assertTrue(checked['artifact_closure_valid'],checked)
        self.assertEqual(checked['statuses']['resource_gate_status'],'blocked')
        self.assertEqual(checked['statuses']['fixed_point_review_status'],'skipped')
        self.assertEqual(checked['exit_code'],2)

    def test_legacy_outer_and_historical_verifier_are_read_without_current_hash_relabel(self):
        directory=self.root/'historic_delivery';directory.mkdir();legacy._extract(self.parent,directory)
        sidecar=legacy.load(directory/'publication.json')
        digest=legacy.sha(self.root/'legacy_source/src/genus_random/old_verifier.py')
        sidecar['validation']['verification_implementation']={'old_verifier.py':digest}
        atomic_json(directory/'publication.json',sidecar)
        checked=self.audit(directory,scope='delivery')
        self.assertTrue(checked['artifact_closure_valid'],checked)
        self.assertTrue(checked['historical_verification_source_bound_in_payload'])
        outer=self.audit(self.parent,scope='delivery')
        self.assertTrue(outer['artifact_closure_valid'],outer)
        sidecar['validation']['verification_implementation']['old_verifier.py']='0'*64
        atomic_json(directory/'publication.json',sidecar)
        self.assertEqual(self.audit(directory,scope='delivery')['exit_code'],3)

    def test_delta_missing_and_wrong_parent_never_fall_back_to_old_location(self):
        stage=self.prepare(embed=False);self.assertTrue(self.parent.is_file())
        self.assertFalse(self.audit(stage)['artifact_closure_valid'])
        wrong=self.root/'wrong_parent.zip';wrong.write_bytes(b'wrong parent')
        self.assertEqual(self.audit(stage,parent_bundle=wrong)['exit_code'],3)
        checked=self.audit(stage,parent_bundle=self.parent)
        self.assertTrue(checked['artifact_closure_valid'],checked)

    def test_same_process_cache_is_not_recovered_from_saved_json_in_another_context(self):
        stage=self.prepare();first=self.audit(stage)
        export._CACHE.clear()
        second=self.audit(stage,validated_payload=json.loads(json.dumps({k:v for k,v in first.items() if not k.startswith('_parent')})))
        self.assertTrue(second['full_parent_semantic_audit']);self.assertFalse(second.get('semantic_validation_reused',False))

    def test_actual_fsync_atomic_replace_and_relocated_zip_commit_consumer(self):
        old_parent=legacy.sha(self.parent);result=self.publish();directory=Path(result['transport']).parent
        self.assertEqual(result['status'],'published');self.assertEqual(legacy.sha(self.parent),old_parent)
        moved=self.root/'relocated';moved.mkdir()
        for name in (Path(result['transport']).name,'transport_commit.json','publisher_promotion_observation.json'):
            shutil.copy2(directory/name,moved/name)
        self.parent.unlink();shutil.rmtree(self.root/'legacy_source')
        checked=self.audit(moved/Path(result['transport']).name,scope='delivery',transport_commit=moved/'transport_commit.json',
            promotion_observation=moved/'publisher_promotion_observation.json')
        self.assertTrue(checked['artifact_closure_valid'],checked)
        self.assertEqual(checked['delivery_status'],'published');self.assertEqual(checked['exit_code'],2)
        self.assertEqual(checked['budget']['prestart_measured_charge_s'],5)
        observation=legacy.load(moved/'publisher_promotion_observation.json')
        self.assertIn('No power-loss/reboot test',observation['durability_boundary'])

    def test_missing_or_wrong_commit_and_modified_zip_cannot_be_published(self):
        result=self.publish();transport=Path(result['transport']);commit=Path(result['transport_commit'])
        self.assertEqual(self.audit(transport,scope='delivery')['delivery_status'],'publication_failed')
        changed=legacy.load(commit);changed['final_audit']['sha256']='0'*64
        wrong=self.root/'wrong_commit.json';atomic_json(wrong,changed)
        self.assertEqual(self.audit(transport,scope='delivery',transport_commit=wrong)['exit_code'],3)
        with transport.open('ab') as stream:stream.write(b'changed bytes')
        self.assertEqual(self.audit(transport,scope='delivery',transport_commit=commit)['exit_code'],3)

    def test_failure_after_zip_creation_retains_candidate_and_old_pointer(self):
        original=publication._write_transport
        def fail(*args,**kwargs):original(*args,**kwargs);raise OSError('fixture after final ZIP close')
        with patch.object(publication,'_write_transport',side_effect=fail):
            with self.assertRaises(OSError):self.publish()
        self.assertEqual(self.pointer.read_bytes(),b'UNCHANGED_PREVIOUS_POINTER\n')
        self.assertFalse((self.root/'new_delivery/transport_commit.json').exists())
        self.assertEqual(ClosureBudget(self.repair).phases()['S5_delivery']['status'],'sealed_for_publication')
        with self.assertRaises(ValueError):self.publish()

    def test_failure_before_commit_preserves_old_pointer(self):
        original=publication.atomic_json
        def fail(path,value):
            if Path(path).name=='transport_commit.json':raise OSError('fixture commit write failure')
            return original(path,value)
        with patch.object(publication,'atomic_json',side_effect=fail):
            with self.assertRaises(OSError):self.publish()
        self.assertEqual(self.pointer.read_bytes(),b'UNCHANGED_PREVIOUS_POINTER\n')
        self.assertFalse((self.root/'new_delivery/transport_commit.json').exists())

    def test_failure_after_commit_before_pointer_is_not_published(self):
        with patch.object(publication,'_promote',side_effect=OSError('fixture pointer unavailable')):
            with self.assertRaises(OSError):self.publish()
        self.assertTrue((self.root/'new_delivery/transport_commit.json').exists())
        self.assertEqual(self.pointer.read_bytes(),b'UNCHANGED_PREVIOUS_POINTER\n')
        self.assertFalse((self.root/'new_delivery/publisher_promotion_observation.json').exists())

    def test_failure_observing_pointer_rolls_back_previous_pointer_bytes(self):
        original=publication.atomic_json
        def fail(path,value):
            if Path(path).name=='publisher_promotion_observation.json':raise OSError('fixture observation write failure')
            return original(path,value)
        with patch.object(publication,'atomic_json',side_effect=fail):
            with self.assertRaises(OSError):self.publish()
        self.assertEqual(self.pointer.read_bytes(),b'UNCHANGED_PREVIOUS_POINTER\n')

    def test_tail_expiry_after_zip_cannot_write_commit_or_promote(self):
        now=[time.time()];original=publication._write_transport
        def expire(directory,members,name,deadline,clock):
            result=original(directory,members,name,deadline,clock);now[0]=deadline+1;return result
        with patch.object(publication,'_write_transport',side_effect=expire):
            with self.assertRaises(ValueError):self.publish(clock=lambda:now[0])
        self.assertEqual(self.pointer.read_bytes(),b'UNCHANGED_PREVIOUS_POINTER\n')
        self.assertFalse((self.root/'new_delivery/transport_commit.json').exists())

    def test_controller_capacity_denial_precedes_staging_and_leaves_owner_open(self):
        with patch.object(publication.shutil,'disk_usage',return_value=type('Capacity',(),{'free':0})()):
            with self.assertRaises(ValueError):self.publish()
        self.assertFalse((self.root/'new_delivery').exists())
        self.assertEqual(self.pointer.read_bytes(),b'UNCHANGED_PREVIOUS_POINTER\n')
        self.assertEqual(ClosureBudget(self.repair).phases()['S5_delivery']['status'],'active')


if __name__=='__main__':unittest.main()
