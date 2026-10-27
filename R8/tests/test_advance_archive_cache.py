"""Live extraction reuse retains exact artifact checks; no native fixtures."""
import json,shutil,time,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from genus_random import advance_export as export
from genus_random.advance_evidence import ref
from genus_random.ledger import atomic_json
from genus_random.packaging import build_payload
import test_advance_delivery as delivery_fixture

class ArchiveCache(unittest.TestCase):
    setUp=delivery_fixture.AdvanceDeliveryTests.setUp
    tearDown=delivery_fixture.AdvanceDeliveryTests.tearDown
    stage=delivery_fixture.AdvanceDeliveryTests.stage
    audit=delivery_fixture.AdvanceDeliveryTests.audit
    def archive(self):
        stage=self.stage();path=self.root/'current_payload.zip'
        build_payload(stage,path,deadline_utc=time.time()+60)
        first=self.audit(path);self.assertTrue(first['artifact_closure_valid'],first)
        return path,first
    def test_DEL04_exact_live_archive_reuses_extraction_but_rehashes_members(self):
        path,first=self.archive()
        with patch.object(export,'_extract',side_effect=AssertionError('Exact live archive must not be re-extracted')), \
                patch.object(export.EvidenceResolver,'bound',autospec=True,wraps=export.EvidenceResolver.bound) as unused:
            # A wrapped bound method needs its original behavior preserved.
            unused.side_effect=lambda obj,row: original_bound(obj,row)
            second=self.audit(path,validated_payload=first)
        self.assertTrue(second['artifact_closure_valid'],second)
        self.assertTrue(second['semantic_validation_reused']);self.assertEqual(second['_source_root'],first['_source_root'])
        manifest=export.load(Path(first['_source_root'])/'evidence_manifest.json')
        self.assertGreaterEqual(unused.call_count,len(manifest['entries']))
    def test_DEL04_cached_member_tamper_is_rejected_without_reextract(self):
        path,first=self.archive();(Path(first['_source_root'])/'repair/advance_20261025_r3/evidence.txt').write_bytes(b'changed')
        with patch.object(export,'_extract',side_effect=AssertionError('Must detect changed cached bytes')):
            result=self.audit(path,validated_payload=first)
        self.assertFalse(result['artifact_closure_valid']);self.assertEqual(result['exit_code'],3)
    def test_DEL04_cached_manifest_tamper_is_rejected(self):
        path,first=self.archive();p=Path(first['_source_root'])/'evidence_manifest.json'
        manifest=export.load(p);manifest['task_id']='changed';atomic_json(p,manifest)
        with patch.object(export,'_extract',side_effect=AssertionError('Must reject changed manifest')):
            result=self.audit(path,validated_payload=first)
        self.assertFalse(result['artifact_closure_valid']);self.assertIn('Live cached extraction manifest changed',result['contradictions'])
    def test_DEL04_changed_archive_never_uses_old_extraction(self):
        path,first=self.archive()
        with zipfile.ZipFile(path,'a') as archive:archive.writestr('not_declared.txt','changed actual archive')
        with patch.object(export,'_extract',wraps=export._extract) as actual:
            result=self.audit(path,validated_payload=first)
        self.assertGreaterEqual(actual.call_count,1);self.assertFalse(result['artifact_closure_valid'])
    def test_DEL04_lost_live_registry_cannot_be_recreated_from_saved_json(self):
        path,first=self.archive();saved=json.loads(json.dumps(export.public(first)))
        export._CACHE.clear();export._PARENTS.clear()
        with patch.object(export,'_extract',wraps=export._extract) as actual:
            result=self.audit(path,validated_payload=saved)
        self.assertGreaterEqual(actual.call_count,1);self.assertTrue(result['artifact_closure_valid'],result)
        self.assertFalse(result['semantic_validation_reused'])
    def test_DEL04_missing_cached_directory_requires_fresh_extraction(self):
        path,first=self.archive();Path(first['_source_root']).rename(self.root/'preserved_first_extraction')
        with patch.object(export,'_extract',wraps=export._extract) as actual:result=self.audit(path,validated_payload=first)
        self.assertGreaterEqual(actual.call_count,1);self.assertTrue(result['artifact_closure_valid'],result)
        self.assertNotEqual(result['_source_root'],first['_source_root'])
    def test_direct_parent_boundref_is_embedded_exactly_once(self):
        atomic_json(self.repair/'parent_reference.json',{'parent_archive':ref(self.parent,self.root)})
        stage=self.stage();manifest=export.load(stage/'evidence_manifest.json')
        rows=[r for r in manifest['entries'] if r['sha256']==self.parent_binding['sha256']]
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['kind'],'exact_parent_archive')
        self.assertEqual(rows[0]['path'],'parents/'+self.parent.name)
        self.assertTrue(self.audit(stage)['artifact_closure_valid'])
    def test_duplicate_parent_under_different_name_is_refused(self):
        duplicate=self.repair/'renamed_parent.dat';shutil.copy2(self.parent,duplicate)
        with self.assertRaisesRegex(ValueError,'under another path'):self.stage()

original_bound=export.EvidenceResolver.bound
