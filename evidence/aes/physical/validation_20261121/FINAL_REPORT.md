# AES winner physical validation

Context `route_live_map_20261121_02` reached **ROUTED** with a durably recorded validation verdict of **FAILED_CONSTRAINTS**. The frozen 1 ns checks returned **FAILED** for setup and **FAILED** for hold. The direct full-top original-RTL-to-final-netlist C2 verdict is **PASS_PROVEN**. [Sealed verdict](FINAL_PHYSICAL_RESULT.json) · [Durable acceptance](final/acceptance/post_commit_observation.json)

The physical implementation ran with Innovus 21.18-s099_1. The direct equivalence proof ran with Conformal 21.20-s200. The task guide recorded Innovus 21.16-s078_1. The installed build was qualified on the winner. Native max/min operating conditions are AV_TT_0p7_25, process 1.000, 0.700 V and 25.000 °C at the bound predictive ASAP7 LVT TT view. [Operating conditions](final/winner/output/reports/route/operating_conditions.rpt) · [Proof build](final/final_proof/conformal.log)

## Timing and extraction

| Check | WNS (ps) | TNS (ps) | Violating endpoints | Checked | Untested |
| --- | ---: | ---: | ---: | ---: | ---: |
| Setup | -29.996 | -2460.840 | 304 | 3019 | 0 |
| Hold | -0.725 | -2.855 | 10 | 3019 | 0 |

Native unrounded setup and hold WNS are `-29.995999999999999` and `-0.72499999999999998` ps. The frozen contract observes every output cycle, with minimum/maximum input and output delays of 0/200 ps and setup/hold uncertainty of 50/20 ps. The source output load is 2.572712 fF, serialized in the mapped SDC at approximately 2.573 fF. The effective-constraint receipt compares numeric limits, resolved port sets, reset endpoints and ideal or propagated clock behavior at each stage. [Constraint parity](CONSTRAINT_PARITY.json) · [Complete timing reports](final/winner/output/reports/route/)

The final interconnect receipt is `PASS`. View `AV_TT` uses corner `AV_RC_TYP_4X`, engine `post_route` and the QRC bound to SHA-256 `e72a2ae01c97013cb9c385d36e242cd714479d82d8ebb3662692a9d2bc97a9cb`. The native required signal/clock inventory contains 14,329 nets, with 14,329 nets in the SPEF. The receipt lists exclusions, annotation issues and missing or zero required wire RC. [RC evidence](FINAL_RC_EVIDENCE.json) · [SPEF](final/winner/output/final_rc/route.spef) · [Native model diagnostics](DIAGNOSIS.md)

## Design identity and absolute measurements

| Item | Measured value |
| --- | --- |
| Selection | JOINT_GUIDED trial_0016, forward explorer_normal, inverse nist_low_depth, MHE |
| Implementation revision | `e67c37e278fef5e0b41b880c6c0068daa1ece2d8` |
| Input mapped netlist SHA-256 | `8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81` |
| Final functional netlist SHA-256 | `85b27a631647023e5a120d7811ebde8e4999bd1ad1081fa772c43470acd8248d` |
| Final DEF SHA-256 | `a777e4e1a7a6394b63c08d06840ab86079cfa624db5fc80def90e13459738f49` |
| Final SPEF SHA-256 | `20e9c04994457defc586f02ec5c4c810337eefe1c8082049e0764a04a6a206a7` |
| Final state manifest SHA-256 | `59f7919852e3cae9036c72c8cc4cf8a2a1a47946e3bf7c56420f60efedcb97a8` |
| Accepted mapped area | 2053.08270 library_area |
| Routed functional area | 2537.51778 library_area |
| Same-winner implementation overhead | 484.43508 library_area (23.5955%) |
| Functional cells | 14,285 |
| Added / removed / resized instances | 2,394 / 178 / 454 |
| Physical-only count and area | 0 cells, 0.0 LEF coordinate µm² |
| Functional LEF area / core utilization | 40600.28448 LEF coordinate µm² / 37.0045% |
| Die width × height | 348.192 × 348.840 LEF coordinate µm |
| Core width × height | 330.912 × 331.560 LEF coordinate µm |
| Routed wire length / via count | 310,795.848 LEF coordinate µm / 164,396 |

Functional area uses exact source Liberty cell areas and includes CTS and repair cells. The historical area reduction of 7.0129098293% is a synthesis measurement. The original physical run is `NOT_REQUESTED` and `postroute_gain_vs_original_percent` is `null`. [Cell inventory](final/winner/output/reports/route/instances.tcllist) · [Winner input lock](WINNER_INPUT_LOCK.json)

## Physical and functional checks

| Checker | Observed result |
| --- | --- |
| Placement | 0 findings |
| Whole-design geometry | 68,352 findings |
| Connectivity | 2,988 notifications |
| Detailed-router congestion | 0 overflow tracks in 26,082 GCells, H/V demand 155,918/449,449 |
| Actual routed geometry | Signal/clock M2, M3, M4, M5, M6, M7. DVDD/DVSS M1, M2, M3, M4, M5. 10 resolved via definitions |
| Scoped PG check | 28,570 typed power and ground terminals. 0 missing supplies and 0 wrong-net or unresolved assignments |
| Complete supply connectivity | FAILED. DVDD 2,988 findings, DVSS 0 findings |
| Native all_registers primary-clock query | 2,987 post-CTS and 0 final pins returned. Sealed clock gate FAILED |
| Post-CTS early clock | Insertion 132.5–214.7 ps, skew 82.2 ps, worst rising/falling leaf slew 22.7/20.7 ps |
| Post-CTS late clock | Insertion 155.8–255.6 ps, skew 99.8 ps, worst rising/falling leaf slew 28.0/25.4 ps |
| Routed early clock | 2,987 pins, insertion 127.9–211.4 ps and slew 9.1–23.0 ps |
| Routed late clock | 2,987 pins, insertion 152.1–252.3 ps and slew 11.9–27.6 ps |
| max_capacitance | 0 violations |
| max_fanout | No applicable bound limit |
| max_transition | 0 violations |
| Full original RTL to actual final netlist C2 | 3,019 equivalent, 0 non-equivalent, 0 aborted, 0 uncompared |

Failed gates recorded by the independent consumer are **cts_native_coverage, timing, placement_and_routing, power_connectivity**. Unresolved gates are **none**. The general connectivity checker and the typed supply-pin checker have distinct scopes. The formal obligation observes all 32 output bits every cycle for AES-128 and AES-256, encryption and decryption, key expansion, control and asynchronous reset under the frozen defined-RTL/X/SEQCONST policy. [Final checker evidence](final/winner/output/reports/route/) · [Clock collection and timed-tree records](FINAL_CLOCK_OBSERVATIONS.json) · [Consumed C2](final/final_proof/consumed_certificate.json)

The experiment covers predictive ASAP7 LVT TT with the bound scaled RC model. Antenna and fill signoff, multicorner PVT, EM/IR, foundry signoff, power savings and die shrink are outside the measured scope.
