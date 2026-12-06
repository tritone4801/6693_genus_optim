# Predicting post-route timing from earlier stages

The P&R studies in `pnr_opt/` spent 135.8 trial-hours on 63 Innovus runs of the AES core
(`orig_fix`, `win_fix`, `rank_fix`: 5 S-box designs × P&R knobs, all at 1 GHz), and only 17
of them ended feasible (0 failing setup and hold endpoints, 0 route DRC). This directory
asks how early the routed result can be predicted, at two levels:

- **Endpoint:** will this register input fail setup or hold after routing, and by how much?
- **Trial:** can a trial that will not be feasible be stopped after CTS? A trial reaches the
  end of CTS at 59% of its wall time on average; the remaining 41% (52.1 of the 135.8 hours)
  is routing and post-route optimization.

## Data

| Source | What it gives |
|---|---|
| Trial archives (`results/<study>/<trial>/artifacts.tar.gz`) | Innovus timing reports of every stage: post-CTS slack of **all** 3,019 endpoints, final-route slack of the **1,000 worst** per check, and the time each stage finished |
| Synthesized netlists (one per design; the P&R knobs do not change synthesis) | Zero-wire timing of every endpoint from the C++ STA engine ([sta-engine](https://github.com/kevinliu0402/sta-engine), which matches PrimeTime): setup/hold slack, arrival, slew, plus the flop's VT and register group |
| Trial knobs | density, CTS skew target, useful skew, timing-driven routing, tie cells, hold target slack |

380,394 rows (63 trials × 3,019 endpoints × setup/hold). The route reports list only the
1,000 worst endpoints, so an unlisted endpoint's slack is only known to be at least the
largest listed one. When that bound is ≥ 0 the "fails after route" label is complete for
the trial; when more than 1,000 endpoints fail (hold at density 0.70) it is unknown for the
unlisted ones, and those rows are left out of the classification (2,019 setup and 22,209
hold rows).

```sh
# on the cluster: endpoint labels + run table from the trial archives
python3 extract.py <results dir> data orig_fix win_fix rank_fix
# zero-wire STA of each synthesized netlist (sta-engine)
sta -lib ... -verilog <design>.syn.v.gz -top aes -sdc aes.sdc \
    -dump_endpoints sta/<design>.ends.tsv -dump_pins sta/<design>.pins.tsv
python3 build_dataset.py --labels data/labels.tsv.gz --runs data/runs.tsv --sta sta --syn syn --out dataset.csv.gz
python3 train.py --data dataset.csv.gz --runs data/runs.tsv --out results
# graph model: also dump the timing graph (-dump_edges, -dump_clock_pins) for each design
sta ... -dump_pins sta/<design>.pins.tsv -dump_edges sta/<design>.edges.tsv -dump_clock_pins sta/<design>.clk.txt
python3 gnn.py --data dataset.csv.gz --sta sta --out gnn_results.json --layers 0 8
```

Models are scikit-learn histogram gradient boosting. Every number below is on data the
model did not train on: **held-out trials** (5-fold, grouped by trial) or a **held-out
design** (train on 4 S-box designs, test on the 5th).

## Endpoint level

Will the endpoint fail after routing? ROC-AUC / average precision (AP; the share of
failing endpoints is 3.6% for setup and 7.4% for hold).

| Predictor | Setup AUC | Setup AP | Hold AUC | Hold AP |
|---|---:|---:|---:|---:|
| Synthesis slack alone (zero-wire STA) | 0.766 | 0.069 | 0.603 | 0.108 |
| CTS slack alone | 0.947 | **0.661** | 0.988 | 0.965 |
| Model, synthesis features, held-out trials | 0.936 | 0.418 | 0.992 | 0.963 |
| Model, synthesis features, held-out design | 0.757 | 0.096 | 0.631 | 0.094 |
| Model, + CTS slack, held-out trials | **0.967** | 0.632 | **0.993** | **0.976** |
| Model, + CTS slack, held-out design | 0.872 | 0.396 | 0.772 | 0.433 |

Route slack of the listed endpoints, mean absolute error:

| Predictor | Setup MAE (ps) | Hold MAE (ps) |
|---|---:|---:|
| Synthesis slack as is | 20.7 | 57.6 |
| CTS slack as is | 13.2 | 4.0 |
| CTS slack, linear fit on the training trials | 8.1 | 4.0 |
| Model with CTS slack, held-out trials | **6.8** | **3.1** |

What this shows:

- **From synthesis alone, the route result is not predictable for a new design.** Zero-wire
  slack barely ranks the failing endpoints (AUC 0.77 setup, 0.60 hold): P&R rebuilds the
  paths (sizing, buffering, hold fixing) and the clock tree decides hold. The synthesis
  model looks good on held-out trials (hold AUC 0.99) only because it has seen other trials
  of the same design and learns which registers fail; on an unseen design it falls back to
  0.76 / 0.63.
- **After CTS, the post-CTS slack is already most of the answer.** It predicts which
  endpoints fail about as well as the model (setup AP 0.66 vs 0.63), and for hold
  (correlation 0.975 with route slack) the model adds little. The model's real gain is in
  the slack value: it cuts the setup error from 8.1 to 6.8 ps and hold from 4.0 to 3.1 ps
  against the best simple fit.

## Trial level: stop after CTS

Each policy scores a trial at the end of CTS and stops it if the score is below that of
every feasible trial among the other 62 (leave-one-trial-out, so the threshold never sees
the trial it decides on). Stopping saves the trial's post-CTS hours.

| Policy | Stopped | Infeasible stopped | Feasible stopped | Hours saved |
|---|---:|---:|---:|---:|
| CTS hold WNS (one number) | 18 | 17 of 46 | 1 | 16.2 (12.0%) |
| Worse of CTS setup/hold WNS | 18 | 17 of 46 | 1 | 16.2 (12.0%) |
| Expected route violations from the endpoint model | 14 | 13 of 46 | 1 | 13.2 (9.7%) |
| Logistic regression on knobs + CTS statistics | 45 | 42 of 46 | 3 | 35.9 (26.4%) |

- The one-number rule stops 17 of the 46 infeasible trials and saves 12% of the study
  budget (orig_fix 4.9 h, win_fix 6.4 h, rank_fix 5.0 h). It also stops one feasible trial
  (original, tie+tdr+skew50+hm5, density 0.70, CTS hold WNS −24.9 ps). That trial is the
  smallest feasible die of `orig_fix` (62,046), so the rule loses the study's best; the
  next-best trial (tie+nousk+tdr+skew50+hm5, density 0.70, 62,110) runs to the end and is
  0.1% larger. The best trials of `win_fix` and `rank_fix` run to the end.
- The logistic model saves twice as much but stops 3 feasible trials, including the best
  one of `orig_fix`, so it is not usable as is.
- The 29 infeasible trials the one-number rule misses fail in routing itself: mostly small
  hold failures (2–34 endpoints) with no hold target margin (`hm` 0), or setup failures with
  useful skew on. Their CTS timing is close to clean, so a stop-after-CTS rule cannot
  separate them from feasible trials.
- The ML endpoint model does not beat the one-number rule for stopping trials.

## Trial level: skip before P&R (placement screen)

A trial's placement depends only on its design and density; the other knobs (useful skew,
CTS skew target, tie cells, timing-driven routing, hold margin) act after placement. So each
of the 19 (design, density) pairs used by the BO studies and the random-search studies
(`orig_rand`, `win_rand`) was placed once on its Innovus floorplan by a 25-second analytical
placer ([placer](https://github.com/kevinliu0402/placer)) and timed with sta-engine. That
gives every one of the 111 trials (201.8 trial-hours, 38 feasible) a score before it starts.

A screen skips a trial if its score is below that of every feasible trial in a reference
set, and saves the trial's whole wall time:

- **leave-one-trial-out (LOO):** all other trials, as in the stop-after-CTS rule;
- **leave-one-design-out (LODO):** only trials of the other designs, i.e. a design the search
  has never run.

| Score (higher = keep) | Ref. | Skipped | Infeasible skipped | Feasible skipped | Study best skipped | Hours saved |
|---|---|---:|---:|---:|---|---:|
| Placed HPWL | LOO | 16 | 15 of 73 | 1 | none | 47.8 (23.7%) |
| Placed HPWL | LODO | 16 | 15 of 73 | 1 | none | 47.8 (23.7%) |
| Die size (synthesized area / density), no placement | LOO | 15 | 15 of 73 | 0 | none | 45.0 (22.3%) |
| Die size, no placement | LODO | 39 | 37 of 73 | 2 | `orig_fix` | 77.0 (38.2%) |
| Density | LODO | 24 | 22 of 73 | 2 | `orig_fix` | 32.0 (15.9%) |
| Placed WNS (sta-engine) | LODO | 20 | 11 of 73 | 9 | `win_rand` | 33.2 (16.4%) |
| Peak routing demand (RUDY) | LODO | 13 | 8 of 73 | 5 | none | 17.4 (8.6%) |

All 15 infeasible trials the HPWL screen skips fail setup; they are every trial at density
0.70 of `winner`, `en_cr`, `nd_cr` and `nd_nd`. The feasible trial it skips is `en_cr` at
density 0.60, not a study best. The `original` design at density 0.70, where the best
`orig_fix` die is, keeps more wire than the threshold and runs.

How well each score separates trials that fail setup from those that pass (AUC, 0.5 =
chance): placed HPWL 0.89, die size 0.78, synthesis WNS 0.75, peak routing demand 0.75,
density 0.71, placed WNS 0.39, placed TNS 0.40.

Combined with the stop-after-CTS rule on the 63 BO trials that have CTS times (135.8 h):

| Policy | Skipped before P&R | Stopped after CTS | Feasible lost | Study best lost | Hours saved |
|---|---:|---:|---:|---|---:|
| Stop after CTS only | 0 | 18 | 1 | `orig_fix` | 16.2 (12.0%) |
| HPWL screen + stop after CTS | 12 | 7 | 2 | `orig_fix` | 43.3 (31.9%) |
| Die-size screen (LOO) + stop after CTS | 11 | 7 | 1 | `orig_fix` | 40.5 (29.8%) |

(The lost `orig_fix` best is the CTS rule's; the next-best `orig_fix` trial is 0.1% larger.)

What this says:

- **Wire length predicts setup failure; placed timing does not.** Within a design, less wire
  per die means a more crowded die and longer critical paths after optimization. The
  placed WNS/TNS (ideal clocks, no sizing or buffering) ranks trials worse than chance: the
  timing Innovus reaches depends on its optimization, which the placer does not model.
- **On a design the search has already run, the placer adds little over a free rule.**
  Die size alone (LOO) skips the same kind of trials and saves 22.3% against 23.7%.
- **On a new design it is stable where the free rule is not.** With only other designs as
  reference, the die-size threshold moves and skips 39 trials, including the best `orig_fix`
  die; the HPWL screen skips the same 16 trials as in LOO and loses no study best.
- **Routing demand is not the limit here.** Peak RUDY demand is 11.7–17.6 µm of wire per µm²
  for every pair, against about 32 µm/µm² of M2–M7 track supply, and no trial failed on route
  DRC, so congestion cannot predict failures in this data.
- **Hold failures cannot be screened from placement.** They depend on CTS and the hold margin.
- **Accounting:** each skipped trial counts its recorded wall time as saved. A search that
  skipped trials would have proposed others; their outcomes are unknown, so this is not a
  full replay of the BO search.

Files: `placer_screen.py`; `results/placer_scores.tsv` (per-pair placer scores; `wns`/`tns`
in ps, `hpwl` in µm, `td_*` from the timing-driven mode), `results/trials.tsv` (the 111
trials), `results/placer_screen*.csv`, `results/placer_screen_auc.json`.

```sh
python3 placer_screen.py --trials results/trials.tsv --scores results/placer_scores.tsv \
    --runs results/runs.tsv --out results
```

## Graph neural network on the timing graph

The models above see an endpoint only through a few numbers. `gnn.py` gives the model the
netlist around it. Every pin of the synthesized netlist is a node (zero-wire arrival, slew
and slack, cell family, drive strength, VT, pin name, fanin/fanout), and every timing arc
is an edge (about 60K pins and 170K arcs per design, exported by the sta-engine with
`-dump_edges`). Eight message-passing layers aggregate fanin and fanout, separately over
cell arcs and nets. The embedding of each register D pin or output port then goes, with the
trial's knobs (and the post-CTS slack for the "+ CTS" set), into a head that predicts
both the failure and the route slack.

The same network with 0 layers (an MLP on the endpoint pin's own features) shows what the
graph adds. Splits are the same as above. Each run is 600 steps (one design graph per step),
trained in PyTorch on CPU. ROC-AUC / AP:

| Setup | GBM | MLP (no graph) | GNN (8 layers) |
|---|---:|---:|---:|
| Synthesis features, held-out design | 0.757 / 0.096 | 0.731–0.739 / 0.064–0.069 | **0.863–0.878 / 0.158–0.212** |
| + CTS slack, held-out design | 0.872 / 0.396 | 0.884–0.903 / 0.457–0.510 | **0.936–0.941 / 0.603–0.620** |
| + CTS slack, held-out trials | 0.967 / 0.632 | 0.971 / 0.710 | **0.975 / 0.721** |
| Synthesis features, held-out trials | 0.936 / **0.418** | 0.925 / 0.263 | **0.940** / 0.294 |

| Hold | GBM | MLP (no graph) | GNN (8 layers) |
|---|---:|---:|---:|
| Synthesis features, held-out design | 0.631 / 0.094 | 0.647 / 0.092 | 0.660 / 0.095 |
| + CTS slack, held-out design | 0.772 / 0.433 | **0.974 / 0.894** | 0.956 / 0.786 |
| + CTS slack, held-out trials | **0.993 / 0.976** | 0.990 / 0.975 | 0.990 / 0.976 |
| Synthesis features, held-out trials | **0.992 / 0.963** | 0.877 / 0.465 | 0.930 / 0.710 |

Ranges are over 3 training seeds (setup, held-out design); the other rows are one seed.
Route-slack MAE on the listed endpoints, held-out trials, + CTS: setup 6.56 ps (GBM 6.75),
hold 3.37 ps (GBM 3.11).

What this shows:

- **For setup, the graph is what generalizes to a design the model has not seen.** From
  synthesis alone, held-out-design AUC rises from 0.76 (GBM) and 0.74 (no graph) to
  0.86–0.88 in all 3 seeds. With the CTS slack, AP rises from 0.40 to 0.60–0.62. Setup
  failures after routing depend on the logic cone in front of the register, which the
  endpoint's own numbers do not describe and the message passing does.
- **With the CTS slack, the GNN beats the CTS slack alone on setup** (held-out trials AP
  0.721 vs 0.661). The GBM did not (0.632).
- **For hold, the graph does not help.** Hold after routing is decided by the clock tree and
  hold fixing, which the synthesized netlist does not have: from synthesis, every model
  stays near 0.65 AUC on a new design. With the CTS slack, the post-CTS slack alone
  (0.988 / 0.965) is still better than every model, GBM included.
- On held-out trials from synthesis features, the GBM still has the best AP: it learns which
  register groups fail in the trials of a design it has seen, which the GNN does not encode.

## Limits

- 63 trials of one design family on one flow and corner; 5 designs for the held-out-design
  test. The 5 designs are AES cores that differ in the S-box logic, so "held-out design"
  means a new S-box implementation, not a new design. More designs would be needed to
  claim generalization.
- Route labels exist only for the 1,000 worst endpoints per check; the regression is scored
  on those.
- The synthesis features are zero-wire. Placement-stage features (wire length, congestion)
  were not kept in the archives (the placement report has only the 50 worst paths); the
  placement screen re-places each (design, density) with a different placer, so its scores
  describe that placer's result, not Innovus's.
- The placement screen rests on 5 designs, 4 of them close S-box variants, and on 19
  (design, density) pairs; the skipped trials come from 5 of them.

`results/` holds the run table, the endpoint scores, the early-stop table, the GNN scores
(`gnn_results.json`, every split, layer count and seed) and the placement-screen tables
from the runs above.
