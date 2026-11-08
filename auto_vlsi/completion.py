"""Conservative wall-time admission estimates, independent of supervisor caps."""
from collections import defaultdict, deque
import math

from .common import ContractError


VERSION = "stage_upper_engineering_estimate_v1"
STAGES = ("C0", "C1", "GENUS", "C2", "acceptance")
MARGINS = dict(zip(STAGES, (5, 15, 60, 15, 10)))
MINIMUM, WINDOW, RELATIVE_MARGIN = 3, 20, .25


def margin(kind, seconds):
    return (1 + RELATIVE_MARGIN)*seconds + MARGINS[kind]


class CompletionEstimator:
    """One instance per cold arm, reconstructed only from that arm's receipts."""
    def __init__(self, protocol):
        settings = protocol["completion_estimator"]
        if settings["id"] != VERSION or settings["minimum_completed_samples"] != MINIMUM or (
                settings["window_completed_samples"], settings["relative_margin"], settings["absolute_margin_s"]) != (
                WINDOW, RELATIVE_MARGIN, MARGINS):
            raise ContractError("Unknown completion estimator settings")
        self.caps = {k: protocol["resource_profile"]["stage_profiles"][k]["cap_s"] for k in STAGES[:-1]}
        self.caps["acceptance"] = protocol["acceptance_cleanup_allowance_s"]
        self.cleanup = protocol["resource_profile"]["cleanup_allowance_s"]
        self.priors = settings["prior_upper_s"]
        if set(self.priors)-set(STAGES) or any(not math.isfinite(s) or not 0 < s <= self.caps[k]
                                             for k, s in self.priors.items()):
            raise ContractError("Qualification prior is outside the frozen execution envelope")
        self.samples = defaultdict(lambda: deque(maxlen=WINDOW))
        self.censored = {}
        self.seen = set()

    def observe(self, *, sample_id, kind, obligation, seconds, disposition):
        if sample_id in self.seen:
            return
        if kind not in STAGES or not math.isfinite(seconds) or seconds < 0:
            raise ContractError("Invalid bound stage timing sample")
        if disposition == "COMPLETED":
            self.samples[kind].append(seconds)
        elif disposition == "CENSORED":
            key = (kind, obligation)
            self.censored[key] = max(seconds, self.censored.get(key, 0))
        elif disposition != "FAILED":
            raise ContractError("Unrecognized stage timing outcome")
        self.seen.add(sample_id)

    def stage(self, kind, obligation):
        bounds = {}
        if kind in self.priors:
            bounds["frozen_qualification_prior"] = self.priors[kind]
        samples = self.samples[kind]
        if len(samples) >= MINIMUM:
            bounds["recent_max_plus_margin"] = margin(kind, max(samples))
        if not bounds:
            bounds["hard_cap_fallback"] = self.caps[kind]
        censored = self.censored.get((kind, obligation))
        if censored is not None:
            bounds["scoped_censored_lower_bound_plus_margin"] = margin(kind, censored)
        estimate = max(bounds.values())
        return {"stage": kind, "obligation": obligation, "estimate_s": estimate,
                "completion_cap_s": self.caps[kind], "bounds_s": bounds, "recent_sample_count": len(samples),
                "reasonable": estimate <= self.caps[kind]}

    def path(self, obligations, *, c1_state, dependency_wait_s=0, dependency=None):
        estimates = [self.stage(kind, key) for kind, key in obligations]
        reasonable = all(e["reasonable"] for e in estimates) and math.isfinite(dependency_wait_s)
        total = sum(e["estimate_s"] for e in estimates) + dependency_wait_s + self.cleanup if reasonable else None
        return {"estimator": VERSION, "obligations": estimates, "c1_dependency_state": c1_state,
                "pending_dependency": dependency, "dependency_wait_s": dependency_wait_s,
                "serial_queue_wait_s": 0, "cleanup_allowance_s": self.cleanup,
                "estimate_s": total, "reasonable": reasonable}
