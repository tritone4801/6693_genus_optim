"""R5/C call-order and real blocked publisher tests, synthetic local premises only."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from genus_random import advance_handoff as h
from genus_random.cadpc_protocol import NATIVE,RANDOM,SOURCE_CONTRACTS
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from tests import test_advance_delivery as delivery_fixture
from tests.cadpc_fixture import a_return
from genus_random.advance_evidence import ref
ROOT=delivery_fixture.ROOT

class CadpcHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.parent=self.root/'parent';self.parent.mkdir();self.child=self.root/'child'
        (self.parent/'envelope.json').write_bytes((ROOT/'config/cadpc_r5/recovery_budget.json').read_bytes())
        self.child_policy=ROOT/'config/cadpc_r5/random_budget.json'
        ar=self.parent/'A_return.json';atomic_json(ar,a_return())
        self.binding={'task_contract':{'sha256':'c'*64},'proposal_precommit':{'sha256':SOURCE_CONTRACTS['proposal_precommit']['sha256']},
            'child_budget_policy':h._reference(self.child_policy),'repair_owner_return':ref(ar,self.parent)}
        atomic_json(self.parent/'binding.json',self.binding);self.b=ClosureBudget(self.parent)
        for p in self.b.envelope['phases']:
            self.b.start(p['phase_id'])
            if p['role']!='publication':self.b.finish(p['phase_id'],'synthetic_completed')
        self.claims=self.root/'claims.json';atomic_json(self.claims,{'software_fixture_only':True})
    def tearDown(self):h._RETURNS.clear();h._READY.clear()
    def publisher(self):
        end=self.b.finish('B4_publish','sealed_for_publication',publication_commit=True)
        transport=self.parent/'transport.zip';transport.write_bytes(b'SYNTHETIC_CALL_ORDER_ONLY')
        exchange=self.parent/'exchange.zip';exchange.write_bytes(b'SYNTHETIC_CALL_ORDER_ONLY')
        commit=self.parent/'transport_commit.json'
        atomic_json(commit,{'transport':{'sha256':h._digest(transport)},'tail_deadline_utc':end['ended_utc']+300})
        return dict(status='published',readiness_eligible=True,transport=str(transport),exchange=str(exchange),
            transport_commit=str(commit),tail_deadline_utc=end['ended_utc']+300,
            publication_owner={'repair_root':str(self.parent),'phase_id':'B4_publish'})
    def resource(self,budget):
        self.assertEqual(budget.active('R0_freeze')['role'],'readiness')
        self.assertEqual(budget.envelope['protocol_id'],RANDOM)
        p=budget.root/'resource.json';atomic_json(p,{'software_fixture_only':True})
        return {'admitted':True,'receipt':h._reference(p)}
    def ready(self,**kwargs):
        child=ClosureBudget(self.child)
        self.assertGreater(child._charge(child.active('R0_freeze')),0)
        out=Path(kwargs['out']);out.mkdir()
        result={'artifact_closure_valid':True,'readiness_admitted':True,'software_fixture_only':True}
        atomic_json(out/'audit.json',result)
        return result
    def test_actual_B_return_opens_and_charges_C_before_internal_R0(self):
        capability=h.invoke_publisher(self.publisher,operation_id='synthetic_B_publisher')
        with patch.object(h,'_readiness_subprocess',side_effect=self.ready):
            permit=h.start_child_readiness(capability,child_root=self.child,frozen_envelope=self.child_policy,
                frozen_binding=self.binding,required_claims=self.claims,technology_root=self.root,
                authorized=True,fresh_resource_check=self.resource)
        child=ClosureBudget(self.child);binding=json.loads(child.binding_path.read_text())
        self.assertEqual(child.phases()['R0_freeze']['status'],'readiness_passed')
        self.assertEqual(binding['aggregate_wall_cap_s'],60600)
        self.assertEqual(binding['parent_repair_charged_s'],100)
        self.assertEqual(binding['parent_native_charged_s'],sum(p['charged_s'] for p in self.b.phases().values()))
        self.assertEqual(h.claim_child_execution(permit,self.child)['budget_root'],str(self.child))

    def test_missing_or_tampered_raw_A_return_rejected_before_child(self):
        capability=h.invoke_publisher(self.publisher,operation_id='synthetic_B_missing_A')
        (self.parent/'A_return.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'byte identity'):
            h.start_child_readiness(capability,child_root=self.child,frozen_envelope=self.child_policy,
                frozen_binding=self.binding,required_claims=self.claims,technology_root=self.root,
                authorized=True,fresh_resource_check=self.resource)
        self.assertFalse(self.child.exists())


class CadpcBlockedPublicationTests(unittest.TestCase):
    def test_real_blocked_publication_uses_300_and_stays_science_blocked(self):
        fixture=delivery_fixture.AdvanceDeliveryTests();fixture.protocol=NATIVE;fixture.setUp()
        try:
            result=fixture.publish()
            self.assertEqual(result['status'],'published')
            self.assertEqual(result['conservative_tail_charge_s'],300)
            self.assertEqual(result['statuses']['overall_status'],'science_blocked')
            self.assertFalse(result['readiness_eligible'])
            owner=ClosureBudget(fixture.repair).phases()['B4_publish']
            self.assertEqual(owner['conservative_tail_charge_s'],300)
            self.assertLessEqual(owner['charged_s'],2400)
        finally:fixture.tearDown()


if __name__=='__main__':unittest.main(verbosity=2)
