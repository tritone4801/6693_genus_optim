"""Replay new-method decisions from original sealed arm inputs and events."""
import math


def verify_policy(campaign, events, result, catalog):
    from auto_vlsi.common import ContractError, check_ref, read_json
    from auto_vlsi.completion import CompletionEstimator, STAGES
    from auto_vlsi.contracts import Recipe
    from auto_vlsi.policies import select_policy
    from auto_vlsi.proof import semantic_proof_key
    from auto_vlsi.search import Observation, RTL

    protocol = read_json(campaign/"protocol.json")
    context = read_json(campaign/"context.json")
    original = read_json(check_ref(campaign, context["original_inventory"]))
    registry = context["candidate_registry"]
    policy = select_policy([RTL(**r["rtl"]) for r in registry],
        [Recipe(**r) for r in protocol["recipes"]], catalog, protocol["search"], protocol["timing"]["period_s"]*1e12)
    estimator = CompletionEstimator(protocol)
    by_id = {t["trial_id"]: t for t in result["trials"]}
    keys, dependencies = {}, {}
    for row in registry:
        candidate = read_json(check_ref(campaign, row["candidate"]))
        keys[row["rtl"]["rtl_id"]] = semantic_proof_key("C1", original["elaboration_key"],
            candidate["elaboration_key"], protocol["equivalence_contract"], protocol["proof_profile"])

    def estimate(action, cache, pending):
        rtl = action.rtl
        key = keys[rtl.rtl_id]
        state = dependencies.get(key)
        identity = (rtl.forward_id, rtl.inverse_id) == policy.original_pair
        if state == "PENDING" and not identity:
            raise ContractError("A pending C1 dependency requires explicit recovery replay")
        if state not in (None, "PASS") and not identity and rtl.rtl_id not in cache:
            return None
        cached = identity or rtl.rtl_id in cache or state == "PASS"
        obligations = [(kind, key if kind == "C1" else action.action_id)
                       for kind in STAGES if kind != "C1" or not cached]
        return estimator.path(obligations, c1_state="SAME_ARM_PASS" if cached else "REQUIRED")["estimate_s"]

    model_uses = 0
    for event in events:
        kind, payload = event["kind"], event["payload"]
        if kind == "C1_DEPENDENCY" and payload["disposition"] == "PRODUCER":
            dependencies[payload["key"]] = "PENDING"
        elif kind == "C1_COMPLETE":
            dependencies[payload["key"]] = payload["status"]
        elif kind == "COMPLETION_ESTIMATOR_UPDATED":
            for sample in payload["samples"]:
                estimator.observe(**sample)
        elif kind == "ACCEPTANCE_OBSERVED":
            trial = by_id[payload["trial_id"]]
            record = trial["record"]
            measurement, proofs, acceptance = record["measurement"], record["proofs"], trial["acceptance"]
            stages = record["stage_attempts"]
            policy.ingest(Observation(policy.by_id[trial["action_id"]], measurement["area_decimal"],
                measurement["setup_wns_ps"], measurement["setup_tns_ps"], proofs["c1"]["status"],
                proofs["c2"]["status"], measurement["valid"], measurement["hard_constraints_pass"],
                acceptance["disposition"], acceptance.get("accepted_elapsed_s"), event["sequence"],
                sum(s["service_wall_s"] for s in stages), any(s["timeout_censored"] for s in stages)))
        elif kind == "ACTION_RESERVED":
            recorded = payload["decision"]
            selected = policy.propose_next(recorded["remaining_time_s"], estimate)
            if selected is None or selected[0].action_id != payload["action_id"]:
                raise ContractError("Policy replay selects a different action at "+payload["trial_id"])
            _, actual = selected
            fields = ("decision_class", "supporting_parents", "tie_key", "after_event_sequence",
                      "cached_recipe_streak", "new_rtl", "complete_incremental_cost_s", "permutation_key",
                      "permutation_position", "deferred", "opportunity_pool", "model_fallback")
            if any(actual.get(field) != recorded.get(field) for field in fields):
                raise ContractError("Decision replay provenance differs at "+payload["trial_id"])
            if recorded["model"] is not None:
                model_uses += 1
                a, b = actual["prediction"], recorded["prediction"]
                if (actual["model"]["training_action_ids"] != recorded["model"]["training_action_ids"] or
                        any(a[k] != b[k] for k in ("parent", "gain_bucket")) or
                        any(not math.isclose(a[k], b[k], abs_tol=1e-7, rel_tol=1e-9)
                            for k in ("area", "slack_ps", "gain"))):
                    raise ContractError("Measured opportunity model replay differs at "+payload["trial_id"])
    return {"decisions_replayed": len(policy.decisions), "model_assisted_decisions": model_uses,
            "policy": protocol["search"]["policy"], "exact_action_order_and_provenance": True}
