"""Small software-only quarantine boundary fixtures; no native launch."""
from pathlib import Path
import tempfile
import unittest

from genus_random.ledger import atomic_json, digest
from genus_random.preservation_hold import HOLD, assert_no_preservation_hold, effective_trial
from genus_random.engine import assert_native_allowed
from genus_random.qualification import _blocker, QualificationError

PROJECT=Path(__file__).resolve().parents[1]


class PreservationHoldTests(unittest.TestCase):
    def setUp(self):
        directory=PROJECT/'runs/software_validation/hold_fixtures';directory.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=directory);self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        hold={'schema':'sha256_preservation_hold_v1','protocol':'GENUS_ASAP7_SHA256_RANDOM_V1',
              'active':True,'promotion_allowed':False,'run_id':'original_failed','evidence':{}}
        hold['hold_hash']=digest(hold);atomic_json(self.root/HOLD,hold)

    def test_engine_and_qualification_stop_before_other_oracles(self):
        with self.assertRaisesRegex(ValueError,'Preservation promotion hold'):assert_native_allowed(self.root)
        with self.assertRaises(QualificationError):_blocker(self.root)

    def test_claimed_supplement_cannot_clear_or_overwrite_original(self):
        original={'run_id':'original_failed','preservation_status':'mismatch','eligible':False}
        before=dict(original);hold_bytes=(self.root/HOLD).read_bytes()
        atomic_json(self.root/'runs/admission/preservation_resolution.json',{'qualified':True,'status':'passed'})
        with self.assertRaises(ValueError):effective_trial(self.root,original,{'preservation_supplements':{'original_failed':{'qualified':True}}})
        with self.assertRaises(ValueError):assert_no_preservation_hold(self.root)
        self.assertEqual(before,original)
        self.assertEqual(hold_bytes,(self.root/HOLD).read_bytes())


if __name__=='__main__':unittest.main()
