"""R3 BUD-01/02 and RND-03: production budget APIs, no EDA or SSH."""
from tests.fixture_paths import TASKPACK
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from genus_random.closure_budget import ClosureBudget, validate_budget_records, phase_spec, V3
from genus_random.ledger import Ledger, atomic_json

ROOT = Path(__file__).resolve().parents[1]
CONFIG = TASKPACK/'config'
DOMAIN = {'platform': 'linux', 'boot_id': 'fixture-boot', 'clock': 'time.monotonic'}

class Clock:
    def __init__(self): self.now = 1000.
    def __call__(self): return self.now

class BudgetV3(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.clock = Clock()
        self.configure('recovery_budget.json')
    def tearDown(self): self.temp.cleanup()
    def configure(self, name):
        self.envelope = json.loads((CONFIG/name).read_text())
        atomic_json(self.root/'envelope.json', self.envelope)
        self.b = ClosureBudget(self.root, self.clock, monotonic_clock=self.clock, domain=DOMAIN)
    def advance(self, target):
        for spec in self.envelope['phases']:
            pid = spec['phase_id']
            phase = self.b.start(pid)
            if pid == target: return phase
            self.clock.now += 1
            self.b.finish(pid, 'complete')
        raise AssertionError(target)
    def bindings(self, pid, op, effective=None):
        p = self.b.active(pid)
        cap = self.b.effective_child_cap(pid) if effective is None else effective
        return dict(reproduction_id=op, owner_phase_id=pid, owner_phase_start=p['started_utc'],
            owner_envelope_sha256=self.b.envelope_sha256, model_id='model', experiment_id='experiment',
            input_set_sha256='a'*64, plan_sha256='b'*64,
            child_deadline_utc=self.clock.now+cap, execution_deadline_utc=self.clock.now+cap-60)
    def test_BUD01_closed_phase_and_legacy_execution_denied(self):
        self.b.start('P0_evidence'); self.clock.now += 1; self.b.finish('P0_evidence','complete')
        with self.assertRaises(ValueError): self.b.start('P0_evidence')
        with self.assertRaises(ValueError): self.b.record('P0_evidence',{'event':'anything'})
        atomic_json(self.root/'envelope.json', {'schema':'closure_envelope_v1','phase_allocations_s':{'C4':100},'total_cap_s':100})
        legacy = ClosureBudget(self.root, self.clock, monotonic_clock=self.clock, domain=DOMAIN)
        with self.assertRaisesRegex(ValueError, 'read-only'): legacy.start('C4')
        with self.assertRaisesRegex(ValueError, 'read-only'): legacy.finish('C4','done')
    def test_BUD01_phase_dependencies_no_borrowing_no_overlap(self):
        with self.assertRaises(ValueError): self.b.start('P1_software')
        self.b.start('P0_evidence')
        with self.assertRaises(ValueError): self.b.start('P1_software')
        self.clock.now += 1; self.b.finish('P0_evidence','complete')
        self.clock.now += 4
        p = self.b.start('P1_software')
        self.assertEqual(p['prestart_measured_charge_s'], 4)
        self.assertEqual(p['original_deadline_utc']-p['started_utc'],7196)
        self.assertEqual(self.b.remaining('P1_software'),7196)
    def test_BUD01_all_roles_and_unknown_schema_class_denied(self):
        self.advance('P1_software')
        with self.assertRaises(ValueError): self.b.admit_native('P1_software','model_tiny_probe','bad',100)
        with self.assertRaises(ValueError): self.b.admit_mutation('P1_software','workspace_bootstrap','bad')
        with self.assertRaises(ValueError): phase_spec({'schema':'future','phases':[]},'P0')
        bad=copy.deepcopy(self.envelope); bad['phases'][3]['native_operations'][0]['operation_class']='tiny'
        with self.assertRaises(ValueError): validate_budget_records(bad,[])
    def test_BUD01_frozen_counts_same_id_reconciliation_not_new_credit(self):
        self.advance('P3_model')
        one=self.b.admit_native('P3_model','model_load_probe','one',300,999)
        self.clock.now += 1
        self.assertEqual(one,self.b.admit_native('P3_model','model_load_probe','one',300,999))
        with self.assertRaises(ValueError): self.b.admit_native('P3_model','model_tiny_probe','one',300)
        self.b.record('P3_model',{'event':'native_terminal','operation_id':'one','terminal':True})
        self.b.admit_native('P3_model','model_load_probe','two',300)
        self.b.record('P3_model',{'event':'native_terminal','operation_id':'two','terminal':True})
        with self.assertRaises(ValueError): self.b.admit_native('P3_model','model_load_probe','three',300)
        with self.assertRaises(ValueError): self.b.admit_native('P3_model','model_tiny_probe','overcap',601)
    def test_BUD02_pending_unknown_stays_pending_and_blocks_new_id(self):
        self.advance('P3_model')
        self.b.admit_native('P3_model','model_load_probe','one',300)
        self.b.record('P3_model',{'event':'native_terminal','operation_id':'one','terminal':False})
        with self.assertRaisesRegex(ValueError,'pending'): self.b.admit_native('P3_model','model_load_probe','new_id',300)
        with self.assertRaisesRegex(ValueError,'incomplete'): self.b.finish('P3_model','complete')
        row=self.b.finish('P3_model','observation_pending')
        self.assertEqual(row['native_pending_count'],1)
        self.assertIsNone(row['native_elapsed_nested_s'])
        self.b.start('P4_fixed')
        with self.assertRaisesRegex(ValueError,'pending'): self.b.admit_native('P4_fixed','fixed_sha_trial','next',3000,bindings=self.bindings('P4_fixed','next'))
    def test_BUD02_clock_boot_mismatch_denies_no_wall_credit(self):
        self.advance('P3_model')
        other=ClosureBudget(self.root,self.clock,monotonic_clock=self.clock,domain=dict(DOMAIN,boot_id='reboot'))
        with self.assertRaisesRegex(ValueError,'Clock domain'): other.remaining('P3_model')
        with self.assertRaisesRegex(ValueError,'Clock domain'): other.admit_native('P3_model','model_load_probe','one',300)
    def test_BUD02_consumer_rejects_missing_phase_clock_domain(self):
        self.advance('P1_software')
        self.clock.now += 1
        self.b.finish('P1_software', 'complete')
        rows = self.b.events()
        for row in rows:
            if row.get('phase_id') == 'P1_software':
                row.pop('clock_domain', None)
        with self.assertRaisesRegex(ValueError, 'clock domain'):
            validate_budget_records(self.envelope, rows, envelope_sha256=self.b.envelope_sha256)
    def test_BUD01_monotonic_elapsed_not_utc_refund(self):
        utc=Clock(); mono=Clock()
        b=ClosureBudget(self.root,utc,monotonic_clock=mono,domain=DOMAIN)
        b.start('P0_evidence'); utc.now += 2; mono.now += 40
        self.assertEqual(b.remaining('P0_evidence'),860)
        end=b.finish('P0_evidence','complete')
        self.assertEqual(end['charged_s'],40)
        validate_budget_records(b.envelope,b.events(),envelope_sha256=b.envelope_sha256)
    def test_BUD01_publisher_tail_inside_cap_and_no_double_charge(self):
        p=self.advance('P5_publish'); self.clock.now=p['original_deadline_utc']-120
        end=self.b.finish('P5_publish','sealed_for_publication',publication_commit=True)
        self.assertEqual((end['measured_elapsed_s'],end['conservative_tail_charge_s'],end['charged_s']),(2280,120,2400))
        bad=self.b.events(); bad[-1]['charged_s']+=120
        with self.assertRaises(ValueError): validate_budget_records(self.envelope,bad,envelope_sha256=self.b.envelope_sha256)
    def test_BUD01_insufficient_tail_does_not_close(self):
        p=self.advance('P5_publish');self.clock.now=p['original_deadline_utc']-119
        with self.assertRaises(ValueError): self.b.finish('P5_publish','sealed',publication_commit=True)
        self.assertEqual(self.b.phases()['P5_publish']['status'],'active')
    def test_BUD01_skip_charges_actual_control_only(self):
        self.advance('P3_model'); self.clock.now+=2; self.b.finish('P3_model','blocked')
        with self.assertRaises(ValueError): self.b.skip('P4_fixed','',{})
        self.clock.now+=3
        row=self.b.skip('P4_fixed','model unresolved',{'model_receipt':'blocked'})
        self.assertEqual(row['charged_s'],3)
        self.b.start('P5_publish')
    def test_BUD01_native_and_mutation_are_distinct_bounded_permissions(self):
        self.advance('P2_resources')
        with self.assertRaises(ValueError): self.b.admit_native('P2_resources','model_load_probe','x',300)
        with self.assertRaises(ValueError): self.b.admit_mutation('P2_resources','workspace_bootstrap','x',121)
        row=self.b.admit_mutation('P2_resources','workspace_bootstrap','boot',120)
        self.assertEqual(row['event'],'mutation_admitted')
        with self.assertRaises(ValueError): self.b.admit_mutation('P2_resources','bounded_deployment','deploy',120)
        self.b.record('P2_resources',{'event':'mutation_terminal','operation_id':'boot','terminal':True,'native_executed':False})
        self.b.admit_mutation('P2_resources','bounded_deployment','deploy',120)
        with self.assertRaises(ValueError): self.b.record('P2_resources',{'event':'native_terminal','operation_id':'deploy','terminal':True})
    def test_BUD01_changed_policy_and_binding_rejected(self):
        atomic_json(self.root/'binding.json',{'protocol_id':self.envelope['protocol_id']})
        self.b=ClosureBudget(self.root,self.clock,monotonic_clock=self.clock,domain=DOMAIN)
        self.b.start('P0_evidence')
        atomic_json(self.root/'binding.json',{'protocol_id':'changed'})
        with self.assertRaises(ValueError): self.b.remaining('P0_evidence')
        with self.assertRaises(ValueError): ClosureBudget(self.root,self.clock,monotonic_clock=self.clock,domain=DOMAIN).phases()
    def test_BUD01_group_total_and_aggregate_bound_not_extra_credit(self):
        self.envelope['total_wall_cap_s']=200
        atomic_json(self.root/'envelope.json',self.envelope)
        self.b=ClosureBudget(self.root,self.clock,monotonic_clock=self.clock,domain=DOMAIN)
        self.advance('P3_model')
        row=self.b.admit_native('P3_model','model_load_probe','one',300)
        self.assertEqual(row['effective_deadline_utc'],1140)
        rows=self.b.events();rows[-1]['effective_deadline_utc']+=1;rows[-1]['effective_deadline_monotonic']+=1
        with self.assertRaisesRegex(ValueError,'group or total'):
            validate_budget_records(self.envelope,rows,envelope_sha256=self.b.envelope_sha256)
    def test_BUD01_bool_nan_negative_cost_and_direct_admission_rejected(self):
        self.advance('P3_model')
        for cap in (True,float('nan'),-1):
            with self.assertRaises(ValueError): self.b.admit_native('P3_model','model_load_probe','x',cap)
        with self.assertRaises(ValueError): self.b.record('P3_model',{'event':'native_admitted','kind':'model_load_probe'})
    def test_BUD01_terminal_cost_once_and_reconciliation_after_expiry(self):
        p=self.advance('P3_model'); self.b.admit_native('P3_model','model_tiny_probe','one',600)
        self.clock.now=p['original_deadline_utc']+1
        event={'event':'native_terminal','operation_id':'one','terminal':True,'native_executed':True,'native_elapsed_s':5,'cpu_user_plus_system_s':2}
        self.b.record('P3_model',event);self.b.record('P3_model',event)
        with self.assertRaises(ValueError): self.b.record('P3_model',dict(event,terminal=False))
        end=self.b.finish('P3_model','budget_exhausted')
        self.assertEqual((end['native_elapsed_nested_s'],end['cpu_user_plus_system_s'],end['overrun_s']),(5,2,1))
        bad=self.b.events();bad[-1]['native_elapsed_nested_s']=0
        with self.assertRaisesRegex(ValueError,'Nested actual cost'):
            validate_budget_records(self.envelope,bad,envelope_sha256=self.b.envelope_sha256)
        bad=self.b.events();bad[-1]['ended_utc']=float('nan')
        with self.assertRaises(ValueError):
            validate_budget_records(self.envelope,bad,envelope_sha256=self.b.envelope_sha256)
    def test_RND03_fixed_and_confirmation_1919_rejected(self):
        p=self.advance('P4_fixed');self.clock.now=p['original_deadline_utc']-1919
        with self.assertRaisesRegex(ValueError,'all reserves'):self.b.admit_native('P4_fixed','fixed_sha_trial','x',3000)
        self.clock.now=p['original_deadline_utc']-1920
        row=self.b.admit_native('P4_fixed','fixed_sha_trial','x',3000,bindings=self.bindings('P4_fixed','x'))
        self.assertEqual(row['effective_deadline_utc']-self.clock.now,1260)
    def test_RND03_search_1559_rejected_1560_exact(self):
        self.configure('random_budget.json');p=self.advance('R11_search')
        self.clock.now=p['original_deadline_utc']-1559
        with self.assertRaisesRegex(ValueError,'all reserves'):self.b.admit_native('R11_search','random_sha_trial','x',3000)
        self.clock.now=p['original_deadline_utc']-1560
        row=self.b.admit_native('R11_search','random_sha_trial','x',3000,bindings=self.bindings('R11_search','x'))
        self.assertEqual(row['effective_deadline_utc']-self.clock.now,1260)
    def test_RND03_confirm_1919_and_fresh_paid_controls(self):
        self.configure('random_budget.json');p=self.advance('R11_confirm')
        self.clock.now=p['original_deadline_utc']-1919
        with self.assertRaisesRegex(ValueError,'all reserves'):self.b.admit_native('R11_confirm','confirmation_sha_trial','x',3000)
        self.clock.now=p['original_deadline_utc']-1920
        row=self.b.admit_native('R11_confirm','confirmation_sha_trial','x',3000,bindings=self.bindings('R11_confirm','x'))
        self.assertEqual(row['effective_deadline_utc']-self.clock.now,1260)
        self.b.record('R11_confirm',{'event':'native_terminal','operation_id':'x','terminal':True})
        with self.assertRaises(ValueError):self.b.admit_native('R11_confirm','confirmation_sha_trial','second_best',3000)

if __name__=='__main__': unittest.main(verbosity=2)
