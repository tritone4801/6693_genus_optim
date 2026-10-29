"""Offline identity/real archived-parser regression; these launch no EDA."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from native import adapter,identity
from native.scientific import metrics,preservation_merge

class NativeIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.copy=Path(self.temp.name)/'source'
        shutil.copytree(ROOT/'golden',self.copy)

    def test_directory_location_does_not_change_identity(self):
        a=identity.source_manifest(ROOT/'golden'); b=identity.source_manifest(self.copy)
        self.assertEqual(a['sha256'],b['sha256'])
        self.assertNotEqual(a['provenance_directory'],b['provenance_directory'])

    def test_source_changed_after_manifest_is_rejected(self):
        frozen=identity.source_manifest(self.copy)
        with (self.copy/'sha256.v').open('ab') as stream:stream.write(b'// changed\n')
        with self.assertRaises(ValueError):identity.verify_manifest(frozen,self.copy)

    def test_pinned_golden_rejects_candidate_substitution(self):
        pinned=adapter.load(ROOT/'config/source_provenance.json')['golden_source_order']
        path=self.copy/'sha256_w_mem.v'
        path.write_bytes(path.read_bytes().replace(b'w_mem[0]',b'w_mem[1]',1))
        with self.assertRaises(ValueError):identity.source_manifest(self.copy,pinned=pinned)

    def test_precheck_cache_invalidated_by_actual_producer_or_input(self):
        golden=identity.source_manifest(ROOT/'golden'); content={k:'a'*64 for k in identity.CONTENT_KEYS}
        key=identity.precheck_key(golden,golden,content)
        self.assertNotEqual(key,identity.precheck_key(golden,{'sha256':'b'*64},content))
        for name in ('producer_sha256','proof_policy_sha256','toolchain_sha256'):
            changed=dict(content);changed[name]='c'*64
            self.assertNotEqual(key,identity.precheck_key(golden,golden,changed))

    def test_nonfinite_or_bool_deadline_rejected(self):
        for value in (True,float('nan'),float('inf')):
            with self.assertRaises(ValueError):identity.finite(value,'deadline')

class PayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prep=adapter.load(adapter.R8/'control/trial_preparation/preparation.json')
        cls.selected=adapter.load(ROOT.parent/'baseline/R7/model_candidate/input_binding_r7/selected_inputs.json')
        cls.recipe=adapter.load(ROOT/'config/recipes.json')['recipes'][0]

    def request(self):
        manifest=identity.source_manifest(ROOT/'golden')
        content={k:'a'*64 for k in identity.CONTENT_KEYS}
        content['producer_sha256']=adapter.producer_manifest()['sha256']
        content['technology_sha256']=adapter.technology_manifest(self.selected,self.prep)['sha256']
        return dict(preparation=copy.deepcopy(self.prep),selected=copy.deepcopy(self.selected),run_id='r9_offline_test',
            recipe=self.recipe,golden_dir=ROOT/'golden',candidate_dir=ROOT/'golden',
            remote_root='/workdir/test/R9',execution_deadline=2000000000,
            binding={'owner_id':'offline_owner','epoch_id':'offline_epoch','campaign_id':'offline_campaign',
                     'phase':'baseline','role':'baseline','content':content,
                     'candidate':{'variant_id':'original','recipe_id':'MMM','recipe_sha256':self.recipe['recipe_sha256'],
                                  'sources_sha256':manifest['sha256']}})

    def test_separate_roles_and_candidate_only_synthesis(self):
        op,files,env,job=adapter.build_payload(**self.request())
        self.assertEqual(op,'r9_offline_test_trial')
        self.assertTrue(all('/candidate/' in p for p in job['candidate_sources']))
        self.assertTrue(all('/golden/' in p for p in job['golden_sources']))
        self.assertEqual(env['SHA_SOURCES'].split(),job['candidate_sources'])
        self.assertNotEqual(job['golden_sources'],job['candidate_sources'])
        self.assertEqual(files['golden/sha256.v'],files['candidate/sha256.v'])

    def test_changed_technology_same_model_rejected(self):
        request=self.request();request['selected']['inputs'][0]['sha256']='b'*64
        with self.assertRaisesRegex(ValueError,'Technology content changed'):
            adapter.build_payload(**request)

    def test_changed_producer_rejected(self):
        request=self.request();request['binding']['content']['producer_sha256']='b'*64
        with self.assertRaisesRegex(ValueError,'Producer changed'):
            adapter.build_payload(**request)

    def test_changed_candidate_after_frozen_binding_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'candidate';shutil.copytree(ROOT/'golden',path)
            request=self.request();request['candidate_dir']=path
            with (path/'sha256.v').open('ab') as stream:stream.write(b'\n// drift\n')
            with self.assertRaisesRegex(ValueError,'Candidate/recipe identity'):
                adapter.build_payload(**request)

    def test_qualification_cannot_be_unlabelled_trial(self):
        request=self.request();request['kind']='qualification'
        with self.assertRaises(ValueError):adapter.build_payload(**request)

class ArchivedRawParserRegression(unittest.TestCase):
    """Historical native artifacts test parser compatibility, never fresh PPA."""
    @classmethod
    def setUpClass(cls):
        cls.syn=adapter.R8/'runs/remote/r8_bo_s11_confirmation_syn'
        cls.lec=adapter.R8/'runs/remote/r8_bo_s11_confirmation_lec'
        facts=adapter.load(cls.syn/'technology_facts.json')
        cls.tables={'liberty':{(r['library'],r['cell']):{k:v for k,v in r.items() if k not in ('library','cell')} for r in facts['liberty_areas']},
                    'lef':{r['cell']:{k:v for k,v in r.items() if k!='cell'} for r in facts['lef_areas']}}
        cls.binding=adapter.load(cls.lec/'proof/binding.json')
        prefix=cls.binding['dofile']['path'].split('/operations/')[0]+'/operations'
        cls.mappings={prefix:str(adapter.R8/'runs/remote')}
        cls.external={r['path']:r['sha256'] for r in cls.binding['libraries']}
        cls.execution={'argv':cls.binding['argv'],'execution_status':'completed','exit_code':0,
                       'remaining_owned':[],'committed_before_deadline':True}

    def test_explicit_source_tables_recompute_archived_leaf_area(self):
        result=metrics.parse_native_run(self.syn/'native',library_paths=['remote'],lef_paths=['remote'],source_tables=self.tables)
        archived=adapter.load(self.syn/'worker_result.json')['measurement']
        for key in ('mapped_standard_cell_area','leaf_area_comparison','worst_setup_slack_s','setup_violations'):
            self.assertEqual(result[key],archived[key])
        self.assertEqual(result['mapped_standard_cell_area'],1304.2539)
        self.assertFalse(result['identity_verified'])

    def test_explicit_external_library_refs_replay_archived_full_proof(self):
        result=preservation_merge.parse_receipt(self.lec/'stdout.log',self.binding,self.execution,
            path_mappings=self.mappings,verified_external=self.external)
        self.assertTrue(result['qualified'],result['diagnostics'])
        self.assertEqual(result['public_output_bits'],33)

    def test_stale_netlist_is_rejected(self):
        binding=copy.deepcopy(self.binding);binding['netlist']['sha256']='a'*64
        result=preservation_merge.parse_receipt(self.lec/'stdout.log',binding,self.execution,
            path_mappings=self.mappings,verified_external=self.external)
        self.assertFalse(result['qualified'])
        self.assertTrue(any('bytes changed' in s for s in result['diagnostics']))

    def test_external_refs_cannot_hide_changed_golden(self):
        binding=copy.deepcopy(self.binding);golden=binding['golden_sources'][0]
        external=dict(self.external);external[golden['path']]=golden['sha256']
        result=preservation_merge.parse_receipt(self.lec/'stdout.log',binding,self.execution,
            path_mappings=self.mappings,verified_external=external)
        self.assertFalse(result['qualified'])
        self.assertIn('Only decoded library',result['diagnostics'][0])

if __name__=='__main__':unittest.main()
