"""Run the explicitly declared R8 three-method pilot with the shared trial adapter.

No owner is created here. --describe is local/read-only. --run consumes an
existing R8 owner and its declared phases; it never retries a consumed intent.
This pilot does not claim the old conditional C publication/handoff protocol.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from genus_random.ledger import Ledger, FileLock, atomic_json
from genus_random.science_validation import next_random_action_from_state, MMM, HHH
from genus_random import r8_bo

METHODS = ('random', 'bo', 'cost_aware')
PROTOCOL = 'SHA256_ASAP7_THREE_METHOD_PILOT_R8'
RESULTS = ROOT/'results/r8_campaign'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def local_path(value):
    if sys.platform == 'linux' and value.startswith('D:/'):
        return Path('/mnt/d/'+value[3:])
    if sys.platform == 'win32' and value.startswith('/mnt/d/'):
        return Path('D:/'+value[7:])
    return Path(value)


def bound_json(reference):
    raw = local_path(reference['path']).read_bytes()
    if len(raw) != reference['bytes'] or hashlib.sha256(raw).hexdigest() != reference['sha256']:
        raise ValueError('Frozen campaign source changed: '+reference['path'])
    return json.loads(raw)


def settings(path):
    value = json.loads(Path(path).read_bytes())
    if (value['schema'] != 'r8_three_method_pilot_v1' or value['protocol_id'] != PROTOCOL
            or value['methods'] != list(METHODS) or value['seeds'] != [11]
            or value['period_s'] != 1e-9 or value['max_proposals_per_method'] != 12):
        raise ValueError('Exact R8 pilot scope required')
    for key, expected in {'search_work_s':5400,'search_tail_s':300,
                          'confirmation_phase_s':3900,'minimum_search_remaining_s':1560,
                          'minimum_confirmation_remaining_s':1920}.items():
        if value['budget'][key] != expected:
            raise ValueError('Declared R8 phase budget differs: '+key)
    proposal = bound_json(value['sources']['proposals'])
    baseline = bound_json(value['sources']['baseline'])
    bound_json(value['sources']['original_random_budget'])
    for reference in value['history'].values():
        bound_json(reference)
    if (proposal['protocol_id'] != 'GENUS_ASAP7_SHA256_RANDOM_V2'
            or len(proposal['legal_configurations']) != 36
            or len(proposal['full_orders']['11']) != 34
            or baseline['clock']['period_s'] != 1e-9):
        raise ValueError('Frozen source domain/order/baseline differs')
    if proposal['controls'] != {'MMM':MMM,'HHH':HHH}:
        raise ValueError('Frozen controls differ')
    return value, proposal


def normalize(result, action, method):
    if any(result.get(k) != action[k] for k in ('configuration', 'role', 'seed', 'index')):
        raise ValueError('Trial adapter returned a different actual selection')
    terminal = result.get('terminal') is True
    evidence = result.get('evidence_status')
    preservation = result.get('preservation_status')
    if not terminal:
        classification = 'observation_pending'
    elif evidence == 'valid' and preservation == 'pass' and result.get('execution_status') == 'completed':
        if type(result.get('ppa_feasible')) is not bool:
            raise ValueError('Actual PPA predicate missing')
        classification = 'valid_feasible' if result['ppa_feasible'] else 'valid_infeasible'
    elif result.get('classification') == 'terminal_configuration_failure' and result.get('configuration_failure_evidence'):
        classification = 'terminal_configuration_failure'
    else:
        classification = 'preservation_failed' if preservation in ('mismatch','fail') else 'evidence_invalid'
    row = {key:result.get(key) for key in ('run_id','configuration','role','seed','index',
        'terminal','execution_status','evidence_status','preservation_status','ppa_feasible',
        'area_library_area','area_unit','worst_setup_slack_s','complete_wall_s','native_wall_s',
        'native_cpu_s','source_result')}
    row.update(method=method, slot=action['slot'], classification=classification,
               eligible=classification == 'valid_feasible')
    if result.get('eligible') is not row['eligible']:
        raise ValueError('Eligibility contradicts actual evidence/PPA/proof classification')
    if classification in ('valid_feasible','valid_infeasible'):
        for key in ('area_library_area','complete_wall_s','worst_setup_slack_s'):
            value=row[key]
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                raise ValueError('Actual measurement missing or nonfinite: '+key)
        if row['area_library_area'] <= 0 or row['complete_wall_s'] <= 0 or row['area_unit'] != 'library_area':
            raise ValueError('Actual positive area/full-trial cost and library-area units required')
    return row


def rank(row):
    return row['area_library_area'], row['complete_wall_s'], canonical(row['configuration'])


def method_state(rows):
    controls=[]; proposals=[]; confirmation=None; reason=None; failures=0
    for position,row in enumerate(rows):
        if reason or confirmation is not None:
            raise ValueError('A consumed trial follows a stopped/confirmed method')
        if position < 2:
            expected = MMM if position == 0 else HHH
            if row['role'] != 'fresh_control' or row['index'] != position or row['configuration'] != expected:
                raise ValueError('Each method requires its own fresh MMM then HHH')
            controls.append(row)
            if row['classification'] not in ('valid_feasible','valid_infeasible'):
                reason=row['classification']
            elif position == 0 and not row['eligible']:
                reason='baseline_control_infeasible'
        elif row['role'] == 'random':
            if row['index'] != len(proposals) or len(proposals) >= 12:
                raise ValueError('Consumed proposal order/cap changed')
            if any(row['configuration'] == old['configuration'] for old in controls+proposals):
                raise ValueError('A configuration was retried or a control was cached as a proposal')
            proposals.append(row)
            if row['classification'] in ('valid_feasible','valid_infeasible'):
                failures=0
            elif row['classification'] == 'terminal_configuration_failure':
                failures+=1
                if failures >= 2:reason='two_consecutive_configuration_failures'
            else:reason=row['classification']
        elif row['role'] == 'confirmation':
            eligible=[x for x in controls+proposals if x['eligible']]
            if not eligible or row['configuration'] != min(eligible,key=rank)['configuration'] or row['index'] != 0:
                raise ValueError('Confirmation must be the single frozen observed winner')
            confirmation=row
            if not row['eligible']:
                reason='winner_unconfirmed'
            else:
                best=min(eligible,key=rank)
                area_spread=abs(best['area_library_area']-row['area_library_area'])/statistics.median([best['area_library_area'],row['area_library_area']])
                slack_delta=abs(best['worst_setup_slack_s']-row['worst_setup_slack_s'])
                if area_spread > .001 or slack_delta > 5e-12:reason='winner_unconfirmed'
        else:
            raise ValueError('Unexpected trial role')
    eligible=[x for x in controls+proposals if x['eligible']]
    best=min(eligible,key=rank) if eligible else None
    confirmed=confirmation if confirmation is not None and reason is None else None
    return {'controls':controls,'random_trials':proposals,'observed_best':best,
        'confirmed_selection':confirmed,'confirmation_attempt':confirmation,'stop_reason':reason,
        'random_attempts':len(proposals),'consecutive_terminal_failures':failures,
        'status':'complete' if confirmed and proposals else 'controls_only' if confirmed else 'incomplete'}


def next_selection(method, rows, proposal, phase_role):
    current=method_state(rows)
    action=next_random_action_from_state({'seeds':{'11':current}},proposal,
        seed=11,phase_role=phase_role,seeds=(11,),random_cap=12)
    detail={'selector':'frozen_random_prefix' if method=='random' else method}
    if action.get('action')=='next' and action['role']=='random' and method!='random':
        detail=r8_bo.select(method,proposal['legal_configurations'],rows)
        action['configuration']=detail['configuration']
    return action,detail


def history(events, proposal):
    rows={method:[] for method in METHODS};intents={};finished=set();closed={}
    for event in events:
        kind=event['event'];method=event.get('method')
        if kind=='trial_intent':
            run=event['run_id']
            if run in intents:raise ValueError('Duplicate consumed trial intent')
            previous=METHODS[:METHODS.index(method)]
            if any(method_state(rows[x])['status']!='complete' for x in previous):
                raise ValueError('Method launched before its predecessor completed')
            role='confirmation' if event['action']['role']=='confirmation' else 'search'
            wanted,detail=next_selection(method,rows[method],proposal,role)
            if wanted!=event['action'] or detail!=event['selection']:
                raise ValueError('Persisted selection differs from frozen inputs and consumed history')
            intents[run]=event
        elif kind=='trial_result':
            run=event['run_id']
            if run not in intents or run in finished:raise ValueError('Unmatched/duplicate trial result')
            intent=intents[run]
            if method!=intent['method']:raise ValueError('Result method differs from its intent')
            result=event['result']
            if result['run_id']!=run:raise ValueError('Result run differs')
            rows[method].append(result);method_state(rows[method]);finished.add(run)
        elif kind=='search_closed':
            if method in closed:raise ValueError('Search was closed more than once')
            closed[method]=event['reason']
    pending=set(intents)-finished
    pending.update(row['run_id'] for values in rows.values() for row in values if not row['terminal'])
    return rows,closed,sorted(pending)


def summary(rows, pending, config):
    methods={method:method_state(rows[method]) for method in METHODS}
    return {'schema':'r8_pilot_summary_v1','protocol_id':PROTOCOL,'methods':methods,
        'status':'complete' if not pending and all(x['status']=='complete' for x in methods.values()) else 'partial',
        'unresolved_intents':pending,'historical_failures_and_costs':config['history'],
        'original_conditional_C_complete':False,'multiseed_statistical_advantage_established':False,
        'method_order':list(METHODS),'host_time_confounding':'fixed sequential method order',
        'returned_artifacts':{k:v['confirmed_selection'] for k,v in methods.items()},
        'reranking_or_control_fallback_after_failed_confirmation':False}


def run(config_path, owner_root, context_path, preparation_path):
    from genus_random.closure_budget import ClosureBudget
    from r8_trial import run_trial
    config,proposal=settings(config_path)
    budget=ClosureBudget(owner_root)
    if budget.envelope['protocol_id'] != PROTOCOL:
        raise ValueError('Existing declared R8 owner required')
    RESULTS.mkdir(parents=True,exist_ok=True)
    ledger=Ledger(RESULTS/'events.jsonl')
    with FileLock(RESULTS/'.campaign.lock'):
        rows,closed,pending=history(ledger.events(),proposal)
        if pending:
            raise ValueError('Consumed intent remains unresolved; resume its actual operation, never retry: '+','.join(pending))
        for method in METHODS:
            state=method_state(rows[method])
            if state['status']=='complete':continue
            if state['stop_reason']:break
            for phase_role in ('search','confirmation'):
                phase='R8_'+method+('_search' if phase_role=='search' else '_confirm')
                if phase_role=='search' and method in closed:continue
                if phase_role=='confirmation' and method_state(rows[method])['confirmation_attempt'] is not None:continue
                phases=budget.phases()
                if phase not in phases:budget.start(phase)
                budget.active(phase)
                stop=None
                while True:
                    action,selection=next_selection(method,rows[method],proposal,phase_role)
                    if action['action']!='next':stop=action.get('reason',action['action']);break
                    minimum=config['budget']['minimum_search_remaining_s' if phase_role=='search' else 'minimum_confirmation_remaining_s']
                    if budget.remaining(phase)<minimum:stop='insufficient_complete_trial_allowance';break
                    run_id='r8_'+method+'_s11_'+action['slot']
                    ledger.append({'event':'trial_intent','method':method,'run_id':run_id,
                        'action':action,'selection':selection,'phase_id':phase,
                        'observed_utc':time.time(),'consumed_before_adapter_call':True})
                    operation_class={'fresh_control':'fresh_control_sha_trial','random':'random_sha_trial',
                                     'confirmation':'confirmation_sha_trial'}[action['role']]
                    # Exceptions deliberately retain the unmatched consumed intent.
                    # No new ID, automatic retry or replacement result is created.
                    result=run_trial(run_id=run_id,configuration=action['configuration'],role=action['role'],method=method,
                        seed=11,index=action['index'],owner_root=owner_root,phase_id=phase,
                        operation_class=operation_class,context_path=context_path,preparation_path=preparation_path)
                    normalized=normalize(result,action,method)
                    # The owner clock includes acquisition selection, transport,
                    # validation and parsing. Do not substitute a sum of native
                    # or trial durations for the equal-budget anytime x-axis.
                    elapsed=budget._charge(budget.active(phase))
                    normalized.update(owner_phase_id=phase,owner_phase_elapsed_s=elapsed,
                        cumulative_search_elapsed_s=elapsed if phase_role=='search' else None,
                        confirmation_elapsed_s=elapsed if phase_role=='confirmation' else None)
                    result=dict(result,campaign_timing={key:normalized[key] for key in
                        ('owner_phase_id','owner_phase_elapsed_s','cumulative_search_elapsed_s','confirmation_elapsed_s')})
                    atomic_json(RESULTS/(run_id+'.json'),result)
                    ledger.append({'event':'trial_result','method':method,'run_id':run_id,'result':normalized})
                    rows[method].append(normalized)
                    state=method_state(rows[method])
                    atomic_json(RESULTS/'summary.json',summary(rows,[],config))
                    if not normalized['terminal']:
                        return summary(rows,[run_id],config)
                    if state['stop_reason']:stop=state['stop_reason'];break
                    if phase_role=='confirmation':stop='single_confirmation_complete';break
                if phase_role=='search':
                    ledger.append({'event':'search_closed','method':method,'reason':stop,
                        'cumulative_search_elapsed_s':budget._charge(budget.active(phase))})
                    closed[method]=stop
                state=method_state(rows[method])
                budget.finish(phase,'incomplete' if state['stop_reason'] or phase_role=='confirmation' and state['status']!='complete' else 'complete',
                    {'reason':stop,'method':method,'trial_ids':[x['run_id'] for x in rows[method]]})
                if state['stop_reason']:break
            if method_state(rows[method])['status']!='complete':break
        output=summary(rows,[],config)
        atomic_json(RESULTS/'summary.json',output)
        return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=ROOT/'config/r8_campaign.json')
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--describe',action='store_true');mode.add_argument('--run',action='store_true')
    for name in ('owner','context','preparation'):parser.add_argument('--'+name,type=Path)
    args=parser.parse_args()
    if args.describe:
        config,proposal=settings(args.config)
        print(json.dumps({'scope':config,'seed11_first_proposal':proposal['full_orders']['11'][0],
                          'maximum_trials':45,'maximum_method_phase_seconds':28800,'native_started':False}))
        return 0
    if any(getattr(args,k) is None for k in ('owner','context','preparation')):
        parser.error('--run requires --owner --context --preparation')
    result=run(args.config,args.owner,args.context,args.preparation)
    print(json.dumps({'status':result['status'],'summary':str(RESULTS/'summary.json')}))
    return 0 if result['status']=='complete' else 2


if __name__=='__main__':
    raise SystemExit(main())
