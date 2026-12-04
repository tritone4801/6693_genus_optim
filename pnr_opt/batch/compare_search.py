#!/usr/bin/env python3
"""Bayesian optimization vs uniform random search on the same P&R knob space.

Both searches use the same 480-point space (policy.SPACE), the same budget (24 Innovus
runs per design), the same hosts' pool and the same feasibility rule (0 failing setup and
hold endpoints, 0 route DRC; policy.observation_from_metrics).  The objective is die area
(route cell area / density), smaller is better.

For each design it reports, in launch order, the best feasible die area after n trials,
the number of feasible trials, and how many trials each search needed to come within 1%
of the best area either search found.  Points that both searches ran are listed as a
reproducibility check (same knobs, separate Innovus runs).

  python3 compare_search.py orig_fix:orig_rand win_fix:win_rand --out ../docs/bo_vs_random.png
"""
import argparse, csv, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE = "#2a78d6", "#eb6834"          # validated categorical slots 1-2
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def load(study):
    jobs = json.load(open(os.path.join(HERE, "studies", study, "state.json")))["jobs"]
    jobs = sorted([j for j in jobs if j["status"] in ("done", "died")], key=lambda j: j["start"])
    for j in jobs:
        j["feasible"] = j["status"] == "done" and j.get("area") is not None and j["margin"] >= 0
    return jobs


def best_curve(jobs):
    best, out = None, []
    for j in jobs:
        if j["feasible"] and (best is None or j["area"] < best):
            best = j["area"]
        out.append(best)
    return out


def first_within(curve, target, tol=0.01):
    return next((i + 1 for i, b in enumerate(curve) if b is not None and b <= target * (1 + tol)), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+", help="bo_study:random_study per design")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "docs", "bo_vs_random.png"))
    ap.add_argument("--csv", default=os.path.join(HERE, "..", "docs", "bo_vs_random.csv"))
    a = ap.parse_args()

    plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "font.family": "DejaVu Sans"})
    fig, axes = plt.subplots(1, len(a.pairs), figsize=(5.2 * len(a.pairs), 4.2), dpi=150, squeeze=False)
    rows = []
    for ax, pair in zip(axes[0], a.pairs):
        bo_name, rnd_name = pair.split(":")
        bo, rnd = load(bo_name), load(rnd_name)
        design = bo[0]["name"].split("__")[0]
        cb, cr = best_curve(bo), best_curve(rnd)
        best_all = min(b for b in cb + cr if b is not None)
        for name, jobs, curve in ((bo_name, bo, cb), (rnd_name, rnd, cr)):
            fb = min((j for j in jobs if j["feasible"]), key=lambda j: j["area"], default=None)
            rows.append({
                "design": design, "study": name, "search": "BO" if name == bo_name else "random",
                "trials": len(jobs), "feasible": sum(j["feasible"] for j in jobs),
                "died": sum(j["status"] == "died" for j in jobs),
                "best_die_area": fb and round(fb["area"], 1), "best_trial": fb and fb["name"],
                "best_found_at_trial": fb and jobs.index(fb) + 1,
                "trials_to_within_1pct_of_best_overall": first_within(curve, best_all),
                "best_after_6": curve[5] if len(curve) >= 6 and curve[5] else None,
                "best_after_12": curve[11] if len(curve) >= 12 and curve[11] else None,
            })

        # reproducibility: same knob point run by both studies
        rk = {(j["name"]): j for j in rnd if j["status"] == "done"}
        for j in bo:
            o = rk.get(j["name"])
            if o and j["status"] == "done":
                print("  repeat %-45s BO area %.1f margin %.1f | random area %.1f margin %.1f"
                      % (j["name"], j["area"], j["margin"], o["area"], o["margin"]))

        for curve, col, lab in ((cb, BLUE, "Bayesian optimization"), (cr, ORANGE, "Random search")):
            xs = [i + 1 for i, b in enumerate(curve) if b is not None]
            ys = [b for b in curve if b is not None]
            ax.step(xs, ys, where="post", color=col, linewidth=2, label=lab)
            ax.plot(xs, ys, "o", color=col, markersize=4, markeredgecolor="white", markeredgewidth=1)
        ax.axhline(best_all, color=INK2, linewidth=0.8, linestyle=":")
        ax.set_title("%s: best feasible die area" % design, color=INK, fontsize=10.5, loc="left")
        ax.set_xlabel("trials launched")
        ax.set_ylabel("die area (µm²)")
        ax.set_xlim(0.5, max(len(cb), len(cr)) + 0.5)
        ax.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(a.out)

    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
