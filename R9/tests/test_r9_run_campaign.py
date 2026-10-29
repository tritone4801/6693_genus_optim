"""Controller helper tests with temporary local fixtures; no native operations."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT)]
import r9_run_campaign as controller
from native.identity import file_ref, source_manifest
from test_completion import CampaignFixture


class ControllerTests(unittest.TestCase):
    def test_sidecars_are_exclusive_bound_and_do_not_modify_frozen_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'contract.json'
            original={'owner_id':'o','baseline_lock':None,'winner_lock':None}
            controller.exclusive_json(path,original);ref=file_ref(path);before=path.read_bytes()
            lock={'recipe_id':'MME','locked_at':100,'selection_run_ids':['a','b','c']}
            controller.save_selection(root/'selections','baseline_lock',lock,original,ref)
            merged,closure=controller.merge_selections(original,ref,root/'selections')
            self.assertEqual(merged['baseline_lock'],lock);self.assertIsNone(closure)
            self.assertEqual(path.read_bytes(),before);self.assertIsNone(original['baseline_lock'])
            with self.assertRaises(FileExistsError):
                controller.save_selection(root/'selections','baseline_lock',lock,original,ref)
            wrong=dict(ref,sha256='0'*64)
            with self.assertRaisesRegex(ValueError,'bound'):
                controller.merge_selections(original,wrong,root/'selections')

    def test_closure_is_owner_sidecar_not_contract_field(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);contract={'owner_id':'o'};ref={'sha256':'a'*64}
            close={'condition_id':'pilot','evidence_run_ids':['x']}
            controller.save_selection(root,'study_closure',close,contract,ref)
            merged,closure=controller.merge_selections(contract,ref,root)
            self.assertNotIn('study_closure',merged);self.assertEqual(closure,close)

    def test_qualification_combines_resource_and_proof_with_one_hour_limit(self):
        phases={'Q_resources':{'started_utc':1000,'ended_utc':1100,'original_deadline_utc':4600,'status':'complete'},
                'Q_proof':{'started_utc':1101,'ended_utc':1200,'original_deadline_utc':4701,'status':'complete'},
                'B':{'started_utc':1201,'original_deadline_utc':6601,'status':'active'}}
        owner=controller.project_owner({'owner_id':'o','epoch_id':'e','campaign_id':'c'},
            {'started_utc':1000,'deadline_utc':29800},phases)
        self.assertEqual(owner['phase_windows']['qualification'],{'started_at':1000,'ended_at':1200,'deadline':4600})
        self.assertNotIn('ended_at',owner['phase_windows']['baseline'])

    def test_request_uses_actual_sources_dir_and_stable_operation_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'repo/R9';bundle=root/'control/freeze';manifest=bundle/'candidates/rotate16/manifest.json'
            manifest.parent.mkdir(parents=True);manifest.write_text('{}');(manifest.parent/'sources').mkdir()
            contract_path=bundle/'contract.json'
            inputs={}
            for key in ('trial_preparation','selected_technology'):
                path=root/'config/native_inputs'/(key+'.json');path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{}')
                inputs[key]=dict(file_ref(path),path=path.relative_to(root.parent).as_posix())
            contract={'owner_id':'o','epoch_id':'e','campaign_id':'c','inputs':inputs,
                      'source_manifests':{'rotate16':dict(file_ref(manifest),path=manifest.relative_to(root.parent).as_posix())}}
            intent={'phase':'screen_and_refine','role':'search','attempt_index':5,
                    'candidate':{'variant_id':'rotate16','recipe_id':'MME'}}
            spec=controller.request_spec(intent,contract,contract_path,root)
            self.assertTrue(spec['candidate_dir'].endswith('candidates/rotate16/sources'))
            self.assertEqual(spec,controller.request_spec(intent,contract,contract_path,root))
            self.assertTrue(spec['run_id'].endswith('_E_05'))
            manifest.write_text('{"tamper":true}')
            with self.assertRaisesRegex(ValueError,'manifest changed'):
                controller.request_spec(intent,contract,contract_path,root)

    def test_unresolved_failure_does_not_disappear_without_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);failure=root/controller.TRIAL_CONTROL_REL/'r9_a/failure.json'
            controller.exclusive_json(failure,{'run_id':'r9_a','operation_id':'r9_a_trial','pending':True})
            self.assertEqual(len(controller.unresolved_failures(root)),1)
            controller.exclusive_json(root/controller.RESULTS_REL/'trials/r9_a.json',{'native':'dummy'})
            # An actual resumed receipt takes precedence; its validity is checked
            # by the raw validator before any subsequent launch.
            self.assertEqual(controller.unresolved_failures(root),[])

    def test_existing_runtime_phase_cannot_be_reopened(self):
        class FakeBudget:
            def phases(self):return {'B':{'status':'complete'}}
        with self.assertRaisesRegex(ValueError,'reopen'):
            controller.transition_phase(FakeBudget(),'baseline',{'reason':'fixture'})

    def test_positive_and_negative_qualification_sources_reach_real_executor_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'repo/R9';bundle=root/'control/freeze'
            manifest=bundle/'candidates/original/manifest.json'
            manifest.parent.mkdir(parents=True);manifest.write_text('{}')
            positive=manifest.parent/'sources';negative=bundle/'qualification/negative_control'
            for destination in (positive,negative):
                destination.mkdir(parents=True)
                for source in (ROOT/'golden').glob('*.v'):
                    shutil.copy2(source,destination/source.name)
            top=negative/'sha256.v'
            top.write_bytes(top.read_bytes().replace(b'assign error     = tmp_error;',b'assign error     = ~tmp_error;'))
            inputs={}
            for key in ('trial_preparation','selected_technology'):
                path=root/'config/native_inputs'/(key+'.json')
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{}')
                inputs[key]=dict(file_ref(path),path=path.relative_to(root.parent).as_posix())
            shutil.copy2(ROOT/'config/recipes.json',root/'config/recipes.json')
            variants={'original':source_manifest(positive)['sha256'],
                      'qualification_negative':source_manifest(negative)['sha256']}
            contract={'owner_id':'o','epoch_id':'e','campaign_id':'c','content':{},'inputs':inputs,
                'source_manifests':{'original':dict(file_ref(manifest),path=manifest.relative_to(root.parent).as_posix())},
                'evidence_contract':{'variants':variants},'qualification_fixtures':{
                    'negative_control':{'candidate_sources_sha256':variants['qualification_negative']},
                    'positive_reference':{'candidate_sources_sha256':variants['original']}}}
            with mock.patch.object(controller.r9_execute,'ROOT',root), mock.patch.object(controller.r9_execute,'build_payload') as build:
                for index,name,variant,directory in [(1,'positive_reference','original',positive),
                                                     (2,'negative_control','qualification_negative',negative)]:
                    spec=controller.request_spec({'phase':'qualification','fixture_id':name},contract,bundle/'contract.json',root)
                    controller.r9_execute.make_payload(spec,contract,9999)
                    arguments=build.call_args.kwargs
                    self.assertEqual(arguments['candidate_dir'],directory)
                    self.assertEqual(arguments['binding']['candidate']['sources_sha256'],variants[variant])
                    self.assertEqual(arguments['binding']['fixture_id'],name)
                    self.assertEqual(arguments['recipe']['recipe_id'],'MMM')
                    self.assertEqual(arguments['kind'],'qualification')
                    self.assertTrue(spec['run_id'].endswith(f'_Q_proof_{index:02}'))

    def test_closed_owner_replay_accepts_real_gate_with_immutable_sidecars(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);fixture=CampaignFixture(root)
            frozen=copy.deepcopy(fixture.contract)
            baseline=frozen.pop('baseline_lock');winner=frozen.pop('winner_lock')
            frozen.update(baseline_lock=None,winner_lock=None)
            path=root/'frozen.json';controller.exclusive_json(path,frozen)
            ref=file_ref(path);before=path.read_bytes();selections=root/'control/selections'
            for name,value in [('baseline_lock',baseline),('winner_lock',winner)]:
                controller.save_selection(selections,name,value,frozen,ref)
            identity={'pid':1,'birth':'1','boot_id':'synthetic','started_utc':1000,
                      'deadline_utc':29800,'envelope_sha256':'f'*64}
            phases={}
            for name,key in controller.PHASES.items():
                window=fixture.owner['phase_windows'][name]
                phases[key]={'status':'complete','started_utc':window['started_at'],
                             'ended_utc':window['ended_at'],'original_deadline_utc':window['deadline']}
            phases['Q_resources']={'status':'complete','started_utc':1000,'ended_utc':1000,
                                   'original_deadline_utc':4600}
            budget=mock.Mock();budget.phases.return_value=phases
            owner=root/'control/owner'
            controller.exclusive_json(owner/'keeper_return.json',dict(identity,status='closed',ended_utc=2500))
            controller.exclusive_json(owner/'close_keeper.json',{'reason':'complete_gate'})
            evaluate=controller.completion.evaluate_campaign
            def synthetic_gate(*args):
                return evaluate(*args,allow_synthetic=True)
            with mock.patch.object(controller,'ROOT',root),mock.patch.object(controller,'OWNER',owner),\
                 mock.patch.object(controller,'read_history',return_value=(fixture.receipts,fixture.ledger)),\
                 mock.patch.object(controller.completion,'evaluate_campaign',side_effect=synthetic_gate):
                first=controller.finalize_closed(frozen,ref,identity,budget,selections)
                self.assertEqual(first['evaluated_status'],'complete_target_met',first)
                self.assertFalse(first['native_completion_claim_permitted'])
                output=(root/controller.RESULTS_REL/'completion.json').read_bytes()
                second=controller.finalize_closed(frozen,ref,identity,budget,selections)
                self.assertEqual(first,second)
                self.assertEqual(output,(root/controller.RESULTS_REL/'completion.json').read_bytes())
                self.assertEqual(before,path.read_bytes())
                wrong=dict(identity,birth='2')
                with self.assertRaisesRegex(ValueError,'terminal identity'):
                    controller.finalize_closed(frozen,ref,wrong,budget,selections)

    def test_no_gain_sidecar_passes_gate_and_cannot_omit_failed_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);fixture=CampaignFixture(root)
            fixture.receipts=fixture.receipts[:6]
            keep={r['run_id'] for r in fixture.receipts}
            fixture.ledger=[event for event in fixture.ledger if event['run_id'] in keep]
            failed=fixture.receipts[-1]
            failed['execution_status']='timeout';failed['measurement']=failed['proof']=None
            failed['native']['proof_precheck']['status']='unknown';failed['native']['stages']=[]
            fixture.refresh(failed)
            frozen=copy.deepcopy(fixture.contract);frozen.pop('winner_lock')
            baseline=frozen.pop('baseline_lock');frozen['baseline_lock']=None
            ref={'sha256':'d'*64};selections=root/'selections'
            controller.save_selection(selections,'baseline_lock',baseline,frozen,ref)
            closure={'condition_id':'pilot_complete','evidence_run_ids':['search']}
            controller.save_selection(selections,'study_closure',closure,frozen,ref)
            merged,closed=controller.merge_selections(frozen,ref,selections)
            owner=copy.deepcopy(fixture.owner);owner['study_closure']=closed
            owner['phase_windows'].pop('confirmation')
            result=controller.completion.evaluate_campaign(merged,fixture.receipts,fixture.ledger,owner,root,allow_synthetic=True)
            self.assertEqual(result['evaluated_status'],'complete_no_gain',result)
            self.assertFalse(result['target_met']);self.assertFalse(result['winner_confirmed'])
            owner['study_closure']['evidence_run_ids']=[]
            result=controller.completion.evaluate_campaign(merged,fixture.receipts,fixture.ledger,owner,root,allow_synthetic=True)
            self.assertEqual(result['evaluated_status'],'invalid_evidence',result)


if __name__=='__main__':unittest.main()
