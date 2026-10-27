"""Legacy v2 compatibility: read evidence; never mint new native work.

Original execution tests are preserved under repair/assessments and in parent.
Current v3 producer coverage lives in test_science_validation/random_execution.
"""
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
from genus_random import reproduce_fixed as rf
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json,Ledger
from tests.fixture_paths import TASKPACK

class FixedReproductionLegacyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='r3_legacy_readonly_');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.owner=self.root/'owner';self.owner.mkdir()
        spec={'role':'fixed_validation','budget_group':'conditional_validation','allowance_s':100,
              'depends_on':[],'native_operations':{'complete_fixed_trial':{'max_launches':5,'child_cap_s':3000}}}
        env={'schema':'recovery_budget_envelope_v2','phase_specs':{'S4_fixed':spec},
             'initial_charge_owner':'S4_fixed','created_utc':1000,'initial_contract_read_measured_s':0,
             'reserves_s':{'S5_delivery_conservative_tail':120}}
        atomic_json(self.owner/'envelope.json',env);b=ClosureBudget(self.owner)
        Ledger(self.owner/'ledger.jsonl').append({'event':'phase_started','phase_id':'S4_fixed',
            'started_utc':1000,'original_deadline_utc':1100,'envelope_sha256':b.envelope_sha256,
            **{k:spec[k] for k in ('role','budget_group','allowance_s','native_operations')}})
        Ledger(self.owner/'ledger.jsonl').append({'event':'phase_finished','phase_id':'S4_fixed',
            'ended_utc':1010,'original_deadline_utc':1100,'status':'complete','measured_elapsed_s':10,
            'prestart_measured_charge_s':0,'conservative_tail_charge_s':0,'charged_s':10,'envelope_sha256':b.envelope_sha256})
    def test_closed_v2_is_readable_but_not_reopened_or_spent(self):
        before=(self.owner/'ledger.jsonl').read_bytes();b=ClosureBudget(self.owner)
        self.assertEqual(b.phases()['S4_fixed']['status'],'complete')
        for call in (lambda:b.start('S4_fixed'),lambda:b.admit_native('S4_fixed','complete_fixed_trial','new',3000,5)):
            with self.assertRaisesRegex(ValueError,'read-only'):call()
        self.assertEqual(before,(self.owner/'ledger.jsonl').read_bytes())
    def test_actual_old_public_entry_cannot_plan_or_execute(self):
        owner={'schema':'fixed_reproduction_owner_v2','budget_root':str(self.owner)}
        for plan_only in (True,False):
            with self.subTest(plan_only=plan_only),patch.object(rf,'_execute',side_effect=AssertionError('No worker/native')):
                with self.assertRaisesRegex(ValueError,'Legacy fixed selection is read-only'):
                    rf.reproduce_fixed({'schema':'fixed_reproduction_selection_v1'},{},owner,'S4_fixed',3000,self.root/'not_created',plan_only=plan_only)
        self.assertFalse((self.root/'not_created').exists())
    def test_captured_duplicate_HHH_boolean_rejected(self):
        root=Path(__file__).resolve().parents[1]
        f=json.loads((TASKPACK/'fixtures/fixed_sequence_repro.json').read_text())
        for n in (3,5):
            with self.assertRaisesRegex(ValueError,'Raw source-bound'):
                rf.fixed_sequence_action([f['fixture_receipt']]*n,branch='qualified_revised',repeatability_passed=True)

if __name__=='__main__':unittest.main()
