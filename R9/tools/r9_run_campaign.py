#!/usr/bin/env python3
"""Run the single, existing R9.1 owner serially without replacing its contract.

Start the separately bounded keeper first. This controller does not prepare or
restart an owner. --dry-run is entirely local and returns the next intent.
Selection decisions are exclusive sidecars, never edits to the frozen contract.
"""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from r9_config import ROOT, OWNER, RESULTS, TRIAL_CONTROL, SELECTIONS, CAMPAIGN
import r9_config
RESULTS_REL=RESULTS.relative_to(ROOT)
TRIAL_CONTROL_REL=TRIAL_CONTROL.relative_to(ROOT)
SELECTIONS_REL=SELECTIONS.relative_to(ROOT)
CAMPAIGN_REL=CAMPAIGN.relative_to(ROOT)
sys.path[:0] = [str(ROOT), str(ROOT/'runtime/src')]
from native.identity import canonical, digest, file_ref
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import FileLock, Ledger, atomic_json
from protocol import completion
import r9_campaign
import r9_execute
import r9_owner
import r9_do_setup

PHASES = {'qualification':'Q_proof', 'baseline':'B', 'screen_and_refine':'E', 'confirmation':'C'}
SIDECARS = ('baseline_lock', 'branch_decision', 'winner_lock', 'study_closure')


def load(path):
    return json.loads(Path(path).read_bytes())


def exclusive_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(canonical(value))


def merge_selections(contract, contract_ref, directory):
    """A changed hash, duplicate decision or foreign owner cannot resume here."""
    merged = copy.deepcopy(contract)
    closure = None
    for name in SIDECARS:
        path = directory/(name+'.json')
        if not path.exists():
            continue
        sidecar = load(path)
        if (sidecar.get('schema') != 'r9_1_selection_sidecar_v1' or
                sidecar.get('contract_sha256') != contract_ref['sha256'] or
                sidecar.get('owner_id') != contract['owner_id'] or
                sidecar.get('kind') != name):
            raise ValueError('Selection sidecar is not bound to this frozen owner: '+name)
        if name == 'study_closure':
            closure = sidecar['value']
        else:
            if merged.get(name) is not None:
                raise ValueError('A frozen field and sidecar both define '+name)
            merged[name] = sidecar['value']
    return merged, closure


def save_selection(directory, name, value, contract, contract_ref):
    if name not in SIDECARS:
        raise ValueError('Undeclared selection sidecar')
    exclusive_json(directory/(name+'.json'), {'schema':'r9_1_selection_sidecar_v1',
        'kind':name, 'contract_sha256':contract_ref['sha256'], 'owner_id':contract['owner_id'],
        'created_at':time.time(), 'value':value})


def keeper_live(identity):
    """Read only exact keeper birth/boot identity; never kill or recreate it."""
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    path = Path('/proc')/str(identity['pid'])/'stat'
    if identity['boot_id'] != boot or not path.exists():
        return False
    stat = path.read_text().rsplit(')',1)[1].split()
    return stat[0] != 'Z' and str(identity['birth']) == stat[19]


def project_owner(contract, identity, phases, *, terminal=None, closure=None, rejections=None):
    windows = {}
    resource = phases.get('Q_resources')
    for scientific, runtime in PHASES.items():
        phase = phases.get(runtime)
        if phase is None:
            continue
        start = resource['started_utc'] if scientific=='qualification' and resource else phase['started_utc']
        deadline = min(phase['original_deadline_utc'], identity['deadline_utc'])
        if scientific=='qualification':
            deadline = min(deadline,start+3600)
        window = {'started_at':start, 'deadline':deadline}
        if phase['status'] != 'active':
            window['ended_at'] = phase['ended_utc']
        windows[scientific] = window
    owner = {k:contract[k] for k in ('campaign_id','epoch_id','owner_id')}
    owner.update(status='active' if terminal is None else 'closed',
                 started_at=identity['started_utc'], deadline=identity['deadline_utc'],
                 phase_windows=windows, unresolved_rejections=rejections or [])
    if terminal is not None:
        owner.update(ended_at=terminal['ended_utc'], cost_final=True,
                     complete_wall_s=terminal['ended_utc']-identity['started_utc'])
    if closure is not None:
        owner['study_closure'] = closure
    return owner


def read_history(root=ROOT):
    folder = root/RESULTS_REL/'trials'
    receipts = [load(path) for path in folder.glob('*.json')] if folder.exists() else []
    receipts.sort(key=lambda r:(r['native']['started_at'],r['run_id']))
    lifecycle = Ledger(root/RESULTS_REL/'lifecycle.jsonl').events()
    return receipts, lifecycle


def unresolved_failures(root=ROOT):
    trials = root/TRIAL_CONTROL_REL
    if not trials.exists():
        return []
    failures = []
    for path in trials.glob('*/failure.json'):
        failure=load(path)
        if not (root/RESULTS_REL/'trials'/(failure['run_id']+'.json')).exists():
            failures.append({'path':str(path.relative_to(root)), **failure})
    return failures


def request_spec(intent, contract, contract_path, root=ROOT):
    """Resolve the actual frozen candidate manifest, not a guessed source path."""
    phase=intent['phase']
    if phase=='qualification':
        fixture_id=intent['fixture_id']
        if fixture_id=='positive_reference':
            variant='original'
        elif fixture_id=='negative_control':
            variant='qualification_negative'
        else:
            raise ValueError('Unknown fixed proof fixture')
        recipe='MMM'
        fixture_order=sorted(contract['qualification_fixtures'],key=lambda name:(name!='positive_reference',name))
        sequence=fixture_order.index(fixture_id)+1
    else:
        variant=intent['candidate']['variant_id'];recipe=intent['candidate']['recipe_id']
        sequence=intent['attempt_index']
    if variant=='qualification_negative':
        candidate=Path(contract_path).parent/'qualification/negative_control'
    else:
        ref=contract['source_manifests'][variant]
        manifest=(root.parent/ref['path']).resolve()
        if file_ref(manifest)['sha256']!=ref['sha256']:
            raise ValueError('Frozen candidate manifest changed')
        candidate=manifest.parent/'sources'
    if not candidate.resolve().is_relative_to(root.resolve()):
        raise ValueError('Candidate source escapes actual R9 root')
    inputs=contract['inputs']
    paths={}
    for name,key in [('preparation','trial_preparation'),('selected','selected_technology')]:
        ref=inputs[key]
        path=(root.parent/ref['path']).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError('Frozen native input must be copied into R9 before freeze: '+key)
        if file_ref(path)['sha256']!=ref['sha256']:
            raise ValueError('Native input changed after freeze: '+key)
        paths[name]=path.relative_to(root).as_posix()
    tag=digest({k:contract[k] for k in ('campaign_id','epoch_id','owner_id')})[:12]
    run_id=f'r9_{tag}_{PHASES[phase]}_{sequence:02d}'
    result={'schema':'r9_1_trial_request_v1','run_id':run_id,'phase':phase,
            'role':'diagnostic' if phase=='qualification' else intent['role'],
            'variant_id':variant,'recipe_id':recipe,
            'candidate_dir':candidate.relative_to(root).as_posix(), **paths}
    if phase=='qualification':
        result.update(fixture_id=fixture_id,diagnostic_role=fixture_id)
    return result


def transition_phase(budget, phase, intent):
    target=PHASES[phase]
    phases=budget.phases()
    if target in phases:
        raise ValueError('Cannot reopen an existing phase: '+target)
    for key,state in phases.items():
        if state['status']=='active':
            budget.finish(key,'complete',{'next_phase':target,'planner_reason':intent['reason']})
    budget.start(target)


def close_owner(budget, reason, *, wait_s=30):
    for phase,state in budget.phases().items():
        if state['status']=='active':
            budget.finish(phase,'complete' if reason in {'complete_gate','close_no_gain'} else 'partial',
                          {'controller_reason':reason})
    path=OWNER/'close_keeper.json'
    if not path.exists():
        exclusive_json(path,{'requested_utc':time.time(),'reason':reason})
    until=time.monotonic()+wait_s
    while time.monotonic()<until:
        if (OWNER/'keeper_return.json').exists():
            return load(OWNER/'keeper_return.json')
        time.sleep(.25)
    raise ValueError('Keeper closure is still unresolved; retain same owner identity')


def finalize_closed(frozen, contract_ref, identity, budget, selections, *, dry_run=False):
    """Recover a crash after keeper closure without reopening any native phase."""
    terminal=load(OWNER/'keeper_return.json')
    for field in ('pid','birth','boot_id','started_utc','deadline_utc','envelope_sha256'):
        if terminal.get(field)!=identity.get(field):
            raise ValueError('Keeper terminal identity differs: '+field)
    if terminal.get('status')!='closed' or any(p['status']=='active' for p in budget.phases().values()):
        raise ValueError('Keeper/phase closure is unresolved')
    close_request=load(OWNER/'close_keeper.json')
    if close_request.get('reason') not in {'complete_gate','close_no_gain'}:
        return r9_campaign.result('stop','owner_already_closed_with_partial_outcome')
    if dry_run:
        return r9_campaign.result('finalize_closed','terminal_owner_ready_for_completion_replay')
    merged,closure=merge_selections(frozen,contract_ref,selections)
    owner=project_owner(merged,identity,budget.phases(),terminal=terminal,closure=closure)
    receipts,ledger=read_history()
    checked=completion.evaluate_campaign(merged,receipts,ledger,owner,ROOT)
    for name,value in [('completion_owner',owner),('completion_contract_view',merged),('completion',checked)]:
        path=ROOT/RESULTS_REL/(name+'.json')
        if path.exists():
            if not json_roundtrip_equal(load(path),value):
                raise ValueError('Previously persisted completion differs from fresh replay: '+name)
        else:
            exclusive_json(path,value)
    return checked


def json_roundtrip_equal(left,right):
    """Only JSON sequence representation is normalized, not scalar values."""
    return canonical(left)==canonical(right)


def run(contract_path, *, dry_run=False, max_steps=80):
    if not dry_run and sys.platform!='linux':
        raise ValueError('Execute only in the established WSL control plane')
    contract_path=Path(contract_path).resolve()
    frozen=load(contract_path);contract_ref=file_ref(contract_path)
    if frozen.get('execution_profile','r9_1')!=r9_config.PROFILE:
        raise ValueError('Explicit execution profile differs from frozen contract')
    catalog=load(r9_config.CATALOG_FILE)
    budget=ClosureBudget(OWNER);binding=r9_owner.verify_binding(budget)
    if binding['contract']['sha256']!=contract_ref['sha256']:
        raise ValueError('Controller contract differs from existing owner')
    identity=load(OWNER/'keeper_identity.json')
    selections=ROOT/SELECTIONS_REL
    if (OWNER/'keeper_return.json').exists():
        return finalize_closed(frozen,contract_ref,identity,budget,selections,dry_run=dry_run)
    if not dry_run and not keeper_live(identity):
        raise ValueError('Exact original keeper is no longer live; reconcile, do not restart')
    journal=Ledger(ROOT/CAMPAIGN_REL/'controller.jsonl')
    if not dry_run:
        journal.append({'event':'controller_attached','at':time.time(),'owner_id':frozen['owner_id'],
                        'contract_sha256':contract_ref['sha256'],'keeper':identity})
    for step in range(max_steps):
        if file_ref(contract_path)['sha256']!=contract_ref['sha256']:
            raise ValueError('Frozen contract was modified during execution')
        merged,closure=merge_selections(frozen,contract_ref,selections)
        failures=unresolved_failures()
        if failures:
            value=r9_campaign.result('reconcile' if any(f.get('pending') for f in failures) else 'stop',
                'same_operation_requires_reconciliation_or_rejected_evidence_disposition',failures=failures)
            if not dry_run: atomic_json(ROOT/CAMPAIGN_REL/'attention.json',value)
            return value
        phases=budget.phases()
        resources=phases.get('Q_resources')
        if resources is None:
            raise ValueError('Keeper has not opened the initial resource phase')
        if resources['status']=='active':
            value=r9_campaign.result('setup','perform_once_bounded_workspace_setup',phase='Q_resources')
            if dry_run: return value
            existing=[p for name in ('bootstrap_facts.json','bootstrap_context.json','deploy_facts.json','deploy_context.json') if (p:=OWNER/name).exists()]
            if existing:
                raise ValueError('Partial setup exists; reconcile its original mutation receipts before proceeding')
            r9_do_setup.main()
            continue
        if resources['status']!='complete':
            return r9_campaign.result('stop','resource_setup_not_complete')
        receipts,ledger=read_history()
        owner=project_owner(merged,identity,phases,closure=closure)
        value=r9_campaign.next_intent(merged,catalog,receipts,ledger,owner,time.time(),ROOT)
        if dry_run: return value
        journal.append({'event':'planner_intent','at':time.time(),'step':step,'intent':value})
        atomic_json(ROOT/CAMPAIGN_REL/'progress.json',{'at':time.time(),'intent':value,
            'native_attempts':len(receipts),'phase_states':phases,'contract_sha256':contract_ref['sha256']})
        print(json.dumps({'at':time.time(),'action':value['action'],'reason':value['reason'],
                          'phase':value.get('phase'),'candidate':value.get('candidate')}),flush=True)
        action=value['action']
        if action=='enter_phase':
            if not keeper_live(identity): raise ValueError('Keeper identity disappeared before phase transition')
            transition_phase(budget,value['phase'],value)
        elif action.startswith('persist_'):
            name=action[len('persist_'):]
            save_selection(selections,name,value[name],frozen,contract_ref)
        elif action in {'run','run_qualification'}:
            if not keeper_live(identity): raise ValueError('Keeper identity disappeared before native admission')
            spec=request_spec(value,frozen,contract_path)
            path=ROOT/CAMPAIGN_REL/'requests'/(spec['run_id']+'.json')
            # An existing request with no admission can be recovered, but a trial
            # control/ledger identity is owned by r9_execute and is never retried.
            if path.exists():
                if load(path)!=spec: raise ValueError('Existing trial intent changed')
                if (ROOT/TRIAL_CONTROL_REL/spec['run_id']).exists():
                    return r9_campaign.result('reconcile','existing_trial_control_requires_same_handle',run_id=spec['run_id'])
            else:
                exclusive_json(path,spec)
            r9_execute.run(path,contract_path,OWNER/'deploy_context.json')
        elif action in {'close_no_gain','complete_gate'}:
            if action=='close_no_gain':
                if closure is None:
                    save_selection(selections,'study_closure',value['study_closure'],frozen,contract_ref)
                elif closure!=value['study_closure']:
                    raise ValueError('Recovered study closure differs from current terminal history')
            close_owner(budget,action)
            return finalize_closed(frozen,contract_ref,identity,budget,selections)
        elif action in {'stop','reconcile'}:
            atomic_json(ROOT/CAMPAIGN_REL/'attention.json',value)
            # Unknown operations must remain attached. A pure planner stop with
            # terminal history may close accounting without claiming completion.
            if action=='stop':
                terminal=close_owner(budget,value['reason'])
                atomic_json(ROOT/RESULTS_REL/'partial_owner.json',project_owner(merged,identity,budget.phases(),terminal=terminal))
            return value
        else:
            raise ValueError('Unhandled planner action: '+action)
    return r9_campaign.result('continue','bounded_controller_step_limit_owner_remains_active',steps=max_steps)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--max-steps',type=int,default=80)
    args=parser.parse_args()
    if not 1<=args.max_steps<=100:
        parser.error('max-steps must be 1..100; native budgets are unchanged')
    if args.dry_run:
        value=run(args.contract,dry_run=True,max_steps=args.max_steps)
    else:
        with FileLock(ROOT/'control/.campaign_controller.lock'):
            try:
                value=run(args.contract,max_steps=args.max_steps)
            except Exception as error:
                value=r9_campaign.result('reconcile','controller_stopped_without_restarting_any_operation',
                    error_type=type(error).__name__,error=str(error),observed_at=time.time())
                Ledger(ROOT/CAMPAIGN_REL/'controller.jsonl').append({'event':'controller_exception',**value})
                atomic_json(ROOT/CAMPAIGN_REL/'attention.json',value)
                print(json.dumps(value,indent=2,allow_nan=False),flush=True)
                return 2
    print(json.dumps(value,indent=2,allow_nan=False),flush=True)
    if value.get('action') in {'stop','reconcile'}:
        return 2
    if 'status' in value and value['status'] not in {'complete_target_met','complete_below_target','complete_no_gain'}:
        return 2
    return 0


if __name__=='__main__':
    raise SystemExit(main())
