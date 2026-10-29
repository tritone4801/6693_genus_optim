# R9.1 reproduction and operator guide

This guide preserves the implemented interfaces and historical execution order. The actual main owner closed at 2026-10-28 23:48:14.183672 UTC as `complete_below_target`, with confirmed gain 0.0525404%; the physical owner closed at 2026-10-29 00:00:04.606060 UTC as `physical_unqualified`. The final immutable snapshot is `results/epoch2/analysis/20261029T001143.079879Z`. Read the actual completion/return records and final delivery index; reproduction commands do not reopen either owner. `PROPOSAL_R9_1.md` records the revised method and terminal status.

**Current authorized epoch: `r9_1_epoch2`.** Epoch 1 remains `blocked_qualification` after its frozen parser rejected the negative fixture's Conformal exit 16. The installed 21.20 manual identifies 16 as the NON-EQ-only exit bit. The corrected producer accepts that expected negative only with complete raw comparison evidence and no other error/aborted/uncompared condition. It does not generally accept nonzero exits. The two old Q attempts and their original receipts are retained; they are not requalified under the new producer.

The user authorized **at most two replacement proof-only Q attempts**: two old plus two replacement attempts, four across the lineage. This is the only attempt-cap amendment. B/E/C remain 5/18/4, 27 complete PPA attempts. Epoch 2 starts a fresh comparable PPA cohort; old Q costs and recovery waiting remain charged to the original owner interval. The now closed owner must not be prepared, restarted, or replaced to obtain new time. See [authorization](../AUTHORIZATION_R9_EPOCH2.md), [retained lineage](../control/recovery_epoch2/recovery_lineage.json), and [completion interface](COMPLETION_INTERFACE.md).

| Inherited clock anchor | Exact UTC epoch seconds | UTC calendar time |
|---|---:|---|
| Original accounting start | 1793215661.6265488 | 2026-10-28 19:27:41.626549 |
| Original qualification deadline | 1793219261.6265488 | 2026-10-28 20:27:41.626549 |
| Original owner deadline | 1793244461.6265488 | 2026-10-29 03:27:41.626549 |

The keeper's actual epoch-2 process birth is separately recorded in `process_started_utc`; it does not replace the inherited `started_utc` accounting anchor. Both UTC and monotonic deadlines retain the original boot/clock domain. Do not add the old phase-wall subtotal again to the inherited owner total: the new Q prestart charge already includes prior Q and recovery waiting. Historical nested native/CPU costs remain disclosed once, with unknown measurements left unknown.

## Workspace and authorities

The Windows workspace is `D:\Cadence_projects\6693_genus_optim\R9`; its WSL path is `/mnt/d/Cadence_projects/6693_genus_optim/R9`. The sibling `R8` and `baseline/R7` directories retain historical sources, evidence, and selected technology provenance. They are not reopened owners or fresh measurements. The pinned original four-file source set is `golden/`. Candidate sources are generated into separate directories.

Read the project `AGENTS.md`, `CODEX_EXECUTION_GUIDE_ZH.md`, `config/r9_1_policy_epoch2.json`, and `config/r9_budget_epoch2.json` before operating. The current frozen contract is `control/frozen/r9_1_epoch2/contract.json`; the owner is `control/owner_r9_1_epoch2`, owner ID `R9_1_epoch2`, and protocol ID `SHA256_ASAP7_R9_1_EPOCH2_20261028`. These actual bindings establish content and execution authority. `tools/r9_config.py` fixes the active policy, budget, authorization and routing; do not substitute the unamended epoch-1 configuration.

| Current authority or evidence | Exact path relative to R9 |
|---|---|
| Frozen contract | `control/frozen/r9_1_epoch2/contract.json` |
| Policy / budget | `config/r9_1_policy_epoch2.json` / `config/r9_budget_epoch2.json` |
| Owner binding / envelope | `control/owner_r9_1_epoch2/binding.json` / `envelope.json` |
| Actual keeper / phases | `control/owner_r9_1_epoch2/keeper_identity.json` / `ledger.jsonl` |
| Authorization / inherited lineage | `AUTHORIZATION_R9_EPOCH2.md` / `control/recovery_epoch2/recovery_lineage.json` |
| Fresh environment / resource facts | `control/development/environment_observation_epoch2.json` / `prestart_epoch2.json` |
| Main trial receipts / lifecycle | `results/epoch2/trials/` / `results/epoch2/lifecycle.jsonl` |
| Local trial controls / selections | `control/epoch2/trials/` / `control/epoch2/selections/` |
| Controller state | `control/epoch2/campaign/` |
| Immutable derived analysis snapshots | `results/epoch2/analysis/<UTC>/` |
 A model name, filename, or copied log alone does not establish identity. Keep the course repository private; credentials and proprietary technology files are not submission artifacts.

For human-facing remote access, follow the current `D:\PICO\CADENCE_SSH_CURRENT_POINTER.json` and MobaXterm bridge instructions. The current R9.1 execution policy explicitly selects **cadpc12.ee.columbia.edu**, one native job, CPU affinity 0–7. A pointer aimed at another endpoint must not silently redirect this campaign. Passwords and MFA stay interactive. The established WSL/OpenSSH bridge is the structured execution plane after the MobaXterm entry. This synthesis/proof workflow does not require a Virtuoso library session; it also does not establish Virtuoso health.

The configured remote working root is `/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_EPOCH2_20261028`. Treat it according to its actual storage disposition: results require local return and readback, and remote persistence is not assumed. Loss or interrupted observation consumes the existing attempt and elapsed time; it does not authorize replacement execution.

## Local development reproduction

Commands below run from the R9 directory. Use a new output name each time. Local software tests use synthetic fixtures in temporary directories; passing them is not native qualification. The frozen main producer was finalized with **187 passing local tests**, retained in `validation/epoch2_integrated_local_tests_20261028.log`. These documentation changes do not alter that producer or rerun native jobs. Independently developed `physical/` software checks are a separate local scope and do not expand or replace the main test count.

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tools/r9_freeze.py --help
python3 tools/r9_run_campaign.py --help
python3 tools/r9_completion_inputs.py --help
python3 protocol/completion.py --help
```

The finite RTL suite requires Icarus Verilog and `vvp`. Current reproduction details, including the task-local Icarus 12.0 paths, are in `../rtl_tools/README.md`.

```sh
python3 tests/run_rtl_regression.py --source-dir golden --report work/NEW_RTL_REPORT.json
python3 tests/run_rotate16_regression.py --source-dir golden --output-dir work/NEW_ROTATE_REPORT
python3 tools/build_catalog.py --output work/NEW_CATALOG.json \
  --local-regression work/NEW_RTL_REPORT.json \
  --rotate16-regression work/NEW_ROTATE_REPORT/production_report.json \
  --qualification-output work/NEW_QUALIFICATIONS.json
```

The current production catalog describes 16 same-state variants plus `rotate16`, `queue`, and `queue_balanced`, each with MMM/MME/HHE: 57 nominal actions. The finite simulation suite includes additional parameter combinations and boundary controls. Neither its combination count nor the catalog count is a count of native trials. `described`, `locally_checked`, `native_proof_qualified`, and `admitted` are separate states. Simulation covers bounded binary-after-reset behavior and cannot establish arbitrary four-state or full formal equivalence.

Any change in `native/`, `rtl_tools/`, `protocol/`, `tools/`, or `runtime/` can change the bound producer. Finalize implementation before freezing. A changed scientific input, technology, constraints, proof policy, or producer must be handled explicitly; do not edit the active frozen contract or mix old repeats into a new epoch.

## Frozen epoch-2 preparation record

Actual tool/version and technology observations are inputs to freezing. A saved observation must be at most one hour old at freeze. It is not admission for a later launch. `tools/r9_environment_observe.py` performs read-only identity checks plus tool version probes over the established connection; a version probe may initialize a tool temporary directory. It does not run a synthesis or proof workload.

The selected/preparation JSON used by the controller must reside under R9. The current copied metadata paths are `config/native_inputs/selected_inputs.json` and `config/native_inputs/preparation.json`; the library content itself remains in its selected authorized location.

The epoch-2 preparation used the following preview arguments, followed by the exclusive freeze into `control/frozen/r9_1_epoch2`. This is a historical command record, not an instruction to recreate the active epoch:

```sh
python3 tools/r9_freeze.py --preview \
  --environment control/development/environment_observation_epoch2.json \
  --campaign-id SHA256_ASAP7_R9_1_EPOCH2_20261028 \
  --epoch-id r9_1_epoch2 --owner-id R9_1_epoch2 \
  --selected config/native_inputs/selected_inputs.json \
  --preparation config/native_inputs/preparation.json \
  --recovery-lineage control/recovery_epoch2/recovery_lineage.json
```

The actual freeze is already complete. Do not overwrite the frozen bundle, recreate its owner, or use new identifiers to reset time. `--preview` creates only temporary local candidates; it grants no native admission. Freeze itself launches no owner or native EDA. The bundle binds the actual technology, toolchain, producer, source catalog, policy, budget, and proof semantics, and creates the predeclared negative fixture. The effective constraint identity comes from the actual source Tcl and semantics; each native trial separately retains its generated `final.sdc`.

## Native owner and serial controller

These are state-changing operational steps, not a smoke test. The epoch-2 owner `control/owner_r9_1_epoch2` and its keeper identity already exist. Recover their exact current state and remaining budget; do not prepare or start another keeper. The owner command's `prepare` action is local and does not start the clock; `keeper` opens `Q_resources`; in this recovery epoch it inherits the original nonrenewable clock and charges prestart/recovery time, rather than starting a new eight-hour interval.

The following setup sequence has already occurred for epoch 2 and is retained as a reproduction record. Steps 1-3 must not be repeated on this closed campaign. The following commands are historical; use only read-only saved-evidence replay for this delivery:

1. Freeze the complete producer and contract; retain current local tests and actual environment observations.
2. Run `tools/r9_owner.py prepare --contract control/frozen/r9_1_epoch2/contract.json` once. Prepare the explicit bootstrap/deployment manifests and allocation under that owner using `tools/r9_stage_package.py <MAPPINGS_JSON>`. Check that its required managed-root, prestart-fact, and deployment inputs exist. These local preparation steps do not establish resource admission.
3. Start `tools/r9_owner.py keeper` once in the established WSL clock domain, with its output retained. Its PID, process birth, boot ID, and deadlines identify the owner. Keep the keeper alive while operating the controller.
4. Run `tools/r9_run_campaign.py --contract control/frozen/r9_1_epoch2/contract.json --dry-run` to inspect the next local intent. This requires the prepared owner/keeper records, but does not start a native operation or change selection records.
5. Run the same controller without `--dry-run` for authorized native execution. It performs bounded resource setup under `Q_resources`, then serial qualification, baselines, pilots/refinement, and conditional confirmation. The controller neither creates nor restarts the owner. Fresh resource/quota/license requirements remain active for admission.

The separate lower-level `tools/r9_execute.py --request <REQUEST_JSON> --contract control/frozen/r9_1_epoch2/contract.json --dry-run` builds a local payload preview. Real execution additionally requires the actual `--context` and an active appropriate owner phase. Normal operation should let the campaign controller create requests and call this entry point, preserving its once-only identifiers.

The exact native caps are:

| Accounting domain | Limit and behavior |
|---|---|
| Development | Actual effort recorded separately; no one-hour implementation promise |
| Main native owner | Original 28,800-second interval and exact deadline above; final 600 seconds reserved; one native job |
| Q resources + proof | Original 3,600-second interval/deadline; two consumed old fixtures plus at most two explicitly authorized replacements, 900 seconds each; no retry allowance |
| B baseline | 5,400 seconds; MMM/MME/HHE once, selected recipe twice more |
| E pilot/refinement | 14,400 seconds; at most 18 attempts including six pilots and failed prechecks |
| C confirmation | 5,400 seconds; three fresh locked-winner trials and one selected baseline |
| Complete candidate trials | At most 27 across B/E/C; at most 3,000 seconds each |
| Nested stages | Genus ≤1,800 seconds; both proof stages together ≤900 seconds; trial cleanup reserve 60 seconds included |
| Conditional physical follow-up | Separate owner ≤21,600 seconds, ≤3 runs, ≤7,200 seconds/run, final 600 seconds included |

The earliest child, phase, and owner deadline governs. There are no automatic retries. Native RTL precheck failures still count as candidate attempts. The proof-only Q negative is a predeclared diagnostic with an expected mismatch; it cannot be relabeled into or out of the optimization sample after observing its result.

## Recovery, selection, and completion

Inspect these records together before continuing:

| Record | Purpose |
|---|---|
| `control/owner_r9_1_epoch2/binding.json` and `envelope.json` | Frozen owner inputs and budget |
| `control/owner_r9_1_epoch2/keeper_identity.json`, `keeper_return.json`, `ledger.jsonl` | Actual clock/process identity, phase admissions, terminations and costs |
| `control/epoch2/campaign/controller.jsonl`, `progress.json`, `attention.json` | Controller intentions, progress, or required recovery |
| `control/epoch2/campaign/requests/` and `control/epoch2/trials/<run_id>/` | Request, admission plan, execution, and retained failure evidence |
| `runs/remote_control/<operation_id>/` | Remote launch intent and the exact operation handle |
| `results/epoch2/trials/` and `results/epoch2/lifecycle.jsonl` | Normalized per-trial evidence and actual lifecycle events |
| `control/epoch2/selections/` | Immutable baseline, branch, winner, and study-closure sidecars |
| `control/epoch2/pending_operation.json`, when present | An unresolved original operation; never permission to retry |

A transport timeout does not prove the remote process stopped. Reconcile the original operation's process birth/boot and terminal/cleanup observations. Do not relaunch with a new name, fill in missing lifecycle states, delete failures, or use process-name-wide termination. A controller restart may resume only the same existing owner and preserved identities; it cannot reset deadlines. If actual evidence remains unknown or rejected, the outcome remains partial or invalid.

The controller writes selection sidecars with `schema:r9_1_selection_sidecar_v1`, `kind`, `owner_id`, the frozen `contract_sha256`, and `value`. It never edits `contract.json`. `tools/r9_completion_inputs.py` consumes those same wrappers and rejects another owner/contract, the wrong kind, a bare unbound payload, or a duplicate lock already in the frozen contract.

For independent offline replay, provide the retained normalized receipts as JSONL and the actual lifecycle JSONL, without changing any record. The projection command accepts `--contract`, `--owner`, `--receipts`, `--lifecycle`, and an exclusive `--output` directory. Add the actual `--baseline-lock`, `--winner-lock`, or `--closure` sidecar paths when applicable. `--complete` requires the actual closed keeper receipt and runs the completion gate. A running projection preserves unknown owner end/cost values; a budget-exhausted keeper cannot become a successful closed campaign.

On normal terminal completion, the campaign controller itself writes `results/epoch2/completion_owner.json`, `results/epoch2/completion_contract_view.json`, and `results/epoch2/completion.json`. These completion files do not exist merely because an owner or trial is running; absence is not `complete_no_gain`. The final decision, rather than a successful shell exit or a count of result files, determines the scientific claim. See `COMPLETION_INTERFACE.md` for the exact receipt, raw-artifact, process, lifecycle, and gate schema.

The gate requires qualified MMM/MME/HHE controls, all required baseline repeats, complete Q controls, valid native raw replay, all attempts/costs reconciled, valid budgets, and final-phase 3+1 for any confirmed winner. It computes minimum comparable baseline area against maximum comparable winner area across the retained epoch. Earlier nonpassing comparable winner/baseline runs remain blocking. `complete_no_gain` is a distinct predeclared bounded closure with no confirmed gain and no target attainment; it is not a claim about all unmeasured actions.

## Reading and reporting the evidence

The main metric is source-Liberty leaf-cell area in `library_area`, independently recomputed from retained leaf records. Report setup feasibility, WNS/TNS, electrical applicability and coverage, proof outcome/scope, raw identities, and costs alongside area. Treat WNS = 0 as feasible without positive setup margin. Missing coverage is unknown, not zero violations. Preserve `proof_failed`, `proof_unknown`, tool errors, timeouts, and valid-but-infeasible observations distinctly in the raw outcomes and explanation.

Report complete-trial wall, nested stage wall/CPU where observed, and owner elapsed separately. Do not add nested stage times again to the full trial, omit qualification/failures, or label development effort as native execution. Local fixtures and native results must remain visibly separate in tables and plots.

The selected ASAP7 model is `qualified_revised`; independent numerical RC calibration is not established. Synthesis setup checks do not establish hold closure, routed area, reset recovery/removal, or production sign-off. The independent physical adapter ran one counted baseline pilot, which failed qualification during import with Innovus `TCLCMD-981` on `write_sdc`; placement, CTS, routing and final implementation proof were not reached. Its owner and costs are terminal, winner/repeat remained unrun under the frozen failure-stop rule, and H4 remains unassessed. See `PHYSICAL_QUALIFICATION_GAP_R9_1.md`. The flow is not native-qualified. Its first counted baseline pilot is not a free setup run: it consumes run 1 of the separate three-run allowance. Physical execution may start only after main-native quiescence and actual physical admission. It needs a separately qualified course flow and owner, baseline first, fixed geometry/pins/density/CTS/routing/seed policy, post-CTS propagated-clock setup and hold, routed rule checks, inserted-cell area, and final implementation equivalence. A single fixed-flow pair does not establish cross-seed robustness. See `physical/ADMISSION_INTERFACE.md` and `physical/execution_plan.md` from the R9 root for the independent implementation and limits; unknown native report formats remain inconclusive.

The course handoff comprises reproducible sources/configuration, all outcomes and costs, a raw-evidence index, figure-generation scripts, a report of at most six pages, and presentation material with speaker notes. Keep report sources, derived tables, and scientific completion status distinct. The scope change is user-authorized but is not evidence of instructor approval. Current formatting and privacy requirements are in `COURSE_REQUIREMENTS.md`; no submission or external message is performed by this guide.

## Read-only replay after moving the delivery package

The standalone delivery preserves the repository shape under `project/`.
After the actual main and physical owners have closed, work from the copied
`project/R9` directory. Keep `project/R8` and `project/baseline/R7` in their
provided relative positions. Supply a compatible Python environment as
described in the report package README; local runtime installations and
licensed Cadence/PDK files are external dependencies.

Historical snapshots retain their original absolute `source_root` as
provenance. The reporting resolver recognizes only the original R9 root from
the owner-bound frozen contract golden-source directory. It maps those input
lookups into this copy, requires the original byte/hash binding, and rejects
undeclared roots, prefix collisions, traversal and changed copies. It never
opens the original external path as fallback or rewrites a receipt. The
24 focused analysis checks are saved in `validation/analysis_relocation_tests_20261029.log`. Do not edit those snapshots or rewrite paths in native receipts,
frozen contracts, proof bindings or owner records. When rebuilding analysis
and report figures from another location, first create a new read-only
snapshot from the copied files so its local lookup root is the copy:

```sh
# Working directory: the delivery package's project/R9
python3 -B analysis/build_results.py --root . \
  --output results/epoch2/analysis/LOCAL_REPLAY_01
python3 docs/report_package/build_report.py \
  --snapshot results/epoch2/analysis/LOCAL_REPLAY_01 \
  --contract control/frozen/r9_1_epoch2/contract.json \
  --output-dir docs/report_package/prepared/LOCAL_REPLAY_01 --no-plots
```

Choose a new name if either output already exists. These entrypoints read
saved evidence and generate derived files; they do not run EDA, renew an
owner, or create fresh PPA. The Markdown command avoids plotting dependencies.
Omit `--no-plots` in the documented plotting environment to regenerate actual
figures. A final PDF still requires the renderer's actual closed-owner and
published-completion checks; copying files does not satisfy those gates.

The saved outcomes are terminal. A copied owner is historical evidence, not a replacement keeper or fresh execution authority. Actual relocated replay is recorded separately in the final delivery index; the commands above create only new derived outputs and never native measurements.

Actual relocation succeeded from `SHA256_R9_1_REPLAY_WORKSPACE_20261029_R2/project/R9`: all four result CSVs and four PNG renders reproduced, with zero source warnings and valid physical failure bindings. The receipt is `validation/relocated_saved_evidence_replay_20261029.json`. The initial incomplete relocation and its thirteen warnings are retained separately; no source receipt or frozen producer was rewritten.

The actual R1 delivery ZIP was completed and its key artifacts read back. Replay from `SHA256_R9_1_PROJECT_20261029_R1/project/R9` also reproduced all four CSVs and four PNGs, with zero warnings and valid original source bindings. See `validation/package_relocated_replay_R1_20261029.json` and `docs/publication/package_readback_R1_20261029.json` from the R9 root. These are saved-evidence portability results, not native reruns. Later metadata-refresh containers preserve this verified evidence and identify themselves in the outer PACKAGE_CONTENTS.json.
