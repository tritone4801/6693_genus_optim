#!/usr/bin/env python3
"""Pure proposal policy for audited observations; no native execution or PPA claims.

Only the supplied observation history is visible. Costs are carried through by
the evaluator; this policy does not estimate or replace owner elapsed time.
"""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path

STATUSES = {'valid_feasible', 'valid_infeasible', 'tool_error', 'timeout',
            'proof_unknown', 'proof_failed', 'incomplete'}

def validate_catalog(catalog):
    if not isinstance(catalog, dict) or catalog.get('schema') not in {'r9_offline_action_catalog_v1', 'r9_1_action_catalog_v2'}:
        raise ValueError('Unknown catalog schema')
    body = {key: value for key, value in catalog.items() if key != 'catalog_sha256'}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if digest != catalog.get('catalog_sha256'):
        raise ValueError('Catalog identity mismatch')
    variants = {row['candidate_id']: row for row in catalog['variants']}
    r9_1 = catalog['schema'] == 'r9_1_action_catalog_v2'
    if len(variants) != (19 if r9_1 else 16) or len(catalog['actions']) != (57 if r9_1 else 48):
        raise ValueError('R9 same-state domain must contain 16 variants and 48 actions')
    if len(variants) != len(catalog['variants']) or len({r['action_id'] for r in catalog['actions']}) != len(catalog['actions']):
        raise ValueError('Duplicate catalog variant/action')
    if r9_1:
        if catalog.get('native_authorization') is not False:
            raise ValueError('An offline catalog cannot grant native authorization')
        if not {'rotate16', 'queue', 'queue_balanced'}.issubset(variants):
            raise ValueError('Missing separate structural variants')
        for variant in variants.values():
            changed_state = variant['transforms']['w_schedule'] != 'original'
            if variant['proof_scope'] != ('full_top_sequential' if changed_state else 'same_state'):
                raise ValueError('Structural action masquerades as same-state')
            q = variant.get('qualification', {})
            if (set(q) != {'described', 'locally_checked', 'native_proof_qualified', 'admitted'} or
                    any(type(v) is not bool for v in q.values()) or not q['described'] or
                    q['native_proof_qualified'] or q['admitted']):
                raise ValueError('Invalid offline qualification claims')
    for row in catalog['actions']:
        features = row.get('features')
        if (not isinstance(features, list) or len(features) != (5 if r9_1 else 4) or
                any(type(x) is not int or x not in (0, 1) for x in features[:4]) or
                (r9_1 and (type(features[4]) is not int or features[4] not in (0, 1, 2)))):
            raise ValueError('Each action must have four binary features')
        if row['variant_id'] not in variants or variants[row['variant_id']]['features'] != features:
            raise ValueError('Variant/action feature mismatch')
        if r9_1 and row.get('proof_scope') != variants[row['variant_id']]['proof_scope']:
            raise ValueError('Action proof scope mismatch')
        if row['recipe_id'] not in {'MMM', 'MME', 'HHE'} or row['action_id'] != row['variant_id'] + '__' + row['recipe_id']:
            raise ValueError('Invalid action identity')
    action_ids = {row['action_id'] for row in catalog['actions']}
    initial = catalog.get('shared_initial_actions')
    if initial != ['original__MMM', 'original__MME', 'original__HHE'] or not set(initial).issubset(action_ids):
        raise ValueError('Invalid shared initialization')
    if len(catalog['screen_order']) != len(set(catalog['screen_order'])) or not set(catalog['screen_order']).issubset(variants):
        raise ValueError('Invalid screen order')

def finite_number(value, label, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{label} must be a finite number')
    if value < 0 or (positive and value <= 0):
        raise ValueError(f'{label} must be nonnegative/positive as applicable')
    return value

def select(catalog, observations, method, seed, branch=None):
    validate_catalog(catalog)
    if method not in {'random', 'structured_local'}:
        raise ValueError('Unknown policy')
    r9_1 = catalog['schema'] == 'r9_1_action_catalog_v2'
    if r9_1 and method != 'structured_local':
        raise ValueError('R9.1 optional random/BO comparison is not enabled')
    if branch not in {None, 'same_state_factorial', 'qualified_structural_focus', 'stop'}:
        raise ValueError('Unknown predeclared branch')
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError('Seed must be an integer')
    actions = {row['action_id']: row for row in catalog['actions']}
    if len(actions) != len(catalog['actions']):
        raise ValueError('Duplicate catalog action')
    seen = set(); feasible = []; costs = 0
    for row in observations:
        key = row['action_id']
        if key not in actions or key in seen:
            raise ValueError('Foreign/duplicate action; confirmations belong outside search history')
        if row['status'] not in STATUSES:
            raise ValueError('Unknown result status')
        if row.get('independently_validated') is not True:
            raise ValueError('Proposal history must come from independently audited receipts')
        costs += finite_number(row['complete_wall_s'], 'complete_wall_s')
        if row['status'] == 'valid_feasible':
            finite_number(row['library_area'], 'library_area', positive=True)
            feasible.append(row)
        seen.add(key)
    if any(row['status'] == 'incomplete' for row in observations):
        return {'action_id': None, 'reason': 'reconcile_incomplete_operation_before_new_proposal', 'trial_wall_sum_s': costs}
    pending = [key for key in actions if key not in seen]
    if r9_1:
        variants = {row['candidate_id']: row for row in catalog['variants']}
        pending = [key for key in pending if actions[key]['variant_id'] == 'original' or
                   variants[actions[key]['variant_id']]['qualification']['locally_checked']]
    if not pending:
        return {'action_id': None, 'reason': 'local_qualification_required' if r9_1 and len(seen) < len(actions) else 'domain_exhausted', 'trial_wall_sum_s': costs}
    for key in catalog['shared_initial_actions']:
        if key not in seen:
            return {'action_id': key, 'reason': 'shared_original_RTL_initialization', 'trial_wall_sum_s': costs}
    def seeded_rank(key):
        return hashlib.sha256(f'{seed}:{key}'.encode()).digest(), key
    original = [row for row in feasible if actions[row['action_id']]['variant_id'] == 'original']
    if not original:
        return {'action_id': None, 'reason': 'no_admitted_original_RTL_baseline', 'trial_wall_sum_s': costs}
    if method == 'random':
        permutation = sorted(actions)
        random.Random(seed).shuffle(permutation)
        key = next(key for key in permutation if key in pending)
        reason = 'seeded_permutation_without_replacement'
    else:
        ref = min(original, key=lambda row: (row['library_area'], row['action_id']))
        recipe = actions[ref['action_id']]['recipe_id']
        key = next((v + '__' + recipe for v in catalog['screen_order'] if v + '__' + recipe in pending), None)
        reason = 'predeclared_single_factor_and_pair_screen'
        if key is None:
            if r9_1 and branch in {None, 'stop'}:
                return {'action_id': None, 'reason': 'pilot_complete_branch_decision_required' if branch is None else 'predeclared_stop_branch',
                        'trial_wall_sum_s': costs, 'native_launches': 0}
            if r9_1:
                if branch == 'same_state_factorial':
                    pending = [k for k in pending if variants[actions[k]['variant_id']]['proof_scope'] == 'same_state' and actions[k]['recipe_id'] == recipe]
                else:
                    pending = [k for k in pending if variants[actions[k]['variant_id']]['proof_scope'] == 'full_top_sequential']
                if not pending:
                    return {'action_id': None, 'reason': 'selected_branch_domain_exhausted', 'trial_wall_sum_s': costs}
            best = min(feasible, key=lambda row: (row['library_area'], row['action_id']))
            incumbent = actions[best['action_id']]
            def local_rank(action_id):
                action = actions[action_id]
                distance = sum(x != y for x, y in zip(action['features'], incumbent['features']))
                distance += action['recipe_id'] != incumbent['recipe_id']
                return distance, sum(action['features']), seeded_rank(action_id)
            key = min(pending, key=local_rank)
            reason = 'nearest_unmeasured_neighbor_of_best_feasible'
    return {'action_id': key, 'reason': reason, 'trial_wall_sum_s': costs,
            'owner_elapsed_s': None, 'native_launches': 0, 'seed': seed, 'method': method}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--history', type=Path, required=True, help='Audited search history JSON list; [] for offline first proposal')
    parser.add_argument('--method', choices=['random', 'structured_local'], required=True)
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--branch', choices=['same_state_factorial', 'qualified_structural_focus', 'stop'])
    args = parser.parse_args()
    result = select(json.loads(args.catalog.read_text()), json.loads(args.history.read_text()), args.method, args.seed, args.branch)
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
