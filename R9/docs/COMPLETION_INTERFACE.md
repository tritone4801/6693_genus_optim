# R9.1 execution and completion interface

`protocol/completion.py` is an offline, fail-closed campaign gate. It checks
actual artifact bytes, source/producer/proof-policy bindings, native process
freshness, all issued lifecycle records, costs, deadlines, baseline selection
and final-phase confirmation. It does not independently implement a Cadence log
parser. `native.adapter.consume_trial` must first replay the qualified native
parsers. A JSON `pass` supplied by a caller is not a substitute for that replay.

## Frozen input bundle

Run `python tools/r9_freeze.py --help`. Both modes are local: `--preview`
validates current observations and generates temporary candidate files;
`--freeze NEW_DIRECTORY` saves an exclusive new bundle without starting an
owner. Never overwrite a frozen bundle. The bundle includes:

- `contract.json`: schema `auto_vlsi_r9_1_completion_contract_v1`, exact
  campaign/epoch/owner IDs, `frozen_at`, `native_started:false`, `synthetic:false`.
- `content`: actual technology, producer, constraints, proof policy, catalog and
  toolchain digests. These are not model-name aliases.
- `evidence_contract`: the existing normalized receipt contract, with exactly
  MMM/MME/HHE baselines, 33 public output bits and immutable original sources.
- `candidates/<id>/sources`: generated candidate source files and manifests.
- `qualification/negative_control`: predeclared wrong public-output fixture;
  its expected native mismatch qualifies rejection, never an optimization point.
- `producer_manifest.json`, `technology_manifest.json`, `constraint_contract.json`,
  `proof_policy.json`, and `toolchain.json`.

The actual R8 producer generates SDC; there is no invented standalone input SDC.
The constraint identity binds the original Tcl bytes, exact constraint/reset
procedures and their effective numeric contract. Every real trial additionally
retains and validates its generated `final.sdc` through the native parser.

The current environment observation requires
`schema:r9_1_environment_observation_v1`, `synthetic:false`, host, user,
`observed_at`, and actual `inputs` / `tools` file references. Genus and Conformal
tool rows include their actual `version` output. Its refs must match the selected
technology/preparation, and it must be at most one hour old at freeze. This record
does not grant execution admission; fresh resource/license checks still occur
at native launch.

Keep `contract.json` immutable. Selection locks are separate records overlaid
only when creating a completion input projection:

The controller persists each value in a `r9_1_selection_sidecar_v1` wrapper
with `kind`, `owner_id`, the frozen `contract_sha256`, `created_at`, and `value`.
The standalone projection consumes that same wrapper, checks schema/kind/owner/
contract identity, and extracts `value`. Bare unbound lock payloads and duplicate
definitions in both the frozen contract and a sidecar are rejected. The same
wrapper applies to `study_closure`.

- `baseline_lock`: `recipe_id`, `locked_at`, exactly three `selection_run_ids`
  for the original MMM/MME/HHE controls. Select the smallest feasible area.
- `winner_lock`: exact `candidate` object, `locked_at`, `content`, and
  `selection_run_ids`. It must precede the start of confirmation and cannot
  use final-phase data for selection.

## Normalized receipt and native envelope

Ordinary trials retain the existing `auto_vlsi_r9_receipt_v1` fields. Q proof-only
fixtures instead use `auto_vlsi_r9_1_qualification_receipt_v1`, role `diagnostic`,
`measurement:null`, proof scope `original_rtl_to_candidate_rtl` and an actual
conclusive pass/fail tool result matching the frozen fixture. They are never PPA
observations. The phase/fixture ID must also match actual execution bytes.

Every receipt has `native` with:

```
operation_id, owner_id, epoch_id, campaign_id, phase, role, content
started_at, ended_at, native_started_at, native_ended_at, deadline
terminal, cleanup_complete, process, proof_precheck, stages, artifacts
```

`started_at` / `ended_at` cover the complete trial cost, including transfer,
admission, native execution, parsing and cleanup. `native_started_at` /
`native_ended_at` are the actual remote supervisor's interval. Stage intervals
must lie within that native interval. Process identities contain
`host,pid,start_ticks,boot_id`; decimal string or integer birth ticks are accepted.

Artifact entries contain `kind,path,sha256`. Paths resolve beneath the explicit
evidence root; missing files, changed bytes, symlink escapes, duplicated kinds
or files reused for distinct roles are rejected. Minimum kinds are `execution`,
`native_validation`, and `worker_result`; completed measured trials also require `final_netlist`,
`synthesis_log`, `final_proof_log`, `leaf_areas`. The latter is a JSON list of
`{instance,cell_type,area_library_area}` from source-Liberty lookup. The gate
recomputes its sum and rejects duplicated instances or table terminators.

The execution artifact stores `run_id` and all native envelope fields above
except `artifacts`; phase/role cannot be relabeled without disagreeing with the
actual receipt. Diagnostic extras are bound too. `native_validation` contains
`run_id,candidate,identity,execution_status,measurement,proof,content,proof_precheck`
from actual raw replay, `raw_replay_validated:true`, and a `worker_result` reference
whose digest and byte count match the retained worker artifact. The receipt's `audit.raw_evidence_sha256` is
`native.identity.digest(sorted([{kind,sha256}, ...], key=kind))`, independent of
the evidence's local absolute directory.

Native `stages` contain `name` (`synthesis`, `precheck`, `final_proof`),
`process,started_at,ended_at,deadline,elapsed_s,terminal,exit_code,execution_status,log_sha256`.
Final proof also binds `netlist_sha256`. Fresh final-proof process identities
cannot be reused even when the parent operation/run names change. A successful
non-original RTL precheck has its own actual stage receipt. Its cache key comes
only from `native.identity.precheck_key`; cached prechecks must reference the
retained earlier successful operation with the identical full key and first cost.
Declared synthesis and cumulative proof wall must equal the retained subprocess
costs. Each predeclared Q fixture must execute exactly once; both positive and
negative controls require an actual completed proof process and normal completion.

## Append-only lifecycle

The controller appends exactly these states per issued operation:

`planned → admitted → running → terminal → validated → classified`

Each record has `operation_id,run_id,owner_id,epoch_id,phase,state,at`.
`observed_at` may be added when receiving a previously occurred remote event.
The event time must come from its actual source; observation time is later.

- `planned.at == native.started_at` (full trial accounting start).
- `admitted.at <= native.native_started_at`.
- `running.at == native.native_started_at` (actual supervisor start).
- `terminal.at == native.ended_at` (full accounting end).
- `terminal` also has `cost_final:true`, `complete_wall_s` equal to receipt timing,
  and `execution_sha256` equal to the actual execution artifact.
- `validated` and `classified` are appended only after those operations occur.

Missing transitions are not filled in during recovery. A timed-out observation
does not establish termination. Reconcile the original operation first. Every
issued operation, including failed/unknown attempts, must remain in the ledger
and receipt set. The gate refuses omitted, duplicated or nonterminal operations.

## Owner projection and completion

`tools/r9_completion_inputs.py` reads the actual ClosureBudget ledger,
`keeper_identity.json`, `keeper_return.json`, normalized trial receipts and
the controller lifecycle file. It verifies owner-bound inputs, replays the budget
validator, joins native admissions/terminals to receipts and overlays separately
persisted locks. It never synthesizes lifecycle or terminal events. Use
`--complete` only after the keeper actually closes. A running snapshot explicitly
has `status:running`, `cost_final:false`, no invented end time, and cannot complete.

The final gate CLI requires `--contract`, `--owner`, `--ledger`, `--receipts`,
`--evidence-root`, and `--output`. It checks Q/B/E/C limits, full 8h owner limits,
last 600s reserve, 27 attempts, stage/trial limits and serial execution. It then
requires all three initial controls, two extra chosen-baseline repeats and a
new final-phase 3-winner + 1-baseline. Same-epoch earlier nonpassing repeats of
the chosen baseline or winner remain blocking. Gain uses minimum comparable
baseline area versus maximum comparable winner area across all retained fresh
runs, including screen and final phases.

Without a winner, `complete_no_gain` requires a frozen executable stop predicate
(`bounded_screen_closed`), its minimum attempts/required variants, and a closure
record naming every screen trial. This state never asserts confirmed gain or
target attainment. Q expected negative-control rejection is not a candidate
failure. A rejected record is never silently removed to make a campaign complete.

Unit tests use synthetic temporary evidence only. The test-only API option
always returns `status:synthetic_fixture_only` and
`native_completion_claim_permitted:false`, even when a synthetic positive fixture
satisfies every gate. There is no CLI option enabling synthetic evidence.

## Authorized epoch-2 recovery

The original negative control reached full native comparison and returned
Conformal exit 16 (the NON-EQ bit alone). The original frozen producer required
zero exit for normal completion and therefore blocked epoch 1. Its failure
receipt, raw status, two Q attempts, owner closure, and costs remain unchanged.

The corrected producer recognizes exit 16 only for the predeclared
`negative_control`, after complete framed-report parsing establishes exactly the
intended `/error` mismatch, all other comparisons equivalent, all 33 outputs,
zero aborted/uncompared/unmapped/blackbox scope, normal marker/exit, terminal
cleanup, valid deadlines, and no tool/script/fatal diagnostics. The result stays
`mismatch`, `qualified:false`. Raw process exit 16 and `tool_error` remain in the
stage record. A distinct `completion_basis` supports expected diagnostic
completion; it never turns a failed candidate into an equivalent design.

The user explicitly authorized at most two new proof-only Q attempts under a new
producer/epoch. `contract.recovery_lineage` uses schema
`r9_1_recovery_lineage_v1` and binds the old contract, actual closed owner, original
keeper, original two receipts/lifecycle, blocked disposition, and exact
authorization. `protocol/recovery_lineage.py` verifies their actual bytes,
terminal states, costs, IDs, and process births. Old executions cannot count as
new qualification, including by renaming their run or operation IDs.

The inherited accounting start is UTC Unix `1793215661.6265488`, the unchanged
main deadline is `1793244461.6265488`, and the unchanged Q group deadline is
`1793219261.6265488`. Boot-scoped monotonic anchors are bound too. Actual new
keeper process-start fields remain separate from inherited accounting fields.
The completion gate permits a new freeze later than the inherited owner start
only when this lineage validates and the old owner already terminated.

Parent plus replacement Q is capped at four total; the new cohort itself still
has only two Q fixtures. B/E/C remain 5/18/4 attempts and fresh PPA begins at zero.
All old Q costs are reported separately and in a trial-cost total including
lineage; old owner elapsed is not added again to inherited start-to-end wall.
No extra main/Q time is granted. No old qualification cache or PPA repeat may
qualify the corrected producer.

`r9_freeze.py --recovery-lineage <actual_lineage.json>` checks the actual old
history and explicit authorization before freezing. It also verifies unchanged
proof/reset/input semantics. Fresh tool observations must corroborate the same
executable bytes, builds, exit results, and settings. Only then is the original
toolchain descriptor retained, avoiding accidental identity changes from
timestamps and temporary directory names in version stdout; the fresh raw
observation is independently bound in the new contract.
