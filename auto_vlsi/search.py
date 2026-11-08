"""Replayable rolling-anchor, paired-comparison and fixed ridge ranking policy.

Predictions only rank actions. Exact accepted measurements select incumbents.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from decimal import Decimal
import hashlib
import math
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
import numpy as np
from .common import ContractError, identity
from .contracts import G0, G1, Recipe

SECONDARY_ORDER = ("HHH", "MHH", "MMM", "MMH", "MME", "MHM", "MHE", "HMM", "HMH", "HME", "HHM", "HHE")


@dataclass(frozen=True)
class RTL:
    rtl_id: str
    forward_id: str
    inverse_id: str
    forward_family: str
    inverse_family: str
    forward_novelty: int
    inverse_novelty: int

    @property
    def family(self):
        return self.forward_family, self.inverse_family

    @property
    def novelty(self):
        return (self.forward_novelty+self.inverse_novelty, self.forward_novelty, self.inverse_novelty)


@dataclass(frozen=True)
class Action:
    rtl: RTL
    recipe: Recipe

    @property
    def action_id(self):
        return identity("auto_vlsi.action.v1", {"rtl": self.rtl.rtl_id, "recipe": asdict(self.recipe)})

    @property
    def coordinates(self):
        return (self.rtl.forward_id, self.rtl.inverse_id, self.recipe.generic, self.recipe.map, self.recipe.opt)


@dataclass(frozen=True)
class Observation:
    action: Action
    area_decimal: str | None
    slack_ps: float | None
    tns_ps: float | None
    c1_status: str
    c2_status: str
    measurement_valid: bool
    hard_constraints_pass: bool
    disposition: str
    accepted_elapsed_s: float | None
    event_sequence: int
    measured_cost_s: float | None = None
    timeout_censored: bool = False

    @property
    def verified(self):
        return (self.measurement_valid and self.c1_status in ("PASS_IDENTITY", "PASS_PROVEN") and
                self.c2_status == "PASS_PROVEN" and self.area_decimal is not None and
                Decimal(self.area_decimal).is_finite() and Decimal(self.area_decimal) > 0 and
                self.slack_ps is not None and math.isfinite(self.slack_ps) and
                self.tns_ps is not None and math.isfinite(self.tns_ps) and
                self.disposition in ("ELIGIBLE", "VERIFIED_INFEASIBLE"))

    @property
    def eligible(self):
        return (self.verified and self.hard_constraints_pass and self.slack_ps >= 0 and self.tns_ps == 0 and
                self.disposition == "ELIGIBLE" and self.accepted_elapsed_s is not None and
                0 <= self.accepted_elapsed_s <= 18000)


class FactorRanker:
    def __init__(self, actions, rows, baseline, clock_period_ps, seed):
        if clock_period_ps <= 0:
            raise ContractError("Clock period must be positive in slack units")
        self.rows, self.baseline, self.period, self.seed = rows, baseline, clock_period_ps, seed
        refs = baseline.action.coordinates
        self.levels = [sorted({a.coordinates[k] for a in actions} - {refs[k]}) for k in range(5)]
        x = np.array([self.features(r.action) for r in rows], dtype=float)
        a0 = float(Decimal(baseline.area_decimal))
        y = np.array([[math.log(float(Decimal(r.area_decimal))/a0), (r.slack_ps-baseline.slack_ps)/self.period] for r in rows])
        # Sum-error augmentation with alpha=n*lambda implements mean loss.
        penalty = np.eye(x.shape[1])*math.sqrt(len(rows)*0.10)
        penalty[0, 0] = 0
        self.beta = np.linalg.lstsq(np.vstack((x, penalty)), np.vstack((y, np.zeros((x.shape[1], 2)))), rcond=None)[0]
        if not np.isfinite(self.beta).all():
            raise ContractError("Nonfinite factor coefficients")
        self.record = {"version": "reference_factor_ridge_v1", "numpy": np.__version__,
                       "mean_loss_lambda": 0.10, "penalize_intercept": False, "levels": self.levels,
                       "training_action_ids": [r.action.action_id for r in rows],
                       "coefficients": self.beta.tolist()}
        self.model_id = identity("auto_vlsi.ranker.v1", self.record)

    def features(self, action):
        return [1.] + [float(action.coordinates[k] == v) for k in range(5) for v in self.levels[k]]

    def predict(self, action):
        parent = min(self.rows, key=lambda r: (
            sum(a != b for a, b in zip(action.coordinates, r.action.coordinates)),
            not r.eligible, Decimal(r.area_decimal), tie(self.seed, r.action.action_id)))
        delta = (np.array(self.features(action))-np.array(self.features(parent.action))) @ self.beta
        area = float(Decimal(parent.area_decimal))*math.exp(float(delta[0]))
        slack = parent.slack_ps+self.period*float(delta[1])
        if not math.isfinite(area) or not math.isfinite(slack):
            raise ContractError("Nonfinite prediction")
        return area, slack, parent.action.action_id


def tie(seed, action_id):
    return hashlib.sha256((str(seed)+"\0"+action_id).encode("utf-8")).hexdigest()


class SearchPolicy:
    def __init__(self, rtls, recipes, catalog, *, seed=20261104, clock_period_ps=1000, opportunity_scoped=False):
        self.rtls = {r.rtl_id: r for r in rtls}
        if len(self.rtls) != len(rtls):
            raise ContractError("Duplicate emitted RTL identities in search registry")
        self.recipes = {r.code: r for r in recipes}
        if "MHH" not in self.recipes:
            raise ContractError("Mandatory qualified MHH baseline is absent")
        self.seed, self.period = seed, clock_period_ps
        self.opportunity_scoped = opportunity_scoped
        entries = catalog["entries"]
        identity_entries = {d: next(e for e in entries if e["direction"] == d and e["identity"]) for d in ("forward", "inverse")}
        self.original_pair = tuple(identity_entries[d]["implementation_id"] for d in ("forward", "inverse"))
        self.by_pair = {(r.forward_id, r.inverse_id): r for r in rtls}
        if self.original_pair not in self.by_pair:
            raise ContractError("Original RTL is missing")
        self.original = self.by_pair[self.original_pair]
        self.baseline_action = Action(self.original, G0)
        self.actions = [Action(r, recipe) for r in rtls for recipe in self.recipes.values()]
        self.by_id = {a.action_id: a for a in self.actions}
        self.anchor_queue = [self.baseline_action]
        self.unavailable_anchors = []
        for direction in ("forward", "inverse"):
            candidates = sorted((e for e in entries if e["direction"] == direction and not e["identity"]),
                                key=lambda e: (e["static_anchor_rank"], e["implementation_id"]))
            if not candidates:
                self.unavailable_anchors.append(direction)
                continue
            pair = list(self.original_pair)
            pair[0 if direction == "forward" else 1] = candidates[0]["implementation_id"]
            if tuple(pair) in self.by_pair:
                self.anchor_queue.append(Action(self.by_pair[tuple(pair)], G0))
            else:
                self.unavailable_anchors.append(direction)
        if G1.code in self.recipes:
            self.anchor_queue.append(Action(self.original, G1))
        else:
            self.unavailable_anchors.append("HHH")
        self.reserved, self.opened, self.valid_c1, self.invalid_rtl = set(), set(), set(), set()
        self.pending, self.observations, self.decisions = set(), {}, []
        self.cached_recipe_streak, self.last_event_sequence = 0, 0

    def ingest(self, row):
        if row.event_sequence <= self.last_event_sequence:
            raise ContractError("Completion events must use authoritative increasing sequence numbers")
        self.last_event_sequence = row.event_sequence
        aid = row.action.action_id
        if aid not in self.by_id or self.by_id[aid] != row.action:
            raise ContractError("Observation action is outside the frozen space")
        if aid in self.observations:
            raise ContractError("Duplicate observation is not a new training sample")
        self.observations[aid] = row
        self.pending.discard(aid)
        if row.c1_status in ("PASS_IDENTITY", "PASS_PROVEN"):
            self.valid_c1.add(row.action.rtl.rtl_id)
        elif row.c1_status == "NEQ":
            self.invalid_rtl.add(row.action.rtl.rtl_id)

    def eligible_training_rows(self):
        return sorted((r for r in self.observations.values() if r.verified), key=lambda r: r.event_sequence)

    @property
    def incumbent(self):
        rows = [r for r in self.observations.values() if r.eligible]
        return min(rows, key=lambda r: (Decimal(r.area_decimal), r.event_sequence)) if rows else None

    def model_assistance_enabled(self):
        baseline = self.observations.get(self.baseline_action.action_id)
        rows = self.eligible_training_rows()
        return bool(baseline and baseline.eligible and len(rows) >= 8 and
                    len({r.action.rtl.rtl_id for r in rows}) >= 4 and len({r.action.recipe.code for r in rows}) >= 2)

    def _parent_rank(self, row):
        return (not row.eligible, Decimal(row.area_decimal), -row.slack_ps, tie(self.seed, row.action.action_id))

    def _pareto(self, rows):
        return [r for r in rows if not any(Decimal(s.area_decimal) <= Decimal(r.area_decimal) and
            s.slack_ps >= r.slack_ps and (Decimal(s.area_decimal) < Decimal(r.area_decimal) or s.slack_ps > r.slack_ps)
            for s in rows)]

    def _preferred_recipes(self, parent, rows):
        """Prefer an actual same-RTL recipe contrast; never transfer its gain."""
        contrasts = {}
        for old in rows:
            if old.action.recipe != parent.action.recipe:
                continue
            for new in rows:
                if old.action.rtl.rtl_id != new.action.rtl.rtl_id or old.action.recipe == new.action.recipe:
                    continue
                a_old, a_new = Decimal(old.area_decimal), Decimal(new.area_decimal)
                useful = ((new.eligible and (not old.eligible or a_new < a_old)) or
                          (new.slack_ps > old.slack_ps and a_new <= a_old))
                if not useful:
                    continue
                rank = (not new.eligible, a_new/a_old, -(new.slack_ps-old.slack_ps),
                        tie(self.seed, old.action.action_id), tie(self.seed, new.action.action_id))
                code = new.action.recipe.code
                if code not in contrasts or rank < contrasts[code][0]:
                    contrasts[code] = (rank, [old.action.action_id, new.action.action_id])
        ordered = sorted(contrasts, key=lambda code: (contrasts[code][0], SECONDARY_ORDER.index(code)))
        ordered += [code for code in SECONDARY_ORDER if code not in contrasts]
        return [(code, contrasts[code][1] if code in contrasts else []) for code in ordered if code in self.recipes]

    def reserve(self, action, reason, cost, *, parents=(), model=None, predicted=None, remaining=None):
        aid = action.action_id
        if aid in self.reserved or action.rtl.rtl_id in self.invalid_rtl:
            raise ContractError("Duplicate or known-inequivalent action")
        is_new = action.rtl.rtl_id not in self.opened
        if is_new:
            self.opened.add(action.rtl.rtl_id)
            self.cached_recipe_streak = 0
        elif action.recipe != G0 and action.rtl.rtl_id in self.valid_c1:
            self.cached_recipe_streak += 1
        self.reserved.add(aid)
        self.pending.add(aid)
        record = {"action_id": aid, "decision_class": reason, "supporting_parents": list(parents),
                  "model": model, "prediction": predicted, "complete_incremental_cost_s": cost,
                  "cached_recipe_streak": self.cached_recipe_streak, "new_rtl": is_new,
                  "tie_key": tie(self.seed, aid), "remaining_time_s": remaining,
                  "after_event_sequence": self.last_event_sequence}
        self.decisions.append(record)
        return action, record

    def propose_next(self, remaining_time, estimate):
        """estimate(action, valid_c1, pending) returns the whole remaining path."""
        available = []
        costs = {}
        for action in self.actions:
            if action.action_id in self.reserved or action.rtl.rtl_id in self.invalid_rtl:
                continue
            cost = estimate(action, self.valid_c1, self.pending)
            if cost is None or not math.isfinite(cost) or cost < 0:
                continue
            if cost <= remaining_time:
                available.append(action)
                costs[action.action_id] = cost
        if not available:
            return None
        allowed = {a.action_id for a in available}
        for anchor in self.anchor_queue:
            if anchor.action_id in allowed:
                return self.reserve(anchor, "rolling_anchor", costs[anchor.action_id], remaining=remaining_time)
        unseen = [a for a in available if a.rtl.rtl_id not in self.opened and a.recipe == G0]
        def exploration():
            coverage = {}
            for rtl_id in self.opened:
                fam = self.rtls[rtl_id].family
                coverage[fam] = coverage.get(fam, 0) + 1
            return min(unseen, key=lambda a: (coverage.get(a.rtl.family, 0), a.rtl.novelty,
                                             tie(self.seed, a.action_id)))
        if self.cached_recipe_streak >= 2 and unseen:
            action = exploration()
            return self.reserve(action, "new_rtl_exploration_floor", costs[action.action_id], remaining=remaining_time)
        rows = self.eligible_training_rows()
        pareto = self._pareto(rows)
        by_rtl = {}
        by_family = {}
        for row in rows:
            by_rtl.setdefault(row.action.rtl.rtl_id, []).append(row)
            by_family.setdefault(row.action.rtl.family, []).append(row)
        best_family = {k: min(v, key=self._parent_rank) for k, v in by_family.items()}
        opportunities = []
        # Actual forward-only and inverse-only observations at a common recipe
        # justify an explicit combined measurement, not additive gain inference.
        for f in rows:
            for i in rows:
                if (f.action.rtl.inverse_id == self.original_pair[1] and i.action.rtl.forward_id == self.original_pair[0] and
                    f.action.rtl.forward_id != self.original_pair[0] and i.action.rtl.inverse_id != self.original_pair[1] and
                    f.action.recipe == i.action.recipe):
                    rtl = self.by_pair.get((f.action.rtl.forward_id, i.action.rtl.inverse_id))
                    if rtl:
                        action = Action(rtl, f.action.recipe)
                        if action.action_id in allowed:
                            opportunities.append((0, self._parent_rank(min((f, i), key=self._parent_rank)),
                                costs[action.action_id], tie(self.seed, action.action_id), action,
                                "paired_forward_inverse", [f.action.action_id, i.action.action_id]))
        for rtl_id, observed in by_rtl.items():
            parent = min(observed, key=self._parent_rank)
            preferred = self._preferred_recipes(parent, rows)
            crossed = any(support for _, support in preferred)
            promising = (parent in pareto or parent == self.incumbent or
                         (len(observed) == 1 and (parent == best_family[parent.action.rtl.family] or crossed)))
            if not promising:
                continue
            for code, support in preferred:
                action = Action(parent.action.rtl, self.recipes[code])
                if action.action_id in allowed:
                    opportunities.append((0 if support else 1, self._parent_rank(parent), costs[action.action_id],
                        tie(self.seed, action.action_id), action, "actual_recipe_crossing" if support else
                        "conditional_second_recipe" if len(observed) == 1 else "pareto_recipe_pair",
                        list(dict.fromkeys([parent.action.action_id]+support))))
                    break
        for parent in pareto:
            for action in available:
                if sum(a != b for a, b in zip(action.coordinates, parent.action.coordinates)) == 1:
                    opportunities.append((2, self._parent_rank(parent), costs[action.action_id],
                        tie(self.seed, action.action_id), action, "measured_pareto_neighbor", [parent.action.action_id]))
        evidence_by_action = {}
        if self.opportunity_scoped:
            for _, _, _, _, action, reason, parents in opportunities:
                evidence_by_action.setdefault(action.action_id, []).append(
                    {"reason": reason, "parents": parents})
        ranking_pool = [self.by_id[aid] for aid in evidence_by_action] if self.opportunity_scoped else available
        fallback = "MODEL_GATE_NOT_MET"
        if ranking_pool and self.model_assistance_enabled():
            baseline = self.observations[self.baseline_action.action_id]
            try:
                ranker = FactorRanker(self.actions, rows, baseline, self.period, self.seed)
                incumbent = self.incumbent
                a0 = float(Decimal(baseline.area_decimal))
                best = float(Decimal(incumbent.area_decimal))
                ranked = []
                for action in ranking_pool:
                    area, slack, parent = ranker.predict(action)
                    gain = (best-area)/a0
                    bucket = math.floor(gain/0.01)
                    ranked.append(((slack < 0, -bucket, costs[action.action_id], -gain, tie(self.seed, action.action_id)),
                                   action, {"area": area, "slack_ps": slack, "gain": gain, "gain_bucket": bucket, "parent": parent}))
                _, action, prediction = min(ranked, key=lambda x: x[0])
                selection = self.reserve(action, "factor_rank_assist", costs[action.action_id],
                    parents=[prediction["parent"]], model=ranker.record, predicted=prediction, remaining=remaining_time)
                if self.opportunity_scoped:
                    selection[1].update(opportunity_pool=evidence_by_action,
                        supporting_parents=list(dict.fromkeys(
                            [p for evidence in evidence_by_action[action.action_id] for p in evidence["parents"]]
                            + [prediction["parent"]])))
                return selection
            except (ContractError, FloatingPointError, OverflowError, np.linalg.LinAlgError):
                fallback = "MODEL_NUMERIC_FAILURE"
        if opportunities:
            item = min(opportunities, key=lambda x: x[:4])
            selection = self.reserve(item[4], item[5], costs[item[4].action_id], parents=item[6], remaining=remaining_time)
            if self.opportunity_scoped:
                selection[1].update(opportunity_pool=evidence_by_action, model_fallback=fallback,
                    supporting_parents=list(dict.fromkeys(
                        p for evidence in evidence_by_action[item[4].action_id] for p in evidence["parents"])))
            return selection
        if unseen:
            action = exploration()
            selection = self.reserve(action, "static_structural_exploration", costs[action.action_id], remaining=remaining_time)
        else:
            action = min(available, key=lambda a: (costs[a.action_id], tie(self.seed, a.action_id)))
            selection = self.reserve(action, "remaining_legal_action", costs[action.action_id], remaining=remaining_time)
        if self.opportunity_scoped:
            selection[1].update(opportunity_pool={}, model_fallback="EMPTY_OPPORTUNITY_POOL")
        return selection
