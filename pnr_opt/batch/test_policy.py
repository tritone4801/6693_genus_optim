"""Tests for the batch BO policy.  python3 -m pytest pnr_opt/batch/test_policy.py"""
import math
import numpy as np
import policy

P = dict(tie=0, usk=1, tdr=0, skew=100, density=0.30, hm=0)


def pt(**kw):
    return dict(P, **kw)


def test_identical_margins_do_not_crash():
    # Replays the pnr_orig study crash: the first two finished runs both had margin 0 ps,
    # so the margin GP saw a constant target (std 0) and produced NaN.
    obs = [(pt(tie=1, skew=30, density=0.50), 84507.5, -0.0),
           (pt(tie=1, tdr=1, skew=30, density=0.50), 84355.4, -0.0)]
    pending = [pt(), pt(tie=1, tdr=1, skew=30, density=0.60), pt(skew=20), pt(skew=30)]
    out = policy.propose(obs, pending, 2, seed=20261123)
    assert len(out) == 2
    keys = {policy.point_key(p) for p, _, _ in obs} | {policy.point_key(p) for p in pending}
    assert not keys & {policy.point_key(p) for p in out}


def test_constant_area_and_nan_values():
    obs = [(pt(skew=s), 1000.0, m) for s, m in [(20, 1.0), (30, float("nan")), (50, -3.0)]]
    out = policy.propose(obs, [], 3, seed=1, n_init=0)
    assert len(out) == 3


def test_sub_ps_violation_is_infeasible():
    info = dict(rc=0, density=0.6)
    m = {"route.design.area": "44000", "route.timing.setup.wns": "-0.000", "route.timing.hold.wns": "-0.000",
         "route.timing.setup.feps": "1", "route.timing.hold.feps": "15", "route.route.drc": "0", "route.check.drc": "0"}
    area, margin = policy.observation_from_metrics(info, m)
    assert math.isclose(area, 44000 / 0.6) and margin < 0
    m.update({"route.timing.setup.feps": "0", "route.timing.hold.feps": "0",
              "route.timing.setup.wns": "0.004", "route.timing.hold.wns": "0.002"})
    assert policy.observation_from_metrics(info, m)[1] == 2.0


def test_knob_string_hold_margin():
    assert policy.knob_string(pt(tie=1, hm=5)) == "tie+skew100+hm5"
    assert policy.knob_string(pt()) == "skew100"


def test_first_point_is_course_default():
    assert policy.propose([], [], 1, seed=0)[0] == P


def test_random_order_is_seeded_and_complete():
    a, b = policy.random_order(7), policy.random_order(7)
    assert a == b and a != policy.random_order(8)
    assert len({policy.point_key(p) for p in a}) == len(policy.all_points()) == 480
