# Budgeted RTL and Synthesis Co-Optimization with Full-Top Equivalence for SHA224/SHA256

**Shangqi Han · EECS E6693 · R9.2 independent follow-on proposal · October 29, 2026**

**Scope and status.** R9.2 independently investigates round arithmetic and wrapper logic following R9.1, retaining the course toolchain and functional/timing contract. At this dated proposal checkpoint, its native campaign has started; this proposal makes no final confirmed-gain or new physical-success claim. Earlier work remains preserved. Instructor approval of the revised topic has not been established.

## Problem and prior work

Can a small portfolio of equivalent combinational implementations reduce mapped cell area beyond expression-level tuning while preserving the complete SHA224/SHA256 behavior? The objective remains **1% reduction against a strong, freshly measured original-RTL baseline**, with **3% as a stretch target**. Neither improvement is guaranteed.

The archived secworks design exposes shared round arithmetic and bus-wrapper logic [1]. R9.1's limited expression-level headroom motivates preserving sum/carry structure across the round and testing explicit read/write decoding. Genus already optimizes datapaths [2]: explicit carry-save logic may be normalized away or worsen fanout and final carry propagation. FIST motivates bounded screening [3], without predicting this study's gain. The contribution is reproducible circuit-level findings under finite compute. The earlier fixed-RTL Random/BO/runtime-aware BO comparison remains historical context; R9.2 makes no general BO-superiority claim.

## Method and fixed contract

The production domain contains **9 RTL candidates and 27 nominal actions** across MMM/MME/HHE recipes: the independent original, a remeasured R9.1 incumbent, two round carry-save forms, three wrapper forms (flat, banked, one-hot), and two fused-round/wrapper combinations. Actions need not produce distinct circuits. Round variants retain shared T1 sum/carry information, with the fused form carrying it into a/e computations. Wrapper variants change read selection and shared block-write decoding. All changes are combinational: original W storage, register boundaries and cycle behavior remain fixed. Sequential queue/rotate alternatives are outside production.

The fixed top is `sha256`, supporting SHA224/256 and **all 33 public output bits**. Reset, busy-time preloading, digest visibility, latency and throughput are preserved. Genus 21.16-s062_1 and Conformal 21.20-s200 use ASAP7 7.5t v28 LVT/TT/NLDM. Constraints retain the 1000 ps clock, 50/20 ps setup/hold uncertainty, 200/0 ps maximum/minimum I/O delay, effective 2.573e-15 F load, and original electrical/cell restrictions. The model remains **`qualified_revised`**; independent numerical RC calibration is not established. Mapped area is reported as `library_area`, without an unsupported physical-unit conversion.

Non-original RTL requires original-to-candidate equivalence; every measured trial requires fresh original-to-final-mapped-netlist equivalence. An identical qualified RTL precheck may be reused with its original cost retained. The full original stays golden. Relaxed constraints, asymmetric assumptions, omitted state, unproved cuts/blackboxes, retiming, clock gating, additional Vt, macros and interface trimming are excluded.

Current local evidence covers nine complete-top candidates, each with **23 known-answer tests, 9,358 clock cycles, 528 directed wrapper checks**, six reset boundaries and random bus activity. Four CSA candidates each pass 6,678 arithmetic samples. A compiled wrong-carry-shift control produces top/arithmetic mismatches. These reproduced counts differ from the historical guide and establish neither formal equivalence nor PPA.

## Evaluation and independent budget

Original RTL first runs under MMM, MME and HHE, each requiring a qualified feasible/infeasible observation. The smallest feasible control selects the recipe, which runs twice more: **five fresh baseline trials**. Historical areas supply neither the new denominator nor free observations; a weaker reference cannot be selected to enlarge the percentage.

Eight ordered pilots test the incumbent, T1 CSA, flat wrapper, fused-round CSA, banked wrapper, one-hot wrapper, and two fused-round interactions. The first six define minimum screening coverage. After all eight, other-recipe extensions require valid feasible area below the selected-baseline minimum. Deterministic ranking uses observed gain per complete-trial wall time, with at most four extensions per mechanism family and no repeated action. Decision-prefix replay prevents hindsight. Qualification/proof barriers and budget-limited partial work remain distinct from bounded no-gain closure.

| Main native phase | Wall cap | Attempt cap |
|---|---:|---:|
| Qualification | 1 h | 2 proof-only fixtures |
| Fresh baseline | 1.5 h | 5 complete trials |
| Pilots/refinement | 4 h | 18 including pilots/failures |
| Confirmation | 1.5 h | 3 winner + 1 baseline |

R9.2 has a **new independent 8-hour budget and 27 complete-trial attempts**, with no inherited recovery clock or reopened R9.1 owner. Development time is separate. Execution is serial on cadpc12, CPU 0-7, with eight Genus threads. Trial limits and cleanup/final reserves remain fixed. Failed prechecks consume attempts; failures, timeouts, infeasible results and costs remain visible without automatic retry.

Area is independently recomputed from mapped leaf cells and source Liberty values. Feasibility requires setup WNS >= 0, TNS = 0, complete coverage and passing applicable electrical checks. Unknown coverage remains unresolved, and zero slack is not positive timing margin. The winner is locked before three fresh winner trials and one fresh selected-baseline trial. Confirmation also requires all comparable same-epoch attempts to satisfy the strict failure policy. Conservative gain is

\[
g = \frac{\min A_{\mathrm{baseline}}-\max A_{\mathrm{winner}}}{\min A_{\mathrm{baseline}}}.
\]

All comparable fresh baseline/winner areas enter the respective ranges; this is not a confidence interval. A screening improvement is only a selection signal. `complete_no_gain` is a separate predeclared bounded research outcome, not proof of a global optimum or a substitute for blocked/partial work. Results include area versus cumulative wall time, timing/coverage, mechanism/recipe effects, repeat ranges, failed attempts and complete costs.

## Commit, stretch, and schedule

**Commit:** deliver the reproducible generator/evaluator, real qualification and fresh baselines, the bounded circuit-level investigation, retained evidence, and a candid account of achieved or limited results. The sequence is local verification and freeze, qualification/baselines, pilots/refinement, independent confirmation, then final interpretation and packaging. Access, proof, resource or budget limits yield explicit partial/blocked outcomes. No course deadline is inferred from an old example schedule.

**Stretch:** attain 3% confirmed area improvement and test retention in a fixed Innovus flow. Physical work requires actual main completion/quiescence and independently qualified prerequisites. Its separate allowance remains **6 hours, at most 3 runs, 2 hours/run**, baseline first without retry. Geometry/pins derive once from the fresh original baseline and stay fixed across roles. At this proposal checkpoint, SDC-export support is native-unqualified; the earlier import failure is retained. Physical claims require routed setup/hold, route/connectivity/electrical checks, inserted-cell area and original-to-final-implementation proof. A fixed-flow observation is not production sign-off or cross-seed evidence.

Deliverables are private source/configuration and saved evidence, reproduction instructions, figures, a conference-style final report of at most six pages, and an in-class presentation. The repository remains private. Proposal preparation, final delivery and teacher approval are separate facts; no submission or instructor approval is implied.

**References.** [1] [secworks SHA256](https://github.com/secworks/sha256). [2] [Cadence Genus](https://www.cadence.com/en_US/home/resources/product-briefs/genus-synthesis-solution-pb.html). [3] [FIST, ASPDAC 2020](https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf). Course format and provenance follow the preserved [course requirements](../COURSE_REQUIREMENTS.md) and [source registry](../../references.json).
