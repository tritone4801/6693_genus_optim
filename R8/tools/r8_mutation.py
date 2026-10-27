"""Narrow B1/B2 adapter. No owner creation, phase opening or automatic retry.

Spec: phase, kind, operation_id, stage_cap_s, resource_context (R7-relative),
candidate_plan and selected_inputs references {path,sha256,bytes}, argv (Genus),
worker_argv (the bound identity wrapper followed by -- and the same Genus argv),
input_files {operation-relative-name: reference}, environment. A subsequent
probe additionally needs preceding_validation bound to the previous execution.
Every first raw load consumes a model_load_probe slot; raw success is not a
model qualification. Run only after root has activated the existing B owner.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from genus_random import remote
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from genus_random.native_admission import AdmissionDenied, validate_context
from r8_prepare_context import (NATIVE_ROOT, owner_binding, project_path,
                                read_reference, reference)

DEFAULT_OWNER = ROOT/'control/owner_r8'
CAPS = {'model_load_probe': (2, 300), 'model_tiny_probe': (1, 600)}

def live_context(path, budget, phase_id):
    ctx = json.loads(Path(path).read_bytes())
    phase = budget.active(phase_id)
    parent, _ = owner_binding(budget)
    if (ctx['owner_phase_id'] != phase_id or ctx['owner_phase_start'] != phase['started_utc']
            or ctx['owner_envelope_sha256'] != budget.envelope_sha256
            or ctx.get('repair_owner_return') != parent or ctx['canonical_root'] != NATIVE_ROOT):
        raise AdmissionDenied('Context differs from active B owner, original A return or R7 root')
    raw = budget.envelope_path.read_bytes().decode('utf-8')
    ctx.update(owner_protocol_id=budget.envelope['protocol_id'], owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=budget.envelope_sha256, owner_status='active',
        owner_role=budget.spec(phase_id)['role'], owner_checked_utc=time.time(),
        owner_deadline_utc=min(phase['original_deadline_utc'], time.time()+budget.remaining(phase_id)-budget.reserve_s(phase_id)))
    validate_context(ctx)
    return ctx


def mutate(context_path, manifest_path, owner=DEFAULT_OWNER, *, bootstrap=False):
    budget = ClosureBudget(owner)
    ctx = live_context(context_path, budget, 'R8_resources')
    manifest = json.loads(Path(manifest_path).read_bytes())
    kind = 'workspace_bootstrap' if bootstrap else 'bounded_deployment'
    if ctx['operation_class'] != kind:
        raise AdmissionDenied('Mutation context has a different operation class')
    op = manifest['operation_id']
    guard = budget.admit_mutation('R8_resources', kind, op, 120,
        bindings={'manifest': reference(manifest_path), 'parent_A_return': ctx['repair_owner_return']})
    ctx['owner_deadline_utc'] = min(ctx['owner_deadline_utc'], guard['effective_deadline_utc'])
    transport = remote.SSHTransport(ctx)
    try:
        if bootstrap:
            receipt = transport.bootstrap_workspace(manifest)
        else:
            contents = {}
            for row in manifest['files']:
                raw = project_path(row['source_path']).read_bytes()
                if len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
                    raise AdmissionDenied('Deployment source bytes changed')
                contents[row['path']] = raw.decode('utf-8')
            receipt = transport.deploy_bundle(manifest, contents)
    except remote.RemoteObservationPending as error:
        receipt = error.receipt
    except AdmissionDenied as error:
        receipt = dict(error.receipt, error=str(error))
        receipt.setdefault('terminal', True)
        receipt.setdefault('status', 'denied')
        receipt.setdefault('remote_writes', 0)
    destination = budget.root/'resources'/kind/op/'receipt.json'
    atomic_json(destination, receipt)
    budget.record('R8_resources', {'event': 'mutation_terminal', 'operation_id': op,
        'terminal': receipt.get('terminal') is True, 'status': receipt.get('status'),
        'remote_writes': receipt.get('remote_writes'), 'native_executed': False,
        'native_EDA_launches': 0, 'receipt': str(destination.relative_to(budget.root))})
    return receipt

