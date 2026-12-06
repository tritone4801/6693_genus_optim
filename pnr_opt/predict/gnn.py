#!/usr/bin/env python3
"""Graph neural network on the synthesized timing graph, for post-route endpoint timing.

The gradient-boosting models in train.py see each endpoint through a few numbers
(its zero-wire slack, arrival, slew, flop cell, register group). This model sees
the netlist around it: every pin of the synthesized netlist is a node, every
timing arc (cell arc or net connection) is an edge, and a message-passing
network along fanin and fanout builds an embedding for each register D pin and
output port. The embedding, the trial's P&R knobs and (for the "cts" feature
set) the endpoint's post-CTS slack go into a small head that predicts

  - whether the endpoint fails after routing (scored by ROC-AUC / AP), and
  - its route slack, on the endpoints the route report lists (MAE in ps).

It is scored on the same splits as train.py: held-out trials (GroupKFold by
trial, 5 folds) and a held-out design (train on 4 S-box designs, test on the
5th). "layers 0" is the same model with no message passing: an MLP on the
endpoint pin's own features, to show what the graph itself adds.

Graph inputs per design, from the sta-engine run on the synthesized netlist:
  <design>.pins.tsv   zero-wire arrival, slew and slack of every pin
  <design>.edges.tsv  timing arcs (from, to, cell/net, library cell)
  <design>.clk.txt    pins of the ideal clock network

usage: gnn.py --data dataset.csv.gz --sta <dir> --out results.json [--layers 0 8] [--sets synth cts]
"""
import argparse
import json
import re
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import average_precision_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import GroupKFold

RUN = ["density", "skew_target_ps", "useful_skew", "tdr", "tie", "hold_margin_ps"]
STA_COLS = ["arrival_max_rise", "arrival_max_fall", "arrival_min_rise", "arrival_min_fall", "slew_max_rise",
            "slew_max_fall", "slew_min_rise", "slew_min_fall", "slack_max", "slack_min"]
SLACK_SCALE = 20.0  # ps; regression target is route_slack / SLACK_SCALE


def norm(name):
    return name.replace("/", "_")


def cell_parts(cell):
    """BUFx2_ASAP7_75t_R -> (BUF, 2.0, R); '-' (ports) -> (PORT, 0, NONE)."""
    if cell in ("-", "PORT", None) or not isinstance(cell, str):
        return "PORT", 0.0, "NONE"
    base = re.sub(r"_ASAP7.*", "", cell)
    vt = re.sub(r".*_ASAP7_75t_", "", cell) if "_ASAP7_75t_" in cell else "NONE"
    m = re.search(r"x(\d+)(?:p(\d+))?(?:_|$)", base)
    drive = float(m.group(1) + ("." + m.group(2) if m.group(2) else "")) if m else 1.0
    fam = re.sub(r"x\d+(p\d+)?$", "", base)
    return fam, drive, vt


class Vocab:
    def __init__(self):
        self.ix = {"<unk>": 0}

    def __call__(self, s):
        if s not in self.ix:
            self.ix[s] = len(self.ix)
        return self.ix[s]


def load_graph(design, sta_dir, vocab_cell, vocab_pin, vocab_vt):
    pins = pd.read_csv(f"{sta_dir}/{design}.pins.tsv", sep="\t", na_values=["NC", "nan", "NaN", "inf", "-inf"])
    names = pins.pin.tolist()
    idx = {n: i for i, n in enumerate(names)}
    n = len(names)
    edges = pd.read_csv(f"{sta_dir}/{design}.edges.tsv", sep="\t")
    src = edges["from"].map(idx).values
    dst = edges["to"].map(idx).values
    kind = (edges.kind == "cell").values.astype(np.int64)  # 1 cell arc, 0 net

    # library cell of every instance pin (cell arcs name the cell of their 'to' pin's instance)
    inst_cell = {}
    for t, c in zip(edges["to"][edges.kind == "cell"], edges.cell[edges.kind == "cell"]):
        inst_cell[t.rsplit("/", 1)[0]] = c
    clock = set(open(f"{sta_dir}/{design}.clk.txt").read().split())

    num = pins[STA_COLS].values.astype(np.float64)
    nan = np.isnan(num)
    num = np.where(nan, 0.0, num)
    fam, drv, vt, pin = [], [], [], []
    for nm in names:
        if "/" in nm:
            inst, p = nm.rsplit("/", 1)
            c = inst_cell.get(inst)
            if c is None:  # an instance with no arc into an output (e.g. a tie or a sink-only cell)
                c = "-"
        else:
            p, c = "PORT", "-"
        f, d, v = cell_parts(c)
        fam.append(vocab_cell(f))
        drv.append(d)
        vt.append(vocab_vt(v))
        pin.append(vocab_pin(re.sub(r"\d+$", "", p) if p != "PORT" else p))
    indeg = np.bincount(dst, minlength=n)
    outdeg = np.bincount(src, minlength=n)
    net_out = np.bincount(src[kind == 0], minlength=n)  # fanout of a driver pin
    extra = np.stack([np.array(drv), np.log1p(indeg), np.log1p(outdeg), np.log1p(net_out),
                      np.array([nm in clock for nm in names], dtype=float),
                      np.array(["/" not in nm for nm in names], dtype=float)], 1)
    x = np.concatenate([num, nan.astype(float), extra], 1)
    return {
        "design": design, "names": names, "key": {norm(nm): i for i, nm in enumerate(names)},
        "x": x, "fam": np.array(fam), "vt": np.array(vt), "pin": np.array(pin),
        "src": src, "dst": dst, "kind": kind, "n": n,
    }


def rel(dst, src, n, dev):
    """Mean aggregation j -> i over edges (src j, dst i): index arrays and 1/in-degree."""
    deg = np.bincount(dst, minlength=n).astype(np.float32)
    inv = np.where(deg > 0, 1.0 / np.maximum(deg, 1), 0.0).astype(np.float32)
    return (torch.tensor(dst, dtype=torch.long, device=dev), torch.tensor(src, dtype=torch.long, device=dev),
            torch.tensor(inv, device=dev).unsqueeze(1))


def aggregate(h, r):
    dst, src, inv = r
    return torch.zeros_like(h).index_add_(0, dst, h[src]) * inv


class GNN(nn.Module):
    def __init__(self, n_in, n_cell, n_vt, n_pin, n_run, n_ep, hid=64, layers=8):
        super().__init__()
        self.cell = nn.Embedding(n_cell, 16)
        self.vt = nn.Embedding(n_vt, 4)
        self.pin = nn.Embedding(n_pin, 8)
        self.inp = nn.Sequential(nn.Linear(n_in + 28, hid), nn.ReLU(), nn.Linear(hid, hid))
        # 4 relations: fanin over cell arcs, fanin over nets, fanout over cell arcs, fanout over nets
        self.layers = nn.ModuleList([nn.Linear(5 * hid, hid) for _ in range(layers)])
        self.norms = nn.ModuleList([nn.LayerNorm(hid) for _ in range(layers)])
        self.head = nn.Sequential(nn.Linear(hid + n_run + n_ep, 128), nn.ReLU(), nn.Linear(128, 64), nn.ReLU(),
                                  nn.Linear(64, 2))

    def embed(self, g):
        h = self.inp(torch.cat([g["x"], self.cell(g["fam"]), self.vt(g["vt"]), self.pin(g["pin"])], 1))
        for lin, ln in zip(self.layers, self.norms):
            m = [aggregate(h, r) for r in g["A"]]
            h = ln(h + F.relu(lin(torch.cat([h] + m, 1))))
        return h

    def forward(self, emb, run, ep):
        return self.head(torch.cat([emb, run, ep], 1))


def to_dev(g, mu, sd, dev):
    t = {
        "x": torch.tensor((g["x"] - mu) / sd, dtype=torch.float32, device=dev),
        "fam": torch.tensor(g["fam"], device=dev), "vt": torch.tensor(g["vt"], device=dev),
        "pin": torch.tensor(g["pin"], device=dev),
    }
    s, d, k, n = g["src"], g["dst"], g["kind"], g["n"]
    t["A"] = [rel(d[k == 1], s[k == 1], n, dev), rel(d[k == 0], s[k == 0], n, dev),
              rel(s[k == 1], d[k == 1], n, dev), rel(s[k == 0], d[k == 0], n, dev)]
    return t


def run_fold(rows, tr, te, graphs, featset, layers, seed, steps, dev):
    torch.manual_seed(seed)
    np.random.seed(seed)
    designs = sorted(graphs)
    run = rows[RUN].values.astype(np.float32)
    rmu, rsd = run[tr].mean(0), run[tr].std(0) + 1e-6
    run = (run - rmu) / rsd
    if featset == "cts":
        c = rows.cts_slack.values.astype(np.float32)
        cm = np.isnan(c)
        c = np.where(cm, 0, c) / SLACK_SCALE
        ep = np.stack([c, cm.astype(np.float32)], 1)
    else:
        ep = np.zeros((len(rows), 0), np.float32)
    y_cls = rows.violates.values.astype(np.float32)
    y_reg = (rows.route_slack.values / SLACK_SCALE).astype(np.float32)
    d_ix = np.array([designs.index(d) for d in rows.design])
    node = rows.node.values

    g0 = graphs[designs[0]]
    model = GNN(g0["x"].shape[1], N_CELL, N_VT, N_PIN, len(RUN), ep.shape[1], layers=layers).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=steps)
    T = lambda a: torch.tensor(a, device=dev)
    run_t, ep_t, yc_t, yr_t = T(run), T(ep), T(y_cls), T(y_reg)
    train_designs = sorted(set(d_ix[tr]))

    def predict(idx):
        model.eval()
        out = np.zeros((len(idx), 2), np.float32)
        with torch.no_grad():
            embs = {k: model.embed(graphs[designs[k]]["t"]) for k in set(d_ix[idx])}
            for k, e in embs.items():
                sel = np.where(d_ix[idx] == k)[0]
                for s in range(0, len(sel), 65536):
                    b = idx[sel[s:s + 65536]]
                    out[sel[s:s + 65536]] = model(e[T(node[b])], run_t[b], ep_t[b]).cpu().numpy()
        model.train()
        return out

    bs = 32768
    pools = {k: tr[d_ix[tr] == k] for k in train_designs}
    for step in range(steps):
        # one design's graph per step (one pass over its pins), with up to bs of its training rows
        k = train_designs[step % len(train_designs)]
        pool = pools[k]
        b = pool if len(pool) <= bs else np.random.choice(pool, size=bs, replace=False)
        e = model.embed(graphs[designs[k]]["t"])
        out = model(e[T(node[b])], run_t[b], ep_t[b])
        yc, yr = yc_t[b], yr_t[b]
        mc, mr = ~torch.isnan(yc), ~torch.isnan(yr)
        loss = F.binary_cross_entropy_with_logits(out[mc, 0], yc[mc])
        if mr.any():
            loss = loss + F.smooth_l1_loss(out[mr, 1], yr[mr])
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
    return predict(te)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--sta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--layers", type=int, nargs="+", default=[0, 8])
    ap.add_argument("--sets", nargs="+", default=["synth", "cts"])
    ap.add_argument("--splits", nargs="+", default=["trials", "design"])
    ap.add_argument("--checks", nargs="+", default=["setup", "hold"])
    ap.add_argument("--steps", type=int, default=400)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args()
    dev = torch.device(a.device)
    if a.threads:
        torch.set_num_threads(a.threads)

    data = pd.read_csv(a.data)
    vc, vp, vv = Vocab(), Vocab(), Vocab()
    graphs = {d: load_graph(d, a.sta, vc, vp, vv) for d in sorted(data.design.unique())}
    global N_CELL, N_PIN, N_VT
    N_CELL, N_PIN, N_VT = len(vc.ix), len(vp.ix), len(vv.ix)
    allx = np.concatenate([g["x"] for g in graphs.values()])  # label-free per-column scaling
    mu, sd = allx.mean(0), allx.std(0) + 1e-6
    for g in graphs.values():
        g["t"] = to_dev(g, mu, sd, dev)
        print(f"graph {g['design']}: {g['n']} pins, {len(g['src'])} edges", flush=True)

    results = {}
    try:
        results = json.load(open(a.out))
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    for check in a.checks:
        d = data[data.check == check].reset_index(drop=True)
        d["node"] = [graphs[ds]["key"].get(ep, -1) for ds, ep in zip(d.design, d.endpoint)]
        miss = int((d.node < 0).sum())
        if miss:
            raise SystemExit(f"{miss} {check} endpoints not found in the timing graph, e.g. "
                             f"{d.endpoint[d.node < 0].head(3).tolist()}")
        cls = d.violates.notna().values
        lst = (d.listed == 1).values
        folds = {
            "trials": list(GroupKFold(n_splits=5).split(d, groups=d.trial)),
            "design": [(np.where(d.design != g)[0], np.where(d.design == g)[0]) for g in sorted(d.design.unique())],
        }
        for featset in a.sets:
            for L in a.layers:
                for split in a.splits:
                    key = f"{check} | {featset} | layers {L} | held-out {split}"
                    t0 = time.time()
                    pred = np.full((len(d), 2), np.nan, np.float32)
                    for i, (tr, te) in enumerate(folds[split]):
                        pred[te] = run_fold(d, tr, te, graphs, featset, L, a.seed + i, a.steps, dev)
                    y = d.violates.values[cls].astype(int)
                    p = pred[cls, 0]
                    r = {"roc_auc": round(roc_auc_score(y, p), 4), "avg_precision": round(average_precision_score(y, p), 4),
                         "rows": int(cls.sum()), "positives": int(y.sum()),
                         "route_slack_mae_ps": round(mean_absolute_error(d.route_slack.values[lst],
                                                                         pred[lst, 1] * SLACK_SCALE), 2),
                         "seconds": round(time.time() - t0)}
                    results[key] = r
                    print(key, r, flush=True)
                    json.dump(results, open(a.out, "w"), indent=2)


if __name__ == "__main__":
    main()
