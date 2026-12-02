#!/usr/bin/env python3
"""Table and rankings from power/run_glitch.sh results: results/pwr/<design>/.

Per design: synthesis area, Genus TT power with default activity, zero-delay SAIF and
SDF SAIF (total and combinational 'logic' row), glitch power = SDF - zero (logic row),
glitch share of the SDF total.  Then the S-box variants ranked per top (core / pipeline)
by area, by default-activity power, and by glitch-aware (SDF SAIF) power, plus the
area-power product with SDF power, which is the glitch-aware search objective.

  python3 collect_glitch.py [results/pwr]   -> prints markdown, writes glitch_summary.csv
"""
import csv, os, re, sys

RES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "pwr")
VARIANTS = ["original", "winner", "en_cr", "nd_nd", "nd_cr"]


def rows_of(path):
    """{category: total_W} from a Genus report_power table (Subtotal included)."""
    out = {}
    for line in open(path):
        p = line.split()
        if len(p) == 6 and re.match(r"^[a-zA-Z]+$", p[0]):
            try:
                out[p[0]] = float(p[4])
            except ValueError:
                pass
    return out


def metric(path, key):
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and p[0] == key:
            return float(p[-1])
    return None


rows = []
for top in ("", "_pipe"):
    for v in VARIANTS:
        d = os.path.join(RES, v + top)
        if not os.path.exists(os.path.join(d, "power_sdf.rpt")):
            continue
        p = {k: rows_of(os.path.join(d, "power_%s.rpt" % k)) for k in ("default", "zero", "sdf")}
        r = dict(top="pipeline" if top else "core", variant=v,
                 area=metric(os.path.join(d, "syn_metrics.txt"), "syn.design.area"),
                 p_default=p["default"]["Subtotal"] * 1e3, p_zero=p["zero"]["Subtotal"] * 1e3,
                 p_sdf=p["sdf"]["Subtotal"] * 1e3,
                 logic_zero=p["zero"]["logic"] * 1e3, logic_sdf=p["sdf"]["logic"] * 1e3)
        r["glitch"] = r["logic_sdf"] - r["logic_zero"]
        r["glitch_share"] = r["glitch"] / r["p_sdf"]
        r["ap"] = r["area"] * r["p_sdf"]
        rows.append(r)

if not rows:
    sys.exit("no results under " + RES)
with open(os.path.join(RES, "glitch_summary.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

print("| top | S-box | syn area | P default (mW) | P zero-delay SAIF | P SDF SAIF | glitch (mW) | glitch share | area x P_sdf |")
print("|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print("| %s | %s | %.1f | %.2f | %.2f | %.2f | %.3f | %.1f%% | %.0f |" % (
        r["top"], r["variant"], r["area"], r["p_default"], r["p_zero"], r["p_sdf"], r["glitch"],
        100 * r["glitch_share"], r["ap"]))
for top in ("core", "pipeline"):
    rs = [r for r in rows if r["top"] == top]
    if not rs:
        continue
    print("\n%s rankings (best first):" % top)
    for key, label in (("area", "area"), ("p_default", "default-activity power"),
                       ("p_sdf", "glitch-aware power (SDF SAIF)"), ("ap", "area x glitch-aware power")):
        print("  %-32s %s" % (label, " < ".join(r["variant"] for r in sorted(rs, key=lambda r: r[key]))))
    # Pareto front on (area, glitch-aware power): a variant is dominated if another is no worse
    # on both and better on one.
    front = [r for r in rs if not any(o is not r and o["area"] <= r["area"] and o["p_sdf"] <= r["p_sdf"]
                                      and (o["area"] < r["area"] or o["p_sdf"] < r["p_sdf"]) for o in rs)]
    dom = {r["variant"]: [o["variant"] for o in rs if o is not r and o["area"] <= r["area"] and o["p_sdf"] <= r["p_sdf"]
                          and (o["area"] < r["area"] or o["p_sdf"] < r["p_sdf"])] for r in rs}
    print("  %-32s %s" % ("Pareto front (area, P_sdf)", ", ".join(r["variant"] for r in sorted(front, key=lambda r: r["area"]))))
    for v, by in dom.items():
        if by:
            print("  %-32s %s dominated by %s" % ("", v, ", ".join(by)))

# ---------------------------------------------------------------- recipe grid (run_grid.py)
# Directories <design>__e<GMO>: every design x Genus recipe evaluated by run_glitch.sh.
grid = []
for name in sorted(os.listdir(RES)):
    if "__e" not in name or not os.path.exists(os.path.join(RES, name, "power_sdf.rpt")):
        continue
    design, rec = name.split("__e")
    d = os.path.join(RES, name)
    p = {k: rows_of(os.path.join(d, "power_%s.rpt" % k)) for k in ("default", "zero", "sdf")}
    wns = metric(os.path.join(d, "syn_metrics.txt"), "syn.timing.setup.wns")
    grid.append(dict(design=design, recipe=rec, area=metric(os.path.join(d, "syn_metrics.txt"), "syn.design.area"),
                     wns_ps=wns, p_default=p["default"]["Subtotal"] * 1e3, p_zero=p["zero"]["Subtotal"] * 1e3,
                     p_sdf=p["sdf"]["Subtotal"] * 1e3, glitch=(p["sdf"]["logic"] - p["zero"]["logic"]) * 1e3))
if grid:
    with open(os.path.join(RES, "grid_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(grid[0]))
        w.writeheader()
        w.writerows(grid)
    feas = [g for g in grid if g["wns_ps"] is not None and g["wns_ps"] >= 0]
    front = sorted([g for g in feas if not any(o is not g and o["area"] <= g["area"] and o["p_sdf"] <= g["p_sdf"]
                    and (o["area"] < g["area"] or o["p_sdf"] < g["p_sdf"]) for o in feas)], key=lambda g: g["area"])
    print("\nrecipe grid: %d points, %d meet 1 ns at synthesis" % (len(grid), len(feas)))
    print("| design | recipe | area | P SDF (mW) | glitch (mW) | P default |")
    print("|---|---|---|---|---|---|")
    for d in sorted({g["design"] for g in grid}):
        gs = [g for g in grid if g["design"] == d]
        for lab, g in (("min area", min(gs, key=lambda g: g["area"])), ("min P_sdf", min(gs, key=lambda g: g["p_sdf"]))):
            print("| %s (%s) | %s | %.1f | %.2f | %.2f | %.2f |" % (d, lab, g["recipe"], g["area"], g["p_sdf"], g["glitch"], g["p_default"]))
        print("|   spread over 12 recipes |  | %.1f-%.1f | %.2f-%.2f | | |" % (min(g["area"] for g in gs), max(g["area"] for g in gs),
                                                                       min(g["p_sdf"] for g in gs), max(g["p_sdf"] for g in gs)))
    print("Pareto front (area, P_sdf) over all designs x recipes:")
    for g in front:
        print("  %s %s area %.1f P_sdf %.2f mW" % (g["design"], g["recipe"], g["area"], g["p_sdf"]))
    a_best = min(feas, key=lambda g: g["area"])
    print("area-only pick: %s %s (P_sdf %.2f mW)" % (a_best["design"], a_best["recipe"], a_best["p_sdf"]))
