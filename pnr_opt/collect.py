#!/usr/bin/env python3
"""Summarize AES course-flow trials: results/<trial>/metrics.txt -> results/summary.csv + table.

Timing in ns from Innovus metrics (converted to ps here); syn.design.area is Genus
library area; route.design.area is placed area in the 4x-scaled ASAP7 LEF units.
"""
import csv, json, os, sys

RES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
COLS = [  # (column, metric key, scale)
    ("syn_area", "syn.design.area", 1), ("syn_wns_ps", "syn.timing.setup.wns", 1),
    ("route_wns_ps", "route.timing.setup.wns", 1000), ("route_tns_ps", "route.timing.setup.tns", 1000),
    ("route_feps", "route.timing.setup.feps", 1), ("hold_wns_ps", "route.timing.hold.wns", 1000),
    ("hold_feps", "route.timing.hold.feps", 1), ("route_area", "route.design.area", 1),
    ("instances", "route.design.instances", 1), ("wirelength", "route.route.wirelength", 1),
    ("power_mW", "route.power", 1), ("route_drc", "route.route.drc", 1), ("check_drc", "route.check.drc", 1),
]


def metrics(path):
    m = {}
    for line in open(path):
        parts = line.split()
        if len(parts) >= 2:
            m[parts[0]] = parts[-1]
    return m


rows = []
for name in sorted(os.listdir(RES)):
    d = os.path.join(RES, name)
    if not os.path.isfile(os.path.join(d, "trial_info.json")):
        continue
    info = json.load(open(os.path.join(d, "trial_info.json")))
    m = metrics(os.path.join(d, "metrics.txt")) if os.path.exists(os.path.join(d, "metrics.txt")) else {}
    row = {"trial": name, "rc": info["rc"], "wall_h": round(info["wall_s"] / 3600, 2)}
    for col, key, scale in COLS:
        try:
            row[col] = round(float(m[key]) * scale, 3)
        except (KeyError, ValueError):
            row[col] = ""
    rows.append(row)

if rows:
    with open(os.path.join(RES, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    keys = list(rows[0])
    print(" | ".join(keys))
    for r in rows:
        print(" | ".join(str(r[k]) for k in keys))
