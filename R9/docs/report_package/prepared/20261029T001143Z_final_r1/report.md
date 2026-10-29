# Equivalence-Checked RTL and Synthesis Co-Optimization of SHA224/SHA256 Under a Fixed Compute Budget

**Shangqi Han | EECS E6693 | R9.1 | October 2026**

## Abstract

**Evidence snapshot: 2026-10-29 00:11:43 UTC. Main owner closed.**

This study asks whether a small portfolio of equivalent RTL representations and synthesis recipes improves a strong static baseline for a complete SHA224/SHA256 peripheral. The target is a 1% reduction in source-Liberty leaf-cell area, with 3% as a stretch goal, subject to unchanged external behavior, latency, throughput, and a 1 ns timing contract. Nineteen RTL variants crossed with three recipes describe 57 nominal actions; the native experiment allocates 27 full-trial attempts across baseline, screening, and confirmation. The evaluator separates immutable original RTL from candidate RTL, requires full-top proof of all 33 public output bits, retains failed attempts and costs, and reserves fresh final confirmation. A native negative control exposed an exit-status interpretation defect. The original failed epoch was preserved; an explicitly authorized corrected epoch inherited the original absolute deadlines and received at most two replacement proof-only qualification attempts. The published result is complete_below_target, with 26 qualified PPA observations. Conservative confirmed gain is 0.0525%. All conclusions concern the selected TT research model; independent numerical RC calibration and production sign-off are outside the established scope.

## 1. Motivation, prior work, and hypotheses

The baseline is an archived secworks-style SHA-2 implementation [1], including its register/bus wrapper rather than only the compression datapath. A synthesis tool can normalize mathematically equivalent RTL into the same mapped circuit; source-level simplification is therefore a hypothesis about implementation, not evidence of improvement. Genus already performs datapath optimization [2]. FIST motivates screening influential choices before spending the remaining budget on refinement [3], while HyBO motivates limited interaction measurements across recipe settings [4]. Their broader design spaces and resource budgets do not forecast this design's gain. OpenTitan's SHA-2 message scheduling provides a structural reference, but its surrounding architecture is different and cannot be transplanted as an assumed-equivalent replacement [5].

The archived R8 fixed-RTL campaign reported confirmation areas (random: 1,304.2539; bo: 1,304.2539; cost_aware: 1,304.2539) in library_area. It did not establish multiseed statistical superiority. Those observations are historical context, with no free baseline or candidate measurements carried into R9.1.

The original project proposal emphasized fixed RTL and three search algorithms. The user authorized the revised RTL/recipe study; this does not establish instructor approval. Random/BO comparison is disabled in R9.1. The contribution is a bounded engineering experiment and its inspectable outcomes, not a claim of general learning-algorithm superiority. We distinguish four hypotheses:

- **H1, mapping diversity:** selected arithmetic, Boolean, and message-window representations produce observable implementation differences under a fixed recipe.
- **H2, constrained area:** an independently proven candidate improves area against the strongest feasible fresh original-RTL recipe while preserving setup and electrical requirements.
- **H3, RTL/recipe interaction:** the effect of a representation depends on the synthesis recipe, so a recipe preference cannot be transferred without measurements.
- **H4, physical retention:** a selected synthesis improvement survives one fixed qualified implementation flow, including added CTS/hold cells and routed setup/hold requirements.

H1 is assessed with mapped artifacts, cell inventories, and actual path evidence; neither a text hash nor a histogram is a connectivity-equivalence proof. H2 requires the independent completion gate. H3 requires actual crossed measurements and does not justify an unobserved factorial extrapolation. H4 remains separate from synthesis success.

## 2. Circuit transformations and correctness obligations

The generator applies exact anchored transformations to four pinned original files: `sha256.v`, `sha256_core.v`, `sha256_w_mem.v`, and `sha256_k_constants.v`. It never replaces the formal golden with a candidate. Four binary choices preserve register-state boundaries. The T1 sum is reassociated from `h + sum1 + ch + w + k` to `(h + sum1) + (ch + w) + k`; the message expansion sum becomes `(d1 + w9) + (d0 + w0)`. Each operation retains 32-bit modular semantics. Reassociation can expose a different adder structure but does not force Genus to retain it. The generator does not introduce a separately designed carry-save architecture.

The Boolean choice rewrites Ch from `(e & f) ^ (~e & g)` to `g ^ (e & (f ^ g))` and Maj from three pairwise products to `(a & b) | (c & (a | b))`. The decoded-selection choice replaces an indexed word read with 16 complete equality decodes, bit masks, and an OR combination. These forms offer concrete hypotheses about selector/logic mapping; they can also be normalized, enlarged, or slowed by technology mapping. Their 16 combinations include the original and the all-same-state combination.

The three additional catalog variants are `rotate16`, `queue`, and `queue_balanced`. `rotate16` reads the window head, advances on each core round, and reinserts the old head during the first 16 rounds before resuming expansion. Let O be the original window, Q the transformed window, t the common round count, and j a word index. The intended relation is `Q[j] = O[(j+t) mod 16]` for t < 16 and `Q[j] = O[j]` thereafter. The t = 16 boundary and core mutual exclusion of `w_init`/`w_next` are obligations, not assumptions about arbitrary standalone W-module inputs. A queue variant instead shifts the expansion work toward the window feedback path, with a deeper sequential correspondence. These transformations may alter muxing and critical-path location, but only measured netlists and reports can establish the effect.

Local differential simulation checks full-wrapper outputs, known SHA224/SHA256 answers, multiblock operation, busy-time preload, previous-digest visibility, reset interruption, overlapping controls, and deterministic randomized bus traffic. The preserved rotate16 production test records 6,742 cycles and 13 known answers, including 3,742 rotating-state checks, 2,999 aligned-state checks, and 65 boundary checks. A deliberately wrong t=16 boundary is detected. The local relation monitor supports the transformation rationale but does not replace native sequential equivalence. This is finite binary-after-reset evidence, not arbitrary X/Z equivalence. State-transforming candidates require complete-top sequential proof; same-name W registers cannot simply be forced to correspond or removed from comparison.

## 3. Fixed experimental contract and measurement

The fixed top is `sha256`, with SHA224 and SHA256 modes, 32 read-data output bits and the public error bit. Wrapper behavior, reset semantics, external latency, and throughput are preserved. All candidates use the original golden for RTL precheck and the original golden against their own final mapped netlist. Successful RTL prechecks can be cached only under exact source, producer, toolchain, and proof-policy identities, with first cost retained. Final mapped proof is fresh for every measured trial. No unproved cuts, functional blackboxes, dropped public outputs, or new asymmetric reset/case/input assumptions are allowed.

The observed tools are Genus 21.16-s062_1 and Conformal 21.20-s200. The selected technology is ASAP7 7.5t v28 LVT/TT/NLDM, model `ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1`, with status `qualified_revised`. The clock is 1000 ps; setup/hold uncertainty is 50/20 ps; I/O maximum/minimum delay is 200/0 ps; effective output load is 2.573e-15 F. Existing slew/electrical constraints, units, scaling, and cell restrictions remain fixed. Clock gating, retiming, added Vt choices, macros, interface trimming, and relaxed constraints are excluded. The actual Tcl/constraint semantics and generated SDC are bound, rather than relying on the model's name.

The objective is the sum of source-Liberty areas over mapped leaf instances, in `library_area`. The parser retains the leaf table and independently recomputes that sum. A feasible observation requires WNS >= 0, TNS = 0, no setup violations, complete timing/electrical coverage, and passing applicable electrical rules. WNS = 0 passes this contract without positive margin. Unknown coverage is not zero violations; a valid infeasible point is distinct from a parser error, proof unknown, timeout, or incomplete operation. Synthesis hold uncertainty does not establish post-CTS hold closure.

The recipes MMM, MME, and HHE specify generic/map/optimization effort as medium/medium/medium, medium/medium/extreme, and high/high/extreme. Each starts from fresh RTL, with no incremental passes, retiming, or clock gating. Original RTL is measured once under each recipe; the minimum feasible original area selects the baseline recipe, then that recipe receives two more baseline-phase trials. All three controls must have qualified feasible or infeasible evidence. A missing strong control cannot be silently replaced with a weaker denominator.

## 4. Bounded experiment and qualification recovery

The initial pilot comprises `bool_factored`, `t1_balanced`, `w_balanced`, `w_decoded`, `rotate16`, and `all_same_state`, using the chosen baseline recipe. Observed mapping, timing, proof cost, and area determine whether the remaining E budget fills selected same-state combinations and recipe crosses, concentrates on qualified structural transformations, or closes a predeclared bounded study. Navigation hints are not statistical significance or feasibility thresholds. A partial table remains partial; an unmeasured action has no assigned area or feasibility.

| Phase | Wall-time cap | Complete-trial allowance |
|---|---:|---:|
| Q resources/proof | 1 h | Two original proof fixtures; at most two authorized replacements |
| B original baseline | 1.5 h | 5 |
| E pilot/refinement | 4 h | 18, including six pilots and failed prechecks |
| C independent confirmation | 1.5 h | 3 winner + 1 baseline |

The main owner has an eight-hour absolute envelope, one native job, CPU affinity 0-7, eight Genus threads, and the bound Conformal thread settings. Synthesis, aggregate proof, and full-trial caps are 1800, 900, and 3000 seconds; trial cleanup is 60 seconds and the final owner reserve is 600 seconds, both included. The earliest child, phase, or owner deadline governs. Development effort is separate, and candidate proof failures still consume an attempt. There are no automatic retries or renewed clocks.

The original positive fixture passed all public outputs. Its deliberately wrong public error fixture produced exactly one NON-EQ point (/error), 1,844 equivalent points, zero aborted or uncompared points, and the complete-proof marker, but returned exit 16. The original runner treated every nonzero exit as an execution error, so qualification blocked. The installed Conformal 21.20 manual [6] defines exit 16 as the NON-EQ bit alone. The corrected parser accepts that code only for the predeclared negative fixture after full scope, completion, timeout, cleanup, and diagnostic checks; it never turns a mismatch into equivalence. Original failed receipts and the frozen producer remain unchanged. A separately authorized epoch starts its comparable PPA cohort at zero, with two replacement Q attempts in addition to the two retained attempts. The main deadline remains 2026-10-29 03:27:41 UTC, and the Q deadline remains 2026-10-28 20:27:41 UTC. The 5/18/4 PPA caps remain unchanged. This snapshot records 2 accepted replacement fixtures.

The winner is locked before C, independently of final data. Confirmation requires three fresh winner trials and a fresh selected baseline, with all operations terminal, costs final, artifact/input identity consistent, and required proof/setup/electrical checks satisfied. Define B as all comparable fresh selected-baseline areas and W as all comparable fresh winner areas in the new epoch, including screen and final trials. The conservative gain is `g = (min(B) - max(W)) / min(B)`. This is not a confidence interval. An earlier nonpassing comparable baseline/winner attempt remains blocking even if later runs pass. `complete_no_gain` requires the predeclared bounded closure and complete accounting; it establishes neither a confirmed candidate gain nor global optimality.

## 5. Native observations and hypothesis assessment

The snapshot at 2026-10-29 00:11:43 UTC records 29 current-epoch attempts and 2 preserved historical qualification attempts. The current cohort contains 2/2 accepted proof-only controls, 27 complete-trial records (27 admitted), 26 qualified PPA observations (26 feasible), and 0 pending operations. The recorded campaign status is `complete_below_target`.

**Table 1. Fresh original-RTL controls and any confirmation repeats.** F/I/X/P denotes feasible/infeasible/nonqualified-terminal/pending counts. Areas and minimum WNS below use feasible accepted receipts only.

| Recipe | F/I/X/P | Area range | Min WNS (ps) |
| --- | --- | --- | --- |
| MMM | 1/0/0/0 | 1,305.0850 | 0.00 |
| MME | 4/0/0/0 | 1,304.2539 | 0.00 |
| HHE | 1/0/0/0 | 1,311.1502 | 0.00 |

**Table 2. Candidate coverage, including unsuccessful attempts.** The full per-attempt table remains in the accompanying CSV. F/I/X/P has the same meaning as Table 1.

| Variant / recipe | F/I/X/P | Area range | Min WNS (ps) |
| --- | --- | --- | --- |
| adds_balanced / MME | 1/0/0/0 | 1,305.2891 | 0.30 |
| all_same_state / MME | 1/0/0/0 | 1,304.9100 | 0.00 |
| bool_decoded / MME | 1/0/0/0 | 1,304.0352 | 0.00 |
| bool_factored / MME | 1/0/0/0 | 1,305.0266 | 0.00 |
| bool_t1 / MME | 1/0/0/0 | 1,316.9239 | 0.40 |
| bool_w / MME | 1/0/0/0 | 1,303.8311 | 0.10 |
| combo_t0_w1_b0_d1 / MME | 1/0/0/0 | 1,304.9829 | 0.00 |
| combo_t0_w1_b1_d1 / MME | 1/0/0/0 | 1,305.0995 | 0.00 |
| combo_t1_w0_b1_d1 / HHE | 1/0/0/0 | 1,313.4393 | 0.30 |
| combo_t1_w0_b1_d1 / MME | 4/0/0/0 | 1,303.5686 | 0.30 |
| combo_t1_w0_b1_d1 / MMM | 1/0/0/0 | 1,303.8019 | 0.00 |
| combo_t1_w1_b0_d1 / MME | 1/0/0/0 | 1,303.8311 | 0.10 |
| combo_t1_w1_b1_d0 / MME | 1/0/0/0 | 1,304.9975 | 0.00 |
| decoded_t1 / MME | 1/0/0/0 | 1,305.5661 | 0.00 |
| rotate16 / MME | 0/0/1/0 | not measured | unknown |
| t1_balanced / MME | 1/0/0/0 | 1,304.4434 | 0.00 |
| w_balanced / MME | 1/0/0/0 | 1,304.6621 | 0.00 |
| w_decoded / MME | 1/0/0/0 | 1,303.6707 | 0.20 |

Retained nonqualified terminal attempts: tool_error (1).

H1 has 26 accepted mapped artifacts, with 26 raw-byte identities, 20 comment-stripped text classes, and 20 cell-histogram classes. These are mapping diagnostics; causal topology claims require the bound cell/path reports.

In original-RTL controls B01/MMM and B02/MME, only final optimization effort changes. MME reduces area by 0.83106 library_area. A traced K[5] cone combines AND2x2 plus NAND4xp25 into one NAND5xp2 with the same five inputs, saving 0.07290; all 397 other constant-module instances retain identical types and port connections. Wrapper area and the 1,806 flip-flop count are unchanged. This local connectivity evidence explains part of the total change, not the remaining core redistribution or a confirmed gain.

Pilot E01/bool_factored under MME is larger than B02: 1305.02664 versus 1304.25390 (+0.77274, +0.05925%). Both use 32 directly connected AO22 Ch cells and 32 MAJx2 majority cells; traced bit 9 retains the same Boolean cell forms with a different inverter drive variant of equal area. Most net area increase lies in the remapped constant decoder, whose RTL is unchanged. The reported worst endpoint moves from e_reg[31] to a_reg[31], with zero slack in both; 935.0/935.2 ps required times reflect different setup arcs. This single feasible pilot supplies no area benefit, causal attribution, or final confirmation.

Under MME, E02/t1_balanced increases area by 0.18954 (0.01453%); E03/w_balanced increases area by 0.40824 (0.03130%) versus B02, with 1,806 flip-flops unchanged. Traced low-bit connections pair h+Ch in E02 and w9+w0 in E03, so the rewritten parentheses are not preserved literally in these local cones. These partial observations show synthesis reassociation, not identical complete 32-bit adder trees or causal area attribution. They establish no area benefit or final confirmation.

E13 combines T1 reassociation, Boolean factoring and decoded reading at MME. Its screening area is 1303.56864, saving 0.58320 in core logic and 0.10206 in constants against B02. Wrapper connections and 1,806 DFFs remain unchanged. The limiting W[1][8]-to-a[31] path enters a sum-only FA using W[1][19], W[1][4] and an inverted W[1][8], then connects through XOR/XNOR expansion logic; slack is 0.3 ps. This bounded trace neither reconstructs the full adder nor causally attributes the area reduction. Independent confirmation remains separate.

On the same E13 sources, MMM adds 0.23328 core area relative to MME, with unchanged wrapper and constants area. HHE maps that candidate to 1313.43930 area and 8510 leaves, retaining 1,806 DFFs but flattening the hierarchy. Its top-module area bucket cannot be interpreted as the external wrapper alone. These adaptive recipe observations show that greater effort does not guarantee smaller area; they establish no statistical advantage.

The rotate16 candidate failed the frozen RTL precheck: Conformal reported 576 non-equivalent internal state bits (512 W-memory, 32 a, and 32 e). Although all 33 primary outputs compared equivalent, these conditional results do not establish full-top sequential equivalence while internal obligations fail. This evidence does not establish an external behavioral counterexample. Synthesis was not run; the failed attempt retained its 59.098-second cost.

H2: The published completion gate confirms `combo_t1_w0_b1_d1` / `MME` against original / `MME`. Across every comparable new-epoch attempt, min(B) = 1,304.2539 and max(W) = 1,303.5686 library_area; conservative gain = 0.0525%. The 1% target is not met; the 3% stretch is not met. The gate includes fresh final 3+1 trials and earlier comparable repeats. This is not a confidence interval.

H3 has actual candidate recipe crossings for combo_t1_w0_b1_d1 (HHE, MME, MMM). The reported ranges are descriptive; interaction direction must be judged alongside matched original controls.

**Descriptive RTL × recipe attribution.** Each cell is median library_area [min, max]; F/I/X/P counts all feasible/infeasible/nonqualified-terminal/pending attempts. Use every non-diagnostic current-epoch attempt at the exact RTL/recipe identity, across B/E/C; a missing cell, mixed identity, or any nonfeasible attempt makes its numerical summary N/A. These adaptive, unequal repeats are not a confidence interval or a causal factorial experiment.

| RTL | Reference: MME | Selected: MME |
|---|---|---|
| Original | 1304.25390 [1304.25390, 1304.25390]; 4/0/0/0 | 1304.25390 [1304.25390, 1304.25390]; 4/0/0/0 |
| combo_t1_w0_b1_d1 | 1303.56864 [1303.56864, 1303.56864]; 4/0/0/0 | 1303.56864 [1303.56864, 1303.56864]; 4/0/0/0 |

Interaction I: N/A. It requires distinct reference and selected recipes, all four cells valid, and matching source/recipe identities across the corresponding rows/columns.



![Figure 1. Discovery trajectory from actual end times, including the inherited qualification and repair interval. A sampled minimum is provisional, not the conservative min-baseline/max-winner confirmation statistic. Red ticks retain nonqualified attempts.](figures/area_elapsed.png)

![Figure 2. Measured RTL/recipe coverage. Shaded cells report the median area of accepted feasible runs (when any), then F/I/X/P counts including every current-epoch non-diagnostic attempt. A dash is unmeasured, not zero. Pending/nonqualified/infeasible status takes visual precedence over feasible observations in a mixed cell. The 19 × 3 catalog is nominal coverage, not 57 completed circuits.](figures/research/figure_2_coverage.png)

![Figure 3. Confirmed mapped-cell area difference. The saved minimum-area comparable baseline (r9_8e264167d86f_B_02) and maximum-area comparable winner (r9_8e264167d86f_C_01) are used, with lexical run-ID tie breaking. Eight largest absolute cell-type contributions plus the residual sum to -0.68526 library_area. Bars describe mapped area by cell type; they do not prove topology or causation.](figures/research/figure_3_cell_area_delta.png)

The published completion gate confirms `combo_t1_w0_b1_d1` / `MME` against original / `MME`. Across every comparable new-epoch attempt, min(B) = 1,304.2539 and max(W) = 1,303.5686 library_area; conservative gain = 0.0525%. The 1% target is not met; the 3% stretch is not met. The gate includes fresh final 3+1 trials and earlier comparable repeats. This is not a confidence interval.

## 6. Costs, reproducibility, and limitations

**Table 3. Observed wall costs; rows must not be summed.**

| Scope | Status | Wall |
| --- | --- | --- |
| development | pre_native_subtotal_only | 1,240.6 s observed |
| qualification | terminal | 1,241.4 s |
| baseline | terminal | 2,594.9 s |
| candidate | terminal | 9,455.2 s |
| confirmation | terminal | 2,340.8 s |
| physical | physical_unqualified | 278.6 s |
| qualification (old, nested) | blocked_qualification_preserved | 714.2 s |
| owner | closed | 15,632.6 s |

Owner-level native and CPU totals are 13,483.6 s and 7,263.4 CPU-s. Known nested subtotals are 13,483.6 s and 7,263.4 CPU-s; a known subtotal is not a final total when any attempt remains unknown.

Full-trial wall includes admission, transfer, execution, parsing, and cleanup. Native stage wall and CPU are nested measurements; they are not added again to trial or owner wall. The inherited owner clock includes original qualification and repair elapsed time once. Historical Q costs remain separately visible. Missing numeric values stay unknown, and a failed/rejected attempt is not removed from reported coverage or elapsed-time analysis. Every attempt has a durable operation identity and process birth/boot identity, so renaming a receipt cannot create a fresh confirmation.

H4 saved status is `physical_unqualified`; retention is not qualified by the saved comparison gate.

| Attempt / role | library_area | Cell coord. area | Core area | Die area |
| --- | --- | --- | --- | --- |
| physical_01_baseline_pilot / Baseline pilot | unknown | unknown | unknown | unknown |

| Attempt | Route setup/hold (ps) | DRC/connectivity | Final LEC | Status |
| --- | --- | --- | --- | --- |
| physical_01_baseline_pilot | unknown/unknown | unknown/unknown | unknown | unqualified; tool_error |

Coordinate areas use the bound 4× LEF coordinate space; they are separate from library_area. Unknown remains unknown. The baseline pilot stopped during import: the installed Stylus interface rejected the positional SDC output argument to `write_sdc` (TCLCMD-981, exit 1). Placement, CTS, routing and final LEC were not reached. The frozen failure-stop rule closed the physical study after this attempt; H4 remains unassessed. Exact baseline/winner synthesis-input pairing is unavailable, so Figure 4 is omitted.

The physical scope is LVT/TT with no independent numerical RC calibration or production sign-off. One winner observation and a baseline repeat do not establish a statistical distribution; fixed core/die geometry supports no die-shrink claim.

The conditional physical follow-up has a separate six-hour owner, at most three runs, two hours per run, and an included 600-second reserve. Baseline runs first under a qualified course flow. Geometry, pins, density settings, CTS/routing commands, technology views, and supported seed policy are fixed. A physical claim requires post-CTS propagated-clock setup/hold, routed rules, area including inserted cells, and final implementation equivalence. A single pair establishes only that fixed-flow case. The selected TT model has no established independent numerical RC calibration; it is not a production multicorner sign-off model.

The workload is one SHA-2 peripheral and a deliberately small sampled domain. Native mapping can erase intended RTL distinctions, sequential proof can exhaust its cap, and strict failure retention can prevent confirmation. Such outcomes limit the experiment; they do not justify weakening reset/functional scope or timing. A sampled minimum is not a global optimum. Recipe interactions require measured crossings; a cell histogram cannot establish connectivity or arithmetic topology, and a raw netlist hash alone can change because of names or comments. Critical-path observations must be tied to their actual timing report and cannot establish routed delay.

Reproduction starts from the pinned original, catalog, tool/technology manifests, and the selected frozen epoch. The read-only analysis snapshot preserves trial, baseline/confirmation, mapping-class, and cost CSVs plus an evidence index. The report generator consumes these actual rows and creates plots only when measurements exist. Historic and current epochs remain separate. The course repository and authorized technology content stay private; this report does not publish PDK files, submit coursework, or assert instructor approval of the scope revision.

## 7. Conclusion

The published completion gate confirms `combo_t1_w0_b1_d1` / `MME` against original / `MME`. Across every comparable new-epoch attempt, min(B) = 1,304.2539 and max(W) = 1,303.5686 library_area; conservative gain = 0.0525%. The 1% target is not met; the 3% stretch is not met. The gate includes fresh final 3+1 trials and earlier comparable repeats. This is not a confidence interval. The outcome is limited to this full peripheral, sampled action set, fixed tools, and selected TT model.

## References

[1] secworks, SHA256 reference RTL. https://github.com/secworks/sha256. The experiment uses archived pinned files rather than rolling upstream content.

[2] Cadence, Genus Synthesis Solution product brief. https://www.cadence.com/en_US/home/resources/product-briefs/genus-synthesis-solution-pb.html.

[3] Z. Xie et al., FIST: A Feature-Importance Sampling and Tree-Based Method for Automatic Design Flow Parameter Tuning, ASPDAC 2020. https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf.

[4] D. Luo et al., Attention-Based EDA Tool Parameter Explorer: From Hybrid Parameters to Multi-QoR Metrics, IEEE TCAD 45(2), 691-704, 2026. DOI: 10.1109/TCAD.2025.3590661. Author copy: https://www.cse.cuhk.edu.hk/~byu/papers/J159-TCAD2026-HyBO.pdf.

[5] lowRISC, OpenTitan HMAC/SHA-2 theory of operation. https://opentitan.org/book/hw/ip/hmac/doc/theory_of_operation.html.

[6] Cadence, installed Conformal 21.20 User Guide, Exit Status Codes, `Conformal_User/LEC_debug.html`; read-only excerpt retained in the project validation records.

[7] R9.1 frozen contracts, actual operation receipts, raw reports, and analysis snapshot. Epoch `r9_1_epoch2`; snapshot `20261029T001143.079879Z`; source data and input bindings accompany this report.
