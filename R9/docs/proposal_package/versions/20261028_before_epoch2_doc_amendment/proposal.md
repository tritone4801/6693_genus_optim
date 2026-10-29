# Budgeted RTL and Synthesis Co-Optimization with Full-Top Equivalence for SHA224/SHA256

**Shangqi Han · EECS E6693 · Revised proposal · October 28, 2026**

**Scope and status.** This approximately two-page proposal updates the earlier fixed-RTL comparison of Random, Bayesian optimization, and runtime-aware Bayesian optimization. The user authorized the revised implementation scope; instructor approval of the topic change has not been established. Native campaign execution is underway; this proposal states planned experiments and claims no new R9.1 area, formal-proof, or physical results. The original proposals and R7/R8 evidence remain preserved.

## Problem and prior work

Can a small, reproducible portfolio of equivalent RTL representations and synthesis recipes reduce mapped standard-cell area while preserving the complete SHA224/SHA256 interface, external latency, throughput, and a 1 ns timing contract? The engineering target is **1% area reduction against a strong fresh original-RTL baseline**, with **3% as a stretch target**. Neither is guaranteed.

The archived secworks implementation provides concrete arithmetic and message-window structures to study [1]. Genus already optimizes datapaths, so different RTL expressions may converge to the same implementation [2]. FIST motivates screening influential choices before refinement; its larger experiments do not predict this design's gain [3]. HyBO motivates testing selected interactions, while its wider multiobjective parameter domain differs from this constrained-area study [4]. OpenTitan's SHA-2 message scheduler provides a structural reference, not a drop-in equivalent implementation [5]. The proposed contribution is measured circuit-level findings under explicit correctness and compute limits. It makes no claim of general Bayesian-optimization superiority; algorithm comparisons are currently disabled.

## Method and fixed contract

All variants are generated from four immutable original source files. Four binary choices change compression-sum grouping, message-expansion-sum grouping, Ch/Maj factorization, and message-word selection. Their 16 same-state combinations cross MMM, MME, and HHE synthesis recipes. The R9.1 registry adds `rotate16`, `queue`, and `queue_balanced`: **19 RTL variants and 57 nominal actions**. This is a declared action set, not 57 measured or distinct circuits. The three structural variants require full-top sequential equivalence because their internal state correspondence changes.

The fixed top is `sha256`, including SHA224 and SHA256 modes and **all 33 public output bits**. Busy-time preloading, digest snapshots, reset behavior, and external transaction timing are preserved. The tool/model contract uses Genus 21.16-s062_1, Conformal 21.20-s200, and ASAP7 7.5t v28 LVT/TT/NLDM. It retains the 1000 ps clock, 50/20 ps setup/hold uncertainty, 200/0 ps maximum/minimum I/O delay, effective 2.573e-15 F output load, and existing electrical/cell restrictions. The selected model remains **`qualified_revised`**; independent numerical RC calibration is not established. Synthesis feasibility therefore does not establish routed timing or physical sign-off.

Non-original RTL requires original-to-candidate proof. Every measured fresh trial requires original-to-its-final-mapped-netlist proof. A successful RTL precheck may be reused only under the identical source, proof-policy, toolchain, and producer identity, with its first cost retained; final mapped proof is always fresh. Proof preserves the actual baseline reset/input semantics without new asymmetric assumptions, omitted state, or unproved cuts. Finite simulation supplies preliminary binary-after-reset evidence, not arbitrary four-state equivalence. Retiming, clock gating, extra Vt choices, macros, interface trimming, and relaxed constraints are outside this experiment.

## Evaluation and execution budget

Qualification uses two predeclared proof-only controls: an original positive reference and a deliberately incorrect public-output negative control. Both require normal tool completion. Next, original RTL is measured once under each of MMM, MME, and HHE. All three need a qualified feasible or infeasible result; missing qualification blocks a complete study. The smallest feasible control selects the baseline recipe, followed by two additional baseline runs.

Six pilots test four individual same-state changes, `rotate16`, and the combined same-state variant at the selected recipe. Mapping diversity, timing, proof cost, and observed area guide one declared branch: a small same-state factorial with limited recipe crosses; qualified structural refinement; or closure at the measured plateau/capability limit. Raw netlist identities, cell histograms, and critical-path changes support interpretation; none substitutes for equivalence.

| Main native phase | Wall-time cap | Attempt cap |
|---|---:|---:|
| Qualification | 1 hour | 2 proof-only fixtures |
| Fresh baseline | 1.5 hours | 5 complete trials |
| Pilots and refinement | 4 hours | 18 complete trials, including pilots |
| Independent confirmation | 1.5 hours | 3 winner + 1 baseline |

The native owner is capped at **8 hours and 27 complete-trial attempts**, separately from development effort. Failed candidate prechecks consume attempts and time. Execution is serial on cadpc12 with CPU affinity 0–7; synthesis, aggregate proof, and full-trial caps are 1800, 900, and 3000 seconds. The 60-second trial-cleanup and final 600-second owner reserves are included. No automatic retries or clock resets are allowed.

Area is independently summed over mapped leaf cells using source Liberty values, reported as `library_area`. Feasibility requires setup WNS ≥ 0, TNS = 0, no setup violations, complete coverage, and passing applicable electrical rules. Unknown coverage is unresolved; WNS = 0 is feasible without positive margin. Errors, unknown proofs, timeouts, infeasible points, rejected records, and all costs remain visible.

The winner is locked before confirmation. A completion gate requires three fresh final winner trials and one fresh selected-baseline trial, reconciled operations, valid raw evidence, and satisfied budgets. With all comparable same-epoch fresh runs retained, confirmed gain is

\[
g = \frac{\min A_{\mathrm{baseline}}-\max A_{\mathrm{winner}}}{\min A_{\mathrm{baseline}}}.
\]

This conservative range is not a confidence interval. Earlier nonpassing comparable baseline/winner attempts remain blocking. A predeclared bounded study may close as `complete_no_gain`; this establishes neither candidate gain nor optimality over unmeasured actions.

## Commit, stretch, and delivery

**Commit:** implement and validate the reproducible generator/evaluator, perform real qualification and fresh baselines, conduct the bounded native investigation, and report complete outcomes and costs. Access, qualification, or budget failures produce explicit blocked/partial outcomes rather than a completion claim. Deliver source/configuration, raw-evidence index, result/figure scripts, reproduction instructions, a conference-style report of at most six pages, and an in-class presentation deck with notes. The course repository stays private; no submission date is inferred from example schedules.

**Stretch:** attain 3% confirmed area gain and establish whether a qualified structural transformation retains benefit in a fixed physical flow. Conditional Innovus work has a separate **6-hour owner, at most 3 runs, and a 2-hour per-run cap**, with its final 600-second reserve included. The baseline runs first. Geometry, pins, density settings, CTS/routing commands, technology views, and supported seed policy remain fixed. Physical conclusions require post-CTS propagated-clock setup/hold, routed rules and area including inserted cells, and final implementation equivalence. One baseline/winner pair supports only that fixed-flow case; production sign-off and cross-seed generalization are excluded.

Principal risks are synthesis normalization, limited area headroom, structural-proof difficulty, and unqualified physical-flow prerequisites. Phase exits, bounded exploration, and complete failure reporting keep these risks measurable without weakening the contract. Development, native execution, and physical work have separate actual-cost records and proceed in that order; calendar delivery dates await verified course scheduling.

**References.** [1] [secworks SHA256](https://github.com/secworks/sha256). [2] [Cadence Genus product brief](https://www.cadence.com/en_US/home/resources/product-briefs/genus-synthesis-solution-pb.html). [3] [FIST, ASPDAC 2020](https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf). [4] [Attention-Based EDA Tool Parameter Explorer, TCAD 2026](https://www.cse.cuhk.edu.hk/~byu/papers/J159-TCAD2026-HyBO.pdf). [5] [OpenTitan HMAC/SHA-2](https://opentitan.org/book/hw/ip/hmac/doc/theory_of_operation.html). Detailed applicability and provenance: [reference registry](../../references.json). Course format: [verified course requirements](../COURSE_REQUIREMENTS.md).
