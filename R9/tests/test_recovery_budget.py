"""Synthetic time and admission checks; never runs a keeper or EDA process."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'runtime/src'),str(ROOT)]
import r9_owner
from genus_random.closure_budget import ClosureBudget,validate_budget_records,phase_specs
from genus_random.native_admission import bind_request,validate_request,AdmissionDenied
from tests.test_r9_runtime import request


class RecoveryBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.envelope=json.loads((ROOT/'config/r9_budget_epoch2.json').read_bytes())
        self.clock=self.envelope['recovery_clock']
        self.utc=self.clock['original_started_at']+900
        self.mono=self.clock['original_started_monotonic']+900
        self.domain={'platform':'linux','boot_id':self.clock['boot_id'],'clock':'time.monotonic'}
        (self.root/'envelope.json').write_text(json.dumps(self.envelope))
        self.b=ClosureBudget(self.root,clock=lambda:self.utc,monotonic_clock=lambda:self.mono,domain=self.domain)

    def advance(self,seconds):self.utc+=seconds;self.mono+=seconds
    def resource_done(self):
        start=self.b.start('Q_resources');self.advance(10);self.b.finish('Q_resources','complete');return start
    def terminal(self,op):
        self.b.record('Q_proof',{'event':'native_terminal','operation_id':op,'terminal':True,
            'native_executed':True,'native_elapsed_s':1,'cpu_user_plus_system_s':1})

    def test_real_new_process_has_old_budget_anchors(self):
        process={'pid':99999,'birth':'456','boot_id':self.domain['boot_id']}
        identity=r9_owner.make_keeper_identity(self.b,self.utc,self.mono,process)
        self.assertEqual(identity['started_utc'],self.clock['original_started_at'])
        self.assertEqual(identity['started_monotonic'],self.clock['original_started_monotonic'])
        self.assertEqual(identity['deadline_utc'],self.clock['owner_deadline'])
        self.assertEqual(identity['deadline_monotonic'],self.clock['owner_deadline_monotonic'])
        self.assertEqual(identity['process_started_utc'],self.utc)
        self.assertEqual(identity['pid'],99999)

    def test_first_phase_charges_prior_attempts_and_wait_once(self):
        row=self.resource_done()
        self.assertAlmostEqual(row['prestart_measured_charge_s'],900)
        self.assertEqual(row['original_deadline_utc'],self.clock['qualification_deadline'])
        self.assertAlmostEqual(self.b.phases()['Q_resources']['charged_s'],910)
        self.advance(5);row=self.b.start('Q_proof')
        self.assertAlmostEqual(row['prestart_measured_charge_s'],5)
        self.assertEqual(row['original_deadline_monotonic'],self.clock['qualification_deadline_monotonic'])
        self.assertAlmostEqual(self.b.remaining('Q_proof'),2685)

    def test_only_two_new_q_and_old_two_retained(self):
        self.resource_done();self.b.start('Q_proof')
        for n in range(2):
            op='synthetic_q_'+str(n)
            self.b.admit_native('Q_proof','r9_proof_fixture',op,900)
            self.advance(1);self.terminal(op)
        with self.assertRaisesRegex(ValueError,'allowance exhausted'):
            self.b.admit_native('Q_proof','r9_proof_fixture','synthetic_q_2',900)
        self.assertEqual(self.clock['prior_qualification_attempts'],2)
        self.assertEqual(self.clock['total_qualification_attempt_cap'],4)
        validate_budget_records(self.envelope,self.b.events(),envelope_sha256=self.b.envelope_sha256)

    def test_no_expired_q_start_or_other_boot(self):
        self.advance(2700)
        with self.assertRaises(ValueError):self.b.start('Q_resources')
        with self.assertRaises(ValueError):
            r9_owner.make_keeper_identity(self.b,self.utc,self.mono,{'boot_id':self.clock['boot_id']})
        self.utc-=1;self.mono-=1
        with self.assertRaises(ValueError):
            r9_owner.make_keeper_identity(self.b,self.utc,self.mono,{'boot_id':'new-boot'})

    def test_never_reopens_phase(self):
        self.resource_done()
        with self.assertRaises(ValueError):self.b.start('Q_resources')

    def test_all_phase_deadlines_bounded_by_original_owner(self):
        self.resource_done();self.b.start('Q_proof');self.advance(1);self.b.finish('Q_proof','complete')
        for pid in ('B','E','C'):
            row=self.b.start(pid)
            self.assertLessEqual(row['original_deadline_utc'],self.clock['owner_deadline'])
            self.assertLessEqual(row['original_deadline_monotonic'],self.clock['owner_deadline_monotonic'])
            self.advance(min(row['allowance_s']-10,100));self.b.finish(pid,'complete')
        self.assertEqual([self.b.spec(p)['native_operations'][0]['max_attempts'] for p in ('B','E','C')],[5,18,4])

    def test_tampered_deadline_cannot_replay(self):
        self.resource_done();rows=self.b.events();rows[0]['original_deadline_utc']+=1
        with self.assertRaisesRegex(ValueError,'phase interval'):
            validate_budget_records(self.envelope,rows,envelope_sha256=self.b.envelope_sha256)

    def test_late_phase_is_truncated_at_owner_deadline(self):
        from genus_random.closure_budget import phase_deadlines
        utc=self.clock['owner_deadline']-100;mono=self.clock['owner_deadline_monotonic']-100
        self.assertEqual(phase_deadlines(self.envelope,'C',utc,mono,0),
            (self.clock['owner_deadline'],self.clock['owner_deadline_monotonic']))

    def test_policy_rejects_extra_q_or_full_trial(self):
        for pid in ('Q_proof','B','E','C'):
            bad=copy.deepcopy(self.envelope)
            next(p for p in bad['phases'] if p['phase_id']==pid)['native_operations'][0]['max_attempts']+=1
            with self.assertRaises(ValueError):phase_specs(bad)

    def test_native_request_enforces_inherited_q_utc(self):
        r=request('Q_proof','r9_proof_fixture',900);ctx=r['resource_admission']['context']
        raw=(ROOT/'config/r9_budget_epoch2.json').read_text();sha=hashlib.sha256(raw.encode()).hexdigest()
        ctx.update(owner_protocol_id=self.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
            owner_budget_policy_sha256=sha,owner_envelope_sha256=sha,owner_phase_start=self.utc-10,
            owner_checked_utc=self.utc,owner_deadline_utc=self.clock['qualification_deadline'])
        r['deadline_utc']=self.utc+900
        validate_request(bind_request(r,ctx,'r9_proof_fixture'),now=self.utc)
        ctx['owner_deadline_utc']+=1
        with self.assertRaises(AdmissionDenied):validate_request(bind_request(r,ctx,'r9_proof_fixture'),now=self.utc)


if __name__=='__main__':unittest.main()
