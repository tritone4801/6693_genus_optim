# Offline evidence policy and conservative result analysis

This module validates the **shape, identities and decision policy of independently audited receipts**. It does not run Cadence, open SSH, register an execution owner, read the PDK, replay Conformal logs, or establish that a JSON declaration describes a real execution. It is an additive R9 consumer; R7/R8 evidence remains unchanged.

## Trust boundary

An upstream native adapter must bind the original golden RTL, candidate RTL, final netlist, SDC, physical model, tools, recipe, proof assumptions and raw evidence, then independently audit the actual native logs and process receipts. Only that upstream audit can set `audit.audited=true`. This Boolean and the supplied hashes are declarations, not cryptographic attestations supplied by this module. A successful offline validation therefore means **the imported audited receipt satisfies the R9 policy**, not that the native proof was reproduced here.

The bundled `example_contract.json` and `example_receipts.jsonl` are visibly **SYNTHETIC TEST FIXTURES**. Every receipt has `synthetic=true`. Their values, hashes, times and areas are invented solely to exercise the validator. They are rejected unless `--allow-synthetic` is supplied, and synthetic analysis never yields a native performance claim.

No resolved native contract is bundled. In particular, a new R9 SDC or toolchain identity must not be invented from a draft plan. The actual baseline, native adapter, source manifest hashing convention, installed tool identity, assumptions and constraints must be frozen and audited first.

## Commands

Run from the R9 directory, using Python's standard library only:

```bash
python3 -m protocol.evidence validate \
  --contract protocol/example_contract.json \
  --receipts protocol/example_receipts.jsonl \
  --allow-synthetic

python3 -m protocol.evidence analyze \
  --contract protocol/example_contract.json \
  --receipts protocol/example_receipts.jsonl \
  --owner-elapsed-s 90 \
  --allow-synthetic

python3 -m unittest discover -s tests -p test_protocol.py -v
```

For real independently audited receipts, use a resolved native contract and omit `--allow-synthetic`. The `validate` command returns one result per input record. `analyze` additionally returns the strongest observed static baseline, observed candidate results, conservative confirmation, and costs. Any rejected receipt or malformed JSON gives exit status 2; validated infeasible/error/timeout observations are legitimate experiment records and do not alone make the CLI fail.

## Contract

`schema` is `auto_vlsi_r9_evidence_contract_v1`. Required fields:

| Field | Meaning |
|---|---|
| `identity.golden_sources_sha256` | Aggregate identity of the ordered **original** RTL sources; use the native manifest producer's frozen hashing convention. |
| `identity.constraints_sha256` | Frozen SDC/constraint-manifest identity. |
| `identity.model_id`, `identity.toolchain_id` | Exact resolved model and toolchain identifiers. |
| `recipes` | Map from admitted recipe ID to its immutable recipe SHA-256. |
| `variants` | Map from variant ID to its immutable candidate source-set SHA-256. |
| `original_variant_id` | Defaults to `original`; this variant must equal the original golden source identity. |
| `baseline_recipes` | Predeclared original-RTL static controls, normally `MMM`, `MME`, `HHE`; any later admitted standard flow must be explicitly included before the affected comparison. |
| `proof_assumptions_sha256` | Identity of the frozen proof assumptions/scope; equal source bytes alone do not qualify altered reset assumptions. |
| `expected_output_bits` | Full declared public-output coverage; 33 for the unchanged SHA256 wrapper. |
| `required_repeat_count` | At least 2; set **3 for the planned R9 campaign**. The generic fixture uses 2. |
| `target_gain_min`, `target_gain_stretch` | Default 0.01 and 0.03. These are targets, not promised measured improvements. |

`contract.schema.json` describes the structural fields. The Python validator additionally enforces relationships between them.

## Receipt schema and classification

Each JSONL record uses `schema=auto_vlsi_r9_receipt_v1`, a unique `run_id`, `synthetic`, `fresh_execution`, `role`, `execution_status`, `identity`, `candidate` and `timing`. `role` is `baseline`, `search`, `confirmation` or `diagnostic`.

For a normally completed observation, the receipt also supplies `audit`, `netlist_sha256`, `proof`, and (after a passing proof) `measurement`. The reference `receipt.schema.json` describes the structural shape; equality of hashes, complete timing costs and scientific eligibility are additionally enforced in Python.

| Output status | Interpretation | Eligible for the area objective? |
|---|---|---|
| `valid_feasible` | Normal completion, audited identities, original-golden-to-final-netlist proof and all declared timing/electrical gates pass. | Yes, within the imported receipt's declared scope. |
| `valid_infeasible` | Complete audited evidence and equivalence pass, but a timing or applicable electrical limit fails. | No. |
| `tool_error` | Tool execution error with its observed cost. | No. |
| `timeout` | Execution time limit reached with its observed cost. | No. |
| `proof_unknown` | Original-golden-to-final-netlist proof absent, unrun or inconclusive. | No. |
| `proof_failed` | The bound original-golden-to-final-netlist proof reports failure. | No. |
| `incomplete` | Execution not terminal; recorded elapsed time may still be a lower bound. | No. |
| `rejected` | Malformed fields, conflicting identities, scope violation or other import-policy error. | No; a campaign-level confirmation is blocked pending audit. |

A missing proof becomes `proof_unknown`. A purported passing proof of **candidate RTL → candidate netlist** is rejected as the wrong scope. The required final scope is `original_rtl_to_final_netlist`, with matching original golden, candidate sources, revised final netlist and proof-assumption identities. No blackboxes, cutpoints or unexplained unmapped points are allowed. Full-top, reset preservation and normal proof completion must be independently established.

`covered_public_output_bits` includes directly compared outputs **and any separately audited unconditional constant-output proof**. It is not a fabricated native compare-point count: the SHA256 wrapper's constant `error` output must remain explicitly covered even when the checker removes it from ordinary point comparisons. This module does not establish that coverage from the log.

Area is positive finite `area_library_area` with `area_basis=source_liberty_leaf_sum` and successful independent area-consistency audit. `setup_wns_s >= 0`, zero TNS and zero setup violations are required. **WNS=0 produces `positive_setup_margin=false`**. Boolean, NaN and infinity values are not accepted as numbers.

Every electrical rule has explicit applicability. Applicable transition/capacitance/fanout rules have integer violation counts; a non-applicable rule has `null`, not an invented zero. Unknown timing/electrical coverage, a failed SDC audit, or a failed area audit is rejected, rather than classified as valid infeasibility.

## Baselines and confirmation

The baseline is the minimum area among fresh, feasible, original-RTL `baseline` records whose recipes belong to `baseline_recipes`. All predeclared recipes must have at least one fully qualified feasible or infeasible observation before a confirmed comparison is possible. A tool error or unrun HHE cannot silently remove that static control.

The selected strongest baseline must have at least `required_repeat_count` fresh, distinct raw-evidence identities. A candidate needs the same minimum, including at least one `confirmation` record. Changing a run name while reusing the same raw-evidence hash does not create an independent repeat. Historical/cached receipts do not supply fresh repetitions. A nonpassing fresh repeat of the selected baseline or candidate blocks its conservative confirmation; the analyzer never silently discards that repeat.

**Campaign completion is a separate gate.** This generic analyzer requires at least one confirmation within the configured repeat minimum. The planned R9 owner must additionally verify **three new final-phase winner trials and one new final-phase baseline trial**, with phase identities and all costs accounted for. An analyzer `target_status` is not, by itself, evidence that the R9 campaign completion plan was fulfilled.

For each eligible repeated candidate, the computed conservative gain is:

\[
g_\text{confirmed} =
\frac{\min(A_\text{baseline repeats})-\max(A_\text{candidate repeats})}
{\min(A_\text{baseline repeats})}.
\]

The best *observed* area is also reported, but labeled unconfirmed. This repeat envelope is a conservative engineering check, not a statistical confidence interval, proof of global optimality, or proof of optimizer superiority. Equal-budget algorithm comparisons require a separately frozen search protocol and information permissions.

Both RTL-plus-recipe changes and recipe-only changes can be analyzed. The raw evidence must still prove the original design against the final netlist in both cases.

## Time and CPU accounting

Every status carries finite, nonnegative observed `complete_wall_s`. Native stage walls are nested components: their sum cannot exceed the full trial wall, and they are never added to it a second time. `cost_final=false` explicitly marks unfinished accounting. If owner elapsed endpoints are supplied for a trial, they must enclose that trial's complete wall time.

For this **serial** flow, supplied `--owner-elapsed-s` must be at least the sum of observed trial walls. The difference is reported as owner time outside trials (selection, inter-trial work and waits). Supply receipts from the same accounting scope; per-method owners should be analyzed separately unless their intervals were explicitly normalized. Error/timeout/unknown costs are included. Rejected records retain any well-formed observed cost, but block final accounting/confirmation until resolved.

Actual CPU consumption is reported only when all input records provide independently measured `measured_cpu_s`. The module never computes CPU seconds as eight cores multiplied by wall time.

## Limits

This module does not enforce server admission, remote process ownership, budgets, source generation, native proof semantics, CTS, hold closure, recovery/removal, physical DRC, routed RC, or publication. Those responsibilities stay with the native adapter and independently audited flow. The current delivery has no new native R9 measurement and no demonstrated 1%–3% area reduction.
