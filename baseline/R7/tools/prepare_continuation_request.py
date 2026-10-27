"""Prepare one reviewable protocol change; this never authorizes or launches it."""
from pathlib import Path
import json,time
from genus_random.budget import Budget
from genus_random.ledger import atomic_json,PROTOCOL
from genus_random.remote import NATIVE_ROOT
ROOT=Path(__file__).resolve().parents[1]
SESSION='sha256_continuation_request_003'
ACTIVATION=1792777095.0  # observed goal.updatedAt at this continuation's first tool call

def start():
    phase=Budget(ROOT,clock=lambda:ACTIVATION).start_admission(SESSION)
    path=ROOT/'runs/admission/continuation_request_scope_003.json'
    scope={'phase_id':SESSION,'scope':'prepare_protocol_decision_only','started_utc':ACTIVATION,
        'activation_source':'observed goal.updatedAt','native_jobs_allowed':False,
        'original_diagnosis_deadline_utc':1792776070.0,'cumulative_budget_reset':False,
        'phase_deadline_utc':phase['deadline_utc']}
    if not path.exists():
        atomic_json(path,scope)
        Budget(ROOT).ledger.append({'event':'static_continuation_scope','protocol':PROTOCOL,**scope})
    Budget(ROOT).heartbeat(SESSION,owner='prepare_protocol_decision')
    return phase

def prepare():
    start()
    blocker=json.loads((ROOT/'runs/admission/blocker.json').read_text())
    if blocker.get('active') is not True:raise ValueError('Proposal applies only to the retained M1 stop')
    script=(ROOT/'flow/precision_readback.tcl').read_text()
    proposal={'schema':'sha256_protocol_continuation_proposal_v1','status':'awaiting_protocol_decision',
        'operation_id':'asap7_precision_continuation_001','host':'cadpc12.ee.columbia.edu','user':'sh4801',
        'argv':['/tools/cadence/GENUS/21.16/bin/genus','-no_gui','-batch','-files','{run_dir}/precision.tcl'],
        'environment':{'SHA_ROOT':NATIVE_ROOT,'SHA_OUT':'{run_dir}/native',
            'SHA_FIXTURE':NATIVE_ROOT+'/operations/asap7_discovery_002/native/discovery_fixture.v'},
        'input_text_files':{'precision.tcl':script},'max_wall_seconds':120,'max_allocated_cores':8,
        'concurrent_native_jobs':1,'synthesis_launch':False,'automatic_retry_allowed':False,
        'deadline_policy':'Bind after explicit protocol decision; min(client request creation + 120, active cumulative admission deadline - 60). Include SSH, startup, license wait, native tool, transfer and parsing. No qualification if the final receipt arrives after this central deadline. Never reuse the expired diagnosis deadline.',
        'old_diagnosis_deadline_utc':blocker['diagnosis_deadline_utc'],'old_diagnosis_unchanged':True,
        'nominal_command_load_pF':0.002572712,'representable_control_load_pF':0.002573,
        'expected_effective_load_fF':2.573,'native_qualification_claim':'numerical microprobe only; not full M1',
        'forbidden_steps':['syn_generic','syn_map','syn_opt','netlist export','database export','SHA256 PPA search'],
        'cumulative_admission_allowance_s':21600,'reset_used_costs':False,
        'success_followup':'Only after actual numerical readback qualifies, complete ordinary M1 smokes and all existing M3-M5 gates under remaining original allowances.',
        'failure_followup':'Retain raw failure and stop; no automatic retry.',
        'prepared_utc':time.time()}
    target=ROOT/'delivery/CONTINUATION_REQUEST_R3/proposed_job.json'
    if target.exists():raise ValueError('Preserve the original proposal instead of overwriting')
    atomic_json(target,proposal)
    print(json.dumps({'proposal':str(target),'status':proposal['status'],'native_jobs_launched':0}))

if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['--start-only']:start()
    else:prepare()
