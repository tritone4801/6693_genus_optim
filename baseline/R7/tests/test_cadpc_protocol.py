"""Exact new owners, legacy replay, and local deadline failures; no EDA."""
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from genus_random.cadpc_protocol import (REPAIR,NATIVE,RANDOM,PROTOCOLS,convert_plan,
    validate_envelope,publication_tail,SOURCE_CONTRACTS,repair_owner_charge,repair_cost_binding)
from genus_random.advance_evidence import ref
from tests.cadpc_fixture import a_return
from genus_random.closure_budget import ClosureBudget,phase_specs,validate_budget_records
from genus_random.deadlines import deadline_scope,check_deadline,tighten_deadline
from genus_random.ledger import atomic_json
from tests.fixture_paths import TASKPACK

ROOT=Path(__file__).resolve().parents[1]
DOMAIN={'platform':'linux','boot_id':'SYNTHETIC_BUDGET_ONLY','clock':'time.monotonic'}

class CadpcProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.clock=[1000.]
    def owner(self,protocol):
        envelope=convert_plan(ROOT/'plan',protocol)
        atomic_json(self.root/'envelope.json',envelope)
        return ClosureBudget(self.root,clock=lambda:self.clock[0],monotonic_clock=lambda:self.clock[0],domain=DOMAIN)
    def finish_to(self,budget,target):
        for p in budget.envelope['phases']:
            budget.start(p['phase_id'])
            if p['phase_id']==target:return
            self.clock[0]+=1;budget.finish(p['phase_id'],'synthetic_terminal')
        raise AssertionError(target)
    def test_exact_plan_conversion_and_preserved_source_bytes(self):
        before={r['file']:(ROOT/'plan/frozen'/r['file']).read_bytes() for r in SOURCE_CONTRACTS.values()}
        for protocol in PROTOCOLS:
            value=convert_plan(ROOT/'plan',protocol);self.assertEqual(value['source_contract_bindings'],SOURCE_CONTRACTS)
            self.assertEqual(validate_budget_records(value,[]),{})
        self.assertEqual(before,{name:(ROOT/'plan/frozen'/name).read_bytes() for name in before})
    def test_unknown_protocol_and_new_budget_mutations_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unknown'):convert_plan(ROOT/'plan','GENUS_ALLOW_ALL')
        value=convert_plan(ROOT/'plan',NATIVE)
        for mutation in [lambda x:x['phases'][2].update(wall_cap_s=16201),
                         lambda x:x['reserve_by_role_s'].update(publication_conservative_tail=301),
                         lambda x:x.update(bootstrap_cap_s=300),
                         lambda x:x['source_contract_bindings']['proposal_precommit'].update(sha256='0'*64)]:
            with self.subTest(mutation=mutation):
                changed=copy.deepcopy(value);mutation(changed)
                with self.assertRaisesRegex(ValueError,'differs'):phase_specs(changed)
    def test_A_has_no_native_or_publication_capability(self):
        budget=self.owner(REPAIR);budget.start('A_repair')
        with self.assertRaises(ValueError):budget.admit_native('A_repair','model_load_probe','illegal',300)
        with self.assertRaises(ValueError):budget.admit_mutation('A_repair','workspace_bootstrap','illegal')
        with self.assertRaisesRegex(ValueError,'checkpoint'):publication_tail(budget.envelope)
    def test_B_fixed_five_slots_and_full_child_allowance(self):
        budget=self.owner(NATIVE);self.finish_to(budget,'B3_fixed')
        self.assertEqual(budget.remaining('B3_fixed'),16200)
        self.assertEqual(budget.effective_child_cap('B3_fixed'),3000)
        self.assertEqual(budget.operation_policy('B3_fixed','fixed_sha_trial')['max_attempts'],5)
        self.assertEqual(budget.reserve_s('B3_fixed'),660)
    def test_new_publication_300_inside_2400_preseal2100(self):
        budget=self.owner(NATIVE);self.finish_to(budget,'B4_publish')
        self.assertEqual(budget.remaining('B4_publish'),2400)
        self.clock[0]+=2100
        value=budget.finish('B4_publish','sealed_for_publication',publication_commit=True)
        self.assertEqual(value['charged_s'],2400);self.assertEqual(value['conservative_tail_charge_s'],300)
        self.assertEqual(value['overrun_s'],0)
    def test_overdue_preseal_cannot_borrow_tail(self):
        budget=self.owner(NATIVE);self.finish_to(budget,'B4_publish');self.clock[0]+=2100.01
        with self.assertRaisesRegex(ValueError,'reserve'):budget.finish('B4_publish','sealed_for_publication',publication_commit=True)
    def test_C_opens_R0_before_readiness_and_never_borrows_seed_budget(self):
        budget=self.owner(RANDOM)
        with self.assertRaisesRegex(ValueError,'predecessor'):budget.start('R11_search')
        budget.start('R0_freeze');self.clock[0]+=1;budget.finish('R0_freeze','readiness_passed')
        budget.start('R11_search');self.assertEqual(budget.remaining('R11_search'),5700)
        self.clock[0]+=2;budget.finish('R11_search','synthetic_controls_only')
        budget.start('R11_confirm');self.assertEqual(budget.remaining('R11_confirm'),3900)
        self.assertEqual(budget.effective_child_cap('R11_confirm'),3000)
        self.assertEqual(budget.reserve_s('R11_confirm'),660)
    def test_old_R3_R4_tail_and_bootstrap_caps_unchanged(self):
        for path in [TASKPACK/'config/recovery_budget.json',
                     ROOT/'repair/continue_20261025_r4/taskpack/config/recovery_budget.json',
                     TASKPACK/'config/random_budget.json']:
            envelope=json.loads(path.read_text());self.assertEqual(publication_tail(envelope),120)
            self.assertEqual(validate_budget_records(envelope,[]),{})
        budget=self.owner(NATIVE);budget.start('B1_resources')
        with self.assertRaisesRegex(ValueError,'cap'):budget.admit_mutation('B1_resources','workspace_bootstrap','over',121)
    def test_blocking_local_work_is_interrupted_and_late_result_not_accepted(self):
        started=time.monotonic()
        with self.assertRaises(TimeoutError):
            with deadline_scope(time.time()+.1):time.sleep(5)
        self.assertLess(time.monotonic()-started,1.)
        check_deadline() # scope restored after failure
    def test_nested_deadline_cannot_extend_and_tail_tightening_is_effective(self):
        with self.assertRaises(TimeoutError):
            with deadline_scope(time.time()+.1):
                with deadline_scope(time.time()+10):time.sleep(5)
        with self.assertRaises(TimeoutError):
            with deadline_scope(time.time()+10):
                tighten_deadline(time.time()+.1);time.sleep(5)

    def test_A_charge_rederived_from_raw_monotonic_and_prestart(self):
        value=a_return();self.assertEqual(repair_owner_charge(value),100.)
        for key,value in [('charged_s',99.),('prestart_measured_charge_s',9.),('deadline_monotonic',7211.),
                          ('unused_s',7101.),('ended_monotonic',float('nan')),('status','active')]:
            changed=a_return();changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):repair_owner_charge(changed)

    def test_C_owner_rejects_missing_tampered_or_mismatched_A_charge(self):
        atomic_json(self.root/'envelope.json',convert_plan(ROOT/'plan',RANDOM))
        path=self.root/'parent_A_return.json';atomic_json(path,a_return())
        binding={'protocol_id':RANDOM,'repair_owner_return':ref(path,self.root),
            'aggregate_wall_cap_s':60600,'parent_native_charged_s':21600.,'parent_repair_charged_s':100.}
        self.assertEqual(repair_cost_binding(self.root,binding)['charged_s'],100.)
        atomic_json(self.root/'binding.json',binding)
        owner=ClosureBudget(self.root);owner.start('R0_freeze')
        path.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'byte identity'):owner.remaining('R0_freeze')
        atomic_json(path,a_return())
        for change in ({'parent_repair_charged_s':99.},{'repair_owner_return':None}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                repair_cost_binding(self.root,{**binding,**change})
        with self.assertRaisesRegex(ValueError,'independently replayed'):
            repair_cost_binding(self.root,binding,expected={'charged_s':100.,'sha256':'0'*64,'bytes':path.stat().st_size})


if __name__=='__main__':unittest.main(verbosity=2)
