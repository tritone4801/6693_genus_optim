"""A relocated report must use its copy and retain exact source bindings."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_results import Snapshot,path_in


class RelocatedLookupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'project/R9'
        self.root.mkdir(parents=True)
        self.snapshot=Snapshot(self.root,None,0)
        self.contract_path=self.root/'control/frozen/r9_1_epoch2/contract.json'
        self.contract_path.parent.mkdir(parents=True)
        self.contract_path.write_text(json.dumps({'golden_manifest':{
            'provenance_directory':'/mnt/d/original/R9/golden'}}),encoding='utf-8')
        self.snapshot.contract=self.snapshot.read(self.contract_path,'frozen_contract')
        ref=dict(self.snapshot.index[self.snapshot.relative(self.contract_path)])
        self.binding={'contract':ref}

    def source(self):
        path=self.root/'physical/final_disposition.json'
        path.parent.mkdir(parents=True)
        raw=b'{"terminal":true}\n';path.write_bytes(raw)
        return path,{'path':'/mnt/d/original/R9/physical/final_disposition.json',
                     'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

    def test_owner_bound_alias_resolves_wsl_and_windows_paths_to_copy(self):
        self.snapshot.configure_lookup_aliases(self.binding,self.contract_path)
        path,ref=self.source()
        for original in (ref['path'],'D:\\original\\R9\\physical\\final_disposition.json'):
            ref=dict(ref,path=original)
            value,actual=self.snapshot.bound_input(ref,'physical_disposition')
            self.assertEqual(actual,path)
            self.assertTrue(value['terminal'])
            entry=self.snapshot.index[self.snapshot.relative(path)]
            self.assertEqual(entry['relocated_from'],original)
            self.assertTrue(entry['binding_verified'])
            self.assertTrue(entry['lookup_only_receipt_unchanged'])
        self.assertEqual(self.snapshot.warnings,[])

    def test_changed_copy_fails_original_byte_binding(self):
        self.snapshot.configure_lookup_aliases(self.binding,self.contract_path)
        path,ref=self.source();path.write_bytes(b'{"terminal":false}\n')
        self.assertEqual(self.snapshot.bound_input(ref,'physical_disposition'),(None,None))
        self.assertIn('reference bytes differ',self.snapshot.warnings[-1])

    def test_external_prefix_collision_and_traversal_are_rejected(self):
        for value in ('/mnt/d/other/R9/physical/result.json',
                      '/mnt/d/original/R9_extra/result.json',
                      '/mnt/d/original/R9/../outside.json','../outside.json'):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'escapes project'):
                path_in(self.root,value,aliases=['/mnt/d/original/R9'])

    def test_unbound_contract_cannot_declare_lookup_alias(self):
        self.binding['contract']['sha256']='0'*64
        self.snapshot.configure_lookup_aliases(self.binding,self.contract_path)
        self.assertEqual(self.snapshot.lookup_aliases,[])
        _,ref=self.source()
        self.assertEqual(self.snapshot.bound_input(ref,'physical_disposition'),(None,None))
        self.assertIn('escapes project',self.snapshot.warnings[-1])


if __name__=='__main__':unittest.main()
