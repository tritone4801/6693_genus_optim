# R9.1 reproduction and operator guide

This guide describes the implemented interfaces and the intended execution order. It does not certify that a native campaign has completed. Read `../PROJECT_STATE.json`, the actual owner ledger, pending-operation records, and the latest completion result for current status. `PROPOSAL_R9_1.md` is the revised research plan; the earlier proposal remains historical.

**Epoch-2 amendment:** epoch 1 is retained as `blocked_qualification` after the
negative fixture exposed Conformal exit-16 interpretation in the frozen parser.
The explicit authorization and immutable old lineage are under
`control/recovery_epoch2/`. The corrected epoch uses the current paths in
`tools/r9_config.py`: owner `control/owner_r9_1_epoch2`, results `results/epoch2`,
trial controls `control/epoch2/trials`, selections `control/epoch2/selections`,
and controller records `control/epoch2/campaign`. The old paths discussed below
remain the epoch-1 archive; substitute these current configured paths when
operating epoch 2. Do not reopen the old keeper or overwrite its records.
Both epochs share the original absolute eight-hour deadline and original Q
deadline. Only two additional proof-only Q attempts were authorized; B/E/C
remain 5/18/4 fresh PPA attempts. See `COMPLETION_INTERFACE.md` for the checked
lineage and exact acceptance conditions.

## Workspace and authorities

The Windows workspace is `D:\Cadence_projects\6693_genus_optim\R9`; its WSL path is `/mnt/d/Cadence_projects/6693_genus_optim/R9`. The sibling `R8` and `baseline/R7` directories retain historical sources, evidence, and selected technology provenance. They are not reopened owners or fresh measurements. The pinned original four-file source set is `golden/`. Candidate sources are generated into separate directories.

Read the project `AGENTS.md`, `CODEX_EXECUTION_GUIDE_ZH.md`, `config/r9_1_policy.json`, and `config/r9_budget.json` before operating. The actual frozen `contract.json` and owner binding establish the campaign's content and execution authority. A model name, filename, or copied log alone does not establish identity. Keep the course repository private; credentials and proprietary technology files are not submission artifacts.

For human-facing remote access, follow the current `D:\PICO\CADENCE_SSH_CURRENT_POINTER.json` and MobaXterm bridge instructions. The current R9.1 execution policy explicitly selects **cadpc12.ee.columbia.edu**, one native job, CPU affinity 0–7. A pointer aimed at another endpoint must not silently redirect this campaign. Passwords and MFA stay interactive. The established WSL/OpenSSH bridge is the structured execution plane after the MobaXterm entry. This synthesis/proof workflow does not require a Virtuoso library session; it also does not establish Virtuoso health.

The configured remote working root is `/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_20261028`. Treat it according to its actual storage disposition: results require local return and readback, and remote persistence is not assumed. Loss or interrupted observation consumes the existing attempt and elapsed time; it does not authorize replacement execution.

## Local development reproduction

Commands below run from the R9 directory. Use a new output name each time. Local software tests use synthetic fixtures in temporary directories; passing them is not native qualification.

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

## Freeze without opening an owner

Actual tool/version and technology observations are inputs to freezing. A saved observation must be at most one hour old at freeze. It is not admission for a later launch. `tools/r9_environment_observe.py` performs read-only identity checks plus tool version probes over the established connection; a version probe may initialize a tool temporary directory. It does not run a synthesis or proof workload.

The selected/preparation JSON used by the controller must reside under R9. The current copied metadata paths are `config/native_inputs/selected_inputs.json` and `config/native_inputs/preparation.json`; the library content itself remains in its selected authorized location.

```sh
python3 tools/r9_freeze.py --preview \
  --environment control/development/environment_observation.json \
  --campaign-id NEW_CAMPAIGN_ID --epoch-id NEW_EPOCH_ID --owner-id NEW_OWNER_ID \
  --selected config/native_inputs/selected_inputs.json \
  --preparation config/native_inputs/preparation.json
```

This is an example with explicit placeholders; it must not be used to rename or reset an existing owner. `--preview` creates only temporary local candidates. For a genuinely new registered campaign, replace `--preview` with `--freeze control/NEW_FROZEN_BUNDLE` to save an exclusive bundle. Freeze itself launches no owner or native EDA. The bundle binds the actual technology, toolchain, producer, source catalog, policy, budget, and proof semantics, and creates the predeclared negative fixture. The effective constraint identity comes from the actual source Tcl and semantics; each native trial separately retains its generated `final.sdc`.

## Native owner and serial controller

These are state-changing operational steps, not a smoke test. First inspect whether `control/owner_r9_1` and its keeper identity already exist. For an existing owner, recover its exact state and remaining budget. Do not prepare or start another keeper. The owner command's `prepare` action is local and does not start the clock; `keeper` opens `Q_resources` and starts the nonrenewable native clock.

For a new owner, the intended sequence is:

1. Freeze the complete producer and contract; retain current local tests and actual environment observations.
2. Run `tools/r9_owner.py prepare --contract <FROZEN_CONTRACT>` once. Prepare the explicit bootstrap/deployment manifests and allocation under that owner using `tools/r9_stage_package.py <MAPPINGS_JSON>`. Check that its required managed-root, prestart-fact, and deployment inputs exist. These local preparation steps do not establish resource admission.
3. Start `tools/r9_owner.py keeper` once in the established WSL clock domain, with its output retained. Its PID, process birth, boot ID, and deadlines identify the owner. Keep the keeper alive while operating the controller.
4. Run `tools/r9_run_campaign.py --contract <FROZEN_CONTRACT> --dry-run` to inspect the next local intent. This requires the prepared owner/keeper records, but does not start a native operation or change selection records.
5. Run the same controller without `--dry-run` for authorized native execution. It performs bounded resource setup under `Q_resources`, then serial qualification, baselines, pilots/refinement, and conditional confirmation. The controller neither creates nor restarts the owner. Fresh resource/quota/license requirements remain active for admission.

The separate lower-level `tools/r9_execute.py --request <REQUEST_JSON> --contract <FROZEN_CONTRACT> --dry-run` builds a local payload preview. Real execution additionally requires the actual `--context` and an active appropriate owner phase. Normal operation should let the campaign controller create requests and call this entry point, preserving its once-only identifiers.

The exact native caps are:

| Accounting domain | Limit and behavior |
|---|---|
| Development | Actual effort recorded separately; no one-hour implementation promise |
| Main native owner | 28,800 seconds, final 600 seconds reserved, one native job |
| Q resources + proof | 3,600 seconds combined; at most two predeclared proof-only fixtures, 900 seconds each |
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
| `control/owner_r9_1/binding.json` and `envelope.json` | Frozen owner inputs and budget |
| `control/owner_r9_1/keeper_identity.json`, `keeper_return.json`, `ledger.jsonl` | Actual clock/process identity, phase admissions, terminations and costs |
| `control/campaign/controller.jsonl`, `progress.json`, `attention.json` | Controller intentions, progress, or required recovery |
| `control/campaign/requests/` and `control/trials/<run_id>/` | Request, admission plan, execution, and retained failure evidence |
| `runs/remote_control/<operation_id>/` | Remote launch intent and the exact operation handle |
| `results/trials/` and `results/lifecycle.jsonl` | Normalized per-trial evidence and actual lifecycle events |
| `control/selections/` | Immutable baseline, branch, winner, and study-closure sidecars |
| `PROJECT_PENDING_OPERATION.json`, when present | An unresolved original operation; never permission to retry |

A transport timeout does not prove the remote process stopped. Reconcile the original operation's process birth/boot and terminal/cleanup observations. Do not relaunch with a new name, fill in missing lifecycle states, delete failures, or use process-name-wide termination. A controller restart may resume only the same existing owner and preserved identities; it cannot reset deadlines. If actual evidence remains unknown or rejected, the outcome remains partial or invalid.

The controller writes selection sidecars with `schema:r9_1_selection_sidecar_v1`, `kind`, `owner_id`, the frozen `contract_sha256`, and `value`. It never edits `contract.json`. `tools/r9_completion_inputs.py` consumes those same wrappers and rejects another owner/contract, the wrong kind, a bare unbound payload, or a duplicate lock already in the frozen contract.

For independent offline replay, provide the retained normalized receipts as JSONL and the actual lifecycle JSONL, without changing any record. The projection command accepts `--contract`, `--owner`, `--receipts`, `--lifecycle`, and an exclusive `--output` directory. Add the actual `--baseline-lock`, `--winner-lock`, or `--closure` sidecar paths when applicable. `--complete` requires the actual closed keeper receipt and runs the completion gate. A running projection preserves unknown owner end/cost values; a budget-exhausted keeper cannot become a successful closed campaign.

On normal terminal completion, the campaign controller itself writes `results/completion_owner.json`, `results/completion_contract_view.json`, and `results/completion.json`. The final decision, rather than a successful shell exit or a count of result files, determines the scientific claim. See `COMPLETION_INTERFACE.md` for the exact receipt, raw-artifact, process, lifecycle, and gate schema.

The gate requires qualified MMM/MME/HHE controls, all required baseline repeats, complete Q controls, valid native raw replay, all attempts/costs reconciled, valid budgets, and final-phase 3+1 for any confirmed winner. It computes minimum comparable baseline area against maximum comparable winner area across the retained epoch. Earlier nonpassing comparable winner/baseline runs remain blocking. `complete_no_gain` is a distinct predeclared bounded closure with no confirmed gain and no target attainment; it is not a claim about all unmeasured actions.

## Reading and reporting the evidence

The main metric is source-Liberty leaf-cell area in `library_area`, independently recomputed from retained leaf records. Report setup feasibility, WNS/TNS, electrical applicability and coverage, proof outcome/scope, raw identities, and costs alongside area. Treat WNS = 0 as feasible without positive setup margin. Missing coverage is unknown, not zero violations. Preserve `proof_failed`, `proof_unknown`, tool errors, timeouts, and valid-but-infeasible observations distinctly in the raw outcomes and explanation.

Report complete-trial wall, nested stage wall/CPU where observed, and owner elapsed separately. Do not add nested stage times again to the full trial, omit qualification/failures, or label development effort as native execution. Local fixtures and native results must remain visibly separate in tables and plots.

The selected ASAP7 model is `qualified_revised`; independent numerical RC calibration is not established. Synthesis setup checks do not establish hold closure, routed area, reset recovery/removal, or production sign-off. Conditional physical work needs a separately qualified course flow and owner, baseline first, fixed geometry/pins/density/CTS/routing/seed policy, post-CTS propagated-clock setup and hold, routed rule checks, inserted-cell area, and final implementation equivalence. A single fixed-flow pair does not establish cross-seed robustness.

The course handoff comprises reproducible sources/configuration, all outcomes and costs, a raw-evidence index, figure-generation scripts, a report of at most six pages, and presentation material with speaker notes. Keep report sources, derived tables, and scientific completion status distinct. The scope change is user-authorized but is not evidence of instructor approval. Current formatting and privacy requirements are in `COURSE_REQUIREMENTS.md`; no submission or external message is performed by this guide.
