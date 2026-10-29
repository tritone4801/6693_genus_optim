"""Deterministic R9.2 search over a verified, chronological E-prefix only."""
from __future__ import annotations
from collections import Counter
import hashlib
import json
import math
from native.identity import digest,require_digest

PILOT=['combo_t1_w0_b1_d1','round_csa_t1','wrapper_flat','round_csa_fused',
       'wrapper_banked','wrapper_onehot','round_fused_wrapper_banked','round_fused_wrapper_onehot']
MECHANISMS={PILOT[0]:'legacy',PILOT[1]:'round',PILOT[3]:'round',
            PILOT[2]:'wrapper',PILOT[4]:'wrapper',PILOT[5]:'wrapper',
            PILOT[6]:'interaction',PILOT[7]:'interaction'}
POLICY={'schema':'r9_2_search_policy_v1','pilot_order':PILOT,'minimum_pilots':6,
        'recipes':['MMM','MME','HHE'],'max_screen_attempts':18,
        'extension_requires':'valid_feasible_area_below_min_fresh_baseline',
        'ranking':'descending_observed_gain_fraction_per_complete_wall_then_area_variant_recipe',
        'mechanisms':MECHANISMS,'max_extensions_per_mechanism':4,
        'repeat_action':False,'full_prefix_replay':True,'native_authorization':False,
        'structural_lane':{'enabled':False}}


def validate_catalog(catalog):
    if catalog.get('schema')!='r9_2_action_catalog_v1':raise ValueError('R9.2 catalog required')
    body={k:v for k,v in catalog.items() if k!='catalog_sha256'}
    expected=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if catalog.get('catalog_sha256')!=expected:raise ValueError('Catalog identity mismatch')
    variants={v['candidate_id']:v for v in catalog['variants']}
    if set(variants)!={'original',*PILOT} or len(catalog['variants'])!=9:
        raise ValueError('R9.2 requires exactly the nine registered variants')
    if catalog.get('native_authorization') is not False:raise ValueError('Catalog cannot grant native authorization')
    if catalog.get('screen_order')!=PILOT:raise ValueError('R9.2 pilot order changed')
    if catalog.get('shared_initial_actions')!=['original__MMM','original__MME','original__HHE']:
        raise ValueError('R9.2 baseline initialization changed')
    for variant in variants.values():
        if variant.get('proof_scope')!='same_state':raise ValueError('Structural lane is disabled')
        q=variant.get('qualification',{})
        if (set(q)!={'described','locally_checked','native_proof_qualified','admitted'}
            or any(type(v) is not bool for v in q.values()) or not q['described']
            or q['native_proof_qualified'] or q['admitted']):
            raise ValueError('Invalid offline qualification claims')
        require_digest(variant.get('sources_sha256'),'variant sources_sha256')
    actions=catalog['actions']
    if len(actions)!=27 or len({a['action_id'] for a in actions})!=27:raise ValueError('R9.2 requires 27 distinct actions')
    expected_actions={v+'__'+r for v in variants for r in POLICY['recipes']}
    if {a['action_id'] for a in actions}!=expected_actions:raise ValueError('Missing/foreign R9.2 action')
    for action in actions:
        if action['action_id']!=action['variant_id']+'__'+action['recipe_id']:
            raise ValueError('Action identity mismatch')
        require_digest(action.get('recipe_sha256'),'recipe_sha256')
        if action.get('proof_scope')!='same_state':raise ValueError('Action proof scope changed')
    return variants


def validate_frozen_policy(contract):
    if contract.get('execution_profile')!='r9_2':raise ValueError('R9.2 execution profile is not frozen')
    policy=contract.get('search_policy')
    if digest(policy)!=digest(POLICY):raise ValueError('Unsupported or relaxed R9.2 search policy')
    if contract['content'].get('search_policy_sha256')!=digest(policy):
        raise ValueError('Frozen R9.2 search policy identity mismatch')


def next_action(prefix,recipe,baseline_area):
    """Return an action using only results already present in this prefix."""
    if len(prefix)<len(PILOT):return PILOT[len(prefix)],recipe
    if len(prefix)>=18:return None
    keys={(r['candidate']['variant_id'],r['candidate']['recipe_id']) for r in prefix}
    extensions=Counter(MECHANISMS[r['candidate']['variant_id']] for r in prefix[len(PILOT):])
    ranked=[]
    for row in prefix:
        variant=row['candidate']['variant_id']
        if row['status']!='valid_feasible' or row['area_library_area']>=baseline_area:continue
        wall=row.get('complete_wall_s')
        if isinstance(wall,bool) or not isinstance(wall,(int,float)) or not math.isfinite(wall) or wall<=0:
            raise ValueError('Positive measured complete wall is required for extension ranking')
        if extensions[MECHANISMS[variant]]>=4:continue
        score=(baseline_area-row['area_library_area'])/baseline_area/wall
        for target in POLICY['recipes']:
            if target!=recipe and (variant,target) not in keys:
                ranked.append((-score,row['area_library_area'],variant,target))
    if not ranked:return None
    _,_,variant,target=min(ranked)
    return variant,target


def verify_prefix(screen,recipe,baseline_area):
    prefix=[]
    previous_end=None
    for row in screen:
        if row.get('role')!='search':raise ValueError('Foreign diagnostic role in R9.2 E history')
        if previous_end is not None and row['native']['started_at']<previous_end:
            raise ValueError('R9.2 search history is not chronological/serial')
        expected=next_action(prefix,recipe,baseline_area)
        actual=(row['candidate']['variant_id'],row['candidate']['recipe_id'])
        if actual!=expected:raise ValueError('R9.2 search prefix deviates from its frozen deterministic decision')
        prefix.append(row);previous_end=row['native']['ended_at']


def plan_screen(contract,catalog,rows,owner,now,recipe,*,intent,choose_winner,result):
    baseline=min(r['area_library_area'] for r in rows if r['phase']=='baseline'
                 and r['candidate']['recipe_id']==recipe and r['status']=='valid_feasible')
    screen=[r for r in rows if r['phase']=='screen_and_refine']
    verify_prefix(screen,recipe,baseline)
    action=next_action(screen,recipe,baseline)
    expansion_stop=None
    if action is not None:
        proposed=intent('screen_and_refine',*action,'search',rows,owner,now,catalog,contract)
        if proposed['action']!='stop':return proposed
        if len(screen)<6:return proposed
        if proposed['reason'] not in {'phase_or_owner_execution_allowance_exhausted','phase_attempt_cap_reached'}:
            return proposed
        expansion_stop=proposed
    if len(screen)<6:return result('stop','minimum_six_r9_2_pilots_incomplete')
    winner=choose_winner(rows,recipe,contract,now)
    if winner is not None:
        return result('persist_winner_lock','freeze_observed_best_before_fresh_final_phase',
                      winner_lock=winner,expansion_stop=expansion_stop)
    # An inconclusive tool/proof failure is retained as a capability limitation,
    # never transformed into a qualified no-gain research closure.
    if any(r['status'] in {'tool_error','timeout','proof_unknown','incomplete','rejected'} for r in screen):
        return result('stop','screening_capability_unresolved_cannot_claim_no_gain',expansion_stop=expansion_stop)
    stop=contract.get('study_stop',{})
    if (stop.get('kind')!='bounded_screen_closed' or stop.get('registered_at',float('inf'))>contract['frozen_at']
        or stop.get('minimum_screen_attempts')!=6 or stop.get('required_variants')!=PILOT[:6]):
        return result('stop','no_winner_and_predeclared_no_gain_closure_not_satisfied')
    return result('close_no_gain','bounded_r9_2_screen_closed_without_confirmed_improvement',
                  study_closure={'condition_id':stop['condition_id'],'evidence_run_ids':[r['run_id'] for r in screen]},
                  completion_gate_required=True,expansion_stop=expansion_stop)
