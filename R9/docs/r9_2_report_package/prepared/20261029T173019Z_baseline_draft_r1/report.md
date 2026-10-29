# SHA224/SHA256 R9.2: combinational round and wrapper representation

**Editable saved-snapshot draft · r9_2_epoch1**

Published decision: **not_published**. No confirmed winner/gain is claimed by this snapshot or draft builder.

This document prepares the R9.2 research narrative and observed tables. It is
not a final PDF, a native admission receipt, or an independent campaign
completion authority. Its complete attempted domain is nine registered RTL
variants and three frozen recipes, not the earlier sixteen-cell R9.1 factorial.

## Problem and contract

Can larger combinational arithmetic rewrites and wrapper decode/multiplexer
representations reduce source-Liberty leaf area under the unchanged complete
SHA224/SHA256, reset, busy preload, digest snapshot, latency/throughput and 1 ns
contract? The target is 1% reduction against the strongest fresh qualified
original-RTL baseline; 3% is a stretch, neither is a promised result. The old
`combo_t1_w0_b1_d1` is remeasured as a reference candidate. Its historical area
does not supply the new baseline, a fresh repeat, or a more favorable target
denominator.

The full `sha256` top includes all 33 public output bits. Clock, uncertainty,
I/O delay, load and electrical restrictions retain the frozen course contract;
there is no new pipeline stage, state reduction, retiming, gating, extra Vt,
macro, interface trimming or relaxed assumption. The ASAP7 LVT/TT model remains
`qualified_revised`; independent numerical RC calibration is not established.

## Mechanisms and correctness

The T1 CSA candidate compresses five modulo-2^32 operands into a shared sum/carry
pair. The fused round keeps that representation until the a/e endpoints,
sharing T1 compression and retaining only the final carry propagation in each
branch. All additional variables are combinational. Flat, banked and onehot
wrapper candidates change complete address/read/write representations while
preserving invalid-address defaults, control/status, block registers and digest
slices. Fused+banked and fused+onehot are preregistered interaction probes.
Mapping differences, an explicit CSA source expression or a cell histogram do
not prove area benefit, timing improvement, topology causality or equivalence.

The bound finite local regression contains 9 production candidates; actual per-candidate cycles [9358], KAT [23], directed wrapper checks [528], and generated-RTL arithmetic samples [6678]. These are simulation observations, not Conformal equivalence, Genus PPA or admission. State-check invocations are not independent random samples.

Non-original RTL still needs complete original→candidate proof. Each measured
mapped implementation needs fresh original→final-netlist proof plus complete
setup/electrical qualification. Local finite simulation and arithmetic samples
do not establish arbitrary four-state equivalence or repair the old structural
Conformal failure. Rotate16/queue are excluded from the production domain;
their optional finite diagnostics cannot enable the structural native lane.

## Bounded experiment and interpretation

The new owner has a fresh eight-hour window: Q/B/E/C limits remain
1/1.5/4/1.5 hours, with B/E/C attempt limits 5/18/4. Positive and negative Q
fixtures run once each. One native job uses CPU 0–7 and eight Genus threads.
Cleanup and closure reserves are included; failures and timeouts retain their
attempt and cost, and there is no automatic retry or clock reset.

B measures original MMM/MME/HHE, selects the smallest qualified feasible
original recipe and repeats it twice. E follows the eight registered pilots,
with the first six as the minimum study scope, then expands only a qualified
feasible improvement using the frozen gain/wall ordering and mechanism caps.
Qualification or identity blocks are not ordinary no-gain closure. C requires
three new winner trials and one new selected-baseline trial. The final statistic
is `(min(all comparable fresh baseline areas) - max(all comparable fresh winner
areas)) / min(all comparable fresh baseline areas)`, exclusively when a bound
published completion decision authorizes that claim. Earlier comparable
failures remain blocking. Repeats are not a confidence interval or global
optimality evidence, and recipe crosses are descriptive adaptive samples.

## Nine-variant recipe coverage

Each cell reports accepted feasible area range and **F/I/X/P** attempt counts:
feasible, infeasible, nonqualified terminal and pending. Blank/unknown values
are not zero, and unmeasured actions are not evidence of no gain. Area ranges
exclude nonqualified rows while their complete attempt records remain below.

| Variant | MMM area; F/I/X/P | MME area; F/I/X/P | HHE area; F/I/X/P |
| --- | --- | --- | --- |
| original | 1305.08496; 1/0/0/0 | 1304.25390; 3/0/0/0 | 1311.15024; 1/0/0/0 |
| combo_t1_w0_b1_d1 | not measured; 0/0/0/0 | not measured; 0/0/0/1 | not measured; 0/0/0/0 |
| round_csa_t1 | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |
| round_csa_fused | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |
| wrapper_flat | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |
| wrapper_banked | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |
| wrapper_onehot | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |
| round_fused_wrapper_banked | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |
| round_fused_wrapper_onehot | not measured; 0/0/0/0 | not measured; 0/0/0/0 | not measured; 0/0/0/0 |

## All retained attempts

| Run | Phase / role | Variant / recipe | Classification | Proof | Area | Setup WNS ps | Full wall s | Terminal / cost final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| r9_8e380e435937_Q_proof_01 | qualification / diagnostic | original / MMM | diagnostic_expected_result | pass | unknown | unknown | 58.796 | true / true |
| r9_8e380e435937_Q_proof_02 | qualification / diagnostic | qualification_negative / MMM | diagnostic_expected_result | fail | unknown | unknown | 58.934 | true / true |
| r9_8e380e435937_B_01 | baseline / baseline | original / MMM | valid_feasible | pass | 1305.08496 | 0.000 | 520.893 | true / true |
| r9_8e380e435937_B_02 | baseline / baseline | original / MME | valid_feasible | pass | 1304.25390 | 0.000 | 522.247 | true / true |
| r9_8e380e435937_B_03 | baseline / baseline | original / HHE | valid_feasible | pass | 1311.15024 | 0.000 | 537.561 | true / true |
| r9_8e380e435937_B_04 | baseline / baseline | original / MME | valid_feasible | pass | 1304.25390 | 0.000 | 521.549 | true / true |
| r9_8e380e435937_B_05 | baseline / baseline | original / MME | valid_feasible | pass | 1304.25390 | 0.000 | 528.245 | true / true |
| r9_8e380e435937_E_01 | screen_and_refine / search | combo_t1_w0_b1_d1 / MME | observation_pending | unknown | unknown | unknown | unknown |  /  |

## Actual costs and unresolved scope

Owner totals, phase components and nested native/stage/CPU costs have different
scopes and are not summed together. Historical R9.1 time is not charged to this
fresh R9.2 owner. Failed prechecks and qualification attempts remain visible.
Unknown total native/CPU time remains unknown; observed partial intervals and
known subtotals are disclosed separately. Development is separate from native
execution, and an untimed development total is not reconstructed as zero or
labor hours.

| Category / scope | Role | Status / final | Attempts | Full wall s | Observed partial wall s | Native wall s | Known native subtotal s | CPU s | Known CPU subtotal s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| development / development | independent | pre_native_subtotal_only / false | 0 | unknown | 2642.661 | unknown | unknown | unknown | unknown |
| qualification / phase_owner_wall | component | terminal / true | 2 | 194.999 | unknown | 55.651 | 55.651 | 25.311 | 25.311 |
| baseline / phase_owner_wall | component | terminal / true | 5 | 2639.371 | unknown | 2445.905 | 2445.905 | 1318.133 | 1318.133 |
| candidate / phase_owner_wall | component | running / false | 1 | unknown | 141.291 | unknown | unknown | unknown | unknown |
| confirmation / confirmation | component | not_observed / false | 0 | unknown | unknown | unknown | unknown | unknown | unknown |
| physical / physical | independent | not_started / false | 0 | unknown | unknown | unknown | unknown | unknown | unknown |
| owner / owner_wall | total | running / false | 8 | unknown | 2975.661 | unknown | 2501.556 | unknown | 1343.443 |

Published completion reasons:

None published.

Snapshot reporting warnings:

None recorded in this analysis snapshot.

## Physical scope and limitations

R9.2 physical snapshot status: **not_run_or_not_bound**. No routed result is
inferred from synthesis PPA. R9.1's baseline was `physical_unqualified` after
the native `write_sdc` import error; it is a retained failure, not an R9.2
physical observation or a verified repair. Conditional R9.2 follow-up first
qualifies the exact installed import/SDC interface and original baseline, then
compares winner only after baseline qualification. No missing physical metric
is filled from synthesis. One fixed-flow TT pair would still not establish
cross-seed robustness, multicorner closure or production sign-off.

The study can legitimately finish below target, with bounded no gain, or with
proof/resource/budget limitations. The corresponding true state and all failure
records must remain in the final narrative. User authorization of the revised
project does not establish instructor approval, and this tool performs no
course submission or external communication.


## Actual-observation figures

![recipe coverage](figures/recipe_coverage.png)

![area setup](figures/area_setup.png)

![area elapsed](figures/area_elapsed.png)

