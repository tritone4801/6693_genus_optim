"""Orchestration policy fixtures only; every native boundary is explicitly fake."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import sys
import types
import unittest
from unittest.mock import patch

from genus_random import qualification as q
from genus_random.ledger import atomic_json

PROJECT=Path(__file__).resolve().parents[1]


class FakeEngine:
    def __init__(self,root,fail=None):
        self.root=root;self.fail=fail;self.calls=[];self.loads=[];self.mappings={}
        self.sources=[root/'rtl.v'];self.sources[0].write_text('software boundary fixture\n')
        self.libraries=[root/'library.lib'];self.lefs=[root/'technology.lef']
        self.libraries[0].write_text('software fixture');self.lefs[0].write_text('software fixture')
    def deploy_text(self,path):self.calls.append(('deploy',str(path)));return str(path)
    def evaluate(self,run_id,configuration,phase,period_s,output_load_F,**kwargs):
        self.calls.append(('evaluate',run_id,kwargs['top'],period_s,kwargs))
        self.loads.append(output_load_F)
        directory=self.root/'native'/run_id;directory.mkdir(parents=True,exist_ok=True)
        for filename in ('effective_settings.tsv','dont_use_readbacks.tsv'):(directory/filename).write_text('explicit fake native boundary\n')
        assessment={'ppa_feasible':True,'electrical_feasible':True,'timing_feasible':True}
        if kwargs['top']=='sha256' and period_s<1.25e-9:assessment.update(ppa_feasible=False,timing_feasible=False)
        if self.fail==kwargs['top']:assessment.update(ppa_feasible=False,electrical_feasible=False)
        if self.fail=='block_after_comb' and kwargs['top']==q.COMB_TOP:
            atomic_json(self.root/'runs/admission/blocker.json',{'active':True,'stage':'M1','reason':'native_precision_unqualified'})
        area=100.2 if self.fail=='spread' and 'reference_2' in run_id else 100
        return {'run_id':run_id,'configuration':configuration,'assessment':assessment,
            'measurement':{'top':kwargs['top'],'mapped_standard_cell_area':area,'worst_setup_slack_s':1e-11,
                'native_evidence':{'directory':str(directory)},'artifacts':{'netlist':{'path':str(directory/'final.v')}}},
            'preservation':{'role':kwargs['role']},'proof_execution':{},'synthesis_s':10,'proof_s':5,
            'elapsed_seconds':18,'software_fixture':True}


class QualificationTests(unittest.TestCase):
    def setUp(self):
        directory=PROJECT/'runs/software_test_tmp';directory.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=directory);self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'config').mkdir();(self.root/'runs/admission').mkdir(parents=True)
        (self.root/'runs/functional_001').mkdir();(self.root/'runs/functional_001/functional.json').write_text('{}')
        (self.root/'runs/admission/unit_manifest.json').write_text('{}')
        (self.root/'config/project_contract.json').write_bytes((PROJECT/'config/project_contract.json').read_bytes())
        self.engine=FakeEngine(self.root)
        self.profile={'reference_capacitance':{'resolved_load_per_output_F':4e-15}}
        self.patches=[patch.object(q,'_phase',return_value=('test_admission',{'deadline_utc':time.time()+21600})),
            patch.object(q,'resolve_tutorial_profile',return_value=self.profile),
            patch.object(q,'validate_unit_manifest',return_value={'software_fixture':True}),
            patch.object(q,'_domain',side_effect=lambda root,qual,phase:[q.MEDIUM]),
            patch.object(q.contract,'_functional',return_value={'software_fixture':True}),
            patch.object(q,'native_policy_facts',return_value={'effective_settings':{'fixture':'actual boundary'},'dont_use_cells':[],
                'scan_policy':'fixture','cells':[]}),
            patch.object(q.contract,'resolve_contract',return_value={'software_fixture':True}),
            patch.object(q,'_trial',side_effect=self.trial),patch.object(q,'_checker',side_effect=self.checker),
            patch.object(q.contract,'validate_output_load_policy',create=True,
                side_effect=lambda root,measurement,nominal_load_F,**kwargs:{'software_fixture':True,
                    'nominal_output_load_F':nominal_load_F,'effective_output_load_F':nominal_load_F})]
        for item in self.patches:item.start();self.addCleanup(item.stop)
    def trial(self,root,raw,qualification,*,top,period=None,feasible=True):
        if raw['measurement']['top']!=top:raise ValueError('wrong top')
        if feasible and not raw['assessment']['ppa_feasible']:raise ValueError('fixture unresolved required feasibility')
        return deepcopy(raw)
    def checker(self,root,state,qualification,references,engine,phase):
        self.assertEqual(len(references),3)
        qualification['checker_controls']={'positive':references[0]['preservation'],'negative':{'software_fixture':True}}

    def test_smokes_precede_exact_setup_only_clock_ladder_and_three_refs(self):
        result=q.qualify(self.root,engine=self.engine)
        calls=[row for row in self.engine.calls if row[0]=='evaluate']
        self.assertEqual([row[2] for row in calls[:3]],[q.COMB_TOP,'sha_discovery','gcd'])
        self.assertTrue(all(row[4]['force_proof'] for row in calls))
        sha=[row for row in calls if row[2]=='sha256']
        self.assertEqual([row[3] for row in sha],[1e-9,1.25e-9,1.25e-9,1.25e-9])
        self.assertEqual(len(result['references']),3)
        self.assertEqual(len({row['run_id'] for row in result['references']}),3)
        self.assertEqual(result['calibration']['attempts'][-1]['run_id'],result['references'][0]['run_id'])
        self.assertEqual(result['caps'],{'synthesis_timeout_s':600,'proof_timeout_s':300})
        self.assertEqual(result['status'],'qualified')

    def test_m1_failure_cannot_launch_sha(self):
        self.engine.fail='sha_discovery'
        with self.assertRaises(q.QualificationError):q.qualify(self.root,engine=self.engine)
        calls=[row for row in self.engine.calls if row[0]=='evaluate']
        self.assertEqual([row[2] for row in calls],[q.COMB_TOP,'sha_discovery'])
        state=json.loads((self.root/'runs/admission/qualification.json').read_text())
        self.assertEqual(state['current_stage'],'M1_smokes');self.assertEqual(state['status'],'incomplete')

    def test_electrical_failure_does_not_advance_period(self):
        self.engine.fail='sha256'
        with self.assertRaisesRegex(q.QualificationError,'only on isolated valid setup'):q.qualify(self.root,engine=self.engine)
        self.assertEqual(len([row for row in self.engine.calls if row[0]=='evaluate' and row[2]=='sha256']),1)

    def test_missing_locked_domain_prevents_every_trial(self):
        self.patches[3].stop()
        with self.assertRaises(q.QualificationError):q.qualify(self.root,engine=self.engine)
        self.assertEqual(self.engine.calls,[])

    def test_freeze_calls_shared_verifier_without_evaluation(self):
        result=q.qualify(self.root,engine=self.engine);self.engine.calls.clear()
        with patch.object(q.contract,'freeze',return_value={'software_fixture':'publication'}) as frozen:
            actual=q.freeze(self.root)
        self.assertEqual(actual,{'software_fixture':'publication'})
        args=frozen.call_args.args
        self.assertEqual(len(args[3]),3);self.assertEqual(args[2]['selected_period_s'],1.25e-9)
        self.assertEqual(self.engine.calls,[])
        atomic_json(self.root/'runs/admission/qualification.json',{**result,'status':'incomplete'})
        with self.assertRaises(q.QualificationError):q.freeze(self.root)

    def test_reference_spread_stops_before_checker_or_freeze(self):
        self.engine.fail='spread'
        with patch.object(q,'_checker') as checker:
            with self.assertRaisesRegex(q.QualificationError,'spread requires bounded investigation'):
                q.qualify(self.root,engine=self.engine)
            checker.assert_not_called()

    def test_active_expired_diagnosis_blocks_qualify_and_freeze_without_retry(self):
        atomic_json(self.root/'runs/admission/blocker.json',{'active':True,'bounded_diagnosis_expired':True,
            'stage':'M1','diagnosis_deadline_utc':1792776070,'reason':'native_precision_unqualified'})
        with self.assertRaisesRegex(q.QualificationError,'Active bounded admission blocker'):
            q.qualify(self.root,engine=self.engine)
        with self.assertRaisesRegex(q.QualificationError,'Active bounded admission blocker'):q.freeze(self.root)
        self.assertEqual(self.engine.calls,[])
        self.assertFalse((self.root/'experiment.lock.json').exists())

    def test_new_blocker_between_stages_prevents_next_native_invocation(self):
        self.engine.fail='block_after_comb'
        with self.assertRaisesRegex(q.QualificationError,'Active bounded admission blocker'):
            q.qualify(self.root,engine=self.engine)
        self.assertEqual([row[2] for row in self.engine.calls if row[0]=='evaluate'],[q.COMB_TOP])

    def test_nominal_command_and_actual_native_representation_are_distinct(self):
        nominal=2.572712e-15
        self.profile['reference_capacitance']['resolved_load_per_output_F']=nominal
        policy={'software_fixture':True,'nominal_output_load_F':nominal,
                'effective_output_load_F':2.573e-15,'quantum_F':1e-18,
                'evidence':'explicit mocked native receipt boundary'}
        with patch.object(q.contract,'validate_output_load_policy',return_value=policy,create=True) as validator:
            result=q.qualify(self.root,engine=self.engine)
        self.assertEqual(result['qualification']['nominal_output_load_F'],nominal)
        self.assertEqual(result['qualification']['output_load_F'],nominal)
        self.assertEqual(result['qualification']['output_load_policy'],policy)
        self.assertEqual(validator.call_args.args[2],nominal)
        self.assertTrue(self.engine.loads);self.assertEqual(set(self.engine.loads),{nominal})
        self.assertNotEqual(result['qualification']['output_load_policy']['effective_output_load_F'],nominal)

    def test_missing_native_precision_policy_stops_before_sha(self):
        with patch.object(q.contract,'validate_output_load_policy',side_effect=ValueError('native precision not qualified'),create=True):
            with self.assertRaisesRegex(q.QualificationError,'native precision not qualified'):
                q.qualify(self.root,engine=self.engine)
        self.assertFalse(any(row[0]=='evaluate' and row[2]=='sha256' for row in self.engine.calls))


class QualificationSessionTests(unittest.TestCase):
    def setUp(self):
        directory=PROJECT/'runs/software_test_tmp';directory.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=directory);self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'runs/admission').mkdir(parents=True)
        atomic_json(self.root/'runs/bootstrap.json',{'session_id':'original_closed_admission'})
        self.now=time.time()
        self.events=[self.start('original_closed_admission',self.now-1000,21600),
            {'event':'phase_finished','phase_id':'original_closed_admission','ended_utc':self.now-900,'status':'bounded_blocked'}]
    def start(self,session,when,allowance):
        return {'event':'phase_started','protocol':q.PROTOCOL,'phase':'admission','phase_id':session,
                'session_id':session,'started_utc':when,'deadline_utc':when+allowance,'allowance_s':allowance}
    def write(self):
        (self.root/'runs/ledger.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in self.events))

    def test_current_unique_active_admission_replaces_closed_bootstrap_pointer(self):
        self.events.append(self.start('approved_continuation',self.now-10,600));self.write()
        before=(self.root/'runs/ledger.jsonl').read_bytes();bootstrap=(self.root/'runs/bootstrap.json').read_bytes()
        session,phase=q._phase(self.root)
        self.assertEqual(session,'approved_continuation')
        self.assertEqual(phase['deadline_utc'],self.now+590)
        self.assertEqual((self.root/'runs/ledger.jsonl').read_bytes(),before)
        self.assertEqual((self.root/'runs/bootstrap.json').read_bytes(),bootstrap)

    def test_closed_ambiguous_or_cleanup_exhausted_session_cannot_start(self):
        self.write()
        with self.assertRaises(q.QualificationError):q._phase(self.root)
        self.events.append(self.start('near_deadline',self.now-100,120));self.write()
        with self.assertRaisesRegex(q.QualificationError,'cleanup reserve'):q._phase(self.root)
        self.events.append(self.start('second_active',self.now-10,600));self.write()
        with self.assertRaisesRegex(q.QualificationError,'Exactly one'):q._phase(self.root)

    def test_shared_bound_resolution_is_required_and_old_blocker_is_unchanged(self):
        path=self.root/'runs/admission/blocker.json'
        atomic_json(path,{'active':True,'stage':'M1','reason':'native_precision_unqualified'})
        before=path.read_bytes();module=types.ModuleType('genus_random.precision_continuation')
        module.validate_resolution=lambda root:(_ for _ in ()).throw(ValueError('actual numerical evidence missing'))
        with patch.dict(sys.modules,{'genus_random.precision_continuation':module}):
            with self.assertRaisesRegex(q.QualificationError,'actual numerical evidence missing'):q._blocker(self.root)
        verified={'schema':'explicit_software_fixture_resolution','native_boundary_is_mocked':True}
        module.validate_resolution=lambda root:verified
        with patch.dict(sys.modules,{'genus_random.precision_continuation':module}):
            self.assertEqual(q._blocker(self.root),verified)
        self.assertEqual(path.read_bytes(),before)


if __name__=='__main__':unittest.main()
