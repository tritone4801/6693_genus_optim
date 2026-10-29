# Independent physical control

This local control plane prepares and operates the separately bounded physical
experiment. Importing modules, `--help`, owner `prepare`, and deployment-manifest
preparation do not start the owner, SSH, Innovus, or Conformal. Run its CLI in a
separate WSL Python interpreter so the frozen main `genus_random` runtime is never
mixed with the physical copy.

The owner is `physical/control/owner`, protocol
`SHA256_ASAP7_R9_1_PHYSICAL_20261028`. It has one immutable six-hour clock, setup
at most 600 seconds, at most three complete physical attempts of at most 7200
seconds each, and 600 seconds reserved for final owner accounting/cleanup. Each
trial includes its 60-second child cleanup reserve. Setup, waits, transfers,
failed attempts and interphase gaps remain inside the same six hours. Three
fully consumed 7200-second trials do not fit with setup and the final reserve.

`owner.prepare(contract, handoff, managed_roots=..., prestart_facts=...)` requires
an independently frozen physical contract and actual closed main-owner evidence.
The handoff schema is `r9_physical_quiescent_handoff_v1`; required fields are
`main_quiescent: true`, a nonempty `handoff_token`, and exact file references
`main_contract`, `owner_return` (actual keeper terminal JSON), and `ledger`
(main budget ledger JSONL). Each reference has `path`, `bytes`, `sha256`.
Absolute paths and R9-relative paths are accepted only within R9. Every main
admission must already have a terminal record and every phase must be closed.
This record is an execution handoff, not a new human approval step or a claim
of successful scientific completion.

The physical contract must have schema `r9_physical_contract_v1`, exact
`protocol_id`, `native_started: false`, `synthetic: false`, references
`baseline_bundle`, `baseline_main_receipt`, `main_contract`, `main_baseline_lock`,
nonempty `producer_sources`, and the separately bound `golden_manifest`.

After actual read-only prestart facts and managed roots are supplied, prepare
the owner and call `stage_package.prepare(mappings=None, facts_path=None)`.
This writes new bootstrap/deployment manifests and a conservative storage
allocation. Protected PDK data remains in the course tree. The bounds are
planning allowances, not measured peak storage. Fresh admission still checks
current quota/filesystem headroom and the existing shared NFS lock.

Root may then explicitly start `python3 -m physical.control_runtime.owner keeper`
from R9. The keeper opens `setup` once. `mutation.setup()` performs fresh
read-only observations and the two one-shot bounded mutations, closes setup,
and returns `OWNER/deploy_context.json`. Existing partial output is a stop for
same-handle reconciliation; it is never a retry permission. The campaign opens
`P` after successful setup.

For one trial, first call genuine `budget.admit_native('P',
'physical_sha_trial', run_id, cap, bindings=plan)`. The plan must include
`reproduction_id`, `owner_phase_id`, `owner_phase_start`,
`owner_envelope_sha256`, `model_id`, `experiment_id`, `input_set_sha256`,
`plan_sha256`, `execution_deadline_utc`, and `child_deadline_utc`.
The child operation ID starts with `run_id + '_'`. Call
`context.refreshed_execution_context(context_path, budget, guard, run_id, op,
plan_sha256)` exactly once. It returns the bound `physical_trial` context and
records the process claim; `job.json` must contain `kind: physical_trial`.
The worker/RemoteRunner remain responsible for actual execution and terminal
reconciliation. A pending operation blocks all later attempts. A dead keeper,
changed boot, source/contract change, fourth attempt, or renewed clock is denied.

If the keeper reaches its original deadline before a terminal observation can
return, `owner.record_terminal(budget, event)` can append the actual terminal
observation after closure. It binds the original `phase_finished` event and the
same boot clock, grants no launch credit, and preserves that phase's original
unknown costs and pending-at-close count. `budget.phases()` separately exposes
`unresolved_operations_after_reconciliation`; final cost reporting uses the
actual retained attempt receipt/late observation without rewriting history.

Offline verification: `python3 -m unittest physical.control_runtime.test_control -v`.
Tests use temporary data and mocked transport, with genuine budget and request
validators. They do not qualify Innovus, a PDK, timing, equivalence, or PPA.

The focused full-stack fixture is
`python3 -m unittest physical.control_runtime.test_roundtrip -v`. It connects
setup, actual payload construction, RemoteRunner, worker, real proof/physical
parsers and late reconciliation using test-only transport, synthetic libraries,
and Python subprocesses in place of Cadence. Its exact substitutions, discovered
integration defects and limits are recorded in `ROUNDTRIP_FINDINGS.md`.
