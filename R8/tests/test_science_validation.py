"""SCI-01..08: real common consumers and worker boundaries, mocked EDA only."""
from tests.fixture_paths import TASKPACK
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from tests.science_fixture import ScienceFixture,PROJECT
from genus_random import science_validation as s,contracts as c,reproduce_fixed as rf
from genus_random.ledger import atomic_json,digest
from genus_random.closure_budget import ClosureBudget


class ScienceTests(unittest.TestCase):
    def setUp(self):
        base=Path(tempfile.gettempdir())/'r3_science_software_fixtures';base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base);self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.f=ScienceFixture(self.root)
        for p in self.f.patches():p.start();self.addCleanup(p.stop)

    def refs(self):
        return [self.f.row('mmm%d'%i,slot='MMM_%d'%(i+1),index=i) for i in range(3)]

    def state(self,rows):
        self.f.owner_fixture([row for row in rows if row.get('science_binding')])
        return s.validate_fixed_evidence(self.root,self.f.context,self.f.sequence,rows)

    def test_three_actual_independent_MMM_identical_netlist_allowed(self):
        rows=self.refs()
        self.assertEqual(len({r['measurement']['artifacts']['netlist']['sha256'] for r in rows}),1)
        actual=self.state(rows)
        self.assertEqual(actual['baseline_admission'],'passed');self.assertEqual(actual['next_slot'],'HHH')
        self.assertEqual(actual['repeatability']['area_spread_fraction'],0)
        self.assertIn('not statistical confidence',actual['repeatability']['meaning'])

    def test_real_captured_duplicate_HHH_shape_rejected_by_helper_and_consumer(self):
        fixture=json.loads((TASKPACK/'fixtures/fixed_sequence_repro.json').read_text())
        with self.assertRaises(ValueError):rf.fixed_sequence_action([fixture['fixture_receipt']]*3,branch='qualified_revised',repeatability_passed=True)
        rows=[self.f.row('hhh%d'%i,s.HHH,slot='MMM_%d'%(i+1),index=i) for i in range(3)]
        with self.assertRaisesRegex(ValueError,'slot/configuration/order'):self.state(rows)

    def test_same_MMM_renamed_reuses_actual_native_identity(self):
        rows=self.refs();rows[1]['synthesis_execution']=deepcopy(rows[0]['synthesis_execution'])
        # Rename the local receipt, not the actual native operation.
        rows[1]['run_id']='renamed_wrapper'
        with self.assertRaisesRegex(ValueError,'reused|Native.*job'):self.state(rows)

    def test_early_HHH_and_external_repeatability_true_without_metrics_reject(self):
        rows=self.refs()[:2];rows.append(self.f.row('early',s.HHH,slot='HHH',index=3))
        with self.assertRaises(ValueError):self.state(rows)
        with self.assertRaises(ValueError):rf.fixed_sequence_action([{'repeatability_passed':True}]*3,branch='qualified_revised',repeatability_passed=True)

    def test_repeatability_recomputed_not_a_caller_token(self):
        rows=self.refs();rows[2]['measurement']['mapped_standard_cell_area']=101
        state=self.state(rows);self.assertEqual(state['baseline_admission'],'repeatability_failed')

    def test_repeatability_threshold_cannot_be_presented_as_confidence(self):
        self.f.context['claim_semantics']={'repeatability_is_confidence_interval':True}
        with self.assertRaisesRegex(ValueError,'not statistical confidence'):
            self.state(self.refs())

    def test_valid_infeasible_HHH_full_proof_allows_HME(self):
        rows=self.refs();rows.append(self.f.row('hhh',s.HHH,slot='HHH',index=3,infeasible=True,role='strong_control_observation'))
        state=self.state(rows)
        self.assertEqual(state['next_slot'],'HME');self.assertEqual(state['trials'][-1]['classification'],'valid_infeasible')

    def test_complete_infeasible_without_proof_is_not_valid_observation(self):
        row=self.f.row('infeasible',infeasible=True);row['proof_execution']=None
        with self.assertRaisesRegex(ValueError,'full-top proof'):self.state([row])

    def test_proof_failed_cannot_be_relabelled_as_infeasible(self):
        row=self.f.row('bad',infeasible=True)
        original=c._proof
        def failed(*args,**kwargs):
            out=original(*args,**kwargs);out.update(qualified=False,preservation_status='mismatch',credible_counterexample=True);return out
        with patch.object(c,'_proof',side_effect=failed):
            state=self.state([row])
        self.assertEqual(state['reason'],'preservation_failed')

    def test_label_only_zero_native_and_wrong_HME_source_do_not_pass(self):
        labels={'status':'complete','qualified':True,'baseline_admission':'passed','eligible':True,'repeatability_passed':True}
        with self.assertRaises(ValueError):self.state([labels]*3)
        sequence=deepcopy(self.f.sequence);sequence['historical_representative']['sha256']='a'*64
        with self.assertRaisesRegex(ValueError,'HME'):s.validate_fixed_evidence(self.root,self.f.context,sequence,[])

    def test_new_model_cannot_relabel_old_native_job(self):
        rows=self.refs();changed=deepcopy(rows[0]);changed['science_binding']['model_id']='new_model'
        with self.assertRaisesRegex(ValueError,'another model'):self.state([changed])
        changed=deepcopy(rows[0]);changed['science_binding']['seed']=29
        with self.assertRaisesRegex(ValueError,'Native job'):self.state([changed])

    def test_missing_native_terminal_deadline_or_raw_marker_reject(self):
        row=self.f.row('missing');row['synthesis_execution']['terminal']=False
        with self.assertRaisesRegex(ValueError,'observation_pending'):self.state([row])
        row['synthesis_execution']['terminal']=True
        directory=Path(row['synthesis_execution']['output_dir']);req=json.loads((directory/'request.json').read_text())
        req['deadline_utc']=1;atomic_json(directory/'request.json',req)
        with self.assertRaisesRegex(ValueError,'Late'):self.state([row])

    def test_equivalent_missing_obligations_cannot_default_to_zero_pass(self):
        self.f.physical['technology_status']='qualified_equivalent'
        q=json.loads((self.root/'qualification.json').read_text());q['physical_status']='qualified_equivalent'
        atomic_json(self.root/'qualification.json',q);self.f.physical['qualification']=c._bound(self.root/'qualification.json')
        atomic_json(self.root/'physical.json',self.f.physical);self.f.context['physical_contract']=c._bound(self.root/'physical.json')
        seq=deepcopy(self.f.sequence);seq['branch']='qualified_equivalent'
        with self.assertRaisesRegex(ValueError,'obligations'):s.validate_fixed_evidence(self.root,self.f.context,seq,[])

    def test_same_PDK_hash_and_bound_equivalent_label_without_native_RC_witness_reject(self):
        # Exact hashes/labels alone must not authorize reuse of old PPA.
        atomic_json(self.root/'label_only_model.json',{'status':'qualified_equivalent',
            'same_PDK_inputs':True,'input_set_sha256':self.f.sequence['input_set_sha256']})
        witness=c._bound(self.root/'label_only_model.json')
        q=json.loads((self.root/'qualification.json').read_text())
        q.update(physical_status='qualified_equivalent',equivalence_obligations=witness)
        atomic_json(self.root/'qualification.json',q)
        self.f.physical.update(technology_status='qualified_equivalent',qualification=c._bound(self.root/'qualification.json'))
        atomic_json(self.root/'physical.json',self.f.physical)
        self.f.context['physical_contract']=c._bound(self.root/'physical.json')
        atomic_json(self.root/'obligations.json',{'schema':'sha256_equivalent_obligations_v3',
            'model_equivalence_evidence':witness})
        sequence=deepcopy(self.f.sequence)
        sequence.update(branch='qualified_equivalent',equivalent_obligations=c._bound(self.root/'obligations.json'))
        with self.assertRaises(ValueError):
            s.validate_fixed_evidence(self.root,self.f.context,sequence,[])


class ProducerBoundaryTests(unittest.TestCase):
    def setUp(self):
        ScienceTests.setUp(self)
        self.owner_root=self.root/'owner';self.owner_root.mkdir()
        policy=TASKPACK/'config/recovery_budget.json'
        (self.owner_root/'envelope.json').write_bytes(policy.read_bytes())
        self.budget=ClosureBudget(self.owner_root)
        for phase in ('P0_evidence','P1_software','P2_resources','P3_model'):
            self.budget.start(phase);self.budget.finish(phase,'software_fixture')
        start=self.budget.start('P4_fixed')['started_utc'];self.started=start
        self.owner={'schema':'scientific_trial_owner_v3','budget_root':str(self.owner_root),
            'envelope_sha256':self.budget.envelope_sha256,'owner_phase_started_utc':start,
            'model_id':'synthetic_model','experiment_id':'synthetic_experiment'}
        self.f.context.update(budget_root=str(self.owner_root),budget_envelope_sha256=self.budget.envelope_sha256)
        self.environment={'schema':'fixed_reproduction_environment_v1','native_root':'/authorized/fixture',
            'canonical_root':'/authorized/fixture','host':'fixture','user':'fixture','model_id':'synthetic_model',
            'input_set_sha256':self.f.sequence['input_set_sha256'],'tools':self.f.physical['tools'],
            'resource_admission_context':{'canonical_root':'/authorized/fixture','host':'fixture','user':'fixture','uid':35234,'boot_id':'synthetic'}}
        rows=[];self.environment['external_inputs']={}
        for item in self.f.inputs:
            if not item['target'].startswith('vendor/'):continue
            path='/readonly/'+item['target'];self.environment['external_inputs'][item['target']]={'path':path,'sha256':item['sha256']}
            self.f.context['path_mappings'][path]=item['path']
            rows.append({'target':item['target'],'path':path,'sha256':item['sha256'],'actual_sha256':item['sha256']})
        snapshot={'schema':'sha256_readonly_inputs_snapshot_v3','status':'complete','writes':0,'EDA_started':False,
            'host':'fixture','user':'fixture','uid':35234,'boot_id':'synthetic','inputs':rows,
            'tools':[{'role':role,'path':tool['executable'],'sha256':tool['sha256'],'actual_sha256':tool['sha256']} for role,tool in self.f.physical['tools'].items()]}
        atomic_json(self.root/'readonly_stdout.json',snapshot)
        atomic_json(self.root/'readonly_execution.json',{'execution_status':'completed','exit_code':0,'remaining_owned':[],
            'terminal':True,'accepted_before_deadline':True,'stdout_sha256':c._sha(self.root/'readonly_stdout.json')})
        atomic_json(self.root/'readonly_verification.json',{'schema':'sha256_readonly_input_verification_v3',
            'raw_stdout':c._bound(self.root/'readonly_stdout.json'),'execution':c._bound(self.root/'readonly_execution.json')})
        self.environment['native_input_verification']=c._bound(self.root/'readonly_verification.json')
        atomic_json(self.root/'prepared.json',self.environment)
        self.environment['prepared_environment']=c._bound(self.root/'prepared.json')

    def selection(self,index=0,config=None,history=None):
        return {'schema':'scientific_trial_selection_v3','science_root':str(self.root),
            'science_context':self.f.save_context(),'plan_lock':c._bound(self.root/'sequence.json'),
            'prior_receipts':history or [],'slot':s.SLOTS[index][0],'role':'baseline_reference',
            'index':index,'seed':None,'configuration':config or s.SLOTS[index][1]}

    def test_actual_prepare_rejects_wrong_first_HHH_before_directory_or_launch(self):
        with patch.object(rf,'_execute',side_effect=AssertionError('No native')):
            with self.assertRaisesRegex(ValueError,'configuration'):
                rf.reproduce_fixed(self.selection(config=s.HHH),self.environment,self.owner,'P4_fixed',3000,self.root/'jobs')
        self.assertFalse((self.root/'jobs').exists())
        self.assertFalse(any(r['event']=='native_admitted' for r in self.budget.events()))

    def test_actual_prepare_and_worker_claim_share_sequence_recheck(self):
        selection=self.selection()
        def execute(plan):
            rf._claim_worker(plan)
            with self.assertRaisesRegex(ValueError,'already claimed'):
                rf._claim_worker(plan)
            row=self.f.row(plan['reproduction_id'],slot='MMM_1',index=0)
            row['elapsed_seconds']=0.003
            for stage in ('synthesis_execution','proof_execution'):row[stage]['elapsed_seconds']=0.001
            self.f.attach_owner(row,rf._admission_bindings(plan),'P4_fixed')
            from datetime import datetime,timezone
            for key in ('synthesis_execution','proof_execution'):
                directory=Path(row[key]['output_dir']);state=json.loads((directory/'state.json').read_text())
                state['started_utc']=datetime.fromtimestamp(self.started+1,timezone.utc).isoformat()
                state['ended_utc']=datetime.fromtimestamp(self.started+11,timezone.utc).isoformat()
                atomic_json(directory/'state.json',state)
                atomic_json(directory/'actual_command.json',{'started_utc':self.started+2,'argv':['fixture-native']})
                req=json.loads((directory/'request.json').read_text());req['deadline_utc']=self.started+100
                atomic_json(directory/'request.json',req)
            return {'execution':{'execution_status':'completed','exit_code':0,'started':False,'remaining_owned':[]},'result':row}
        with patch.object(rf,'_execute',side_effect=execute):
            receipt=rf.reproduce_fixed(selection,self.environment,self.owner,'P4_fixed',3000,self.root/'jobs')
        self.assertEqual(receipt['observation_status'],'valid_feasible',receipt.get('reason'))
        events=self.budget.events();self.assertEqual(sum(r['event']=='native_admitted' for r in events),1)
        with self.assertRaisesRegex(ValueError,'history omits'):
            rf._prepare(self.selection(),self.environment,self.owner,'P4_fixed',3000)


if __name__=='__main__':unittest.main()
