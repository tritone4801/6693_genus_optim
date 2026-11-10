# AUTO_VLSI result

Campaign: **FINITE_CONFIRMATION_COMPLETE**. Main target: **PASS_STRICTLY_ABOVE_3_PERCENT**.

Campaign ID: `auto_vlsi_main_20261104_01_confirmation_1793874861386172509`. This is one cold optimization-history experiment after separately charged target integration qualification.

Original source: secworks/aes `80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc`, complete top `aes`. Baseline: MHH. Fixed period: 1e-09 s; nominal output load: 2.5727120000000004e-15 F.

Start UTC epoch: 1793874897.5246944; immutable deadline: 1793896497.5246944; budget: 21600 s. Actual elapsed at seal: 2944.569 s.

Baseline trial: `trial_0001`. Locked winner: `trial_0003`. Exact synthesis cell-area improvement (%): `7.012909829299699541057219269`. Strict target uses `100*A_best < 97*A0`.

Attempted joint evaluations: 4; eligible: 4; excluded: 0. See trials.csv for separate proof, validity, feasibility and deadline states.

The serial fallback was explicitly authorized. CPU masks, observed memory, stage stop limits, native CPU/service/wait evidence and accounting scope are in resource_accounting.json and stages.csv. Admission events retain license/resource waits; wall time is measured directly and includes unsuccessful work.

The catalog was selected by frozen generic structural rules. C0 covers actual emitted binary byte functions; complete native C1 and candidate-to-fresh-netlist C2 are separately required. Same-campaign C1 reuse has one cost origin. Qualification target results never warm formal proof or PPA history.

This result concerns mapped standard-cell synthesis area. No die-area, power, statistical confidence or comparative-algorithm claim is made. Fresh confirmation and matched physical results are separate records. Optional method comparison was not run.

Plots: NOT_REQUESTED. Reproduction: `python -m auto_vlsi run --protocol <frozen-protocol.json> --out <new-root> --campaign-id <new-id>` is refused for a second main campaign by the host registry. Recovery uses `python -m auto_vlsi resume --campaign /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_POSTLOCK_20261104_01/confirmation` and retains the original deadline.
