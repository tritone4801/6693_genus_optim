#!/usr/bin/env python3
"""Train and evaluate post-route timing predictors on the P&R trials.

A. Endpoint level: will this endpoint fail setup / hold after routing?
   Two feature sets, by when they are available:
     synth  run knobs + zero-wire STA of the synthesized netlist (before P&R)
     cts    synth + the endpoint's post-CTS slack (about 59% into a trial)
   Scored on held-out trials (5-fold GroupKFold by trial) and on a held-out
   design (leave-one-design-out), against single-number baselines.
   A regression of route slack (endpoints the route report lists) is included.

B. Run level: stop a trial after CTS when it will not be feasible
   (feasible = 0 failing setup and hold endpoints and 0 route DRC).
   Leave-one-trial-out: the stop threshold is chosen on the other 62 trials
   as the most aggressive one that stops no feasible trial there, then applied
   to the held-out trial. Reports hours saved and feasible trials lost.

usage: train.py --data dataset.csv.gz --runs runs.tsv --out results_dir
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

try:  # scikit-learn < 1.0 keeps the histogram GBMs behind an experimental flag
    from sklearn.experimental import enable_hist_gradient_boosting  # noqa: F401
except ImportError:
    pass
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RUN = ["density", "skew_target_ps", "useful_skew", "tdr", "tie", "hold_margin_ps"]
SYN = ["syn_setup_slack", "syn_hold_slack", "syn_late_arrival", "syn_early_arrival", "syn_late_slew", "syn_early_slew"]
CAT = ["design", "vt", "group"]
FEATURES = {"synth": RUN + SYN + CAT, "cts": RUN + SYN + CAT + ["cts_slack"]}
SEED = 0


def encode(df, cols):
    X = df[cols].copy()
    for c in CAT:
        if c in X:
            X[c] = X[c].astype("category").cat.codes
    return X


def clf():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                          categorical_features=None, random_state=SEED)


def oof_scores(d, cols, folds):
    """Out-of-fold P(violates) for every row of d, with (train_idx, test_idx) folds."""
    X = encode(d, cols)
    X_cat = [X.columns.get_loc(c) for c in CAT if c in X]
    p = np.full(len(d), np.nan)
    for tr, te in folds:
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                           categorical_features=X_cat, random_state=SEED)
        m.fit(X.iloc[tr], d.violates.iloc[tr])
        p[te] = m.predict_proba(X.iloc[te])[:, 1]
    return p


def score_row(y, s):
    return {"roc_auc": round(roc_auc_score(y, s), 4), "avg_precision": round(average_precision_score(y, s), 4),
            "positives": int(y.sum()), "rows": int(len(y))}


def endpoint_level(data, out):
    results = {}
    oof_cts = {}
    for check in ("setup", "hold"):
        d = data[(data.check == check) & data.violates.notna()].reset_index(drop=True)
        y = d.violates.astype(int)
        res = {}
        # baselines: a lower slack means more likely to fail
        res["baseline: synth slack"] = score_row(y, -d[f"syn_{check}_slack"])
        res["baseline: CTS slack"] = score_row(y, -d.cts_slack.fillna(1e4))
        trial_folds = list(GroupKFold(n_splits=5).split(d, groups=d.trial))
        design_folds = [(np.where(d.design != g)[0], np.where(d.design == g)[0]) for g in sorted(d.design.unique())]
        for name, cols in FEATURES.items():
            p = oof_scores(d, cols, trial_folds)
            res[f"model ({name}), held-out trials"] = score_row(y, p)
            if name == "cts":
                oof_cts[check] = d.assign(p_violate=p)[["trial", "endpoint", "p_violate"]]
            cols_nd = [c for c in cols if c != "design"]
            p = oof_scores(d, cols_nd, design_folds)
            res[f"model ({name}), held-out design"] = score_row(y, p)
        results[check] = res

        # route-slack regression on listed endpoints (the route report's 1000 worst)
        r = data[(data.check == check) & (data.listed == 1)].reset_index(drop=True)
        X = encode(r, FEATURES["cts"])
        X_cat = [X.columns.get_loc(c) for c in CAT]
        pred = np.full(len(r), np.nan)
        lin = np.full(len(r), np.nan)  # baseline: route = a + b * cts_slack, fitted on the training trials
        c = r.cts_slack.fillna(r.cts_slack.median()).values
        for tr, te in GroupKFold(n_splits=5).split(r, groups=r.trial):
            b, a0 = np.polyfit(c[tr], r.route_slack.values[tr], 1)
            lin[te] = a0 + b * c[te]
            m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, categorical_features=X_cat,
                                              random_state=SEED)
            m.fit(X.iloc[tr], r.route_slack.iloc[tr])
            pred[te] = m.predict(X.iloc[te])
        ok = r.cts_slack.notna()
        results[check]["regression (listed endpoints, held-out trials)"] = {
            "rows": int(len(r)),
            "mae_model_ps": round(mean_absolute_error(r.route_slack, pred), 2),
            "mae_cts_slack_linear_fit_ps": round(mean_absolute_error(r.route_slack, lin), 2),
            "mae_cts_slack_as_is_ps": round(mean_absolute_error(r.route_slack[ok], r.cts_slack[ok]), 2),
            "mae_synth_slack_as_is_ps": round(mean_absolute_error(r.route_slack, r[f"syn_{check}_slack"]), 2),
        }
    with open(os.path.join(out, "endpoint_results.json"), "w") as f:
        json.dump(results, f, indent=2)
    return results, oof_cts


def run_level(data, runs, oof_cts, out):
    R = runs.copy()
    R["feasible"] = ((R["route.timing.setup.feps"] == 0) & (R["route.timing.hold.feps"] == 0)
                     & (R["route.route.drc"] == 0)).astype(int)
    agg = data.groupby(["trial", "check"]).cts_slack.agg(
        cts_wns="min", cts_tns=lambda x: x[x < 0].sum(), cts_nvio=lambda x: int((x < 0).sum())).unstack()
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    R = R.merge(agg, left_on="trial", right_index=True)
    for check, o in oof_cts.items():
        R = R.merge(o.groupby("trial").p_violate.sum().rename(f"exp_vio_{check}"), left_on="trial", right_index=True)
    knob = data.drop_duplicates("trial").set_index("trial")[RUN]
    R = R.merge(knob, left_on="trial", right_index=True, suffixes=("_run", ""))
    R["after_cts_h"] = (R.wall_s - R.t_cts_s) / 3600

    feats = RUN + ["cts_wns_setup", "cts_tns_setup", "cts_nvio_setup", "cts_wns_hold", "cts_tns_hold",
                   "cts_nvio_hold", "exp_vio_setup", "exp_vio_hold"]
    policies = {
        "CTS hold WNS (rule)": lambda tr, te: (R.cts_wns_hold.values[tr], R.cts_wns_hold.values[te]),
        "CTS WNS, worse of setup/hold (rule)": lambda tr, te: (
            np.minimum(R.cts_wns_setup, R.cts_wns_hold).values[tr], np.minimum(R.cts_wns_setup, R.cts_wns_hold).values[te]),
        "expected route violations from the endpoint model (rule)": lambda tr, te: (
            -(R.exp_vio_setup + R.exp_vio_hold).values[tr], -(R.exp_vio_setup + R.exp_vio_hold).values[te]),
    }

    def logistic(tr, te):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=2000))
        m.fit(R[feats].values[tr], R.feasible.values[tr])
        return m.predict_proba(R[feats].values[tr])[:, 1], m.predict_proba(R[feats].values[te])[:, 1]

    policies["logistic regression on CTS features"] = logistic

    rows, decisions = [], {}
    n = len(R)
    for name, score in policies.items():
        stop = np.zeros(n, dtype=bool)
        for i in range(n):
            tr = np.array([j for j in range(n) if j != i])
            s_tr, s_te = score(tr, np.array([i]))
            # higher score = more likely feasible; stop below the lowest score of a feasible training trial
            feas = R.feasible.values[tr] == 1
            thr = s_tr[feas].min()
            stop[i] = s_te[0] < thr
        f = R.feasible.values == 1
        rows.append({
            "policy": name,
            "trials stopped": int(stop.sum()),
            "infeasible stopped": f"{int((stop & ~f).sum())} of {int((~f).sum())}",
            "feasible stopped": int((stop & f).sum()),
            "hours saved": round(R.after_cts_h.values[stop].sum(), 1),
            "share of all trial hours": f"{100 * R.after_cts_h.values[stop].sum() / (R.wall_s.sum() / 3600):.1f}%",
        })
        decisions[name] = stop
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(out, "early_stop.csv"), index=False)

    # per-study check: is each study's best feasible trial (smallest route area) still run to the end?
    best_kept = {}
    for name, stop in decisions.items():
        kept = []
        for st, g in R.assign(stop=stop).groupby("study"):
            fe = g[g.feasible == 1]
            best = fe.loc[fe["route.design.area"].idxmin()] if len(fe) else None
            kept.append(f"{st}: {'kept' if best is not None and not best.stop else 'LOST'}")
        best_kept[name] = kept
    R.assign(**{f"stop[{k}]": v for k, v in decisions.items()}).to_csv(os.path.join(out, "runs_scored.csv"), index=False)
    return table, best_kept, R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    data = pd.read_csv(a.data)
    runs = pd.read_csv(a.runs, sep="\t")

    res, oof = endpoint_level(data, a.out)
    for check, r in res.items():
        print(f"\n== endpoint {check}: will it fail after route?")
        for k, v in r.items():
            print(f"  {k:55} {v}")
    table, best_kept, R = run_level(data, runs, oof, a.out)
    print(f"\n== run level: stop after CTS ({int(R.feasible.sum())} of {len(R)} trials feasible, "
          f"{R.wall_s.sum() / 3600:.1f} trial-hours, {R.after_cts_h.sum():.1f} of them after CTS)")
    print(table.to_string(index=False))
    for k, v in best_kept.items():
        print(f"  best feasible per study under '{k}': {', '.join(v)}")


if __name__ == "__main__":
    main()
