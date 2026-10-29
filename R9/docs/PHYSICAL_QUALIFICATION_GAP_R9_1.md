# Native physical qualification outcome

The frozen physical campaign closed as `physical_unqualified`. Only
`physical_01_baseline_pilot` ran. Its receipt is terminal, independently
raw-replayed, and unqualified; there are no unresolved operations. The
confirmed-winner and baseline-repeat plans were not executed because the
preregistered baseline failure-stop rule closed the comparison.

The actual tool is Innovus 21.16-s078_1 on cadpc12. License checkout succeeded.
During the import stage, the installed Stylus interface rejected the positional
output-file argument in `write_sdc ... -view R9_TT`, issuing TCLCMD-981 and
exiting with code 1. The native trace contains only the import stage start.
Placement, CTS, routing and final original-to-postroute LEC were not reached.
There is no qualified postroute area, timing, DRC, connectivity or retention
observation; unknown values remain unknown.

The immediate error is established by the retained native log. Its underlying
interface discrepancy remains unresolved: the installed *Innovus Stylus Common
UI Text Command Reference*, Product Version 21.16 (November 2022), at
`/tools/cadence/INNOVUS/21.16/doc/TCRcom/write_sdc.html` lists an optional
file-name argument and a view option, while this actual invocation rejected the
file argument. No guessed replacement option, relaxed check, altered rule or
post-hoc reclassification was applied to the frozen producer. A future physical
qualification study must first resolve that mode/version-specific command
interface and requalify the complete baseline flow; this closed study provides
no claim that a prospective syntax change alone would qualify place/CTS/route.

Actual complete trial wall is 198.693184020 s. Native worker wall is
161.116503317 s, including 125.876198735 s in the Innovus stage; measured native
CPU is 48.374433 CPU-s. The independent physical owner used 278.557503939 s,
including setup, gaps and closure. These are nested scopes and must not be
summed. Its original maximum was 21600 s / three attempts / 7200 s per attempt,
with the included 600 s owner reserve and zero automatic retries. One attempt
was charged; the two unrun roles have no fabricated measurements.

The main synthesis result remains separately confirmed: `complete_below_target`,
0.0525403834% conservative reduction under the fixed LVT/TT research contract.
The physical failure neither establishes retention nor shows that repair
overhead erased that gain. Independent numerical RC calibration and production
sign-off remain outside the established scope.

Primary retained sources:

- `physical/results/trials/physical_01_baseline_pilot.json`
- `physical/runs/remote/physical_01_baseline_pilot_physical/innovus.stdout.log`
- `physical/runs/remote/physical_01_baseline_pilot_physical/worker_result.json`
- `physical/control/frozen_contract.json`
- `physical/control/owner/keeper_return.json`
- `physical/final_disposition.json`
- `results/epoch2/physical/{postroute,cost}.json`

The final analysis snapshot binds the native fatal diagnostic as reporting
evidence and preserves its failed qualification. Reporting helpers do not
restart or admit experiments.
