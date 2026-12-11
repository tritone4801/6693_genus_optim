# AES place-and-route, signoff and power (course flow)

Physical implementation of the secworks AES top through the EECS E6693 course flow
(cu-adam, Genus + Innovus 21.16, ASAP7, 1 GHz), for the original RTL and the area-optimized
winner (trial_0016 S-boxes). Both trees carry the AES-1 fix (`make_rtl.py`, see `dv/README.md`).

| Part | File | What it does |
|---|---|---|
| RTL trees | `make_rtl.py` | original, winner and three runner-up S-box pairs; each S-box checked exhaustively (256 inputs) |
| Designs around the core | `rtl_ext/` | `aes_axi4l.v` (AXI4-Lite wrapper), `aes_lp_top.v` (power sequencer + switchable core, UPF in `dv/upf/`), `aes128_pipe.v` (unrolled AES-128), `aes_axi4l_dbg.v` + `aes_dbg_mon.v` (debug monitor: counters, trace, APB and AXI-Stream ports), `aes_axi4l_jtag.v` (+ JTAG TAP/access port `aes_jtag_dap.v` on its own clock, APB arbiter `aes_apb_arb.v`, cross-trigger `aes_cti.v`), `aes_dma_sys.v` (2x2 AXI4-Lite crossbar `aes_axil_xbar.v` + block DMA `aes_dma.v` with an AXI4 memory master); verification of all of them in `dv/README.md` |
| Extension tops outside the course flow | `mclk/` | Genus synthesis with the top's own SDC (multi-clock for the JTAG top), Conformal LEC, standalone Tempus STA |
| One trial | `run_trial.py` | synth → place → CTS → route with P&R knobs, harvests metrics (and netlist/SDF/SPEF with `export`) |
| Batch search | `batch/scheduler.py`, `batch/policy.py` | parallel trials over cluster hosts in tmux; Bayesian optimization, random search or a fixed grid |
| Scaling model | `batch/replay.py` | discrete-event replay of a study for a different worker count |
| Summary | `collect.py` | `results/<trial>/metrics.txt` → `results/summary.csv` |
| Signoff | `signoff/` | QRC signoff timing, signoff ECO, standalone Tempus STA, SAIF power |
| DFT | `dft/` | Modus ATPG (stuck-at + transition) on scan-inserted netlists, cost/coverage table |
| Timing prediction | `predict/` | which endpoints and trials will fail after routing, from synthesis and CTS-stage data; stop-after-CTS policy (see `predict/README.md`) |
| Glitch-aware power | `power/` | synthesis + zero-delay/SDF gate-level SAIF + Genus power per design; rankings and Pareto front |

Designs: the five core trees (`original`, `winner`, `en_cr`, `nd_nd`, `nd_cr`), `<core>_axi`
(the core inside the AXI4-Lite wrapper, top `aes_axi4l`), `<core>_pipe` (the unrolled
pipeline built from that tree's forward S-box, top `aes128_pipe`) and `<core>_jtag` (the
two-clock JTAG debug top `aes_axi4l_jtag`, with its own SDC; see the extension section).

## P&R knobs

The course scripts set CTS skew, useful skew and routing mode after the `<step>_pre` plug
hooks, so `run_trial.py` patches the exact course lines and prints an `AES_KNOB` readback
of the value the tool used.

Innovus plugs are written as `<top>.<step>.tcl`, the name the course flow sources. Before
the JTAG top they were always written as `aes.<step>.tcl`, so for the `_axi` and `_pipe` tops
the plug-based knobs were skipped without an error: `tie` (tie cells) and the netlist/SDF
writes of `export` did not run there; their tie-offs are wired to the supply as in the course
default. The patched course lines (`skewN`, `nousk`, `tdr`, `hmN`) did apply. The `_axi` and
`_pipe` results below are from those runs.

| Knob | Meaning | Course default |
|---|---|---|
| `tie` | TIEHI/TIELO cells after placement | tie-offs wired straight to the supply |
| `skewN` | CTS target skew N ps | 100 ps |
| `nousk` | useful skew off (CTS and post-route) | on |
| `tdr` | timing- and SI-driven routing | off |
| `hmN` | hold target slack N ps for hold fixing | 0 |
| `cg` | Genus clock-gating insertion with the library ICG cells | off |
| `padN` | N sites of right-side placement padding on pin-dense AOI/OAI 221/222/322 cells | none |
| `export` | keep the routed DB; write netlist, min/typ/max SDF, SPEF per RC corner | — |
| `syncrst` | rewrite the asynchronous resets of the RTL as synchronous (scan-ready baseline) | asynchronous |
| `scanN` | muxed-scan insertion in Genus with N chains, Modus ATPG inputs written (needs `syncrst`); in P&R the scan DEF is loaded so `place_global_reorder_scan` is active (in these runs Innovus reordered nothing) | no scan |
| `noreorder` | `place_global_reorder_scan` off | on |

## Search

Each study is a batch of real Innovus runs (all at 1 ns). A trial is **feasible** only with
0 failing setup and hold endpoints and 0 route DRC: the metrics round WNS to 1 ps, which had
hidden sub-ps hold violations in an earlier study. The optimizer maximizes expected area
improvement × P(feasible), with a Gaussian-process model of min(setup, hold) slack.

| Study | Design(s) | Trials | Feasible | Best feasible |
|---|---|---|---|---|
| `orig_fix` | original | 24 (BO) | 6 | tie+tdr+skew50+hm5, density 0.70 (die 62,046); tie+nousk+tdr+skew50+hm5 d0.70 is 0.1% larger |
| `win_fix` | winner | 24 (BO) | 2 | tie+nousk+tdr+skew50+hm5 d0.50; +hm10 d0.60 |
| `rank_fix` | 5 S-box variants × density 0.5/0.6/0.7, tie+tdr+skew30+hm5 | 15 (grid) | 9 | every variant feasible at 0.60; all fail at 0.70 (−62 to −187 ps) |

The winner is harder to close than the original: 2 of 24 trials feasible vs 6 of 24, and
its best route slack is +1 ps vs +5 ps.

### Bayesian optimization vs random search

Baseline: uniform random search over the same 480-point knob space, same budget (24 runs per
design), same feasibility rule (`scheduler.py --random --seed 1`, studies `orig_rand`,
`win_rand`; `batch/compare_search.py`). Three settings that both searches happened to run
gave identical area and slack, so the earlier BO studies reproduce with the current flow.

| Design | Search | Feasible | Best feasible die area (µm²) | Found at trial |
|---|---|---:|---:|---:|
| original | BO | 6 | **62,047** (tie+tdr+skew50+hm5, d0.70) | 21 (within 1% at 15) |
| original | random | 13 | 70,366 (tdr+skew50+hm5, d0.60), +13.4% | 9 |
| winner | BO | 2 | **75,960** (tie+nousk+tdr+skew50+hm10, d0.60) | 9 |
| winner | random | 8 | 87,483 (tie+nousk+tdr+skew100+hm10, d0.50), +15.2% | 15 |

![best feasible die area vs trials launched](docs/bo_vs_random.png)

- BO found a 13% (original) and 15% (winner) smaller feasible die with the same budget;
  random search never came within 1% of either.
- Random search has more feasible trials because most of its draws are at low density, which
  closes easily but gives a large die. BO spends its trials at the timing edge (density
  0.60-0.70), where most runs fail and the small feasible dies are.
- One random seed per design: this shows BO was better on these two studies, not by how
  much on average.

### Area and power together, under a fixed compute budget

The studies above minimize die area only. This one searches for the best trade-off between
die area and power, and asks whether two budget rules from `predict/` let the search do
better with the same trial-hours.

- **Search space:** 2,400 points, the 5 S-box designs × the 480 P&R settings above. The
  design is a knob because power differs most between S-boxes (glitches, see Power below).
- **Power:** TT power of the routed design with the switching activity of a gate-level run
  of the *synthesized* netlist (`power/run_glitch.sh`, delays from the synthesis SDF, so
  glitches count). After route, a separate Innovus session reads the routed DB and that SAIF
  (`run_trial.py --act_saif`, about 1 min). Check on a routed winner DB: 10.46 mW, against
  10.44 mW with the activity of a gate-level run of the routed netlist itself (0.2%).
- **Optimizer:** ParEGO (`policy.propose_mo`): each proposal draws a weight, scalarizes the
  normalized area and power (augmented Tchebycheff) and maximizes expected improvement ×
  P(feasible), with the same feasibility model as the area-only BO.
- **Budget:** 60 trial-hours per arm (`scheduler.py --budget_h`), the same 5 cluster hosts
  with one slot each, the same seed, run at the same time.
- **Rules arm** (`mo_rules`), both thresholds from the 111 earlier trials and tightened by
  the study's own feasible trials:
  - placement screen: skip a point if its placed HPWL (25-s analytical placer, one run per
    design and density) is below every feasible trial's, 174,783 µm (costs 30 s);
  - stop after CTS if the CTS hold WNS is below every feasible trial's, −25 ps
    (`run_trial.py --cts_gate`; the route continues from the CTS database otherwise).

Results at 60 trial-hours (`batch/compare_mo.py`; hypervolume of the feasible
(die area, power) points against the reference 150,000 µm², 14 mW):

| Arm | Trials run | Skipped | Stopped after CTS | Feasible | Hypervolume | Smallest die | Lowest power |
|---|---:|---:|---:|---:|---:|---:|---:|
| `mo_plain` | 30 | 0 | 0 | 12 | 494.6 | 62,258 µm² | 7.750 mW |
| `mo_rules` | 34 | 8 | 5 | 14 | **523.8 (+5.9%)** | 62,258 µm² | 7.750 mW |

Pareto fronts (all on the original S-box):

| `mo_plain` | `mo_rules` |
|---|---|
| 62,258 µm², 8.88 mW (tie+nousk+tdr+skew20+hm5, d0.70) | 62,258 µm², 8.88 mW (same trial) |
| 88,282 µm², 8.52 mW (tdr+skew50+hm10, d0.50) | **70,588 µm², 7.98 mW** (nousk+skew100+hm5, d0.60) |
| 108,639 µm², 8.07 mW (tdr+skew100+hm10, d0.40) | |
| 135,892 µm², 7.75 mW (skew100, d0.30) | 135,892 µm², 7.75 mW (same trial) |

![hypervolume vs trial-hours, and the fronts](docs/mo_compare.png)

- **Same extremes, better middle.** Both arms find the same smallest die (62,258 µm², 0.3%
  above the area-only BO's 62,046) and the same lowest power. The rules arm also finds a
  point at 70,588 µm² and 7.98 mW, which dominates the plain arm's two middle points: 20%
  smaller and 6% lower power than its 88,282 µm² point. That one point is the whole
  hypervolume difference.
- **Where the hours went.** The plain arm spent 34 of its trial-hours on 15 runs at density
  0.70; one was feasible. The rules arm skipped 8 points without running them (all at
  density 0.70 on the four new S-boxes) and stopped 5 after CTS, and used the time for 4
  more full trials.
- **No wrong cut seen.** The plain arm ran 4 of the 13 points the rules arm cut; all 4
  failed (margins −41 to −158 ps). The other 9 were not run by either arm, so their
  outcome is unknown. Applied to the plain arm after the fact, the CTS rule would have
  stopped 7 of its trials, none feasible.
- **The original S-box wins on power.** Every point on both fronts uses it. At the course
  defaults (skew100, density 0.30) the original draws 7.75 mW and the four composite-field
  S-boxes 9.46-9.85 mW (+22-27%), as the glitch analysis predicted; every original trial
  was 7.73-9.21 mW.
- **Evidence is one seed per arm.** The arms launch the same first 13 trials and then
  diverge; the gain is one extra Pareto point. Showing that the rules help on average
  would need several seeds per arm (about 120 trial-hours each).

Per-trial data: `docs/mo_trials.csv`; curves: `docs/mo_compare.csv`, `docs/mo_compare.json`.

```sh
python3 batch/scheduler.py --study mo_plain --mo --budget_h 60 --hosts H1:1,... \
    --act_saif_root ~/ee6693/aes_pnr_code/results/pwr_saif
python3 batch/scheduler.py --study mo_rules --mo --budget_h 60 --hosts H1:1,... \
    --act_saif_root ~/ee6693/aes_pnr_code/results/pwr_saif \
    --screen predict/results/placer_scores.tsv --hpwl_min 174783 --cts_gate -25
python3 batch/compare_mo.py mo_plain mo_rules --budget_h 60 --out docs/mo_compare
```

## Signoff timing

The route step times with default extraction. The course `signoff_qrc` step re-times with
QRC signoff extraction, SI (signoff delay calculation), a 100 ps input transition on every
port and a 0.1 pF default net load. Routes that were clean at the route step failed there
by a few ps:

| Design (recipe) | Route step setup / hold | Signoff setup / hold (failing paths) |
|---|---|---|
| original (tie+tdr+skew30+hm5, d0.60) | +5 / +5 ps | −3 ps (13) / −8 ps (62) |
| winner (same recipe) | +1 / +3 ps | −4 ps (3) / −12 ps (65) |

Most hold failures are in2reg. CTS runs `update_io_latency`, which sets the clock source
latency of the input ports to minus the clock-tree insertion delay (−126 to −224 ps here,
per corner and design). The 100 ps input transition also applies to the `clk` port and adds
about 30 ps of clock latency at signoff, which the frozen IO latency does not follow.

### Tempus correlation

`signoff/tempus_sta.tcl` times the signoff netlist and SPEF in standalone Tempus. A naive
setup (course SDC, default settings) reported −25 ps setup and −200 ps hold. Matching
Innovus needed two things:

1. One constraint mode per view from Innovus `write_sdc -view`, which carries the
   per-corner IO latency the course SDC lacks.
2. The same SI and delay-calculation settings as `signoff_qrc` (`signoff/signoff_settings.tcl`).

After that, the worst slacks of the two tools agree within 3.6 ps on every run below.

### Signoff ECO

`signoff/innovus_eco.tcl` loads the routed DB, applies exactly the `signoff_qrc` conditions,
and runs post-route setup → hold → setup optimization, ECO route, fillers and DRC. Running
the ECO under the route-step conditions instead does not reproduce the failures it must fix.

| Design (route recipe) | Innovus signoff setup / hold | Tempus setup / hold | DRC | Cell area |
|---|---|---|---|---|
| original (tie+tdr+skew30+hm5, d0.60) | +6 / +3 ps, 0 failing | +7.2 / +4.1 ps, 0 violators | 0 | 43,929 |
| winner (same recipe), best of 4 passes | +6 / −4 ps (7 failing) | hold −3.4 ps (3 violators) | 0 | — |
| **winner (tie+nousk+tdr+skew50+hm10, d0.60)** | +6 / −0.29 ps (1 failing) | **+9.6 / +0.41 ps, 0 violators** | 0 | 46,105 |

- **Winner with useful skew:** setup and hold traded against each other on useful-skew
  endpoints (`result_reg`), where the capture clock arrives ~57 ps after launch. More ECO
  passes and a targeted hold-cell ECO did not close it.
- **Rerun recipe:** the best `win_fix` recipe has useful skew off and a 10 ps hold margin, so
  those skewed branches are never built. It closes in one ECO pass apart from one Innovus
  hold path at −0.29 ps (`core_keymem_key_mem_reg[5][33]`, FF corner). That path passes in
  Tempus and in gate-level simulation with SDF at the FF corner.
- **Targeted hold-cell ECO** (`signoff/innovus_hold_eco.tcl`, hold buffers at the D pins of
  failing endpoints with setup slack to spare): on that last path it made timing worse.
  After ECO routing of 9 cells, 200 other endpoints dropped below the margin. 4 rounds
  ended at 146 cells and −38 ps setup on 643 paths, so it was discarded.

`check_connectivity` reports ~220 open special-wire (power-grid) segments before and after
the ECO on both designs. They come from the course flow's power grid and were not changed here.

## Power

Innovus power analysis on the signoff DB at TT (0.70 V, 25 C), with activity from a 200-op
random gate-level run (`dv/run.sh saif`, 100% of nets annotated):

| TT power (mW) | Original | Winner | Δ |
|---|---|---|---|
| Default activity (0.2) | 11.24 | 14.22 | +26.5% |
| SAIF, zero-delay sim (functional toggles) | 8.37 | 9.33 | +11.5% |
| **SAIF, SDF sim (functional + glitches)** | **8.69** | **10.26** | **+18.0%** |
| Glitch power (SDF − zero, combinational) | 0.31 | 0.90 | ×2.9 |
| Clock network | 4.14 | 4.80 | +16% |
| Leakage | 0.068 | 0.121 | +78% |

The default 0.2 activity overstates power by 29–39%: AES state registers do not toggle
at 20% per cycle.

## Result

| Stage | Original | Winner | Winner vs original |
|---|---|---|---|
| Synthesis area (Genus, 1 ns) | 2202.47 | 2084.05 | **−5.4%** |
| Feasible P&R trials | 6 / 24 | 2 / 24 | harder to close |
| Signoff cell area (after ECO) | 43,929 | 46,105 | **+5.0%** |
| TT power, SAIF + SDF | 8.69 mW | 10.26 mW | **+18.0%** |

The winner's synthesis area gain does not survive physical implementation at 1 GHz. Its
deeper composite-field S-box logic needs more timing-closure cells, a larger clock network,
and glitches about 3× as much. An S-box search that optimizes synthesis area alone picks a
design that is worse after signoff; the objective needs post-route area, timing margin and
activity-based power.

## Glitch-aware S-box selection

The result above says the search objective needs activity-based power, but a post-route
SAIF+SDF evaluation costs over an hour per design: P&R, signoff ECO, four gate-level corners and
Innovus power. `power/run_glitch.sh` gets the same signal at synthesis in 6-30 minutes per design on
the shared hosts (synthesis is most of it):

1. Course-flow synthesis with the design's Genus efforts (`run_trial.py --stop syn`).
2. The same gate-level workload as the signoff SAIF runs (`dv/run.sh saif`: 200 random ops for the
   core, 1000 back-to-back blocks for the pipeline), once with zero delay and once with the
   synthesis SDF. All 20 runs pass the scoreboard.
3. Genus power at TT (`power/syn_power.tcl`) with default activity, the zero-delay SAIF and the
   SDF SAIF. 100% of flops and ports are annotated. Glitch power = SDF − zero-delay on the
   combinational logic.

`power/collect_glitch.py` ranks the variants and computes the Pareto front on (area, SDF power).
Synthesis has an ideal clock, so these totals have no clock tree. They are for ranking, not for
comparison with signoff totals.

| Top | S-box | Syn area | P default (mW) | P zero-delay SAIF | P SDF SAIF | Glitch (mW) | Glitch share |
|---|---|---|---|---|---|---|---|
| core | original | 2202.5 | 7.01 | 3.89 | **4.10** | 0.187 | 4.6% |
| core | winner | 2084.1 | 7.69 | 4.01 | 4.59 | 0.551 | 12.0% |
| core | en_cr | 2084.5 | 7.82 | 4.03 | 4.63 | 0.575 | 12.4% |
| core | nd_nd | 2075.6 | 7.67 | 4.02 | 4.62 | 0.573 | 12.4% |
| core | nd_cr | 2078.2 | 7.86 | 4.06 | 4.71 | 0.627 | 13.3% |
| pipeline | original | 8388.3 | 13.32 | 11.23 | **15.59** | 3.90 | 25.0% |
| pipeline | winner | 5271.2 | 33.70 | 17.43 | 58.78 | 39.74 | 67.6% |
| pipeline | en_cr | 5275.0 | 33.75 | 17.45 | 58.87 | 39.81 | 67.6% |
| pipeline | nd_nd | 4957.0 | 28.33 | 15.16 | 38.09 | 21.88 | 57.4% |
| pipeline | nd_cr | 4957.0 | 28.31 | 15.14 | 37.97 | 21.77 | 57.3% |

The pipeline uses only the forward S-box, so winner/en_cr and nd_nd/nd_cr are the same pipeline
(they differ only by synthesis noise).

**The synthesis estimate reproduces the post-route signoff ratios** (signoff numbers from the
sections above and below):

| Winner vs original | Synthesis estimate | Post-route signoff |
|---|---|---|
| Core, SDF-SAIF power | +12% | +18% |
| Core, glitch power | ×2.9 (0.551 / 0.187) | ×2.9 (0.90 / 0.31) |
| Pipeline, SDF-SAIF power | ×3.8 | ×3.4 |
| Pipeline, glitch power | ×10.2 | ×11 |

What a glitch-aware objective changes:

- **Pipeline: the area winner is dominated.** The nist-low-depth forward S-box (nd_*) is smaller
  than the trial_0016 S-box (4,957 vs 5,271) and has 35% less SDF power (38.0 vs 58.8 mW). On
  (area, glitch-aware power) the Pareto front is {nd_cr, original}. The area-only search's pick
  is never the right choice.
- **Core: the winner stays on the front.** The front is {nd_nd, winner, original}. en_cr is
  dominated by winner and nd_nd, and nd_cr by nd_nd. The power spread between composite-field
  variants is small (4.59-4.71 mW). All of them sit 12-15% above the original.
- **Default activity is not a usable proxy.** It ranks nd_nd ahead of winner on the core, the
  opposite of the SDF SAIF, and on the pipeline it shrinks winner's ×3.8 power to ×2.5.
  Zero-delay SAIF misses the glitches, which are 57-68% of the composite-field pipeline power.

So the S-box search should use the SDF-SAIF power at synthesis as its power term. Keep area and
timing as before, and run P&R and signoff only on the Pareto front. At under half an hour per
design, that is cheap enough for every candidate the search proposes.

### Recipe grid: S-box x Genus recipe, glitch-aware

`power/run_grid.py` runs `run_glitch.sh` over the pipeline's three distinct forward S-boxes and
the 12 Genus recipes of the area search (generic {M,H} x map {M,H} x opt {M,H,E},
`auto_vlsi/contracts.py`), one job per cluster host: 36 points, all meeting 1 ns at synthesis.

![Pipeline area vs glitch-aware power](docs/pareto_pipeline.png)

| Forward S-box | Area over 12 recipes | SDF power over 12 recipes (mW) | Best recipe |
|---|---|---|---|
| original (table) | 8,388-8,907 | 15.6-25.2 | map high (HHH, HHM, MHH, MHM) |
| trial_0016 (area winner) | 5,271-5,353 | 58.7-59.0 | any (spread 0.5%) |
| nist low-depth (nd_cr) | 4,874-4,958 | 34.5-38.1 | map medium, opt extreme (HME, MME) |

- **Only map effort matters.** Generic effort never changes the result and opt effort changes it
  by under 1%. **Map effort works in opposite directions on different S-boxes.** With map effort
  medium instead of high, the original's pipeline grows 6% and its SDF power rises 62% (glitch
  power doubles, 3.9 to 7.9 mW). For nd_cr, medium is the better setting: 1.7% smaller and 9% less
  power. The best recipe depends on the S-box, so S-box and recipe have to be searched jointly.
- **Pareto front** (area, SDF power): nd_cr with map medium / opt extreme, and the original with
  map high. The trial_0016 S-box is dominated under every recipe.
- The grid's MHH run of the original reproduces the earlier single run (15.59 mW, area 8,388.3).

### Signoff of the glitch-aware pick

The nd_cr pipeline through the same flow as the original and winner pipelines (tie+tdr+skew30+hm5,
signoff ECO with setup/hold margin 10/20 ps, Tempus, 4-corner gate-level simulation, Innovus power
with SDF SAIF at TT):

| Pipeline (density) | Signoff | Cell area | TT power, SDF SAIF | Glitch | GLS |
|---|---|---|---|---|---|
| original (0.60) | clean after 2 ECO passes | 151,831 | 28.5 mW | 5.8 mW | 20/20 |
| trial_0016 winner (0.55) | 1 hold path at −6.5 ps after 2 passes; stuck at −17 ps setup at 0.60 | 112,962 | 96.3 mW | 62.3 mW | 20/20 |
| **nd_cr (0.60)** | **clean after 1 pass**: Innovus +8 / +1 ps, Tempus +11.2 / +2.75 ps | **94,619** | **55.8 mW** | 29.6 mW | 20/20 |
| **nd_cr (0.55)** | **clean after 1 pass**: Innovus +11 / +8 ps, Tempus +10.3 / +6.8 ps | 94,533 | 55.4 mW | 29.4 mW | 20/20 |

The glitch-aware pick is **16% smaller and 42% lower power than the area winner, and signs off at
both densities in one ECO pass** where the winner never fully closed. Against the original it is
38% smaller at 2.0x the power: a real trade-off point, not a dominated one. The synthesis-stage
estimate predicted −35% power vs the winner and x2.4 vs the original.

```bash
# on a cluster host: synthesis, zero-delay and SDF gate-level SAIF, Genus power
power/run_glitch.sh nd_cr_pipe
python3 power/collect_glitch.py results/pwr
```

## Scan insertion and ATPG

Muxed-scan insertion in Genus and ATPG in Modus 22.12, per S-box variant, on the core at 1 ns.
Two ASAP7 gaps had to be worked around:

- **No asynchronous-reset scan flop.** The library has SDFH/SDFL (mux-D scan flops) but nothing
  equivalent to DFFASRHQN, and the secworks RTL resets every register asynchronously. The
  `syncrst` knob rewrites those always blocks with a synchronous reset. Reset then becomes
  ordinary data logic, controllable by ATPG. The rewritten RTL passes the same UVM regression,
  including the four random-reset seeds and the FSM-reset test: **18/18 on original and winner**.
  This scan-ready baseline is 1.7-3.6% smaller than the async-reset synthesis (DFFHQN instead of
  DFFASRHQN).
- **No `test_cell` in the liberty.** Genus could not map any flop to a scan cell (0 of 2,987,
  DFT-510). The `scanN` knob writes a rundir-local copy of the SEQ libraries with a `test_cell`
  in each SDFHx cell. That `test_cell` must describe the non-scan function exactly as DFFHQN
  does (state `IQN`, `next_state "!D"`, QN = IQN). The first version used a true-state flop and
  was still rejected. The timing and power data are untouched.

Flow: map flops that pass DFT rule checks to scan cells, stitch 8 chains after `syn_opt`,
incremental re-optimization, then `write_dft_atpg`. `dft/run_modus.sh` runs the Genus-written
Modus template with dynamic faults added: stuck-at ATPG, then transition-fault ATPG
(launch-off-capture). All 2,987 flops are scanned, 8 chains of 374, and Modus
`verify_test_structures` finds 8 controllable and observable chains.

| S-box | Area, sync reset | Area, scan | Δ area | Genus P (mW, SS) Δ | WNS (1 ns) | Faults | Stuck-at TCov | Stuck-at patterns | Transition TCov | Transition patterns |
|---|---|---|---|---|---|---|---|---|---|---|
| original | 2165.3 | 2373.7 | +9.6% | +3.1% | met | 159,320 | 99.99% | 324 | 86.78% | 684 |
| winner | 2030.1 | 2253.5 | +11.0% | +10.5% | met | 140,102 | 99.99% | 131 | 84.06% | 320 |
| en_cr | 2034.2 | 2258.9 | +11.0% | +7.3% | met | 140,608 | 99.99% | 134 | 84.68% | 328 |
| nd_nd | 2000.9 | 2223.1 | +11.1% | +16.7% | met | 139,318 | 99.99% | 135 | 85.88% | 327 |
| nd_cr | 2017.4 | 2241.7 | +11.1% | +10.8% | met | 141,200 | 99.99% | 130 | 85.98% | 334 |

- **Scan cost is about the same for every S-box:** +9.6% to +11.1% area. The scan mux sits on
  the same 2,987 flops in every variant. The power delta is Genus default-activity power at
  SS, which shifts with each re-synthesis (+3% to +17%), so it is not a reliable per-variant
  difference.
- **Test cost is not the same.** The original's table-lookup S-boxes give 14% more faults and
  **2.5× the stuck-at patterns** (324 vs 130-135). They also give 2.1× the transition patterns,
  and test time scales with the pattern count (each pattern shifts 374 bits). The composite-field
  S-boxes are smaller, regular logic that ATPG covers with far fewer patterns. This is a cost
  where the area winner is better, and none of the earlier sections showed it.
- **Transition coverage is 84-87%** with the template's default launch-off-capture settings
  (no test points, no ATPG tuning). Stuck-at coverage is 99.99% everywhere: 6-17 untested and
  0-4 redundant faults per design. All five designs have 2,987 scan flops.

### Pattern simulation

`dft/sim_patterns.sh` writes the committed Modus tests as Verilog and simulates them on the scan
netlist with VCS (the Genus template uses Xcelium, which crashes here; the Cadence-only `$shm_*`
waveform calls are stripped). Zero delay, TT cell models, every scan-out and output compared.

| S-box | Tests (stuck-at + transition) | Parallel (scan state forced) | Serial (full shift through the chains) |
|---|---|---|---|
| original | 1,008 | 0 miscompares | 0 miscompares |
| winner | 451 | 0 miscompares (1,352,817 compares) | 0 miscompares |
| en_cr | 462 | 0 | 0 |
| nd_nd | 462 | 0 | 0 |
| nd_cr | 464 | 0 | 0 |

### Scan through P&R

The scan netlists through the same P&R recipe as the non-scan ones (tie+tdr+skew30+hm5, density
0.60, 1 ns). The `scanN` knob also loads the Genus scan DEF before placement, so the course
setting `place_global_reorder_scan` is active (8 chains traced, sanity check passed); `noreorder`
turns that setting off.

| Design | Placed area | Route wirelength | Setup / hold at route (failing paths) | DRC |
|---|---|---|---|---|
| original, sync reset, no scan | 43,826 | 418,231 | +9 / +3 ps | 0 |
| original, scan, reorder setting on | 48,817 (+11.4%) | 506,786 (+21%) | +7 / +5 ps | 0 |
| winner, sync reset, no scan | 42,014 | 363,682 | +4 / +5 ps | 0 |
| winner, scan, reorder setting on | 48,073 (+14.4%) | 516,194 (+42%) | +1 / −2 ps (2 hold) | 0 |
| winner, scan, reorder setting off | 50,408 (+20.0%) | 566,741 (+56%) | −0 / −36 ps (3 setup, 27 hold) | 0 |

- **Innovus did not reorder the chains.** With the setting on, the log's reorder step reports 0
  floating scan bits and 0.000% improvement, in both runs and both times it runs (winner: scan
  wire 50,436 µm before and after). Every run kept the Genus chain order.
- **The setting still changed the result.** The winner placed at +14.4% area and −2 ps hold
  (2 paths) with it on, and at +20.0% and −36 ps (27 paths) with it off. The cause was not
  isolated: the setting is the only scripted difference, and there is one run of each.
  (An earlier version of this section credited the gap to chain reordering; the logs show
  no reordering happened.)
- **After P&R, scan costs the winner more than the original** (+14.4% vs +11.4% area, +42% vs +21%
  wirelength). The cause was not isolated; it is the same direction as the winner's harder
  timing closure without scan.
- Both designs are timed in shift and functional mode at 1 GHz (no case analysis on `scan_en`), a
  conservative choice: a real tester shifts slower.

Not done: no scan compression; the scan designs were taken to route, not through signoff ECO.

```bash
python run_trial.py --design winner --knobs syncrst+scan8 --stop syn   # cluster host
dft/run_modus.sh <rundir> <out_dir>
python3 dft/collect_dft.py results/dft
```

## Clock gating

The `cg` knob turns on Genus clock-gating insertion. It inserts 45 ICGs (library `ICGx*` cells)
on the register banks that have load enables. Both designs then go through the same signoff ECO, gate-level simulation
(4 corners) and SAIF power flow as above.

| TT power and area | Original | Original + CG | Winner | Winner + CG |
|---|---|---|---|---|
| Route recipe | tie+tdr+skew30+hm5, d0.60 | tie+nousk+tdr+skew50+hm10, d0.55 | tie+nousk+tdr+skew50+hm10, d0.60 | same, d0.60 |
| Synthesis area | 2202.47 | 1970.40 | 2084.05 | 1850.25 |
| Signoff cell area | 43,929 | 40,570 (−7.6%) | 46,105 | 39,260 (−14.8%) |
| SAIF + SDF power (mW) | 8.69 | **2.17 (−75%)** | 10.26 | **3.12 (−70%)** |
| SAIF zero-delay power (mW) | 8.37 | 1.83 | 9.33 | 2.07 |
| Clock network (mW) | 4.14 | 0.94 | 4.80 | 1.00 |
| Glitch power (mW) | 0.31 | 0.34 | 0.90 | 1.05 |
| Signoff setup / hold, Innovus | +6 / +3 ps | +20 / +4 ps | +6 / −0.29 ps | +1 / +4 ps |
| Signoff setup / hold, Tempus | +7.2 / +4.1 ps | +20.24 / +3.82 ps | +9.6 / +0.41 ps | +2.52 / +3.5 ps |
| DRC | 0 | **1 (M2 short)** | 0 | 0 |
| Gate-level sim, 4 corners | 24/24 | 24/24 | 24/24 | 24/24 |

- **Where the power goes:** the AES registers hold their value on most cycles. Without
  gating, every flop's clock pin and the full clock tree toggle each cycle; with gating,
  clock-network power drops by 4.4× (original) and 4.8× (winner). The enable muxes in front
  of the gated flops are no longer needed, which matches the drop in synthesis area.
- **Clock gating changes the comparison:** with clock gating, original vs winner is
  2.17 vs 3.12 mW (+44%). The glitch power of the composite-field S-boxes is now a third
  of the winner's total.
- **Original + CG DRC:** the hm5 recipe at d0.60 left 3 DRC and a −2 ps hold (4 paths). The winner
  recipe at d0.60 left 3 DRC after the ECO. At d0.55 timing closes with margin in both
  tools, but 1 M2 short remains. It is a pin-access hotspot between the fanout buffers of
  two decoded select nets (AND2 outputs driving 22–27 AOI322/AOI221 cells each). The route
  step already had 1–4 violations there before any ECO. Four fixes were tried, and each one
  moved the short instead of removing it:
  - a routing-only DRC repair (`signoff/innovus_drc_fix.tcl`);
  - rerouting the two nets;
  - one site of right-side cell padding on the 21 AOI/OAI 221/222/322 cell types before
    placement (`pad1` knob). Route DRC went from 4 to 1, but 1 short stayed after the ECO;
  - moving the shorted nets' routing to M3 and above with an extra spacing track
    (`AES_DRC_NETS` in `innovus_drc_fix.tcl`). The short moved by about 1 µm to two
    neighbouring nets.

  The hotspot is a cluster of cells, not one net, so the next step would be a partial
  placement blockage over that region. Winner + CG is DRC-clean.
- **Winner + CG at d0.55** (same ECO margin) is worse than at d0.60: 1 Tempus hold path at
  −4.4 ps, cell area 41,464, SAIF + SDF power 3.55 mW. The table keeps d0.60.
- **Setup margin:** the ECO for the CG runs uses `AES_SETUP_MARGIN=0.020`. Without it,
  Innovus signoff met setup but Tempus found one path at −5.7 ps (a 17 ps difference in
  data-path delay on that path).

## AXI4-Lite wrapper

`rtl_ext/aes_axi4l.v` puts the core behind an AXI4-Lite slave. It has one-entry AW/W/AR
buffers, registered B and R channels, round-robin arbitration between reads and writes,
and SLVERR on partial-strobe writes. READY depends only on the buffer and reset state, so
no input reaches an output combinationally. The SVA and formal proof are in `dv/README.md`.

| original, tie+tdr+skew30+hm5, d0.60 | Native core | AXI4-Lite | Δ |
|---|---|---|---|
| Synthesis area | 2202.47 | 2247.78 | +2.1% |
| Route step setup / hold, DRC | +5 / +5 ps, 0 | +18 / +1 ps, 0 | — |
| Signoff ECO | 1 pass | 1 pass (10 ps hold margin) | — |
| Innovus signoff setup / hold | +6 / +3 ps, 0 failing | +9 / +4 ps, 0 failing | — |
| Tempus setup / hold | +7.2 / +4.1 ps | +6.23 / +4.49 ps, 0 violators | — |
| Signoff cell area | 43,929 | 45,253 | +3.0% |
| Gate-level sim, 4 corners | 24/24 | 24/24 | — |
| TT power, SAIF + SDF (mW) | 8.69 | 8.87 | +2.1% |

The wrapper costs about 2–3% in area and power. The two power numbers come from the same
200-op random test, but over AXI each access takes more cycles, so activity per cycle is
not identical.

**Reset synchronizer, found by gate-level simulation.** The first AXI build (no synchronizer;
after one ECO pass, Innovus hold −4 ps on 4 paths) failed gate-level simulation at TT and
SS on every test. The failures were
`$recovery` violations on the core's key-memory flops at reset release, when the release
reached ~3,000 reset pins at the same time as the clock edge. In that version the core
reset was `aresetn & core_rst_n`, which drives a large buffer tree. `aresetn` is a false
path in the SDC, so STA never timed that tree. The native core passed only because its
tree is shorter. The wrapper now has a 2-flop synchronizer (asynchronous assert, release on
the second `aclk` edge). The release is then a timed recovery path from a flop, and READY
stays low until it releases. With it, signoff closed in one ECO pass and all 4 corners pass.

## Power intent (UPF)

`dv/upf/aes_lp_top.upf` puts the AES core and its AXI wrapper (`u_axi`) in a switchable
domain `PD_CORE`. The power sequencer `aes_pmu` stays in the always-on domain. The intent
defines the power switch, isolation (clamp 0 at the parent side), port states and a power
state table (ON, CORE_OFF). It is checked two ways:

- **Statically:** Conformal Low Power (via Genus `verify_power_structure`,
  `dv/upf/clp_check.tcl`). The check found two bugs in the first version of the UPF: VSS
  had no port state, and the supply sets never reached a fully-on state. The 2 errors left
  in `clp_report.txt` are library errors: ASAP7 has no isolation, retention or power-switch
  cells.
- **Dynamically:** VCS native low-power simulation (`dv/run.sh` with `LP=1`) and power-cycle
  tests (`dv/README.md`).

Because the library has none of those cells, the UPF is not implemented through
synthesis and P&R. It is verified at RTL only.

## Pipelined AES-128

`rtl_ext/aes128_pipe.v` is an unrolled AES-128 encryptor. It has 10 key-expansion stages
and 11 round stages, takes one block per cycle and has a latency of 12 cycles. Only the
valid chain `v` is reset, synchronously, through a 2-flop synchronizer (reset takes effect
on the second clock edge, and the clock must run). Each stage's data and round-key registers load only when the
previous stage is valid. Each version is built from the forward S-box of its tree, with
the same Genus efforts and 1 ns clock. The UVM environment is in `dv/README.md`.

| Synthesis (base knobs) | Original S-box | Winner S-box | Δ |
|---|---|---|---|
| Area | 8,384.5 | 5,281.0 | −37% |
| Cells | 100,748 | 53,159 | −47% |
| SLVT cells | 469 (95% RVT) | 16,848 (32%) | — |
| Genus power (mW) | 11.96 | 30.54 | ×2.6 |
| Leakage (mW) | 0.147 | 1.453 | ×9.9 |

Every round and key stage has its own S-boxes, against a single shared set in the
iterative core, so S-box area dominates here. The winner's area gain is much larger than in the core. Genus reaches it by swapping
in SLVT cells to meet 1 GHz through the deeper composite-field logic, so leakage goes up
about 10×. The table shows Genus power; the P&R power with activity is below. The table
is from the first, asynchronous-reset RTL; the P&R trials below synthesize the current RTL
to 8,388.3 and 5,271.2 (both within 0.2%).

**Pipeline P&R** (both tie+tdr+skew30+hm5+export; original d0.60, winner d0.55):

| | Original S-box | Winner S-box | Δ |
|---|---|---|---|
| Route step setup / hold, DRC | +3 / +5 ps, 0 | +0 / +0 ps, 0 failing, 0 | — |
| Signoff ECO passes (setup / hold margin) | 2 (10 / 20 ps) | 2 (20 / 10 ps, then 10 / 20 ps) | — |
| Innovus signoff setup / hold | +6 / +7 ps, 0 failing | +4 / **−6 ps (1 path)** | — |
| Tempus setup / hold | +0.36 / +3.62 ps, 0 violators | +6.13 / **−6.51 ps (1 path, FF)** | — |
| DRC after ECO | 0 | 0 | — |
| Gate-level sim, 4 corners | 20/20 | 20/20 | — |
| Signoff cell area | 151,831 | 112,962 | **−26%** |
| TT power, default activity (mW) | 19.2 | 71.2 | ×3.7 |
| TT power, SAIF zero-delay (mW) | 22.2 | 32.1 | +44% |
| **TT power, SAIF + SDF (mW)** | **28.5** | **96.3** | **×3.4** |
| Combinational glitch power (mW) | 5.8 | 62.3 | ×11 |
| Clock network (mW) | 5.8 | 5.5 | −5% |
| Leakage (mW) | 0.21 | 0.62 | ×2.9 |

Glitch power is the SAIF + SDF combinational power minus the zero-delay one.

- **Area against power:** the winner S-box makes the pipeline 26% smaller after signoff,
  but its power is 3.4× higher. Functional switching (zero-delay SAIF) is only 44% higher.
  The rest is glitching. In the unrolled rounds, each composite-field S-box feeds
  MixColumns and AddRoundKey within the same stage, with no register in between, so its
  uneven path delays make about 11× as many spurious transitions as the original's. This
  is the iterative core's trade-off (−5.4% synthesis area, +18% power) in a much stronger form.
- **Default activity underestimates both pipelines** (by 33% and 26%). In the iterative core
  it overestimates. A pipeline that takes one block per cycle toggles far more than 0.2 per
  cycle.
- **Reset:** the first version cleared the valid chain `v` asynchronously. Its gate-level
  reset test failed at SS on both netlists, with setup/hold violations on `v_reg` and on
  stage data and key registers in the cycle where reset was asserted during traffic. A
  cleared `v[s-1]` reached the next clock edge inside the setup/hold window of the stage-s
  load enables. `reset_n` is a false path in the SDC, so STA did not cover it. The valid
  chain is now reset synchronously through a 2-flop synchronizer, so reset is an ordinary
  timed path, and all 4 corners pass on both netlists.
- **Original signoff closure:** 2 ECO passes with a 20 ps hold and 10 ps setup margin.
  After each hold fix Innovus reported the target met, but the re-time after ECO routing
  lost part of it, as on the earlier runs.
- **Winner signoff closure is 1 hold path short.** At d0.60, post-route setup optimization
  stopped at −11 ps on round-logic paths through the composite-field S-box (`st_reg[6]` to
  `st_reg[7]`), and 2 passes left Innovus setup at −17 ps (66 paths). The asynchronous-reset
  build of the same recipe had closed, so the RTL change moved placement enough to lose it.
  At d0.55, setup closes in both tools after 2 passes, and 1 key-schedule hold path
  (`rk_reg[9][6]` to `rk_reg[10][6]`, FF corner) is left at −6.5 ps. The targeted hold ECO
  (`signoff/innovus_hold_eco.tcl`) does not converge here: each round's ECO route creates
  new hold violations nearby (1, then 46, 43 and 200 endpoints), and the inserted buffers
  pushed setup to −32 ps. The table keeps the pass-2 result. Gate-level simulation passes
  at all corners on it, but the FF hold path is not signed off.

## Extension tops: multi-clock JTAG debug, DMA subsystem

Two tops built around the AXI4-Lite wrapper (RTL in `rtl_ext/`, verification in `dv/README.md`),
synthesized outside the course flow (its SDC template has one clock) with `mclk/run_mclk.sh`:
Genus 21.16 at the SS corner with all VT flavours (as the course flow), Conformal LEC RTL vs
netlist with the dofile Genus writes, and standalone Tempus 21.16 STA of the netlist.

```bash
# on a cluster host; results/mclk/<top>_<design>/{syn,sta_design[,sta_groups]}
TOP=aes_axi4l_jtag bash mclk/run_mclk.sh original
TOP=aes_dma_sys    bash mclk/run_mclk.sh original
```

**`aes_axi4l_jtag`: two asynchronous clocks** (`mclk/aes_axi4l_jtag.sdc`). aclk at 1 GHz (bus,
AES core, monitor, cross-trigger, APB side of the access port) and TCK at 50 MHz (TAP side).
The only crossings are in the JTAG access port: a request toggle and the 41-bit request bus
(TCK to aclk), an acknowledge toggle and the 33-bit response bus (aclk to TCK), each bus read
only after its toggle went through a 2-flop synchronizer; plus the cross-trigger's external
input, into its own synchronizer.

| Constraint | Why |
|---|---|
| `create_clock` aclk 1000 ps, TCK 20000 ps; per-clock uncertainty and transition | aclk budget as the AES signoff SDC |
| `set_max_delay 1000 -ignore_clock_latency` TCK to aclk and aclk to TCK; `set_false_path -hold` both ways | a bus must settle before its toggle can be seen (two destination edges): bounded to one aclk period on the data path only; no hold relationship between unrelated clocks |
| TMS/TDI input delay from the **falling** TCK edge, TDO output delay to the rising edge | a JTAG probe drives on the falling edge and samples on the rising one: two half-cycle paths (TDO leaves a falling-edge flop) |
| `set_false_path` from aresetn, trst_n, core_rst_n, cti_trig_in; to the sticky trigger outputs | asynchronous inputs that only reach synchronizers or reset pins; level outputs for a synchronizing receiver |
| `set_dont_touch` on the 10 synchronizer flops (Genus script; Genus and Innovus plugs in P&R) | keep each synchronizer a plain flop pair |
| `set_max_delay 250 -ignore_clock_latency` from each synchronizer's first stage to its second; 450 for the acknowledge synchronizer (TCK) | the time a metastable first stage gets to resolve is the clock period minus this wire and setup; without a bound the first P&R put the cross-trigger synchronizer's stages 178 µm apart (568 ps left of 1000, ~790 ps for the others). 100 ps was infeasible in Genus (−23 / −174 ps); TCK's 200 ps setup uncertainty applies on top of the 250 ps |

Why not only `set_clock_groups -asynchronous`: it turns every TCK/aclk path into a false
path, so nothing bounds the skew between a toggle and the bus it qualifies.
`mclk/aes_axi4l_jtag_groups.sdc` is that variant, timed on the same netlist for comparison:

| Same netlist, Tempus | Design SDC (max delay) | Clock groups only |
|---|---|---|
| TCK to aclk endpoints timed | **24** (request bus + toggle), worst +906.6 ps against 1000 ps | **0** |
| aclk to TCK endpoints timed | **34** (response bus + toggle), worst +905.8 ps | **0** |

(The request bus has 24 endpoints, not 42: no debug register uses PWDATA[31:16] or PADDR[1:0], so
Genus removed those flops.)

| Synthesis, SS corner | `aes_axi4l_jtag` | `aes_dma_sys` |
|---|---|---|
| Cell area (core / rest) | 3143.4 (1953.2 / 1190.3) | 2806.5 (1953.9 / 852.6) |
| Genus worst slack | aclk 0.0 ps, TCK group +175.9 ps (the 450 ps synchronizer bound) | aclk +1.5 ps |
| Conformal LEC, RTL vs netlist | **Equivalent** | **Equivalent** |
| Tempus, pre-layout (ideal clocks, no parasitics) | setup −9.8 ps on 24 aclk endpoints (from `s_axi_rready` into the monitor's overflow counter); 156 hold | setup −7.9 ps on 9 endpoints (AES core datapath); 318 hold |

What the pre-layout Tempus numbers are and are not:

- The setup misses are the Genus/Tempus delay-calculation gap (Genus 0 ps, Tempus −10 ps on the
  same netlist), on a design that already sits at zero slack in the 1 GHz SS corner. The JTAG
  top is signed off after P&R below.
- Hold, recovery and removal before CTS are not meaningful: the reset-synchronizer outputs drive
  ~3,000 reset pins through one gate (Genus leaves that net for P&R to buffer, like the clock),
  so the STA script treats the nets on SET/RESET pins as ideal. Without that, Tempus reported
  −73 ns recovery on them.

**`aes_dma_sys`: one clock** (`mclk/aes_dma_sys.sdc`, the AES signoff budget at 1 GHz). DMA throughput
in simulation with an ideal memory is **125.5 cycles per 16-byte block**. The AES core is busy
52 of them (core `ready` low per block, measured in the same run); the other ~73 are register
traffic, about 10 AXI4-Lite transactions per block
(4 BLOCK writes, CTRL.next, STATUS polls, 4 RESULT reads), each crossing the crossbar one at a time.
Memory reads and writes overlap with it (two-block FIFOs). A streaming data port into the core,
as in `aes128_pipe.v`, would remove that overhead; the register-port DMA is what the existing core
allows.

### P&R and signoff of `aes_axi4l_jtag`

`run_trial.py --design original_jtag` runs the course flow on the JTAG top with the two-clock
SDC above. CTS builds both clocks in one run (`create_clock_tree_spec -keep_all_sdc_clocks`):
two skew groups, and no clock path crosses between them. Signoff (`signoff/run_signoff.sh`)
adds a Tempus report per clock pair, the crossing path reports, and
`signoff_synchronizers.rpt`: placement distance and signoff slack from each synchronizer's
first stage to its second.

| d0.55, final SDC | useful skew on (tie+tdr+skew30+hm5) | **useful skew off (tie+nousk+tdr+skew50+hm10)** |
|---|---|---|
| Route step setup / hold, DRC | +1 / +3 ps, 0 | 0 / +7 ps, 0 |
| Signoff ECO passes (setup / hold margin) | 3 (5/5, 15/15, 10/25 ps) | 2 (10/20 ps both) |
| Innovus signoff setup / hold | +1 / −5 ps (3 hold paths) | **+8 / +1 ps, 0 failing** |
| Tempus setup / hold | −9.6 / −2.7 ps (6 / 1 violators) | **+5.05 / +2.60 ps, 0 violators** |
| DRC after ECO | 0 | **0** |
| Signoff cell area | 71,616 | 70,001 |

- **Useful skew does not close here, as for the winner core above.** The failing endpoints
  (key memory, debug-monitor memory) capture on clock branches ~100 ps later than their
  launch, so they are tight on setup and hold at once. Each ECO pass moved the failures between
  the two, and a targeted hold-cell ECO (664 cells) ended at −126 ps setup. With useful skew
  off, those branches are never built, and 2 ECO passes close it.
- **CTS (slow corner, late):** aclk 4,565 sinks, insertion 308–362 ps, skew 54.4 ps against a
  50 ps target; TCK 115 sinks, insertion 26–44 ps, skew 18.7 ps.
- **Crossings after layout** (Tempus, extracted parasitics, slow corner): TCK to aclk worst
  +815.8 ps and aclk to TCK +816.3 ps against the 1000 ps bound, request-bus data paths
  107–160 ps and response-bus data paths 32–141 ps; no cross-clock hold check (false path).
- **Synchronizers after layout:** all 5 pairs 0.2–3.2 µm apart, stage-to-stage slack
  +12.5 to +292 ps (the DAP request pair is the tightest against its 250 ps bound).
- Coverage: 4,677 of 4,680 setup checks and 4,675 of 4,680 hold checks met, 0 violated. The
  3 untested setup checks are first synchronizer stages: the two reset synchronizers (D tied
  high) and the cross-trigger input (false path from an asynchronous port).
- Route-step power (default activity, TT): 15.26 mW.

Gate-level simulation of the signoff netlist with the signoff SDF:

| Corner | zero | min (FF) | typ (TT) | max (SS) |
|---|---|---|---|---|
| tests passing (TAP, ports-only JTAG + APB x 2, cross-trigger, FIPS, random) | 6/6 | 6/6 | 6/6 | 6/6 |

0 timing violations and 0 scoreboard errors at every corner (`JTAG=1` in `dv/README.md`: the
first stage of each data synchronizer has its SDF timing checks removed, since its input is
asynchronous by design).

## Running

```bash
# one trial, keeping the routed DB and exports (on a cluster host)
python run_trial.py --design winner --knobs tie+nousk+tdr+skew50+hm10+export --density 0.60 --stop route

# signoff ECO, Innovus signoff + power, Tempus; reports and signoff netlist/SDF to <out_dir>
ECO=1 signoff/run_signoff.sh <rundir> <saif_dir> <out_dir>

# power with new SAIFs (zero.saif, sdf.saif) on the ECO database
AES_DB=route_eco.db signoff/run_signoff.sh <rundir> <saif_dir> <out_dir>
```

Gate-level simulation and SAIF capture of the signoff netlists: `dv/README.md`.
