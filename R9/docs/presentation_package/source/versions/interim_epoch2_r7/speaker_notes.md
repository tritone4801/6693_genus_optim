## 1. SHA-256 RTL and synthesis co-optimization

This interim presentation describes the R9.1 implementation and predeclared experiment. In the corrected epoch2 both fresh replacement qualification fixtures are accepted: positive equivalence and the intended negative error-output mismatch. The negative proof remains a failure of equivalence, which is the expected fixture outcome. Original epoch1 receipts remain unchanged, including the adapter tool_error caused by exit16 handling. B01 using original RTL and MMM is running at this snapshot; no PPA receipt or confirmed gain exists. The targets are 1% and 3%, not achieved results. The course requires an in-class presentation; instructor approval of the revised topic is not established.

Sources: R9/docs/COURSE_REQUIREMENTS.md, R9/config/r9_1_policy_epoch2.json, R9/CODEX_EXECUTION_GUIDE_ZH.md, R9/results/epoch2/analysis/20261028T194835.582451Z/evidence_index.json

## 2. The fixed design and measurement contract

The top module exposes a 32-bit read_data bus and one error bit. Proof must cover all 33 public output bits, including native evidence for any constant output. Wrapper behavior includes busy/preload handling and digest snapshot timing. The actual fixed constraints include a 1000 ps period, 50 ps setup uncertainty, 20 ps hold uncertainty, and 200 ps maximum and 0 ps minimum I/O delay. Preserve the effective load and all existing constraints. Area is the sum of individual mapped leaf-cell areas in source-Liberty units. It is not a geometric postroute area claim. Model status remains qualified_revised, with independent numerical RC calibration unresolved.

Sources: R9/golden/sha256.v, R9/config/r9_1_policy_epoch2.json, R9/native/adapter.py

## 3. R8 history and the new R9 experiment

Keep historical observations separate from current claims. The guidance documents an archived text-identity result for HME and MME. It motivates the selected baseline recipe set, but it does not guarantee that fresh runs will map identically. Raw hashes identify exact files. Comment-stripped text and cell histograms help diagnose mapping diversity and do not replace LEC. The prior Random/BO comparison is outside the current R9.1 experiment and remains disabled.

Sources: R9/CODEX_EXECUTION_GUIDE_ZH.md sections 6 and 11, R9/native/README.md, R9/tests/test_native_adapter.py

## 4. RTL representations under test

The four binary same-state choices define 16 combinations including original. The separate R9.1 catalog contains 19 named RTL variants and three recipes, giving 57 nominal actions. Nominal actions are not necessarily distinct mapped circuits. Generator anchors operate on exact source bytes. Addition reassociation remains modulo 2^32. The decoded read has a complete binary decode rather than a don't-care assumption. Local differential simulation checks binary inputs after reset. It does not establish four-state X equivalence or replace native full-top sequential proof. The qualification registry records local checks separately from native proof and admission.

Sources: R9/rtl_tools/generate.py, R9/config/action_catalog_r9_1.json, R9/config/candidate_qualifications_r9_1.json

## 5. rotate16 changes the W-state correspondence

O denotes the original schedule register array and Q the rotate16 candidate at the sampled round boundary. The relation monitor checks all sixteen words, counter correspondence, W output correspondence and the round-16 boundary. During the first sixteen rounds, the candidate sends Q[0] to the core and rotates the consumed word to the tail. From round sixteen, the state arrays align and the candidate appends the newly generated schedule word. Core protocol mutual exclusion of init and next matters. The candidate does not claim equivalence for arbitrary standalone W-memory inputs. Finite local regression supports implementation testing, while native full-top sequential proof remains the admission requirement.

Sources: R9/tests/rotate16_relation_monitor.vh, R9/rtl_tools/generate.py, R9/validation/rotate16_production_20261028/production_report.json

## 6. Independent source binding and proof

Both source roles travel independently in each native payload. The source order, byte identities, technology inputs, producer code, SDC policy and proof policy form the content binding. Non-original candidates require an RTL precheck. A previously successful precheck can only be reused with the full exact identity, but the present worker performs a fresh precheck for non-original candidates. Final LEC always reruns from the original golden to the current mapped netlist. No user cuts, blackboxes or asymmetric reset assumptions are permitted. The negative qualification fixture flips the error output. Its expected mismatch only qualifies the flow if the real proof process terminates normally. Any timeout, unknown state or failed evidence replay remains recorded. In epoch2 the two fresh replacement fixtures passed diagnostic qualification. The observable negative fixture still has proof status fail with normal completion, native exit16, and the exact reviewed completion basis. This is evidence that the checker rejected the intended mismatch, never evidence of equivalent negative RTL.

Sources: R9/native/adapter.py, R9/native/worker.py, R9/protocol/completion.py, R9/tools/r9_freeze.py, R9/results/epoch2/trials/r9_8e264167d86f_Q_proof_01.json, R9/results/epoch2/trials/r9_8e264167d86f_Q_proof_02.json

## 7. A fresh baseline across three recipes

All three initial controls must produce qualified native feasible or infeasible results. Selection uses the minimum measured feasible area rather than a convenient historical denominator. The selected recipe receives two additional fresh baseline-phase repetitions. A later final phase adds another fresh selected-baseline run. Nonpassing comparable repetitions remain visible and can block confirmation. HME is absent from the main recipe set. Any optional HME diagnostic would require a predeclared action and consume an existing screen slot, without resetting the owner or denominator.

Sources: R9/config/recipes.json, R9/config/r9_1_policy_epoch2.json, R9/tools/r9_campaign.py

## 8. A six-point pilot chooses the next branch

Run the pilot under the selected baseline recipe. The screen-and-refine phase allows at most eighteen candidate attempts, and the six pilot points count within that total. Failure and uncertain admission consume attempts. If same-state transformations produce meaningful mapping or quality differences, the scheduler can complete the small factor domain within the remaining slots. A structural signal can instead focus the remaining work. A measured plateau or proof capability limit can support the predeclared bounded stop. No branch establishes a global optimum over unmeasured designs. Mapping diagnostics use comment-stripped text, histograms and actual critical-path reports, with formal equivalence remaining a separate requirement.

Sources: R9/tools/r9_campaign.py, R9/config/action_catalog_r9_1.json, R9/CODEX_EXECUTION_GUIDE_ZH.md section 7

## 9. Confirmation and the conservative gain rule

The minimum baseline and maximum winner areas deliberately use the conservative ends of the observed comparable repeat set. This min-max rule is not a statistical confidence interval. The set includes earlier comparable fresh trials and the required final confirmation trials. The completion gate checks lifecycle, artifacts, costs, identity, timing and proof before computing the gain. A no-gain outcome can close a predeclared bounded study without inventing a winner, but it cannot claim confirmed improvement. The targets remain 1% and 3%, and missing confirmation stays partial or unconfirmed.

Sources: R9/protocol/completion.py, R9/config/r9_1_policy_epoch2.json, R9/CODEX_EXECUTION_GUIDE_ZH.md section 9

## 10. Cost accounting and the current snapshot

The corrected epoch2 producer and owner were frozen separately. User authorization allows two replacement Q fixtures in addition to the two original attempts. Both fresh replacements are accepted; the original failure remains in immutable history and is not relabeled. The original owner start, eight-hour deadline and original one-hour Q deadline remain exact inherited anchors. B/E/C remain capped at 5/18/4 attempts and 1.5/4/1.5 hours. Complete-trial cleanup 60 seconds and owner final reserve 600 seconds remain included. At this snapshot B01 MMM is running and no PPA receipt exists. B/E/C confirmation and independent physical results remain pending. Native stage costs are nested; do not add historical Q wall again to the inherited owner interval. Unknown cost values stay blank. The prior negative fixture had 1844 EQ and one intended error-output NON-EQ, zero aborted/uncompared, complete reports and exit 16; installed Conformal 21.20 documentation defines 16 as the NON-EQ-only bit. The reviewed correction accepts that completion only for the exact diagnostic negative role and never turns proof failure into equivalence.

Sources: R9/config/r9_budget_epoch2.json, R9/AUTHORIZATION_R9_EPOCH2.md, R9/control/recovery_epoch2/recovery_lineage.json, R9/results/epoch2/analysis/20261028T194835.582451Z/evidence_index.json, R9/validation/conformal_21_20_exit_status_reference_20261028.json, R9/docs/COURSE_REQUIREMENTS.md
