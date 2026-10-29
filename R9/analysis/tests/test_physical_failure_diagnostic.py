"""Use retained native failure bytes; never reclassify or launch a trial."""
import copy
import json
from pathlib import Path
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_results import Snapshot
from physical_snapshot import native_failure

ROOT=Path(__file__).resolve().parents[2]


class NativeFailureDiagnostic(unittest.TestCase):
    def setUp(self):
        self.receipt=json.loads((ROOT/'physical/results/trials/physical_01_baseline_pilot.json').read_bytes())
        self.snapshot=Snapshot(ROOT,None,0)

    def test_actual_import_failure_is_bound_and_does_not_become_postroute(self):
        result=native_failure(self.snapshot,self.receipt)
        self.assertEqual((result['stage'],result['diagnostic_code'],result['command']),('import','TCLCMD-981','write_sdc'))
        self.assertEqual(result['observed_stages'],['import'])
        self.assertEqual(result['native_exit_code'],1)
        self.assertFalse(result['final_proof_started']);self.assertFalse(result['qualification_changed'])
        self.assertTrue(all(r['binding_verified'] for r in self.snapshot.index.values()))
        self.assertFalse(self.receipt['qualified'])

    def test_changed_native_reference_cannot_supply_failure_prose(self):
        changed=copy.deepcopy(self.receipt)
        next(r for r in changed['admission']['native_evidence'] if r['path']=='innovus.stdout.log')['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'source differs'):native_failure(self.snapshot,changed)
        changed=copy.deepcopy(self.receipt);changed['terminal']=False
        self.assertIsNone(native_failure(self.snapshot,changed))


if __name__=='__main__':unittest.main()
