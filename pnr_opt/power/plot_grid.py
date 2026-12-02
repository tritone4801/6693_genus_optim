#!/usr/bin/env python3
"""Area vs glitch-aware power for every forward S-box x Genus recipe of the pipeline
(results/pwr/grid_summary.csv from collect_glitch.py) -> pareto_pipeline.png.

One scatter: x = synthesis area, y = TT power from the SDF-annotated SAIF. Colour and
marker shape both encode the S-box family; the Pareto front is drawn as a step line and
its points are labelled with their recipe (generic/map/opt efforts).
"""
import csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "pwr")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RES, "pareto_pipeline.png")
FAMILY = [  # design, label, colour (validated categorical slots 1-3), marker
    ("original_pipe", "original (table S-box)", "#2a78d6", "o"),
    ("winner_pipe", "trial_0016 composite field (area winner)", "#eb6834", "s"),
    ("nd_cr_pipe", "NIST low-depth", "#1baf7a", "^"),
]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

rows = [r for r in csv.DictReader(open(os.path.join(RES, "grid_summary.csv")))]
for r in rows:
    for k in ("area", "p_sdf", "wns_ps"):
        r[k] = float(r[k]) if r[k] not in ("", "None") else None
pts = [r for r in rows if r["wns_ps"] is not None and r["wns_ps"] >= 0]
front = sorted([g for g in pts if not any(o is not g and o["area"] <= g["area"] and o["p_sdf"] <= g["p_sdf"]
                and (o["area"] < g["area"] or o["p_sdf"] < g["p_sdf"]) for o in pts)], key=lambda g: g["area"])

plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
ax.grid(True, color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for d, lab, col, mk in FAMILY:
    xs = [r["area"] for r in pts if r["design"] == d]
    ys = [r["p_sdf"] for r in pts if r["design"] == d]
    ax.scatter(xs, ys, s=46, color=col, marker=mk, edgecolors="white", linewidths=1.2, label=lab, zorder=3)
fx, fy = [g["area"] for g in front], [g["p_sdf"] for g in front]
ax.step(fx, fy, where="post", color=INK2, linewidth=1.2, linestyle="--", zorder=2, label="Pareto front")
# recipes that land on the same point (generic effort never matters) share one label
groups = {}
for g in front:
    groups.setdefault((round(g["area"], 0), round(g["p_sdf"], 1)), []).append(g["recipe"])
for (x, y), recs in groups.items():
    ax.annotate("recipes " + ", ".join(sorted(recs)), (x, y), textcoords="offset points", xytext=(8, 8),
                fontsize=8, color=INK2)
win = min((r for r in pts if r["design"] == "winner_pipe"), key=lambda r: r["area"])
ax.annotate("never on the front, any recipe", (win["area"], win["p_sdf"]), textcoords="offset points",
            xytext=(14, -18), fontsize=8, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_xlabel("Synthesis area (ASAP7 library units)")
ax.set_ylabel("TT power with SDF-annotated SAIF (mW)")
ax.set_title("AES-128 pipeline: forward S-box x Genus recipe, glitch-aware power vs area", color=INK, fontsize=11, loc="left")
ax.legend(frameon=False, fontsize=8.5, loc="upper right")
ax.set_ylim(bottom=0)
fig.tight_layout()
fig.savefig(OUT)
print("wrote", OUT, "with", len(pts), "points,", len(front), "on the front")
