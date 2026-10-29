# SHA224/SHA256: Carry-Save Rounds and Wrapper Representations

Shangqi Han | EECS E6693 | R9.2 | 2026-10-29 20:59 UTC

## Abstract

The conservative confirmed library-area reduction is **0.124085%**, below the 1% objective and the 3% stretch goal. The published decision is **complete_below_target**. We study nine RTL variants across three synthesis recipes under
the same complete top-level interface and 1 ns contract. The preserved record
contains 27 retained attempts, 25 current PPA attempts, 25 qualified feasible PPA observations and 0 pending attempts. Area denotes source-Liberty leaf-cell area in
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

The bound finite local regression covers nine production candidates. Each candidate passes 23 known-answer tests and 528 directed wrapper checks across 9,358 simulated cycles. Each of the four CSA candidates passes 6,678 generated-RTL arithmetic samples. These are finite simulation observations, not Conformal equivalence, Genus PPA or admission. State-check invocations are not independent random samples.

These finite checks exercise both SHA modes, known answers, wrapper addresses,
reset, busy writes and digest behavior. They do not establish arbitrary
four-state equivalence. Each non-original candidate still needs complete
original-to-candidate proof, and every measured mapped implementation needs
fresh original-to-final-netlist proof, complete setup and electrical checks.
Saved native Q fixtures: positive EQ (1); deliberate negative NON-EQ detection (1). Rotate16/queue remain outside the production domain;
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
repeats are not a confidence interval. The published cohort uses original/MME: min B=1304.25390 over 4 comparable runs; round_csa_t1/MMM: max W=1302.63552 over 4 comparable runs. All cohort run IDs remain in the companion model.

## 4. Observed results

**Table 1. Nine-variant by three-recipe coverage.** Each entry is feasible
minimum area followed by F/I/X/P attempt counts: feasible, infeasible,
nonqualified terminal, pending. A dash means no feasible area observation;
zero counts mean no attempt in that cell. Infeasible and failed rows never
supply the area minimum. Full ranges, timing, proofs and all attempts remain
in the companion CSV/model.

| ID | MMM: area; F/I/X/P | MME: area; F/I/X/P | HHE: area; F/I/X/P |
| --- | --- | --- | --- |
| V0 | 1305.085; 1/0/0/0 | 1304.254; 4/0/0/0 | 1311.150; 1/0/0/0 |
| V1 | 1303.802; 1/0/0/0 | 1303.569; 1/0/0/0 | 1313.439; 1/0/0/0 |
| V2 | 1302.636; 4/0/0/0 | 1302.985; 1/0/0/0 | 1309.940; 1/0/0/0 |
| V3 | -; 0/0/0/0 | 1311.821; 1/0/0/0 | -; 0/0/0/0 |
| V4 | 1304.720; 1/0/0/0 | 1303.889; 1/0/0/0 | 1311.194; 1/0/0/0 |
| V5 | 1304.720; 1/0/0/0 | 1303.889; 1/0/0/0 | 1311.296; 1/0/0/0 |
| V6 | -; 0/0/0/0 | 1304.254; 1/0/0/0 | -; 0/0/0/0 |
| V7 | -; 0/0/0/0 | 1311.456; 1/0/0/0 | -; 0/0/0/0 |
| V8 | -; 0/0/0/0 | 1311.821; 1/0/0/0 | -; 0/0/0/0 |

**Table 2. Pilot cell composition: same-recipe panel (MME).** Counts use complete saved cell-type
inventories; missing evidence stays unknown. This qualified subset supplements
the coverage table with first qualified E observations in the strongest
baseline's recipe. A selected or confirmed candidate in another recipe is
described separately below. All failed, infeasible and pending attempts remain in the
full CSV/model and their costs remain included.

Same-recipe screening panel: **MME**. Reference: `r9_8e380e435937_B_02`, original/MME, area 1304.25390; the smallest observed qualified baseline selects the recipe. Each other row is the first accepted feasible E/pilot for that variant under this recipe in saved trial order. Area delta is pilot minus this single reference (negative is smaller), a screening comparison, not min-B/max-W confirmation. It does not substitute the selected/confirmed candidate under another recipe into this panel.

| ID | Area delta | Leaves | DFF | FAx |
| --- | --- | --- | --- | --- |
| V0 | +0.00000 | 8296 | 1806 | 178 |
| V1 | -0.68526 | 8305 | 1806 | 181 |
| V2 | -1.26846 | 8273 | 1806 | 180 |
| V3 | +7.56702 | 8357 | 1806 | 239 |
| V4 | -0.36450 | 8288 | 1806 | 178 |
| V5 | -0.36450 | 8288 | 1806 | 178 |
| V6 | +0.00000 | 8296 | 1806 | 178 |
| V7 | +7.20252 | 8349 | 1806 | 239 |
| V8 | +7.56702 | 8357 | 1806 | 239 |

Named cell counts and hierarchy parent names cannot prove CSA connections,
shared arithmetic, removal of constants/state, or confirmed area benefit.

The snapshot reports 25 feasible mapped artifacts: 25 raw-byte, 19 comment-stripped text, and 15 histogram classes. These identities do not establish topology equivalence. All 27 mapped-diagnostic rows remain in the companion CSV/model. Selected diagnostics use the strict published min-B/max-W cohort, chosen before checking mapping availability. Recipes differ (MME versus MMM); this supports only a joint RTL/recipe observation. Published cohort minimum baseline, V0/original/MME (`r9_8e380e435937_B_02`), area 1304.25390, reports 8296 leaves, 1806 DFF-named and 178 FAx-named cells. Its reported worst setup path is `(R) core/w_mem_inst_w_ctr_reg_reg[3]/CLK` to `(R) core/e_reg_reg[31]/D`. Published cohort maximum comparable winner, V2/round_csa_t1/MMM (`r9_8e380e435937_E_10`), area 1302.63552, reports 8268 leaves, 1806 DFF-named and 184 FAx-named cells. Its reported worst setup path is `(R) core/w_mem_inst_w_mem_reg[1][4]/CLK` to `(R) core/a_reg_reg[31]/D`. Fresh incumbent reference only, V1/combo_t1_w0_b1_d1/MME (`r9_8e380e435937_E_01`), area 1303.56864, reports 8305 leaves, 1806 DFF-named and 181 FAx-named cells. Its reported worst setup path is `(R) core/w_mem_inst_w_mem_reg[1][8]/CLK` to `(R) core/a_reg_reg[31]/D`. Cell names and endpoint changes do not reconstruct CSA connectivity or prove causal area savings.

![Observed qualified area and setup slack; feasible and infeasible points remain distinguished.](figures/area_setup.png)

![Observed area by owner elapsed time; unsuccessful attempts retain costs.](figures/area_elapsed.png)

**Retained unsuccessful or unresolved work.** No current PPA nonqualified-terminal or pending record is present; infeasible observations remain in Table 1 and the companion ledger.
Published completion reasons: none recorded. Snapshot reporting warnings: none recorded.

## 5. Costs

**Table 3. Actual cost scopes (seconds).** Wall/partial reports a complete wall
interval or an observed partial interval, never their sum. Native and CPU
columns show complete totals when known, otherwise labeled known subtotals.
Owner totals contain phase components; nested native/CPU times are not added
to owner or phase wall. Development and physical work have independent scopes.

| Scope / status; role | Wall / partial | Native / CPU |
| --- | --- | --- |
| development / pre-native partial; independent | partial 2642.661 | unknown / unknown |
| qualification / terminal; component | 194.999 | 55.651 / 25.311 |
| baseline / terminal; component | 2639.371 | 2445.905 / 1318.133 |
| candidate / terminal; component | 9046.258 | 8326.550 / 4520.126 |
| confirmation / terminal; component | 2442.143 | 2222.104 / 1194.175 |
| physical / unqualified; independent | 508.469 | 198.888 / 64.254 |
| owner / closed; total | 14322.867 | 13050.210 / 7057.744 |

All successful, failed, unknown and partial rows remain in
`trial_results.csv`, `cost_breakdown.csv` and `report_model.json` beside this
report. Historical R9.1 time is excluded from the fresh R9.2 owner. Untimed
development is unknown, not zero or estimated labor hours. Unknown total native/CPU durations retain their known subtotals; all original cost rows, evidence paths and finality flags are preserved in the companion CSV.

## 6. Physical scope and limitations

The actual R9.2 disposition is **physical_unqualified**, terminal with zero
unresolved operations. Its first original/MME baseline pilot stopped during
import in matched Innovus **21.16-s078_1**. The frozen helper invoked
`::write_sdc -view R9_TT`: Tcl returned code 0 and 76,593 characters across 279
lines of SDC-like constraint text, but **no new file artifact** was discovered.
The helper raised `Expected exactly one new write_sdc output, found 0` and
restored its working directory. This is a failure of the file-discovery
interface assumption, not an unsupported-command or empty-return diagnosis.
Completeness or equivalence of the returned text was not established.

Only the import-stage BEGIN marker was reached; import did not qualify.
No placement, CTS, routing, postroute STA, final physical LEC, winner trial or
baseline-winner routed comparison ran. Native and Innovus exit codes were 1;
keeper/controller sessions 13589/12918 returned 0 after closing the control
workflow. The comparison stopped without retry. There is no qualified routed
area, timing or retained-gain result, and no evidence that physical repair
erased the independently confirmed synthesis gain.

The independent physical owner used **508.469 s**. Its complete pilot used
280.883 s, including 198.888 s native-worker wall and 64.254 CPU-s; these are
nested scopes and are not summed or added to the 14,322.867 s main owner.
The raw stdout, helper evidence, worker result and actual terminal receipts
are linked in the companion `physical_failure_notes.md`.

The ASAP7 LVT/TT model remains `qualified_revised`; independent numerical RC
calibration is unresolved. The confirmed synthesis result is limited to this
single TT, 1 ns, sampled RTL/recipe study. Original/MME versus T1/MMM is a
joint RTL-plus-recipe comparison. It establishes neither the 1% target nor
multicorner, cross-seed, antenna/fill or production sign-off. The historical
R9.1 SDC failure stays separate from this observed R9.2 interface failure.

User authorization does not establish instructor approval. This report
performs no submission or external communication.

## Evidence and reproducibility

Snapshot `post_physical_20261029_r1`; epoch `r9_2_epoch1`. The exact frozen contract SHA-256 is `905d1ec92a843fadb375f0f7f3e39ac68f346eb5da8206523a107a2cd0cf9322`. The accompanying original CSVs, `evidence_index.json`, frozen
contract copy, complete model and build/render receipts retain source byte
identities and the actual saved decision. Mapping/path summaries are
descriptive diagnostics, not causal attribution or independent equivalence.

## References

FIPS 180-4 supplies the algorithm semantics [1]. Genus's own arithmetic and
timing optimizations [2] motivate mapped measurements; budgeted flow tuning
[3] is methodological background. This project does not implement FIST's
machine-learning model, reproduce its reported gains, or claim FIPS certification.

[1] NIST. Secure Hash Standard (SHS). FIPS PUB 180-4, August 2015.
DOI: 10.6028/NIST.FIPS.180-4.
https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf

[2] Paul McLellan. Under the Hood of Genus. Cadence Breakfast Bytes,
25 June 2020.
https://community.cadence.com/cadence_blogs_8/b/breakfast-bytes/posts/under-the-hood-of-genus

[3] Zhiyao Xie et al. FIST: A Feature-Importance Sampling and Tree-Based
Method for Automatic Design Flow Parameter Tuning. ASP-DAC, 2020.
https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf
