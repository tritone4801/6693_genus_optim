"""Source identity, composition and strict bundle boundaries for R9.2 RTL."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
_spec=importlib.util.spec_from_file_location('r9_2_test_generator',ROOT/'rtl_tools/generate.py')
gen=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(gen)


class R9_2TransformsTests(unittest.TestCase):
    def setUp(self):
        base=(ROOT/'work/test_tmp').resolve();base.mkdir(parents=True,exist_ok=True)
        assert base.is_relative_to(ROOT)
        self.temp=tempfile.TemporaryDirectory(prefix='r9_2_transform_',dir=base)
        self.addCleanup(self.temp.cleanup)
        self.directory=Path(self.temp.name)

    def make(self,name):
        spec=json.loads((ROOT/'config/r9_2_candidates'/f'{name}.json').read_text(encoding='utf-8'))
        out=self.directory/name
        manifest=gen.generate(ROOT/'golden',out,spec)
        self.assertEqual(gen.verify_manifest(out,ROOT/'golden'),manifest)
        return out,manifest

    def test_native_defaults_preserve_all_original_source_bytes(self):
        out,m=self.make('original')
        for filename in gen.SOURCE_HASHES:
            self.assertEqual((out/'sources'/filename).read_bytes(),(ROOT/'golden'/filename).read_bytes())
        self.assertEqual(m['changed_files'],[])
        self.assertEqual(m['spec']['transforms']['round_impl'],'native')
        self.assertEqual(m['spec']['transforms']['wrapper_impl'],'native')

    def test_incumbent_exactly_preserves_the_frozen_r9_1_rtl(self):
        out,_=self.make('combo_t1_w0_b1_d1')
        old=ROOT/'control/frozen/r9_1_epoch2/candidates/combo_t1_w0_b1_d1/sources'
        self.assertTrue(old.is_dir(),'Frozen incumbent source must remain available')
        for filename in gen.SOURCE_HASHES:
            self.assertEqual((out/'sources'/filename).read_bytes(),(old/filename).read_bytes())

    def test_exact_nine_candidate_domain_and_unchanged_w_state_for_new_mechanisms(self):
        names={p.stem for p in (ROOT/'config/r9_2_candidates').glob('*.json')}
        self.assertEqual(names,{'original','combo_t1_w0_b1_d1','round_csa_t1','round_csa_fused',
            'wrapper_flat','wrapper_banked','wrapper_onehot','round_fused_wrapper_banked',
            'round_fused_wrapper_onehot'})
        for name in sorted(names):
            with self.subTest(name=name):
                out,m=self.make(name)
                self.assertEqual(m['proof_scope'],'same_state')
                self.assertEqual({p.name for p in (out/'sources').iterdir()},set(gen.SOURCE_HASHES))
                if name!='combo_t1_w0_b1_d1':
                    self.assertEqual((out/'sources/sha256_w_mem.v').read_bytes(),(ROOT/'golden/sha256_w_mem.v').read_bytes())
                self.assertEqual(m['r9_2_transforms_sha256'],hashlib.sha256(gen.R9_2_TRANSFORMS_PATH.read_bytes()).hexdigest())

    def test_overlapping_round_reassociation_is_rejected(self):
        for impl in ('csa_t1','csa_fused'):
            with self.subTest(impl=impl),self.assertRaisesRegex(ValueError,'conflicts'):
                gen.normalize_spec({'candidate_id':'conflict','transforms':{'round_impl':impl,'t1_add':'balanced'}})

    def test_unknown_or_nonstrings_cannot_select_new_mechanisms(self):
        for key,value in [('round_impl','future'),('wrapper_impl','future'),('round_impl',True),('wrapper_impl',None)]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                gen.normalize_spec({'candidate_id':'invalid','transforms':{key:value}})

    def test_helper_identity_cannot_be_relabelled(self):
        out,m=self.make('round_csa_fused');m['r9_2_transforms_sha256']='0'*64
        (out/'manifest.json').write_text(json.dumps(m),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'transform implementation'):
            gen.verify_manifest(out,ROOT/'golden')

    def test_output_source_mutation_and_extra_files_are_rejected(self):
        for kind in ('mutation','extra'):
            with self.subTest(kind=kind):
                out,_=self.make('wrapper_'+('flat' if kind=='mutation' else 'banked'))
                if kind=='mutation':
                    p=out/'sources/sha256.v';p.write_bytes(p.read_bytes()+b'\n// changed\n')
                else:(out/'sources/extra.v').write_text('module extra; endmodule',encoding='utf-8')
                with self.assertRaises(ValueError):gen.verify_manifest(out,ROOT/'golden')

    def test_missing_round_anchor_is_not_silently_accepted(self):
        sources=gen.load_golden(ROOT/'golden')
        sources['sha256_core.v']=sources['sha256_core.v'].replace('t1 = h_reg + sum1 + ch + w_data + k_data;','t1 = h_reg;')
        opts=gen.normalize_spec({'candidate_id':'bad_anchor','transforms':{'round_impl':'csa_t1'}})['transforms']
        with self.assertRaisesRegex(ValueError,'source anchor'):
            gen.transform(sources,opts)


if __name__=='__main__':unittest.main()
