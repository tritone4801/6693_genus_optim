"""Offline inherited-budget replay; does not open a keeper or native process."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from native.identity import file_ref
from native.adapter import producer_manifest
from protocol.completion import GateError, check_owner
from protocol.recovery_lineage import validate_recovery_lineage


class RecoveryLineageTests(unittest.TestCase):
    def setUp(self):
        self.contract=json.loads((ROOT/'control/frozen/r9_1_epoch1/contract.json').read_text())
        self.contract.update(epoch_id='r9_1_epoch2',owner_id='R9_1_epoch2',frozen_at=1793216500,
            recovery_lineage=json.loads((ROOT/'control/recovery_epoch2/recovery_lineage.json').read_text()))
        self.contract['content']['producer_sha256']=producer_manifest()['sha256']
        self.lineage=self.contract['recovery_lineage']
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-lineage-',dir=ROOT/'work')
        self.addCleanup(self.temp.cleanup)

    def validate(self):return validate_recovery_lineage(self.contract,ROOT)

    def derivative(self,key,value,jsonl=False):
        path=Path(self.temp.name)/(key+('.jsonl' if jsonl else '.json'))
        path.write_text(''.join(json.dumps(r)+'\n' for r in value) if jsonl else json.dumps(value))
        ref=file_ref(path);ref['path']=path.relative_to(ROOT).as_posix()
        self.lineage[key]=ref

    def test_real_original_failed_epoch_replays_without_reclassification(self):
        result=self.validate()
        self.assertEqual(result['prior_qualification_attempts'],2)
        self.assertEqual(result['old_epoch_status'],'blocked_qualification')
        self.assertFalse(result['old_evidence_reclassified'])
        self.assertAlmostEqual(result['prior_qualification_trial_wall_sum_s'],117.88476014137268)
        self.assertEqual(result['owner_deadline'],1793244461.6265488)
        self.assertEqual(len(result['original_process_identities']),2)
        self.assertEqual(len(result['original_stage_process_identities']),2)

    def test_no_recovery_preserves_ordinary_contract_interface(self):
        del self.contract['recovery_lineage']
        self.assertIsNone(self.validate())

    def test_extended_owner_clock_rejected(self):
        self.lineage['owner_deadline']+=1
        with self.assertRaises(GateError):self.validate()

    def test_extended_qualification_clock_rejected(self):
        self.lineage['qualification_deadline']+=1
        with self.assertRaises(GateError):self.validate()

    def test_new_process_cannot_reset_inherited_start(self):
        self.lineage['original_started_at']+=500
        with self.assertRaises(GateError):self.validate()

    def test_changed_boot_or_monotonic_anchor_rejected(self):
        for key,value in [('boot_id','new-boot'),('original_started_monotonic',1)]:
            with self.subTest(key=key):
                prior=self.lineage[key];self.lineage[key]=value
                with self.assertRaises(GateError):self.validate()
                self.lineage[key]=prior

    def test_extra_Q_cap_above_explicit_two_replacements_rejected(self):
        for key in ('replacement_qualification_attempt_cap','total_qualification_attempt_cap'):
            prior=self.lineage[key];self.lineage[key]+=1
            with self.assertRaises(GateError):self.validate()
            self.lineage[key]=prior

    def test_without_explicit_authorization_rejected(self):
        auth=json.loads((ROOT/self.lineage['authorization']['path']).read_bytes())
        auth['authorized']=False;self.derivative('authorization',auth)
        with self.assertRaises(GateError):self.validate()

    def test_increased_PPA_caps_in_authorization_rejected(self):
        auth=json.loads((ROOT/self.lineage['authorization']['path']).read_bytes())
        auth['full_trial_caps']['screen_and_refine']=19;self.derivative('authorization',auth)
        with self.assertRaises(GateError):self.validate()

    def test_deleted_original_Q_attempt_rejected(self):
        rows=[json.loads(x) for x in (ROOT/self.lineage['original_receipts']['path']).read_text().splitlines()]
        self.derivative('original_receipts',rows[:1],jsonl=True)
        with self.assertRaises(GateError):self.validate()

    def test_original_failed_receipt_cannot_be_reclassified(self):
        rows=[json.loads(x) for x in (ROOT/self.lineage['original_receipts']['path']).read_text().splitlines()]
        rows[-1]['execution_status']='completed';rows[-1]['proof']['normal_completion']=True
        self.derivative('original_receipts',rows,jsonl=True)
        with self.assertRaises(GateError):self.validate()

    def test_same_producer_or_changed_technology_rejected(self):
        old=json.loads((ROOT/self.lineage['original_contract']['path']).read_text())
        for field in ('producer_sha256','technology_sha256'):
            prior=self.contract['content'][field]
            self.contract['content'][field]=old['content'][field] if field=='producer_sha256' else 'f'*64
            with self.assertRaises(GateError):self.validate()
            self.contract['content'][field]=prior

    def test_changed_fixture_or_golden_rejected(self):
        self.contract['qualification_fixtures']['negative_control']['candidate_sources_sha256']='f'*64
        with self.assertRaises(GateError):self.validate()

    def test_new_owner_cost_includes_old_and_repair_wall_once(self):
        recovery=self.validate()
        owner={k:self.contract[k] for k in ('campaign_id','epoch_id','owner_id')}
        start=recovery['original_started_at'];end=1793218000
        owner.update(started_at=start,ended_at=end,deadline=recovery['owner_deadline'],status='closed',
            cost_final=True,complete_wall_s=end-start,phase_windows={'qualification':{
                'started_at':1793216600,'ended_at':1793217900,'deadline':recovery['qualification_deadline']}})
        a,b,_,_=check_owner(self.contract,owner,recovery)
        self.assertEqual(b-a,owner['complete_wall_s'])
        with self.assertRaises(GateError):check_owner(self.contract,owner)
        owner['phase_windows']['qualification']['deadline']+=1
        with self.assertRaises(GateError):check_owner(self.contract,owner,recovery)


if __name__=='__main__':unittest.main()
