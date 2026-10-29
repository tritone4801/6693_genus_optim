## 1. SHA-256 RTL and synthesis co-optimization

This presentation records the named closed research snapshot. Published main outcome: complete_below_target. Physical: physical unqualified. A closed presentation does not upgrade a partial or failed scientific outcome. Immutable snapshot: R9/results/epoch2/analysis/20261029T001143.079879Z. 5/5 baselines; 18/18 screen attempts; 4/4 confirmations. Recipe: MME. 2 new Q diagnostic fixtures are accepted. 2 historical Q attempts and their original classifications remain in the inherited owner accounting. Candidate attempts: 18. Confirmation attempts: 4. The saved decision governs the scientific claim. The 1% and 3% figures are predeclared targets.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/docs/COURSE_REQUIREMENTS.md, R9/config/r9_1_policy_epoch2.json, R9/CODEX_EXECUTION_GUIDE_ZH.md, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 2. The fixed design and measurement contract

The top module exposes a 32-bit read_data bus and one error bit. Proof must cover all 33 public output bits, including native evidence for any constant output. Wrapper behavior includes busy/preload handling and digest snapshot timing. The actual fixed constraints include a 1000 ps period, 50 ps setup uncertainty, 20 ps hold uncertainty, and 200 ps maximum and 0 ps minimum I/O delay. Preserve the effective load and all existing constraints. Area is the sum of individual mapped leaf-cell areas in source-Liberty units. It is not a geometric postroute area claim. Model status remains qualified_revised, with independent numerical RC calibration unresolved.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/golden/sha256.v, R9/config/r9_1_policy_epoch2.json, R9/native/adapter.py, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 3. R8 history and the new R9 experiment

Keep historical observations separate from current claims. The guidance documents an archived text-identity result for HME and MME. It motivates the selected baseline recipe set, but it does not guarantee that fresh runs will map identically. Raw hashes identify exact files. Comment-stripped text and cell histograms help diagnose mapping diversity and do not replace LEC. The prior Random/BO comparison is outside the current R9.1 experiment and remains disabled. Epoch1 Q history remains separate from epoch2 qualification and never counts as a new baseline. The original negative result remains tool_error in historical records, while the corrected epoch2 negative has the expected non-equivalence with normal completion.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/CODEX_EXECUTION_GUIDE_ZH.md sections 6 and 11, R9/native/README.md, R9/tests/test_native_adapter.py, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 4. RTL representations under test

The four binary same-state choices define 16 combinations including original. The separate R9.1 catalog contains 19 named RTL variants and three recipes, giving 57 nominal actions. Nominal actions are not necessarily distinct mapped circuits. Generator anchors operate on exact source bytes. Addition reassociation remains modulo 2^32. The decoded read has a complete binary decode rather than a don't-care assumption. Local differential simulation checks binary inputs after reset. It does not establish four-state X equivalence or replace native full-top sequential proof. The qualification registry records local checks separately from native proof and admission. The six-point pilot consumes the first six of at most eighteen screen attempts. Actual mapping/proof results choose factor-table completion, structural follow-up or bounded closure. Candidate evidence in this snapshot: 17 accepted measured trials.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/rtl_tools/generate.py, R9/config/action_catalog_r9_1.json, R9/config/candidate_qualifications_r9_1.json, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 5. rotate16 changes the W-state correspondence

O denotes the original schedule register array and Q the rotate16 candidate at the sampled round boundary. The relation monitor checks all sixteen words, counter correspondence, W output correspondence and the round-16 boundary. During the first sixteen rounds, the candidate sends Q[0] to the core and rotates the consumed word to the tail. From round sixteen, the state arrays align and the candidate appends the newly generated schedule word. Core protocol mutual exclusion of init and next matters. The candidate does not claim equivalence for arbitrary standalone W-memory inputs. Finite local regression supports implementation testing, while native full-top sequential proof remains the admission requirement. The actual saved rotate16 attempt is r9_8e264167d86f_E_05, classified tool_error. Complete wall cost: 59.098 s. The state relation shown here is the intended relation, not a native proof success. Equivalent public output comparison points cannot override failed internal obligations, and an internal mismatch alone does not establish an external behavioral counterexample. No retry or weakened proof policy follows. The rotate16 candidate failed the frozen RTL precheck: Conformal reported 576 non-equivalent internal state bits (512 W-memory, 32 a, and 32 e). Although all 33 primary outputs compared equivalent, these conditional results do not establish full-top sequential equivalence while internal obligations fail. This evidence does not establish an external behavioral counterexample. Synthesis was not run; the failed attempt retained its 59.098-second cost.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/tests/rotate16_relation_monitor.vh, R9/rtl_tools/generate.py, R9/validation/rotate16_production_20261028/production_report.json, R9/results/epoch2/analysis/20261029T001143.079879Z/trial_results.csv, R9/validation/rotate16_native_precheck_failure_20261028.md, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 6. Independent source binding and proof

Both source roles travel independently in each native payload. The source order, byte identities, technology inputs, producer code, SDC policy and proof policy form the content binding. Non-original candidates require an RTL precheck. A previously successful precheck can only be reused with the full exact identity, but the present worker performs a fresh precheck for non-original candidates. Final LEC always reruns from the original golden to the current mapped netlist. No user cuts, blackboxes or asymmetric reset assumptions are permitted. The negative qualification fixture flips the error output. Its expected mismatch only qualifies the flow if the real proof process terminates normally. Any timeout, unknown state or failed evidence replay remains recorded. In epoch2 the two fresh replacement fixtures passed diagnostic qualification. The observable negative fixture still has proof status fail with normal completion, native exit16, and the exact reviewed completion basis. This is evidence that the checker rejected the intended mismatch, never evidence of equivalent negative RTL.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/native/adapter.py, R9/native/worker.py, R9/protocol/completion.py, R9/tools/r9_freeze.py, R9/results/epoch2/trials/r9_8e264167d86f_Q_proof_01.json, R9/results/epoch2/trials/r9_8e264167d86f_Q_proof_02.json, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 7. Fresh original-RTL baseline observations

The table is generated directly from the named snapshot trial_results.csv and mapping_classes.csv. Missing values remain unknown. Full trial wall includes transport, parsing and proof and is not Genus-only runtime. A zero setup WNS is feasible without positive measured margin. The selection lock uses B01/B02/B03 and then two fresh MME repeats. The fresh baseline phase has 5 accepted trials at this snapshot. No candidate gain follows from control selection.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/results/epoch2/analysis/20261029T001143.079879Z/trial_results.csv, R9/results/epoch2/analysis/20261029T001143.079879Z/mapping_classes.csv, R9/config/recipes.json, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 8. Same-state RTL combinations under MME

Every cell includes all attempted current-epoch observations at its exact RTL and recipe identity, across B/E/C. A pending or nonfeasible attempt makes the numeric cell N/A. The adaptive repeats are unequal and do not establish statistical significance. This table covers the sixteen same-state combinations only. Rotate16 remains separate, and queue variants may remain unmeasured. A smaller screening area is not an independently confirmed result.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/results/epoch2/analysis/20261029T001143.079879Z/trial_results.csv, R9/config/action_catalog_r9_1.json, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 9. MME changes a small part of the mapped logic

Sources bind exactly to accepted B01/B02 in this snapshot. Generic/map effort stays medium; only final optimization changes. The fixed mechanism memo and its observation record show exactly two removed cells (AND2x2 and NAND4xp25) and one added NAND5xp2, with all 397 shared instances preserving type and named ports. Removed area 0.08748 + 0.08748 and added area 0.10206 explain the 0.07290 constants reduction. The remaining 0.75816 core reduction is not individually traced. DFF count is unchanged. Both worst paths end at core/e_reg_reg[31]/D and report 935 ps required/data path with zero slack. MMM launches at W-memory bit [14][19]; MME launches at mapped counter [3] through constant selection. This is a changed limiting launch cone, not a causal timing improvement or a proven one-to-one resize trace. Synthesis state sharing means mapped counter names do not imply an original RTL cross-wire. This single control comparison does not establish candidate gain or repeat variation.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/docs/OBSERVED_MECHANISMS_R9_1.md, R9/docs/mechanism_data/B01_B02_observations.json, R9/runs/remote/r9_8e264167d86f_B_01_trial/leaf_areas.json, R9/runs/remote/r9_8e264167d86f_B_01_trial/native/final.v, R9/runs/remote/r9_8e264167d86f_B_01_trial/native/setup_worst.rpt, R9/runs/remote/r9_8e264167d86f_B_02_trial/leaf_areas.json, R9/runs/remote/r9_8e264167d86f_B_02_trial/native/final.v, R9/runs/remote/r9_8e264167d86f_B_02_trial/native/setup_worst.rpt, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 10. Observed RTL and recipe sensitivity

Areas are median source-Liberty leaf-cell sums. Counts include every comparable B/E/C attempt. The strongest selected fresh original recipe remains the headline denominator, rather than a weaker recipe chosen after seeing results. A candidate recipe cross is a screening observation, and final confirmation is a separate gate. A pending confirmation temporarily makes that exact cell N/A. Four-cell interaction is N/A when the locked reference and selected recipes coincide. Mapped hierarchy may differ between recipes, so module-name area buckets do not automatically correspond.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/results/epoch2/analysis/20261029T001143.079879Z/trial_results.csv, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 11. Confirmation and the conservative gain rule

The minimum baseline and maximum winner areas deliberately use the conservative ends of the observed comparable repeat set. This min-max rule is not a statistical confidence interval. The set includes earlier comparable fresh trials and the required final confirmation trials. The completion gate checks lifecycle, artifacts, costs, identity, timing and proof before computing the gain. A no-gain outcome can close a predeclared bounded study without inventing a winner, but it cannot claim confirmed improvement. The targets remain 1% and 3%, and missing confirmation stays partial or unconfirmed. Published completion binds {"recipe_id": "MME", "recipe_sha256": "09f97831b8b3aa4e369c935df00894018bafebb762cae688f32e40032b265362", "sources_sha256": "686238797e142285f8ed3f3398a7f904fd337020eb40d69ab3a9be680c9b0cd9", "variant_id": "combo_t1_w0_b1_d1"}. The min/max statistic includes all comparable repeats and is not a confidence interval.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/protocol/completion.py, R9/config/r9_1_policy_epoch2.json, R9/CODEX_EXECUTION_GUIDE_ZH.md section 9, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json

## 12. Physical baseline qualification stopped at import

H4 saved status is `physical_unqualified`; retention is not qualified by the saved comparison gate. The 1 actual physical attempt(s) produced no qualified postroute measurement. Area, timing, DRC and connectivity values remain unknown.

Coordinate areas use the bound 4× LEF coordinate space; they are separate from library_area. Unknown remains unknown. The baseline pilot stopped during import: the installed Stylus interface rejected the positional SDC output argument to `write_sdc` (TCLCMD-981, exit 1). Placement, CTS, routing and final LEC were not reached. The frozen failure-stop rule closed the physical study after this attempt; H4 remains unassessed. No qualified baseline/winner postroute pair is available, so Figure 4 is omitted.

The physical scope is LVT/TT with no independent numerical RC calibration or production sign-off. This scope does not establish a cross-seed statistical distribution; fixed core/die geometry supports no die-shrink claim. All displayed physical rows come from the exact bound physical snapshot. Unknown, failed or synthetic observations never become zero. The saved physical comparison gate, terminal disposition, costs and exact synthesis-input references govern retention; synthesis screening alone does not qualify it. Fixed die geometry supports no die-shrink claim.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json, R9/results/epoch2/analysis/20261029T001143.079879Z/physical_results.json

## 13. Observed cost and remaining scope

All displayed costs come from this snapshot cost_breakdown.csv. Running intervals are labelled elapsed, and missing values remain unknown. Complete-trial, native and CPU costs are nested; they must not be added to owner wall. The prior Q epoch is a nested disclosure within the inherited original start, not an added owner interval. Limits: Q 1 h, B 1.5 h, E 4 h, C 1.5 h; B/E/C 5/18/4 attempts. Two old plus two replacement Q attempts are preserved. Genus cap1800 s, combined proof900 s, complete trial3000 s including cleanup60 s, owner reserve600 s. Physical work has its separate bounded owner; synthesis measurements do not establish routed area, timing or sign-off. Development cost remains unknown if no elapsed record exists. Technology remains LVT/TT with no independent numerical RC calibration.
Snapshot UTC: 29 October 2026, 00:11 UTC. Values and pending states freeze at this instant.

Sources: R9/results/epoch2/analysis/20261029T001143.079879Z/cost_breakdown.csv, R9/results/epoch2/analysis/20261029T001143.079879Z/evidence_index.json, R9/config/r9_budget_epoch2.json, R9/control/recovery_epoch2/recovery_lineage.json
