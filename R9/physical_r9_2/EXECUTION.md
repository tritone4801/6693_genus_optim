# R9.2 physical execution boundary

This is a preparation runbook, not evidence of permission/admission or an actual
physical result. No physical owner or remote leaf may be created while the main
R9.2 keeper/controller remain active or their returns remain unknown.

Use `R9_EXECUTION_PROFILE=r9_2` in a new WSL interpreter. The main sources are
fixed to `control/frozen/r9_2_epoch1/contract.json`,
`control/owner_r9_2_epoch1`, `control/r9_2_epoch1`, and
`results/r9_2_epoch1`. Old `PROJECT_STATE.json` is never terminal proof.

The root task must first observe both actual exec-session returns and write a
byte-bound `r9_2_main_exec_returns_v1` receipt containing owner `R9_2_EPOCH1`,
epoch `r9_2_epoch1`, main protocol `SHA256_ASAP7_R9_2_EPOCH1_20261029`, and
`keeper` / `controller` objects with typed integer `exec_session_id`, actual
integer `exit_code`, and `terminal: true`. Exact expected handles are experiment
data in `config/main_exec_handles.json`. A close request, keeper-identity file,
status summary or absent/unknown exit cannot substitute for those returns.

The root-written handoff uses schema `r9_physical_quiescent_handoff_v1`,
`main_quiescent: true`, a nonempty handoff token, and byte/size/path references:

- `main_contract`: the actual current main contract.
- `owner_return`: actual `keeper_return.json` at the current main owner.
- `ledger`: exact concatenation of its `ledger.jsonl` followed by
  `publication_ledger.jsonl` when present.
- `main_owner`: actual current `completion_owner.json` or `partial_owner.json`.
- `exec_returns`: the root-written actual returns receipt.
- `completion`: actual published `completion.json`, required for comparison.

The guard independently requires every started main phase closed, every admitted
native/mutation operation terminal, actual nonsynthetic finalized native receipts,
closed normalized owner with `cost_final: true` and
`unresolved_rejections: []`, matching main IDs and clocks, and no pending marker
or nonterminal SDK operation. It checks the exact fresh main budget and rejects
any recovery clock. Baseline-only partial work may retain actual nonzero exec
returns after genuine terminal closure. A winner comparison requires both exits
zero and the actual published `winner_confirmed: true`, bound winner lock and
three accepted current confirmation receipts. A screening minimum is insufficient.

After that guard passes, the root task can supply fresh actual environment and
LEF observations and call `prepare_inputs.py` with required `--handoff`,
`--main-contract`, `--baseline-lock`, `--receipts`, `--ledger` (the main lifecycle
snapshot for receipt replay), `--trial-control`, `--version`, and `--output`.
The first role is `baseline_pilot`; later roles also require the exact
`--baseline-plan`. Winner preparation additionally requires `--main-owner`.
Preparation replays the current qualified main artifacts and cannot silently
fall back to R9.1. Native workload is not launched by preparation.

The root task subsequently freezes the actual prepared roles with
`freeze.py --baseline ... [--winner ... --repeat ...] --output
physical_r9_2/control/frozen_contract.json`. Freeze repeats the handoff and
selected-main replay and binds all producer/config files, bundle bytes,
environment, layout basis and handoff. Comparison requires both winner and
baseline repeat; baseline-only stays an explicitly limited outcome.

Only then may the root prepare the one-shot physical owner using that contract,
handoff, a managed-roots union retaining historical/main workspaces, and fresh
prestart facts for the exact new leaf. The established MobaXterm human-facing
SSH entry remains mandatory; independent physical control uses its own runtime.
Owner preparation, keeper start, bounded setup/deployment and native attempts
must remain distinct steps. The first real baseline attempt consumes attempt one
and the physical clock. Baseline failure stops comparison; it cannot be retried
or replaced under this epoch. Unknown native state must be reconciled using the
existing operation identity before closure or any further action.

Local evidence is under `validation/`; helper-only Tcl mocks are under
`adapter/tests/`. `current_main_replay_01.json` records actual completed-prefix
replay and an explicitly synthetic active-main handoff rejection. Neither that
record nor any synthetic roundtrip is physical qualification. Real gate results,
retained raw errors and actual final owner costs determine the eventual outcome.

For unknown setup mutations use `python3 -m control_runtime.mutation --reconcile bootstrap`
or `--reconcile deploy`, which remotely observes the saved original
request only, even after its deadline; local observations/terminal reconciliation
are retained. Missing intent/completion evidence stays pending. A separate
`--resume-setup` skips settled original operations and permits only the first
unconsumed predeclared deploy while the original setup/owner/deadlines remain
valid and no orphan SDK/receipt/active record exists. It never reapplies a
consumed mutation or reopens a closed phase. Concrete commands are in
`POST_MAIN_COMMANDS.md`.
