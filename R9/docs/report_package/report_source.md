# Equivalence-Checked RTL and Synthesis Co-Optimization of SHA224/SHA256 Under a Fixed Compute Budget

**Shangqi Han | EECS E6693 | R9.1 | October 2026**

## Abstract

This study asks whether a small portfolio of equivalent RTL representations and synthesis recipes improves a strong static baseline for a complete SHA224/SHA256 peripheral. The target is a 1% reduction in source-Liberty leaf-cell area, with 3% as a stretch goal, subject to unchanged external behavior, latency, throughput, and a 1 ns timing contract. Nineteen RTL variants crossed with three recipes describe 57 nominal actions; the native experiment allocates 27 full-trial attempts across baseline, screening, and confirmation. The evaluator separates immutable original RTL from candidate RTL, requires full-top proof of all 33 public output bits, retains failed attempts and costs, and reserves fresh final confirmation. A native negative control exposed an exit-status interpretation defect. The original failed epoch was preserved; an explicitly authorized corrected epoch inherited the original absolute deadlines and received at most two replacement proof-only qualification attempts. {{ABSTRACT_OBSERVATION}} All conclusions concern the selected TT research model; independent numerical RC calibration and production sign-off are outside the established scope.

## 1. Motivation, prior work, and hypotheses

The baseline is an archived secworks-style SHA-2 implementation [1], including its register/bus wrapper rather than only the compression datapath. A synthesis tool can normalize mathematically equivalent RTL into the same mapped circuit; source-level simplification is therefore a hypothesis about implementation, not evidence of improvement. Genus already performs datapath optimization [2]. FIST motivates screening influential choices before spending the remaining budget on refinement [3], while HyBO motivates limited interaction measurements across recipe settings [4]. Their broader design spaces and resource budgets do not forecast this design's gain. OpenTitan's SHA-2 message scheduling provides a structural reference, but its surrounding architecture is different and cannot be transplanted as an assumed-equivalent replacement [5].

{{HISTORY}}

The original project proposal emphasized fixed RTL and three search algorithms. The user authorized the revised RTL/recipe study; this does not establish instructor approval. Random/BO comparison is disabled in R9.1. The contribution is a bounded engineering experiment and its inspectable outcomes, not a claim of general learning-algorithm superiority. We distinguish four hypotheses:

- **H1, mapping diversity:** selected arithmetic, Boolean, and message-window representations produce observable implementation differences under a fixed recipe.
- **H2, constrained area:** an independently proven candidate improves area against the strongest feasible fresh original-RTL recipe while preserving setup and electrical requirements.
- **H3, RTL/recipe interaction:** the effect of a representation depends on the synthesis recipe, so a recipe preference cannot be transferred without measurements.
- **H4, physical retention:** a selected synthesis improvement survives one fixed qualified implementation flow, including added CTS/hold cells and routed setup/hold requirements.

H1 is assessed with mapped artifacts, cell inventories, and actual path evidence; neither a text hash nor a histogram is a connectivity-equivalence proof. H2 requires the independent completion gate. H3 requires actual crossed measurements and does not justify an unobserved factorial extrapolation. H4 remains separate from synthesis success.

## 2. Circuit transformations and correctness obligations

The generator applies exact anchored transformations to four pinned original files: `sha256.v`, `sha256_core.v`, `sha256_w_mem.v`, and `sha256_k_constants.v`. It never replaces the formal golden with a candidate. Four binary choices preserve register-state boundaries. The T1 sum is reassociated from `h + sum1 + ch + w + k` to `(h + sum1) + (ch + w) + k`; the message expansion sum becomes `(d1 + w9) + (d0 + w0)`. Each operation retains 32-bit modular semantics. Reassociation can expose a different adder structure but does not force Genus to retain it. The generator does not introduce a separately designed carry-save architecture.

The Boolean choice rewrites Ch from `(e & f) ^ (~e & g)` to `g ^ (e & (f ^ g))` and Maj from three pairwise products to `(a & b) | (c & (a | b))`. The decoded-selection choice replaces an indexed word read with 16 complete equality decodes, bit masks, and an OR combination. These forms offer concrete hypotheses about selector/logic mapping; they can also be normalized, enlarged, or slowed by technology mapping. Their 16 combinations include the original and the all-same-state combination.

The three additional catalog variants are `rotate16`, `queue`, and `queue_balanced`. `rotate16` reads the window head, advances on each core round, and reinserts the old head during the first 16 rounds before resuming expansion. Let O be the original window, Q the transformed window, t the common round count, and j a word index. The intended relation is `Q[j]=O[(j+t) mod 16]` for t < 16 and `Q[j]=O[j]` thereafter. The t = 16 boundary and core mutual exclusion of `w_init`/`w_next` are obligations, not assumptions about arbitrary standalone W-module inputs. A queue variant instead shifts the expansion work toward the window feedback path, with a deeper sequential correspondence. These transformations may alter muxing and critical-path location, but only measured netlists and reports can establish the effect.

Local differential simulation checks full-wrapper outputs, known SHA224/SHA256 answers, multiblock operation, busy-time preload, previous-digest visibility, reset interruption, overlapping controls, and deterministic randomized bus traffic. {{LOCAL_VALIDATION}} This is finite binary-after-reset evidence, not arbitrary X/Z equivalence. State-transforming candidates require complete-top sequential proof; same-name W registers cannot simply be forced to correspond or removed from comparison.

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

{{QUALIFICATION_RECOVERY}}

The winner is locked before C, independently of final data. Confirmation requires three fresh winner trials and a fresh selected baseline, with all operations terminal, costs final, artifact/input identity consistent, and required proof/setup/electrical checks satisfied. Define B as all comparable fresh selected-baseline areas and W as all comparable fresh winner areas in the new epoch, including screen and final trials. The conservative gain is `g = (min(B) - max(W)) / min(B)`. This is not a confidence interval. An earlier nonpassing comparable baseline/winner attempt remains blocking even if later runs pass. `complete_no_gain` requires the predeclared bounded closure and complete accounting; it establishes neither a confirmed candidate gain nor global optimality.

## 5. Native observations and hypothesis assessment

{{CURRENT_STATUS}}

{{BASELINE_TABLE}}

{{TRIAL_TABLE}}

{{HYPOTHESIS_RESULTS}}

{{FIGURES}}

## 6. Costs, reproducibility, and limitations

{{COSTS}}

Full-trial wall includes admission, transfer, execution, parsing, and cleanup. Native stage wall and CPU are nested measurements; they are not added again to trial or owner wall. The inherited owner clock includes original qualification and repair elapsed time once. Historical Q costs remain separately visible. Missing numeric values stay unknown, and a failed/rejected attempt is not removed from reported coverage or elapsed-time analysis. Every attempt has a durable operation identity and process birth/boot identity, so renaming a receipt cannot create a fresh confirmation.

{{PHYSICAL}}

The conditional physical follow-up has a separate six-hour owner, at most three runs, two hours per run, and an included 600-second reserve. Baseline runs first under a qualified course flow. Geometry, pins, density settings, CTS/routing commands, technology views, and supported seed policy are fixed. A physical claim requires post-CTS propagated-clock setup/hold, routed rules, area including inserted cells, and final implementation equivalence. A single pair establishes only that fixed-flow case. The selected TT model has no established independent numerical RC calibration; it is not a production multicorner sign-off model.

The workload is one SHA-2 peripheral and a deliberately small sampled domain. Native mapping can erase intended RTL distinctions, sequential proof can exhaust its cap, and strict failure retention can prevent confirmation. Such outcomes limit the experiment; they do not justify weakening reset/functional scope or timing. A sampled minimum is not a global optimum. Recipe interactions require measured crossings; a cell histogram cannot establish connectivity or arithmetic topology, and a raw netlist hash alone can change because of names or comments. Critical-path observations must be tied to their actual timing report and cannot establish routed delay.

Reproduction starts from the pinned original, catalog, tool/technology manifests, and the selected frozen epoch. The read-only analysis snapshot preserves trial, baseline/confirmation, mapping-class, and cost CSVs plus an evidence index. The report generator consumes these actual rows and creates plots only when measurements exist. Historic and current epochs remain separate. The course repository and authorized technology content stay private; this report does not publish PDK files, submit coursework, or assert instructor approval of the scope revision.

## 7. Conclusion

{{CONCLUSION}}

## References

[1] secworks, SHA256 reference RTL. https://github.com/secworks/sha256. The experiment uses archived pinned files rather than rolling upstream content.

[2] Cadence, Genus Synthesis Solution product brief. https://www.cadence.com/en_US/home/resources/product-briefs/genus-synthesis-solution-pb.html.

[3] Z. Xie et al., FIST: A Feature-Importance Sampling and Tree-Based Method for Automatic Design Flow Parameter Tuning, ASPDAC 2020. https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf.

[4] D. Luo et al., Attention-Based EDA Tool Parameter Explorer: From Hybrid Parameters to Multi-QoR Metrics, IEEE TCAD 45(2), 691-704, 2026. DOI: 10.1109/TCAD.2025.3590661. Author copy: https://www.cse.cuhk.edu.hk/~byu/papers/J159-TCAD2026-HyBO.pdf.

[5] lowRISC, OpenTitan HMAC/SHA-2 theory of operation. https://opentitan.org/book/hw/ip/hmac/doc/theory_of_operation.html.

[6] Cadence, installed Conformal 21.20 User Guide, Exit Status Codes, `Conformal_User/LEC_debug.html`; read-only excerpt retained in the project validation records.

[7] R9.1 frozen contracts, actual operation receipts, raw reports, and analysis snapshot. {{EVIDENCE_NOTE}}
