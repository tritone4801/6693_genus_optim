"""Actual structured getter regression and rejection of partial branch settings."""
import pytest
from auto_vlsi_postlock.settings_readback import canonical_setting,check_settings


def test_actual_native_uniform_branch_map_matches_requested_time_units():
    assert canonical_setting('cts_target_max_transition_time','top 100 trunk 100 leaf 100') == canonical_setting('cts_target_max_transition_time','100ps')
    assert canonical_setting('cts_target_max_transition_time','leaf 0.1ns top 100ps trunk 100000fs') == canonical_setting('cts_target_max_transition_time','100ps')


@pytest.mark.parametrize('value',['top 100 trunk 99 leaf 100','top 100 trunk 100',
    'top 100 trunk 100 top 100','top 100 trunk 100 leaf unknown'])
def test_mismatched_incomplete_duplicate_or_unknown_branch_is_rejected(value):
    with pytest.raises(ValueError):
        canonical_setting('cts_target_max_transition_time',value)


def test_independent_consumer_keeps_missing_duplicate_and_changed_requests_rejected(tmp_path):
    path=tmp_path/'run.tcl';path.write_text('av_set cts_target_max_transition_time 100ps\n')
    plan={'power_grid_mode':'bound_def'}
    log='AV_SETTING cts_target_max_transition_time requested 100ps actual {top 100 trunk 100 leaf 100}\n'
    assert check_settings(log,path,plan)['count']==1
    for bad in ('',log+log,log.replace('requested 100ps','requested 99ps')):
        with pytest.raises(ValueError):
            check_settings(bad,path,plan)
