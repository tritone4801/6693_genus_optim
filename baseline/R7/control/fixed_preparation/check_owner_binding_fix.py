"""Validate a prospective record against the active owner, without appending it."""
from pathlib import Path
import json
import sys
import time

root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tools'),str(root/'src')]
import r7_fixed as adapter
from genus_random.closure_budget import ClosureBudget, validate_budget_records
from genus_random.ledger import digest

owner=root/'repair/native_20261026_r7'
budget=ClosureBudget(owner)
before=budget.ledger.path.read_bytes()
phase=budget.active('B3_fixed')
assert phase['started_utc']==1793038583.0655465
assert phase['original_deadline_utc']==1793054780.3403478
events=budget.events()
assert not any(r.get('phase_id')=='B3_fixed' and r.get('event') in {'native_admitted','fixed_worker_claimed'} for r in events)
preparation=json.loads((adapter.PREP/'preparation.json').read_bytes())
for ref in preparation['code']:adapter.read_reference(ref)
qualification=json.loads((root/'model_candidate/qualification_r7.json').read_bytes())
selected=json.loads(adapter.read_reference(preparation['selected_manifest']))
context=json.loads((owner/'b2_tiny001_context.json').read_bytes())
plan=adapter.trial_plan(preparation,qualification,selected,'MMM_1',context,budget)
assert plan['plan_sha256']==digest({k:v for k,v in plan.items() if k!='plan_sha256'})
remaining,reserve=budget.remaining('B3_fixed'),budget.reserve_s('B3_fixed')
now,mono=budget.clock(),budget.monotonic()
effective=min(3000,remaining-reserve)
candidate={'event':'native_admitted','kind':'fixed_sha_trial','operation_id':'r7_fixed_MMM_1','stage_cap_s':3000,
    'original_phase_deadline_utc':phase['original_deadline_utc'],'owner_phase_started_utc':phase['started_utc'],
    'role':budget.spec('B3_fixed')['role'],
    'effective_deadline_utc':min(now+effective,phase['original_deadline_utc']-reserve),
    'effective_deadline_monotonic':min(mono+effective,phase['original_deadline_monotonic']-reserve),
    'launch_counts_even_if_observation_uncertain':True,'bindings':plan,'phase_id':'B3_fixed',
    'observed_utc':now,'observed_monotonic':mono,'clock_domain':budget.domain,'envelope_sha256':budget.envelope_sha256}
validated=validate_budget_records(budget.envelope,events+[candidate],envelope_sha256=budget.envelope_sha256)
assert validated['B3_fixed']['status']=='active'
assert budget.ledger.path.read_bytes()==before
packet={'schema':'r7_complete_trial_binding_preview_v1','preview_only_not_admitted':True,
        'actual_active_owner':str(owner),'candidate':candidate,'validator':'genus_random.closure_budget.validate_budget_records',
        'validation_passed':True,'owner_ledger_unchanged':True,'native_EDA_launches':0,'remote_calls':0}
adapter.atomic_json(adapter.PREP/'owner_binding_candidate.json',packet)
receipt={'schema':'r7_fixed_software_checks_v1','ended_utc':time.time(),
    'checks':[{'check':'complete_trial_required_owner_model_experiment_input_plan_and_deadline_bindings','status':'pass'},
              {'check':'actual_active_B3_prospective_native_record_validate_budget_records','status':'pass'},
              {'check':'B3_original_start_deadline_and_ledger_unchanged_no_admission','status':'pass'}],
    'candidate_preview':adapter.reference(adapter.PREP/'owner_binding_candidate.json'),
    'prior_checks_preserved_not_rerun':adapter.reference(adapter.PREP/'before_owner_binding_fix/software_checks.json'),
    'preparation':adapter.reference(adapter.PREP/'preparation.json'),
    'root_cause':'R7 passed its initial lightweight plan as bindings but omitted the complete-trial owner/model/experiment/input/plan/deadline fields required before native_admitted can be recorded.',
    'native_EDA_launches':0,'remote_calls':0,'remote_writes':0,'owner_ledger_writes':0}
adapter.atomic_json(adapter.PREP/'software_checks.json',receipt)
print(json.dumps({'status':'pass','preparation':receipt['preparation'],'required_binding_fields':list(plan),
    'B3_started_utc':phase['started_utc'],'B3_deadline_utc':phase['original_deadline_utc'],'native_admitted':False}))
