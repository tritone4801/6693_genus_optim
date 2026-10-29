"""Local namespace and provenance tests; no owner, transport or EDA."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PHYSICAL=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(PHYSICAL),str(PHYSICAL.parent)]
from control_runtime import config
from genus_random.native_admission import FIXED_OWNER_POLICIES
from prepare_inputs import historical_geometry_comparison
import freeze

class NamespaceTests(unittest.TestCase):
    def test_freeze_rejects_noncanonical_output_before_creating_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'unexpected'/'contract.json'
            with self.assertRaisesRegex(ValueError,'frozen contract must use'):
                freeze.freeze(None,None,None,output)
            self.assertFalse(output.parent.exists())
    def test_exact_physical_budget_and_current_main_registration(self):
        raw=config.envelope_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'f6bf1a0ab4ed6bd8d71a47c3f41848b06b487e42b4e82a095ba55d4612b6134b')
        self.assertNotIn(b'\r',raw)
        budget=json.loads(raw)
        self.assertEqual(budget['total_wall_cap_s'],21600)
        self.assertEqual(budget['phases'][1]['native_operations'][0],{'operation_class':'physical_sha_trial','max_attempts':3,'wall_cap_s':7200})
        self.assertEqual(FIXED_OWNER_POLICIES['SHA256_ASAP7_R9_2_EPOCH1_20261029'],
                         '7f29bbcf1888e6434b295adfb4b7e16b73706981d52f359194f3224e050f6f26')
    def test_main_runtime_cannot_shadow_owned_physical_runtime(self):
        script="import sys;sys.path.insert(0,sys.argv[1]);import genus_random;sys.path.insert(0,sys.argv[2]);from control_runtime import config"
        result=subprocess.run([sys.executable,'-B','-c',script,str(PHYSICAL.parent/'runtime/src'),str(PHYSICAL)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('separate process with its own versioned runtime',result.stderr)
    def test_prior_geometry_is_reference_only_and_never_changes_fresh_layout(self):
        current={'geometry':{'die_box':[0,0,10,10]},'pins':[{'name':'clk','x':0}]}
        original=copy.deepcopy(current)
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'layout.json';source.write_text(json.dumps({'geometry':{'die_box':[0,0,20,20]},'pins':[]}))
            result=historical_geometry_comparison(current,source)
        self.assertEqual(current,original)
        self.assertEqual(result['status'],'provenance_only')
        self.assertFalse(result['coordinates_inherited']);self.assertFalse(result['same_geometry']);self.assertFalse(result['same_pins'])

if __name__=='__main__':unittest.main()
