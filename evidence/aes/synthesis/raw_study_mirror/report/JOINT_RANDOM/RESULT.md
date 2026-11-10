# AUTO_VLSI result

Campaign: **NO_ADMISSIBLE_PATH_AT_HORIZON**. Main target: **PASS_STRICTLY_ABOVE_3_PERCENT**.

Campaign ID: `AUTO_VLSI_COMPARISON_V1_SEED20261108_JOINT_RANDOM`. This is one cold optimization-history experiment after separately charged target integration qualification.

Original source: secworks/aes `80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc`, complete top `aes`. Baseline: MHH. Fixed period: 1e-09 s; nominal output load: 2.5727120000000004e-15 F.

Start UTC epoch: 1794206239.3509655; immutable deadline: 1794224239.3509655; budget: 18000 s. Actual elapsed at seal: 18002.153 s.

Baseline trial: `trial_0001`. Locked winner: `trial_0010`. Exact synthesis cell-area improvement (%): `6.163040248291346122098590154`. Strict target uses `100*A_best < 97*A0`.

Attempted joint evaluations: 22; eligible: 21; excluded: 1. See trials.csv for separate proof, validity, feasibility and deadline states.

The serial fallback was explicitly authorized. CPU masks, observed memory, stage stop limits, native CPU/service/wait evidence and accounting scope are in resource_accounting.json and stages.csv. Admission events retain license/resource waits; wall time is measured directly and includes unsuccessful work.

The catalog was selected by frozen generic structural rules. C0 covers actual emitted binary byte functions; complete native C1 and candidate-to-fresh-netlist C2 are separately required. Same-campaign C1 reuse has one cost origin. Qualification target results never warm formal proof or PPA history.

This result concerns mapped standard-cell synthesis area. No die-area, power, statistical confidence or comparative-algorithm claim is made. Fresh confirmation and matched physical results are separate records. Optional method comparison was not run.

Plots: NOT_REQUESTED. Reproduction: `python -m auto_vlsi run --protocol <frozen-protocol.json> --out <new-root> --campaign-id <new-id>` is refused for a second main campaign by the host registry. Recovery uses `python -m auto_vlsi resume --campaign /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_RANDOM` and retains the original deadline.
