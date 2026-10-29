# Proposed recovery amendment - not authorized or applied

**Subsequent disposition:** the user explicitly authorized this bounded amendment
after reviewing the repair. The original producer was snapshotted and the old
keeper actually closed before live changes. The exact authorization and immutable
old-epoch lineage are in `../../control/recovery_epoch2/`. The four-module repair
and inherited-budget completion checks were then applied for a distinct epoch 2.
The proposal below records the original preauthorization request; it does not
replace the actual authorization, new freeze, or execution records. Native
replacement Q status must be read from the new owner/results, not inferred here.

This is a review package. The live producer, original frozen contract, original
owner ledger, and both original Q receipts remain unchanged. No native job was
launched to build or test this correction.

## Actual defect and narrow correction

The installed Conformal 21.20 manual documents exit status as a bit mask. Bit 4
means a non-equivalent compare point; integer 16 has only that bit. Bits 0, 1, 2,
3, 5, and 6 indicate internal error, exit before comparison, command error,
unmapped/extra outputs, aborted, and uncompared points. The read-only observation
is preserved in `../../validation/conformal_21_20_exit_status_reference_20261028.json`;
its installed source is `/tools/cadence/CONFRML/21.20/doc/Conformal_User/LEC_debug.html`.

Original negative operation `r9_705aa47d1cd2_Q_proof_02_fixture` reports exactly
one reachable non-equivalent `/error` output, 1844 equivalent points, no aborted
or uncompared points, complete verification sections, final completion marker,
and `exit -f`. Its actual exit code is 16. The frozen implementation's generic
nonzero-exit handling made it fail qualification. That original result remains
`tool_error`, `normal_completion:false`, with its original cost and producer.

The proposed patch accepts **only the declared negative-control role with exactly
exit 16**, and only after validating input bytes, real terminal/cleanup/deadline
evidence, all framed reports, the complete point inventory, precisely the intended
`/error` mismatch, all other points equivalent, zero aborted/uncompared/blackbox/
unmapped scope, all 33 public outputs, actual sequential state, five zero diagnostic
categories, affirmative full comparison coverage, normal completion marker,
final exit command, and no tool/script/fatal/internal/license error diagnostics.

The proof result remains **mismatch**, `qualified:false`; it never becomes proof
of equivalence. Only the diagnostic fixture's expected-rejection qualification
can succeed. Raw stage status remains `tool_error` and exit code remains 16;
explicit `completion_basis` carries the reviewed interpretation. Positive proofs
still require exit 0 and all normal full-scope checks. Other nonzero exit codes
are never accepted for qualification. The adapter and completion gate carry and
check the same diagnostic basis; worker acceptance alone is insufficient.

## Concrete review artifacts and local tests

- `candidate/`: proposed copies of four modules; these are not deployed.
- `exit16_expected_negative.patch`: exact unified diff against frozen live files.
- `build_candidate.py`: reproduces these copies and patch without editing live files.
- `test_repair.py`: offline replay of both actual retained Q logs plus deliberately
  corrupted derivatives. Tests cover full 33-output positive acceptance, exact
  negative rejection, all other exit-mask bits, timeout, nonterminal process,
  remaining descendants, late return, missing marker/exit/report framing,
  aborted/uncompared counts, wrong failed output, fatal/script errors, altered
  source identity, wrong diagnostic role, and missing gate interpretation binding.
- `test_results.txt`: latest local run; 20 tests passed. Mutated logs exist only
  in temporary synthetic-test directories and are removed after each test.

These replays are new **offline parser-development evidence over old native
artifacts**, not fresh proof executions, new PPA observations, or retroactive
qualification of the original epoch. `results/trials/` and retained raw logs are
read only in these tests.

## Amendment requiring explicit authorization before any native recovery

The requested exception is at most **two replacement proof-only qualification
attempts**, one positive and one negative, under a versioned corrected producer.
This increases the accounted Q fixture count from two already consumed to at
most four total. It does not erase the first two attempts or their fees/time.
It changes the frozen failure/qualification handling and therefore cannot be
silently applied to epoch 1.

The proposed bounds are mandatory:

| Quantity | Recovery rule |
|---|---|
| Original owner start | Unix UTC `1793215661.6265488` (2026-10-28 19:27:41.6265488 UTC) |
| Main absolute deadline | Unchanged: Unix UTC `1793244461.6265488` (2026-10-29 03:27:41.6265488 UTC) |
| Original Q absolute group deadline | Unchanged: Unix UTC `1793219261.6265488` (2026-10-28 20:27:41.6265488 UTC) |
| Original Q attempts | Both retained and charged; epoch 1 remains `blocked_qualification` |
| Proposed extra Q | At most two fresh positive/negative proof-only attempts; each <=900 seconds and bounded by the original Q/main deadlines |
| Candidate trial budget | Still 27 total complete trials: B<=5, E<=18, C<=4 |
| Main phase budgets | B<=5400 s, E<=14400 s, C<=5400 s; no borrowed or reset deadline |
| Reserves and resources | Original 600-second owner reserve, 60-second trial cleanup, single native job, CPU 0-7 remain |
| Comparable scientific epoch | Fresh epoch 2 starts with zero PPA trials; fresh MMM/MME/HHE and required repeats are mandatory |
| Old qualification | No cached or relabeled epoch-1 Q may qualify the corrected producer |
| Original history | Preserve all original bytes, identity, logs, failure receipt, costs, owner events, and frozen manifests |

A controller migration must be reviewed separately before applying the patch:
create an immutable amendment referencing the original binding, original start,
original UTC and boot-scoped monotonic deadlines, consumed phase costs and counts,
and new producer/contract identity. The same original absolute clock envelope
must govern all subsequent admissions. Do not overwrite the old binding or change
its historical meaning. Existing keeper/ledger invariants must not be disabled
to attach the new version. If a safe versioned binding/ledger migration cannot be
implemented and validated, do not launch the replacement Q attempts.

After authorization and migration validation, execute fresh replacement Q once
each. If either fails or the original Q deadline is exhausted, stop native science
without another retry or Q extension. If both qualify, begin the new epoch's fresh
baseline, with no prior PPA observations (none have run), and retain the original
B/E/C caps and main deadline. Candidate confirmation remains strict final 3+1,
with all same-epoch failures retained; the 1% target and 3% stretch stay unchanged.

**Current disposition:** patch and tests prepared for review only. No amendment
authorization is represented by this document, and no replacement Q is scheduled.
