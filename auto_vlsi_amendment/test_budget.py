"""Checks specific to deadline continuity and qualified runtime handoff."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
import runtime_patch as patch


def record():
    old = {'started_utc': 100., 'started_boottime': 50., 'boot_id': 'boot',
        'budget_s': 18000, 'deadline_utc': 18100., 'last_elapsed_s': 900.}
    return {'campaign_id': 'auto_vlsi_main_20261104_01', 'original_clock': old,
        'effective_clock': dict(old, budget_s=28800, deadline_utc=28900., last_elapsed_s=1100.),
        'clock_restarted': False}


def test_approved_budget_preserves_elapsed():
    patch.validate_clock_amendment(record())


@pytest.mark.parametrize('field,value', [('started_utc', 101.), ('started_boottime', 51.),
    ('boot_id', 'other'), ('budget_s', 36000), ('deadline_utc', 28901.), ('last_elapsed_s', 0.)])
def test_invalid_amendment_rejected(field, value):
    value_record = record()
    value_record['effective_clock'][field] = value
    with pytest.raises(ValueError):
        patch.validate_clock_amendment(value_record)


@pytest.mark.parametrize('field,value', [('clock_restarted', True), ('campaign_id', 'another_main')])
def test_identity_reset_rejected(field, value):
    value_record = record(); value_record[field] = value
    with pytest.raises(ValueError):
        patch.validate_clock_amendment(value_record)


def test_amended_clock_counts_original_elapsed():
    from auto_vlsi.state import CampaignClock
    clock = CampaignClock(patch.RECORD['effective_clock'], wall=lambda: patch.RECORD['original_clock']['started_utc']+20000,
        boot_clock=lambda: patch.RECORD['original_clock']['started_boottime']+20000,
        boot=lambda: patch.RECORD['original_clock']['boot_id'])
    assert clock.elapsed() == 20000
    assert clock.remaining() == 8800


def test_old_deadline_not_a_new_main_clock():
    from auto_vlsi.state import CampaignClock
    with pytest.raises(ValueError):
        CampaignClock(patch.RECORD['original_clock'])


def test_confirmation_bound_remains_separate():
    from auto_vlsi.state import BoundedExecutionClock
    anchor = dict(patch.RECORD['original_clock'], budget_s=21600,
        deadline_utc=patch.RECORD['original_clock']['started_utc']+21600)
    clock = BoundedExecutionClock(anchor)
    assert clock.BUDGET == 21600


@pytest.mark.parametrize('elapsed,expected', [(18001, True), (28799, True), (28801, False)])
def test_search_uses_new_horizon(elapsed, expected):
    from auto_vlsi.search import Observation
    row = Observation(None, '100', 0., 0., 'PASS_IDENTITY', 'PASS_PROVEN', True, True,
        'ELIGIBLE', elapsed, 1)
    assert row.eligible is expected


def test_late_disposition_never_promoted():
    from auto_vlsi.search import Observation
    row = Observation(None, '100', 0., 0., 'PASS_IDENTITY', 'PASS_PROVEN', True, True,
        'LATE', 19000, 1)
    assert not row.eligible


def test_old_context_c0_gets_effective_deadline():
    assert patch.effective_c0_deadline({'campaign_id': patch.RECORD['campaign_id'],
        'clock': patch.RECORD['original_clock']}) == patch.RECORD['effective_clock']['deadline_utc']


def test_foreign_context_c0_keeps_own_deadline():
    assert patch.effective_c0_deadline({'campaign_id': 'qualification', 'clock': {'deadline_utc': 15}}) == 15


def test_unlisted_old_stage_is_rejected():
    consumer = SimpleNamespace(store=SimpleNamespace(clock=SimpleNamespace(anchor=patch.RECORD['effective_clock'])),
        meta={'context_kind': 'QUALIFICATION', 'campaign_id': 'foreign'})
    assert not patch.authorized_stage_deadline(consumer, {'deadline_utc': patch.RECORD['original_clock']['deadline_utc']})


def test_only_manifested_source_is_derived():
    assert patch.APPLIED
    assert {d['method'] for d in patch.DERIVATIONS} == {'HostRegistry.claim', 'EvidenceConsumer._stage',
        'auto_vlsi.c0_job.execute', 'auto_vlsi.c0_job.module_execution', 'Observation.eligible'}


def test_ambiguous_transformation_rejected():
    class Example:
        def method(self):
            return 1
    with pytest.raises(ValueError):
        patch.derive(Example, 'method', [('absent_anchor', 'replacement')])


def test_only_exact_recorded_old_stage_is_accepted(tmp_path, monkeypatch):
    from auto_vlsi.common import file_ref
    local_record = deepcopy(patch.RECORD)
    path = tmp_path/'stages'/'existing'/'specification.json'
    path.parent.mkdir(parents=True); path.write_text('original specification')
    local_record['preexisting_stage_specifications'] = [file_ref(path)]
    monkeypatch.setattr(patch, 'RECORD', local_record)
    consumer = SimpleNamespace(root=tmp_path,
        store=SimpleNamespace(clock=SimpleNamespace(anchor=local_record['effective_clock'])),
        meta={'context_kind': 'MAIN', 'campaign_id': local_record['campaign_id']})
    spec = {'stage_id': 'existing', 'deadline_utc': local_record['original_clock']['deadline_utc'],
        'clock': local_record['original_clock']}
    assert patch.authorized_stage_deadline(consumer, spec)
    path.write_text('changed specification')
    assert not patch.authorized_stage_deadline(consumer, spec)


def test_unqualified_amendment_cannot_authorize_native_stage(monkeypatch):
    monkeypatch.setattr(patch, 'MANIFEST', {})
    with pytest.raises(ValueError, match='no content-bound software qualification'):
        patch.qualify_manifest()


def test_fresh_python_module_namespace_uses_effective_c0_deadline():
    import runpy
    with pytest.warns(RuntimeWarning):
        namespace = runpy.run_module('auto_vlsi.c0_job', run_name='budget_software_module_probe')
    assert 'effective_c0_deadline' in namespace['execute'].__code__.co_names
