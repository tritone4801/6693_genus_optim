# AES S-box × Genus co-optimization: does the synthesis win survive?

ASAP7, Cadence Genus / Innovus / Tempus 21.16, Modus 22.12, 1 GHz, EECS E6693 course flow.
Details, commands and every intermediate result are in `README.md` (this directory) and
`../dv/README.md`; this page is the summary.

## Question

The S-box search (`../auto_vlsi`) picked trial_0016: a composite-field forward S-box and a
low-depth inverse S-box with a Genus recipe, **−7.0% synthesis area** against the secworks
original (−5.4% in the course flow). The question for this phase: is that still the better
design after place-and-route, signoff, power analysis and test, and if not, what objective
should the search use instead?

## Answer in one table

| Metric (stage) | Original | trial_0016 (area pick) | Glitch-aware pick (nd_cr) |
|---|---|---|---|
| Core, synthesis area | 2,202 | **2,084 (−5.4%)** | 2,078 |
| Core, feasible P&R trials | 6 / 24 | 2 / 24 | — |
| Core, signoff cell area | **43,929** | 46,105 (+5.0%) | — |
| Core, TT power (SAIF + SDF) | **8.69 mW** | 10.26 mW (+18%) | 4.71 mW at synthesis (vs 4.10 / 4.59) |
| Pipeline, signoff cell area | 151,831 | 112,962 | **94,619** |
| Pipeline, TT power (SAIF + SDF) | **28.5 mW** | 96.3 mW (×3.4) | 55.8 mW (×2.0) |
| Pipeline, signoff | clean | 1 hold path −6.5 ps, not signed off | **clean, 1 ECO pass, two densities** |
| Core, ATPG stuck-at patterns | 324 | **131** | 130 |

- **On the core, the area win does not survive P&R at 1 GHz**: +5% signoff cell area, +18% power.
- **On the pipeline, the area pick is dominated**: the glitch-aware pick is 16% smaller *and* 42%
  lower power, and it signs off where the area pick does not.
- **Glitches are the hidden cost.** Composite-field S-boxes are deep, unbalanced XOR logic;
  in the pipeline 57-68% of their power is glitching (SDF SAIF − zero-delay SAIF).
- **Test is where composite fields win**: 2.5× fewer stuck-at patterns, 2.1× fewer transition
  patterns than the table S-box, at the same 99.99% stuck-at coverage.

## 1. Physical implementation (core)

Batch Bayesian optimization over P&R knobs (tie cells, CTS skew, useful skew, timing-driven
routing, hold margin, density), 24 real Innovus runs per design across cluster hosts, feasible
only with zero failing setup/hold endpoints and zero DRC. Signoff with QRC extraction and SI,
a signoff ECO under the exact signoff conditions, standalone Tempus correlated to within 3.6 ps,
gate-level simulation with SDF at four corners, Innovus power with SAIF from those simulations.

The winner is harder to close (2 vs 6 feasible trials, best slack +1 vs +5 ps), needs more
timing-repair cells and a larger clock tree, and glitches 2.9× as much: its synthesis-area gain
turns into +5% cell area and +18% power.

## 2. A glitch-aware objective at synthesis cost

Post-route SAIF+SDF power costs over an hour per design. The same signal at synthesis: course-flow
synthesis, the same gate-level workload with zero delay and with the synthesis SDF, Genus power at
TT (`power/run_glitch.sh`, 6-30 minutes). It reproduces every post-route ratio we measured:

| Winner vs original | Synthesis estimate | Post-route signoff |
|---|---|---|
| Core, SDF-SAIF power | +12% | +18% |
| Core, glitch power | ×2.9 | ×2.9 |
| Pipeline, SDF-SAIF power | ×3.8 | ×3.4 |
| Pipeline, glitch power | ×10.2 | ×11 |

Default switching activity (what a synthesis-only search sees) gets the ranking wrong: it puts
nd_nd ahead of the winner on the core and shrinks the pipeline's ×3.8 to ×2.5.

## 3. Joint S-box × recipe search with the glitch-aware objective

36 points (pipeline's 3 distinct forward S-boxes × the search's 12 Genus recipes), dispatched
one per cluster host:

![Pipeline area vs glitch-aware power](docs/pareto_pipeline.png)

- Only map effort matters, and in opposite directions: map medium costs the original +62% power
  but saves nd_cr 9%. The best recipe depends on the S-box, so they must be searched jointly.
- The Pareto front is {nd_cr with map medium / opt extreme, original with map high}. The trial_0016
  S-box is dominated under every recipe.
- Signoff confirms the front point (table above): nd_cr closes in one ECO pass at density 0.60
  and 0.55, 94.6k cell area, 55.8 mW.

**Recommended objective for the S-box search:** synthesis area and timing as before, plus
SDF-SAIF power at synthesis, keeping the Pareto set; P&R and signoff only on that set.

## 4. Test cost (scan + ATPG)

Genus muxed scan (8 chains × 374) and Modus stuck-at + transition ATPG on all five S-box
variants, after two library workarounds (ASAP7 has no async-reset scan flop and no `test_cell`).
Scan costs +9.6-11.1% area on every variant at met timing; stuck-at coverage 99.99%, transition
84-87%; all 451-1,008 patterns per design pass gate-level simulation in serial (full shift) and
parallel format with zero miscompares. The table S-box needs 2.5× the stuck-at and 2.1× the
transition patterns.

Through P&R (density 0.60), the winner's scan cost +14.4% area and 2 hold failures at −2 ps
with Innovus's `place_global_reorder_scan` on, and +20.0% and 27 at −36 ps with it off. Innovus's
reorder step itself changed nothing (0 floating scan bits, 0.000% improvement in the log), so
the gap does not come from reordering; its cause was not isolated.
After P&R scan costs the winner more than the original (+14.4% vs +11.4% area, +42% vs +21%
wirelength).

## 5. Verification behind the numbers

- UVM environment (VCS) with a black-box scoreboard and a C reference model, 100% line /
  condition / FSM / covergroup coverage, JasperGold proofs; found and fixed a real RTL bug in
  the vendor core (AES-1: commands while busy corrupt results).
- Conformal LEC RTL vs netlist on every design; exhaustive S-box checks.
- Gate-level simulation of every signed-off netlist at four corners.
- Extensions, each verified the same way: AXI4-Lite wrapper (16/16 proofs), UPF low-power top,
  clock gating (−70% power), debug monitor with APB and AXI-Stream ports (37/37 proofs, 7/7
  mutants), UVM register model.
- JTAG debug port (1149.1 TAP + JTAG-to-APB access port on its own clock) and a cross-trigger
  interface: multi-clock SDC whose crossing bounds Tempus times on all 58 crossing endpoints
  (a clock-groups-only SDC times none), Conformal LEC equivalent, 39/39 UVM runs, two-clock
  JasperGold proofs at three clock ratios, 12/12 mutants caught.
- DMA subsystem: 2x2 AXI4-Lite crossbar and a block DMA with an AXI4 burst master; 835 blocks
  checked against the C model under memory backpressure, errors and CPU contention; the crossbar
  proven in JasperGold, liveness included; LEC equivalent. Details: `README.md` (extension tops)
  and `../dv/README.md`.

## Limits

- One clock target (1 GHz) and one corner for power (TT); the glitch-aware estimate has an ideal
  clock, so its totals are for ranking, not for comparison with signoff totals.
- The JTAG and DMA tops are synthesized and checked pre-layout only (Tempus −18 / −8 ps against
  Genus +1 ps); they were not taken through P&R and signoff.
- The core's nd_cr design was not taken through P&R (the pipeline is where the S-box choice
  matters most); the recipe grid covers the pipeline only.
- No scan compression; the UPF design is RTL-only (ASAP7 has no isolation, retention or switch cells).
