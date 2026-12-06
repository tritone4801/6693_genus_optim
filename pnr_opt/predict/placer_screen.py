#!/usr/bin/env python3
"""Can a 25-second placement run screen out P&R trials before they start?

For every (design, density) of the BO and random-search studies, the analytical placer
(github.com/kevinliu0402/placer) places the Innovus floorplan and times it with sta-engine.
Those scores only depend on the design and the density: the other knobs (useful skew, CTS
skew target, tie cells, timing-driven routing, hold margin) act after placement.

A screen scores a trial before it runs and skips it if the score is below that of every
feasible trial in the reference set. Two reference sets:
  - leave-one-trial-out (LOO): all other trials, as in the stop-after-CTS analysis;
  - leave-one-design-out (LODO): only trials of the other designs, i.e. a design the
    search has never run.
Skipping saves the trial's whole wall time.

  python3 placer_screen.py --trials trials.tsv --scores scores.tsv --runs results/runs.tsv --out results
"""
import argparse, csv, json, math, os
from collections import defaultdict


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_trials(path):
    cols = "study trial swns sfeps hwns hfeps rdrc cdrc area pwns cswns chwns wall".split()
    out = []
    for line in open(path):
        r = dict(zip(cols, line.rstrip("\n").split("\t")))
        design, _, dens, _ = r["trial"].split("__")[:4]
        r["design"], r["density"] = design, round(float(dens[1:]), 2)
        s = (fnum(r["sfeps"]) or 0) > 0
        h = (fnum(r["hfeps"]) or 0) > 0
        d = (fnum(r["rdrc"]) or 0) + (fnum(r["cdrc"]) or 0) > 0
        r["setup_fail"], r["hold_fail"], r["drc_fail"] = s, h, d
        r["feasible"] = r["swns"] not in ("NA", "") and not (s or h or d)
        r["wall_h"] = (fnum(r["wall"]) or 0) / 3600.0
        r["die"] = (fnum(r["area"]) or math.inf) / r["density"]
        out.append(r)
    return out


def load_scores(path):
    s = {}
    for r in csv.DictReader(open(path), delimiter="\t"):
        s[(r["design"], round(float(r["density"]), 2))] = {k: fnum(v) for k, v in r.items()
                                                           if k not in ("design", "density")}
    return s


def screen(trials, score, mode):
    """score(trial) -> float, higher = better. Returns the list of skipped trials."""
    skipped = []
    for t in trials:
        ref = [u for u in trials if u is not t and u["feasible"]
               and (mode == "loo" or u["design"] != t["design"])]
        vals = [score(u) for u in ref]
        vals = [v for v in vals if v is not None]
        v = score(t)
        if vals and v is not None and v < min(vals):
            skipped.append(t)
    return skipped


def summarize(name, mode, trials, skipped):
    best = {}
    for t in trials:
        if t["feasible"] and (t["study"] not in best or t["die"] < best[t["study"]]["die"]):
            best[t["study"]] = t
    total_h = sum(t["wall_h"] for t in trials)
    inf = [t for t in trials if not t["feasible"]]
    sk_inf = [t for t in skipped if not t["feasible"]]
    sk_feas = [t for t in skipped if t["feasible"]]
    saved = sum(t["wall_h"] for t in sk_inf) + sum(t["wall_h"] for t in sk_feas)
    lost_best = [t["study"] for t in sk_feas if best.get(t["study"]) is t]
    setup_inf = [t for t in inf if t["setup_fail"]]
    return dict(score=name, mode=mode, skipped=len(skipped),
                infeasible_skipped="%d of %d" % (len(sk_inf), len(inf)),
                setup_failures_skipped="%d of %d" % (sum(t["setup_fail"] for t in sk_inf), len(setup_inf)),
                feasible_skipped=len(sk_feas), study_best_skipped=",".join(lost_best) or "none",
                hours_saved=round(saved, 1), share="%.1f%%" % (100 * saved / total_h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", required=True)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--runs", help="data/runs.tsv: CTS finish times, for the screen + stop-after-CTS combination")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    trials = load_trials(a.trials)
    S = load_scores(a.scores)
    keys = [k for k in next(iter(S.values())).keys()]
    missing = sorted({(t["design"], t["density"]) for t in trials if (t["design"], t["density"]) not in S})
    if missing:
        raise SystemExit("no placer score for %s" % missing)

    scores = {"density (lower is better)": lambda t: -t["density"]}
    for k in keys:
        scores[k] = (lambda k: lambda t: S[(t["design"], t["density"])][k])(k)

    rows = []
    for name, f in scores.items():
        for mode in ("loo", "lodo"):
            rows.append(summarize(name, mode, trials, screen(trials, f, mode)))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "placer_screen.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print("%-28s %-4s skipped %3d  infeasible %-9s setup %-8s feasible %d  best %-8s  %5.1f h (%s)" % (
            r["score"], r["mode"], r["skipped"], r["infeasible_skipped"], r["setup_failures_skipped"],
            r["feasible_skipped"], r["study_best_skipped"], r["hours_saved"], r["share"]))

    # how well each score separates trials that fail setup (the failure placement can see)
    def auc(vals_pos, vals_neg):
        n = 0.0
        for p in vals_pos:
            for q in vals_neg:
                n += 1.0 if p < q else 0.5 if p == q else 0.0
        return n / (len(vals_pos) * len(vals_neg))
    print("\nAUC of each score for 'trial fails setup' (lower score = predicted to fail)")
    res = {}
    for name, f in scores.items():
        pos = [f(t) for t in trials if t["setup_fail"]]
        neg = [f(t) for t in trials if not t["setup_fail"] and t["swns"] != "NA"]
        res[name] = round(auc(pos, neg), 3)
        print("  %-28s %.3f" % (name, res[name]))
    json.dump(res, open(os.path.join(a.out, "placer_screen_auc.json"), "w"), indent=1)

    if a.runs:
        combo(trials, scores, a.runs, a.out)


def combo(trials, scores, runs_path, out):
    """On the trials with recorded CTS times: placer screen first, then the
    stop-after-CTS rule (CTS hold WNS, leave-one-trial-out) on the trials it lets run."""
    t_cts = {(r["study"], r["trial"]): fnum(r["t_cts_s"]) for r in csv.DictReader(open(runs_path), delimiter="\t")}
    T = [t for t in trials if t_cts.get((t["study"], t["trial"])) is not None]
    for t in T:
        t["t_cts_h"] = t_cts[(t["study"], t["trial"])] / 3600
    total = sum(t["wall_h"] for t in T)
    cts = lambda t: fnum(t["chwns"])
    def cts_stops(pool):
        out = []
        for t in pool:
            ref = [cts(u) for u in T if u is not t and u["feasible"] and cts(u) is not None]
            if ref and cts(t) is not None and cts(t) < min(ref):
                out.append(t)
        return out
    best = {}
    for t in T:
        if t["feasible"] and (t["study"] not in best or t["die"] < best[t["study"]]["die"]):
            best[t["study"]] = t
    rows = []
    for name in [None] + list(scores):
        for mode in (["loo", "lodo"] if name else ["-"]):
            skipped = screen(T, scores[name], mode) if name else []
            ran = [t for t in T if t not in skipped]
            stopped = cts_stops(ran)
            saved = sum(t["wall_h"] for t in skipped) + sum(t["wall_h"] - t["t_cts_h"] for t in stopped)
            lost = [t for t in skipped + stopped if t["feasible"]]
            rows.append(dict(screen=name or "none (CTS rule only)", mode=mode, trials=len(T),
                             skipped=len(skipped), stopped_after_cts=len(stopped), feasible_lost=len(lost),
                             study_best_lost=",".join(t["study"] for t in lost if best.get(t["study"]) is t) or "none",
                             hours_saved=round(saved, 1), share="%.1f%%" % (100 * saved / total)))
    with open(os.path.join(out, "placer_screen_plus_cts.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("\nscreen + stop-after-CTS on the %d trials with CTS times (%.1f h)" % (len(T), total))
    for r in rows:
        print("  %-28s %-4s skipped %2d  stopped %2d  feasible lost %d  best lost %-8s %5.1f h (%s)" % (
            r["screen"], r["mode"], r["skipped"], r["stopped_after_cts"], r["feasible_lost"], r["study_best_lost"],
            r["hours_saved"], r["share"]))


if __name__ == "__main__":
    main()
