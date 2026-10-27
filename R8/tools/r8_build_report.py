"""Build the English R8 report from actual terminal campaign measurements.

This local renderer never submits EDA or alters campaign/model state.
Run with --prepare-only while results are absent. Actual PDF/deck generation
requires a terminal r8_pilot_summary_v1, including partial outcomes if any.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(r"C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies")
PLUGIN = Path(r"C:\Users\15031\.codex\plugins\cache\openai-primary-runtime")
PDF_SKILL = PLUGIN/"pdf/26.1020.11348/skills/pdf"
LABELS = {"random":"Random","bo":"Constrained GP-EI","cost_aware":"Constrained GP-EI/E[T]"}
COLORS = {"random":"#135c8f","bo":"#b24c20","cost_aware":"#286440"}
REFERENCES = [
    ("Bergstra and Bengio, Random Search for Hyper-Parameter Optimization, JMLR 13, 2012.",
     "https://jmlr.org/papers/v13/bergstra12a.html"),
    ("Snoek, Larochelle and Adams, Practical Bayesian Optimization of Machine Learning Algorithms, NeurIPS, 2012.",
     "https://proceedings.neurips.cc/paper/2012/file/05311655a15b75fab86956663e1819cd-Paper.pdf"),
    ("Gelbart, Snoek and Adams, Bayesian Optimization with Unknown Constraints, 2014.",
     "https://arxiv.org/abs/1403.5607"),
    ("Ma, Yu and Yu, CAD Tool Design Space Exploration via Bayesian Optimization, 2019.",
     "https://arxiv.org/abs/1912.06460"),
    ("Clark et al., ASAP7: A 7-nm finFET predictive process design kit, Microelectronics Journal 53, 105-115, 2016.",
     "https://doi.org/10.1016/j.mejo.2016.04.006"),
    ("EECS E6693, L02 logistics, slide 14; course final report and presentation requirements.",
     "https://drive.google.com/file/d/1pvgucBo1j-SwoZp54YEJKrp-RPrUAUQf/view"),
]
METHODS_TEXT = [
    "Experiments use a 1.000 ns clock, Genus 21.16-s062_1 and Conformal 21.20-s200, with ASAP7 7.5-track _28 LVT/TT NLDM libraries. The source-bound R7 model ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1 is qualified_revised, not qualified_equivalent; independent numerical RC calibration was not established. Area is reported in library_area, not physical square micrometres.",
    "The objective is the smallest observed mapped standard-cell area that satisfies the frozen timing and preservation rules. The unit is library_area. A model prediction never establishes feasibility. Only a valid measured trial with the required PPA checks and full-top Conformal result may become the incumbent.",
    "The pilot uses one SHA256 design and seed 11. Each method pays for a fresh MMM and HHH control in that order. The same frozen domain contains 36 effort configurations; controls are excluded from the later proposals. Random consumes the existing seed-11 order without replacement. Each method admits at most 12 new proposals.",
    "The two Bayesian selectors share independent Gaussian-process models for area and reported worst setup slack. Their categorical covariance is exp(-0.5 times Hamming distance), with amplitude 1 and diagonal noise variance 1e-6. Hyperparameters remain fixed. Responses use their observed mean and population standard deviation, with minimum scales of 1% of mean area, 5 ps for slack and 0.1 for log wall time.",
    "The standard acquisition is EI(area) times the Gaussian probability of nonnegative slack. EI uses the best observed feasible area. The cost-aware acquisition divides the same numerator by E[T] from a log-runtime GP, exp(mu_logT + variance_logT/2). This is an explicit EI/E[T] variant; the original EI-per-second treatment uses expected inverse duration [2]. Constraint weighting follows the independent-model motivation in [3]. These probabilities have not been calibrated.",
    "Both selectors exclude invalid trials from area/slack regression and never impute zero area. The runtime response uses positive finite complete_wall_s only from valid completed full-proof trials, whether timing-feasible or infeasible. Failed and censored costs remain charged but do not train the runtime GP. An absent feasible fresh MMM stops the method. Acquisition ties use a lexicographic configuration tuple.",
    "The observed winner is ranked by area, then complete-trial wall time on an exact area tie, then configuration identity. One fresh confirmation reruns that configuration. The declared agreement limits are relative area spread at most 0.001 (0.1%) and slack difference at most 5 ps. A failed confirmation yields no returned winner and does not trigger reranking or a control fallback.",
]
LIMITATIONS = [
    "This is a single-seed exploratory pilot on one design. It neither completes the old three-seed Random C protocol nor supports a statistical claim that one algorithm is superior.",
    "Methods run in the fixed order Random, BO, cost-aware BO. Shared-host load and time of day can confound runtime comparisons. Fresh controls avoid a free historical cache but do not remove this confounding.",
    "The 36-point space and fixed GP choices constrain the conclusions. A heuristic feasibility probability does not constitute calibrated uncertainty. A reported WNS of zero establishes no measured positive timing headroom.",
    "The results concern logic synthesis under a qualified source-bound model. ASAP7 is a predictive research technology [5]. No placement/routing, physical sign-off, foundry correlation or silicon validation is established by this experiment.",
    "The main curve uses actual search-phase elapsed time, including selection, transport and parsing. Trial wall and native wall/CPU are separate nested diagnostics and are not added to it. Conservative tails, preparation, historical R7 costs and confirmations belong in separate accounts.",
]
INTRO = [
    "Synthesis settings change both design quality and the time needed to observe it. Under a fixed compute budget, a method that improves area per evaluation can still make slower progress in elapsed time. This project evaluates that tradeoff while keeping the RTL, library, clock target and admissible knob domain fixed.",
    "Random search supplies a transparent baseline [1]. GP-based Bayesian optimization uses a surrogate to prioritize expensive black-box evaluations [2], with CAD parameter exploration as a direct application [4]. Timing constraints motivate feasibility-weighted acquisition [3]. The study asks whether runtime-aware selection changes the observed outcome under the same finite budget; it does not assume an improvement in advance.",
]
REPRO = [
    "Every measurement retains its run ID, exact configuration, role, seed, evidence classification and source-result location. Search controls and proposals remain distinct from confirmation. Failed, infeasible and unrun cases retain their actual status; missing area is never represented by zero.",
    "The result tables and curves are generated from the terminal campaign summary. The main x-axis is actual cumulative_search_elapsed_s from the owner phase at result recording, including fresh controls, failures and orchestration overhead. Incumbents update only at completed eligible observations. Dashed extensions to the common 5400 s work budget carry forward the last known incumbent and represent no new measurement.",
    "Curves share a 5400 s work endpoint. Each search phase allows 5700 s (5400 s work plus 300 s tail); confirmation has a separate 3900 s allowance. Minimum remaining time and operation caps also apply. Allowances are not measured usage; phase costs, trial wall and CPU remain separately labelled.",
]

def number(value, digits=3):
    return "unavailable" if value is None else f"{value:.{digits}f}"

def reported_slack(value_ps):
    if value_ps is None:
        return "unavailable"
    return "0 (reported)" if value_ps==0 else f"{value_ps:.6g}"

def finite(value, field, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value):
        raise ValueError("Actual finite measurement required: "+field)
    if value < 0 or (positive and value <= 0):
        raise ValueError("Invalid measurement: "+field)
    return float(value)

def read_costs(path):
    """Consume finalizer costs without converting missing coverage to zero."""
    if path is None:
        return None, None
    value=json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(value,list):
        phases=value
        detail={"schema":"legacy_phase_list","phases":phases,"source":str(path.resolve())}
    elif isinstance(value,dict) and value.get("schema")=="r8_delivery_costs_v1":
        detail=value
        phases=value.get("phases")
    else:
        raise ValueError("Expected r8_delivery_costs_v1 or a phase list")
    if not isinstance(phases,list):
        raise ValueError("Cost summary phases must be a list")
    for row in phases:
        if not isinstance(row,dict) or not (row.get("name") or row.get("phase_id")):
            raise ValueError("Named phase cost row required")
        finite(row["allowance_s"],"phase/allowance_s")
        for key in ("charged_s","unused_s"):
            if key not in row:
                raise ValueError("Missing phase field: "+key)
            if row[key] is not None:
                finite(row[key],"phase/"+key)
        # Active/not-started fields are null in the finalizer's schema.
        # Preserve them, and preserve all coverage/history details verbatim.
    return phases,detail

def cost_paragraphs(detail):
    if not detail or detail.get("schema")!="r8_delivery_costs_v1":
        return []
    final=detail.get("R8_owner_charge_is_final") is True
    rows=[f'R8 closed-phase charge: {number(detail.get("R8_closed_phase_charge_s"))} s. '
          +("All declared phase charges are final." if final else
            "This is a closed-phase subtotal; the owner account is not final.")]
    rows.append(f'Recorded conservative tail charge: {number(detail.get("R8_closed_phase_conservative_tail_charge_s"))} s; '
                f'prestart charge: {number(detail.get("R8_closed_phase_prestart_charge_s"))} s. '
                "These are components of the phase charges, not additional costs.")
    for key,label in (("native_wall","Native wall"),("native_cpu","Native CPU"),("trial_full_wall","Full-trial wall")):
        coverage=detail.get(key) or {}
        rows.append(f'{label}: known subtotal {number(coverage.get("known_sum"))} s across '
                    f'{coverage.get("known_count","unavailable")}/{coverage.get("record_count","unavailable")} records; '
                    f'complete total {number(coverage.get("total"))} s. Unknown coverage remains unavailable.')
    failed=detail.get("failed_or_ineligible_trials") or {}
    cov=failed.get("full_wall") or {}
    rows.append(f'Failed or ineligible trials: {failed.get("count","unavailable")}; '
                f'known full-wall subtotal {number(cov.get("known_sum"))} s, complete total {number(cov.get("total"))} s. '
                "These costs remain in the same R8 account and are not added again.")
    for name,row in (detail.get("history") or {}).items():
        rows.append(f'Separate historical {name}: charged {number(row.get("charged_s"))} s, '
                    f'nested native wall {number(row.get("native_elapsed_nested_s"))} s, '
                    f'native CPU {number(row.get("native_cpu_s"))} s. No historical failure cost is refunded.')
    rows.append("Native wall, native CPU and full-trial wall are nested or different dimensions; none is added to owner wall. "
                "Research and software effort before owner start is unmeasured. Exact values and coverage remain in costs_summary.json.")
    return rows

def read_hme(path):
    if path is None or not path.exists():
        return None
    raw=json.loads(path.read_text(encoding="utf-8-sig"))
    proof=raw.get("preservation") or {}
    fields=("run_id","configuration","terminal","execution_status","evidence_status","preservation_status",
            "ppa_feasible","eligible","area_library_area","area_unit","worst_setup_slack_s",
            "complete_wall_s","native_wall_s","native_cpu_s")
    return dict({key:raw.get(key) for key in fields},source_result=str(path.resolve()),
                compare_points=proof.get("compare_points"),proof_status=proof.get("status"),
                excluded_from_method_training_and_curves=True)

def hme_paragraph(prelude):
    if not prelude:
        return None
    good=(prelude.get("terminal") is True and prelude.get("eligible") is True
          and prelude.get("evidence_status")=="valid" and prelude.get("preservation_status")=="pass"
          and prelude.get("area_unit")=="library_area")
    if not good:
        return ("The separate HME prelude does not supply an eligible result in the recorded evidence. "
                "It is excluded from method training, controls and comparison curves.")
    slack=prelude.get("worst_setup_slack_s")
    return (f'A separate fixed HME prelude reported {number(prelude.get("area_library_area"),5)} library_area, '
            f'WNS {reported_slack(None if slack is None else slack*1e12)} ps and full-top LEC pass '
            f'with {prelude.get("compare_points","unavailable")} compare points. Its complete-trial wall was '
            f'{number(prelude.get("complete_wall_s"))} s. This is an independent engineering check; '
            "it supplies no free training observation, warm-start result or point on the three method curves.")

def search_best_timing(controls, proposals):
    """First actual search completion at this snapshot's minimum eligible area."""
    eligible=[r for r in controls+proposals if r.get("eligible") is True
              and r.get("role") in ("fresh_control","random")]
    if not eligible:
        return {"first_best_search_elapsed_s":None,"first_best_search_run_id":None,
                "first_best_is_control":None,"best_improves_fresh_MMM":None}
    best=min(r["area_library_area"] for r in eligible)
    first=min((r for r in eligible if r["area_library_area"]==best),
              key=lambda r:r["cumulative_search_elapsed_s"])
    baseline=controls[0] if controls and controls[0].get("eligible") is True else None
    return {"first_best_search_elapsed_s":first["cumulative_search_elapsed_s"],
            "first_best_search_run_id":first["run_id"],
            "first_best_is_control":first["role"]=="fresh_control",
            "best_improves_fresh_MMM":None if baseline is None else best<baseline["area_library_area"]}

def load_results(summary_path, config_path, phase_costs_path=None, *, allow_partial=False, hme_path=None):
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if summary.get("schema") != "r8_pilot_summary_v1" or summary.get("unresolved_intents"):
        raise ValueError("A terminal R8 pilot summary without unresolved intents is required")
    if summary.get("status") != "complete" and not allow_partial:
        raise ValueError("Campaign is not complete; --allow-partial is only for an explicitly final partial report")
    methods=[]
    for key,label in LABELS.items():
        state=summary["methods"][key]
        trials=state["controls"]+state["random_trials"]
        elapsed=0.0
        phase_elapsed=0.0
        best=None
        curve=[]
        counts={}
        native_wall=0.0
        native_cpu=0.0
        native_complete=True
        for row in trials:
            if row.get("terminal") is not True:
                raise ValueError("Nonterminal trial cannot enter a final report: "+str(row.get("run_id")))
            elapsed += finite(row.get("complete_wall_s"),row["run_id"]+"/complete_wall_s",positive=True)
            timestamp=finite(row.get("cumulative_search_elapsed_s"),row["run_id"]+"/cumulative_search_elapsed_s",positive=True)
            if timestamp < phase_elapsed:
                raise ValueError("Search phase observation times are not monotonic")
            phase_elapsed=timestamp
            category=row["classification"]
            counts[category]=counts.get(category,0)+1
            if row.get("eligible"):
                if category != "valid_feasible" or row.get("area_unit") != "library_area":
                    raise ValueError("Eligible result classification/unit differs")
                area=finite(row.get("area_library_area"),row["run_id"]+"/area_library_area",positive=True)
                best=area if best is None else min(best,area)
            curve.append({"elapsed_s":phase_elapsed,"trial_wall_sum_s":elapsed,"best_feasible_area":best,"run_id":row["run_id"],
                          "classification":category})
            if row.get("native_wall_s") is None or row.get("native_cpu_s") is None:
                native_complete=False
            else:
                native_wall+=finite(row["native_wall_s"],"native_wall_s")
                native_cpu+=finite(row["native_cpu_s"],"native_cpu_s")
        attempt=state.get("confirmation_attempt")
        confirmed=state.get("confirmed_selection")
        if attempt is not None and attempt.get("terminal") is not True:
            raise ValueError("Confirmation is not terminal")
        methods.append({"id":key,"label":label,"status":state["status"],"stop_reason":state.get("stop_reason"),
            **search_best_timing(state["controls"],state["random_trials"]),
            "trial_count":len(trials),"proposal_count":len(state["random_trials"]),"counts":counts,
            "search_trial_wall_s":elapsed,"last_observation_phase_elapsed_s":phase_elapsed if trials else None,
            "native_wall_s":native_wall if native_complete else None,
            "native_cpu_s":native_cpu if native_complete else None,"best_area":best,"curve":curve,
            "confirmation_wall_s":None if attempt is None else finite(attempt.get("complete_wall_s"),"confirmation wall",positive=True),
            "confirmed_area":None if confirmed is None else confirmed["area_library_area"],
            "confirmed_wns_ps":None if confirmed is None else confirmed["worst_setup_slack_s"]*1e12,
            "confirmation_status":"not_run" if attempt is None else attempt["classification"],
            "trials":trials,"confirmation_attempt":attempt})
    phase_costs,cost_details=read_costs(phase_costs_path)
    return {"schema":"r8_report_data_v1","status":summary["status"],"source_summary":str(summary_path.resolve()),
            "source_config":str(config_path.resolve()),"methods":methods,"phase_costs":phase_costs,
            "cost_details":cost_details,"hme_prelude":read_hme(hme_path),
            "search_discussion":search_discussion(methods),
            "budget":config["budget"],"references":[{"title":x,"url":y} for x,y in REFERENCES],
            "settings":{"benchmark":"SHA256","seed":11,"domain_size":36,"period_ns":config["period_s"]*1e9,
                        "selection":config["selection"],"method_order":config["methods"]},
            "limitations":LIMITATIONS,"methods_text":METHODS_TEXT,"reproducibility":REPRO,
            "area_unit":"library_area","original_conditional_C_complete":False}

def search_discussion(methods):
    """Describe measured search outcomes without inferring general superiority."""
    by_id={m["id"]:m for m in methods}
    rows=[by_id.get(k) for k in LABELS]
    if any(r is None or r.get("best_area") is None for r in rows):
        return ["A three-way best-area comparison is unavailable in this snapshot.",
                "This single-seed study uses a fixed method order and does not establish causal or statistical superiority."]
    random,bo,cost=rows
    equal=len({r["best_area"] for r in rows})==1
    finding=(f'All three methods reached the same observed search minimum of {number(random["best_area"],5)} library_area.'
             if equal else "The observed search minima differ, so each first-best time refers to a different area target.")
    timing=(f'First-best search times were Random {number(random["first_best_search_elapsed_s"])} s, '
            f'GP-EI {number(bo["first_best_search_elapsed_s"])} s and GP-EI/E[T] '
            f'{number(cost["first_best_search_elapsed_s"])} s.')
    if (equal and all(r["first_best_search_elapsed_s"] is not None for r in rows)
            and max(bo["first_best_search_elapsed_s"],cost["first_best_search_elapsed_s"])<random["first_best_search_elapsed_s"]):
        timing+=" Both BO variants reached it earlier than Random."
    out=[finding,timing]
    bo_sequence=[r["configuration"] for r in bo["trials"] if r.get("role")=="random"]
    cost_sequence=[r["configuration"] for r in cost["trials"] if r.get("role")=="random"]
    if bo_sequence and bo_sequence==cost_sequence:
        out.append(f'The two BO variants proposed the same {len(bo_sequence)} configurations in the same order. '
                   "Runtime weighting did not change this observed proposal sequence.")
    if (bo["best_area"]==cost["best_area"] and bo["first_best_search_elapsed_s"] is not None
            and cost["first_best_search_elapsed_s"] is not None
            and cost["first_best_search_elapsed_s"]>=bo["first_best_search_elapsed_s"]):
        out.append("Cost-aware selection showed no observed advantage over standard BO in best area or first-best time in this pilot.")
    out.append("One seed and the fixed Random/BO/cost-aware order leave shared-host runtime confounding. "
               "These observations do not establish causal or statistical superiority.")
    return out

def result_paragraphs(data):
    out=[]
    for row in data["methods"]:
        counts=row["counts"]
        failed=sum(v for k,v in counts.items() if k not in ("valid_feasible","valid_infeasible"))
        first_best=("No eligible first-best run is available." if row["first_best_search_elapsed_s"] is None
            else f'First-best run: {row["first_best_search_run_id"]}.')
        improvement=({True:"The observed search minimum strictly improves on its own fresh MMM area.",
                      False:"There is no strict search-area improvement over its own fresh MMM.",
                      None:"An eligible fresh MMM area reference is unavailable."}[row["best_improves_fresh_MMM"]])
        out.append(f'{row["label"]}: {row["trial_count"]} search trials ({row["proposal_count"]} proposals), '
            f'{counts.get("valid_feasible",0)} valid feasible, {counts.get("valid_infeasible",0)} valid infeasible '
            f'and {failed} other terminal outcomes; trial-wall sum {number(row["search_trial_wall_s"])} s. '
            f'{first_best} {improvement} '
            f'Confirmation: {row["confirmation_status"]}.')
    return out

def draw_curve(data, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7.0,3.4))
    for row in data["methods"]:
        points=[x for x in row["curve"] if x["best_feasible_area"] is not None]
        if points:
            ax.step([x["elapsed_s"] for x in points],[x["best_feasible_area"] for x in points],
                    where="post",label=row["label"],color=COLORS[row["id"]],linewidth=1.7)
            ax.scatter(points[-1]["elapsed_s"],points[-1]["best_feasible_area"],s=18,color=COLORS[row["id"]])
            end=data["budget"]["search_work_s"]
            if points[-1]["elapsed_s"] < end:
                ax.plot([points[-1]["elapsed_s"],end],[points[-1]["best_feasible_area"]]*2,
                        linestyle="--",color=COLORS[row["id"]],linewidth=1.2)
    ax.set_xlabel("Actual cumulative search-phase elapsed time (s)")
    end=max([data["budget"]["search_work_s"]]+[p["elapsed_s"] for m in data["methods"] for p in m["curve"]])
    ax.set_xlim(0,end)
    ax.set_ylabel("Best feasible area (library_area)")
    ax.grid(alpha=.25)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(fontsize=8)
    ax.ticklabel_format(useOffset=False,style="plain",axis="y")
    fig.tight_layout()
    fig.savefig(out,dpi=200)
    plt.close(fig)

def pdf_report(data, out, image_path):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_JUSTIFY
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import BaseDocTemplate,PageTemplate,Frame,Paragraph,Spacer,PageBreak,NextPageTemplate,Table,TableStyle,Image
    from pypdf import PdfReader
    styles={
      "body":ParagraphStyle("Body",fontName="Times-Roman",fontSize=10,leading=12.5,alignment=TA_JUSTIFY,spaceAfter=6),
      "title":ParagraphStyle("Title",fontName="Times-Bold",fontSize=17,leading=20,spaceAfter=9),
      "head":ParagraphStyle("Head",fontName="Times-Bold",fontSize=11,leading=13,spaceBefore=7,spaceAfter=5),
      "small":ParagraphStyle("Small",fontName="Times-Roman",fontSize=8,leading=10,spaceAfter=4),
      "table":ParagraphStyle("Table",fontName="Times-Roman",fontSize=8,leading=10)}
    def p(text,style="body"):return Paragraph(escape(text),styles[style])
    def section(title,items):
        return [p(title,"head")]+[p(x) for x in items]
    w,h=letter
    margin=42
    gap=20
    col=(w-2*margin-gap)/2
    def footer(canvas,doc):
        canvas.setFont("Times-Roman",8)
        canvas.drawString(margin,24,"EECS E6693 | SHA256 R8 | single-seed exploratory pilot")
        canvas.drawRightString(w-margin,24,str(doc.page))
    doc=BaseDocTemplate(str(out),pagesize=letter,leftMargin=margin,rightMargin=margin,topMargin=margin,bottomMargin=42)
    frames=[Frame(margin,42,col,h-84,id="left",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0),
            Frame(margin+col+gap,42,col,h-84,id="right",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)]
    wide=Frame(margin,42,w-2*margin,h-84,id="wide",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="two",frames=frames,onPage=footer),PageTemplate(id="wide",frames=[wide],onPage=footer)])
    story=[p("Equal-Budget Search for Timing-Constrained SHA256 Synthesis","title"),
           p("Random, constrained GP-EI and GP-EI/E[T]: a single-seed pilot","small")]
    abstract=("We compare three sequential selection methods over a fixed 36-configuration Genus effort domain "
      "for SHA256 under the same declared budget. The protocol specifies fresh controls and one independent "
      "winner confirmation per method. Actual valid outputs determine timing feasibility and mapped area in library_area. "
      f'The campaign status is {data["status"]}. '
      "This pilot evaluates one seed and does not establish statistical superiority. "
      +" ".join(data["search_discussion"][:2]))
    story+=section("Abstract",[abstract])
    story+=section("I. Introduction and Related Work",INTRO)
    story+=section("II. Search and Confirmation Methods",METHODS_TEXT)
    story+=section("III. Reproducibility and Cost",REPRO)
    hme_text=hme_paragraph(data.get("hme_prelude"))
    story+=[NextPageTemplate("wide"),PageBreak()]
    story+=section("IV. Observed Results",["Figure 1 uses actual search-phase elapsed time, including controls, failures and orchestration. "
       "The curve changes only after an eligible result finishes. Dashed extensions carry the last observation to the common work-budget endpoint; they are not new measurements. Confirmation costs are separate."])
    story += [Image(str(image_path),width=w-2*margin,height=(w-2*margin)*3.4/7.0)]
    story += [p("Figure 1. Observed incumbent versus cumulative_search_elapsed_s; dashed segments are explicit carry-forward. Trial/native wall and CPU are not added.","small")]
    values=[["Method","Search trials","First best (s)","Best area","Confirmed area","WNS (ps)"]]
    for row in data["methods"]:
        values.append([row["label"],str(row["trial_count"]),number(row["first_best_search_elapsed_s"]),number(row["best_area"],5),number(row["confirmed_area"],5),reported_slack(row["confirmed_wns_ps"])])
    table=Table([[p(x,"table") for x in row] for row in values],colWidths=[130,45,80,90,90,93],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("LINEBELOW",(0,0),(-1,0),.6,colors.black),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    story+=[table,Spacer(1,10)]
    story+=[p("First best is the earliest actual search completion at the minimum eligible area in this snapshot. "
              "It includes fresh controls and excludes confirmation, fixed HME and dashed carry-forward. "
              "A control-level minimum retains its actual completion time; no improvement is not encoded as zero seconds. "
              "Each method's target is its own observed minimum, which may differ across methods.","small")]
    story += [p(x) for x in result_paragraphs(data)]
    if hme_text:
        story += [p(hme_text)]
    story+=[NextPageTemplate("two"),PageBreak()]
    story+=section("Search comparison",[x for x in data["search_discussion"]])
    story+=section("V. Cost Details and Limitations",LIMITATIONS)
    for row in data["methods"]:
        story += [p(f'{row["label"]}: native wall {number(row["native_wall_s"])} s, CPU {number(row["native_cpu_s"])} s; '
                    f'confirmation complete-trial wall {number(row["confirmation_wall_s"])} s. These measurements are nested or separate as labelled.')]
    if data["phase_costs"]:
        story+=[p("Actual phase account","head")]
        for row in data["phase_costs"]:
            story+=[p(f'{row.get("name",row.get("phase_id"))} ({row.get("status","recorded")}): '
                      f'allowance {number(row["allowance_s"])} s, charged {number(row["charged_s"])} s, '
                      f'unused {number(row["unused_s"])} s.',"small")]
        story += [p(x,"small") for x in cost_paragraphs(data.get("cost_details"))]
    else:
        story+=[p("Phase-account totals are not supplied to this renderer. The trial costs above do not represent the full project cost, preparation or historical R7 spending.")]
    story+=section("VI. Conclusion",["The results above describe the sampled configurations under the declared single-seed budget. "
        "A returned design requires its separate confirmation. Larger repeated studies and additional benchmarks remain necessary before claiming robust algorithm advantage."])
    story += [p("References","head")]
    for i,(title,url) in enumerate(REFERENCES,1):
        story.append(Paragraph(f'[{i}] {escape(title)} <link href="{escape(url)}" color="#135c8f">Source</link>.',styles["small"]))
    doc.build(story)
    pages=len(PdfReader(out).pages)
    if pages>6:raise ValueError(f"Report exceeds course six-page limit: {pages}; shorten text before delivery")
    return pages

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--summary",type=Path,default=ROOT/"results/r8_campaign/summary.json")
    ap.add_argument("--config",type=Path,default=ROOT/"config/r8_campaign.json")
    ap.add_argument("--phase-costs",type=Path)
    ap.add_argument("--hme",type=Path,default=ROOT/"results/trials/r8_fixed_HME.json")
    ap.add_argument("--output",type=Path,default=ROOT/"reports/output/PROJECT_REPORT_EN.pdf")
    ap.add_argument("--build-dir",type=Path,default=ROOT/"reports/build")
    ap.add_argument("--prepare-only",action="store_true")
    ap.add_argument("--allow-partial",action="store_true")
    ap.add_argument("--plot-data",type=Path,help=argparse.SUPPRESS)
    ap.add_argument("--plot-python",type=Path,default=Path(r"C:\Users\15031\AppData\Local\Programs\Python\Python312\python.exe"))
    args=ap.parse_args()
    if args.plot_data:
        draw_curve(json.loads(args.plot_data.read_text(encoding="utf-8")),args.output)
        return
    if args.prepare_only:
        print(json.dumps({"renderer":"ready","native_started":False,"summary_exists":args.summary.exists(),
            "expected_schema":"r8_pilot_summary_v1","needs_terminal_results":True}))
        return
    if args.output.exists():
        raise FileExistsError("Use a new output name for each revision; preserve the previous report")
    started=time.monotonic()
    data=load_results(args.summary,args.config,args.phase_costs,allow_partial=args.allow_partial,hme_path=args.hme)
    build=args.build_dir
    build.mkdir(parents=True,exist_ok=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    data_path=build/"report_data.json"
    data_path.write_text(json.dumps(data,indent=2),encoding="utf-8")
    # Required artifact operation marker immediately precedes first PDF authoring.
    subprocess.run([str(RUNTIME/"node/bin/node.exe"),str(PDF_SKILL/"container_tools/mark_artifact_operation_started.mjs"),
                    "--operation-kind","create","--expected-output-count","1","--output-format","pdf"],cwd=PDF_SKILL,check=True)
    image_path=build/"best_feasible_area.png"
    import importlib.util
    if importlib.util.find_spec("matplotlib") is None:
        subprocess.run([str(args.plot_python),str(Path(__file__).resolve()),"--plot-data",str(data_path),
                        "--output",str(image_path)],check=True)
    else:
        draw_curve(data,image_path)
    chart_done=time.monotonic()
    candidate=build/("candidate_"+args.output.name)
    pages=pdf_report(data,candidate,image_path)
    # An over-six-page candidate remains private and never occupies the final path.
    with args.output.open("xb") as final_pdf:
        final_pdf.write(candidate.read_bytes())
    pdf_done=time.monotonic()
    # Render the actual PDF through bundled Poppler before visual handoff.
    subprocess.run([str(RUNTIME/"native/poppler/Library/bin/pdftoppm.exe"),
                    "-r","108","-png",str(args.output),str(build/"report_page")],check=True)
    print(json.dumps({"pdf":str(args.output),"pages":pages,"report_data":str(build/"report_data.json"),
                      "preparation_and_chart_s":chart_done-started,"pdf_build_s":pdf_done-chart_done,
                      "preview_render_s":time.monotonic()-pdf_done,"total_render_s":time.monotonic()-started,
                      "visual_review_required":True,"native_started":False}))

if __name__=="__main__":
    main()

