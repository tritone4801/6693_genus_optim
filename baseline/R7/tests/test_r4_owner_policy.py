"""Explicit R4 owner-policy binding only; local facts, no SSH/native execution."""
import copy,hashlib,json,tempfile,time,unittest
from pathlib import Path
from genus_random import native_admission as a,resource_gate as g
import resource_v3_support as f

R4='SHA256_ASAP7_CONTINUE_20261025_R4'
EXPECTED='dad5385d74fc28d66e3a3666d7067bc029c5add3f0ae2f83f0156d42b2d789cc'

class R4OwnerPolicy(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.r4_owner_',dir=f.ROOT/'tests');self.folder=Path(self.temp.name)
        old,self.ctx=f.setup(self.folder,phase='P2_resources',exists=False)
        self.root=self.folder/R4;old_path=str(old);new_path=str(self.root)
        self.ctx.update(canonical_root=new_path,tmp_root=new_path+'/tmp',
            managed_roots=[new_path if p==old_path else p for p in self.ctx['managed_roots']],
            operation_class='workspace_bootstrap')
        self.ctx['workspace_authority']['canonical_root']=new_path
        self.ctx['bootstrap_manifest']={'parent':str(self.folder),'parent_identity':self.ctx['workspace_authority']['parent_identity'],
            'basename':R4,'directories':['operations','tmp']}
        raw=(f.ROOT/'repair/continue_20261025_r4/envelope.json').read_bytes().decode('utf-8')
        self.assertEqual(hashlib.sha256(raw.encode()).hexdigest(),EXPECTED)
        self.ctx.update(owner_protocol_id=R4,owner_budget_policy_source_utf8=raw,
            owner_budget_policy_sha256=EXPECTED,owner_envelope_sha256=EXPECTED)
    def tearDown(self):self.temp.cleanup()
    def request(self,context=None,observation=False):
        req={'operation_id':'r4_fixture_001','argv':[],'input_text_files':{},
            'environment':{'TMPDIR':self.ctx['tmp_root']},'timeout_seconds':120,'deadline_utc':time.time()+120}
        if observation:req['observation_only']=True
        return a.bind_request(req,context or self.ctx,'workspace_bootstrap')
    def test_exact_R4_budget_is_accepted_with_all_existing_resource_rules(self):
        req=self.request();expected=a.validate_request(req)
        result=g.evaluate(self.ctx['policy'],f.facts(self.ctx),req['resource_admission']['context'],expected_context=expected)
        self.assertTrue(result['admitted'],result)
        self.assertEqual(expected['owner_protocol_id'],R4)
        self.assertEqual(expected['owner_budget_policy_sha256'],EXPECTED)
        self.assertFalse(self.root.exists())
    def test_unknown_protocol_refused_and_unknown_peak_still_denied(self):
        ctx=copy.deepcopy(self.ctx);value=json.loads(ctx['owner_budget_policy_source_utf8'])
        value['protocol_id']='UNAUTHORIZED_FUTURE_PROTOCOL';raw=json.dumps(value);digest=hashlib.sha256(raw.encode()).hexdigest()
        ctx.update(owner_protocol_id=value['protocol_id'],owner_budget_policy_source_utf8=raw,
            owner_budget_policy_sha256=digest,owner_envelope_sha256=digest)
        for observation in (False,True):
            with self.subTest(observation=observation),self.assertRaises(a.AdmissionDenied):
                (a.validate_observation_request if observation else a.validate_request)(self.request(ctx,observation))
        ctx=copy.deepcopy(self.ctx);ctx['prediction']={'bytes':None,'inodes':None,'basis':'No transient peak measurement'}
        req=self.request(ctx,True);expected=a.validate_observation_request(req)
        decision=g.evaluate(ctx['policy'],f.facts(ctx),req['resource_admission']['context'],expected_context=expected)
        self.assertFalse(decision['admitted']);self.assertIn('incremental_peak_prediction_unknown',decision['reason_codes'])
        with self.assertRaises(a.AdmissionDenied):a.validate_request(self.request(ctx))
    def test_wrong_R4_SHA_refused_for_observation_and_execution(self):
        ctx=copy.deepcopy(self.ctx);ctx.update(owner_budget_policy_sha256='0'*64,owner_envelope_sha256='0'*64)
        for observation in (False,True):
            with self.subTest(observation=observation),self.assertRaises(a.AdmissionDenied):
                (a.validate_observation_request if observation else a.validate_request)(self.request(ctx,observation))
