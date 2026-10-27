"""Charge the resumed goal's static repairs without reopening native diagnosis."""
from pathlib import Path
import json,time
from genus_random.budget import Budget
from genus_random.ledger import atomic_json,PROTOCOL
ROOT=Path(__file__).resolve().parents[1]
# Observed goal.updatedAt on this automatic continuation, before resumed work.
activation=1792776551.0
session='sha256_static_continuation_002'
blocker=json.loads((ROOT/'runs/admission/blocker.json').read_text())
if blocker.get('active') is not True:raise ValueError('This continuation is restricted to the retained native blocker')
phase=Budget(ROOT,clock=lambda:activation).start_admission(session)
receipt={'phase_id':session,'scope':'static_integration_repairs_only','activation_source':'observed active goal.updatedAt',
    'started_utc':activation,'original_diagnosis_deadline_utc':blocker['diagnosis_deadline_utc'],
    'new_native_diagnosis_authorized':False,'native_jobs_allowed':False,'cumulative_allowance_reset':False,
    'original_admission_preserved':True,'phase_deadline_utc':phase['deadline_utc']}
path=ROOT/'runs/admission/static_continuation_002.json'
if path.exists():
    if json.loads(path.read_text())!=receipt:raise ValueError('Static continuation identity changed')
else:
    atomic_json(path,receipt)
    Budget(ROOT).ledger.append({'event':'static_continuation_scope','protocol':PROTOCOL,**receipt})
Budget(ROOT).heartbeat(session,owner='static_integration_repairs')
snapshot=Budget(ROOT).snapshot()
print(json.dumps({'phase_id':session,'deadline_utc':phase['deadline_utc'],'admission_charged_s':snapshot['admission_charged_s'],
    'native_jobs_allowed':False,'old_diagnosis_deadline_utc':blocker['diagnosis_deadline_utc']}))
