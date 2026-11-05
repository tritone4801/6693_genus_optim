"""Exact anytime statistics from a sealed result, with no later promotion."""
from collections import Counter
from decimal import Decimal


def analyze(result, events):
    budget = Decimal(str(result['clock']['budget_s']))
    by_id = {trial['trial_id']: trial for trial in result['trials']}
    baseline = by_id.get(result['baseline_trial_id'])
    eligible_ids = set(result['eligible_trial_ids'])
    eligible = []
    for trial in result['trials']:
        accepted = trial['acceptance']
        if trial['trial_id'] not in eligible_ids:
            continue
        elapsed = Decimal(str(accepted['accepted_elapsed_s']))
        if (accepted['disposition'] != 'ELIGIBLE' or not accepted['eligible_for_incumbent']
                or not Decimal(0) <= elapsed <= budget):
            raise ValueError('Sealed eligibility contradicts its authoritative acceptance')
        eligible.append((elapsed, accepted['authoritative_acceptance_event_sequence'], trial))
    eligible.sort(key=lambda item: (item[0], item[1]))
    curve = []
    best_area = None
    for elapsed, sequence, trial in eligible:
        area = Decimal(trial['record']['measurement']['area_decimal'])
        if not area.is_finite() or area <= 0:
            raise ValueError('A sealed eligible area is not finite and positive')
        if best_area is None or area < best_area:
            best_area = area
            curve.append({'trial_id': trial['trial_id'], 'accepted_elapsed_s': str(elapsed),
                'authoritative_acceptance_event_sequence': sequence, 'area_decimal': str(area)})
    valid_baseline = baseline is not None and baseline['trial_id'] in eligible_ids
    normalized, auc, first_threshold = [], None, None
    if valid_baseline:
        a0 = Decimal(baseline['record']['measurement']['area_decimal'])
        baseline_time = Decimal(str(baseline['acceptance']['accepted_elapsed_s']))
        # Improvement is unavailable before baseline acceptance and contributes
        # zero. A candidate accepted earlier can qualify only at baseline_time.
        effective = {}
        for item in curve:
            instant = max(baseline_time, Decimal(item['accepted_elapsed_s']))
            area = Decimal(item['area_decimal'])
            if instant not in effective or area < effective[instant][0]:
                effective[instant] = (area, item['trial_id'])
        normalized = [{'elapsed_s': str(instant), 'improvement_fraction': str(max(Decimal(0), 1-area/a0)),
            'trial_id': trial_id, 'area_decimal': str(area)}
            for instant, (area, trial_id) in sorted(effective.items())]
        integral = Decimal(0)
        for index, item in enumerate(normalized):
            start = Decimal(item['elapsed_s'])
            stop = Decimal(normalized[index+1]['elapsed_s']) if index+1 < len(normalized) else budget
            integral += Decimal(item['improvement_fraction'])*max(Decimal(0), stop-start)
            if first_threshold is None and 100*Decimal(item['area_decimal']) < 97*a0:
                first_threshold = str(start)
        auc = str(integral/budget)
    counts = Counter(trial['acceptance']['disposition'] for trial in result['trials'])
    decisions = Counter(event['payload']['decision']['decision_class'] for event in events
        if event['kind'] == 'ACTION_RESERVED')
    c1_requests = Counter(event['payload']['disposition'] for event in events if event['kind'] == 'C1_DEPENDENCY')
    distinct_rtls = {(t['request']['forward_id'], t['request']['inverse_id']) for t in result['trials']}
    return {'schema_version': 'auto_vlsi.sealed_anytime_statistics.v1', 'campaign_id': result['campaign_id'],
        'budget_s': str(budget), 'baseline_valid_and_in_budget': valid_baseline,
        'best_so_far': curve, 'normalized_improvement': normalized,
        'average_verified_improvement_fraction': auc,
        'time_to_strict_3_percent_s': (first_threshold or 'NOT_REACHED') if valid_baseline else 'NOT_EVALUABLE',
        'dispositions': dict(counts), 'decision_classes': dict(decisions),
        'c1_dependencies': dict(c1_requests), 'unique_proposed_rtls': len(distinct_rtls),
        'target_history_reselected_or_backfilled': False}
