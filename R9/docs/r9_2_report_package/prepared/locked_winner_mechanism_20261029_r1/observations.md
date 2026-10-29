# Locked T1/MMM: saved-data mechanism observations

Explicit snapshot: 20261029T195915.789152Z. Frozen contract identity and original raw-source references are retained in observations.json. This snapshot has 24 attempts, one pending C trial, no published completion, and no confirmed winner. E10/T1/MMM is locked for confirmation.

This memo only reads saved data through the strict report reader and original source inventories/reports. It launches no EDA, owner, test, renderer or checksum-audit pass.

| Run / variant / recipe | Area | Delta vs B02 | Leaves | DFF-named | FAx-named | WNS ps |
| --- | --- | --- | --- | --- | --- | --- |
| B_02 / original / MME | 1304.25390 | +0.00000 | 8296 | 1806 | 178 | 0.0 |
| E_10 / round_csa_t1 / MMM | 1302.63552 | -1.61838 | 8268 | 1806 | 184 | 0.2 |
| E_02 / round_csa_t1 / MME | 1302.98544 | -1.26846 | 8273 | 1806 | 180 | 0.0 |
| E_04 / round_csa_fused / MME | 1311.82092 | +7.56702 | 8357 | 1806 | 239 | 0.2 |
| E_14 / wrapper_flat / MMM | 1304.72046 | +0.46656 | 8299 | 1806 | 176 | 0.0 |

DFF-named count and area are 1806 and 684.61848 in all five runs. Area differences below are single-observation accounting, not confirmed gain. The E10-versus-B02 observed reduction is 0.124085%, a joint RTL-plus-recipe comparison. No 1% target attainment is established.

## Exact contrast accounting

| Contrast: candidate minus reference | Scope | Positive type areas | Negative type areas | Net delta | Leaf delta |
| --- | --- | --- | --- | --- | --- |
| E_10 minus B_02 | RTL and recipe jointly differ: original/MME versus T1/MMM | 26.12736 | -27.74574 | -1.61838 | -28 |
| E_10 minus E_02 | Same recorded RTL source identity; MME versus MMM recipe | 1.79334 | -2.14326 | -0.34992 | -5 |
| E_04 minus E_02 | Same MME recipe; fused versus T1 RTL source | 42.71940 | -33.88392 | +8.83548 | +84 |
| E_10 minus E_14 | Same MMM recipe; flat-wrapper versus T1 RTL source | 30.06396 | -32.14890 | -2.08494 | -31 |
| E_14 minus B_02 | RTL and recipe jointly differ: original/MME versus flat/MMM | 7.62534 | -7.15878 | +0.46656 | +3 |

E10 and E02 have identical recorded RTL source identities but different recipes. Their -0.34992 difference is therefore a same-source recipe observation; it is not another independent CSA experiment. Flat/MMM E14 is +0.46656 above the strong original/MME control despite a smaller top-level bucket, so recipe choice and changed RTL cannot be conflated into one universal benefit.

## Largest absolute cell-type contributions

The following top-eight lists are compact excerpts. JSON retains complete type counts/areas and every signed union contribution, including unchanged and removed types. Contributions reconcile to measured total area; no specific cell is assigned to a CSA cone without connection evidence.

### locked_vs_strong_original

| Cell type | Reference count | Candidate count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| AOI22xp5_ASAP7_75t_L | 1252 | 1182 | -70 | -6.12360 |
| AOI222xp33_ASAP7_75t_L | 605 | 631 | +26 | +3.79080 |
| XNOR2xp5_ASAP7_75t_L | 317 | 289 | -28 | -3.67416 |
| AND2x2_ASAP7_75t_L | 177 | 140 | -37 | -3.23676 |
| AO21x1_ASAP7_75t_L | 99 | 65 | -34 | -2.97432 |
| AND4x1_ASAP7_75t_L | 42 | 16 | -26 | -2.65356 |
| AO22x1_ASAP7_75t_L | 218 | 198 | -20 | -2.62440 |
| AOI21xp5_ASAP7_75t_L | 94 | 126 | +32 | +2.33280 |

### T1_recipe_contrast

| Cell type | Reference count | Candidate count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| FAx1_ASAP7_75t_L | 180 | 184 | +4 | +0.81648 |
| XOR2xp5_ASAP7_75t_L | 392 | 388 | -4 | -0.52488 |
| XNOR2xp5_ASAP7_75t_L | 292 | 289 | -3 | -0.39366 |
| AOI222xp33_ASAP7_75t_L | 633 | 631 | -2 | -0.29160 |
| AO22x1_ASAP7_75t_L | 196 | 198 | +2 | +0.26244 |
| AOI21x1_ASAP7_75t_L | 16 | 18 | +2 | +0.23328 |
| MAJIxp5_ASAP7_75t_L | 129 | 127 | -2 | -0.20412 |
| NAND2x1_ASAP7_75t_L | 2 | 0 | -2 | -0.17496 |

### fused_vs_T1_same_recipe

| Cell type | Reference count | Candidate count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| FAx1_ASAP7_75t_L | 180 | 239 | +59 | +12.04308 |
| XNOR2xp5_ASAP7_75t_L | 292 | 246 | -46 | -6.03612 |
| MAJIxp5_ASAP7_75t_L | 129 | 181 | +52 | +5.30712 |
| OA21x2_ASAP7_75t_L | 51 | 86 | +35 | +3.57210 |
| AO31x2_ASAP7_75t_L | 14 | 0 | -14 | -3.26592 |
| XOR2x2_ASAP7_75t_L | 17 | 1 | -16 | -2.56608 |
| NAND2xp5_ASAP7_75t_L | 651 | 693 | +42 | +2.44944 |
| AND2x2_ASAP7_75t_L | 140 | 163 | +23 | +2.01204 |

### locked_vs_flat_same_recipe

| Cell type | Reference count | Candidate count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| AOI22xp5_ASAP7_75t_L | 1276 | 1182 | -94 | -8.22312 |
| AOI222xp33_ASAP7_75t_L | 583 | 631 | +48 | +6.99840 |
| XNOR2xp5_ASAP7_75t_L | 320 | 289 | -31 | -4.06782 |
| AO21x1_ASAP7_75t_L | 107 | 65 | -42 | -3.67416 |
| AND2x2_ASAP7_75t_L | 180 | 140 | -40 | -3.49920 |
| AO22x1_ASAP7_75t_L | 220 | 198 | -22 | -2.88684 |
| AND4x1_ASAP7_75t_L | 42 | 16 | -26 | -2.65356 |
| AOI21xp5_ASAP7_75t_L | 94 | 126 | +32 | +2.33280 |

### flat_MMM_vs_strong_original

| Cell type | Reference count | Candidate count | Count delta | Area delta |
| --- | --- | --- | --- | --- |
| AOI222xp33_ASAP7_75t_L | 605 | 583 | -22 | -3.20760 |
| AOI22xp5_ASAP7_75t_L | 1252 | 1276 | +24 | +2.09952 |
| AND5x1_ASAP7_75t_L | 36 | 45 | +9 | +1.04976 |
| AO222x2_ASAP7_75t_L | 22 | 28 | +6 | +1.04976 |
| NAND2xp5_ASAP7_75t_L | 645 | 628 | -17 | -0.99144 |
| NAND3xp33_ASAP7_75t_L | 38 | 28 | -10 | -0.72900 |
| AO21x1_ASAP7_75t_L | 99 | 107 | +8 | +0.69984 |
| NAND4xp25_ASAP7_75t_L | 26 | 20 | -6 | -0.52488 |

## Literal hierarchy, aligned across naming changes

| Run | Top count / area | All core-prefixed count / area | Direct core/k_constants_inst parent |
| --- | --- | --- | --- |
| B_02 | 2145 / 415.20924 | 6151 / 889.04466 | present |
| E_10 | 2145 / 415.20924 | 6123 / 887.42628 | not separately named |
| E_02 | 2145 / 415.20924 | 6128 / 887.77620 | not separately named |
| E_04 | 2145 / 415.20924 | 6212 / 896.61168 | not separately named |
| E_14 | 2137 / 414.84474 | 6162 / 889.87572 | present |

B02 has direct core plus core/k_constants_inst; E10/E02/E04 have no separately named constants parent. Compare all core-prefixed area: B02 889.04466 versus E10 887.42628, E02 887.77620, E04 896.61168 and E14 889.87572. The top-level bucket is 415.20924 for B02/E10/E02/E04, and 414.84474 for flat E14. These aligned sums prevent falsely interpreting parent renaming/absence as deletion of constants or state.

## Recorded worst setup paths

| Run | Startpoint pin | Endpoint pin | Required ps | Data ps | Slack ps |
| --- | --- | --- | --- | --- | --- |
| B_02 | core/w_mem_inst_w_ctr_reg_reg[3]/CLK | core/e_reg_reg[31]/D | 935.000000 | 935.000000 | 0.000000 |
| E_10 | core/w_mem_inst_w_mem_reg[1][4]/CLK | core/a_reg_reg[31]/D | 935.800000 | 935.600000 | 0.200000 |
| E_02 | core/w_mem_inst_w_mem_reg[1][4]/CLK | core/a_reg_reg[31]/D | 935.800000 | 935.800000 | 0.000000 |
| E_04 | core/w_mem_inst_w_mem_reg[1][22]/CLK | core/a_reg_reg[31]/D | 935.800000 | 935.600000 | 0.200000 |
| E_14 | core/w_mem_inst_w_mem_reg[14][19]/CLK | core/e_reg_reg[31]/D | 935.000000 | 935.000000 | 0.000000 |

E10 and E02 report the same launch/capture pins and required time; their reported data paths differ by 0.2 ps. B02/E14 end at e[31] with required time 935 ps; E10/E02/E04 end at a[31] with required time 935.8 ps. Equal slack, named endpoints or cell histograms do not establish identical paths/netlists or timing robustness.

## Course narrative review: suggestions only

- The static course narrative has no hardcoded E02 winner or area; its CSA paragraph is a source-RTL description, not a mapped-topology observation.
- Table 2 is intentionally the first qualified E observation under the strongest original baseline recipe (MME). Its T1 row is E02/MME, not the locked E10/MMM. Keep the same-recipe screening label and add an explicitly recipe/run-labeled selected/confirmed comparison; do not silently replace its values.
- The mapping_notes helper currently selects the smallest feasible new-mechanism observation over recipes and may include later C observations. It is descriptive, but a final confirmed panel should identify the published winner cohort and maximum comparable winner area, not confuse the minimum mapping example with the conservative confirmation statistic.
- Retain the pilot4 memo as its original snapshot-specific scope. Do not import E02 as final winner or use its counters for E10.
- Once C closes, use the actual published completion min-B/max-W decision for final gain; the current lock and screening values cannot provide that conclusion.

Suggested current-snapshot wording (must be updated from actual published C results for any final claim):

The locked screening candidate is T1/MMM (E10, 1302.63552 library_area), compared with the strongest original/MME control B02 (1304.25390). This is a joint RTL-plus-recipe observation, not an isolated CSA effect or confirmed gain. The same T1 source under MME (E02) is 1302.98544, so the observed MMM difference is -0.34992. E10/E02 retain 1806 DFF-named cells but use 184/180 FAx-named cells; naming counts do not reconstruct CSA sharing. Fused/MME remains larger at 1311.82092 with 239 FAx-named cells. Final improvement awaits the published conservative confirmation cohort.

No renderer or narrative source was edited. The previous pilot4 memo remains an immutable, older-snapshot screening view. All failures, all attempts/costs and pending C status remain in the complete snapshot/model; this descriptive selection does not replace them.
