"""A fixed archived configuration under a new, already active budget owner.

The parent ledger is read-only. Engine/RemoteRunner run in a separate Python
process so their original module-level remote paths cannot leak between jobs.
No proposal generator or Campaign.reproduce phase guard is changed here.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import time
import uuid

from .closure_budget import ClosureBudget
from .ledger import FileLock, Ledger, atomic_json, canonical_json, digest

SCHEMA = "fixed_reproduction_v2"
QUALIFIED = {"qualified_equivalent", "qualified_revised"}
EFFORTS = ("syn_generic_effort", "syn_map_effort", "syn_opt_effort")


def _sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _read(value):
    if isinstance(value, dict):
        return deepcopy(value), Path.cwd()
    path = Path(value).resolve()
    return json.loads(path.read_text(encoding="utf-8")), path.parent


def _number(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or value <= minimum:
        raise ValueError("Invalid " + name)
    return float(value)


def _path(value, base):
    path = Path(value)
    return (path if path.is_absolute() else base / path).resolve()


def _reference(row, base):
    if not isinstance(row, dict) or not {"path", "sha256"} <= set(row):
        raise ValueError("An immutable path and sha256 reference is required")
    path = _path(row["path"], base)
    if not path.is_file() or _sha(path) != row["sha256"]:
        raise ValueError("Missing or changed immutable input: " + str(path))
    return {"path": str(path), "sha256": row["sha256"]}


def _json_reference(row, base):
    ref = _reference(row, base)
    return json.loads(Path(ref["path"]).read_text(encoding="utf-8")), ref


def _target(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value or not path.parts:
        raise ValueError("Prepared input target must be artifact-relative")
    return path.as_posix()


def _required_inputs():
    from .engine import RTL, LIBS, LEFS, QRC
    return ({"vendor/tutorial_genus/sources/" + p for p in RTL}
            | {"vendor/tutorial_genus/lib/" + p for p in LIBS}
            | {"vendor/tutorial_genus/" + p for p in LEFS}
            | {"vendor/tutorial_genus/" + QRC, "flow/synthesize.tcl",
               "flow/prove_template.do", "flow/prove_sha_state_mapping.do",
               "src/genus_random/preservation.py", "tools/remote_operation.py"})


def _owner_check(owner, phase, now=None, reproduction_id=None):
    now = time.time() if now is None else now
    if owner.get('schema') == 'scientific_trial_owner_v3':
        budget = ClosureBudget(owner['budget_root'])
        if _sha(budget.root/'envelope.json') != owner['envelope_sha256']:
            raise ValueError('Owner budget envelope changed')
        row = budget.active(phase)
        if row['started_utc'] != owner['owner_phase_started_utc']:
            raise ValueError('Owner phase identity changed')
        if budget.spec(phase)['role'] not in ('fixed_validation', 'search', 'confirmation'):
            raise ValueError('Owner role cannot run full SHA trials')
        events = budget.events()
        terminal = {e['operation_id'] for e in events if e.get('event') == 'native_terminal' and e.get('terminal') is True}
        pending = [e['operation_id'] for e in events if e.get('event') == 'native_admitted'
                   and e['operation_id'] not in terminal and e['operation_id'] != reproduction_id]
        if pending: raise ValueError('Previous complete trial needs terminal reconciliation')
        rows = [e for e in events if e.get('event') == 'fixed_reproduction_admitted' and e.get('phase_id') == phase]
        if any(e['owner_budget_digest'] != digest(owner) for e in rows):
            raise ValueError('Owner document changed; no additional credit')
        return budget, row, max(0, budget.remaining(phase)-budget.reserve_s(phase)), rows
    if owner.get("schema") != "fixed_reproduction_owner_v2":
        raise ValueError("Explicit new owner budget schema required")
    budget = ClosureBudget(owner["budget_root"], clock=lambda: now)
    if _sha(budget.root / "envelope.json") != owner["envelope_sha256"]:
        raise ValueError("Owner budget envelope changed")
    row = budget.active(phase)
    if budget.spec(phase)['role'] != 'fixed_validation':
        raise ValueError('Only the frozen fixed_validation owner role may run full trials')
    if row["started_utc"] != owner["owner_phase_started_utc"]:
        raise ValueError("Owner phase identity changed; old phase cannot be reopened")
    cleanup = _number(owner["cleanup_reserve_s"], "cleanup reserve")
    final_checks = _number(owner["final_checks_reserve_s"], "final check reserve")
    if cleanup < budget.envelope['reserves_s']['S4_fixed_cleanup'] or final_checks < budget.envelope['reserves_s']['S4_fixed_final_checks']:
        raise ValueError("Owner must preserve 600 final-check and 60 cleanup seconds")
    reserve = cleanup + final_checks
    limit = owner["max_reproductions"]
    if type(limit) is not int or not 1 <= limit <= budget.spec(phase)['native_operations']['complete_fixed_trial']['max_launches']:
        raise ValueError("Explicit bounded reproduction launch limit required")
    rows = [r for r in budget.events() if r.get("event") == "fixed_reproduction_admitted" and r.get("phase_id") == phase]
    if any(r["owner_budget_digest"] != digest(owner) for r in rows):
        raise ValueError("An owner cannot obtain new credit by changing its budget document")
    events = budget.events()
    terminal = {r["operation_id"] for r in events if r.get("event") == "native_terminal"
                and r.get("terminal") is True and r.get("phase_id") == phase}
    pending = [r["operation_id"] for r in events if r.get("event") == "native_admitted"
               and r.get("phase_id") == phase and r.get("kind") == "complete_fixed_trial"
               and r["operation_id"] != reproduction_id and r["operation_id"] not in terminal]
    if pending:
        raise ValueError("Previous complete trial needs terminal reconciliation: " + ", ".join(pending))
    return budget, row, max(0.0, budget.remaining(phase) - reserve), rows


def _science_request(plan):
    """Called before preparation, final admission and worker claim/heartbeat."""
    from .science_validation import (_load, _context, science_binding,
                                    validate_fixed_evidence, next_random_action)
    root = Path(plan['science_root']); selected = plan['selection']
    ctx = selected['science_context']; lock = selected['plan_lock']
    context = _load(root, ctx)
    if context.get('plan_lock') != lock:
        raise ValueError('Selected sequence/proposal lock differs from science context')
    budget, phase, _, _ = _owner_check(plan['owner'], plan['owner_phase'], reproduction_id=plan.get('reproduction_id'))
    history = selected.get('prior_receipts', [])
    receipts = [_load(root, ref, context.get('path_mappings')) for ref in history]
    actual = {r.get('reproduction_id') for r in receipts}
    prior = {e['operation_id'] for e in budget.events() if e.get('event') == 'native_admitted'
             and e.get('kind') in {'fixed_sha_trial','fresh_control_sha_trial','random_sha_trial','confirmation_sha_trial'}
             and e['operation_id'] != plan.get('reproduction_id')}
    if None in actual or len(actual) != len(receipts) or actual != prior:
        raise ValueError('Science history omits/reuses an actual admission; no failure deletion or retry')
    if budget.spec(plan['owner_phase'])['role'] == 'fixed_validation':
        state = validate_fixed_evidence(root, ctx, lock, history)
        if state['action'] != 'next':
            raise ValueError('Fixed sequence cannot launch: '+str(state.get('reason',state['action'])))
        from .science_validation import SLOTS, MMM
        index = state['next_index'];slot = state['next_slot']
        cfg = SLOTS[index][1] if slot != 'MMM_gap' else MMM
        next_action = dict(slot=slot,index=index,configuration=cfg,seed=None,
            role='baseline_reference' if index<3 else 'strong_control_observation' if index==3 else 'historical_representative_observation')
        operation_class = 'fixed_sha_trial'
    else:
        next_action = next_random_action(root, ctx, lock, history, seed=selected['seed'],
                                        phase_role=budget.spec(plan['owner_phase'])['role'])
        if next_action['action'] != 'next':
            raise ValueError('Random sequence cannot launch: '+str(next_action.get('reason')))
        operation_class = {'fresh_control':'fresh_control_sha_trial','random':'random_sha_trial','confirmation':'confirmation_sha_trial'}[next_action['role']]
    for key in ('slot','role','index','seed','configuration'):
        if selected.get(key) != next_action[key]:
            raise ValueError('Requested scientific slot/configuration/order differs: '+key)
    binding = science_binding(root, ctx, slot=selected['slot'],role=selected['role'],index=selected['index'],seed=selected.get('seed'))
    if plan.get('science_binding') is not None and plan['science_binding'] != binding:
        raise ValueError('Scientific plan identity changed')
    return operation_class, binding


def _prepare_v3(selected, sb, env, eb, owner, owner_phase, budget_s, started):
    from .science_validation import _context
    if owner.get('schema') != 'scientific_trial_owner_v3' or env.get('schema') != 'fixed_reproduction_environment_v1':
        raise ValueError('Explicit v3 scientific owner and prepared environment required')
    science_root = str(_path(selected['science_root'], sb))
    ctx_ref = _reference(selected['science_context'], sb)
    context = json.loads(Path(ctx_ref['path']).read_text())
    root, _, contract, _, _, input_hash, mappings = _context(science_root, context)
    contract_ref = _reference(context['physical_contract'], root)
    if owner.get('model_id') != contract['model_id'] or owner.get('experiment_id') != contract['experiment_id']:
        raise ValueError('Owner belongs to another model/experiment')
    guards = [ctx_ref, contract_ref, _reference(context['baseline_contract'],root)]
    selected = deepcopy(selected); selected['science_context'] = ctx_ref
    selected['plan_lock'] = _reference(selected['plan_lock'], root)
    selected['prior_receipts'] = [_reference(ref,root) for ref in selected.get('prior_receipts',[])]
    guards += [selected['plan_lock'], *selected['prior_receipts']]
    inputs = [{'target':_target(r['target']),**_reference(r,root),
        **({'technology_role':r['technology_role']} if 'technology_role' in r else {})} for r in contract['inputs']]
    if len({r['target'] for r in inputs}) != len(inputs) or not _required_inputs() <= {r['target'] for r in inputs}:
        raise ValueError('Complete original Engine input closure required')
    resource = env.get('resource_admission_context',{})
    if not env.get('canonical_root') or resource.get('canonical_root') != env['canonical_root']:
        raise ValueError('Prepared workspace resource identity missing')
    native = str(PurePosixPath(env['native_root']))
    if '..' in PurePosixPath(native).parts or not native.startswith('/'):
        raise ValueError('Canonical authorized workspace required, no old hard-coded root prefix')
    prepared, prepared_ref = _json_reference(env['prepared_environment'],eb)
    for key,value in {'canonical_root':env['canonical_root'],'native_root':native,'model_id':contract['model_id'],
                      'input_set_sha256':input_hash,'tools':contract['tools'],'host':env['host'],'user':env['user']}.items():
        if prepared.get(key) != value:
            raise ValueError('Prepared environment differs: '+key)
    guards += [prepared_ref, _reference(contract['qualification'],root)]
    from .prepared_inputs import validate_prepared_inputs
    from .contracts import _path as resolve_native
    if contract.get('model_setup') is not None:
        contract=deepcopy(contract)
        for key in ('loading_script','layer_map'):
            reference=contract['model_setup'][key]
            if reference is not None:
                reference['path']=str(resolve_native(reference['path'],root,mappings))
    native_inventory=validate_prepared_inputs(root,env,inputs,contract['tools'],path_mappings=mappings)
    if context['protocol_id'] in {'SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5','GENUS_ASAP7_SHA256_RANDOM_V2_CADPC_R1'}:
        from .technology_identity import technology_input_identity,model_setup_identity
        resolve=lambda r:resolve_native(r['path'],root,mappings)
        technology=technology_input_identity(inputs,resolve=resolve,load_order=contract['profile_load_order'])
        if technology['technology_input_sha256']!=contract['technology_input_sha256']:
            raise ValueError('Prepared trial technology differs from qualified physical model')
        if contract.get('model_setup') is not None:
            setup=model_setup_identity(contract['model_setup'],resolve=resolve,
                technology_input_sha256=technology['technology_input_sha256'])
            if (setup['model_setup_sha256']!=contract['model_setup_sha256']
                    or native_inventory.get('technology_input_sha256')!=technology['technology_input_sha256']
                    or native_inventory.get('model_setup_sha256')!=setup['model_setup_sha256']):
                raise ValueError('Prepared worker lacks actual v4 qualified technology/setup association')
        elif contract['technology_status']=='qualified_revised':
            raise ValueError('Revised R5 native trial requires explicit bound model setup')
    for item,native_row in zip([x for x in inputs if x['target'].startswith('vendor/')],native_inventory['native_rows']):
        resolved=resolve_native(native_row['path'],root,mappings)
        if _sha(resolved)!=item['sha256']:
            raise ValueError('External input has no exact local/offline resolver: '+native_row['path'])
        item['native_source']=native_row['path']
    guards += [_reference(native_inventory['raw_stdout'],root),_reference(native_inventory['execution'],root)]
    before_owner_check = time.time()
    budget, phase, remaining, rows = _owner_check(owner,owner_phase)
    from .contracts import _path as _science_path
    if (_science_path(context.get('budget_root',''),root,mappings).resolve()!=budget.root
            or context.get('budget_envelope_sha256')!=budget.envelope_sha256):
        raise ValueError('Science context belongs to another actual owner budget')
    plan = {'schema':'scientific_trial_plan_v3','selection':selected,'environment':env,'owner':owner,
        'owner_phase':owner_phase,'contract':contract,'inputs':inputs,'guards':guards,'science_root':science_root,
        'input_set_sha256':input_hash,'created_utc':started,'bound_contract':contract_ref,
        'bound_prepared_environment':prepared_ref,'executor_source_bindings':[{'path':str(p.resolve()),'sha256':_sha(p)} for p in sorted(Path(__file__).parent.glob('*.py'))],
        'comparison_scope':'same_frozen_model_and_constraints','accounting_basis':'native costs nested once in owner wall'}
    operation_class,binding = _science_request(plan)
    rule = budget.operation_policy(owner_phase,operation_class)
    child_deadline = min(started+min(_number(budget_s,'child cap'),rule['wall_cap_s']),
        before_owner_check+remaining,phase['original_deadline_utc']-budget.reserve_s(owner_phase))
    cap = child_deadline-started
    minimum = budget.envelope['native_trial']['minimum_child_execution_allowance_s']
    execution_deadline = child_deadline-60
    if execution_deadline-time.time() < minimum:
        raise ValueError('Insufficient complete child execution allowance after owner/child reserves')
    stage_caps = {'synthesis':budget.envelope['native_trial']['synthesis_cap_s'],
                  'proof':budget.envelope['native_trial']['proof_cap_s']}
    for key,stage in [('synthesis_timeout_s','synthesis'),('proof_timeout_s','proof')]:
        if contract['stage_caps'][key] > stage_caps[stage]:
            raise ValueError('Stage cap exceeds frozen v3 policy')
    plan.update(operation_class=operation_class,science_binding=binding,
        requested_child_cap_s=cap,child_deadline_utc=child_deadline,execution_deadline_utc=execution_deadline,
        externally_requested_child_cap_s=budget_s,minimum_execution_allowance_s=minimum,
        branch_complete_trial_limit=rule['max_attempts'])
    return plan


def _prepare(selection, environment, owner_budget, owner_phase, budget_s):
    started = time.time()
    selected, sb = _read(selection)
    env, eb = _read(environment)
    owner, ob = _read(owner_budget)
    owner["budget_root"] = str(_path(owner["budget_root"], ob))
    if selected.get('schema') == 'scientific_trial_selection_v3':
        return _prepare_v3(selected, sb, env, eb, owner, owner_phase, budget_s, started)
    raise ValueError('Legacy fixed selection is read-only; use explicit v3 science context for new execution')
    # Retained below solely as a historical implementation reference. Current
    # callers cannot reach its v2 planning/admission path.
    if selected.get("schema") != "fixed_reproduction_selection_v1" or env.get("schema") != "fixed_reproduction_environment_v1":
        raise ValueError("Explicit fixed selection and environment schemas required")
    trial, trial_ref = _json_reference(selected["trial"], sb)
    contract, contract_ref = _json_reference(selected["physical_contract"], sb)
    if contract.get("schema") != "fixed_physical_contract_v1":
        raise ValueError("Explicit qualified physical contract required")
    if selected["run_id"] != trial.get("run_id") or selected["configuration"] != trial.get("configuration"):
        raise ValueError("Fixed selection differs from the existing trial")
    config = selected["configuration"]
    if set(config) != set(EFFORTS) or any(config[k] not in contract["configuration_domain"][k] for k in EFFORTS):
        raise ValueError("Selected existing configuration is outside the frozen domain")
    for key in ("parent_study_id", "experiment_id", "model_id"):
        if not contract.get(key) or owner.get(key) != contract[key]:
            raise ValueError("Owner/physical contract identity differs: " + key)
    if trial.get("experiment_hash") != selected["parent_experiment_hash"]:
        raise ValueError("Historical trial experiment binding differs")
    status = contract.get("technology_status")
    if status not in QUALIFIED:
        raise ValueError("Unqualified physical model cannot be planned or executed")
    branch_limit = 1 if status == "qualified_equivalent" else 5
    if owner["max_reproductions"] > branch_limit:
        raise ValueError("Owner launch limit exceeds the qualified branch allocation")
    qualification, qualification_ref = _json_reference(contract["qualification"], Path(contract_ref["path"]).parent)
    if qualification.get("physical_status") != status or qualification.get("model_id") != contract["model_id"]:
        raise ValueError("Physical qualification does not certify this model")
    if status == "qualified_equivalent" and contract["experiment_id"] != selected["parent_experiment_hash"]:
        raise ValueError("Equivalent reproduction must retain the parent experiment identity")
    if status == 'qualified_equivalent' and not selected.get('missing_evidence_obligation'):
        raise ValueError('Equivalent branch defaults to zero trials; explicit missing evidence obligation required')
    if status == "qualified_revised" and contract["experiment_id"] == selected["parent_experiment_hash"]:
        raise ValueError("Changed physical model requires a separate experiment identity")
    cb = Path(contract_ref["path"]).parent
    guards = [_reference(selected["parent_ledger"], sb), trial_ref, contract_ref, qualification_ref]
    if not selected.get("source_guards"):
        raise ValueError("Immutable historical source guards are required")
    guards += [_reference(ref, sb) for ref in selected["source_guards"]]
    inputs = []
    for row in contract["inputs"]:
        inputs.append({"target": _target(row["target"]), **_reference(row, cb)})
    targets = [r["target"] for r in inputs]
    if len(targets) != len(set(targets)) or not _required_inputs() <= set(targets):
        raise ValueError("Complete, unique fixed Engine input set required")
    semantic_inputs = [{"target": r["target"], "sha256": r["sha256"]} for r in inputs]
    input_hash = digest(semantic_inputs)
    if qualification.get("input_set_sha256") != input_hash:
        raise ValueError("Qualification input identities differ")
    if env.get("model_id") != contract["model_id"] or env.get("input_set_sha256") != input_hash or env.get("tools") != contract["tools"]:
        raise ValueError("Environment differs from the physical contract")
    from . import engine, remote, preservation
    expected = {"genus": (engine.GENUS, "21.16-s062_1"), "conformal": (preservation.TOOL, preservation.BUILD),
                "python": (remote.NATIVE_PYTHON, None)}
    for name, (executable, build) in expected.items():
        tool = contract["tools"][name]
        if tool["executable"] != executable or (build and tool["build"] != build) or not re.fullmatch(r"[0-9a-f]{64}", tool["sha256"]):
            raise ValueError("Adapter does not support changed tool identity: " + name)
    native = str(PurePosixPath(env["native_root"]))
    prefix = "/user/stud/fall25/sh4801/codex-runs/"
    if (not native.startswith(prefix) or native == remote.NATIVE_ROOT or ".." in PurePosixPath(native).parts
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", native[len(prefix):])):
        raise ValueError("A distinct, prepared authorized native workspace is required")
    if env.get("host") != remote.HOST or env.get("user") != remote.USER:
        raise ValueError("Recorded remote authority differs")
    prepared, prepared_ref = _json_reference(env["prepared_environment"], eb)
    resource_context=env.get('resource_admission_context')
    if not isinstance(resource_context,dict) or not env.get('canonical_root') or prepared.get('canonical_root')!=env['canonical_root'] or resource_context.get('canonical_root')!=env['canonical_root']:
        raise ValueError('Prepared native alias and resource context must bind one canonical workspace')
    for key, value in {"native_root": native, "host": remote.HOST, "user": remote.USER,
                       "input_set_sha256": input_hash, "tools": contract["tools"]}.items():
        if prepared.get(key) != value:
            raise ValueError("Prepared environment receipt differs: " + key)
    guards.append(prepared_ref)
    executor_sources = [{"path": str(path.resolve()), "sha256": _sha(path)}
                        for path in sorted(Path(__file__).parent.glob("*.py"))]
    cap = _number(budget_s, "child cap")
    minimum = _number(contract["minimum_complete_trial_s"], "complete reference allowance")
    for key in ("period_s", "output_load_F"):
        _number(contract[key], key)
    for key in ("synthesis_timeout_s", "proof_timeout_s"):
        _number(contract["stage_caps"][key], key)
    budget, phase, remaining, rows = _owner_check(owner, owner_phase)
    if cap > budget.envelope['phase_specs'][owner_phase]['native_operations']['complete_fixed_trial']['child_cap_s']:
        raise ValueError('Child cap exceeds frozen complete-trial maximum')
    externally_requested_cap = cap
    cap = min(cap, remaining + (time.time()-started))
    minimum = max(minimum, budget.envelope['fixed_trial_min_execution_allowance_s'])
    for key, policy_key in [('synthesis_timeout_s','synthesis'),('proof_timeout_s','proof')]:
        if contract['stage_caps'][key] > budget.envelope['stage_caps_s'][policy_key]:
            raise ValueError('Stage cap exceeds frozen recovery policy')
    complete_trials = [r for r in budget.events() if r.get("event") == "native_admitted"
                       and r.get("phase_id") == owner_phase and r.get("kind") == "complete_fixed_trial"]
    if len(complete_trials) >= branch_limit:
        raise ValueError("Qualified branch complete-trial allowance exhausted")
    if len(rows) >= owner["max_reproductions"]:
        raise ValueError("Owner reproduction launch allowance exhausted")
    now = time.time()
    effective = min(cap - 60 - (now - started), remaining - 60)
    if effective < minimum:
        raise ValueError("Insufficient child/owner/global allowance after cleanup reserve")
    return {"schema": SCHEMA, "selection": selected, "environment": env, "owner": owner,
            "owner_phase": owner_phase, "contract": contract, "inputs": inputs,
            "guards": guards, "input_set_sha256": input_hash, "created_utc": started,
            "executor_source_bindings": executor_sources,
            "bound_contract": contract_ref, "bound_trial": trial_ref,
            "bound_prepared_environment": prepared_ref,
            "requested_child_cap_s": cap, "child_deadline_utc": started + cap,
            "externally_requested_child_cap_s": externally_requested_cap,
            "minimum_execution_allowance_s": minimum,
            "execution_deadline_utc": min(now + effective, phase["original_deadline_utc"] - owner["cleanup_reserve_s"] - owner["final_checks_reserve_s"] - 60),
            "accounting_basis": "child_breakdown_nested_in_owner_wall_time_not_additional_credit",
            "branch_complete_trial_limit": branch_limit,
            "comparison_scope": "strict_original_contract" if status == "qualified_equivalent" else "new_contract_fixed_configuration_comparison"}


def _check_guards(plan):
    if plan.get('plan_sha256') != _plan_digest(plan):
        raise ValueError('Full worker plan hash changed')
    for ref in plan["guards"] + plan["executor_source_bindings"]:
        _reference(ref, Path.cwd())
    for row in plan["inputs"]:
        if _sha(Path(plan["run_dir"]) / row["target"]) != row["sha256"]:
            raise ValueError("Staged fixed input changed: " + row["target"])
    contract = json.loads(Path(plan["bound_contract"]["path"]).read_text())
    if contract != plan["contract"] or contract["technology_status"] not in QUALIFIED:
        raise ValueError("Worker physical contract differs from its immutable authority")
    if plan.get('schema') == 'scientific_trial_plan_v3':
        _science_request(plan)
    else:
        trial = json.loads(Path(plan["bound_trial"]["path"]).read_text())
        if (trial["configuration"] != plan["selection"]["configuration"]
                or trial["run_id"] != plan["selection"]["run_id"]):
            raise ValueError("Worker selection differs from the immutable historical trial")
    prepared = json.loads(Path(plan["bound_prepared_environment"]["path"]).read_text())
    for key in ("native_root", "canonical_root", "host", "user", "input_set_sha256", "tools"):
        if prepared[key] != plan["environment"][key]:
            raise ValueError("Worker environment differs from its prepared authority")
    if (plan["execution_deadline_utc"] > plan["child_deadline_utc"] - 60 + 1e-6
            or abs(plan["child_deadline_utc"] - plan["created_utc"] - plan["requested_child_cap_s"]) > 1e-6):
        raise ValueError("Worker cannot extend its original child cap")


def _plan_digest(plan):
    return digest({key:value for key,value in plan.items() if key!='plan_sha256'})


def _admission_bindings(plan):
    binding = {'reproduction_id':plan['reproduction_id'],'plan_sha256':plan['plan_sha256'],
        'owner_phase_id':plan['owner_phase'],'owner_phase_start':plan['owner']['owner_phase_started_utc'],
        'owner_envelope_sha256':plan['owner']['envelope_sha256'],
        'model_id':plan['contract']['model_id'],'experiment_id':plan['contract']['experiment_id'],
        'execution_deadline_utc':plan['execution_deadline_utc'],'child_deadline_utc':plan['child_deadline_utc'],
        'input_set_sha256':plan['input_set_sha256']}
    if plan.get('science_binding'):
        binding.update(science_binding=plan['science_binding'],operation_class=plan['operation_class'])
    return binding


def _worker_identity():
    if sys.platform!='linux':raise ValueError('Worker identity requires the prepared Linux/WSL process')
    return {'pid':os.getpid(),'birth':Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
            'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}


def _claim_worker(plan):
    if plan.get('plan_only') or plan.get('plan_sha256')!=_plan_digest(plan):raise ValueError('Missing or changed executable plan')
    directory=Path(plan['owner']['budget_root'])
    with FileLock(directory/'.worker_admission.lock'):
        if plan.get('schema') == 'scientific_trial_plan_v3': _science_request(plan)
        budget,_,remaining,_=_owner_check(plan['owner'],plan['owner_phase'],reproduction_id=plan['reproduction_id'])
        if remaining<=60 or time.time()>=plan['execution_deadline_utc']:raise ValueError('Worker admission expired')
        expected=_admission_bindings(plan);events=budget.events()
        admitted=[r for r in events if r.get('event')=='fixed_reproduction_admitted' and r.get('reproduction_id')==plan['reproduction_id']]
        native=[r for r in events if r.get('event')=='native_admitted' and r.get('operation_id')==plan['reproduction_id']]
        if len(admitted)!=1 or len(native)!=1 or native[0].get('bindings')!=expected or any(admitted[0].get(k)!=v for k,v in expected.items()):
            raise ValueError('Exact owner and native admission required before worker execution')
        if any((r.get('event')=='fixed_worker_claimed' and r.get('reproduction_id')==plan['reproduction_id']) or
               (r.get('event')=='native_terminal' and r.get('operation_id')==plan['reproduction_id']) for r in events):
            raise ValueError('Admission already claimed or terminal; execution replay forbidden')
        return budget.record(plan['owner_phase'],dict(event='fixed_worker_claimed',**expected,
            worker_identity=_worker_identity(),status='claimed'))


def _verify_worker_claim(plan):
    if plan.get('plan_sha256')!=_plan_digest(plan):raise ValueError('Worker plan changed after claim')
    budget,_,_,_=_owner_check(plan['owner'],plan['owner_phase'],reproduction_id=plan['reproduction_id'])
    rows=[r for r in budget.events() if r.get('event')=='fixed_worker_claimed' and r.get('reproduction_id')==plan['reproduction_id']]
    expected=_admission_bindings(plan)
    if len(rows)!=1 or any(rows[0].get(k)!=v for k,v in expected.items()) or rows[0].get('worker_identity')!=_worker_identity():
        raise ValueError('Only the exact claimed worker identity may execute or heartbeat')
    if any(r.get('event')=='native_terminal' and r.get('operation_id')==plan['reproduction_id'] for r in budget.events()):
        raise ValueError('Claim is terminal')
    return rows[0]


def _resource_context(plan):
    claim=_verify_worker_claim(plan)
    budget,row,_,_=_owner_check(plan['owner'],plan['owner_phase'],reproduction_id=plan['reproduction_id'])
    ctx=deepcopy(plan['environment']['resource_admission_context'])
    ctx.update(owner_phase_id=plan['owner_phase'],owner_phase_start=row['started_utc'],
        owner_envelope_sha256=plan['owner']['envelope_sha256'],owner_deadline_utc=min(row['original_deadline_utc'],plan['execution_deadline_utc']),
        owner_role=budget.spec(plan['owner_phase'])['role'],owner_status='active',owner_checked_utc=time.time(),
        model_id=plan['contract']['model_id'],experiment_id=plan['contract']['experiment_id'],
        parent_claim={key:claim[key] for key in ('reproduction_id','plan_sha256','owner_phase_id','owner_phase_start','owner_envelope_sha256','worker_identity','status')})
    if plan.get('schema') == 'scientific_trial_plan_v3':
        ctx.update(owner_protocol_id=budget.envelope['protocol_id'],
            owner_budget_policy_source_utf8=budget.envelope_path.read_bytes().decode('utf-8'),
            owner_budget_policy_sha256=budget.envelope_sha256,
            parent_operation_class=plan['operation_class'])
        ctx['parent_claim']['operation_class'] = plan['operation_class']
    return ctx


def _admit_child_stage(plan, operation_id, kind, cap):
    claim=_verify_worker_claim(plan)
    if kind not in {'synthesis','proof'} or operation_id!=plan['reproduction_id']+('_syn' if kind=='synthesis' else '_lec'):
        raise ValueError('Child operation does not match the fixed complete trial')
    if cap>plan['contract']['stage_caps']['synthesis_timeout_s' if kind=='synthesis' else 'proof_timeout_s']:
        raise ValueError('Child stage exceeds frozen contract cap')
    ledger=Ledger(Path(plan['run_dir'])/'child_ledger.jsonl')
    with FileLock(Path(plan['run_dir'])/'.stage_admission.lock'):
        prior=[r for r in ledger.events() if r.get('event')=='child_stage_admitted' and r.get('kind')==kind]
        if prior:
            if len(prior)!=1 or prior[0]['operation_id']!=operation_id or prior[0]['stage_cap_s']!=cap:
                raise ValueError('Child stage already consumed; no retry with a changed ID or cap')
            return prior[0]
        if kind=='proof' and not any(r.get('event')=='child_stage_terminal' and r.get('kind')=='synthesis' and r.get('terminal') is True for r in ledger.events()):
            raise ValueError('Proof requires terminal synthesis observation')
        row={'event':'child_stage_admitted','operation_id':operation_id,'kind':kind,'stage_cap_s':cap,
            'effective_deadline_utc':min(time.time()+cap,plan['execution_deadline_utc']),
            'parent_plan_sha256':plan['plan_sha256'],'parent_reproduction_id':plan['reproduction_id'],
            'worker_identity':claim['worker_identity'],'status':'admitted','observed_utc':time.time(),'nested_cost':True}
        ledger.append(row);return row


class _NestedBudget:
    """Engine's phase/heartbeat interface, backed by the live new owner."""
    def __init__(self, plan):
        self.plan = plan
        self.ledger = Ledger(Path(plan["run_dir"]) / "child_ledger.jsonl")

    def phase(self, phase):
        _verify_worker_claim(self.plan)
        if phase != self.plan["owner_phase"]:
            raise ValueError("A child cannot change its owner phase")
        _, row, remaining, _ = _owner_check(self.plan["owner"], phase, reproduction_id=self.plan["reproduction_id"])
        deadline = min(self.plan["execution_deadline_utc"], time.time() + remaining)
        if time.time() >= deadline:
            raise ValueError("Child/owner/global execution budget expired")
        return {"status": "active", "deadline_utc": deadline + 60, "owner_phase": row}

    def heartbeat(self, phase, owner=None):
        self.phase(phase)
        _check_guards(self.plan)
        self.ledger.append({"event": "child_heartbeat", "utc": time.time(), "owner_phase": phase,
                            "operation_id": owner, "no_additional_budget": True})


def _bind_model_job(plan,job,script_text,environment,*,operation,native_root,native_path):
    """Attach qualified setup to the actual request job and executed Tcl path."""
    contract,env=plan['contract'],plan['environment']
    native_inputs={r.get('native_source',env['native_root']+'/'+r['target']):r for r in plan['inputs']}
    for entry in job['input_bindings']:
        original=native_inputs.get(entry['path'])
        if original:
            entry['target']=original['target']
            if 'technology_role' in original:entry['technology_role']=original['technology_role']
    from .technology_identity import technology_input_identity,model_setup_identity
    actual=technology_input_identity(job['input_bindings'],
        resolve=lambda r:Path(native_inputs[r['path']]['path']),deadline=plan.get('execution_deadline_utc'))
    expected=technology_input_identity(plan['inputs'],resolve=lambda r:Path(r['path']),
        load_order=contract['profile_load_order'],deadline=plan.get('execution_deadline_utc'))
    if (actual['technology_input_sha256']!=expected['technology_input_sha256']
            or actual['technology_input_sha256']!=contract['technology_input_sha256']):
        raise ValueError('Actual engine technology role/order/bytes differ from qualified model')
    job['technology_load_order']=contract['profile_load_order']
    job['technology_input_sha256']=contract['technology_input_sha256']
    script_bytes=script_text.encode('utf-8')
    rendered={'path':native_root+'/operations/'+operation+'/synthesize.tcl',
        'sha256':hashlib.sha256(script_bytes).hexdigest(),'bytes':len(script_bytes),
        'target':'flow/synthesize.tcl'}
    source_script=next(r for r in plan['inputs'] if r['target']=='flow/synthesize.tcl')
    if rendered['sha256']!=source_script['sha256']:
        raise ValueError('Rendered synthesis script differs from frozen actual source bytes')
    job['native_script']=rendered
    job['input_bindings'].append(rendered)
    if contract.get('model_setup') is not None:
        setup=deepcopy(contract['model_setup'])
        derived=model_setup_identity(setup,resolve=lambda r:Path(r['path']),
            technology_input_sha256=actual['technology_input_sha256'],deadline=plan.get('execution_deadline_utc'))
        if derived['model_setup_sha256']!=contract['model_setup_sha256']:
            raise ValueError('Actual common setup bytes/settings differ from qualified model')
        for key in ('loading_script','layer_map'):
            reference=setup[key]
            if reference is None:continue
            found=[r for r in plan['inputs'] if r['sha256']==reference['sha256']
                and Path(r['path']).resolve()==Path(reference['path']).resolve()]
            if len(found)!=1:
                raise ValueError('Common model setup dependency absent from frozen full-worker inputs')
            source=found[0]
            setup[key]={'path':native_path(Path(plan['run_dir'])/source['target']),
                'sha256':source['sha256'],'target':source['target']}
            if setup[key] not in job['input_bindings']:job['input_bindings'].append(setup[key])
        job['model_setup']=setup
        job['model_setup_sha256']=contract['model_setup_sha256']
        environment=dict(environment,SHA_MODEL_SETUP_TCL=setup['loading_script']['path'],
            SHA_MODEL_LAYER_MAP='' if setup['layer_map'] is None else setup['layer_map']['path'],
            SHA_MODEL_SETUP_SHA256=contract['model_setup_sha256'],
            SHA_INTERCONNECT_MODE=setup['interconnect_mode'])
    elif contract['technology_status']=='qualified_revised':
        raise ValueError('Revised trial cannot execute without its qualified common model loader')
    return job,environment


def _worker(plan):
    """Only invoked in the dedicated worker process; uses the real evaluator."""
    from . import engine, remote
    if sys.platform != "linux":
        raise ValueError("Native reproduction requires the prepared Linux/WSL Python environment")
    _claim_worker(plan)
    _check_guards(plan)
    env, contract = plan["environment"], plan["contract"]
    engine.NATIVE_ROOT = remote.NATIVE_ROOT = env.get('canonical_root',env["native_root"])

    class PreparedTransport(remote.SSHTransport):
        def upload(self, operation_id, request):
            # Verify prepared workspace and executable bytes before any launch.
            refs = [{"path": r.get('native_source',env["native_root"] + "/" + r["target"]), "sha256": r["sha256"]} for r in plan["inputs"]
                    if r['target'].startswith('vendor/')]
            refs += [{"path": r["executable"], "sha256": r["sha256"]} for r in contract["tools"].values()]
            code = "import hashlib,json,sys\nfrom pathlib import Path\nfor r in json.loads(sys.argv[1]):\n assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'], 'Prepared native input changed: '+r['path']\nprint('prepared_inputs_verified')\n"
            self._python(code, canonical_json(refs))
            _NestedBudget(plan).phase(plan["owner_phase"])
            return super().upload(operation_id, request)

    class FixedEngine(engine.Engine):
        def native_path(self,path):
            candidate=Path(path).resolve()
            for row in plan['inputs']:
                if row.get('native_source') and candidate == (Path(plan['run_dir'])/row['target']).resolve():
                    return row['native_source']
            return super().native_path(path)
        def _stage_context(self, operation, kind, cap):
            context=_resource_context(plan)
            context['child_admission']=_admit_child_stage(plan,operation,kind,cap)
            self.remote.admission_context=context;self.remote.transport.admission_context=context
            return context

        def prove(self,operation,phase,top,sources,netlist,cap,role,deadline_limit=None):
            self._stage_context(operation,'proof',cap)
            return super().prove(operation,phase,top,sources,netlist,cap,role,deadline_limit=deadline_limit)

        def _run(self, operation, files, environment, phase, cap, synthesis=False, deadline_limit=None):
            self.budget.phase(phase)
            job = json.loads(files["job.json"])
            self._stage_context(operation,job['kind'],cap)
            job['tool_bindings'] = [{"path": r["executable"], "sha256": r["sha256"]} for r in contract["tools"].values()]
            job["input_bindings"] += job['tool_bindings']
            if plan.get('science_binding'): job['science_binding'] = plan['science_binding']
            if plan.get('science_binding'): job['owner_binding'] = _admission_bindings(plan)
            if synthesis and plan.get('schema')=='scientific_trial_plan_v3':
                environment=dict(environment,
                    SHA_LIBRARIES=' '.join('{'+self.native_path(p)+'}' for p in self.libraries),
                    SHA_LEFS=' '.join('{'+self.native_path(p)+'}' for p in self.lefs),SHA_QRC=self.native_path(self.qrc))
                if plan['science_binding']['protocol_id'] in {
                        'SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5','GENUS_ASAP7_SHA256_RANDOM_V2_CADPC_R1'}:
                    job,environment=_bind_model_job(plan,job,files['synthesize.tcl'],environment,
                        operation=operation,native_root=self.native_root,native_path=self.native_path)
            files = dict(files, **{"job.json": canonical_json(job)})
            result = super()._run(operation, files, environment, phase, cap, synthesis, deadline_limit)
            Ledger(Path(plan['run_dir'])/'child_ledger.jsonl').append({'event':'child_stage_terminal',
                'operation_id':operation,'kind':job['kind'],'terminal':result.get('terminal') is True,
                'execution_status':result.get('execution_status'),'observed_utc':time.time(),'nested_cost':True})
            _check_guards(plan)
            return result

    evaluator = FixedEngine(plan["run_dir"])
    for item in plan['inputs']:
        if item.get('native_source'):evaluator.mappings[item['native_source']]=str(Path(plan['run_dir'])/item['target'])
    evaluator.budget = _NestedBudget(plan)
    context=_resource_context(plan)
    evaluator.remote = remote.RemoteRunner(plan["run_dir"], transport=PreparedTransport(admission_context=context),admission_context=context)
    result = evaluator.evaluate(plan["reproduction_id"], plan["selection"]["configuration"], plan["owner_phase"],
                                contract["period_s"], contract["output_load_F"],
                                synthesis_cap=contract["stage_caps"]["synthesis_timeout_s"],
                                proof_cap=contract["stage_caps"]["proof_timeout_s"],
                                force_proof=True, diagnosis_deadline=plan["execution_deadline_utc"])
    if plan.get('science_binding'):
        result['science_binding'] = plan['science_binding']
        result['experiment_hash'] = contract['experiment_id']
        result['model_id'] = contract['model_id']
        result['owner_binding'] = _admission_bindings(plan)
    measurement = result.get("measurement") or {}
    if measurement.get("tool_build") != contract["tools"]["genus"]["build"]:
        result.update(eligible=False, evidence_status="invalid")
        result.setdefault("diagnostics", []).append("Actual Genus build differs from the physical contract")
    atomic_json(Path(plan["run_dir"]) / "evaluation.json", result)
    return result


def _execute(plan):
    from .process import run_owned
    directory = Path(plan["run_dir"])
    command = [sys.executable, "-m", "genus_random.reproduce_fixed", "--execute-plan", str(directory / "plan.json")]
    atomic_json(directory / "command.json", {"argv": command, "cwd": str(directory), "native": True})
    python_path = str(Path(__file__).resolve().parents[1])
    execution = run_owned(command, cwd=directory, phase_deadline=plan["execution_deadline_utc"] + 60,
                          stage_cap_s=max(0.001, plan["execution_deadline_utc"] - time.time()), cores=8,
                          lock_path=Path(plan["owner"]["budget_root"]) / ".fixed_worker.lock",
                          output_dir=directory / "worker", env={"PYTHONPATH": python_path},
                          on_heartbeat=lambda *_: _owner_check(plan['owner'],plan['owner_phase'],reproduction_id=plan['reproduction_id']))
    result = json.loads((directory / "evaluation.json").read_text()) if (directory / "evaluation.json").is_file() else None
    return {"execution": execution, "result": result}


def _typed_observation(result):
    """Feasibility, preservation, validity and remote uncertainty are separate."""
    if result.get('observation_status')=='observation_pending':return 'observation_pending'
    if result.get('preservation_status') in {'fail','failed','mismatch'}:return 'preservation_failed'
    if result.get('evidence_status')!='valid':return 'evidence_invalid'
    synth=result.get('synthesis_execution') or {};proof=result.get('proof_execution') or {}
    preservation=result.get('preservation') or {}
    if synth.get('execution_status')!='completed' or not synth.get('accepted_before_deadline'):return 'evidence_invalid'
    if result.get('preservation_status')!='pass' or not preservation.get('qualified') or preservation.get('evidence_status')!='valid':
        return 'preservation_failed' if proof else 'evidence_invalid'
    if proof.get('execution_status')!='completed' or not proof.get('accepted_before_deadline'):return 'evidence_invalid'
    feasible=result.get('ppa_feasible')
    if feasible is False:return 'valid_infeasible'
    if feasible is True and result.get('eligible') is True:return 'valid_feasible'
    return 'evidence_invalid'


def fixed_sequence_action(observations, *, branch=None, repeatability_passed=None,
                          root=None, context=None, sequence=None, path_mappings=None):
    """Compatibility name; green summaries/caller booleans never authorize work."""
    if root is None or context is None or sequence is None:
        raise ValueError('Raw source-bound context/sequence required; caller repeatability boolean is not evidence')
    from .science_validation import validate_fixed_evidence
    return validate_fixed_evidence(root,context,sequence,observations,path_mappings=path_mappings)


def _native_disposition(directory, outcome):
    """A local worker exit is not by itself a remote terminal observation."""
    controls = Path(directory) / "runs/remote_control"
    intents = list(controls.glob("*/launch_intent.json"))
    executions = []
    pending = []
    for intent in intents:
        path = intent.parent / "execution.json"
        execution = json.loads(path.read_text()) if path.is_file() else {}
        executions.append(execution)
        if execution.get("terminal") is not True:
            pending.append(intent.parent.name)
    worker = (outcome or {}).get("execution") or {}
    if worker.get("started") and worker.get("remaining_owned") != []:
        pending.append("local_worker_ownership_unresolved")
    result = (outcome or {}).get("result") or {}
    synthesis = result.get("synthesis_execution") or {}
    started = any(r.get("started") for r in executions) or synthesis.get("started", False)
    return {"terminal": not pending, "native_executed": True if started else (None if pending else False),
            "pending_operations": pending}


def reproduce_fixed(selection, environment, owner_budget, owner_phase, budget_s, run_root, plan_only=False):
    """Return a receipt with exit_code; validation errors raise before any launch."""
    plan = _prepare(selection, environment, owner_budget, owner_phase, budget_s)
    parent = Path(run_root).resolve()
    parent.mkdir(parents=True, exist_ok=True)
    run_id = "repro_" + uuid.uuid4().hex[:20]
    directory = parent / run_id
    directory.mkdir()  # No resume, overwrite, or reuse of historical IDs.
    plan.update(reproduction_id=run_id, run_dir=str(directory), plan_only=bool(plan_only))
    plan['plan_sha256']=_plan_digest(plan)
    ledger = Ledger(directory / "child_ledger.jsonl")
    ledger.append({"event": "child_started", "reproduction_id": run_id, "utc": plan["created_utc"],
                   "owner_phase": owner_phase, "child_deadline_utc": plan["child_deadline_utc"],
                   "accounting_basis": plan["accounting_basis"]})
    atomic_json(directory / "plan.json", plan)
    receipt = {"schema": 'scientific_trial_receipt_v3' if plan.get('schema')=='scientific_trial_plan_v3' else SCHEMA, "reproduction_id": run_id, "run_dir": str(directory),
               "parent_run_id": plan["selection"].get("run_id"), "owner_phase": owner_phase,
               "experiment_id": plan["contract"]["experiment_id"], "model_id": plan["contract"]["model_id"],
               "comparison_scope": plan["comparison_scope"], "accounting_basis": plan["accounting_basis"],
               "native_executed": False, "status": "planned", "exit_code": 0}
    admitted = False
    outcome = None
    try:
        if not plan_only:
            with FileLock(Path(plan["owner"]["budget_root"]) / ".fixed_reproduction.lock"):
                if plan.get('schema') == 'scientific_trial_plan_v3': _science_request(plan)
                budget, _, remaining, rows = _owner_check(plan["owner"], owner_phase)
                if (plan['owner'].get('max_reproductions') is not None and len(rows) >= plan['owner']['max_reproductions']) or min(remaining-60, plan["execution_deadline_utc"] - time.time()) < plan['minimum_execution_allowance_s']:
                    raise ValueError("Remaining owner launch/time allowance is insufficient")
                bindings=_admission_bindings(plan)
                budget.admit_native(owner_phase, plan.get('operation_class','complete_fixed_trial'), run_id, plan['requested_child_cap_s'],
                                    plan["branch_complete_trial_limit"],bindings=bindings)
                admitted = True
                budget.record(owner_phase, {"event": "fixed_reproduction_admitted", **bindings,
                    "owner_budget_digest": digest(plan["owner"]), "child_cap_s": plan['requested_child_cap_s'],"nested_cost": True})
                for row in plan["inputs"]:
                    target = directory / row["target"]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(row["path"], target)
                _check_guards(plan)
                outcome = _execute(plan)
                _owner_check(plan['owner'],owner_phase,reproduction_id=run_id)
                _check_guards(plan)
                result = outcome.get("result") or {}
                worker = outcome.get("execution") or {}
                observation=_typed_observation(result)
                completed = observation in {'valid_feasible','valid_infeasible'} and worker.get('execution_status')=='completed' and worker.get('exit_code')==0
                if not completed and observation in {'valid_feasible','valid_infeasible'}:observation='evidence_invalid'
                receipt.update(status="completed" if completed else "incomplete", observation_status=observation,
                               eligible=observation=='valid_feasible',exit_code=0 if completed else 2,
                               native_executed=bool((result.get("synthesis_execution") or {}).get("started")), outcome=outcome)
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        receipt.update(status="incomplete",observation_status='evidence_invalid',eligible=False, exit_code=2, reason=str(error), error_type=type(error).__name__)
    finally:
        ended = time.time()
        if outcome is not None:receipt['outcome']=outcome
        disposition = _native_disposition(directory, outcome)
        receipt.update(disposition)
        if not disposition["terminal"]:
            receipt.update(status="observation_pending",observation_status='observation_pending',eligible=False, exit_code=2,
                           reason="Reconcile the recorded operation IDs; no new reproduction may replace an uncertain launch")
        if admitted:
            budget = ClosureBudget(plan["owner"]["budget_root"])
            if budget.phases()[owner_phase]["status"] == "active":
                stages=[((outcome or {}).get('result') or {}).get(key) or {} for key in ('synthesis_execution','proof_execution')]
                launched=[stage for stage in stages if stage.get('started')]
                elapsed=[stage.get('elapsed_s',stage.get('elapsed_seconds')) for stage in launched]
                cpu=[stage.get('cpu_seconds') for stage in launched]
                native_elapsed=None if not disposition['terminal'] or any(value is None for value in elapsed) else sum(elapsed)
                native_cpu=None if not disposition['terminal'] or any(value is None for value in cpu) else sum(cpu)
                budget.record(owner_phase, {"event": "native_terminal", "kind": plan.get('operation_class','complete_fixed_trial'),
                    "operation_id": run_id, **disposition, "child_receipt": str(directory / "receipt.json"),
                    'native_elapsed_s':native_elapsed,'cpu_user_plus_system_s':native_cpu,
                    "nested_cost": True})
        receipt.update(ended_utc=ended, measured_elapsed_s=ended - plan["created_utc"],
                       child_cap_overrun_s=max(0, ended - plan["child_deadline_utc"]))
        if ended > plan["child_deadline_utc"]:
            receipt.update(status="incomplete" if disposition['terminal'] else 'observation_pending',
                           observation_status='evidence_invalid' if disposition['terminal'] else 'observation_pending',eligible=False, exit_code=2, reason="Child cap expired")
        ledger.append({"event": "child_finished", "status": receipt["status"], "utc": ended,
                       "measured_elapsed_s": receipt["measured_elapsed_s"], "nested_cost": True})
        atomic_json(directory / "receipt.json", receipt)
    if admitted and plan.get('schema') == 'scientific_trial_plan_v3' and receipt.get('terminal') and (outcome or {}).get('result'):
        from .science_validation import validate_trial_evidence
        try:
            actual=validate_trial_evidence(plan['science_root'],receipt,plan['selection']['science_context'])
            receipt.update(observation_status=actual['classification'],eligible=actual['eligible'])
            if actual['classification'] not in ('valid_feasible','valid_infeasible'):
                receipt.update(status='incomplete',exit_code=2)
        except (ValueError,OSError,KeyError,TypeError) as error:
            receipt.update(status='incomplete',observation_status='evidence_invalid',eligible=False,exit_code=2,reason=str(error))
        atomic_json(directory/'receipt.json',receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute-plan", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.execute_plan.read_text())
    # _worker atomically claims admission before any evaluator or native work.
    if plan["plan_only"]:
        raise ValueError("A plan-only receipt cannot launch a native job")
    result = _worker(plan)
    return 0 if _typed_observation(result) in {'valid_feasible','valid_infeasible'} else 2


if __name__ == "__main__":
    raise SystemExit(main())
