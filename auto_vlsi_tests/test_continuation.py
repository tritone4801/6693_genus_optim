"""Continuation policy, stage-admission and diagnostics regression fixtures."""
from hashlib import sha256
from subprocess import CompletedProcess

import pytest

from auto_vlsi.common import ContractError, file_ref
from auto_vlsi.completion import CompletionEstimator
from auto_vlsi.continuation_qualification import CAPS, bind_decoded_models, estimator_settings
from auto_vlsi.contracts import G0, G1
from auto_vlsi.license_probe import LicenseProbeManager, frozen_query, verify_observation
from auto_vlsi.policies import GUIDED_POLICY, METHODS, REFERENCE_POLICY, STUDY_SEED, method_order, select_policy
from auto_vlsi.proof_diagnostics import classify
from auto_vlsi.search import Action
from test_search import fixture_policy, row


def method_policy(method):
    base = fixture_policy()
    entries = []
    for direction, ids in (("forward", {r.forward_id for r in base.rtls.values()}),
                           ("inverse", {r.inverse_id for r in base.rtls.values()})):
        for rank, name in enumerate(sorted(ids)):
            entries.append({"direction": direction, "implementation_id": name, "identity": rank == 0,
                            "static_anchor_rank": rank})
    return select_policy(list(base.rtls.values()), list(base.recipes.values()), {"entries": entries},
        {"seed": STUDY_SEED, "method": method, "policy": GUIDED_POLICY if method == "JOINT_GUIDED" else REFERENCE_POLICY}, 1000)


@pytest.mark.parametrize("method,size", [("P_ONLY", 3), ("RTL_ONLY", 6), ("JOINT_RANDOM", 18)])
def test_reference_order_does_not_learn_quality_and_never_repeats(method, size):
    chosen = []
    for sign in (-1, 1):
        policy = method_policy(method)
        ids = []
        assert len(policy.actions) == size
        while (selection := policy.propose_next(18000, lambda *args: 10)) is not None:
            action, _ = selection
            ids.append(action.action_id)
            policy.ingest(row(action, len(ids), area=str(100+sign*len(ids))))
        assert len(set(ids)) == size and ids[0] == policy.baseline_action.action_id
        assert ids[1:] == sorted(ids[1:], key=lambda a: (
            sha256(f"{STUDY_SEED}\0AUTO_VLSI_COMPARISON_ACTION_V1\0{method}\0{a}".encode()).hexdigest(), a))
        chosen.append(ids)
    assert chosen[0] == chosen[1]
    assert tuple(method_order(STUDY_SEED)) == METHODS


def test_permutation_deferral_reconsidered_under_same_order():
    policy = method_policy("JOINT_RANDOM")
    assert policy.propose_next(10, lambda a, *_: 20 if a == policy.baseline_action else 1) is None
    baseline, _ = policy.propose_next(10, lambda *_: 1)
    assert baseline == policy.baseline_action
    deferred = policy.actions[1]
    action, record = policy.propose_next(10, lambda a, *_: 15 if a == deferred else 1)
    assert action == policy.actions[2]
    assert record["deferred"] == [{"action_id": deferred.action_id, "position": 1,
        "reason": "COMPLETE_PATH_EXCEEDS_HORIZON", "estimate_s": 15}]
    assert policy.propose_next(10, lambda *_: 1)[0] == deferred


def test_guided_ranks_only_deduplicated_measured_opportunities(monkeypatch):
    import auto_vlsi.search as search
    policy = method_policy("JOINT_GUIDED")
    measured = [Action(rtl, recipe) for rtl in list(policy.rtls.values())[:4] for recipe in (G0, G1)]
    for sequence, action in enumerate(measured, 1):
        policy.reserve(action, "fixture", 10)
        policy.ingest(row(action, sequence, area=str(100-sequence), slack=sequence))
    policy.cached_recipe_streak = 0
    native = search.FactorRanker.predict
    predictions = []
    def predict(self, action):
        predictions.append(action.action_id)
        return native(self, action)
    monkeypatch.setattr(search.FactorRanker, "predict", predict)
    action, decision = policy.propose_next(1000, lambda *_: 10)
    assert decision["decision_class"] == "factor_rank_assist"
    assert set(predictions) == set(decision["opportunity_pool"])
    assert len(predictions) == len(set(predictions))
    assert set(predictions) < {a.action_id for a in policy.actions if a not in measured}
    assert decision["prediction"]["parent"] in decision["supporting_parents"]
    assert action.action_id in decision["opportunity_pool"]


def test_qualified_path_can_fit_below_caps_and_censor_only_its_obligation():
    protocol = {"resource_profile": {"stage_profiles": {k: {"cap_s": v} for k, v in CAPS.items()},
                                     "cleanup_allowance_s": 15},
                "acceptance_cleanup_allowance_s": 90,
                "completion_estimator": estimator_settings({"C0": 15, "C1": 50, "GENUS": 400, "C2": 40, "acceptance": 25})}
    estimator = CompletionEstimator(protocol)
    obligations = [("C0", "action-a"), ("GENUS", "action-a"), ("C2", "action-a"), ("acceptance", "action-a")]
    path = estimator.path(obligations, c1_state="PENDING_SAME_ARM_C1", dependency_wait_s=30)
    assert path["estimate_s"] == 525 < sum(CAPS.values())
    estimator.observe(sample_id="timeout", kind="C2", obligation="action-a", seconds=299, disposition="CENSORED")
    estimator.observe(sample_id="fast_failure", kind="C2", obligation="action-b", seconds=1, disposition="FAILED")
    assert estimator.path(obligations, c1_state="IDENTITY")["estimate_s"] is None
    assert estimator.stage("C2", "action-b")["estimate_s"] == 40
    assert estimator.stage("C2", "action-b")["recent_sample_count"] == 0
    assert CompletionEstimator(protocol).stage("C2", "action-a")["estimate_s"] == 40


def test_explicit_zero_cannot_be_opened_into_permission(tmp_path):
    executable = tmp_path/"lmutil"
    executable.write_text("bound test tool")
    settings = frozen_query(executable, "1234@host.example")
    now = [1000.]
    invocations = []
    outputs = ["Users of Genus: (Total of 1 license issued; Total of 1 license in use)", "", "", "",
               "Users of Genus: (Total of 1 license issued; Total of 0 licenses in use)"]
    def probe(argv, **kwargs):
        invocations.append(argv)
        return CompletedProcess(argv, 0, outputs.pop(0), "")
    def open_manager():
        return LicenseProbeManager(tmp_path, settings, run=probe, clock=lambda: now[0], wall=lambda: now[0])
    manager = open_manager()
    assert manager.observe("Genus")["available"] == 0
    now[0] += 61
    for _ in range(3):
        assert open_manager().observe("Genus")["available"] == 0
        now[0] += 11
    assert open_manager().observe("Genus")["available"] == 0 and len(invocations) == 4
    now[0] += 120
    fresh = open_manager().observe("Genus")
    assert fresh["available"] == 1
    verify_observation(fresh, settings, "Genus", now[0])
    with pytest.raises(ContractError, match="stale"):
        verify_observation(fresh, settings, "Genus", now[0]+61)


def test_complete_solver_abort_diagnostic_never_promotes_or_enables_retry():
    text = """Compare effort : low
  Undefined cell          : error
SHA_LEC_REPORT_BEGIN comparison
Compared points are: Abort (reachable)
  (G) + 12 DFF /original
  (R) + 34 DFF /mapped
1 compared point(s) reported
SHA_LEC_REPORT_END comparison
SHA_LEC_REPORT_BEGIN verification
6. Compare Results: ABORT
Number of EQ compare points: 0
Number of NON-EQ compare points: 0
Number of Aborted compare points: 1
Number of Uncompared compare points: 0
SHA_LEC_REPORT_END verification
"""
    stage = {"state": "FAILED", "exit_code": 96, "stdout": {"path": "synthetic-fixture"}}
    result = classify(text, stage, status="UNKNOWN", reasons=[], binding_verified=True, setup_verified=True)
    assert result["cause"] == "SOLVER_ABORT" and result["aborted_points"][0]["golden"] == "/original"
    assert result["inventory_complete"] and not result["same_obligation_solver_retry_enabled"]
    assert classify(text, stage, status="UNKNOWN", reasons=["changed"], binding_verified=False,
                    setup_verified=False)["cause"] == "IDENTITY_MISMATCH"


def test_proof_model_binding_survives_cache_relocation_and_rejects_changed_order(tmp_path):
    def models(directory):
        directory.mkdir()
        paths = [directory/(str(i)+".lib") for i in range(5)]
        for i, path in enumerate(paths):
            path.write_text("Decoded Liberty model "+str(i))
        return paths
    old = models(tmp_path/"old_store")
    new = models(tmp_path/"new_store")
    profile = {"models": [file_ref(p) for p in old], "compare_threads": "1,2"}
    assert bind_decoded_models(profile, new) == {"models": [file_ref(p) for p in new], "compare_threads": "1,2"}
    with pytest.raises(ContractError, match="ordered Liberty"):
        bind_decoded_models(profile, new[::-1])
    new[0].write_text("Different contents")
    with pytest.raises(ContractError, match="ordered Liberty"):
        bind_decoded_models(profile, new)
