#!/usr/bin/env python3
"""Pure R9.1 campaign scheduling over freshly validated native history.

This CLI never launches EDA, creates owners or grants resource admission. The
runtime persists returned locks/decisions, obtains a fresh admission and runs
the bound intent. Final completion is exclusively protocol.completion's job.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from native.identity import digest, finite
from protocol import evidence, completion
from tools.select_next import validate_catalog
from tools import r9_2_policy

PHASE_LIMITS = completion.PHASES
PILOT = ['bool_factored', 't1_balanced', 'w_balanced', 'w_decoded', 'rotate16', 'all_same_state']


def result(action, reason, **extra):
    return {'schema': 'r9_1_offline_campaign_intent_v1', 'action': action, 'reason': reason,
            'native_launches': 0, 'native_authorization': False,
            'winner_confirmed': False, 'target_met': False, **extra}


def mapping_diagnostics(receipt, evidence_root):
    """Text/histogram diagnostics are never connectivity or formal proof."""
    files = completion.artifact_files(receipt['native']['artifacts'], evidence_root)
    if not {'final_netlist', 'leaf_areas'}.issubset(files):
        return None
    netlist = files['final_netlist'][0].read_text()
    stripped = re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/',
                      lambda match: match[0] if match[0].startswith('"') else '', netlist)
    # Blank lines left by comments and trailing whitespace are non-semantic.
    normalized = '\n'.join(line.rstrip() for line in stripped.splitlines() if line.strip()) + '\n'
    leaves = json.loads(files['leaf_areas'][0].read_text())
    histogram = dict(sorted(Counter(leaf['cell_type'] for leaf in leaves).items()))
    return {'raw_netlist_sha256': files['final_netlist'][1],
            'comment_stripped_text_sha256': hashlib.sha256(normalized.encode()).hexdigest(),
            'cell_histogram': histogram, 'histogram_sha256': digest(histogram),
            'diagnostic_only_not_equivalence': True}


def validate_history(contract, receipts, ledger, root, *, allow_synthetic=False):
    """Validate raw bindings before the scheduler can select a stronger baseline."""
    base = completion.validate_contract(contract)
    operations = {event['operation_id'] for event in ledger}
    reported = {r['native']['operation_id'] for r in receipts}
    if operations != reported or any(not r['native'].get('terminal') for r in receipts):
        return None  # caller must reconcile the existing operation
    rows = []
    processes, stages, runs = set(), set(), set()
    for receipt in receipts:
        is_q = receipt['native']['phase'] == 'qualification'
        row = (completion.qualification_receipt(receipt, base, allow_synthetic=allow_synthetic) if is_q
               else evidence.validate_receipt(receipt, base, allow_synthetic=allow_synthetic))
        if is_q:
            fixture = contract.get('qualification_fixtures', {}).get(receipt['native'].get('fixture_id'))
            if (fixture is None or receipt['proof']['status'] != fixture['expected_proof_status'] or
                    receipt['candidate']['sources_sha256'] != fixture['candidate_sources_sha256']):
                raise ValueError('Qualification fixture did not produce its predeclared result')
        native, files = completion.check_execution(receipt, contract, root)
        completion.check_precheck(receipt, contract)
        completion.check_stages(receipt, files, stages)
        identity = completion.process_key(native['process'], native['process']['host'])
        if identity in processes or row['run_id'] in runs:
            raise ValueError('Repeated native process/run identity cannot create a fresh trial')
        if row['cost_final'] is not True:
            raise ValueError('Final cost is required before scheduling another operation')
        processes.add(identity); runs.add(row['run_id'])
        rows.append(dict(row, native=native, phase=native['phase'],
                         mapping=mapping_diagnostics(receipt, root) if row['status'] == 'valid_feasible' else None))
    completion.check_ledger(receipts, ledger)
    return rows


def _intent(phase, variant, recipe, role, rows, owner, now, catalog, contract, **extra):
    windows = owner.get('phase_windows', {})
    if phase not in windows:
        minimum = 60 if phase == 'qualification' else 1260
        if owner['deadline'] - 600 - now <= minimum:
            return result('stop', 'phase_or_owner_execution_allowance_exhausted', phase=phase,
                          remaining_execution_s=max(0, owner['deadline'] - 600 - now))
        return result('enter_phase', 'open_new_phase_with_fixed_cap', phase=phase,
                      max_s=PHASE_LIMITS[phase][0], max_attempts=PHASE_LIMITS[phase][1])
    window = windows[phase]
    if window.get('ended_at') is not None:
        return result('stop', 'phase_already_closed_cannot_reopen', phase=phase)
    deadline = min(finite(window['deadline'], 'phase deadline'), owner['deadline'] - 600)
    if deadline > window['started_at'] + PHASE_LIMITS[phase][0]:
        raise ValueError('Phase deadline exceeds fixed duration')
    if now < window['started_at']:
        raise ValueError('Current time predates active phase')
    allowance = deadline - now
    minimum = 60 if phase == 'qualification' else 1260
    if allowance <= minimum:
        return result('stop', 'phase_or_owner_execution_allowance_exhausted', phase=phase,
                      remaining_execution_s=max(0, allowance))
    attempted = sum(row['phase'] == phase for row in rows)
    if attempted >= PHASE_LIMITS[phase][1]:
        return result('stop', 'phase_attempt_cap_reached', phase=phase)
    if phase != 'qualification' and sum(row['phase'] != 'qualification' for row in rows) >= 27:
        return result('stop', 'owner_attempt_cap_reached')
    if phase == 'qualification':
        return result('run_qualification', 'predeclared_proof_only_fixture', phase=phase,
                      role='diagnostic', execution_deadline=min(now + 900, deadline), **extra)
    variants = {v['candidate_id']: v for v in catalog['variants']}
    if variant not in variants:
        raise ValueError('Action references an unregistered variant')
    v = variants[variant]
    if not v['qualification']['locally_checked']:
        return result('stop', 'candidate_local_qualification_missing', variant_id=variant)
    if phase == 'screen_and_refine' and v['proof_scope'] == 'full_top_sequential':
        structural_ids = {name for name, row in variants.items() if row['proof_scope'] == 'full_top_sequential'}
        used = sum(stage['elapsed_s'] for row in rows if row['phase'] == phase and
                   row['candidate']['variant_id'] in structural_ids for stage in row['native'].get('stages', [])
                   if stage['name'] in {'precheck', 'final_proof'})
        if 3600 - used < 900:
            return result('stop', 'structural_proof_budget_cannot_cover_another_bounded_trial',
                          structural_proof_used_s=used)
    action = next(a for a in catalog['actions'] if a['variant_id'] == variant and a['recipe_id'] == recipe)
    bound = {'variant_id': variant, 'sources_sha256': contract['evidence_contract']['variants'][variant],
             'recipe_id': recipe, 'recipe_sha256': action['recipe_sha256']}
    return result('run', 'fresh_bound_trial', phase=phase, role=role,
                  attempt_index=attempted + 1, action_id=action['action_id'], candidate=bound,
                  spec={'candidate_id': variant, 'transforms': v['transforms']},
                  proof_scope=v['proof_scope'], execution_deadline=min(now + 3000, deadline), **extra)


def _baseline_lock(rows, now):
    controls = [r for r in rows if r['phase'] == 'baseline'][:3]
    feasible = [r for r in controls if r['status'] == 'valid_feasible']
    if not feasible:
        return None
    best = min(feasible, key=lambda row: (row['area_library_area'], row['candidate']['recipe_id']))
    return {'recipe_id': best['candidate']['recipe_id'], 'locked_at': now,
            'selection_run_ids': [r['run_id'] for r in controls]}


def choose_branch(rows, baseline_recipe, now):
    selected = [r for r in rows if r['phase'] == 'baseline' and r['candidate']['recipe_id'] == baseline_recipe]
    baseline_area = min(r['area_library_area'] for r in selected)
    reference = selected[0].get('mapping')
    screen = [r for r in rows if r['phase'] == 'screen_and_refine']
    same = [r for r in screen if r['candidate']['variant_id'] not in {'rotate16', 'queue', 'queue_balanced'}]
    structural = [r for r in screen if r['candidate']['variant_id'] in {'rotate16', 'queue', 'queue_balanced'}]
    def signal(row):
        if row['status'] != 'valid_feasible':
            return False
        mapped = row.get('mapping')
        return (row['area_library_area'] != baseline_area or
                (mapped is not None and reference is not None and
                 any(mapped[k] != reference[k] for k in ('comment_stripped_text_sha256', 'histogram_sha256'))))
    if any(signal(r) for r in same):
        branch, reason = 'same_state_factorial', 'measured_same_state_mapping_or_quality_signal'
    elif any(signal(r) for r in structural):
        branch, reason = 'qualified_structural_focus', 'structural_mapping_signal_with_weak_same_state_pilot'
    else:
        branch, reason = 'stop', 'measured_pilot_plateau_or_proof_capability_limit'
    return {'branch': branch, 'decided_at': now, 'reason': reason,
            'evidence_run_ids': [r['run_id'] for r in screen],
            'baseline_recipe': baseline_recipe,
            'unmeasured_global_optimality_claim': False}


def _choose_winner(rows, recipe, contract, now):
    baseline = [r for r in rows if r['candidate']['variant_id'] == 'original' and r['candidate']['recipe_id'] == recipe and r['phase'] != 'qualification']
    denominator = min(r['area_library_area'] for r in baseline)
    screen = [r for r in rows if r['phase'] == 'screen_and_refine' and r['role'] == 'search']
    feasible = [r for r in screen if r['status'] == 'valid_feasible' and r['area_library_area'] < denominator]
    for row in sorted(feasible, key=lambda r: (r['area_library_area'], r['candidate']['variant_id'], r['candidate']['recipe_id'])):
        key = completion.candidate_key(row['candidate'])
        if any(completion.candidate_key(r['candidate']) == key and r['status'] != 'valid_feasible' for r in screen):
            continue
        return {'candidate': row['candidate'], 'locked_at': now, 'content': contract['content'],
                'selection_run_ids': [r['run_id'] for r in rows if r['phase'] != 'qualification'],
                'selection_rule': 'minimum_feasible_observed_area_strict_repeat_policy'}
    return None


def _plan_rows(contract, catalog, rows, owner, now):
    """Internal policy entry for already validated rows; runtime uses next_intent."""
    finite(now, 'now')
    r9_2=catalog.get('schema')=='r9_2_action_catalog_v1'
    if r9_2:
        r9_2_policy.validate_catalog(catalog)
        r9_2_policy.validate_frozen_policy(contract)
    else:
        validate_catalog(catalog)
    if catalog['schema'] not in {'r9_1_action_catalog_v2','r9_2_action_catalog_v1'}:
        raise ValueError('The production planner requires the separate R9.1 catalog')
    if contract['content'].get('catalog_sha256') != catalog['catalog_sha256']:
        raise ValueError('Catalog differs from the frozen content contract')
    for key in ('owner_id', 'campaign_id', 'epoch_id'):
        if owner.get(key) != contract.get(key):
            raise ValueError('Owner identity mismatch: ' + key)
    if owner.get('unresolved_rejections'):
        return result('stop', 'unresolved_rejected_evidence')
    if owner.get('status') not in {'active', 'running', 'open'}:
        return result('stop', 'owner_not_active_cannot_reopen')
    if not owner['started_at'] <= now <= owner['deadline'] <= owner['started_at'] + 28800:
        return result('stop', 'owner_time_expired_or_invalid')
    counts = Counter(r['phase'] for r in rows)
    if any(counts[p] > cap[1] for p, cap in PHASE_LIMITS.items()):
        raise ValueError('History already exceeds a fixed phase attempt cap')
    if sum(counts[p] for p in counts if p != 'qualification') > 27:
        raise ValueError('History exceeds total candidate attempt cap')
    run_ids = [r['run_id'] for r in rows]
    if len(set(run_ids)) != len(run_ids):
        raise ValueError('Duplicate run cannot count as a fresh attempt')
    for row in rows:
        if row['native']['ended_at'] > now:
            raise ValueError('Future result cannot guide the schedule')
        window = owner.get('phase_windows', {}).get(row['phase'])
        if window is None:
            raise ValueError('Historical operation has no phase window')
        native = row['native']
        if not window['started_at'] <= native['started_at'] <= native['ended_at'] <= min(window['deadline'], owner['deadline'] - 600):
            raise ValueError('Historical operation violates phase/owner reserve')
    q = [r for r in rows if r['phase'] == 'qualification']
    fixtures = contract.get('qualification_fixtures', {})
    fixture_order = sorted(fixtures, key=lambda name:(name != 'positive_reference',name))
    for fixture_id in fixture_order:
        fixture = fixtures[fixture_id]
        found = [r for r in q if r['native'].get('fixture_id') == fixture_id]
        if not found:
            return _intent('qualification', None, None, 'diagnostic', rows, owner, now, catalog, contract, fixture_id=fixture_id)
        if len(found) != 1 or found[0]['status'] != 'diagnostic_expected_result':
            return result('stop', 'native_qualification_failed_no_automatic_retry', fixture_id=fixture_id)
    baselines = [r for r in rows if r['phase'] == 'baseline']
    expected_recipes = ['MMM', 'MME', 'HHE']
    if r9_2 and any(row['candidate']['variant_id']!='original' or row['candidate']['recipe_id']!=recipe
                    for row,recipe in zip(baselines[:3],expected_recipes)):
        raise ValueError('R9.2 original controls deviate from frozen recipe order')
    if len(baselines) < 3:
        for row, recipe in zip(baselines, expected_recipes):
            if row['candidate']['variant_id'] != 'original' or row['candidate']['recipe_id'] != recipe:
                raise ValueError('Initial baseline schedule deviates from frozen MMM/MME/HHE order')
            if row['status'] not in {'valid_feasible', 'valid_infeasible'}:
                return result('stop', 'baseline_control_unqualified_no_automatic_retry')
        return _intent('baseline', 'original', expected_recipes[len(baselines)], 'baseline', rows, owner, now, catalog, contract)
    if ({r['candidate']['recipe_id'] for r in baselines[:3]} != set(expected_recipes) or
            any(r['candidate']['variant_id'] != 'original' or r['status'] not in {'valid_feasible', 'valid_infeasible'} for r in baselines[:3])):
        return result('stop', 'three_predeclared_baseline_controls_not_qualified')
    computed = _baseline_lock(rows, now)
    if computed is None:
        return result('stop', 'no_feasible_original_baseline')
    lock = contract.get('baseline_lock')
    if lock is None:
        return result('persist_baseline_lock', 'select_strongest_qualified_original_recipe', baseline_lock=computed)
    if lock['recipe_id'] != computed['recipe_id'] or lock['selection_run_ids'] != computed['selection_run_ids']:
        raise ValueError('Baseline lock changed the denominator or initial control set')
    if max(r['native']['ended_at'] for r in baselines[:3]) > lock['locked_at'] or lock['locked_at'] > now:
        raise ValueError('Baseline lock has inconsistent timing')
    if any(r['native']['started_at'] < lock['locked_at'] for r in baselines[3:]):
        raise ValueError('Baseline repeat began before selection lock')
    recipe = lock['recipe_id']
    repeats = [r for r in baselines if r['candidate']['recipe_id'] == recipe]
    if any(r['status'] != 'valid_feasible' for r in repeats):
        return result('stop', 'strict_nonpassing_selected_baseline_repeat')
    if len(baselines) < 5:
        return _intent('baseline', 'original', recipe, 'baseline', rows, owner, now, catalog, contract)
    if len(repeats) != 3 or len(baselines) != 5:
        raise ValueError('Selected baseline requires exactly two additional fresh repeats')
    screen = [r for r in rows if r['phase'] == 'screen_and_refine']
    keys = [(r['candidate']['variant_id'], r['candidate']['recipe_id']) for r in screen]
    if len(set(keys)) != len(keys):
        raise ValueError('Screening retries or duplicate pilot attempts are not allowed')
    if r9_2:
        r9_2_policy.verify_prefix(screen,recipe,min(r['area_library_area'] for r in repeats))
    winner = contract.get('winner_lock')
    if winner is None:
        if r9_2:
            return r9_2_policy.plan_screen(contract,catalog,rows,owner,now,recipe,
                intent=_intent,choose_winner=_choose_winner,result=result)
        for variant in PILOT:
            if (variant, recipe) not in keys:
                return _intent('screen_and_refine', variant, recipe, 'search', rows, owner, now, catalog, contract)
        branch = contract.get('branch_decision')
        if branch is None:
            return result('persist_branch_decision', 'pilot_complete_choose_evidence_based_branch',
                          branch_decision=choose_branch(rows, recipe, now))
        if branch['branch'] not in {'same_state_factorial', 'qualified_structural_focus', 'stop'}:
            raise ValueError('Unknown frozen refinement branch')
        if branch.get('baseline_recipe') != recipe or not set(branch.get('evidence_run_ids', [])).issubset(run_ids):
            raise ValueError('Refinement branch evidence mismatch')
        remaining = []
        if branch['branch'] == 'same_state_factorial':
            same = [v['candidate_id'] for v in catalog['variants'] if v['proof_scope'] == 'same_state' and v['candidate_id'] != 'original']
            remaining = [(name, recipe) for name in sorted(same) if (name, recipe) not in keys]
            if not remaining:
                candidate = _choose_winner(rows, recipe, contract, now)
                if candidate is not None:
                    remaining = [(candidate['candidate']['variant_id'], r) for r in expected_recipes if r != recipe and
                                 (candidate['candidate']['variant_id'], r) not in keys]
        elif branch['branch'] == 'qualified_structural_focus':
            remaining = [(name, recipe) for name in ['queue', 'queue_balanced'] if (name, recipe) not in keys]
            if not remaining:
                candidate = _choose_winner(rows, recipe, contract, now)
                if candidate is not None:
                    remaining = [(candidate['candidate']['variant_id'], r) for r in expected_recipes if r != recipe and
                                 (candidate['candidate']['variant_id'], r) not in keys]
        expansion_stop = None
        if remaining and len(screen) < 18:
            variant, selected_recipe = remaining[0]
            proposed = _intent('screen_and_refine', variant, selected_recipe, 'search', rows, owner, now, catalog, contract)
            # The six required pilots are already present. Closing expansion on
            # measured cost preserves the opportunity for the separate C phase;
            # it never manufactures a missing pilot or extends an E deadline.
            bounded_stop_reasons = {'phase_or_owner_execution_allowance_exhausted',
                                    'phase_attempt_cap_reached',
                                    'structural_proof_budget_cannot_cover_another_bounded_trial'}
            if proposed['action'] != 'stop' or proposed['reason'] not in bounded_stop_reasons:
                return proposed
            expansion_stop = proposed
        computed_winner = _choose_winner(rows, recipe, contract, now)
        if computed_winner is not None:
            return result('persist_winner_lock', 'freeze_observed_best_before_fresh_final_phase',
                          winner_lock=computed_winner, expansion_stop=expansion_stop)
        stop = contract.get('study_stop', {})
        if (stop.get('kind') != 'bounded_screen_closed' or stop.get('registered_at', float('inf')) > contract['frozen_at'] or
                len(screen) < stop.get('minimum_screen_attempts', 1) or
                not set(stop.get('required_variants', [])).issubset({v for v, _ in keys})):
            return result('stop', 'no_winner_and_predeclared_no_gain_closure_not_satisfied')
        return result('close_no_gain', 'bounded_screen_closed_without_confirmed_improvement',
                      study_closure={'condition_id': stop['condition_id'], 'evidence_run_ids': [r['run_id'] for r in screen]},
                      completion_gate_required=True, expansion_stop=expansion_stop)
    if winner['content'] != contract['content'] or not set(winner['selection_run_ids']).issubset(run_ids):
        raise ValueError('Winner lock changed content or selected future data')
    selected_rows = [r for r in rows if r['run_id'] in winner['selection_run_ids']]
    if r9_2:
        prior=[r for r in rows if r['phase']!='qualification' and r['native']['ended_at']<=winner['locked_at']]
        if winner!=_choose_winner(prior,recipe,contract,winner['locked_at']):
            raise ValueError('R9.2 winner lock omitted prior evidence or changed deterministic selection')
    if any(r['phase'] == 'confirmation' or r['native']['ended_at'] > winner['locked_at'] for r in selected_rows):
        raise ValueError('Winner lock used future/final information')
    if winner['locked_at'] > now:
        raise ValueError('Winner lock timestamp is in the future')
    final = [r for r in rows if r['phase'] == 'confirmation']
    final_w = [r for r in final if r['role'] == 'confirmation']
    final_b = [r for r in final if r['role'] == 'baseline']
    key = completion.candidate_key(winner['candidate'])
    if not any(completion.candidate_key(r['candidate']) == key and r['status'] == 'valid_feasible' for r in selected_rows):
        raise ValueError('Locked winner lacks a feasible selection observation')
    if any(r['native']['started_at'] < winner['locked_at'] for r in final):
        raise ValueError('Final confirmation began before winner lock')
    comparable = [r for r in rows if completion.candidate_key(r['candidate']) == key]
    if any(r['status'] != 'valid_feasible' for r in comparable + final_b):
        return result('stop', 'strict_nonpassing_comparable_confirmation_no_automatic_retry')
    if any(completion.candidate_key(r['candidate']) != key for r in final_w):
        raise ValueError('Final trial differs from locked winner')
    if len(final_w) < 3:
        return _intent('confirmation', winner['candidate']['variant_id'], winner['candidate']['recipe_id'], 'confirmation', rows, owner, now, catalog, contract)
    if not final_b:
        return _intent('confirmation', 'original', recipe, 'baseline', rows, owner, now, catalog, contract)
    if len(final_w) != 3 or len(final_b) != 1 or len(final) != 4:
        raise ValueError('Confirmation must be exactly three winner plus one original baseline')
    return result('complete_gate', 'fresh_final_3_plus_1_finished_request_independent_completion_gate')


def plan_rows(contract,catalog,rows,owner,now):
    value=_plan_rows(contract,catalog,rows,owner,now)
    if catalog.get('schema')=='r9_2_action_catalog_v1':value['schema']='r9_2_offline_campaign_intent_v1'
    return value


def next_intent(contract, catalog, receipts, ledger, owner, now, evidence_root, *, allow_synthetic=False):
    rows = validate_history(contract, receipts, ledger, evidence_root, allow_synthetic=allow_synthetic)
    if rows is None:
        return result('reconcile', 'unresolved_existing_operation_or_missing_receipt')
    return plan_rows(contract, catalog, rows, owner, now)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', type=Path, required=True, help='JSON with contract,catalog,receipts,ledger,owner,now,evidence_root')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    request = json.loads(args.dry_run.read_text())
    value = next_intent(**request)
    text = json.dumps(value, indent=2, allow_nan=False) + '\n'
    if args.output:
        with args.output.open('x') as stream:
            stream.write(text)
    print(text, end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
