# Observed mapped mechanisms in R9.1

This interim note describes the actual epoch-2 original-RTL controls B01 (MMM) and B02 (MME), followed by accepted pilots E01 (bool_factored/MME) and E02 (t1_balanced/MME). B03 (HHE) completed and selected MME as the reference recipe; the additional selected-baseline repeats are not part of the individual mechanism comparisons below. No confirmed gain, postroute result, or causal optimizer claim follows from these observations. Areas are source-Liberty `library_area`, not die area or square micrometres.

## Recipe and measured scope

The three effort letters denote `syn_generic`, `syn_map`, and `syn_opt`. MMM and MME both use medium generic/map effort; MME changes only optimization effort from medium to extreme. HHE changes generic/map to high while retaining extreme optimization. All use fresh original RTL, no retiming, no inserted clock gating, no additional incremental pass, and `auto_ungroup=both`. These settings come from [recipes.json](../config/recipes.json); each receipt binds its recipe digest, the same original source digest, the technology, proof policy, and valid constraints.

| Fresh control | Source-Liberty area | Leaf cells | Setup WNS / TNS | Full trial wall |
|---|---:|---:|---:|---:|
| B01 original / MMM | 1305.08496 | 8307 | 0 / 0 ps | 513.827 s |
| B02 original / MME | 1304.25390 | 8296 | 0 / 0 ps | 516.367 s |
| B03 original / HHE | 1311.15024 | 8468 | 0 / 0 ps | 518.747 s |

All three receipts report original RTL → final mapped netlist proof with all 33 public output bits, no blackboxes or cutpoints, and preserved reset contract. Transition and capacitance checks are applicable with zero violations. Fanout is source-model N/A (`violations=null`), not a measured zero. B01/B02 are accepted observations in [analysis snapshot 20261028T200809.737472Z](../results/epoch2/analysis/20261028T200809.737472Z/evidence_index.json). That snapshot still records B03 as pending; B03's later completion is independently read from its [actual receipt](../results/epoch2/trials/r9_8e264167d86f_B_03.json). The [baseline lock](../control/epoch2/selections/baseline_lock.json) binds the three control run IDs and selects MME.

MME is 0.83106 area units (0.0636786%) smaller than this single MMM observation, with 11 fewer cells. Its full trial is 2.540 s longer. These are individual control observations, not an estimate of repeat variation or the eventual conservative gain denominator. HHE's 6.89634 larger area than MME shows that the higher effort labels did not produce monotone area improvement in these three measured controls. No general conclusion about tool effort or Bayesian optimization follows.

## Where the mapped area resides

Both B01 and B02 contain exactly 1806 `DFFASRHQNx1_ASAP7_75t_L` cells, totalling 684.61848 area units: 52.458% of MMM and 52.491% of MME. The mapped register names identify 512 wrapper block-input bits, 512 schedule-memory bits, 256 wrapper digest bits, 256 core hash-state bits (`H0`–`H7`), and 256 working-state bits (`a`–`h`), plus 14 control/status bits. These are mapped-name counts, not a claim that every RTL register retained a unique state element. The full sequential proof establishes behavior despite any register sharing performed by synthesis.

| Preserved leaf-name bucket | MMM cells / area | MME cells / area | MME − MMM area |
|---|---:|---:|---:|
| Top-level/wrapper leaves (no `core/` prefix) | 2145 / 415.20924 | 2145 / 415.20924 | 0 |
| `core/`, excluding constants submodule | 5763 / 860.39496 | 5753 / 859.63680 | −0.75816 |
| `core/k_constants_inst/` | 399 / 29.48076 | 398 / 29.40786 | −0.07290 |
| Total | 8307 / 1305.08496 | 8296 / 1304.25390 | −0.83106 |

The bucket labels describe actual retained hierarchy/name prefixes; they are not a newly proven functional partition of flattened combinational logic. In particular, neither the large register contribution nor the unchanged wrapper area can be credited to an RTL candidate: these two runs use identical original RTL.

The combinational area is dominated by compound Boolean cells and arithmetic logic. MMM has 1252 AOI22xp5 cells (109.52496 area), 601 AOI222xp33 (87.62580), 381 XOR2xp5 (49.99482), 320 XNOR2xp5 (41.99040), and 176 FAx1 cells (35.92512). MME retains the AOI22 count, changes AOI222 to 605, XOR2xp5 to 385, XNOR2xp5 to 317, and FAx1 to 178. A lower total area therefore coexists with two more full-adder cells. Counting only FA cells would miss the compensating changes among logic types and drive strengths.

For the whole design, 25 cell types change count. Examples of area reductions are four fewer AO22x1 (−0.52488), three fewer XOR2x2 (−0.48114), three fewer XNOR2xp5 (−0.39366), and five fewer AOI21xp5 (−0.36450); increases include four AOI222xp33 (+0.58320), four XOR2xp5 (+0.52488), and two FAx1 (+0.40824). The complete signed [cell-type delta table](mechanism_data/B01_B02_cell_area_delta.csv) sums to −0.83106. It records a redistribution of mapped cells, not a proven one-to-one resizing trace.

## A specific structural change: K[5] gate combination

The two final netlists permit a stronger observation than different text hashes or histograms. In `sha256_k_constants`, MMM contains:

```verilog
AND2x2_ASAP7_75t_L g7960__8246 (
  .A(n_243), .B(n_262), .Y(n_300));
NAND4xp25_ASAP7_75t_L g7868__3680 (
  .A(n_362), .B(n_300), .C(n_269), .D(n_288), .Y(K[5]));
```

MME instead contains:

```verilog
NAND5xp2_ASAP7_75t_L g2 (
  .A(n_362), .B(n_243), .C(n_262), .D(n_269), .E(n_288), .Y(K[5]));
```

This is the same five-input NAND Boolean expression expressed in one cell rather than two. A direct parsing of cell type, instance name, and every named port connection in that module finds exactly the two removed instances and one added instance above; all 397 shared instances have identical types and port connections. The intermediate `n_300` has only its producer and this consumer within the module. Thus the local structural interpretation is supported by connectivity, not by internal net names alone.

The MMM leaf table assigns 0.08748 to each removed cell. The MME table assigns 0.10206 to the added NAND5: `0.08748 + 0.08748 − 0.10206 = 0.07290`. This exactly accounts for the constant-module reduction, or 8.772% of the total two-run area difference. It does not explain the remaining 0.75816 core reduction, which this note leaves at the measured cell/path level.

Exact source locations: [MMM final.v, NAND4 line 72 and AND2 line 246](../runs/remote/r9_8e264167d86f_B_01_trial/native/final.v), [MME final.v, NAND5 line 580](../runs/remote/r9_8e264167d86f_B_02_trial/native/final.v), and the corresponding [MMM leaf table](../runs/remote/r9_8e264167d86f_B_01_trial/leaf_areas.json) / [MME leaf table](../runs/remote/r9_8e264167d86f_B_02_trial/leaf_areas.json). This observation does not assert that the K[5] simplification caused a timing improvement: neither reported worst path is identified as that output's path.

## Timing paths: changed launch cone, same limiting endpoint

Both saved worst-path reports end at `core/e_reg_reg[31]/D`, under the 1000 ps `primary` clock. The reports subtract 50 ps setup uncertainty and 15 ps cell setup from the capture edge, leaving 935 ps required time. Both report a 935 ps data path and 0 ps slack with ideal clock-network latency. A zero-slack feasible synthesis result has no measured positive setup margin in these reports and is not routed timing closure.

MMM launches from `core/w_mem_inst_w_mem_reg[14][19]/CLK`. Its QN arc is 61.7 ps with fanout 5 and 4.627 fF reported load. The subsequent cone includes an inverter, two FAx1 sum arcs (59.0 and 54.5 ps), and Wallace-named XOR/NOR arithmetic logic before the late carry network to `e_reg[31]`.

MME launches from `core/w_mem_inst_w_ctr_reg_reg[3]/CLK`. Its QN arc is 80.1 ps with fanout 14 and 9.594 fF reported load. It traverses the constants submodule through NOR2/NAND2/NOR2/NOR3/AND4/AND5 logic, reaching `K[2]`'s AND5 output at 285.3 ps, then Wallace-named arithmetic and the late carry network. The common reported `g6476` XNOR point arrives at 407.7 ps in MMM and 407.6 ps in MME; both converge to the same 921.3 ps late XNOR and approximately 934.9 ps AOI before the endpoint. Internal shared names alone do not establish complete topological correspondence; these values are observations of the saved paths.

The source equations provide useful functional context: [sha256_core.v](../golden/sha256_core.v), line 337, forms `t1 = h_reg + sum1 + ch + w_data + k_data`; line 426 forms `e_new = d_reg + t1`. The observed W-data and constant-selection launch cones are consistent with two competing inputs to this compression-round cone. Synthesis may merge equivalent counter state; the mapped launch name is not evidence of an original RTL wire from the schedule counter to the constants ROM. These reports support a changed limiting launch cone at the same endpoint, not a uniquely isolated causal bottleneck or faster implementation.

The saved [MMM worst path](../runs/remote/r9_8e264167d86f_B_01_trial/native/setup_worst.rpt) and [MME worst path](../runs/remote/r9_8e264167d86f_B_02_trial/native/setup_worst.rpt) are the direct sources. Raw and comment-stripped netlist hashes differ, and cell histograms differ, but those diagnostics do not substitute for the independently passed original-to-final proofs.

## First accepted pilot: Boolean factoring under MME

E01 (`r9_8e264167d86f_E_01`) completed as accepted `valid_feasible` in [snapshot 20261028T204057.266673Z](../results/epoch2/analysis/20261028T204057.266673Z/evidence_index.json). Its [actual receipt](../results/epoch2/trials/r9_8e264167d86f_E_01.json) records a passed original-to-candidate precheck and a fresh original-to-final-netlist proof covering all 33 public outputs, with no unmapped points, blackboxes or cutpoints. Setup WNS/TNS and applicable transition/capacitance violations are zero; fanout remains source-model N/A. No failure was converted into this comparison.

Only two equations in the frozen `sha256_core.v` differ from original RTL:

```verilog
// Original
ch  = (e_reg & f_reg) ^ ((~e_reg) & g_reg);
maj = (a_reg & b_reg) ^ (a_reg & c_reg) ^ (b_reg & c_reg);
// bool_factored
ch  = g_reg ^ (e_reg & (f_reg ^ g_reg));
maj = (a_reg & b_reg) | (c_reg & (a_reg | b_reg));
```

The wrapper, message-memory and constant-ROM source files are byte-identical; sum grouping and state architecture are unchanged. The same MME recipe is used in both comparisons.

| Observation | B02 original/MME | E01 bool_factored/MME | E01 − B02 |
|---|---:|---:|---:|
| Total source-Liberty area | 1304.25390 | 1305.02664 | +0.77274 (+0.05925%) |
| Leaf cells | 8296 | 8306 | +10 |
| DFF cells / area | 1806 / 684.61848 | 1806 / 684.61848 | 0 / 0 |
| Wrapper leaves / area | 2145 / 415.20924 | 2145 / 415.20924 | 0 / 0 |
| Core excluding constants: leaves / area | 5753 / 859.63680 | 5749 / 859.69512 | −4 / +0.05832 |
| Constants: leaves / area | 398 / 29.40786 | 412 / 30.12228 | +14 / +0.71442 |
| Full trial wall | 516.367 s | 540.250 s | +23.883 s |

Thus this pilot is slightly larger than the selected-recipe B02 control, not an area improvement. The unmodified constant-ROM source accounts for 92.45% of the net mapped-area increase through its changed implementation. The rest is a small core-area increase despite four fewer core leaves. This is evidence that resynthesis changes extend beyond the edited Boolean expressions; one pair cannot isolate which heuristic, loading or timing interaction caused the redistribution. It does not establish statistical degradation of the RTL transformation.

The named-port reader covers all 8296/8306 retained native leaf cells. At the wrapper-module level, every one of the 2146 instances (2145 leaves plus the core instance), its type and all named port connections match exactly. Module ports and assignments also match. Core and constant-module cell counts/types differ; counts of reused or changed instance names are retained in the derived JSON but are not interpreted as counts of individual optimization edits.

### A directly traced Ch/Maj example

Both netlists contain 32 `AO22x1` cells directly joining each corresponding `e_reg[i]`, `f_reg[i]`, and `g_reg[i]`, and 32 `MAJx2` cells directly joining `a_reg[i]`, `b_reg[i]`, and `c_reg[i]`. The full complement-input cone is not inferred merely from those three names. Bit 9 provides an explicit local trace:

| Local connection | B02 | E01 |
|---|---|---|
| Complement of `e_reg[9]` | `g39343`: INVx1, A=`e_reg[9]`, Y=`n_1310` | `g37987`: INVxp67, A=`e_reg[9]`, Y=`n_1308` |
| Ch output cell | `g39190__1666`: AO22x1, A1=`n_1310`, A2=`g_reg[9]`, B1=`e_reg[9]`, B2=`f_reg[9]`, Y=`n_2028` | `g37849__2883`: AO22x1, A1=`n_1308`, A2=`g_reg[9]`, B1=`e_reg[9]`, B2=`f_reg[9]`, Y=`n_2037` |
| Maj output cell | `g39168__6260`: MAJx2, A/B/C=`a_reg[9]`/`b_reg[9]`/`c_reg[9]`, Y=`n_1900` | `g37826__5477`: MAJx2, same A/B/C inputs, Y=`n_1909` |

Despite the factored source, this local Ch expression returns to the AO22 form `(not e AND g) OR (e AND f)`, and Maj uses the same dedicated majority-cell type. The two Ch inverter types differ in drive variant but **both have saved area 0.04374**; both AO22 and Maj cells have area 0.13122. This example shows local mapping convergence with a drive-choice change, not a measured area saving. It does not assert that the complete fanout environment or every Boolean cone is identical.

Exact sources are [B02 final.v](../runs/remote/r9_8e264167d86f_B_02_trial/native/final.v), lines 3710/3754/3958, and [E01 final.v](../runs/remote/r9_8e264167d86f_E_01_trial/native/final.v), lines 3730/3776/3978. The [derived Boolean examples](mechanism_data/B02_E01/boolean_bit_examples.json) retain all named pins and leaf areas. Whole-design compensations include 20 fewer AND2x2 (−1.74960 area), 11 fewer XOR2xp5 (−1.44342), 17 more NOR2x1 (+1.48716), and three more FAx1 (+0.61236; 178 → 181). These totals are not a functional decomposition of Ch/Maj.

### A different worst path, still zero slack

E01's [saved worst path](../runs/remote/r9_8e264167d86f_E_01_trial/native/setup_worst.rpt) launches at `core/w_mem_inst_w_ctr_reg_reg[1]/CLK` and ends at `core/a_reg_reg[31]/D`. Its DFF QN delay is 74.4 ps, with fanout 11 and 8.360 fF reported load. The constant decoder reaches `K[4]` through `g7891__6131` (NAND5) at 268.5 ps, then passes through Wallace-named arithmetic/carry logic, an FAx1 sum arc, and another arithmetic chain before `a_reg[31]`. B02 instead launches at counter bit 3 through `K[2]` and ends at `e_reg[31]`.

The source context changes from the B02 limiting `e_new = d_reg + t1` cone to E01's `a_new = t1 + t2` cone ([original source](../golden/sha256_core.v), lines 422/426). E01 reports 14.8 ps cell setup, 50 ps uncertainty, and 935.2 ps required/data time; B02 reports 15.0 ps setup and 935.0 ps required/data time. Both have exactly zero reported slack. The 0.2 ps difference follows the reported setup arc at a different endpoint; it is not evidence of a faster clock or timing improvement.

E01's longer full trial also includes a fresh 15.315 s RTL precheck, whereas the original B02 used source identity. Genus wall times are 420.204 versus 411.682 s; final proof times are 31.363 versus 31.619 s. Their full-wall difference therefore cannot be called a synthesis-only or Boolean-cone runtime penalty.

The [comparison record](mechanism_data/B02_E01/observations.json) binds the exact accepted leaf/netlist/path artifacts; the [complete cell-area delta CSV](mechanism_data/B02_E01/cell_area_delta.csv) sums to +0.77274. [The read-only generator](mechanism_data/compare_mapped.py) requires a matching accepted feasible current-epoch snapshot and complete named-port/leaf coverage. It produces descriptive data only, with no EDA launch or completion authority. E01 is one pilot under one recipe; it does not supply the missing recipe-cross cells, independent confirmation, or a final gain conclusion.

## Second accepted pilot: T1 reassociation under MME

E02 (`r9_8e264167d86f_E_02`) is an accepted, feasible observation in [snapshot 20261028T204957.999579Z](../results/epoch2/analysis/20261028T204957.999579Z/evidence_index.json), with a passed RTL precheck, fresh full-top original-to-mapped proof covering all 33 public outputs, zero setup WNS/TNS, and passing applicable electrical checks. The [actual receipt](../results/epoch2/trials/r9_8e264167d86f_E_02.json) is the authority for these outcomes. Only the T1 expression and its explanatory comment change in `sha256_core.v`; the other three original source files are byte-identical:

```verilog
// Original
t1 = h_reg + sum1 + ch + w_data + k_data;
// t1_balanced: same unsigned 32-bit modular result
t1 = (h_reg + sum1) + (ch + w_data) + k_data;
```

This is combinational reassociation, not a pipeline or state reduction. The 1806 DFF cells and their 684.61848 area remain unchanged. All mapped register-name prefix counts match B02, including the 512-bit schedule and input banks, 256-bit digest/hash/working-state groups, and control fields. These counts do not replace the sequential proof.

| Observation | B02 original/MME | E02 t1_balanced/MME | E02 − B02 |
|---|---:|---:|---:|
| Total area | 1304.25390 | 1304.44344 | +0.18954 (+0.014532%) |
| Leaf cells | 8296 | 8315 | +19 |
| Wrapper leaves / area | 2145 / 415.20924 | 2145 / 415.20924 | 0 / 0 |
| Core excluding constants: leaves / area | 5753 / 859.63680 | 5758 / 859.40352 | +5 / −0.23328 |
| Constants: leaves / area | 398 / 29.40786 | 412 / 29.83068 | +14 / +0.42282 |
| FAx1 cells / area | 178 / 36.33336 | 167 / 34.08804 | −11 / −2.24532 |
| Full trial wall | 516.367 s | 536.808 s | +20.441 s |

The core reduction is more than offset by the larger mapping of the unchanged constants RTL. Fewer FA cells do not imply a smaller total circuit: E02 also has 27 more XNOR2xp5 (+3.54294 area), 41 more NAND2xp5 (+2.39112), and 31 fewer AND2x2 (−2.71188), among the other compensations in the [complete signed delta table](mechanism_data/B02_E02/cell_area_delta.csv). The wrapper's 2146 module instances, including the core instance, have identical types and every named port connection; core and constants mappings differ. No cell-count or text-hash result is treated as a complete topology-equivalence result.

### What the low-bit connections establish about reassociation

An explicit local trace distinguishes the operand grouping without relying on `WALLACE_CSA` names. In B02, two inverters produce `n_1323 = not e_reg[6]` and `n_1312 = not e_reg[11]`. AOI22 cell `g39275__7410` takes `(e_reg[11], n_1323)` and `(e_reg[6], n_1312)`, yielding `n_1362 = not(e_reg[6] XOR e_reg[11])`. XNOR cell `g39113__4319` then takes `e_reg[25]` and `n_1362`, yielding **Σ1[0]** on `n_1987`. This follows the actual gate ports and the two inversion cancellations.

B02 forms local sum/carry terms from **h[0] and Σ1[0]**:

```verilog
// B02: complementary sum and carry terms of these two bit inputs
XNOR2xp5_ASAP7_75t_L WALLACE_CSA_DUMMY_OP_groupi_g6917 (
  .A(h_reg[0]), .B(n_1987), .Y(WALLACE_CSA_DUMMY_OP_groupi_n_59));
NAND2xp5_ASAP7_75t_L WALLACE_CSA_DUMMY_OP_groupi_g6938 (
  .A(h_reg[0]), .B(n_1987), .Y(WALLACE_CSA_DUMMY_OP_groupi_n_24));
```

In E02, inverter `g39324` and AO22 `g39189__7410` explicitly produce **Ch[0]** on `n_2056`: A1=`g_reg[0]`, A2=`not e_reg[0]`, B1=`f_reg[0]`, B2=`e_reg[0]`. The local pair feeding the arithmetic network is instead **h[0] and Ch[0]**:

```verilog
// E02: complementary sum and positive carry terms
XNOR2xp5_ASAP7_75t_L WALLACE_CSA_DUMMY_OP_groupi_g6989 (
  .A(h_reg[0]), .B(n_2056), .Y(WALLACE_CSA_DUMMY_OP_groupi_n_53));
AND2x2_ASAP7_75t_L WALLACE_CSA_DUMMY_OP_groupi_g7009 (
  .A(h_reg[0]), .B(n_2056), .Y(WALLACE_CSA_DUMMY_OP_groupi_n_20));
```

The E02 sum term proceeds to XOR cell `g6899`, whose second input is `n_3580`. That signal is the `SN` output of `FAx1 g60862`, with A=`e_reg[25]`, B=`e_reg[6]`, CI=`not e_reg[11]`; its `CON` output is explicitly `UNCONNECTED15`. This is a concrete example of an FA cell used through its sum output with unused carry, so counting FA instances alone cannot reconstruct a carry-propagating adder chain. This note does not infer the polarity of the FA's `SN` function solely from its name.

Thus the newly written `(h + sum1)` pair is **not preserved literally in these traced low-bit sum/carry terms**. Both final implementations contain rewritten, mixed Boolean/arithmetic networks, but their local operand pairing and mapped cells differ. This supports local reassociation by synthesis; it does **not** establish that the complete 32-bit T1 trees were normalized to the same topology, that one has a particular number of compressor levels, or that the core-area change was caused by this one local pair.

Direct locations: [B02 final.v](../runs/remote/r9_8e264167d86f_B_02_trial/native/final.v), lines 3610/3902/3945/3956/13086/13114, and [E02 final.v](../runs/remote/r9_8e264167d86f_E_02_trial/native/final.v), lines 3784/3984/13001/13148/13172/16292. The [saved arithmetic examples](mechanism_data/B02_E02/arithmetic_examples.json) retain the exact instance types, pins, source lines and leaf areas. Both synthesis logs record three rewrites in the selected core datapath configuration; B02 selects configuration 5 and E02 configuration 4. This is supporting execution context, not topology equality. The logs' intermediate generic-area/timing quantities are not substituted for the accepted final PPA measurements.

### Timing and cost remain bounded observations

E02's [worst path](../runs/remote/r9_8e264167d86f_E_02_trial/native/setup_worst.rpt) launches at `core/t_ctr_reg_reg[2]/CLK` and ends at `core/e_reg_reg[31]/D`, the same endpoint as B02. The apparent counter-name change is not evidence of a new state architecture: in **both** final netlists, that instance's QN port drives `w_mem_inst_w_ctr_reg[2]`, and the constants module receives `{t_ctr_reg[5:4], w_mem_inst_w_ctr_reg[3:0]}`. These are actual merged-state connections, with correctness covered separately by full-top proof.

The E02 launch QN arc is 80.6 ps with fanout 13 and load 9.710 fF. It passes through the constants decoder to `K[1]` at AND5 `g7824__8428` (286.0 ps), then XOR/XNOR arithmetic and the late `add_427_26` AOI/OAI/OA chain, reaching `e_reg[31]` at 935.7 ps. B02 passes through `K[2]` and reaches the same endpoint at 935.0 ps. E02's reported cell setup is 14.3 ps rather than B02's 15.0 ps, so `1000 - 50 - 14.3 = 935.7` ps required time. Both slacks remain exactly zero; neither positive timing margin nor a clock-period improvement is observed. The `add_426`/`add_427` naming shift also corresponds to the inserted source comment and is not itself evidence of a new arithmetic operator.

Genus wall is 411.444 s in E02 versus 411.682 s in B02. Total proof wall is 46.423 versus 31.619 s because E02 includes a fresh RTL precheck; full trial wall is 536.808 versus 516.367 s. These single measurements do not establish a runtime advantage or penalty for the reassociation. The [derived comparison](mechanism_data/B02_E02/observations.json) records accepted measurement, area buckets, complete module connection comparisons, and exact raw source bindings. No extra native experiment or expanded test campaign was run for this interpretation.

## Third accepted pilot: W reassociation under MME

E03 (`r9_8e264167d86f_E_03`) is accepted and feasible in [snapshot 20261028T205851.936347Z](../results/epoch2/analysis/20261028T205851.936347Z/evidence_index.json): fresh original-to-mapped proof passes all 33 public outputs, setup WNS/TNS are zero, and applicable electrical checks pass. Only `sha256_w_mem.v` changes: `w_new = d1 + w_9 + d0 + w_0` becomes `w_new = (d1 + w_9) + (d0 + w_0)`, plus a comment ([retained candidate](../runs/remote/r9_8e264167d86f_E_03_trial/candidate/sha256_w_mem.v), line 206). This is unsigned 32-bit modular reassociation with unchanged state.

| Observation | B02 original/MME | E03 w_balanced/MME | E03 − B02 |
|---|---:|---:|---:|
| Total area / leaf cells | 1304.25390 / 8296 | 1304.66214 / 8322 | +0.40824 (+0.031301%) / +26 |
| Core excluding constants: area / leaves | 859.63680 / 5753 | 859.94298 / 5764 | +0.30618 / +11 |
| Constants: area / leaves | 29.40786 / 398 | 29.50992 / 413 | +0.10206 / +15 |
| DFF count / area | 1806 / 684.61848 | 1806 / 684.61848 | 0 / 0 |
| Full trial wall | 516.367 s | 533.338 s | +16.970 s |

Wrapper area remains 415.20924, and all its 2146 module instances retain identical types and named port connections. Both the core and unchanged constants RTL map differently. FAx1 count changes only 178 → 177 (−0.20412 area); larger compensations include AND2x2 −21 (−1.83708), NAND2xp5 +23 (+1.34136), NOR4xp25 +13 (+1.13724), and XOR2x2 +5 (+0.80190). The [complete delta table](mechanism_data/B02_E03/cell_area_delta.csv) accounts for the total; it does not isolate a causal cost of W reassociation.

### A bounded bit-0 W-adder trace

Both mappings directly combine `w_mem[9][0]` and `w_mem[0][0]` in an XNOR2xp5: B02 `WALLACE_CSA_DUMMY_OP3_groupi_g5323` and E03 `...g5253`. In E03, its output `...n_15` enters XNOR `...g5166` together with `d0[0]`, followed by XOR `...g5118` with `d1[0]`. The two XNOR inversions cancel, giving the four-input bit-0 sum parity. Its MAJI `...g5212` joins `d0[0]`, `w_mem[0][0]`, and `w_mem[9][0]`. Thus the new source pairs `(d1+w9)` and `(d0+w0)` are not preserved as literal two-operand stages in this local cone.

The E03 named `d0[0]` and `d1[0]` nets are independently supported by actual gates: two XNOR stages combine schedule word 1 bits 7/3/18, and word 14 bits 19/17/10, respectively—exactly the source rotate/shift inputs. B02 instead combines the w0/w9 XNOR with `n_3685`, then with `d0[0]`; `n_3685` is FAx1 `g60863`'s `SN` output, driven by word 14 bits 10/17 and inverted bit 19, with `CON` unused. Its output polarity is not inferred from the cell name. The [saved local examples](mechanism_data/B02_E03/arithmetic_examples.json) preserve every cited pin, line, area and accepted source binding. These partial connections show local rewriting and different grouping; they do not establish complete 32-bit topology equality or a balanced depth.

### The limiting path moves into the message-schedule cone

E03's [worst path](../runs/remote/r9_8e264167d86f_E_03_trial/native/setup_worst.rpt) runs from `core/w_mem_inst_w_mem_reg[14][19]/CLK` to `core/a_reg_reg[31]/D`, rather than B02's counter-bit-3 to `e_reg[31]` path. The launch QN arc is 69.8 ps, fanout 6, load 6.641 fF. The next FAx1 `g60838` takes word 14 bits 12/19 and inverted bit 21, uses `SN` with unused `CON`, then XOR `...g5255` combines that output with `d0[2]`. The path continues through the W arithmetic network, selection logic and round arithmetic to `a_reg[31]`; its endpoint is reached at 935.2 ps. With 14.8 ps setup and 50 ps uncertainty, required time is also 935.2 ps, leaving zero slack. The different endpoint and setup arc do not establish a timing improvement. E03 is one accepted pilot, not a confirmed gain. The [derived comparison](mechanism_data/B02_E03/observations.json) retains the full descriptive area/module/path data; no additional native run, full-topology enumeration, or intermediate report was produced for this note.

## Fourth accepted pilot: explicitly decoded W read under MME

E04 (`r9_8e264167d86f_E_04`) is accepted and feasible in [snapshot 20261028T210816.631961Z](../results/epoch2/analysis/20261028T210816.631961Z/evidence_index.json), with fresh full-top proof of all 33 public outputs, TNS zero, and 0.2 ps worst setup slack. Only the W read expression changes: the indexed `w_mem[w_ctr_reg[3:0]]` becomes the OR of all 16 equality-masked words; the `<16` condition and `else w_new` remain ([retained source](../runs/remote/r9_8e264167d86f_E_04_trial/candidate/sha256_w_mem.v), lines 152–172). This introduces no don't-care cases or new storage.

| Observation | B02 original/MME | E04 w_decoded/MME | E04 − B02 |
|---|---:|---:|---:|
| Total area / leaf cells | 1304.25390 / 8296 | 1303.67070 / 8314 | −0.58320 (−0.044715%) / +18 |
| Core excluding constants: area / leaves | 859.63680 / 5753 | 858.70368 / 5759 | −0.93312 / +6 |
| Constants: area / leaves | 29.40786 / 398 | 29.75778 / 410 | +0.34992 / +12 |
| DFF count / area | 1806 / 684.61848 | 1806 / 684.61848 | 0 / 0 |
| Full trial wall | 516.367 s | 547.927 s | +31.559 s |

All 2146 wrapper instances retain identical types and named port connections, with wrapper area 415.20924 unchanged. Core savings are partly offset by remapping of the unchanged constants RTL. Whole-design shifts include XOR2xp5 +18 (+2.36196 area), XNOR2xp5 −16 (−2.09952), AND2x2 −16 (−1.39968), and NAND2xp5 +21 (+1.22472); the [complete table](mechanism_data/B02_E04/cell_area_delta.csv) accounts for their net effect.

### The selector is remapped, but the traced bit is not smaller

B02's word-0 enable `n_1417` and E04's `n_1432` both reduce through actual gates to zero on the four low counter bits and on `t_ctr_reg[5:4]`. B02 gates words 0 and 8 in AOI22 `g38842__8246`; E04 gates words 0, 6 and 7 in AOI222 `g43836__8428`. At the other end, B02 combines words 7/14 and the computed W-new bit in AOI222 `g38840__1705`; E04 combines word 14/W-new in AO22 `g44025__7410`, then merges that result with words 13/15 in AOI221 `g43747__5477`. The final collection changes from AND4 plus NAND5 to AND5 plus NAND3, producing bit-0 outputs `n_2051` and `n_2069`, respectively.

The [saved selector examples](mechanism_data/B02_E04/selector_examples.json) retain every pin and source area for these two ten-gate data networks; each includes every stored word's bit 0 exactly once, plus the W-new input. Their areas are **0.96228 → 1.00602**, an increase of 0.04374. This subtotal excludes shared decoder gates, the other 31 bit slices and downstream arithmetic. It establishes a concrete regrouping, while ruling out an explanation that this inspected slice itself accounts for the total saving. The full design's 0.58320 reduction cannot be causally assigned to the selector from one observed mapping.

### A small positive reported margin at a different endpoint

The [E04 worst path](../runs/remote/r9_8e264167d86f_E_04_trial/native/setup_worst.rpt) starts at counter bit 1 and ends at `a_reg[31]`, whereas B02 starts at counter bit 3 and ends at `e_reg[31]`. E04's launch QN arc is 77.2 ps with fanout 11 and 9.262 fF load. Its constant-decoder path reaches `K[5]` through NAND3 `g7946__6260` at 262.5 ps, then traverses round arithmetic to `a_reg[31]` at 935.0 ps. Required time is 935.2 ps because the endpoint setup is 14.8 ps with 50 ps uncertainty. Thus the reported +0.2 ps margin accompanies the same reported data-path time as B02 at a different endpoint/setup arc; it is not a demonstrated clock-frequency improvement. E04 is the first lower-area screening observation among these pilots, well below the 1% area target and without independent confirmation. The [derived comparison](mechanism_data/B02_E04/observations.json) binds the accepted raw sources. No additional native run or intermediate report was made for this interpretation.

## Sixth pilot: all same-state transformations together

E06 (`r9_8e264167d86f_E_06`) combines the four same-state choices under MME.
Its [actual receipt](../results/epoch2/trials/r9_8e264167d86f_E_06.json) and
[snapshot 20261028T211827.219117Z](../results/epoch2/analysis/20261028T211827.219117Z/evidence_index.json)
record passing RTL precheck, fresh original-to-final proof of all 33 public
outputs, applicable electrical checks, and zero setup WNS/TNS. It measures
1304.91000 library_area: 0.65610 larger than B02, and 1.23930 larger than the
individual decoded-read pilot E04. Combining these transformations did not
improve the selected baseline in this observation.

| Area bucket | B02 original/MME | E06 all_same_state/MME | E06 − B02 |
|---|---:|---:|---:|
| Wrapper | 415.20924 | 415.20924 | 0 |
| Core excluding constants | 859.63680 | 859.97214 | +0.33534 |
| Constants | 29.40786 | 29.72862 | +0.32076 |
| Total | 1304.25390 | 1304.91000 | +0.65610 |

The 1806 DFF cells still occupy 684.61848 area units. The wrapper retains all
2146 module instances with identical cell/module types and named port
connections, while the core and constant decoder mappings differ. Leaf count
increases from 8296 to 8311. These observations locate the net increase in
combinational mapping; they do not trace a one-to-one optimization history or
establish equality of the complete arithmetic topologies.

The [saved worst path](../runs/remote/r9_8e264167d86f_E_06_trial/native/setup_worst.rpt)
launches at `core/t_ctr_reg_reg[3]/CLK`, traverses the constants decoder, and
ends at `core/a_reg_reg[31]/D`. Data and required time are both 936.0 ps;
the requirement is `1000 − 50 − 14 = 936` ps with ideal clock latency.
B02 instead reports a 935.0 ps path to `e_reg[31]` with a 15.0 ps setup arc.
The different endpoint and setup arc do not demonstrate a clock-frequency
improvement; both reported slacks are zero. Full-trial wall is 548.191 s,
including 427.304 s Genus and 47.417 s aggregate proof.

The existing read-only comparison entrypoint produced the
[derived observation](mechanism_data/B02_E06/observations.json) and
[complete signed cell-area differences](mechanism_data/B02_E06/cell_area_delta.csv).
The snapshot-bound source files are retained; no additional native operation
or test campaign was run for this interpretation. The six-pilot branch lock
selects `same_state_factorial` from measured mapping or quality signals. It
does not establish that the remaining combinations improve area or that the
observed minimum is globally optimal.

## Same-state refinement observations

These rows describe accepted original-to-final proofs and measured mappings
in the selected MME recipe. They do not confirm a winner or extrapolate to
unmeasured factor combinations. Area deltas use the same fresh B02 reference;
all baseline repetitions remain in the eventual conservative comparison.

| Run / variant | Total area | Core delta | Constants delta | Setup WNS | Full wall |
|---|---:|---:|---:|---:|---:|
| E07 / adds_balanced | 1305.28908 | +0.81648 | +0.21870 | +0.3 ps | 538.553 s |
| E08 / bool_decoded | 1304.03520 | −0.72900 | +0.51030 | 0 ps | 540.295 s |
| E09 / bool_t1 | 1316.92392 | +12.39300 | +0.27702 | +0.4 ps | 543.781 s |
| E10 / bool_w | 1303.83108 | −0.21870 | −0.20412 | +0.1 ps | 540.678 s |
| E11 / combo_t0_w1_b0_d1 | 1304.98290 | +0.67068 | +0.05832 | 0 ps | 547.104 s |
| E12 / combo_t0_w1_b1_d1 | 1305.09954 | +0.39366 | +0.45198 | 0 ps | 544.901 s |
| E13 / combo_t1_w0_b1_d1 | 1303.56864 | −0.58320 | −0.10206 | +0.3 ps | 559.340 s |
| E14 / combo_t1_w1_b0_d1 | 1303.83108 | 0 | −0.42282 | +0.1 ps | 552.973 s |
| E15 / combo_t1_w1_b1_d0 | 1304.99748 | +0.58320 | +0.16038 | 0 ps | 534.395 s |
| E16 / decoded_t1 | 1305.56610 | +1.06434 | +0.24786 | 0 ps | 550.183 s |

E07 combines T1 and W-addition reassociation. Its 8301 leaf cells are five
more than B02, while the core itself has two fewer leaf cells but occupies
more area. All 1806 DFFs and the wrapper's 2146 instance types/named-port
connections remain unchanged. Fewer cells in one bucket therefore do not
establish an area reduction; cell type and drive size matter. The complete
[signed cell-area table](mechanism_data/B02_E07/cell_area_delta.csv) retains
the compensating changes rather than attributing the net increase to an
untraced local adder.

The E07 worst path has B02's launch and endpoint names,
`w_mem_inst_w_ctr_reg_reg[3]/CLK` to `e_reg_reg[31]/D`, with 935.0 ps required
and 934.7 ps data time. This is 0.3 ps positive slack under the fixed 1 ns
clock, with no measured frequency change. Its
[snapshot-bound comparison](mechanism_data/B02_E07/observations.json) preserves
the exact source leaf/netlist/path records from snapshot
`20261028T212738.911049Z`; it does not establish complete topological identity
from the shared endpoint names. At that snapshot, the next frozen action was
bool_decoded/MME.

E08 combines Boolean factoring with decoded word selection. Its observed
0.21870 saving relative to B02 is smaller than E04's 0.58320 saving. The core
reduction is partly offset by a larger constants mapping. E08 and E04 each
contain 8314 leaves, yet have different total areas; an equal leaf count is
not an identical mapped circuit. E08 retains the 1806 DFFs and identical
wrapper instance types/ports. Its worst path runs from
`t_ctr_reg_reg[5]/CLK` to `a_reg_reg[31]/D`, with data and required time both
935.8 ps, yielding zero slack. The
[source-bound comparison](mechanism_data/B02_E08/observations.json) and
[signed cell-area table](mechanism_data/B02_E08/cell_area_delta.csv) derive
from snapshot `20261028T213639.702986Z`. This accepted screening observation
does not confirm a gain or establish causal interaction between the two
source transformations.

E09 combines Boolean factoring and T1 reassociation. Its accepted receipt
retains all 33 public-output proof obligations and the same timing/electrical
contract. The [derived comparison](mechanism_data/B02_E09/observations.json)
locates 12.39300 of its 12.67002 area increase in the core, with another
0.27702 in constants. Leaf count rises from 8296 to 8537; the 1806 DFFs and
the complete wrapper instance types/ports remain unchanged.

The [signed cell-area differences](mechanism_data/B02_E09/cell_area_delta.csv)
show 81 fewer FAx1 cells (178 to 97, −16.53372 area), but 59 more XOR2xp5
(+7.74198), 111 more NOR2xp33 (+6.47352), and 41 more XNOR2xp5 (+5.38002),
among other compensations. This is a large redistribution of combinational
mapping despite identical state count. The aggregate counts do not establish
that a particular FA was replaced by a particular gate cone or that the
complete arithmetic topology has been reconstructed. They demonstrate why
fewer full-adder cells cannot by themselves substantiate an area improvement.

E09's worst path is `t_ctr_reg_reg[3]/CLK` to `a_reg_reg[31]/D`, with
934.6 ps data time, 935.0 ps required, and 0.4 ps slack. It remains a fixed
1 ns synthesis result rather than a routed or frequency-improvement claim.
Snapshot `20261028T214548.711129Z` binds its raw leaf/netlist/path sources;
the next action at that snapshot is bool_w/MME. This single combined
observation is substantially larger than either separate pilot E01 or E02,
but it is not a statistical or causal factorial-interaction estimate.

E10 combines Boolean factoring and W-addition reassociation. Its
[source-bound comparison](mechanism_data/B02_E10/observations.json) records a
0.42282 screening reduction relative to B02, split between core −0.21870
and constants −0.20412. The constants bucket has one more leaf cell (399
versus 398) while occupying less area, another example of cell count and
cell-area sum measuring different properties. Total leaf count is 8293;
all 1806 DFFs and wrapper instance types/ports remain unchanged. The complete
[cell-area differences](mechanism_data/B02_E10/cell_area_delta.csv) retain
the mapping redistribution without assigning it to an untraced local cone.

Its reported worst path runs from `t_ctr_reg_reg[3]/CLK` to
`e_reg_reg[31]/D`, with 934.9 ps data, 935.0 ps required, and 0.1 ps slack.
The observation passes original-to-final proof and the fixed setup/electrical
contract. It remains 0.16038 larger than E04's decoded-only screening point,
and has no independent confirmation. Snapshot `20261028T215451.023199Z`
retains its actual measurement and 540.678 s full-trial cost.

E11 combines W-addition reassociation with decoded word selection. Its
[source-bound comparison](mechanism_data/B02_E11/observations.json) locates
the 0.72900 area increase in core +0.67068 and constants +0.05832, with
8339 leaves, unchanged 1806 DFFs, and identical wrapper instance types/ports.
It is 1.31220 larger than decoded-only E04. The corresponding
[cell-area table](mechanism_data/B02_E11/cell_area_delta.csv) records the
mapping changes without assigning the increase to a single untraced cone.
Its worst path starts at `w_mem_inst_w_ctr_reg_reg[5]/CLK` and ends at
`e_reg_reg[31]/D`, with data and required time both 935.1 ps and zero slack.
Snapshot `20261028T220419.454405Z` retains the accepted full-top proof,
setup/electrical evidence and 547.104 s full-trial cost. This combined
observation supplies no area improvement or confirmation.

E12 adds Boolean factoring to the W-reassociation/decoded-read combination.
Its [source-bound comparison](mechanism_data/B02_E12/observations.json)
records core +0.39366 and constants +0.45198, summing to +0.84564 versus
B02. The design has 8309 leaves, unchanged 1806 DFFs, and identical wrapper
instance types/ports. The [signed cell-area table](mechanism_data/B02_E12/cell_area_delta.csv)
retains the underlying redistribution. It measures 0.11664 larger than E11;
this observation does not support monotone improvement from accumulating
source-level rewrites.

The reported worst path launches at `t_ctr_reg_reg[4]/CLK` and ends at
`e_reg_reg[31]/D`, with data and required time both 935.4 ps. Zero slack
passes the fixed synthesis contract without positive margin or a frequency
improvement. Snapshot `20261028T221331.534760Z` retains the accepted
33-output final proof and setup/electrical results, with 544.901 s full-trial
wall. This is another qualified screening observation with no area gain
or independent confirmation.

E13 combines T1 reassociation, Boolean factoring and decoded word selection.
Its [source-bound comparison](mechanism_data/B02_E13/observations.json)
records a new screening minimum of 1303.56864: 0.68526 (0.0525404%) below
B02, and 0.10206 below the earlier E04 minimum. Both core and constants
areas decrease, by 0.58320 and 0.10206 respectively. It has 8305 leaves,
the same 1806 DFFs, and identical wrapper instance types/ports. FAx1 count
increases from 178 to 181 despite the smaller total area. The complete
[cell-area differences](mechanism_data/B02_E13/cell_area_delta.csv) include
25 more NAND2xp5 (+1.45800), nine fewer XNOR2xp5 (−1.18098), 12 fewer
AO21x1 (−1.04976), and 18 fewer NOR2xp33 (−1.04976), among other offsets.
These aggregate changes do not identify a unique causal optimization edit.

The worst path now launches from `w_mem_inst_w_mem_reg[1][8]/CLK` and ends
at `a_reg_reg[31]/D`; B02 instead launches from a counter bit through the
constant decoder to e[31]. E13's data/required times are 935.4/935.7 ps,
giving 0.3 ps slack under the fixed 1 ns clock. Its early path includes
inverter `g35427`, then the SN output of FAx1 `g64098`, whose CON port is
explicitly unconnected. The FA's other inputs are W[1] bits 19 and 4;
together with bit 8 these are the three source positions in `sigma0[1]`.
The SN net then explicitly joins an XOR followed by an XNOR with `d1[1]`
in the W-expansion network. Thus this saved path is not merely the decoded
word-read selector inferred from the variant name.

The [four-cell named-port trace](mechanism_data/B02_E13/path_examples.json)
retains exact source lines and bindings. It does not infer the polarity of
SN from its name, reconstruct the full adder tree, or attribute area saving
to this one path. Snapshot `20261028T222235.161291Z` records passing
33-output proof and setup/electrical admission, with 559.340 s full-trial
wall. The new minimum remains a screening observation below the 1% target,
without a winner lock or independent confirmation.

E14 combines both addition reassociations with decoded reading. Its
[source-bound comparison](mechanism_data/B02_E14/observations.json)
records exactly B02's total core area, 859.63680, despite 19 more core leaf
cells. The constants bucket measures 28.98504, 0.42282 smaller than B02;
this accounts for the net screening reduction by retained area buckets.
It does not establish that a constant-module RTL edit caused the saving:
the transformation changes other RTL, and global mapping may redistribute
cell choices. The [signed cell-area table](mechanism_data/B02_E14/cell_area_delta.csv)
preserves those compensations.

E14 and E10 have identical total area 1303.83108 and 0.1 ps worst slack,
yet E14 has 8326 leaves versus E10's 8293, different cell histograms, and
a different worst-path launch. Equal area is therefore not an implementation
equivalence class. Both retain 1806 DFFs and unchanged wrapper instance
types/ports, with separate passing original-to-final proofs.

E14's worst path runs from `w_mem_inst_w_mem_reg[1][20]/CLK` to
`e_reg_reg[31]/D`, with 935.8 ps data and 935.9 ps required. Its
0.42282 reduction remains smaller than E13's 0.68526, without independent
confirmation. Snapshot `20261028T223201.087533Z` binds the accepted
proof/setup/electrical evidence and 552.973 s full-trial wall.

E15 combines both addition reassociations and Boolean factoring while
retaining indexed word reading. Its
[source-bound comparison](mechanism_data/B02_E15/observations.json)
records core +0.58320 and constants +0.16038, summing to +0.74358 versus
B02. The design has 8303 leaves, unchanged 1806 DFFs, and identical wrapper
instance types/ports. Its core has two fewer leaves despite occupying more
area; the [signed cell-area table](mechanism_data/B02_E15/cell_area_delta.csv)
retains the compensating cell choices.

The E15 worst path runs from `t_ctr_reg_reg[5]/CLK` to
`a_reg_reg[31]/D`, with data and required time both 935.3 ps. Its zero
slack passes the fixed setup contract without positive margin. Snapshot
`20261028T224053.297167Z` retains the accepted original-to-final proof and
electrical evidence, with 534.395 s full-trial wall. This triple combination
does not improve area or supply independent confirmation.

E16 combines T1 reassociation and decoded reading, completing the fixed-MME
same-state table. Its [source-bound comparison](mechanism_data/B02_E16/observations.json)
records core +1.06434 and constants +0.24786, summing to +1.31220 versus
B02. It has 8320 leaves, unchanged 1806 DFFs, and identical wrapper
instance types/ports. The [signed cell-area differences](mechanism_data/B02_E16/cell_area_delta.csv)
retain the redistribution. Its worst path runs from `t_ctr_reg_reg[3]/CLK`
to `a_reg_reg[31]/D`, with data and required time both 935.2 ps and zero
slack. Snapshot `20261028T225017.072338Z` retains passing 33-output proof,
setup/electrical evidence and 550.183 s full-trial wall. This combination
does not improve area.

### Fixed-MME binary domain coverage

At that snapshot, all 16 same-state binary combinations have qualified
feasible observations: three original/MME baselines and one observation for
each of the 15 non-original combinations. Five non-original combinations
have smaller area than the original baseline and ten have larger area.
The [compact four-factor table](mechanism_data/MME_factorial_20261028_225017/table.md),
[CSV](mechanism_data/MME_factorial_20261028_225017/table.csv), and
[source bindings](mechanism_data/MME_factorial_20261028_225017/summary.json)
retain every cell and its F/I/X/P counts. E13 remains the observed minimum,
1303.56864, with no 1% target attainment or independent confirmation.

This is complete measured coverage of that fixed-recipe binary subset,
not of the whole catalog or recipe domain. The rotate16 attempt remains a
failed precheck, queue variants remain unmeasured, and the two predeclared
candidate recipe crossings are separate. The controller has started the
current minimum's MMM crossing; a winner lock and fresh C-phase trials
remain pending. The table is descriptive and supports no statistical
significance or global-optimality claim.

## Recipe-cross observations for the selected screening RTL

The predeclared crossings use `combo_t1_w0_b1_d1`, the fixed-MME screening
minimum, without changing its source bytes. At snapshot
`20261028T230057.791350Z`, MMM has completed and HHE is still pending:

| Recipe | Fresh original area | Candidate area | Candidate status |
|---|---:|---:|---|
| MMM | 1305.08496 | 1303.80192 | Accepted feasible E17 |
| MME | 1304.25390 | 1303.56864 | Accepted feasible E13 |
| HHE | 1311.15024 | 1313.43930 | Accepted feasible E18 |

The reference for the headline remains the strongest fresh original recipe,
MME. E17's 0.45198 reduction against that reference is smaller than E13's
0.68526 reduction. The weaker original/MMM denominator is not substituted
to enlarge the headline gain. All of these are screening observations; no
final confirmation is established by these screening values. The selector
subsequently saved the E13/MME winner lock before starting C.

The [B02/E17 comparison](mechanism_data/B02_E17/observations.json) records
core area 859.28688 and constants area 29.30580, with 8310 leaves,
unchanged 1806 DFFs, and identical wrapper instance types/ports. E17's worst
path runs from `w_mem_inst_w_mem_reg[1][10]/CLK` to `e_reg_reg[31]/D`, with
data/required time 935.0/935.0 ps and zero slack. The accepted receipt
retains the original-to-final proof, fixed electrical/setup checks, and
576.120 s full-trial wall, including 446.412 s Genus and 49.428 s aggregate
proof. The [signed cell-area table](mechanism_data/B02_E17/cell_area_delta.csv)
preserves all differences against the selected original/MME mapping.

The [same-RTL recipe comparison](mechanism_data/E13_E17/observations.json)
isolates the measured MMM/MME change in settings. MME has 0.23328 less area
and five fewer leaves than MMM; their wrapper and all 410 constant-module
instance types/named-port connections are identical. The area difference is
in the core. A further 5123 same-named core instances retain identical types
and connections, but that count does not reconstruct or causally explain
all remaining core changes. The [recipe-only signed delta table](mechanism_data/E13_E17/cell_area_delta.csv)
records the redistribution.

For comparison, changing original RTL from MMM to MME saved 0.83106 area
units, whereas it saved 0.23328 for this candidate. These actual measured
sensitivities do not imply a general or statistically significant recipe
advantage. Formal reference/selected-recipe attribution still follows the
final winner lock; if both recipes are MME, its four-cell interaction remains
N/A rather than forcing a new reference to manufacture that statistic.

E18's [bound comparison](mechanism_data/B02_E18/observations.json) reports
1313.43930 library_area and 8510 leaves, 9.18540 above the selected original
MME baseline and 2.28906 above fresh original HHE. Its 1806 DFFs retain
684.61848 area. HHE places all leaves in the top module: the MMM/MME
`sha256_core` and constants submodules are absent. The helper's path-based
`wrapper` bucket therefore denotes the whole flattened top for this row;
it does not mean the external wrapper alone grew by that amount. The
per-module buckets cannot be compared as corresponding functional regions.
The full-netlist leaf sums and signed cell deltas remain valid descriptive
observations. Worst setup path starts at `core_t_ctr_reg_reg[4]/CLK` and
ends at `core_a_reg_reg[31]/D`, with 934.9 ps data, 935.2 ps required time
and 0.3 ps slack. Full-top final proof and applicable electrical checks pass;
the complete trial took 557.043 s, including 429.289 s Genus. Higher effort
did not improve this candidate's measured area. These settings also change
hierarchy, so the result does not isolate a single Boolean transformation.

## Reuse in the final report

The defensible H1 statements are that changing final optimization effort produced a small mapped-cell redistribution including an exactly traced K[5] gate combination, and that the first Boolean-factoring pilot locally converged to the same Ch/Maj cell forms while producing a slightly larger overall mapping and a different limiting path. The T1-reassociation pilot changes a directly traced low-bit operand pair and reduces core area, but a larger constants mapping offsets that reduction; the complete 32-bit adder topology has not been shown equivalent. The decoded-W pilot has a small total area reduction despite an increase in its inspected bit-0 data network. Register count remains unchanged; E04 reports 0.2 ps worst slack versus zero in the preceding controls and pilots. H2 requires the selected reference repeats and final 3+1 confirmation; this memo is not that confirmation. H3 needs measured candidate × recipe cells and explicitly descriptive attribution; a nominal catalog is not crossed experimental coverage. H4 needs actual paired postroute receipts under the separate physical owner.

All observations remain limited to the fixed LVT TT model, 1 ns constraint and `qualified_revised` technology status. The RC-calibration limitation, lack of independent multicorner/sign-off validation, and synthesis/postroute distinction remain in force. Full-trial wall time includes more than Genus time; the 513.827/516.367 s values must not be relabelled synthesis-only runtimes. Failed epoch-1 Q attempts and recovery waiting remain in the inherited owner cost and are not erased by these successful controls.

The [derived observation record](mechanism_data/B01_B02_observations.json) binds the exact two leaf/netlist/path source files used for this memo and contains the unrounded computed sums. No native tool was run to produce this note.
