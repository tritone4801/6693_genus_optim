"""Regression for the observed native ESRCH thread-sampling race."""
import os
import pytest
pytest.importorskip('resource',reason='Linux-native affinity observation')
from auto_vlsi.common import ContractError
from auto_vlsi.runtime import observe_thread_affinities


def test_thread_exiting_during_sampling_is_benign_but_widening_is_rejected(tmp_path,monkeypatch):
    tasks=tmp_path/'123/task'
    (tasks/'456').mkdir(parents=True)
    (tasks/'457').mkdir()
    def sample(tid):
        if tid==456:
            raise ProcessLookupError('Thread exited after enumeration')
        return {10,11}
    monkeypatch.setattr(os,'sched_getaffinity',sample)
    assert observe_thread_affinities([{'pid':123}],{10,11},proc_root=tmp_path)==1
    monkeypatch.setattr(os,'sched_getaffinity',lambda tid:{0,10,11})
    with pytest.raises(ContractError,match='escaped'):
        observe_thread_affinities([{'pid':123}],{10,11},proc_root=tmp_path)
    def denied(tid):
        raise PermissionError('A live thread cannot be inspected')
    monkeypatch.setattr(os,'sched_getaffinity',denied)
    with pytest.raises(PermissionError):
        observe_thread_affinities([{'pid':123}],{10,11},proc_root=tmp_path)
