"""Read-only retained-proof integration; no EDA or evidence mutation."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from genus_random import preservation_hold as h
from genus_random import contracts as c

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT/h.RESOLUTION).exists(),'Actual timely supplemental proof unavailable')
class SupplementalProofTests(unittest.TestCase):
    def test_exact_artifact_overlay_retains_original_failure_and_all_costs(self):
        raw=json.loads((ROOT/'results/trials/asap7_qualify_calibration_0_001.json').read_text());saved=deepcopy(raw)
        receipt=h.validate_resolution(ROOT);effective=h.effective_trial(ROOT,raw)
        self.assertEqual('mismatch',raw['preservation_status'])
        self.assertFalse(raw['eligible'])
        self.assertEqual('pass',effective['preservation_status'])
        self.assertEqual(saved,raw)
        self.assertEqual(receipt['effective_complete_elapsed_seconds'],effective['elapsed_seconds'])
        self.assertGreater(effective['elapsed_seconds'],raw['elapsed_seconds']+receipt['successful_proof_seconds'])
        self.assertTrue(effective['proof_supplement']['calibration_reuse'])

    def test_same_name_foreign_artifact_or_unparsed_pass_cannot_release_hold(self):
        load=c._load
        for change in ('artifact','qualified'):
            with self.subTest(change=change):
                def modified(value,*args,**kwargs):
                    result=load(value,*args,**kwargs)
                    if isinstance(result,dict) and result.get('schema')=='sha256_state_mapping_diagnostic_reparse_v1':
                        result=deepcopy(result)
                        if change=='artifact':result['preservation']['binding']['netlist']['sha256']='0'*64
                        else:result['committed_before_deadline']=False
                    return result
                with patch.object(c,'_load',side_effect=modified),self.assertRaises((ValueError,OSError)):
                    h.validate_resolution(ROOT)


if __name__=='__main__':unittest.main()
