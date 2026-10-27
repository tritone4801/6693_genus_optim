"""Execute the one human-approved continuation, never extending the old window."""
from pathlib import Path
import argparse
import hashlib
import json
import time

from genus_random.budget import Budget
from genus_random.ledger import PROTOCOL, atomic_json
from genus_random.remote import RemoteRunner

ROOT = Path(__file__).resolve().parents[1]
SESSION = 'sha256_admission_continuation_004'
ACTIVATION = 1792777457.0  # last observed activation, conservatively before the UI reply
APPROVAL = ROOT / 'runs/admission/precision_continuation_approval_004.json'
EXECUTION = ROOT / 'runs/admission/precision_continuation_execution_004.json'
PROPOSAL = ROOT / 'delivery/CONTINUATION_REQUEST_R3/proposed_job.json'


def binding(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def prepare():
    phase = Budget(ROOT, clock=lambda: ACTIVATION).start_admission(SESSION)
    if phase['status'] != 'active':
        raise ValueError('The continuation phase is closed; never reopen it')
    path = ROOT / 'runs/admission/precision_continuation_scope_004.json'
    if not path.exists():
        scope = {'schema': 'sha256_precision_continuation_scope_v1', 'protocol': PROTOCOL,
            'session_id': SESSION, 'started_utc': ACTIVATION,
            'activation_source': 'observed goal.updatedAt before asynchronous human approval reply; conservative charge',
            'approved': True, 'human_answer': '新增一次 120 秒协议续行（推荐）',
            'human_question': 'M1 原来的 600 秒诊断窗口已结束。是否新增一次最多 120 秒的精度回读，保留原截止和全部成本、从剩余准入额度扣除，并在通过后按原计划继续？',
            'authorization_observed_utc': time.time(),
            'operation_id': 'asap7_precision_continuation_001', 'max_native_jobs': 1,
            'max_native_seconds': 120, 'automatic_retry_allowed': False,
            'old_diagnosis_deadline_utc': 1792776070.0, 'reset_used_costs': False,
            'proposal': binding(PROPOSAL), 'phase_deadline_utc': phase['deadline_utc']}
        atomic_json(path, scope)
        Budget(ROOT).ledger.append({'event': 'protocol_continuation_authorized', **scope})
    Budget(ROOT).heartbeat(SESSION, owner='approved_precision_preparation')
    snapshot = Budget(ROOT).snapshot()
    print(json.dumps({'phase_id': SESSION, 'admission_charged_s': snapshot['admission_charged_s'],
        'admission_remaining_s': snapshot['admission_remaining_s'], 'native_launches_this_script': 0}), flush=True)
    return phase


def run():
    phase = prepare()
    proposal = json.loads(PROPOSAL.read_text())
    script = ROOT / 'flow/precision_readback.tcl'
    fixture = ROOT / 'runs/remote/asap7_discovery_002/native/discovery_fixture.v'
    blocker = ROOT / 'runs/admission/blocker.json'
    if proposal['input_text_files'] != {'precision.tcl': script.read_text()}:
        raise ValueError('Prepared exact Tcl no longer matches the authorized proposal')
    if APPROVAL.exists():
        approval = json.loads(APPROVAL.read_text())
    else:
        now = time.time()
        approval = {'schema': 'sha256_precision_continuation_approval_v1', 'protocol': PROTOCOL,
            'operation_id': proposal['operation_id'], 'approved': True,
            'max_native_jobs': 1, 'max_native_seconds': 120, 'approved_utc': now,
            'deadline_utc': min(now + 120, phase['deadline_utc'] - 60), 'session_id': SESSION,
            'blocker': binding(blocker), 'script': binding(script), 'fixture': binding(fixture),
            'proposal': binding(PROPOSAL), 'scope': binding(ROOT / 'runs/admission/precision_continuation_scope_004.json'),
            'human_answer': '新增一次 120 秒协议续行（推荐）',
            'old_diagnosis_deadline_utc': 1792776070.0, 'reset_used_costs': False,
            'automatic_retry_allowed': False}
        atomic_json(APPROVAL, approval)
        Budget(ROOT).ledger.append({'event': 'precision_continuation_deadline_bound', **approval})
    print(json.dumps({'operation_id': proposal['operation_id'], 'deadline_utc': approval['deadline_utc']}), flush=True)
    execution = RemoteRunner(ROOT, poll_s=1, observe_timeout_s=180).run(
        proposal['operation_id'], proposal['argv'], proposal['input_text_files'], proposal['environment'],
        phase_deadline=approval['deadline_utc'] + 60, stage_cap_s=120, synthesis_launch=False)
    if not EXECUTION.exists():
        execution = {**execution, 'received_utc': time.time()}
        atomic_json(EXECUTION, execution)
    else:
        execution = json.loads(EXECUTION.read_text())
    from genus_random.precision_continuation import write_resolution
    resolution = write_resolution(ROOT, EXECUTION, APPROVAL)
    Budget(ROOT).heartbeat(SESSION, owner='precision_numerical_readback_resolved')
    print(json.dumps(resolution), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    prepare() if args.prepare_only else run()
