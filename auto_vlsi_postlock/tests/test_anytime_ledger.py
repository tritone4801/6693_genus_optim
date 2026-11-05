"""Deadline, strict-threshold and baseline-normalization edge cases."""
from copy import deepcopy
from decimal import Decimal
import pytest
from auto_vlsi_postlock.analysis_ledger import analyze


def trial(name, area, elapsed, seq, disposition='ELIGIBLE'):
    return {'trial_id': name, 'request': {'forward_id': name, 'inverse_id': 'original'},
        'record': {'measurement': {'area_decimal': area}}, 'acceptance': {'disposition': disposition,
            'eligible_for_incumbent': disposition == 'ELIGIBLE', 'accepted_elapsed_s': elapsed,
            'authoritative_acceptance_event_sequence': seq}}


def sealed(trials, baseline='baseline', budget=28800):
    return {'campaign_id': 'fixture', 'clock': {'budget_s': budget}, 'trials': trials,
        'baseline_trial_id': baseline, 'eligible_trial_ids': [t['trial_id'] for t in trials
            if t['acceptance']['disposition'] == 'ELIGIBLE']}


def test_strict_three_percent_and_original_horizon():
    result = sealed([trial('baseline', '100', 100, 1), trial('exact_three', '97', 1000, 2),
        trial('strict', '96.9999999999', 20000, 3)])
    actual = analyze(result, [])
    assert actual['time_to_strict_3_percent_s'] == '20000'
    expected = (Decimal('.03')*19000+Decimal('.030000000001')*8800)/28800
    assert Decimal(actual['average_verified_improvement_fraction']) == expected


def test_candidate_before_baseline_never_backdates_normalized_gain():
    actual = analyze(sealed([trial('winner', '90', 100, 1), trial('baseline', '100', 500, 2)], budget=1000), [])
    assert actual['time_to_strict_3_percent_s'] == '500'
    assert actual['normalized_improvement'][0]['elapsed_s'] == '500'
    assert Decimal(actual['average_verified_improvement_fraction']) == Decimal('.05')


def test_late_smaller_area_never_changes_curve():
    actual = analyze(sealed([trial('baseline', '100', 100, 1), trial('late', '10', 28801, 2, 'LATE')]), [])
    assert len(actual['best_so_far']) == 1
    assert actual['time_to_strict_3_percent_s'] == 'NOT_REACHED'


def test_equal_area_retains_earlier_authoritative_event():
    actual = analyze(sealed([trial('baseline', '100', 100, 1), trial('later', '100', 100, 2)]), [])
    assert [row['trial_id'] for row in actual['best_so_far']] == ['baseline']


def test_invalid_baseline_has_no_normalized_auc():
    result = sealed([trial('baseline', '100', 100, 1, 'REJECTED'), trial('feasible', '90', 200, 2)])
    actual = analyze(result, [])
    assert actual['average_verified_improvement_fraction'] is None
    assert not actual['baseline_valid_and_in_budget']
    assert actual['time_to_strict_3_percent_s'] == 'NOT_EVALUABLE'


def test_inconsistent_late_eligibility_is_rejected():
    result = sealed([trial('baseline', '100', 100, 1), trial('late', '90', 28801, 2)])
    with pytest.raises(ValueError, match='contradicts'):
        analyze(result, [])
