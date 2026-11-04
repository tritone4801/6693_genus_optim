"""Deterministic policy histories; invented numbers never enter native results."""
from decimal import Decimal
from itertools import product
import pytest
from auto_vlsi.contracts import G0, G1, Recipe
from auto_vlsi.search import Action, FactorRanker, Observation, RTL, SearchPolicy


def fixture_policy():
    entries = []
    for d, count in (("forward", 3), ("inverse", 2)):
        for n in range(count):
            entries.append({"implementation_id": f"{d}_{n}", "direction": d, "identity": n == 0,
                            "static_anchor_rank": n, "static_novelty_rank": n})
    rtls = [RTL(f"synthetic_rtl_{f}_{i}", f"forward_{f}", f"inverse_{i}", f"ff{f}", f"if{i}", f, i)
            for f, i in product(range(3), range(2))]
    return SearchPolicy(rtls, (G0, G1, Recipe("medium", "medium", "medium")), {"entries": entries}, seed=19)


def row(action, seq, area="100", slack=10, **changes):
    feasible = slack is not None and slack >= 0
    values = dict(action=action, area_decimal=area, slack_ps=slack, tns_ps=0 if feasible else -20,
                  c1_status="PASS_PROVEN", c2_status="PASS_PROVEN", measurement_valid=True,
                  hard_constraints_pass=feasible, disposition="ELIGIBLE" if feasible else "VERIFIED_INFEASIBLE",
                  accepted_elapsed_s=100+seq, event_sequence=seq)
    values.update(changes)
    return Observation(**values)


def test_rolling_anchor_order_and_no_synchronous_barrier():
    policy = fixture_policy()
    selected = [policy.propose_next(18000, lambda *args: 10)[0] for _ in range(4)]
    assert [(a.rtl.forward_id, a.rtl.inverse_id, a.recipe.code) for a in selected] == [
        ("forward_0", "inverse_0", "MHH"), ("forward_1", "inverse_0", "MHH"),
        ("forward_0", "inverse_1", "MHH"), ("forward_0", "inverse_0", "HHH")]
    # No results were needed to reserve subsequent rolling anchors.
    assert len(policy.pending) == 4


def test_exploration_floor_counts_whole_actions_including_failed_new_rtl():
    policy = fixture_policy()
    for n in range(4):
        action = policy.propose_next(18000, lambda *args: 10)[0]
        policy.ingest(row(action, n+1))
    # Create two qualified cached-RTL nonbaseline reservations.
    for rtl in (policy.original, policy.by_pair[("forward_1", "inverse_0")]):
        action = Action(rtl, Recipe("medium", "medium", "medium"))
        policy.reserve(action, "synthetic_cached_selection", 10)
    assert policy.cached_recipe_streak >= 2
    action, reason = policy.propose_next(1000, lambda *args: 10)
    assert reason["decision_class"] == "new_rtl_exploration_floor"
    assert reason["new_rtl"] and policy.cached_recipe_streak == 0
    assert action.rtl.rtl_id in policy.opened
    policy.ingest(row(action, 5, area=None, slack=None, tns_ps=None, c1_status="TIMEOUT", c2_status="NOT_RUN",
                      disposition="REJECTED", measurement_valid=False, hard_constraints_pass=False))
    assert action.rtl.rtl_id in policy.opened


def test_training_timing_miss_is_kept_unknown_and_provisional_are_not_quality():
    policy = fixture_policy()
    actions = policy.actions[:4]
    policy.ingest(row(actions[0], 1, area="100"))
    policy.ingest(row(actions[1], 2, area="90", slack=-1))
    policy.ingest(row(actions[2], 3, area="1", c2_status="UNKNOWN", disposition="REJECTED"))
    policy.ingest(row(actions[3], 4, area="2", disposition="NOT_CONSUMED"))
    assert [r.area_decimal for r in policy.eligible_training_rows()] == ["100", "90"]
    assert policy.incumbent.area_decimal == "100"
    assert not policy.model_assistance_enabled()


def test_model_gate_mean_loss_regularization_and_parent_delta():
    policy = fixture_policy()
    selected = [Action(rtl, recipe) for rtl in list(policy.rtls.values())[:4] for recipe in (G0, G1)]
    for n, action in enumerate(selected):
        policy.ingest(row(action, n+1, area=str(100-n), slack=10-n))
    assert policy.model_assistance_enabled()
    ranker = FactorRanker(policy.actions, policy.eligible_training_rows(), policy.observations[policy.baseline_action.action_id], 1000, 19)
    assert ranker.record["mean_loss_lambda"] == .1 and not ranker.record["penalize_intercept"]
    # A point's self-parent has zero feature delta; it retains actual metrics.
    area, slack, parent = ranker.predict(selected[0])
    assert area == 100 and slack == 10 and parent == selected[0].action_id


def test_decision_replay_exact_ties_and_late_result_cannot_win():
    policies = [fixture_policy(), fixture_policy()]
    for p in policies:
        for seq in range(8):
            result = p.propose_next(18000-seq*100, lambda action, cache, pending: 10 if action.rtl.rtl_id in cache else 20)
            assert result is not None
            action, decision = result
            p.ingest(row(action, seq+1, area=str(100-seq)))
    assert policies[0].decisions == policies[1].decisions
    p = fixture_policy()
    p.ingest(row(p.actions[0], 1, area="100.00000000000001"))
    p.ingest(row(p.actions[1], 2, area="100.00000000000001"))
    assert p.incumbent.event_sequence == 1
    p.ingest(row(p.actions[2], 3, area="1", disposition="LATE", accepted_elapsed_s=18000.001))
    assert p.incumbent.event_sequence == 1
    assert 100*Decimal("97") == 97*Decimal("100")  # Exactly 3% fails strict comparison.


def test_useful_actual_recipe_pair_precedes_static_secondary_order_without_transferring_gain():
    policy = fixture_policy()
    areas = ["100", "95", "200", "105"]
    for n in range(4):
        action = policy.propose_next(18000, lambda *args: 10)[0]
        policy.ingest(row(action, n+1, area=areas[n], slack=-10 if n == 2 else 10))
    mmm = Recipe("medium", "medium", "medium")
    actual_contrast = Action(policy.original, mmm)
    policy.reserve(actual_contrast, "synthetic_actual_recipe_contrast", 10)
    policy.ingest(row(actual_contrast, 5, area="90", slack=12))
    target = policy.by_pair[("forward_1", "inverse_0")]
    action, decision = policy.propose_next(1000,
        lambda a, *args: 10 if a.rtl == target and a.recipe in (G1, mmm) else None)
    assert action.recipe == mmm and decision["decision_class"] == "actual_recipe_crossing"
    assert actual_contrast.action_id in decision["supporting_parents"]
    assert policy.baseline_action.action_id in decision["supporting_parents"]
    assert decision["prediction"] is None  # A new measured comparison is required.
