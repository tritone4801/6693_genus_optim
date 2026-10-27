"""Frozen-prefix RANDOM_V2 adapter to the common one-shot SHA worker.

No alternate EDA transport, RNG, retry, free cache, or native entry exists here.
The parent coordinator supplies a live returned-publisher capability; a JSON
stamp cannot substitute for it. R9 publication remains the existing publisher.
"""
from pathlib import Path
import csv
import hashlib
import json
import os
import re
import time

from .closure_budget import ClosureBudget
from .ledger import Ledger, atomic_json
from . import contracts as c
from .reproduce_fixed import reproduce_fixed
from .science_validation import RANDOM, next_random_action, validate_random_history, _context
from .cadpc_protocol import is_random, RANDOM as CADPC_RANDOM


_PERMITS = {}


class _ExecutionPermit:
    pass


def _handoff(capability, budget_root):
    # Deliberately no disk-token/boolean fallback. The root coordinator owns
    # this in-process return mechanism and its exact parent/child bindings.
    from .advance_handoff import claim_child_execution
    claim = claim_child_execution(capability,budget_root)
    permit = _ExecutionPermit()
    _PERMITS[permit] = (os.getpid(),str(Path(budget_root).resolve()),claim)
    return permit


def _permit(value,budget_root):
    record = _PERMITS.get(value) if isinstance(value,_ExecutionPermit) else None
    if record is None or record[:2] != (os.getpid(),str(Path(budget_root).resolve())):
        raise ValueError('Actual in-process parent readiness capability required; disk labels cannot launch')
    c._ref(record[2]['handoff_receipt'])


def _history(root):
    return [event['receipt'] for event in Ledger(Path(root)/'runs/random_v2_trials.jsonl').events()
            if event.get('event') == 'scientific_trial_committed']


def run_phase(root, context, plan, environment, budget_root, *, seed, phase_role, capability):
    """Run actual controls/random/confirmation within one already-active owner."""
    _permit(capability,budget_root)
    root=Path(root).resolve();budget=ClosureBudget(budget_root)
    phase='R%d_%s' % (seed,'search' if phase_role=='search' else 'confirm')
    current=budget.active(phase)
    if not is_random(budget.envelope.get('protocol_id')) or budget.spec(phase)['role'] != phase_role:
        raise ValueError('Explicit active RANDOM_V2 search/confirmation owner required')
    _,ctx,physical,_,_,_,_= _context(root,context)
    if ctx['protocol_id'] != budget.envelope['protocol_id']: raise ValueError('Science and random owner protocols differ')
    history=_history(root);attempts=[];reason=None
    while True:
        action=next_random_action(root,context,plan,history,seed=seed,phase_role=phase_role)
        if action['action'] != 'next':
            reason=action.get('reason',action['action']);break
        threshold=1560 if phase_role=='search' else 1920
        if budget.remaining(phase) < threshold:
            reason='insufficient_complete_trial_reserve';break
        class_name={'fresh_control':'fresh_control_sha_trial','random':'random_sha_trial','confirmation':'confirmation_sha_trial'}[action['role']]
        owner={'schema':'scientific_trial_owner_v3','budget_root':str(Path(budget_root).resolve()),
            'envelope_sha256':budget.envelope_sha256,'owner_phase_started_utc':current['started_utc'],
            'experiment_id':physical['experiment_id'],'model_id':physical['model_id']}
        selection={'schema':'scientific_trial_selection_v3','science_root':str(root),
            'science_context':context,'plan_lock':plan,'prior_receipts':history,
            **{key:action[key] for key in ('slot','role','index','seed','configuration')}}
        try:
            receipt=reproduce_fixed(selection,environment,owner,phase,budget.effective_child_cap(phase),root/'runs/scientific_trials')
        except (ValueError,OSError,KeyError) as error:
            # No retry/new ID. Any admitted pending operation is preserved by
            # the shared worker and blocks this and subsequent phases.
            reason='admission_or_resource_denied: '+str(error);break
        receipt_ref=c._bound(Path(receipt['run_dir'])/'receipt.json',root)
        Ledger(root/'runs/random_v2_trials.jsonl').append({'event':'scientific_trial_committed',
            'receipt':receipt_ref,'seed':seed,'role':action['role'],'index':action['index'],
            'configuration':action['configuration'],'operation_class':class_name,
            'charged_search_wall_s':budget._charge(budget.phases()[phase]) if phase_role=='search' else None})
        history.append(receipt_ref);attempts.append(receipt_ref)
        if receipt.get('observation_status') not in ('valid_feasible','valid_infeasible','terminal_configuration_failure'):
            reason=receipt.get('observation_status','evidence_invalid');break
        if phase_role=='confirmation':break
    try:
        state=validate_random_history(root,context,plan,history)
    except (ValueError,OSError,KeyError) as error:
        state={'random_campaign_status':'partial','stop_reason':'evidence_invalid: '+str(error)}
        reason=state['stop_reason']
    output={'schema':'random_v2_phase_result','phase_id':phase,'seed':seed,'reason':reason,
            'attempts':attempts,'state':state}
    directory=root/'results/seeds';directory.mkdir(parents=True,exist_ok=True)
    atomic_json(directory/('%d_%s.json'%(seed,phase_role)),output)
    return output


def run_campaign(root, context, plan, environment, budget_root, *, capability):
    """Actual serial execution; no publication and no phase reopening."""
    capability = _handoff(capability,budget_root)
    root=Path(root).resolve();budget=ClosureBudget(budget_root)
    stopped=None;outputs=[]
    for seed in (11,29,47):
        for role in ('search','confirmation'):
            phase='R%d_%s'%(seed,'search' if role=='search' else 'confirm')
            previous=budget.phases().get(phase)
            if previous and previous['status']!='active':
                raise ValueError('Closed random phase cannot be replayed')
            if stopped:
                budget.skip(phase,stopped,{'prior_phase_result':outputs[-1]['phase_id'] if outputs else 'readiness'})
                continue
            if previous is None:budget.start(phase)
            result=run_phase(root,context,plan,environment,budget_root,seed=seed,phase_role=role,capability=capability)
            outputs.append(result)
            state=result['state'];current_seed=state.get('seeds',{}).get(str(seed),{})
            if role=='confirmation':
                if current_seed.get('confirmed_selection') is None: stopped=result.get('reason') or 'winner_unconfirmed'
            elif (current_seed.get('stop_reason') or str(result.get('reason','')).startswith('admission_or_resource_denied')
                  or not state.get('seeds')):
                stopped=result.get('reason') or current_seed.get('stop_reason') or 'evidence_invalid'
            budget.finish(phase,'incomplete' if stopped else 'complete',details={'reason':result.get('reason'),'trial_receipts':result['attempts']})
    try:state=validate_random_history(root,context,plan,_history(root))
    except (ValueError,OSError,KeyError) as error:state={'random_campaign_status':'partial','stop_reason':str(error)}
    publication_inputs = write_results(root,context,plan,budget_root,state)
    return {'status':state['random_campaign_status'],'campaign':state,'native_stop_reason':stopped,
            'next_owner':'R9_publish','R9_publication_started':False,'publication_inputs':publication_inputs}


def write_results(root,context,plan,budget_root,state=None):
    """Derived inspectable reports; summaries never become evidence sources."""
    root=Path(root).resolve();budget=ClosureBudget(budget_root);trials=_history(root)
    if state is None:
        try:state=validate_random_history(root,context,plan,trials)
        except (ValueError,OSError,KeyError,TypeError) as error:
            failure=Path(budget_root)/'science_validation_failure.json'
            atomic_json(failure,{'schema':'random_v2_actual_validation_failure','observed_utc':time.time(),
                'error_type':type(error).__name__,'reason':str(error),'science_context':context,'plan':plan,
                'trial_receipts':trials,'validation_implementation':c._bound(Path(__file__))})
            state={'random_campaign_status':'partial' if trials else 'not_admitted','stop_reason':'evidence_invalid: '+str(error),
                'trials':[],'unparsed_trial_receipts':trials,'gate_evidence':[c._bound(failure,root)],
                'seeds':{str(seed):{'status':'incomplete' if trials else 'skipped','random_attempts':0,
                    'stop_reason':'evidence_invalid','confirmed_selection':None,'returned_artifact':None} for seed in (11,29,47)}}
    results=root/'results';(results/'seeds').mkdir(parents=True,exist_ok=True)
    for seed,value in state.get('seeds',{}).items():atomic_json(results/'seeds'/(seed+'.json'),value)
    atomic_json(results/'campaign.json',state)
    events=[e for e in Ledger(root/'runs/random_v2_trials.jsonl').events() if e.get('event')=='scientific_trial_committed']
    normalized=state.get('trials',[]);by_run={r['run_id']:r for r in normalized}
    counts={};configs=set();netlists=set();inventories=set()
    for row in normalized:
        counts[row['classification']]=counts.get(row['classification'],0)+1
        configs.add(canonical_configuration(row['configuration']))
        if row.get('measurement'):
            net=c._ref(row['measurement']['artifacts']['netlist'],root)
            text=re.sub(r'/\*.*?\*/|//[^\n]*','',net.read_text(),flags=re.S)
            netlists.add(hashlib.sha256(re.sub(r'\s+',' ',text).encode()).hexdigest())
            directory=Path(row['measurement']['native_evidence']['directory'])
            leaf=directory/'leaf_cells.tsv'
            if leaf.exists():
                lines=leaf.read_text().splitlines();inventories.add(hashlib.sha256('\n'.join(sorted(lines)).encode()).hexdigest())
    atomic_json(results/'coverage.json',{'domain_size':36,'attempts':len(trials),'independently_reparsed_observations':len(normalized),'classification_counts':counts,
        'unparsed_receipts':state.get('unparsed_trial_receipts',[]),
        'distinct_configurations':len(configs),'distinct_normalized_netlist_texts':len(netlists),
        'normalization':'comments and whitespace only; not graph isomorphism',
        'distinct_leaf_inventory_texts':len(inventories),'per_seed_random_prefix_counts':{
            k:v.get('random_attempts',0) for k,v in state.get('seeds',{}).items()},
        'cross_seed_results_free_cached':False})
    with (results/'anytime.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=['seed','role','index','charged_search_wall_s','classification','best_feasible_library_area'])
        writer.writeheader();best={}
        for event in events:
            if event['role']=='confirmation':continue
            receipt=c._load(event['receipt'],root);run_id=receipt.get('reproduction_id')
            row=by_run.get(run_id);seed=event['seed']
            if row and row['eligible']:
                best[seed]=min(best.get(seed,float('inf')),row['measurement']['mapped_standard_cell_area'])
            writer.writerow({'seed':seed,'role':event['role'],'index':event['index'],
                'charged_search_wall_s':event.get('charged_search_wall_s'),'classification':row['classification'] if row else 'evidence_invalid',
                'best_feasible_library_area':best.get(seed)})
    phases=budget.phases();binding=c._load(budget.binding_path) if budget.binding_path.is_file() else {}
    atomic_json(results/'costs.json',{'schema':'random_v2_costs_asof_science_end',
        'shared_R3_charged_s':binding.get('parent_R3_charged_s'),
        'parent_native_charged_s':binding.get('parent_native_charged_s'),
        'parent_repair_charged_s':binding.get('parent_repair_charged_s'),
        'phase_costs':{key:{'status':v['status'],'measured_elapsed_s':v.get('measured_elapsed_s'),
            'charged_s':v.get('charged_s'),'native_elapsed_nested_s':v.get('native_elapsed_nested_s'),
            'cpu_user_plus_system_s':v.get('cpu_user_plus_system_s')} for key,v in phases.items()},
        'charged_total_asof_s':sum(v.get('charged_s',0) for v in phases.values()),
        'publication_cost_not_yet_terminal':True,'CPU_not_measured_is_unknown':True})
    selected=state.get('returned_artifact')
    if selected:
        atomic_json(results/'selected_artifact.json',{'status':'actual_bound_artifact',
            'run_id':selected['run_id'],'science_binding':selected['science_binding'],
            'configuration':selected['configuration'],'netlist':selected['measurement']['artifacts']['netlist'],
            'sdc':selected['measurement']['artifacts']['sdc'],
            'area':selected['measurement']['mapped_standard_cell_area'],'area_unit':'library_area',
            'worst_setup_slack_s':selected['measurement']['worst_setup_slack_s'],
            'preservation':selected['preservation'],'classification':selected['classification']})
    gate_evidence=state.get('gate_evidence',[])
    if not trials and not gate_evidence:
        # A factual closed-prefix snapshot, not a fabricated tool result. The
        # consumer independently verifies this actual budget prefix/phase state.
        phase_reports=sorted((results/'seeds').glob('*_search.json'))+sorted((results/'seeds').glob('*_confirmation.json'))
        gate_evidence=[c._bound(p,root) for p in phase_reports]
        if not gate_evidence:
            snapshot=Path(budget_root)/'zero_trial_gate.json'
            atomic_json(snapshot,{'schema':'random_v2_zero_trial_budget_observation','observed_utc':time.time(),
                'reason':state.get('stop_reason') or 'no_native_admission','phases':phases,
                'native_admissions':[e for e in budget.events() if e.get('event')=='native_admitted'],
                'envelope':c._bound(budget.envelope_path),'ledger':c._bound(budget.root/'ledger.jsonl')})
            gate_evidence=[c._bound(snapshot,root)]
    assessment={'schema':'sha256_random_campaign_assessment_v3','status':state['random_campaign_status'] if trials else 'not_admitted',
        'science_context':context,'plan':plan,'trial_receipts':trials,
        'random_campaign':c._bound(results/'campaign.json',root),'reason':state.get('stop_reason') or ('no_native_admission' if not trials else None),
        'gate_evidence':gate_evidence}
    status_document=Path(budget_root).resolve()/'random_assessment.json'
    atomic_json(status_document,assessment)
    return {'science_context':context,'status_paths':{'random':str(status_document)},
            'random_plan':plan,'trial_receipts':trials,'random_campaign':c._bound(results/'campaign.json',root)}


def canonical_configuration(configuration):
    return json.dumps(configuration,sort_keys=True,separators=(',',':'))


def write_not_admitted(root,context,plan,budget_root,*,reason,gate_evidence):
    """Truthful zero-attempt report after a real failed R0; no execution cap."""
    root=Path(root).resolve()
    if not reason or not gate_evidence:raise ValueError('Actual refusal reason and source-bound gate evidence required')
    if _history(root):raise ValueError('Existing attempts cannot be overwritten as not_admitted')
    for ref in gate_evidence:c._ref(ref,root)
    state={'random_campaign_status':'not_admitted','stop_reason':reason,'trials':[],
        'seeds':{str(seed):{'status':'skipped','stop_reason':reason,'controls':[],'random_trials':[],
            'random_attempts':0,'observed_best':None,'confirmed_selection':None,'fallback_control':None,
            'returned_artifact':None,'confirmed_random_improvement':None} for seed in (11,29,47)},
        'confirmed_selection':None,'returned_artifact':None,'gate_evidence':gate_evidence}
    output=write_results(root,context,plan,budget_root,state)
    document=Path(output['status_paths']['random']);assessment=c._load(document)
    assessment['gate_evidence']=gate_evidence;atomic_json(document,assessment)
    return {'status':'not_admitted','campaign':state,'native_stop_reason':reason,
            'next_owner':'R9_publish','R9_publication_started':False,'publication_inputs':output}
