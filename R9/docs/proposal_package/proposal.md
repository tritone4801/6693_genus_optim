# Budgeted RTL and Synthesis Co-Optimization with Full-Top Equivalence for SHA224/SHA256

**Shangqi Han · EECS E6693 · Revised proposal, epoch 2 · October 28, 2026**

**Scope and status.** This proposal revises the earlier fixed-RTL Random/BO/runtime-aware BO comparison. The user authorized the revised scope and a bounded qualification repair; instructor approval of the topic change has not been established. Native work is closed: 0.05254% confirmed area gain, below the 1% target; physical qualification failed at import. This proposal records the method and recovery. Earlier proposals, blocked epoch 1, and R7/R8 evidence remain preserved.

## Problem and prior work

Can equivalent RTL representations and synthesis recipes reduce mapped cell area while preserving the complete SHA224/SHA256 interface, latency, throughput, and 1 ns timing contract? The target is **1% reduction against a strong fresh original-RTL baseline**, with **3% as a stretch target**; neither is guaranteed.

The archived secworks design provides arithmetic and message-window structures to study [1]. Genus already optimizes datapaths, so different expressions may converge to the same mapping [2]. FIST motivates screening before refinement [3]; HyBO motivates selected interaction tests [4]. Neither predicts gain in this constrained single-design study. OpenTitan's scheduler is a structural reference, not a drop-in equivalent [5]. The contribution is reproducible circuit-level findings with explicit correctness, cost, and failure limits. General BO-superiority claims and algorithm comparisons are outside the current experiment.

## Method and fixed contract

Four immutable original source files generate four binary choices: compression-sum grouping, message-expansion-sum grouping, Ch/Maj factorization, and message-word selection. Their 16 same-state combinations, plus `rotate16`, `queue`, and `queue_balanced`, cross MMM/MME/HHE recipes: **19 RTL variants and 57 nominal actions**, not 57 measured or distinct circuits. Structural variants require full-top sequential proof because internal state correspondence changes.

The fixed top is `sha256`, with SHA224/256 modes and **all 33 public output bits**. Busy-time preloading, digest snapshots, reset, and transaction timing are preserved. Genus 21.16-s062_1 and Conformal 21.20-s200 use ASAP7 7.5t v28 LVT/TT/NLDM. Constraints retain the 1000 ps clock, 50/20 ps setup/hold uncertainty, 200/0 ps maximum/minimum I/O delay, effective 2.573e-15 F load, and original electrical/cell restrictions. The model remains **`qualified_revised`**: independent numerical RC calibration is not established. Synthesis feasibility is not routed timing or physical sign-off.

Non-original RTL requires original-to-candidate proof; every measured trial requires fresh original-to-final-mapped-netlist proof. A successful RTL precheck is reusable only under identical source, proof-policy, toolchain, and producer identities, retaining its first cost. No asymmetric assumptions, omitted state, unproved cuts, retiming, clock gating, additional Vt, macros, interface trimming, or relaxed constraints are permitted. Finite binary-after-reset simulation supplies preliminary evidence, not full formal or arbitrary four-state equivalence.

## Evaluation and bounded recovery

Qualification uses a positive original reference and a deliberately incorrect public-output control. Epoch 1 remains `blocked_qualification`: its frozen parser rejected the negative control's Conformal exit 16. The installed manual identifies 16 as the NON-EQ-only status bit. The corrected producer requires the full completed comparison, expected public-output mismatch, and no aborted/uncompared points or other error bits; it does not generally accept nonzero exits.

The user explicitly authorized **two replacement Q attempts**, in addition to the two already consumed. Old receipts and costs are retained, not relabeled as corrected-producer successes. Epoch 2 starts fresh comparable PPA evidence and inherits the original clock: **2026-10-28 19:27:41.626549 UTC start**, Q deadline **20:27:41.626549 UTC**, and owner deadline **2026-10-29 03:27:41.626549 UTC**. Recovery waiting consumes that same interval. No deadline reset, automatic retry, or additional PPA slot is authorized.

Original RTL is measured under MMM, MME, and HHE. All need qualified feasible/infeasible observations; the smallest feasible control selects the reference recipe, then runs twice more. Six pilots test four single-factor changes, `rotate16`, and the all-factor variant at that recipe. Measured mapping, area, timing, and proof cost select a bounded same-state factorial with limited recipe crosses, structural refinement, or a predeclared plateau/capability closure. Cell-area and critical-path evidence explain observations; hashes and histograms do not replace equivalence.

| Main native phase | Wall cap | Attempt cap |
|---|---:|---:|
| Qualification | 1 h | 2 prior + 2 authorized replacements |
| Fresh baseline | 1.5 h | 5 complete trials |
| Pilots/refinement | 4 h | 18 including pilots/failures |
| Confirmation | 1.5 h | 3 winner + 1 baseline |

The original **8 hours and 27 complete-trial attempts** remain fixed, separately from development effort. Execution is serial on cadpc12, CPU 0-7. Genus/proof/full-trial caps are 1800/900/3000 seconds; 60-second cleanup and final 600-second owner reserves are included. Failed candidate prechecks consume attempts. Source-Liberty leaf sums define `library_area`; feasibility requires setup WNS >= 0, TNS = 0, complete coverage, and passing applicable electrical checks. Unknown coverage is unresolved; zero slack has no positive margin. All failures, infeasible points, and costs remain visible.

The winner is locked before three fresh winner trials and one selected-baseline trial. Completion requires valid raw evidence, reconciled operations, budgets, and all comparable same-epoch attempts passing. Confirmed gain is

\[
g = \frac{\min A_{\mathrm{baseline}}-\max A_{\mathrm{winner}}}{\min A_{\mathrm{baseline}}}.
\]

This range is not a confidence interval. Earlier nonpassing comparable attempts remain blocking. `complete_no_gain` is a separate predeclared bounded closure, not an optimality claim. A descriptive original/variant by reference/selected-recipe table reports repeat counts and ranges; interaction is N/A for missing/nonqualified cells or identical recipes.

## Commit, stretch, and delivery

**Commit:** implement the reproducible evaluator, perform real qualification and fresh baselines, conduct the bounded investigation, and report all outcomes/costs. Access, qualification, or budget failures yield explicit partial/blocked outcomes. Deliver private source/configuration, retained evidence, figures, reproduction instructions, a report of at most six pages, and presentation notes. No course submission or instructor approval is implied.

**Stretch:** attain 3% confirmed area gain and test retention in a fixed physical flow. The physical flow is **not native-qualified**: baseline run 1 stopped during import with Innovus `TCLCMD-981` on `write_sdc`. Winner and repeat runs remained unrun under the frozen failure-stop rule. The independent owner closed in 278.558 seconds within **6 hours, at most 3 runs, 2 hours/run**, including its 600-second reserve. Fixed technology, geometry, pins, density, CTS/routing settings, and supported seed policy apply. Physical conclusions require propagated-clock setup/hold, route/connectivity checks, inserted-cell area, and original-to-final-implementation proof. One fixed-flow pair is not production sign-off or cross-seed evidence.

Development, inherited main-native time, and conditional physical work have separate records. Exact epoch-2 policy, budget, frozen-contract/owner paths, authorization, and reproduction commands are in the operator guide. The frozen main producer's 187 passing local tests are implementation evidence, not native scientific completion.

**References.** [1] [secworks SHA256](https://github.com/secworks/sha256). [2] [Cadence Genus](https://www.cadence.com/en_US/home/resources/product-briefs/genus-synthesis-solution-pb.html). [3] [FIST, ASPDAC 2020](https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf). [4] [HyBO, TCAD 2026](https://www.cse.cuhk.edu.hk/~byu/papers/J159-TCAD2026-HyBO.pdf). [5] [OpenTitan HMAC/SHA-2](https://opentitan.org/book/hw/ip/hmac/doc/theory_of_operation.html). [Operator guide](../README_REPRODUCIBILITY_R9_1.md); [course requirements](../COURSE_REQUIREMENTS.md); [source registry](../../references.json).
