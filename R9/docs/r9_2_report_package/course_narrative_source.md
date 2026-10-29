# SHA224/SHA256: Carry-Save Rounds and Wrapper Representations

Shangqi Han | EECS E6693 | R9.2 | {{SNAPSHOT_LABEL}}

## Abstract

{{OUTCOME}} We study nine RTL variants across three synthesis recipes under
the same complete top-level interface and 1 ns contract. The preserved record
contains {{ATTEMPT_COUNTS}}. Area denotes source-Liberty leaf-cell area in
`library_area`, not floorplan area or power. This report describes one bounded
adaptive study; unmeasured actions and unsuccessful attempts remain explicit.

## 1. Objective and implementation

The objective is at least 1% area reduction against the strongest fresh,
qualified original-RTL baseline; 3% is a stretch. The full `sha256` design keeps
all 33 public output bits, SHA224/SHA256 operation, reset, busy preload, digest
snapshot, latency and throughput. Clock period/uncertainty remain 1000/50 ps,
input/output delays 20/200 ps, with the frozen load and electrical limits.
No pipeline stage, state reduction, retiming, clock gating, extra Vt, macro or
relaxed assumptions are introduced. The old incumbent is a registered
remeasurement reference; only fresh accepted observations can enter R9.2
comparisons, and its historical area is excluded from the denominator.

The T1 candidate compresses five modulo-2^32 operands into a shared sum/carry
pair; each carry shifts left by one with the overflow discarded. The fused
round retains the shared T1 representation through the a/e branches, leaving
final carry propagation at the endpoints. All new signals are combinational.
Flat, banked and onehot wrappers rewrite complete read/write decode and mux
representations while retaining block registers, control/status, digest slices
and invalid-address defaults. Two fused-round/wrapper combinations probe
interactions. V0 is original; V1 the R9.1 incumbent; V2 T1 CSA; V3 fused round;
V4 flat wrapper; V5 banked wrapper; V6 onehot wrapper; V7 fused+banked; and V8
fused+onehot. The companion model records all exact variant identifiers.

## 2. Correctness and qualification

{{LOCAL_EVIDENCE}}

These finite checks exercise both SHA modes, known answers, wrapper addresses,
reset, busy writes and digest behavior. They do not establish arbitrary
four-state equivalence. Each non-original candidate still needs complete
original-to-candidate proof, and every measured mapped implementation needs
fresh original-to-final-netlist proof, complete setup and electrical checks.
{{QUALIFICATION_COUNTS}} Rotate16/queue remain outside the production domain;
optional diagnostics cannot admit a structural native lane. An explicit CSA
expression alone proves neither mapped topology nor physical benefit.

## 3. Frozen experiment

A fresh eight-hour owner bounds Q/B/E/C to 1/1.5/4/1.5 hours and B/E/C to
5/18/4 attempts. Q runs one positive and one deliberate negative fixture.
Native work is serial on CPU 0-7 with eight Genus threads. B first measures
original MMM/MME/HHE, selects the smallest qualified feasible recipe, then
repeats it twice. E follows the eight preregistered pilots (first six minimum
scope); subsequent recipe crosses require a qualified improvement and obey
the frozen gain/wall ordering and mechanism caps. MMM/MME/HHE denote the
frozen synthesis-effort recipes. This is adaptive sampled coverage, not a full
27-action experiment or a global optimum. Failed attempts consume their
attempts and costs; automatic retries and clock resets are excluded.

C requires three new winner trials and one new selected-baseline trial. Final
gain is `(min B - max W) / min B` over all comparable fresh observations,
using the strongest qualified original denominator. Earlier comparable
failures remain blocking. A discovery minimum is not confirmation, and these
repeats are not a confidence interval. {{CONFIRMATION}}

## 4. Observed results

**Table 1. Nine-variant by three-recipe coverage.** Each entry is feasible
minimum area followed by F/I/X/P attempt counts: feasible, infeasible,
nonqualified terminal, pending. A dash means no feasible area observation;
zero counts mean no attempt in that cell. Infeasible and failed rows never
supply the area minimum. Full ranges, timing, proofs and all attempts remain
in the companion CSV/model.

{{COVERAGE}}

**Table 2. Pilot cell composition: same-recipe panel ({{PILOT_RECIPE}}).** Counts use complete saved cell-type
inventories; missing evidence stays unknown. This qualified subset supplements
the coverage table with first qualified E observations in the strongest
baseline's recipe. A selected or confirmed candidate in another recipe is
described separately below. All failed, infeasible and pending attempts remain in the
full CSV/model and their costs remain included.

{{PILOT_CELL_COMPOSITION}}

Named cell counts and hierarchy parent names cannot prove CSA connections,
shared arithmetic, removal of constants/state, or confirmed area benefit.

{{MAPPING_EVIDENCE}}

{{FIGURES}}

**Retained unsuccessful or unresolved work.** {{FAILURES}}
{{COMPLETION_REASONS}} {{WARNINGS}}

## 5. Costs

**Table 3. Actual cost scopes (seconds).** Wall/partial reports a complete wall
interval or an observed partial interval, never their sum. Native and CPU
columns show complete totals when known, otherwise labeled known subtotals.
Owner totals contain phase components; nested native/CPU times are not added
to owner or phase wall. Development and physical work have independent scopes.

{{COSTS}}

All successful, failed, unknown and partial rows remain in
`trial_results.csv`, `cost_breakdown.csv` and `report_model.json` beside this
report. Historical R9.1 time is excluded from the fresh R9.2 owner. Untimed
development is unknown, not zero or estimated labor hours. {{COST_LIMITS}}

## 6. Physical scope and limitations

{{PHYSICAL}}

The ASAP7 LVT/TT model remains `qualified_revised`; independent numerical RC
calibration is unresolved. R9.1's retained `physical_unqualified` write_sdc
import failure is historical evidence, not an R9.2 routed measurement or a
verified repair. Any R9.2 physical follow-up first qualifies the actual
installed import/SDC interface and original baseline, then compares a
confirmed winner under the same flow. Synthesis area never substitutes for
postroute area. Fixed-flow TT observations do not establish cross-seed
robustness, multicorner closure, antenna/fill closure or production sign-off.

{{LIMITATION}} User authorization does not establish instructor approval.
This report performs no submission or external communication.

## Evidence and reproducibility

{{PROVENANCE}} The accompanying original CSVs, `evidence_index.json`, frozen
contract copy, complete model and build/render receipts retain source byte
identities and the actual saved decision. Mapping/path summaries are
descriptive diagnostics, not causal attribution or independent equivalence.
