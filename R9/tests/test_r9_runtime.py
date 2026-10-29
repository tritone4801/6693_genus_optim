"""Synthetic local admission tests. These are never native receipts."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime/src'))
from genus_random.native_admission import source_bindings,bind_request,validate_request,AdmissionDenied
from genus_random.closure_budget import ClosureBudget,phase_specs


def request(phase='B',kind='r9_trial',cap=3000):
    ctx=json.loads((ROOT.parent/'R8/control/owner_r8/deploy_context.json').read_bytes())
    raw=(ROOT/'config/r9_budget.json').read_text()
    envelope=json.loads(raw);eh=hashlib.sha256(raw.encode()).hexdigest()
    spec=next(p for p in envelope['phases'] if p['phase_id']==phase)
    ctx.update(source_bindings())
    ctx.update(owner_protocol_id=envelope['protocol_id'],owner_envelope_sha256=eh,
       owner_budget_policy_source_utf8=raw,owner_budget_policy_sha256=eh,
       owner_phase_id=phase,owner_phase_start=900.,owner_checked_utc=1000.,
       owner_deadline_utc=10000.,owner_role=spec['role'],owner_status='active',operation_class=kind)
    ctx['prediction']={'bytes':10**9,'inodes':2000,'basis':'synthetic local test fixture'}
    ctx['retained_growth']={'bytes':10**9,'inodes':2000,'basis':'synthetic local test fixture'}
    for key in ('bootstrap_manifest','parent_claim','child_admission'):ctx.pop(key,None)
    op='r9_test_trial'
    if phase=='B':
        claim=dict(reproduction_id='r9_test',plan_sha256='a'*64,owner_phase_id=phase,
            owner_phase_start=900.,owner_envelope_sha256=eh,worker_identity={'pid':123,'birth':'12345','boot_id':'fixture'},
            status='claimed',operation_class='fixed_sha_trial')
        ctx['parent_claim']=claim
        ctx['child_admission']=dict(operation_id=op,parent_plan_sha256=claim['plan_sha256'],
            parent_reproduction_id=claim['reproduction_id'],worker_identity=claim['worker_identity'],
            kind=kind,status='admitted',stage_cap_s=cap,effective_deadline_utc=5000.)
    value={'operation_id':op,'timeout_seconds':cap,'deadline_utc':4000.,
           'input_text_files':{'job.json':json.dumps({'kind':'trial'})},
           'environment':{'TMPDIR':ctx['tmp_root']},'argv':['test-only-never-execute']}
    return bind_request(value,ctx,kind)


class RuntimeTests(unittest.TestCase):
    def test_new_policy_keeps_exact_caps(self):
        e=json.loads((ROOT/'config/r9_budget.json').read_bytes());phase_specs(e)
        self.assertEqual(e['total_wall_cap_s'],28800)
        self.assertEqual(sum(g['wall_cap_s'] for g in e['groups']),28800)
        self.assertEqual([phase_specs(e)[p]['native_operations'][0]['max_attempts'] for p in ('B','E','C')],[5,18,4])
    def test_complete_trial_explicit_class(self):
        validate_request(request(),now=1000.)
    def test_complete_trial_cannot_borrow_old_owner(self):
        r=request();c=r['resource_admission']['context'];c['owner_protocol_id']='SHA256_ASAP7_THREE_METHOD_PILOT_R8'
        with self.assertRaises(AdmissionDenied):validate_request(bind_request(r,c,'r9_trial'),now=1000.)
    def test_complete_trial_cap_enforced(self):
        with self.assertRaises(AdmissionDenied):validate_request(request(cap=3001),now=1000.)
    def test_complete_trial_cannot_mask_synthesis(self):
        r=request();r['input_text_files']['job.json']='{"kind":"synthesis"}'
        r=bind_request(r,r['resource_admission']['context'],'r9_trial')
        with self.assertRaises(AdmissionDenied):validate_request(r,now=1000.)
    def test_qualification_cap(self):
        validate_request(request('Q_proof','r9_proof_fixture',900),now=1000.)
        with self.assertRaises(AdmissionDenied):validate_request(request('Q_proof','r9_proof_fixture',901),now=1000.)
    def test_registration_does_not_ignore_changed_producer(self):
        r=request();c=r['resource_admission']['context'];c['supervisor_sha256']='b'*64
        with self.assertRaises(AdmissionDenied):validate_request(bind_request(r,c,'r9_trial'),now=1000.)
    def test_expired_context_rejected(self):
        with self.assertRaises(AdmissionDenied):validate_request(request(),now=10000.)
    def test_phase_never_reopens(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'envelope.json').write_bytes((ROOT/'config/r9_budget.json').read_bytes())
            b=ClosureBudget(p);b.start('Q_resources');b.finish('Q_resources','complete')
            with self.assertRaises(ValueError):b.start('Q_resources')


if __name__=='__main__':unittest.main()
