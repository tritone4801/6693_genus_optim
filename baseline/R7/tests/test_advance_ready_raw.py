"""Ready integration using unmocked archived metrics/LEC/functional parsers.

Physical/resource prerequisites are explicit synthetic-format premises only;
the actual historical RC model remains unresolved. No SSH or EDA is invoked.
"""
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import sys
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'tests'))
from tests.ready_delivery_fixture import build_ready_fixture,add_readiness_claims,start_readiness_owner
from genus_random import advance_publication as publication
from genus_random import closure_export


class ReadyRawDeliveryTests(unittest.TestCase):
    def test_full_ready_publication_reparses_all_science_and_portable_exchange(self):
        parent=os.environ.get('SHA256_R1_FIXTURE_ROOT')
        if not parent:raise RuntimeError('Explicit exact parent fixture root required; no old-directory fallback')
        fixture=build_ready_fixture(parent)
        try:
            base_path,base=add_readiness_claims(fixture)
            with patch('subprocess.Popen',side_effect=AssertionError('Ready software fixture cannot launch SSH/EDA/subprocess')):
                result=publication.publish_advance(fixture.root,repair_root=fixture.repair,parent_bundle=fixture.parent,
                    technology_root=None,output_dir=fixture.root/'ready_delivery',current_pointer=fixture.pointer,
                    status_paths=fixture.status_paths,science_context=fixture.science_context,readiness_claims=base_path)
            self.assertEqual(result['status'],'published')
            self.assertTrue(result['readiness_eligible'])
            self.assertEqual(result['statuses']['baseline_admission'],'passed')
            self.assertEqual(result['statuses']['fixed_validation_status'],'complete')
            self.assertEqual(result['statuses']['overall_status'],'fixed_validation_complete')
            self.assertTrue(Path(result['exchange']).is_file())
            # The report must not silently turn the conditional RC premise into
            # an observation about the actual unresolved historical model.
            provenance=closure_export.load(fixture.repair/'FIXTURE_PROVENANCE.json')
            self.assertTrue(provenance['software_fixture_only'])
            self.assertEqual(provenance['actual_historical_technology_status'],'unresolved')
            from genus_random.advance_handoff import _readiness_subprocess
            budget,claims=start_readiness_owner(fixture,result,base_path,base)
            try:
                ready=_readiness_subprocess(bundle=result['exchange'],required_claims=claims,owner_envelope=budget.envelope_path,
                    owner_phase='R0_freeze',technology_root=fixture.ancestor/'vendor/tutorial_genus',out=budget.root/'audit')
                self.assertTrue(ready['readiness_admitted']);self.assertFalse(ready['unrelated_historical_random_semantics_replayed'])
            finally:
                if budget.phases().get('R0_freeze',{}).get('status')=='active':budget.finish('R0_freeze','fixture_complete')
            from genus_random.closure_export import audit_export
            variants={
                'omitted_dependency':lambda c:c['dependencies'].pop(),
                'wrong_model':lambda c:c['model'].update(sha256='0'*64),
                'missing_transitive_dependency':lambda c:c['dependencies'][0].update(path='missing/raw_model.json'),
            }
            for name,mutation in variants.items():
                with self.subTest(case=name):
                    owner,claims=start_readiness_owner(fixture,result,base_path,base,name=name,mutation=mutation)
                    try:
                        rejected=audit_export(bundle=result['exchange'],input_format='exchange',scope='readiness',offline=True,
                            out=owner.root/'audit',required_claims=claims,owner_envelope=owner.envelope_path,owner_phase='R0_freeze',
                            technology_root=fixture.ancestor/'vendor/tutorial_genus')
                        self.assertFalse(rejected.get('readiness_admitted',False));self.assertFalse(rejected['artifact_closure_valid'])
                    finally:owner.finish('R0_freeze','fixture_blocked')
        except Exception:
            audit=fixture.root/'ready_delivery/work/full_payload_audit/audit.json'
            if audit.is_file():
                value=json.loads(audit.read_text())
                print('ACTUAL_READY_AUDIT_FAILURE',json.dumps({k:value.get(k) for k in ('missing','contradictions','validation_status')},ensure_ascii=False))
                destination=ROOT/'repair/advance_20261025_r3/tests'/('ready_failure_'+str(os.getpid())+'.json')
                shutil.copy2(audit,destination)
            # Keep the real new-process gate/owned-runner failure if it occurs,
            # before TemporaryDirectory removes this isolated fixture.
            for directory in fixture.root.glob('R0*/audit'):
                destination=ROOT/'repair/advance_20261025_r3/tests'/('ready_child_failure_'+str(os.getpid()))
                if directory.is_dir():shutil.copytree(directory,destination,dirs_exist_ok=True)
            raise
        finally:fixture.tearDown()


if __name__=='__main__':unittest.main()
