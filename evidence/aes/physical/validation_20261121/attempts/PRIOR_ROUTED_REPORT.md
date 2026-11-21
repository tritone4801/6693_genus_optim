# AES single-winner physical result

The selected AES winner completed routing, parasitic extraction and original-RTL-to-final-netlist equivalence. Both extracted setup and hold fail the frozen 1 ns timing requirements. The sealed result records `flow_status = ROUTED`, `validation_status = INCOMPLETE_EVIDENCE` and `design_meets_frozen_constraints = null`, with failed and unresolved gates listed separately. The result was committed at 10,991.689 s of the original 16,200 s context. [Sealed result](final/FINAL_PHYSICAL_RESULT.json) · [Post-commit clock observation](final/acceptance/post_commit_observation.json)

## Design and final state

| Item | Recorded value |
| --- | --- |
| Synthesis source and trial | `AUTO_VLSI_COMPARISON_V1_SEED20261108_JOINT_GUIDED/trial_0016` |
| Selected implementations | `forward:explorer_normal` and `inverse:nist_low_depth` |
| Accepted Genus recipe | MHE, medium generic, high map, extreme opt |
| Synthesis evidence revision | `65a4b910595572334725c06cada47132678eca3e` |
| Physical implementation revision | `0eda8295a6e9e3752d9f52d4781a5441103bdfea` |
| Native context | `route_frozen_2118_03` |
| Mapped input SHA-256 | `8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81` |
| Final netlist SHA-256 | `f768829d1b6091a70340754bf820ec64626065542b9bc39e15528781390028de` |
| Final DEF SHA-256 | `8bc38250a1217e584dffaefa64973abfe3b4a53b5923206377e0048c48a5d30f` |
| Final SPEF SHA-256 | `0be4a9bdb8541eee4b15f3810841d2d985b197002a753ce384e0a63d6843e649` |

The physical run used Innovus 21.18-s099_1 and Conformal 21.20-s200 on the predictive ASAP7 LVT TT platform. The final extraction and STA are bound to `AV_RC_TYP_4X` and `AV_TT`, with the original scaled QRC, 1 ps and 1 fF native timing units, and propagated clocks. The annotation gate records all 14,329 required signal and clock nets with SPEF membership and positive native wire capacitance, with zero required annotation issues. DVDD and DVSS are accounted for separately. The source-to-native constraint parity gate passed. [Protocol](final/PHYSICAL_PROTOCOL.json) · [Final state inventory](final/winner/output/final_state.tcllist) · [RC evidence](final/FINAL_RC_EVIDENCE.json) · [Constraint parity](final/CONSTRAINT_PARITY.json)

## Timing and function

| Extracted check | WNS (ps) | TNS (ps) | Violated endpoints | Checked | Untested |
| --- | ---: | ---: | ---: | ---: | ---: |
| Setup | −29.996 | −2460.840 | 304 | 3019 | 0 |
| Hold | −0.725 | −2.855 | 10 | 3019 | 0 |

The native timing summaries place both sets of violations in the reg-to-reg group. The full-precision WNS readback confirms negative slack in both modes. [Setup](final/winner/output/reports/route/setup_summary.rpt) · [Hold](final/winner/output/reports/route/hold_summary.rpt) · [Full-precision WNS](final/winner/output/reports/route/full_precision_wns.tcllist)

The direct C2 obligation from the full original AES RTL to the exact final `postroute.v` is `PASS_PROVEN`. The consumed certificate records 3,019 equivalent points, zero non-equivalent, aborted or uncompared points, and complete inventory under the frozen formal semantics. [Final C2 certificate](final/final_proof/consumed_certificate.json) · [Proof script](final/final_proof/proof.do) · [Native proof log](final/stages/winner_final_c2/stdout.log)

## Physical observations

- The placement checker reported zero violations and zero unplaced instances. The final whole-design geometry report records **68,352 findings** under `check_drc -check_only all`. The sealed placement-and-routing gate remains incomplete because its congestion report returned `IMPSP-9105` and supplied no accepted overflow summary. [Placement](final/winner/output/reports/route/placement.rpt) · [Geometry](final/winner/output/reports/route/geometry.rpt) · [Congestion](final/winner/output/reports/route/congestion.rpt)
- The scoped PG check passed with 28,570 typed supply pins, zero missing or wrong-net supply pins and zero special-route geometry findings after trim. The separate connectivity report records 2,987 unconnected DVDD terminals and one special-wire discontinuity notice. Both reports retain their original checker scopes. [PG connectivity](final/winner/output/reports/route/pg_connectivity.rpt) · [Special-route DRC](final/winner/output/reports/route/pg_geometry_after_trim.rpt) · [Connectivity](final/winner/output/reports/route/connectivity.rpt)
- Final CTS coverage failed because the primary-clock association was missing or ambiguous for all 2,987 typed sinks in the final readback. The earlier CTS qualification has its own seal. The native-settings gate remains unresolved over its frozen-request readback, and the final DEF layer consumer stopped on the `SOURCE` token. The actual route-layer gate therefore remains incomplete. [Final sink readback](final/winner/output/reports/route/cts_sinks.tcllist) · [CTS qualification](attempts/qualify_frozen_2118_01_readback/FINAL_PHYSICAL_RESULT.json) · [Per-gate verdicts](final/FINAL_PHYSICAL_RESULT.json)
- The final electrical gate passed within the bound library and declared applicability. All stage, resource and ownership receipts are retained with the context. [Electrical reports](final/winner/output/reports/route/) · [Stage receipts](final/stages/)

## Absolute area and geometry

| Metric | Value |
| --- | ---: |
| Accepted mapped functional area | 2053.08270 `library_area` |
| Final functional area including CTS and repair | 2537.51778 `library_area` |
| Implementation overhead on the same Liberty scale | +484.43508 `library_area` (+23.5955%) |
| Final functional cells | 14,285 |
| Added / removed / resized instances | 2,394 / 178 / 454 |
| Physical-only cells and area | 0 cells, 0 LEF coordinate µm² |
| Die dimensions | 348.192 × 348.840 LEF coordinate µm |
| Core dimensions | 330.912 × 331.560 LEF coordinate µm |
| Functional LEF area / core utilization | 40,600.28448 LEF coordinate µm² / 37.0045% |
| Native route wire-length total | 310,795.848 LEF coordinate µm |

Area uses exact source Liberty values and the final instance histogram. LEF geometry and wire length use the loaded platform's coordinate scale. The final route report also retains its layer-by-layer length and via inventories. [Cell inventory and area](final/FINAL_PHYSICAL_RESULT.json) · [Route summary](final/winner/output/reports/route/route_summary.rpt)

The historical 7.0129098293% reduction applies to synthesis. The original-design physical run is `NOT_REQUESTED` and `postroute_gain_vs_original_percent` is `null`. This result is scoped to predictive ASAP7 LVT TT, the bound RC extraction, the 1 ns timing contract and the recorded checkers. Antenna and fill signoff, multicorner PVT, EM/IR, foundry signoff, power savings and die shrink are outside this scope. [Synthesis report](../synthesis/REPORT.md) · [Final acceptance record](final/FINAL_PHYSICAL_RESULT.json)
