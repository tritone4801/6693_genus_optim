# R9.2 first-four-pilot mapped observations

Saved-data description only. Snapshot `20261029T180707.200925Z`; exact contract SHA-256 `905d1ec92a843fadb375f0f7f3e39ac68f346eb5da8206523a107a2cd0cf9322`.

All five rows are current-epoch accepted feasible MME observations with original-to-final full-top proof PASS and final per-trial costs. No EDA, test, renderer, new analysis snapshot or owner was started.

| Run / variant | Area | Delta vs B02 | Observed reduction vs B02 | WNS ps | Leaves | DFF-named | FAx-named |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B_02 / original | 1304.25390 | +0.00000 | +0.000000% | 0.0 | 8296 | 1806 | 178 |
| E_01 / combo_t1_w0_b1_d1 | 1303.56864 | -0.68526 | +0.052540% | 0.3 | 8305 | 1806 | 181 |
| E_02 / round_csa_t1 | 1302.98544 | -1.26846 | +0.097256% | 0.0 | 8273 | 1806 | 180 |
| E_03 / wrapper_flat | 1303.88940 | -0.36450 | +0.027947% | 0.0 | 8288 | 1806 | 178 |
| E_04 / round_csa_fused | 1311.82092 | +7.56702 | -0.580180% | 0.2 | 8357 | 1806 | 239 |

The reduction column is a descriptive single-pilot comparison to B02, not campaign min-B/max-W confirmation. E2/T1 CSA is the smallest of these four pilots; fused E4 is larger than B02 despite proof PASS and 0.2 ps WNS. No 1% target or final winner is established. All selected runs report setup TNS 0 and zero applicable transition/capacitance violations; fanout is not applicable and is not filled with zero.

## Largest cell-type area contributions

Signs are pilot minus B02. Tables show eight largest absolute area changes; observations.json retains every type/count/area and union delta, including zeros and removed types. All contributions reconcile to total area differences; they do not identify the changed logic cone.

### E_01 / combo_t1_w0_b1_d1

Positive contributions 9.12708, negative -9.81234, net -0.68526 library_area; leaf delta +9.

| Cell type | B02 count | Pilot count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| NAND2xp5_ASAP7_75t_L | 645 | 670 | +25 | +1.45800 |
| XNOR2xp5_ASAP7_75t_L | 317 | 308 | -9 | -1.18098 |
| AO21x1_ASAP7_75t_L | 99 | 87 | -12 | -1.04976 |
| NOR2xp33_ASAP7_75t_L | 465 | 447 | -18 | -1.04976 |
| MAJx2_ASAP7_75t_L | 68 | 62 | -6 | -0.78732 |
| OR4x1_ASAP7_75t_L | 1 | 8 | +7 | +0.71442 |
| AND5x1_ASAP7_75t_L | 36 | 30 | -6 | -0.69984 |
| OR2x2_ASAP7_75t_L | 62 | 70 | +8 | +0.69984 |

### E_02 / round_csa_t1

Positive contributions 26.17110, negative -27.43956, net -1.26846 library_area; leaf delta -23.

| Cell type | B02 count | Pilot count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| AOI22xp5_ASAP7_75t_L | 1252 | 1182 | -70 | -6.12360 |
| AOI222xp33_ASAP7_75t_L | 605 | 633 | +28 | +4.08240 |
| XNOR2xp5_ASAP7_75t_L | 317 | 292 | -25 | -3.28050 |
| AND2x2_ASAP7_75t_L | 177 | 140 | -37 | -3.23676 |
| AO21x1_ASAP7_75t_L | 99 | 64 | -35 | -3.06180 |
| AO22x1_ASAP7_75t_L | 218 | 196 | -22 | -2.88684 |
| AND4x1_ASAP7_75t_L | 42 | 16 | -26 | -2.65356 |
| AOI21xp5_ASAP7_75t_L | 94 | 126 | +32 | +2.33280 |

### E_03 / wrapper_flat

Positive contributions 5.32170, negative -5.68620, net -0.36450 library_area; leaf delta -8.

| Cell type | B02 count | Pilot count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| AOI222xp33_ASAP7_75t_L | 605 | 587 | -18 | -2.62440 |
| AOI22xp5_ASAP7_75t_L | 1252 | 1276 | +24 | +2.09952 |
| AND5x1_ASAP7_75t_L | 36 | 45 | +9 | +1.04976 |
| AO222x2_ASAP7_75t_L | 22 | 28 | +6 | +1.04976 |
| NAND2xp5_ASAP7_75t_L | 645 | 628 | -17 | -0.99144 |
| NAND3xp33_ASAP7_75t_L | 38 | 29 | -9 | -0.65610 |
| NAND4xp25_ASAP7_75t_L | 26 | 19 | -7 | -0.61236 |
| AO21x1_ASAP7_75t_L | 99 | 105 | +6 | +0.52488 |

### E_04 / round_csa_fused

Positive contributions 52.41510, negative -44.84808, net +7.56702 library_area; leaf delta +61.

| Cell type | B02 count | Pilot count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| FAx1_ASAP7_75t_L | 178 | 239 | +61 | +12.45132 |
| XNOR2xp5_ASAP7_75t_L | 317 | 246 | -71 | -9.31662 |
| AOI22xp5_ASAP7_75t_L | 1252 | 1180 | -72 | -6.29856 |
| MAJIxp5_ASAP7_75t_L | 123 | 181 | +58 | +5.91948 |
| AO22x1_ASAP7_75t_L | 218 | 187 | -31 | -4.06782 |
| AO21x1_ASAP7_75t_L | 99 | 53 | -46 | -4.02408 |
| OA21x2_ASAP7_75t_L | 49 | 86 | +37 | +3.77622 |
| AOI22xp33_ASAP7_75t_L | 2 | 45 | +43 | +3.76164 |

## Literal hierarchy accounting

Parent names are retained leaf instance text, not inferred functional cones. Complete counts/areas/deltas remain in JSON.

| Run | Literal instance parent | Leaves | Area |
| --- | --- | --- | --- |
| B_02 | <top> | 2145 | 415.20924 |
| B_02 | core | 5753 | 859.63680 |
| B_02 | core/k_constants_inst | 398 | 29.40786 |
| E_01 | <top> | 2145 | 415.20924 |
| E_01 | core | 5750 | 859.05360 |
| E_01 | core/k_constants_inst | 410 | 29.30580 |
| E_02 | <top> | 2145 | 415.20924 |
| E_02 | core | 6128 | 887.77620 |
| E_03 | <top> | 2137 | 414.84474 |
| E_03 | core | 5753 | 859.63680 |
| E_03 | core/k_constants_inst | 398 | 29.40786 |
| E_04 | <top> | 2145 | 415.20924 |
| E_04 | core | 6212 | 896.61168 |

Flat E3's -0.36450 total change is entirely in the literal top-level bucket: eight fewer leaves, with the two core-prefixed bucket counts/areas unchanged. This is an area/count observation, not an identical-core connectivity proof. Incumbent E1's unchanged top bucket leaves -0.58320 in `core` and -0.10206 in `core/k_constants_inst`, summing to -0.68526.

E2/E4 have no separately named `core/k_constants_inst` leaf parent. For consistent accounting, compare their complete core-prefixed areas (887.77620/896.61168) against B02's `core` plus child (889.04466), not against B02's direct `core` bucket alone. Absence of a literal hierarchy label does not establish removal of constant logic or explain the mapping change.

## Recorded worst setup paths

| Run | Startpoint pin | Endpoint pin | Required ps | Data ps | Slack ps |
| --- | --- | --- | --- | --- | --- |
| B_02 | core/w_mem_inst_w_ctr_reg_reg[3]/CLK | core/e_reg_reg[31]/D | 935.000000 | 935.000000 | 0.000000 |
| E_01 | core/w_mem_inst_w_mem_reg[1][8]/CLK | core/a_reg_reg[31]/D | 935.700000 | 935.400000 | 0.300000 |
| E_02 | core/w_mem_inst_w_mem_reg[1][4]/CLK | core/a_reg_reg[31]/D | 935.800000 | 935.800000 | 0.000000 |
| E_03 | core/w_mem_inst_w_ctr_reg_reg[3]/CLK | core/e_reg_reg[31]/D | 935.000000 | 935.000000 | 0.000000 |
| E_04 | core/w_mem_inst_w_mem_reg[1][22]/CLK | core/a_reg_reg[31]/D | 935.800000 | 935.600000 | 0.200000 |

B02 and flat E3 report the w-counter-to-e[31] pair; incumbent E1, T1 E2 and fused E4 report different W-memory launch bits into a[31]. Required times also differ with the reported capture setup checks, so a small WNS change is not by itself a shorter combinational path.

## Observation versus hypothesis

Observed: retained type inventories and endpoints differ, while the DFF-named total is preserved. FAx-named cells are library names. These counts do not establish how much CSA source structure survives, whether T1 is shared between a/e, or which representation caused the total area change.

T1 E2 has two more FAx-named cells than B02 despite its smaller total area; its -1.26846 net combines +26.17110 and -27.43956 of type-area redistribution. Fused E4 has 61 more FAx1 cells (+12.45132), partly offset by other types, for +7.56702 overall. That accounting is consistent with a different combinational mapping, but it neither proves duplicated a/e arithmetic nor attributes the net change to a reconstructed CSA topology.

Hypotheses: arithmetic representation may alter decomposition, reassociation, sizing or global logic distribution; fused sharing may trade against downstream duplication; flat wrappers may alter decode/mux optimization. Histogram accounting proves none of those causes. A later bounded connection trace could support a local topology observation; no such new experiment is performed here.

The JSON companion preserves exact input identities, five complete trial/mapping CSV rows, native proof and measurement summaries, complete type/parent inventories, all signed contributions and raw-source bindings. Original logs/netlists/leaf records retain their source paths. This is neither final confirmation nor physical qualification.
