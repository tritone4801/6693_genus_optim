# AUTO_VLSI AES: final experiment report

Campaign: **SEALED**. Main target: **PASS_STRICTLY_ABOVE_3_PERCENT**. Fresh confirmation: **SUPPORTED**. Physical confirmation: **UNAVAILABLE**. Optional method comparison: **NOT_RUN**.

The native serial implementation passed entry qualification. This is one cold optimization-history experiment after separately charged target integration qualification. It does not establish comparative algorithm superiority or a statistical confidence interval.

## Baseline and locked result

| Role | Trial | Forward / inverse | Recipe | Area (library_area) | Setup WNS / TNS (ps) | C1 / C2 |
| --- | --- | --- | --- | ---: | ---: | --- |
| Original baseline | trial_0001 | forward:original / inverse:original | MHH | 2207.92230 | 16.9 / 0.0 | PASS_IDENTITY / PASS_PROVEN |
| Locked winner | trial_0031 | forward:explorer_normal / inverse:nist_low_depth | HHE | 2053.08270 | 0.1 / 0.0 | PASS_PROVEN / PASS_PROVEN |

Exact displayed synthesis gain (%): `7.012909829299699541057219269`. The strict decision uses unrounded source-library decimals: `100*A_best < 97*A0`.

Time to first strict gain above 3%: `2454.9599020269234` seconds from original start. Time-average verified improvement fraction: `0.051547950341703238301269705`. Normalization is unavailable before baseline acceptance and contributes zero during that interval.

![Verified synthesis results](synthesis_results.png)

## Clock, resources and costs

Original start: `2026-11-05T02:34:02.588757+00:00`. Effective deadline: `2026-11-05T10:34:02.588757+00:00`. Budget: `28800` seconds. Elapsed at seal: `28803.31265493098` seconds.

The user changed the running main from five to eight hours. A recorded writer-generation fence allowed the current native tool to finish, retained its immutable inputs, and preserved the original UTC/boottime start, accepted baseline, pending action, database and same-campaign cache. Budget-specific software checks and the unchanged full native-entry evidence verification passed before resumption. The original protocol/context and old receipt clocks remain intact beside the explicit runtime amendment. All amendment preparation and waiting time is charged from the same original start.

Execution host: `cadpc12.ee.columbia.edu`; one serial native lane `[10, 11]`; controller/helper pool `[10, 11, 12, 13]`, one hardware thread from each selected distinct physical core. Native tools request and read back two CPUs. Every confined native process retains nice at least 10. The shared host and its SMT siblings are not exclusively reserved.

Aggregate soft memory budget: 12 GiB; MemAvailable reserve: 3 GiB; helper bound: 1 GiB. Actual peak sampled stage RSS sum: `2874949632` bytes. Sampled process RSS sums may count shared pages twice or miss short transients. Retained campaign storage is measured separately in storage_footprint.json; it is not inferred from changing free space on the shared filesystem.

| Stage | Stop cap (s) | RSS-sum stop bound (bytes) |
| --- | ---: | ---: |
| C0 | 180 | 2147483648 |
| C1 | 300 | 2147483648 |
| C2 | 300 | 2147483648 |
| GENUS | 2065 | 4956299264 |

Measured native CPU: `23879.37014800001` s; supervisor CPU: `1955.2325729999998` s; controller CPU: `828.4544240000001` s; reserved stage core-seconds: `50062.42885682918`. These are measured subtotals with the scopes in resource_accounting.json; the administrative amendment/recheck helpers and advisory query subprocess CPU were not separately measured. Their elapsed work remains within the charged main clock.

![Main wall costs](wall_costs.png)

## Search and evidence

Attempted joint actions: `35`; unique proposed RTLs: `16`. Dispositions: `{'ELIGIBLE': 31, 'REJECTED': 4}`. C1 dependency events: `{'CACHE_HIT': 20, 'PRODUCER': 16}`. Decision classes: `{'conditional_second_recipe': 1, 'factor_rank_assist': 20, 'new_rtl_exploration_floor': 8, 'paired_forward_inverse': 1, 'pareto_recipe_pair': 1, 'rolling_anchor': 4}`.

Deterministic sealed-history replay: `PASS_SEALED_HISTORY`; all `35` proposals matched their recorded actions and full decision records using only preceding observations and the recorded remaining-time inputs. Replay launched no EDA and changed no parent history.

Actual native process starts by stage: `{'C0': 35, 'C1': 15, 'C2': 35, 'GENUS': 35}`. Registered stage terminal states: `{'FAILED': 4, 'SUCCEEDED': 116}`. In-budget verified measurements: `31`. A native start count requires the supervisor's actual native_started_utc; an admission rejection without a child is not counted as a tool execution.

The frozen catalog contains six forward and three inverse implementations, yielding 18 distinct RTLs. Twelve qualified Genus effort recipes create 216 joint actions. Generic circuit sources and structural ranks are fixed before main search; qualification target PPA/proof history is not imported. C0 enumerates actual emitted binary byte functions and typed lane bindings. Complete native whole-top C1 and exact candidate-to-fresh-netlist C2 remain independent obligations. Same-campaign C1 has a single cost origin; each Genus measurement and its C2 are fresh.

The four initial anchors are original MHH, the first nonidentity forward under MHH, the first nonidentity inverse under MHH, and original HHH. Rolling contrasts use actual RTL/recipe pairs. Ridge assistance requires at least eight verified measurements, four distinct RTLs and two recipes; it uses fixed reference-factor coding and mean-loss lambda 0.10, with an unpenalized intercept. Two cached-RTL recipe starts trigger an admissible new-RTL exploration opportunity. Cost bounds are declared engineering limits, not calibrated finish probabilities. There is no three-hour cutoff or early stop at 3%.

The original DUT is complete secworks AES revision `80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc`, including AES-128/256, encrypt/decrypt, control/reset, key expansion and all 32 read_data output bits. The fixed period is 1 ns; IO max/min delays are 200/0 ps, setup/hold uncertainty 50/20 ps, clock/input transition 20/50 ps and max transition 200 ps. The nominal output load is 2.5727120000000004 fF; native report quantization to 2.573 fF is recorded separately. No retiming, clock gating, source-library writes or cross-run incremental synthesis is used.

Installed native builds: Genus `21.16-s062_1` and Conformal `21.20-s200`. Python: `3.11.4 (main, Jul  5 2023, 13:45:01) [GCC 11.2.0]`; pinned analysis packages: `{'jsonschema': '4.25.1', 'numpy': '2.3.4', 'pyslang': '12.1.0'}`. Fixed source/tool/library identities are retained in the resolved protocol and every native stage binding.

C1 uses existing-X E/E correspondence; C2 uses standard defined-RTL DC/E refinement. C2 sequential constant normalization is on with X_TO NONE. A classified SEQCONST state is accepted only with exact native inventory/count/type correspondence and zero true not-mapped points; no state pathname is whitelisted and no cut, black box, skipped cone or unproved required point is accepted.

Native qualification covered three complete positives; wrong leaf, swapped byte, reset, decrypt-only, AES-256-only and mapped corruption produced complete NEQ. Extra latency, missing module and missing models were rejected conservatively as coverage/setup UNKNOWN. The latter are rejection evidence, not complete NEQ claims. The core software snapshot passed 96 checks; the budget supplement passed 24 checks, and its real handoff retained the original baseline and completed the pending mixed-clock trial.

## Fresh replay and physical confirmation

Fresh confirmation: `SUPPORTED`. Attribution: `{'RTL_gain_at_final_recipe': '0.0700431247977493214283355677', 'interaction_area': '-0.20412', 'joint_gain': '0.0701290982929969954105721927', 'strict_3_percent_persists': True}`. Distinct fresh configurations in the supplied record: `4`. The confirmation contract evaluates each distinct A00/A01/A10/A11 configuration with fresh Genus and C2, aliases identical corners explicitly and never selects another winner. It cannot backfill the main curve.

Physical confirmation: `UNAVAILABLE`. Cause, when unavailable: `ContractError: Actual matched physical flow at baseline: state=FAILED, exit=1; **ERROR: (IMPTR-2101):	Layer M10: Pitch=11520x9 is still less than min width=32000 + min spacing=640.; @file 282: puts stderr [list AV_PHYSICAL_ERROR $message]; AV_PHYSICAL_ERROR {Nonnumeric setting readback: cts_target_max_transition_time top 100 trunk 100 leaf 100}`. Matched routed cell-area gain (%), when qualified: `None`. The declared matched physical contract uses the same baseline-derived floorplan/pins, SDC, original LVT TT libraries, extraction, settings, CPU limits and installed default seed policy. Fixed die area is not a cell-area saving. Predictive scaled ASAP7 and uncalibrated RC do not establish foundry signoff, antenna/fill closure, multicorner closure, die shrink or power improvement.

## Excluded attempts

| Trial | Disposition | C1 | C2 | Independent validation reasons |
| --- | --- | --- | --- | --- |
| trial_0011 | REJECTED | PASS_PROVEN | UNKNOWN | Native proof did not complete normally; native FAILED, exit 96; Equivalent           32     2986      3018; Abort                0      1         1; 6. Compare Results:                                                       ABORT; Number of Aborted compare points:                         1 |
| trial_0019 | REJECTED | PASS_PROVEN | UNKNOWN | Native proof did not complete normally; native FAILED, exit 96; Equivalent           32     2986      3018; Abort                0      1         1; 6. Compare Results:                                                       ABORT; Number of Aborted compare points:                         1 |
| trial_0020 | REJECTED | PASS_PROVEN | UNKNOWN | Native proof did not complete normally; native FAILED, exit 96; Equivalent           32     2986      3018; Abort                0      1         1; 6. Compare Results:                                                       ABORT; Number of Aborted compare points:                         1 |
| trial_0023 | REJECTED | PASS_PROVEN | UNKNOWN | Native proof did not complete normally; native FAILED, exit 96; Equivalent           32     2986      3018; Abort                0      1         1; 6. Compare Results:                                                       ABORT; Number of Aborted compare points:                         1 |

UNKNOWN, aborted, failed and late attempts retain their costs and raw evidence. They cannot train area/slack quality or update the winner. An UNKNOWN certificate is not a NEQ claim. Native receipt/log details are retained under the original stage and consumption paths.

## Additional implementation qualification costs

The retained qualification ledger contains `68` terminal stages. Terminal states: `{'CANCELLED': 2, 'FAILED': 13, 'RESOURCE_CANCELLED': 1, 'SUCCEEDED': 50, 'TIMEOUT': 2}`. These are outside the cold eight-hour main.

| Counter | Measured subtotal (s) | Rows without counter |
| --- | ---: | ---: |
| cpu_seconds | 5481.196095 | 0 |
| native_process_wall_s | 4418.841468 | 12 |
| reserved_core_seconds | 16875.905159 | 0 |
| service_wall_s | 8437.880807 | 0 |
| supervisor_cpu_seconds | 415.130478 | 10 |

These are retained supervised-stage subtotals, including unsuccessful attempts. Service sums are not elapsed project time. Missing counters remain unknown. Software development, dependency installation, setup, administrative/transport helpers and advisory-query CPU are not a complete measured project total. Full receipt records and source identities are supplied in [qualification_costs.json](qualification_costs.json).

## Fresh corner measurements and additional cost

| Corner | Fresh trial / alias | Forward / inverse | Recipe | Area | Setup WNS / TNS (ps) | Disposition |
| --- | --- | --- | --- | ---: | ---: | --- |
| A00 | trial_0001 | forward:original / inverse:original | MHH | 2207.92230 | 16.9 / 0.0 | ELIGIBLE |
| A01 | trial_0002 | forward:original / inverse:original | HHE | 2207.71818 | 16.9 / 0.0 | ELIGIBLE |
| A10 | trial_0003 | forward:explorer_normal / inverse:nist_low_depth | MHH | 2053.08270 | 0.1 / 0.0 | ELIGIBLE |
| A11 | trial_0004 | forward:explorer_normal / inverse:nist_low_depth | HHE | 2053.08270 | 0.1 / 0.0 | ELIGIBLE |

Fresh context budget: `21600` s; actual elapsed: `2944.568875506986` s. Measured native CPU: `2883.100616` s; reserved stage core-seconds: `5647.861901046708`. This work is additional to the sealed eight-hour search.

Physical context budget: `21600` s; actual elapsed: `12959.615394502995` s. Physical cost record: `{'service_wall_s': 783.5121253810357, 'native_process_wall_s': 776.5293660163879, 'cpu_seconds': 851.3649780000001, 'supervisor_cpu_seconds': 68.40651799999999, 'reserved_core_seconds': 1567.0389059460722, 'controller_cpu_seconds': 28.660550999999998, 'stage_peak_sampled_rss_sum_bytes': 2877366272, 'scope': 'Sum of unique native/supervisor stages and resident CPU across initial physical and recorded recoveries; elapsed clocks are never summed'}`.

## Physical attempt history

| Context | Native outcome | Cause |
| --- | --- | --- |
| physical | UNAVAILABLE | ContractError: Actual physical version or two-CPU getter is unsupported |
| physical_recovery_01_run | UNAVAILABLE | ContractError: Actual matched physical flow at baseline: state=FAILED, exit=1; **WARN: (TCLCMD-1461):	Skipped unsupported command: set_units (File /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_POSTLOCK_20261104_01/confirmation/jobs/trial_0001/genus/native/final.sdc, Line 9).; **WARN: (TCLCMD-1461):	Skipped unsupported command: set_units (File /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_POSTLOCK_20261104_01/confirmation/jobs/trial_0001/genus/native/final.sdc, Line 10).; **ERROR: (IMPTR-2101):	Layer M10: Pitch=11520x9 is still less than min width=32000 + min spacing=640. |
| physical_recovery_02_run | UNAVAILABLE | ContractError: Actual matched physical flow at baseline: state=FAILED, exit=1; **ERROR: (IMPTR-2101):	Layer M10: Pitch=11520x9 is still less than min width=32000 + min spacing=640.; @file 282: puts stderr [list AV_PHYSICAL_ERROR $message]; AV_PHYSICAL_ERROR {Nonnumeric setting readback: cts_target_max_transition_time top 100 trunk 100 leaf 100} |

The first startup succeeded but its braced multiword program name was misparsed by the consumer. The first repair then exposed default metal-pitch snapping of the fixed floorplan. The documented no_snap_to_grid option preserves the planned boxes and the same M2-M7 routing range. Each repair has its own immutable source, invocation, native receipts and sealed outcome. All attempts retain the initial physical UTC/boottime start and deadline; the outage and repair interval remain charged. The physical cost subtotal sums unique measured work, while elapsed clock intervals are never added together. Full attempt records are retained in the supplied physical outcome and raw evidence.

The unchanged independent native clean-report gate also rejects the actual baseline M10 track-generation diagnostic (IMPTR-2101). The installed Innovus program and two-CPU readback passed; the physical profile did not qualify. The subsequent structured CTS getter correction passed six software checks, but prepared source 06 was not executed natively and does not establish a qualified baseline or routed gain. No protected technology data was edited to suppress the diagnostic.

## Reproduction and scope

Use the source revision, frozen protocol, catalog/provider manifests, raw trial/stage evidence and amendment manifest in the delivery. The current eight-hour campaign is observed or recovered with:

```powershell
wsl --exec bash /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi_amendment/observe.sh
wsl --exec bash /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi_amendment/resume_existing.sh
```

Recovery refuses a live owner and a sealed parent and never renews the budget. The bare historical five-hour CLI is not the recovery entry for this amendment. Native replay requires the licensed remote tools and the original protected technology paths; those technology contents, credentials and runtime caches are not distributed. MobaXterm remains the human-facing SSH entry at cadpc15; headless RTL-native computation uses the explicitly requested cadpc12. Virtuoso/CIW/daemon and Spectre were not required or qualified for this task.
