"""DEL-10/RND-07 fixtures exercise real synchronous call/owner transitions only."""
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from genus_random import advance_handoff as h
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from tests.fixture_paths import TASKPACK

CONFIG=TASKPACK/'config'

class ActualReturnHandoff(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.parent=self.root/'parent';self.parent.mkdir()
        (self.parent/'envelope.json').write_bytes((CONFIG/'recovery_budget.json').read_bytes())
        self.binding={'task_contract':{'sha256':'c'*64},'proposal_precommit':{'sha256':'d'*64},
            'child_budget_policy':{'sha256':h._digest(CONFIG/'random_budget.json')}}
        atomic_json(self.parent/'binding.json',self.binding)
        self.b=ClosureBudget(self.parent)
        for phase in self.b.envelope['phases']:
            pid=phase['phase_id'];self.b.start(pid)
            if pid!='P5_publish':self.b.finish(pid,'fixture_complete')
        self.child=self.root/'child'
        self.claims=self.root/'claims.json';atomic_json(self.claims,{'fixture':True})
        self.callback_calls=0
    def tearDown(self):
        h._RETURNS.clear();h._READY.clear();self.temp.cleanup()
    def publisher(self, eligible=True):
        self.assertFalse(self.child.exists())
        terminal=self.b.finish('P5_publish','sealed_for_publication',publication_commit=True)
        deadline=terminal['ended_utc']+120
        transport=self.parent/'transport.zip';transport.write_bytes(b'fixture opaque transport; no semantic evidence claim')
        exchange=self.parent/'exchange.zip';exchange.write_bytes(b'fixture exchange')
        commit=self.parent/'transport_commit.json'
        atomic_json(commit,{'transport':{'sha256':h._digest(transport)},'tail_deadline_utc':deadline})
        return {'status':'published','readiness_eligible':eligible,'transport':str(transport),
            'exchange':str(exchange),'transport_commit':str(commit),'tail_deadline_utc':deadline,
            'publication_owner':{'phase_id':'P5_publish','repair_root':str(self.parent)}}
    def ready(self, **kwargs):
        self.callback_calls+=1
        child_budget=ClosureBudget(self.child)
        self.assertEqual(child_budget.active('R0_freeze')['role'],'readiness')
        self.assertEqual(kwargs['input_format'],'exchange')
        out=Path(kwargs['out']);out.mkdir()
        result={'artifact_closure_valid':True,'readiness_admitted':True,'fixture_only':True}
        atomic_json(out/'audit.json',result)
        return result
    def start(self, cap, **extra):
        readiness=extra.pop('readiness_check',self.ready)
        def resource(budget):
            path=budget.root/'resource_fixture.json'
            atomic_json(path,{'admitted':True,'fixture_only':True})
            return {'admitted':True,'fixture_only':True,'receipt':h._reference(path)}
        kwargs=dict(child_root=self.child,frozen_envelope=CONFIG/'random_budget.json',
            frozen_binding=self.binding,required_claims=self.claims,technology_root=self.root,
            authorized=True,fresh_resource_check=resource)
        kwargs.update(extra)
        with patch.object(h,'_readiness_subprocess',side_effect=readiness):
            return h.start_child_readiness(cap,**kwargs)
    def test_DEL10_RND07_no_boolean_saved_token_or_unobserved_return(self):
        for fake in (True,{'publisher_returned':True},h._PublisherReturn()):
            with self.assertRaisesRegex(ValueError,'Actual in-process'):self.start(fake)
        self.assertFalse(self.child.exists())
    def test_DEL10_publisher_exception_and_open_tail_no_child(self):
        def fail():raise RuntimeError('publisher still in failed tail')
        with self.assertRaises(RuntimeError):h.invoke_publisher(fail,operation_id='parent')
        self.assertFalse(self.child.exists())
        with self.assertRaises(ValueError):h.invoke_publisher(lambda:{'status':'sealed'},operation_id='unreturned')
    def test_RND07_blocked_parent_does_not_invent_R0(self):
        cap=h.invoke_publisher(lambda:self.publisher(False),operation_id='blocked')
        self.assertIsNone(self.start(cap))
        self.assertFalse(self.child.exists());self.assertEqual(self.callback_calls,0)
    def test_DEL10_actual_return_opens_budgeted_R0_then_one_live_execution(self):
        cap=h.invoke_publisher(self.publisher,operation_id='parent')
        result=h.publisher_result(cap)
        self.assertEqual(result['status'],'published')
        ready=self.start(cap)
        child=ClosureBudget(self.child);p=child.phases()['R0_freeze']
        self.assertEqual(p['status'],'readiness_passed')
        events=child.events()
        observed=next(r for r in events if r['event']=='parent_publisher_return_observed')
        self.assertLessEqual(observed['observed_return_utc'],p['started_utc'])
        self.assertAlmostEqual(p['original_deadline_utc'],observed['observed_return_utc']+600,places=4)
        self.assertEqual(observed['actual_return_kind'],'synchronous_function_return')
        verified=next(r for r in events if r['event']=='parent_handoff_verified')
        self.assertEqual(set(verified['references']),{'transport','transport_commit','exchange'})
        self.assertEqual(self.callback_calls,1)
        claimed=h.claim_child_execution(ready,self.child)
        self.assertEqual(claimed['budget_root'],str(self.child))
        with self.assertRaises(ValueError):h.claim_child_execution(ready,self.child)
        with self.assertRaises(ValueError):self.start(cap)
    def test_DEL10_readiness_failure_is_paid_terminal_no_execution_capability(self):
        cap=h.invoke_publisher(self.publisher,operation_id='parent')
        with self.assertRaisesRegex(ValueError,'did not pass'):
            self.start(cap,readiness_check=lambda **kwargs:{'artifact_closure_valid':True,'readiness_admitted':False})
        child=ClosureBudget(self.child)
        self.assertEqual(child.phases()['R0_freeze']['status'],'blocked')
        self.assertGreater(child.phases()['R0_freeze']['charged_s'],0)
        with self.assertRaises(ValueError):h.claim_child_execution({'readiness_admitted':True},self.child)
    def test_DEL10_exact_new_commit_missing_or_mismatched_rejects(self):
        cap=h.invoke_publisher(self.publisher,operation_id='parent')
        result=h.publisher_result(cap)
        atomic_json(result['transport_commit'],{'transport':{'sha256':'0'*64},'tail_deadline_utc':result['tail_deadline_utc']})
        with self.assertRaisesRegex(ValueError,'exact transport'):self.start(cap)
        self.assertEqual(ClosureBudget(self.child).phases()['R0_freeze']['status'],'blocked')
    def test_DEL10_changed_child_envelope_and_task_identity_rejected(self):
        cap=h.invoke_publisher(self.publisher,operation_id='parent')
        altered=self.root/'changed_budget.json'
        raw=json.loads((CONFIG/'random_budget.json').read_text());raw['total_wall_cap_s']+=1;atomic_json(altered,raw)
        with self.assertRaisesRegex(ValueError,'parent-frozen'):self.start(cap,frozen_envelope=altered)
        self.assertFalse(self.child.exists())
        with self.assertRaisesRegex(ValueError,'task_contract'):self.start(cap,frozen_binding={})
    def test_DEL10_fresh_resource_failure_never_authorizes_random(self):
        cap=h.invoke_publisher(self.publisher,operation_id='parent')
        with self.assertRaisesRegex(ValueError,'resource admission'):self.start(cap,fresh_resource_check=lambda b:{'admitted':False})
        self.assertEqual(ClosureBudget(self.child).phases()['R0_freeze']['status'],'blocked')
    def test_DEL10_process_boundary_cannot_import_live_return(self):
        cap=h.invoke_publisher(self.publisher,operation_id='parent')
        with patch.object(h,'_process',return_value={'pid':-1,'birth':'changed'}):
            with self.assertRaisesRegex(ValueError,'in-process'):self.start(cap)
        self.assertFalse(self.child.exists())

if __name__=='__main__':unittest.main(verbosity=2)
