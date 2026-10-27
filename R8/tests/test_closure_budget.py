"""Historical v1/v2 compatibility stays read-only; v3 execution is tested separately."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from genus_random.closure_budget import ClosureBudget, validate_budget_records
from genus_random.ledger import Ledger, atomic_json

class LegacyBudgetReaders(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def test_v1_records_read_without_reopening(self):
        envelope={'schema':'closure_envelope_v1','phase_allocations_s':{'C4':100},'total_cap_s':100}
        atomic_json(self.root/'envelope.json',envelope)
        Ledger(self.root/'ledger.jsonl').append_many([
            {'event':'phase_started','phase_id':'C4','started_utc':0,'original_deadline_utc':100,'allowance_s':100},
            {'event':'phase_finished','phase_id':'C4','ended_utc':20,'status':'published','measured_elapsed_s':20,'conservative_tail_charge_s':60,'charged_s':80}])
        budget=ClosureBudget(self.root)
        self.assertEqual(budget.phases()['C4']['charged_s'],80)
        before=(self.root/'ledger.jsonl').read_bytes()
        for action in (lambda:budget.start('C4'),lambda:budget.finish('C4','done'),
                       lambda:budget.record('C4',{'event':'native_terminal'}),
                       lambda:budget.admit_mutation('C4','workspace_bootstrap','x')):
            with self.assertRaisesRegex(ValueError,'read-only'):action()
        self.assertEqual(before,(self.root/'ledger.jsonl').read_bytes())
    def v2(self):
        spec={'role':'evidence','budget_group':'maintenance','allowance_s':900,'native_operations':{},'depends_on':[]}
        envelope={'schema':'recovery_budget_envelope_v2','phase_specs':{'S0_inventory':spec},
                  'group_caps_s':{'maintenance':900},'total_cap_s':900,
                  'reserves_s':{'S5_delivery_conservative_tail':120,'S3_mapping_cleanup':60}}
        atomic_json(self.root/'envelope.json',envelope)
        sha=hashlib.sha256((self.root/'envelope.json').read_bytes()).hexdigest()
        events=[
            dict(event='phase_started',phase_id='S0_inventory',started_utc=1000,
                 original_deadline_utc=1900,envelope_sha256=sha,prestart_measured_charge_s=0,**spec),
            dict(event='phase_finished',phase_id='S0_inventory',ended_utc=1002,
                 original_deadline_utc=1900,status='complete',measured_elapsed_s=2,
                 prestart_measured_charge_s=0,conservative_tail_charge_s=0,charged_s=2,envelope_sha256=sha)]
        Ledger(self.root/'ledger.jsonl').append_many(events)
        return envelope,sha,events
    def test_v2_records_still_validate_without_execution(self):
        envelope,sha,events=self.v2()
        self.assertEqual(validate_budget_records(envelope,events,envelope_sha256=sha,require_terminal=True)['S0_inventory']['charged_s'],2)
        budget=ClosureBudget(self.root)
        self.assertEqual(budget.phases()['S0_inventory']['status'],'complete')
        for action in (lambda:budget.start('S0_inventory'),lambda:budget.active('S0_inventory'),
                       lambda:budget.admit_native('S0_inventory','tiny','id',30,1)):
            with self.assertRaisesRegex(ValueError,'read-only'):action()
    def test_v2_tampered_identity_and_charge_rejected(self):
        envelope,sha,events=self.v2()
        bad=json.loads(json.dumps(events));bad[0]['envelope_sha256']='a'*64
        with self.assertRaises(ValueError):validate_budget_records(envelope,bad,envelope_sha256=sha)
        bad=json.loads(json.dumps(events));bad[-1]['charged_s']=1
        with self.assertRaises(ValueError):validate_budget_records(envelope,bad,envelope_sha256=sha)
    def test_unknown_schema_is_not_a_legacy_fallback(self):
        with self.assertRaises(ValueError):validate_budget_records({'schema':'unrecognized','phase_allocations_s':{'C4':100}},[])

if __name__=='__main__':unittest.main(verbosity=2)
