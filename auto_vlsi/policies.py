"""Frozen action spaces and reference ordering for the continuation."""
import hashlib
import math

from .common import ContractError
from .contracts import G0
from .search import SearchPolicy

METHODS = ("JOINT_GUIDED", "P_ONLY", "JOINT_RANDOM", "RTL_ONLY")
STUDY_SEED = 20261108
GUIDED_POLICY = "opportunity_scoped_factor_rank_v2"
REFERENCE_POLICY = "fixed_permutation_v1"


def seeded_digest(seed, domain, *fields):
    return hashlib.sha256("\0".join((str(seed), domain, *fields)).encode("utf-8")).hexdigest()


def method_order(seed):
    return sorted(METHODS, key=lambda method: (
        seeded_digest(seed, "AUTO_VLSI_COMPARISON_ORDER_V1", method), method))


class ReferencePolicy(SearchPolicy):
    def __init__(self, rtls, recipes, catalog, *, method, seed, clock_period_ps):
        super().__init__(rtls, recipes, catalog, seed=seed, clock_period_ps=clock_period_ps)
        actions = self.actions
        if method == "P_ONLY":
            actions = [a for a in actions if a.rtl == self.original]
        if method == "RTL_ONLY":
            actions = [a for a in actions if a.recipe == G0]
        self.keys = {a.action_id: seeded_digest(
            seed, "AUTO_VLSI_COMPARISON_ACTION_V1", method, a.action_id) for a in actions}
        ordered = sorted((a for a in actions if a != self.baseline_action),
                         key=lambda a: (self.keys[a.action_id], a.action_id))
        self.actions = [self.baseline_action, *ordered]
        self.by_id = {a.action_id: a for a in self.actions}
        self.anchor_queue = [self.baseline_action]
        self.deferred = []

    def propose_next(self, remaining_time, estimate):
        self.deferred = []
        order = self.actions if self.baseline_action.action_id in self.reserved else self.anchor_queue
        for position, action in enumerate(order):
            aid = action.action_id
            if aid in self.reserved:
                continue
            if action.rtl.rtl_id in self.invalid_rtl:
                self.deferred.append({"action_id": aid, "position": position, "reason": "PROVEN_C1_NEQ"})
                continue
            cost = estimate(action, self.valid_c1, self.pending)
            if cost is not None and math.isfinite(cost) and 0 <= cost <= remaining_time:
                reason = "fresh_common_baseline" if position == 0 else "first_admissible_permutation_action"
                selection = self.reserve(action, reason, cost, remaining=remaining_time)
                selection[1].update(permutation_key=self.keys[aid], permutation_position=position,
                                    deferred=list(self.deferred))
                return selection
            self.deferred.append({"action_id": aid, "position": position,
                                  "reason": "COMPLETE_PATH_UNAVAILABLE" if cost is None else "COMPLETE_PATH_EXCEEDS_HORIZON",
                                  "estimate_s": cost})
        return None


def select_policy(rtls, recipes, catalog, search, clock_period_ps):
    params = {"seed": search["seed"], "clock_period_ps": clock_period_ps}
    method = search.get("method")
    if method is None:
        return SearchPolicy(rtls, recipes, catalog, **params)
    expected = GUIDED_POLICY if method == "JOINT_GUIDED" else REFERENCE_POLICY
    if method not in METHODS or search.get("policy") != expected:
        raise ContractError("Unrecognized comparison method or policy identity")
    if method == "JOINT_GUIDED":
        return SearchPolicy(rtls, recipes, catalog, opportunity_scoped=True, **params)
    return ReferencePolicy(rtls, recipes, catalog, method=method, **params)
