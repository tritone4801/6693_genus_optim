#!/usr/bin/env python3
"""Join post-route labels with features available before routing.

One row per (trial, endpoint, check) for setup and hold checks on every
register D pin and output port.

Features
  run:   design, placement density, CTS skew target, useful skew, timing-driven
         routing, tie cells, hold target slack (from the trial knobs)
  synth: zero-wire timing of the synthesized netlist from the sta-engine
         (https://github.com/kevinliu0402/sta-engine): worst setup and hold
         slack, late/early data arrival and slew at the pin, the flop cell and
         its register group
  cts:   the endpoint's setup and hold slack in the Innovus post-CTS report
         (written for every endpoint)

Label
  The route report lists the 1000 worst endpoints per check. For a listed
  endpoint the label is its slack. An unlisted endpoint is right-censored: its
  slack is at least the largest listed slack of that run (`bound_ps`). When
  the bound is >= 0, "violates after route" is known for every endpoint of the
  run; when more than 1000 endpoints fail (bound < 0) it is unknown (NaN) for
  the unlisted ones. The run-level failing-endpoint count is in runs.tsv.

usage: build_dataset.py --labels labels.tsv.gz --runs runs.tsv --sta <dir> --syn <dir> --out dataset.csv.gz
  <sta dir> holds <design>.ends.tsv and <design>.pins.tsv from
      sta ... -dump_endpoints <design>.ends.tsv -dump_pins <design>.pins.tsv
  <syn dir> holds <design>.syn.v.gz (for the flop cell names)
"""
import argparse
import gzip
import re

import numpy as np
import pandas as pd

LATE = {"setup", "recovery", "output_setup"}


def norm(name):
    # Some runs report flattened names (core_keymem_...), others hierarchical (core/keymem_...).
    return name.replace("/", "_")


def parse_knobs(k):
    parts = k.split("+")
    skew = next((int(p[4:]) for p in parts if re.fullmatch(r"skew\d+", p)), 100)
    hm = next((int(p[2:]) for p in parts if re.fullmatch(r"hm\d+", p)), 0)
    return {"skew_target_ps": skew, "useful_skew": int("nousk" not in parts), "tdr": int("tdr" in parts),
            "tie": int("tie" in parts), "hold_margin_ps": hm}


def reg_group(endpoint):
    # register family: strip indices and the pin, e.g. core_keymem_key_mem_reg[3][7]_D -> core_keymem_key_mem_reg
    return re.sub(r"_D$", "", re.sub(r"\[\d+\]", "", endpoint))


def cells_by_instance(path):
    """Flattened instance name -> library cell for a hierarchical gate-level netlist."""
    with gzip.open(path, "rt") as fh:
        text = fh.read()
    modules = {}
    for m in re.finditer(r"^module\s+(\w+)(.*?)^endmodule", text, re.M | re.S):
        modules[m.group(1)] = [(i.group(1), i.group(2).lstrip("\\"))
                               for i in re.finditer(r"^\s*(\w+)\s+(\\\S+|[\w$]+)\s*\(", m.group(2), re.M)
                               if i.group(1) not in ("input", "output", "wire", "assign", "inout")]
    top = next(n for n in modules if not any(n == t for insts in modules.values() for t, _ in insts))
    out = {}

    def walk(mod, prefix):
        for typ, name in modules[mod]:
            if typ in modules:
                walk(typ, prefix + name + "/")
            else:
                out[norm(prefix + name)] = typ

    walk(top, "")
    return out


def synth_features(design, sta_dir, syn_dir):
    e = pd.read_csv(f"{sta_dir}/{design}.ends.tsv", sep="\t")
    e["late"] = e.check.isin(LATE)
    g_late = e[e.late].groupby("endpoint")
    g_early = e[~e.late].groupby("endpoint")
    f = pd.DataFrame({
        "syn_setup_slack": g_late.slack.min(),
        "syn_late_arrival": g_late.arrival.max(),
        "syn_hold_slack": g_early.slack.min(),
        "syn_early_arrival": g_early.arrival.min(),
    })
    pins = pd.read_csv(f"{sta_dir}/{design}.pins.tsv", sep="\t", na_values=["NC"], index_col=0)
    f["syn_late_slew"] = pins.loc[f.index, ["slew_max_rise", "slew_max_fall"]].max(axis=1).values
    f["syn_early_slew"] = pins.loc[f.index, ["slew_min_rise", "slew_min_fall"]].min(axis=1).values
    cell_of = cells_by_instance(f"{syn_dir}/{design}.syn.v.gz")
    f.index = [norm(i) for i in f.index]
    inst = [i.rsplit("_", 1)[0] for i in f.index]  # strip "_D"
    f["flop_cell"] = [re.sub(r"_ASAP7.*", "", cell_of.get(i, "PORT")) for i in inst]
    f["vt"] = [re.sub(r".*_ASAP7_75t_", "", cell_of.get(i, "PORT")) for i in inst]
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--sta", required=True)
    ap.add_argument("--syn", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    runs = pd.read_csv(a.runs, sep="\t")
    lab = pd.read_csv(a.labels, sep="\t")
    lab["key"] = lab.endpoint.map(norm)
    rows = []
    for _, r in runs.iterrows():
        syn = synth_features(r.design, a.sta, a.syn)
        knobs = parse_knobs(r.knobs)
        lt = lab[lab.trial == r.trial]
        for check in ("setup", "hold"):
            route = lt[lt.report == f"route_{check}"].groupby("key").slack_ps.min()
            cts = lt[lt.report == f"cts_{check}"].groupby("key").slack_ps.min()
            bound = route.max()
            d = syn.copy()
            d["cts_slack"] = d.index.map(cts)
            d["route_slack"] = d.index.map(route)
            d["listed"] = d.route_slack.notna().astype(int)
            d["bound_ps"] = bound
            d["violates"] = np.where(d.listed == 1, (d.route_slack < 0).astype(float),
                                     0.0 if bound >= 0 else np.nan)
            d["check"] = check
            d["trial"] = r.trial
            d["design"] = r.design
            d["density"] = r.density
            for k, v in knobs.items():
                d[k] = v
            d["group"] = [reg_group(i) for i in d.index]
            missing = route.index.difference(d.index)
            if len(missing):
                raise SystemExit(f"{r.trial} {check}: {len(missing)} route endpoints not in the synth netlist, "
                                 f"e.g. {list(missing[:3])}")
            rows.append(d.rename_axis("endpoint").reset_index())
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(a.out, index=False, compression="gzip")
    s = out.groupby("check").agg(rows=("trial", "size"), listed=("listed", "sum"), violations=("violates", "sum"),
                                 unknown=("violates", lambda x: int(x.isna().sum())),
                                 cts_missing=("cts_slack", lambda x: int(x.isna().sum())))
    print(f"{len(runs)} trials, {out.endpoint.nunique()} distinct endpoints")
    print(s.to_string())


if __name__ == "__main__":
    main()
