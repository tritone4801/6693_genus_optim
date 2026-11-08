"""Read-only sealed evidence reporting and exact main-target arithmetic."""
from __future__ import annotations
import csv
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
from .common import ContractError, check_ref, file_ref, read_json, write_json


def trial_record(root, row):
    if not row["acceptance"]:
        return None, {"disposition": "NOT_CONSUMED", "eligible_for_incumbent": False}
    accepted = json.loads(row["acceptance"])
    validation = read_json(check_ref(root, accepted["validation"]))
    for ref in validation["artifacts"]:
        check_ref(root, ref)
    if not accepted.get("observation"):
        return validation["record"], dict(accepted, disposition="UNRESOLVED", eligible_for_incumbent=False)
    observed = read_json(check_ref(root, accepted["observation"]))
    if observed["validation"] != accepted["validation"]:
        raise ContractError("Accepted observation references another validation")
    return validation["record"], observed


def outcome(store, terminal_state):
    trials, eligible, excluded = [], [], []
    for row in store.db.execute("SELECT * FROM trials ORDER BY trial_id"):
        record, accepted = trial_record(store.root, row)
        request = json.loads(row["specification"])
        item = {"trial_id": row["trial_id"], "action_id": row["action_id"], "request": request,
                "acceptance": accepted, "record": record}
        trials.append(item)
        if accepted.get("eligible_for_incumbent") and accepted["accepted_elapsed_s"] <= store.clock.BUDGET:
            eligible.append(item)
        else:
            excluded.append(row["trial_id"])
    eligible.sort(key=lambda t: (Decimal(t["record"]["measurement"]["area_decimal"]), t["acceptance"]["authoritative_acceptance_event_sequence"]))
    context = read_json(store.root/"context.json")
    original = read_json(check_ref(store.root, context["original_inventory"]))
    baseline = next((t for t in trials if t["record"] and t["record"]["candidate_rtl_id"] == original["source_manifest"]["sha256"] and
                     t["request"]["recipe"] == {"generic": "medium", "map": "high", "opt": "high"}), None)
    winner = eligible[0] if eligible else None
    target, gain = "NOT_EVALUABLE", None
    if baseline and baseline in eligible:
        if winner:
            a0 = Decimal(baseline["record"]["measurement"]["area_decimal"])
            best = Decimal(winner["record"]["measurement"]["area_decimal"])
            target = "PASS_STRICTLY_ABOVE_3_PERCENT" if 100*best < 97*a0 else "NOT_REACHED"
            gain = str(100*(a0-best)/a0)
    elif store.metadata()["context_kind"] in ("MAIN", "COMPARISON"):
        if store.metadata()["context_kind"] == "MAIN":
            terminal_state = "BASELINE_INFEASIBLE" if baseline and baseline["record"] and baseline["record"]["measurement"]["valid"] else "BASELINE_INVALID"
        else:
            winner = None
    return {"schema_version": "auto_vlsi.sealed_result.v1", "campaign_id": store.metadata()["campaign_id"],
        "context_kind": store.metadata()["context_kind"], "campaign_status": terminal_state,
        "clock": store.clock.checkpoint(), "protocol_sha256": store.metadata()["protocol_sha256"],
        "eligible_trial_ids": [t["trial_id"] for t in eligible], "excluded_trial_ids": excluded,
        "baseline_trial_id": baseline["trial_id"] if baseline else None,
        "winner_trial_id": winner["trial_id"] if winner else None, "main_target": target,
        "exact_gain_percent": gain, "trials": trials,
        "qualification_data_imported": False, "physical_confirmation": "NOT_RUN", "method_comparison": "NOT_RUN"}


def seal(session, terminal_state):
    if session.runner.active_resources():
        raise ContractError("Cannot seal while native descendants or slots remain unresolved")
    result = outcome(session.store, terminal_state)
    session.store.seal(result)
    session.store.export_events(session.root/"events.jsonl")
    write_json(session.root/"sealed_result.json", result)
    return result


def read_sealed(root):
    root = Path(root).resolve()
    db = sqlite3.connect((root/"campaign.sqlite3").as_uri()+"?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        metadata = {r["key"]: json.loads(r["value"]) for r in db.execute("SELECT * FROM metadata")}
        if not metadata["sealed"]:
            raise ContractError("Reporting/confirmation needs a sealed campaign")
        events = [{"sequence": r["sequence"], "kind": r["kind"], "elapsed_s": r["elapsed_s"], "payload": json.loads(r["payload"])} for r in db.execute("SELECT * FROM events ORDER BY sequence")]
        seals = [e for e in events if e["kind"] == "CAMPAIGN_SEALED"]
        if len(seals) != 1:
            raise ContractError("Authoritative sealed event is absent or ambiguous")
        result = seals[0]["payload"]
        # Reporting cannot repair or promote a result. All accepted evidence
        # must still match what was sealed by the authoritative controller.
        for row in db.execute("SELECT * FROM trials ORDER BY trial_id"):
            trial_record(root, row)
        return metadata, events, result
    finally:
        db.close()


def _csv(path, fields, rows):
    with Path(path).open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def report(root, out, *, plots=True):
    root, out = Path(root).resolve(), Path(out).resolve()
    if out == root or out.is_relative_to(root):
        raise ContractError("Reports go in a new output directory outside the sealed campaign")
    metadata, events, result = read_sealed(root)
    out.mkdir(parents=True, exist_ok=False)
    protocol = read_json(root/"protocol.json")
    rows, best, best_area = [], [], None
    by_time = sorted(result["trials"], key=lambda t: t["acceptance"].get("accepted_elapsed_s") if t["acceptance"].get("accepted_elapsed_s") is not None else float("inf"))
    for t in by_time:
        r, a = t["record"], t["acceptance"]
        m = r["measurement"] if r else {}
        rows.append({"trial_id": t["trial_id"], "forward_id": t["request"]["forward_id"], "inverse_id": t["request"]["inverse_id"],
            "recipe": ''.join({'medium':'M','high':'H','extreme':'E'}[t["request"]["recipe"][k]] for k in ("generic","map","opt")),
            "c1_status": r["proofs"]["c1"]["status"] if r else "NOT_RUN", "c2_status": r["proofs"]["c2"]["status"] if r else "NOT_RUN",
            "measurement_valid": m.get("valid", False), "hard_constraints_pass": m.get("hard_constraints_pass", False),
            "area_decimal": m.get("area_decimal"), "area_unit": m.get("area_unit"), "setup_wns_ps": m.get("setup_wns_ps"),
            "setup_tns_ps": m.get("setup_tns_ps"), "disposition": a["disposition"], "accepted_elapsed_s": a.get("accepted_elapsed_s"),
            "eligible": t["trial_id"] in result["eligible_trial_ids"], "reasons": json.dumps(r.get("validation_reasons", []) if r else ["No independent consumption"], separators=(',',':'))})
        if t["trial_id"] in result["eligible_trial_ids"]:
            area = Decimal(m["area_decimal"])
            if best_area is None or area < best_area:
                best.append({"trial_id": t["trial_id"], "accepted_elapsed_s": a["accepted_elapsed_s"], "area_decimal": str(area)})
                best_area = area
    fields = ["trial_id", "forward_id", "inverse_id", "recipe", "c1_status", "c2_status", "measurement_valid", "hard_constraints_pass", "area_decimal", "area_unit", "setup_wns_ps", "setup_tns_ps", "disposition", "accepted_elapsed_s", "eligible", "reasons"]
    _csv(out/"trials.csv", fields, rows)
    _csv(out/"best_so_far.csv", ["trial_id", "accepted_elapsed_s", "area_decimal"], best)
    stages, accounting = [], {"native_cpu_seconds": 0., "supervisor_cpu_seconds": 0., "reserved_core_seconds": 0., "service_wall_s_sum_not_elapsed": 0., "memory_sampled_peak_rss_sum_bytes": 0}
    for path in sorted((root/"stages").glob("*/receipt.json")):
        r = read_json(path)
        stages.append({k: r.get(k) for k in ("stage_id", "trial_id", "kind", "state", "service_wall_s", "cpu_seconds", "supervisor_cpu_seconds", "reserved_core_seconds", "memory_peak_sampled_rss_sum_bytes", "timeout_censored")})
        accounting["native_cpu_seconds"] += r["cpu_seconds"]
        accounting["supervisor_cpu_seconds"] += r.get("supervisor_cpu_seconds", 0)
        accounting["reserved_core_seconds"] += r["reserved_core_seconds"]
        accounting["service_wall_s_sum_not_elapsed"] += r["service_wall_s"]
        accounting["memory_sampled_peak_rss_sum_bytes"] = max(accounting["memory_sampled_peak_rss_sum_bytes"], r["memory_peak_sampled_rss_sum_bytes"])
    accounting["controller_cpu_seconds"] = sum(e["payload"]["cpu_seconds"] for e in events if e["kind"] == "CONTROLLER_CPU_SEGMENT_ENDED")
    final_usage = [read_json(p) for p in sorted(root.glob("controller_usage_*.json"))]
    if final_usage:
        accounting["controller_usage_segments"] = final_usage
        accounting["controller_cpu_seconds"] = sum(r["cpu_seconds"] for r in final_usage)
    accounting["campaign_elapsed_s"] = result["clock"]["last_elapsed_s"]
    accounting["cpu_scope"] = "unique native RUSAGE_CHILDREN plus each supervisor RUSAGE_SELF and controller process segments; independent validation is a subset of controller work"
    accounting["memory_scope"] = "sampled process RSS sum; shared pages may be counted twice and transients may be missed"
    accounting["resource_profile"] = protocol["resource_profile"]
    costs = {'native_processes_including_tool_startup':0.,'supervisor_admission':0.,'cleanup_and_postrun_hashing':0.,
             'controller_admission':0.,'cold_target_preparation':0.,'controller_binding_preparation':0.,
             'independent_validation_and_acceptance':0.,'no_admissible_path_wait':0.}
    licensing_query_s = 0.
    semantic_validation_s = durable_acceptance_s = 0.
    for path in sorted((root/'stages').glob('*/receipt.json')):
        r=read_json(path)
        costs['native_processes_including_tool_startup']+=r.get('native_process_wall_s',0.)
        costs['supervisor_admission']+=r.get('launch_admission_wall_s',0.)
        costs['cleanup_and_postrun_hashing']+=r.get('cleanup_wall_s',0.)
        a=r.get('launch_admission') or {}
        licensing_query_s+=a.get('license_probe_wall_s',
            sum(v.get('raw',{}).get('wall_s',0.) for v in a.get('facts',{}).get('licenses',{}).values()))
    for e in events:
        p=e['payload']
        if e['kind']=='ADMISSION_OBSERVED':
            costs['controller_admission']+=p.get('controller_admission_wall_s',0.)
            licensing_query_s+=p['admission'].get('license_probe_wall_s',
                sum(v.get('raw',{}).get('wall_s',0.) for v in p['admission']['facts']['licenses'].values()))
        elif e['kind']=='COLD_TARGET_PREPARATION_COMPLETE':
            costs['cold_target_preparation']+=p['wall_s']
        elif e['kind']=='CONTROLLER_PHASE_COMPLETE':
            category='independent_validation_and_acceptance' if p['phase']=='independent_validation_and_durable_acceptance' else 'controller_binding_preparation'
            costs[category]+=p['wall_s']
        elif e['kind']=='NO_ADMISSIBLE_PATH_WAIT_ENDED':
            costs['no_admissible_path_wait']+=p['wall_s']
        elif e['kind']=='INDEPENDENT_SEMANTIC_VALIDATION_COMPLETE':
            semantic_validation_s+=p['wall_s']
        elif e['kind']=='DURABLE_ACCEPTANCE_COST':
            durable_acceptance_s+=p['wall_s']
    combined_validation=costs.pop('independent_validation_and_acceptance')
    costs['independent_semantic_validation']=semantic_validation_s
    costs['durable_acceptance']=durable_acceptance_s
    costs['validation_record_preparation']=max(0.,combined_validation-semantic_validation_s-durable_acceptance_s)
    costs['other_controller_supervisor_and_IO']=max(0.,accounting['campaign_elapsed_s']-sum(costs.values()))
    accounting['serial_wall_costs_s']=costs
    accounting['advisory_license_query_wall_s_subset_of_admission']=licensing_query_s
    accounting['cost_breakdown_scope']='serial disjoint wall phases; advisory license queries are a subset of admission, native internal license waiting remains included in native process wall'
    write_json(out/"resource_accounting.json", accounting)
    if stages:
        _csv(out/"stages.csv", list(stages[0]), stages)
    winner = next((t for t in result["trials"] if t["trial_id"] == result["winner_trial_id"]), None)
    write_json(out/"winner_manifest.json", {"schema_version": "auto_vlsi.winner.v1", "campaign_id": result["campaign_id"],
        "winner": winner, "main_target": result["main_target"], "exact_gain_percent": result["exact_gain_percent"], "sealed_database": file_ref(root/"campaign.sqlite3")})
    plot_status = "NOT_REQUESTED"
    if plots:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
        if best:
            x = [r["accepted_elapsed_s"]/60 for r in best]
            y = [float(Decimal(r["area_decimal"])) for r in best]
            axes[0].step(x+[metadata["clock"]["budget_s"]/60], y+[y[-1]], where="post", color="#146b80")
        axes[0].set(xlabel="Campaign elapsed (min)", ylabel="Verified whole-top cell area (library_area)", title="Independently accepted best so far", xlim=(0, metadata["clock"]["budget_s"]/60))
        for feasible, color, label in ((True,"#146b80","Feasible"),(False,"#bb5d30","Verified timing/constraint miss")):
            data = [r for r in rows if r["measurement_valid"] and r["c1_status"] in ("PASS_PROVEN","PASS_IDENTITY") and r["c2_status"] == "PASS_PROVEN" and r["hard_constraints_pass"] == feasible]
            axes[1].scatter([r["setup_wns_ps"] for r in data], [float(Decimal(r["area_decimal"])) for r in data], c=color, label=label, s=28)
        axes[1].axvline(0, color="#999999", linewidth=.8)
        axes[1].set(xlabel="Setup WNS (ps)", ylabel="Whole-top cell area (library_area)", title="Verified area and timing")
        axes[1].legend(fontsize=8)
        for ax in axes:
            ax.grid(alpha=.2)
        fig.tight_layout()
        fig.savefig(out/"synthesis_results.png", dpi=180)
        fig.savefig(out/"synthesis_results.svg")
        plt.close(fig)
        fig, ax = plt.subplots(figsize=(9,4.5))
        items=[(k,v/60) for k,v in costs.items() if v>0]
        ax.barh([k.replace('_',' ') for k,v in items],[v for k,v in items],color='#146b80')
        ax.set(xlabel='Charged serial wall time (min)',title='Campaign wall cost accounting')
        fig.tight_layout()
        fig.savefig(out/'wall_costs.png',dpi=180)
        fig.savefig(out/'wall_costs.svg')
        plt.close(fig)
        plot_status = "GENERATED_FROM_SEALED_VERIFIED_DATA"
    text = ["# AUTO_VLSI result", "", f"Campaign: **{result['campaign_status']}**. Main target: **{result['main_target']}**.", "",
        f"Campaign ID: `{result['campaign_id']}`. This is one cold optimization-history experiment after separately charged target integration qualification.", "",
        f"Original source: secworks/aes `80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc`, complete top `aes`. Baseline: MHH. Fixed period: {protocol['timing']['period_s']} s; nominal output load: {protocol['timing']['output_load_F']} F.", "",
        f"Start UTC epoch: {metadata['clock']['started_utc']}; immutable deadline: {metadata['clock']['deadline_utc']}; budget: {metadata['clock']['budget_s']} s. Actual elapsed at seal: {result['clock']['last_elapsed_s']:.3f} s.", "",
        f"Baseline trial: `{result['baseline_trial_id']}`. Locked winner: `{result['winner_trial_id']}`. Exact synthesis cell-area improvement (%): `{result['exact_gain_percent']}`. Strict target uses `100*A_best < 97*A0`.", "",
        f"Attempted joint evaluations: {len(rows)}; eligible: {len(result['eligible_trial_ids'])}; excluded: {len(result['excluded_trial_ids'])}. See trials.csv for separate proof, validity, feasibility and deadline states.", "",
        "The serial fallback was explicitly authorized. CPU masks, observed memory, stage stop limits, native CPU/service/wait evidence and accounting scope are in resource_accounting.json and stages.csv. Admission events retain license/resource waits; wall time is measured directly and includes unsuccessful work.", "",
        "The catalog was selected by frozen generic structural rules. C0 covers actual emitted binary byte functions; complete native C1 and candidate-to-fresh-netlist C2 are separately required. Same-campaign C1 reuse has one cost origin. Qualification target results never warm formal proof or PPA history.", "",
        "This result concerns mapped standard-cell synthesis area. No die-area, power, statistical confidence or comparative-algorithm claim is made. Fresh confirmation and matched physical results are separate records. Optional method comparison was not run.", "",
        f"Plots: {plot_status}. Reproduction: `python -m auto_vlsi run --protocol <frozen-protocol.json> --out <new-root> --campaign-id <new-id>` is refused for a second main campaign by the host registry. Recovery uses `python -m auto_vlsi resume --campaign {root}` and retains the original deadline.", ""]
    (out/"RESULT.md").write_text('\n'.join(text), encoding="utf-8")
    write_json(out/"report_manifest.json", {"schema_version": "auto_vlsi.report.v1", "sealed_database": file_ref(root/"campaign.sqlite3"),
        "outputs": [file_ref(p, logical_path=p.name) for p in sorted(out.iterdir()) if p.is_file()]})
    return result
