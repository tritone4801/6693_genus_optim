"""Denied P2 observation replay is usable evidence and never execution authority."""
import copy,hashlib,json,tempfile,time,unittest
from pathlib import Path
from genus_random import native_admission as a,resource_gate as g
from genus_random.advance_export import _resource
import resource_v3_support as f

class Observation(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.observation_',dir=f.ROOT/'tests');self.folder=Path(self.temp.name)
        self.root,self.ctx=f.setup(self.folder,phase='P2_resources',exists=False)
        self.ctx['owner_envelope_sha256']=self.ctx['owner_budget_policy_sha256']
        self.ctx['operation_class']='workspace_bootstrap'
        self.ctx['bootstrap_manifest']={'parent':str(self.folder),'parent_identity':self.ctx['workspace_authority']['parent_identity'],
            'basename':self.root.name,'directories':['operations','tmp']}
        self.ctx['prediction']={'bytes':None,'inodes':None,'basis':'Actual transient peak has not been established'}
    def tearDown(self):self.temp.cleanup()
    def request(self,context=None):
        return a.bind_request({'operation_id':'p2_readonly_001','argv':[],'input_text_files':{},'observation_only':True,
            'environment':{'TMPDIR':self.ctx['tmp_root']},'timeout_seconds':120,'deadline_utc':time.time()+120},
            context or self.ctx,'workspace_bootstrap')
    def save(self,name,value):
        p=self.folder/name;p.write_text(json.dumps(value));return {'path':p.relative_to(f.ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    def assessment(self,request,facts=None):
        ctx=request['resource_admission']['context'];expected=a.validate_observation_request(request)
        decision=g.evaluate(ctx['policy'],facts or f.facts(ctx),ctx,expected_context=expected)
        bound=self.save('assessment.json',{'schema':'sha256_resource_assessment_v3','decision':self.save('decision.json',decision),
            'expected_context':self.save('expected.json',expected),'request':self.save('request.json',request),
            'policy':self.save('policy.json',ctx['policy'])})
        return bound,decision
    def test_unknown_peak_denied_actual_consumer_recomputes(self):
        req=self.request();ref,decision=self.assessment(req)
        self.assertIn('incremental_peak_prediction_unknown',decision['reason_codes'])
        self.assertEqual(_resource(f.ROOT,ref)['status'],'blocked')
        with self.assertRaisesRegex(a.AdmissionDenied,'cannot authorize execution'):a.validate_request(req)
    def test_missing_initial_identity_remains_unknown_and_blocked(self):
        ctx=copy.deepcopy(self.ctx)
        for key in ('uid','boot_id','mount_identity','mount_namespace','quota_domain'):ctx[key]=None
        ctx['shared_lock']={}
        req=self.request(ctx);ref,decision=self.assessment(req,{'observation_complete':False,'errors':['Initial read failed']})
        self.assertFalse(decision['admitted']);self.assertEqual(_resource(f.ROOT,ref)['status'],'blocked')
        self.assertIsNone(a.validate_observation_request(req)['uid'])
    def test_forged_owner_even_rebound_request_refused(self):
        for field,value in [('owner_envelope_sha256','0'*64),('owner_role','model_qualification'),('owner_phase_id','P3_model')]:
            with self.subTest(field=field):
                ctx=copy.deepcopy(self.ctx);ctx[field]=value
                with self.assertRaises(a.AdmissionDenied):a.validate_observation_request(self.request(ctx))
    def test_mutated_request_and_source_refused(self):
        req=self.request();req['deadline_utc']+=1
        with self.assertRaises(a.AdmissionDenied):a.validate_observation_request(req)
        ctx=copy.deepcopy(self.ctx);ctx['sampler_sha256']='0'*64
        with self.assertRaises(a.AdmissionDenied):a.validate_observation_request(self.request(ctx))
    def test_command_or_mutation_cannot_hide_as_observation(self):
        for field,value in [('argv',['genus']),('input_text_files',{'x':'y'}),('deployment',{}),('workspace_manifest',{})]:
            with self.subTest(field=field):
                req=self.request();req[field]=value;req=a.bind_request(req,self.ctx,'workspace_bootstrap')
                with self.assertRaises(a.AdmissionDenied):a.validate_observation_request(req)
    def test_positive_observation_label_cannot_authorize_resource_ready(self):
        ctx=copy.deepcopy(self.ctx);ctx['prediction']={'bytes':8*1024**2,'inodes':100,'basis':'fixture measured bound'}
        ref,decision=self.assessment(self.request(ctx))
        self.assertTrue(decision['admitted'])
        with self.assertRaises(ValueError):_resource(f.ROOT,ref)
