"""Offline orchestration with real owner/admission ledgers and a mocked runner.

All receipts below are synthetic unit data in temporary directories. No SSH,
Cadence, production owner, or experiment admission is performed.
"""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT),str(ROOT/'runtime/src')]
import r9_execute as execute
import r9_owner as owner
import r9_config
from native.identity import digest
from genus_random.closure_budget import ClosureBudget,validate_budget_records
from genus_random.ledger import atomic_json,Ledger
from genus_random.native_admission import bind_request,validate_request
from genus_random.remote import RemoteObservationPending


@unittest.skipUnless(sys.platform=='linux','Uses actual Linux/WSL boot clock; no native EDA')
class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'R9';self.root.mkdir()
        self.owner=self.root/'control/owner'
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        # Exercise current execution with an independent, exact registered
        # envelope. The copied historical recovery owner belongs to another
        # boot and an expired absolute interval; it must never be restarted by
        # a unit fixture. Only these temporary module bindings are replaced.
        fresh_envelope=(ROOT/'config/r9_2_budget.json').read_bytes()
        fresh_protocol=json.loads(fresh_envelope)['protocol_id']
        for module in (execute,owner):
            self.stack.enter_context(patch.object(module,'ROOT',self.root))
            self.stack.enter_context(patch.object(module,'OWNER',self.owner))
            self.stack.enter_context(patch.object(module,'PROTOCOL',fresh_protocol))
        self.stack.enter_context(patch.object(owner,'envelope_bytes',return_value=fresh_envelope))
        self.control_relative=Path('control/synthetic_execution/trials')
        self.results_relative=Path('results/synthetic_execution')
        self.stack.enter_context(patch.object(execute,'CONTROL_REL',self.control_relative))
        self.stack.enter_context(patch.object(execute,'RESULTS_REL',self.results_relative))
        sources={'POLICY_FILE':ROOT/'config/r9_2_policy_epoch1.json',
                 'AUTHORIZATION_FILE':ROOT/'AUTHORIZATION_R9_2.md',
                 'RECOVERY_LINEAGE':ROOT/'control/r9_2_development/no_recovery_lineage.json',
                 'MANAGED_ROOTS':ROOT/'control/r9_2_development/managed_roots.json',
                 'PRESTART_FACTS':ROOT/'control/r9_2_development/prestart.json'}
        for name,source in sources.items():
            target=self.root/source.relative_to(ROOT)
            target.parent.mkdir(parents=True,exist_ok=True)
            if name!='RECOVERY_LINEAGE':target.write_bytes(source.read_bytes())
            self.stack.enter_context(patch.object(owner,name,target))
        target=self.root.parent/'R8/control/owner_r8/taskpack/config/resource_policy.json'
        target.parent.mkdir(parents=True)
        shutil.copyfile(ROOT.parent/'R8/control/owner_r8/taskpack/config/resource_policy.json',target)
        self.contract={'native_started':False,'synthetic':False,'campaign_id':'synthetic_unit_campaign',
                       'owner_id':'synthetic_owner','epoch_id':'synthetic_epoch',
                       'evidence_contract':{'identity':{'model_id':'synthetic_model'}}}
        self.contract_path=self.root/'contract.json';atomic_json(self.contract_path,self.contract)
        self.assertFalse(owner.prepare(self.contract_path)['owner_started'])
        self.budget=ClosureBudget(self.owner)
        self.budget.start('Q_resources');self.budget.finish('Q_resources','complete')
        self.budget.start('Q_proof')
        self.fixture=self._testMethodName.startswith('test_qualification_')
        if not self.fixture:
            self.budget.finish('Q_proof','complete');self.budget.start('B')
        atomic_json(self.owner/'keeper_identity.json',owner.make_keeper_identity(self.budget,time.time(),time.monotonic(),{
            'pid':123,'birth':'synthetic-birth','boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}))
        self.spec={'run_id':'r9_unit','phase':'qualification' if self.fixture else 'baseline',
                   'role':'diagnostic' if self.fixture else 'baseline','preparation':'preparation.json'}
        self.spec_path=self.root/'spec.json';atomic_json(self.spec_path,self.spec)
        atomic_json(self.root/'preparation.json',{'gzip_derivations':[{'decoded':{'bytes':1024}}]})
        # The old context is only a source of schema fields; every current owner,
        # producer, project path, clock and model is rebound by the executor.
        context=json.loads((ROOT.parent/'R8/control/owner_r8/deploy_context.json').read_bytes())
        context['canonical_root']=execute.NATIVE_ROOT
        context['tmp_root']=execute.NATIVE_ROOT+'/tmp'
        context['workspace_authority']['canonical_root']=execute.NATIVE_ROOT
        context['workspace_authority']['parent']=str(Path(execute.NATIVE_ROOT).parent)
        context['managed_roots'].append(execute.NATIVE_ROOT)
        self.context_path=self.root/'context.json';atomic_json(self.context_path,context)
        self.job=None;self.calls=[];self.mode='complete'
        self.stack.enter_context(patch.object(execute,'make_payload',side_effect=self.payload))
        self.consume=self.stack.enter_context(patch.object(execute,'consume_trial',return_value={'synthetic_unit':True}))
        self.normalize=self.stack.enter_context(patch.object(execute,'normalize_receipt',side_effect=self.receipt))
        self.stack.enter_context(patch('protocol.evidence.validate_receipt',return_value={'status':'valid_feasible'}))
        self.runner_factory=self.stack.enter_context(patch.object(execute,'RemoteRunner',side_effect=self.runner))

    def payload(self,spec,contract,deadline):
        op=spec['run_id']+('_fixture' if self.fixture else '_trial')
        self.job={'operation_id':op,'run_id':spec['run_id'],'kind':'qualification' if self.fixture else 'trial',
                  'execution_deadline':deadline,'input_bindings':[{'path':'/unit/input','sha256':'a'*64,'bytes':1}]}
        return op,{'job.json':json.dumps(self.job)},{},self.job

    def runner(self,root,**options):
        def run(op,argv,files,environment,phase_deadline,cap,synthesis_launch):
            self.calls.append((op,options,phase_deadline,cap,synthesis_launch))
            ctx=options['admission_context']
            request=bind_request({'operation_id':op,'argv':argv,'input_text_files':files,
                'environment':environment,'deadline_utc':self.job['execution_deadline'],
                'timeout_seconds':cap},ctx,ctx['operation_class'])
            validate_request(request)  # Real current native context/request checks.
            control=self.root/'runs/remote_control'/op
            atomic_json(control/'native_request.json',request)
            if self.mode=='resource_denied':
                return {'terminal':True,'started':False,'status':'resource_denied','output_dir':None,
                        'elapsed_seconds':0,'cpu_seconds':0}
            atomic_json(control/'launch_intent.json',{'synthetic_unit':True})
            if self.mode=='lost_transport':raise OSError('synthetic transport response lost')
            now=time.time()
            execution={'terminal':self.mode!='pending','started':True,'phase_deadline':phase_deadline,
                'native_state':{'started_utc':now,'ended_utc':now},'output_dir':str(self.root/'runs/remote'/op),
                'elapsed_seconds':0.0,'cpu_seconds':0.0,'reason':'synthetic pending fixture'}
            if self.mode=='pending':raise RemoteObservationPending(execution)
            return execution
        return Mock(run=run)

    def receipt(self,validated,job,contract,**kwargs):
        native_start=execute.load(self.root/self.control_relative/job['run_id']/'execution.json')['native_state']['started_utc']
        return {'synthetic_unit':True,'run_id':job['run_id'],'execution_status':'completed',
                'timing':{'complete_wall_s':kwargs['complete_ended_at']-kwargs['complete_started_at']},
                'native':{'native_started_at':native_start,'artifacts':[{'kind':'execution','sha256':'a'*64}]}}

    def run_trial(self):
        return execute.run(self.spec_path,self.contract_path,self.context_path)

    def failure(self):
        return execute.load(self.root/self.control_relative/'r9_unit/failure.json')

    def events(self):return Ledger(self.root/self.results_relative/'lifecycle.jsonl').events()

    def test_real_prepare_admit_and_request_binding_then_one_complete_lifecycle(self):
        result=self.run_trial()
        self.assertEqual(result['status'],'completed');self.assertEqual(len(self.calls),1)
        self.consume.assert_called_once_with(unittest.mock.ANY,self.job,self.root/'runs/remote_control/r9_unit_trial')
        rows=self.events();self.assertEqual([r['state'] for r in rows],
            ['planned','admitted','running','terminal','validated','classified'])
        self.assertEqual(rows[-1]['classification'],'valid_feasible')
        self.assertLessEqual(rows[1]['at'],rows[2]['at']);self.assertLessEqual(rows[2]['at'],rows[3]['at'])
        admissions=[r for r in self.budget.events() if r.get('event')=='native_admitted']
        self.assertEqual(len(admissions),1)
        plan=admissions[0]['bindings'];body={k:v for k,v in plan.items() if k!='plan_sha256'}
        self.assertEqual(plan['plan_sha256'],digest(body))
        self.assertEqual(plan['input_set_sha256'],digest(self.job['input_bindings']))
        self.assertEqual(plan['child_deadline_utc']-plan['execution_deadline_utc'],60)
        self.assertEqual(self.calls[0][1]['admission_context']['parent_claim']['plan_sha256'],plan['plan_sha256'])
        validate_budget_records(self.budget.envelope,self.budget.events(),envelope_sha256=self.budget.envelope_sha256)
        with self.assertRaisesRegex(ValueError,'already planned'):self.run_trial()
        self.assertEqual(len(self.calls),1)

    def test_missing_required_binding_is_rejected_by_unmodified_budget_validator(self):
        self.run_trial();rows=self.budget.events()
        for row in rows:
            if row.get('event')=='native_admitted':row['bindings'].pop('input_set_sha256')
        with self.assertRaisesRegex(ValueError,'model/experiment/plan/input'):
            validate_budget_records(self.budget.envelope,rows,envelope_sha256=self.budget.envelope_sha256)

    def test_qualification_uses_proof_only_allowance_without_parent_trial_claim(self):
        self.run_trial()
        op,options,_,cap,synthesis_launch=self.calls[0]
        self.assertEqual(op,'r9_unit_fixture');self.assertEqual(cap,900);self.assertFalse(synthesis_launch)
        ctx=options['admission_context']
        self.assertEqual(ctx['operation_class'],'r9_proof_fixture');self.assertNotIn('parent_claim',ctx)
        self.assertNotIn('child_admission',ctx)
        self.assertEqual(self.events()[-1]['classification'],'qualification')
        admissions=[r for r in self.budget.events() if r.get('event')=='native_admitted']
        self.assertEqual(admissions[0]['kind'],'r9_proof_fixture')
        self.assertEqual(admissions[0]['phase_id'],'Q_proof')

    def test_pending_retains_exact_receipt_and_blocks_new_id(self):
        self.mode='pending'
        with self.assertRaises(RemoteObservationPending):self.run_trial()
        failure=self.failure();self.assertTrue(failure['pending']);self.assertFalse(failure['cost_final'])
        self.assertTrue(failure['execution']['started']);self.assertEqual(len(self.calls),1)
        self.assertTrue((self.root/self.control_relative.parent/'pending_operation.json').is_file())
        self.assertEqual([r['state'] for r in self.events()],['planned','admitted','running'])
        self.spec['run_id']='r9_other';atomic_json(self.spec_path,self.spec)
        with self.assertRaisesRegex(ValueError,'pending reconciliation'):self.run_trial()
        self.assertEqual(len(self.calls),1);self.normalize.assert_not_called()

    def test_lost_transport_after_intent_is_unknown_not_no_launch(self):
        self.mode='lost_transport'
        with self.assertRaises(OSError):self.run_trial()
        failure=self.failure();self.assertTrue(failure['pending'])
        self.assertIsNone(failure['native_executed']);self.assertFalse(failure['terminal'])

    def test_context_failure_after_admission_is_retained_as_no_launch(self):
        context=execute.load(self.context_path);context['canonical_root']='/wrong'
        atomic_json(self.context_path,context)
        with self.assertRaisesRegex(ValueError,'Wrong workspace'):self.run_trial()
        failure=self.failure();self.assertTrue(failure['admitted']);self.assertTrue(failure['terminal'])
        self.assertFalse(failure['native_executed']);self.assertEqual(self.calls,[])
        terminal=[r for r in self.budget.events() if r.get('event')=='native_terminal'][-1]
        self.assertTrue(terminal['terminal']);self.assertEqual(terminal['native_elapsed_s'],0)

    def test_raw_parser_failure_preserves_terminal_and_never_classifies(self):
        self.consume.side_effect=ValueError('synthetic raw hash mismatch')
        with self.assertRaisesRegex(ValueError,'raw hash mismatch'):self.run_trial()
        failure=self.failure();self.assertTrue(failure['terminal']);self.assertTrue(failure['native_executed'])
        self.assertEqual([r['state'] for r in self.events()],['planned','admitted','running','terminal'])
        self.assertEqual(failure['classification'],'rejected_evidence');self.normalize.assert_not_called()

    def test_resource_denial_retains_zero_native_cost_without_parser(self):
        self.mode='resource_denied'
        with self.assertRaisesRegex(ValueError,'did not start'):self.run_trial()
        self.assertEqual(self.failure()['classification'],'not_started');self.consume.assert_not_called()
        terminal=[r for r in self.budget.events() if r.get('event')=='native_terminal'][-1]
        self.assertEqual((terminal['native_elapsed_s'],terminal['cpu_user_plus_system_s']),(0,0))

    def test_too_small_allowance_does_not_plan_admit_or_launch(self):
        with patch.object(execute,'owner_window',return_value={'remaining_s':1800}):
            with self.assertRaisesRegex(ValueError,'Insufficient'):self.run_trial()
        self.assertFalse((self.root/self.control_relative).exists());self.assertEqual(self.calls,[])
        self.assertFalse(any(r.get('event')=='native_admitted' for r in self.budget.events()))

    def test_wrong_keeper_boot_is_rejected_before_plan_or_native_admission(self):
        path=self.owner/'keeper_identity.json'
        identity=execute.load(path);identity['boot_id']='SYNTHETIC_FOREIGN_BOOT'
        atomic_json(path,identity)
        with self.assertRaisesRegex(ValueError,'Owner WSL boot changed'):self.run_trial()
        self.assertEqual(self.calls,[])
        self.assertFalse((self.root/self.control_relative).exists())
        self.assertFalse(any(r.get('event')=='native_admitted' for r in self.budget.events()))

    def test_recovery_envelope_still_rejects_foreign_boot_without_starting_phase(self):
        directory=self.root/'synthetic_recovery_guard';directory.mkdir()
        raw=(ROOT/'config/r9_budget_epoch2.json').read_bytes()
        (directory/'envelope.json').write_bytes(raw)
        inherited=json.loads(raw)['recovery_clock']
        budget=ClosureBudget(directory,clock=lambda:inherited['original_started_at']+1,
            monotonic_clock=lambda:inherited['original_started_monotonic']+1,
            domain={'platform':'linux','boot_id':'SYNTHETIC_FOREIGN_BOOT','clock':'time.monotonic'})
        with self.assertRaisesRegex(ValueError,'Inherited WSL boot clock differs'):
            budget.start('Q_resources')
        self.assertEqual(budget.events(),[])


if __name__=='__main__':unittest.main()
