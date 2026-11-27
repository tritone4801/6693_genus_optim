# AES place-and-route, signoff and power (course flow)

Physical implementation of the secworks AES top through the EECS E6693 course flow
(cu-adam, Genus + Innovus 21.16, ASAP7, 1 GHz), for the original RTL and the area-optimized
winner (trial_0016 S-boxes). Both trees carry the AES-1 fix (`make_rtl.py`, see `dv/README.md`).

| Part | File | What it does |
|---|---|---|
| RTL trees | `make_rtl.py` | original, winner and three runner-up S-box pairs; each S-box checked exhaustively (256 inputs) |
| One trial | `run_trial.py` | synth → place → CTS → route with P&R knobs, harvests metrics (and netlist/SDF/SPEF with `export`) |
| Batch search | `batch/scheduler.py`, `batch/policy.py` | parallel trials over cluster hosts in tmux; Bayesian optimization or a fixed grid |
| Scaling model | `batch/replay.py` | discrete-event replay of a study for a different worker count |
| Summary | `collect.py` | `results/<trial>/metrics.txt` → `results/summary.csv` |
| Signoff | `signoff/` | QRC signoff timing, signoff ECO, standalone Tempus STA, SAIF power |

## P&R knobs

The course scripts set CTS skew, useful skew and routing mode after the `<step>_pre` plug
hooks, so `run_trial.py` patches the exact course lines and prints an `AES_KNOB` readback
of the value the tool used.

| Knob | Meaning | Course default |
|---|---|---|
| `tie` | TIEHI/TIELO cells after placement | tie-offs wired straight to the supply |
| `skewN` | CTS target skew N ps | 100 ps |
| `nousk` | useful skew off (CTS and post-route) | on |
| `tdr` | timing- and SI-driven routing | off |
| `hmN` | hold target slack N ps for hold fixing | 0 |
| `export` | keep the routed DB; write netlist, min/typ/max SDF, SPEF per RC corner | — |

## Search

Each study is a batch of real Innovus runs (all at 1 ns). A trial is **feasible** only with
0 failing setup and hold endpoints and 0 route DRC: the metrics round WNS to 1 ps, which had
hidden sub-ps hold violations in an earlier study. The optimizer maximizes expected area
improvement × P(feasible), with a Gaussian-process model of min(setup, hold) slack.

| Study | Design(s) | Trials | Feasible | Best feasible |
|---|---|---|---|---|
| `orig_fix` | original | 24 (BO) | 6 | tie+nousk+tdr+skew50+hm5, density 0.70 |
| `win_fix` | winner | 24 (BO) | 2 | tie+nousk+tdr+skew50+hm5 d0.50; +hm10 d0.60 |
| `rank_fix` | 5 S-box variants × density 0.5/0.6/0.7, tie+tdr+skew30+hm5 | 15 (grid) | 9 | every variant feasible at 0.60; all fail at 0.70 (−62 to −187 ps) |

The winner is harder to close than the original: 2 of 24 trials feasible vs 6 of 24, and
its best route slack is +1 ps vs +5 ps.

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
