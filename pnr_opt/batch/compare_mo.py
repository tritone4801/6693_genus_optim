#!/usr/bin/env python3
"""Compare area+power BO studies under the same trial-hour budget.

For each study, trials are ordered by when they finished; trial-hours are the sum of their
wall times (a skipped point costs one placer run, 30 s).  At each budget level the
feasible (die area, activity-based power) points found so far give a Pareto front, its
hypervolume against one fixed reference point, the smallest die and the lowest power.

  python3 compare_mo.py mo_plain mo_rules --budget_h 60 --ref 150000 14 --out ../docs/mo_compare
"""
import argparse, csv, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import policy  # noqa: E402

SKIP_COST_S = 30


def load(study):
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studies", study)
    jobs = json.load(open(os.path.join(d, "state.json")))["jobs"]
    rows = []
    for j in jobs:
        if j["status"] == "skipped":
            cost, t = SKIP_COST_S, j["start"]
        elif j["status"] in ("done", "died"):
            cost, t = (j.get("wall_s") or (j.get("end", j["start"]) - j["start"])), j.get("end", j["start"])
        else:
            continue
        feas = j["status"] == "done" and j["margin"] >= 0 and j.get("area") is not None and j.get("power") is not None
        rows.append(dict(name=j["name"], status=j["status"], stopped=j.get("stopped"), t=t, cost_h=cost / 3600.0,
                         feasible=feas, area=j.get("area"), power=j.get("power")))
    rows.sort(key=lambda r: r["t"])
    h = 0.0
    for r in rows:
        h += r["cost_h"]
        r["cum_h"] = h
    return rows


def at_budget(rows, budget_h, ref):
    seen = [r for r in rows if r["cum_h"] <= budget_h + 1e-9]
    pts = [(r["area"], r["power"], r["name"]) for r in seen if r["feasible"]]
    front = policy.pareto_front(pts)
    return dict(trials_run=sum(r["status"] != "skipped" for r in seen),
                skipped=sum(r["status"] == "skipped" for r in seen),
                stopped_after_cts=sum(bool(r["stopped"]) for r in seen),
                feasible=len(pts), hours=round(seen[-1]["cum_h"], 1) if seen else 0.0,
                hypervolume=round(policy.hypervolume(pts, ref) / 1e3, 1),   # (um^2 x mW) / 1000
                best_area=round(min((a for a, _, _ in pts), default=float("nan"))),
                best_power=round(min((p for _, p, _ in pts), default=float("nan")), 3),
                front=[(round(a), round(p, 3), n) for a, p, n in front])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("studies", nargs="+")
    ap.add_argument("--budget_h", type=float, required=True)
    ap.add_argument("--ref", type=float, nargs=2, default=[150000.0, 14.0], help="reference (area um^2, power mW)")
    ap.add_argument("--step_h", type=float, default=5.0)
    ap.add_argument("--out", help="prefix for <out>.csv (hypervolume vs hours), <out>.json (summary), <out>.png")
    a = ap.parse_args()
    data = {s: load(s) for s in a.studies}
    summary = {s: at_budget(r, a.budget_h, a.ref) for s, r in data.items()}
    for s, v in summary.items():
        print("%-12s %5.1f h  run %2d  skipped %2d  stopped %2d  feasible %2d  HV %7.1f  best area %s  best power %s" % (
            s, v["hours"], v["trials_run"], v["skipped"], v["stopped_after_cts"], v["feasible"], v["hypervolume"],
            v["best_area"], v["best_power"]))
        for p in v["front"]:
            print("      front %7d um2  %6.3f mW  %s" % p)
    if a.out:
        steps = [round(x * a.step_h, 3) for x in range(1, int(a.budget_h / a.step_h) + 1)]
        with open(a.out + ".csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["hours"] + a.studies)
            for h in steps:
                w.writerow([h] + [at_budget(data[s], h, a.ref)["hypervolume"] for s in a.studies])
        json.dump(dict(budget_h=a.budget_h, ref=a.ref, studies=summary), open(a.out + ".json", "w"), indent=1)
        plot(data, a, a.out + ".png")


BLUE, ORANGE = "#2a78d6", "#eb6834"          # validated categorical slots 1-2 (as compare_search.py)
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def plot(data, a, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "font.family": "DejaVu Sans"})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.2), dpi=150)
    for (s, rows), col in zip(data.items(), (BLUE, ORANGE)):
        xs, ys = [0.0], [0.0]
        for r in rows:
            if r["cum_h"] > a.budget_h + 1e-9:
                break
            xs.append(r["cum_h"])
            ys.append(at_budget(rows, r["cum_h"], a.ref)["hypervolume"])
        ax1.step(xs, ys, where="post", color=col, linewidth=2, label=s)
        ax1.annotate("%s %.0f" % (s, ys[-1]), (xs[-1], ys[-1]), xytext=(4, 0), textcoords="offset points",
                     color=INK, fontsize=8.5, va="center")
        v = at_budget(rows, a.budget_h, a.ref)
        pts = [(r["area"], r["power"]) for r in rows if r["feasible"] and r["cum_h"] <= a.budget_h + 1e-9]
        ax2.plot([p[0] / 1e3 for p in pts], [p[1] for p in pts], "o", color=col, markersize=5, alpha=0.45,
                 markeredgecolor="white", markeredgewidth=1)
        fr = v["front"]
        fx, fy = [], []
        for ar, pw, _ in fr:   # staircase of the non-dominated set
            if fx:
                fx.append(ar / 1e3); fy.append(fy[-1])
            fx.append(ar / 1e3); fy.append(pw)
        ax2.plot(fx, fy, color=col, linewidth=2, label="%s front" % s)
        ax2.plot([f[0] / 1e3 for f in fr], [f[1] for f in fr], "o", color=col, markersize=6,
                 markeredgecolor="white", markeredgewidth=1.5)
    ax1.set_title("Hypervolume of feasible (area, power) vs trial-hours", color=INK, fontsize=10.5, loc="left")
    ax1.set_xlabel("trial-hours used")
    ax1.set_ylabel("hypervolume (µm² · mW / 1000)")
    ax1.set_xlim(0, a.budget_h * 1.18)
    ax2.set_title("Feasible trials and Pareto front at %.0f h" % a.budget_h, color=INK, fontsize=10.5, loc="left")
    ax2.set_xlabel("die area (1000 µm²)")
    ax2.set_ylabel("TT power, simulated activity (mW)")
    for ax in (ax1, ax2):
        ax.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    main()
