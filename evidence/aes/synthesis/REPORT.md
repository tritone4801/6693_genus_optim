# AUTO_VLSI AES continuation report

## 1. Outcome

The continuation source is native-qualified for the enabled serial synthesis and proof profile. The four independently cold five-hour arms sealed under a valid common contract. The new primary result is JOINT_GUIDED trial `trial_0016`, which reduced whole-top mapped area from 2207.92230 to 2053.08270 `library_area` (exactly 7.012909829299699541057219269% under the report's decimal convention). Setup WNS was 0.1 ps and setup TNS was 0 ps. The trial used `forward:explorer_normal`, `inverse:nist_low_depth`, and HHE. Its first strict target crossing occurred at 2366.531 s and its final winner was accepted at 11830.407 s within the 18,000-second campaign. The full original-to-generated and generated-to-mapped proofs passed. [Status](IMPLEMENTATION_STATUS.json) · [Locked winner](locked_guided_winner/WINNER.json)

The independent fresh 2×2 supports the locked result and attributes the reduction chiefly to the RTL structure. The physical qualification reached native Innovus and reproduced `IMPTR-2101` during special routing. The matched physical pair was gated out. [Confirmation ledger](raw_study_mirror/study/locked_2x2/confirmation_report.json) · [Physical qualification](PHYSICAL_DIAGNOSIS.md)

## 2. Scope and provenance

| Binding | Value |
| --- | --- |
| Repository and isolated branch | `tritone4801/6693_genus_optim`, `work/auto-vlsi-continuation-20261108` |
| Qualified revision and historical source base | `65a4b910595572334725c06cada47132678eca3e`, from `a7d31e6ec3fa2f4b3508f3fcd523caccbc1e6c42` |
| Original secworks AES | Revision `80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc`, original bundle SHA-256 `ea19567dccd326570f9ab7697daaf5f74657e870109c85d0ea8bebd82593ae74` |
| Source capsule SHA-256 | `8bb68337014f11605a6e131c416b1a40d07e52e8c39b9da3dc0a60e385654ee0` |
| Qualified catalog SHA-256 | `a99e0a868c5514f94809ec4ed1b79a6a406fd41c8198664a546138db6340e7b6` |
| Ordered 12-recipe matrix SHA-256 | `0e77f2008c71fd2bb4b75f9c47fc113cfe6d1d060b576237bbd950ef9c9bad62` from compact key-sorted JSON of the protocol's `recipes` list |
| Frozen study manifest SHA-256 | `6c1ce77a1da4064056d32471ece18547e10cb26c8913c8c64f638fa6861144b4` |
| Common protocol SHA-256 | `236cd14ad9993d988613f9899c236181c05f7fd838c8356c206dd037a4c3d497` |
| Resource profile identity | `8416e586cfa630c1d88565cfc89db8064edfd8bc4927ee5194850f8d52ec3b3a` |
| Native builds | Genus 21.16-s062_1, Conformal 21.20-s200, Innovus 21.16-s078_1 |
| Native runtime | `cadpc12` XFS scratch, boot ID `c86eb153-974f-4ac8-aa88-b7b70ad37930`, resident PID 120538 and start ticks 6403276 |
| Study and order | Seed 20261108, JOINT_GUIDED → P_ONLY → JOINT_RANDOM → RTL_ONLY |

The legal space combines six forward S-box and three inverse S-box implementations with twelve Genus recipes. The original RTL with MHH (medium generic, high map, high opt) is each arm's independently measured baseline. The three reference policies traverse their declared spaces with a seeded fixed permutation. Every arm starts with a fresh database and without another arm's candidate measurements, fitted model, target cache or target proofs. Immutable catalog and technology references and frozen qualification latency priors are common. Each arm uses the original boot-time and UTC cutoff. [Frozen manifest](FROZEN_STUDY_MANIFEST.json) · [Common protocol](raw_study_mirror/common_protocol.json)

The whole AES top covers 128- and 256-bit keys, encryption and decryption, key expansion, asynchronous reset and control, all 32 read-data bits and exact cycle alignment. The tool platform is ASAP7 LVT TT with the pinned cell set. The common SDC uses a 1 ns clock, setup/hold uncertainties of 50/20 ps, 20 ps clock transition, 50 ps input transition, zero minimum and 200 ps maximum I/O delays, 200 ps maximum transition, and the bound output load of approximately 2.573 fF. The exact serialized settings and interpreted technology files are in the protocol. Synthesis area is summed in source Liberty `library_area`. Synthesis feasibility requires valid whole-top setup timing coverage, nonnegative WNS, zero TNS and passing electrical checks. Hold is diagnostic at synthesis. [Common protocol](raw_study_mirror/common_protocol.json)

C0 screens emitted functions. C1 proves original against generated RTL under E/E, and C2 proves generated RTL against the exact fresh mapped netlist under DC/E. The frozen sequential semantics add no input/reset assumption and preserve the original treatment of undefined values. The independent consumer checks effective settings, complete proof inventory, cell totals and committed evidence under the original deadline. Same-context C1 reuse requires exact obligation identity. C2 runs once per mapped obligation, with higher-effort recovery disabled for the common profile. [Qualification matrix](QUALIFICATION_MATRIX.md)

Common qualification first sealed a rejection at 790.669 s when the independent consumer detected stale decoded-Liberty paths despite complete native proof. The one correction verified the five ordered decoded content hashes and bound the actual resolved paths. Two fresh qualification trials then passed, with the qualification sealed at 3010.004 s on the same original 7200-second clock, including failure and repair. The corrected source had 129 software checks pass and four skipped. Native qualification and the software result retain separate receipts. [Failure and correction](COMMON_QUALIFICATION_CORRECTION.md) · [Native qualification](COMMON_NATIVE_QUALIFICATION.json) · [Software result](SOFTWARE_REGRESSION_04.xml)

The human SSH entry was MobaXterm on `cadpc15`, with headless Genus, Conformal and independent Innovus execution on `cadpc12`. Local VPN loss interrupted observation and transfer. The restored SSH session read the original terminal resident and all sealed contexts. CIW, the Virtuoso daemon and Spectre were outside the batch. [Transport history](NETWORK_READBACK.json) · [Terminal snapshot](NATIVE_SNAPSHOT.json)

## 3. Four-method comparison

| Method | Legal space | Eligible / attempted | Distinct RTL / recipes proposed | Fresh baseline | Best accepted area | Reduction | Setup WNS (ps) | First strict >3% (s) | 18,000 s mean reduction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| JOINT_GUIDED | 216 | 22 / 23 | 10 / 7 | 2207.92230 | 2053.08270 | 7.0129098293% | 0.1 | 2366.531 | 4.3087698372% |
| P_ONLY | 12 | 12 / 12 | 1 / 12 | 2207.92230 | 2207.71818 | 0.0092448905% | 16.9 | Not reached by 18,000 | 0.0053568665% |
| JOINT_RANDOM | 216 | 21 / 22 | 13 / 9 | 2207.92230 | 2071.84716 | 6.1630402483% | 0.0 | 3308.420 | 4.8052931512% |
| RTL_ONLY | 18 | 17 / 18 | 18 / 1 | 2207.92230 | 2053.08270 | 7.0129098293% | 0.1 | 1518.410 | 6.3626155028% |

Each baseline had 16.9 ps setup WNS, zero setup TNS and a complete identity/C2 acceptance. All winners had zero setup TNS. The exact strict crossing is `100 × A_best < 97 × A0` on each arm's own positive baseline. Equal area retains the earlier durable eligible event. The four cold baselines agree in measured area and setup WNS. [Native comparison](raw_study_mirror/report/COMPARISON_REPORT.json)

| Method | Start UTC | Baseline accept (s) | Winner and acceptance (s) | Seal elapsed (s) | Termination |
| --- | --- | ---: | --- | ---: | --- |
| JOINT_GUIDED | 2026-11-08 23:05:41.906 | 747.730782204002 | `trial_0016`, 11830.407408047002 | 18002.239 | No admissible path at horizon |
| P_ONLY | 2026-11-09 04:05:45.145 | 765.8739326930081 | `trial_0010`, 7570.066061951002 | 9093.757 | Exhausted legal space |
| JOINT_RANDOM | 2026-11-09 06:37:19.351 | 750.1869333119976 | `trial_0010`, 8058.808900313001 | 18002.153 | No admissible path at horizon |
| RTL_ONLY | 2026-11-09 11:37:22.429 | 769.5528816860024 | `trial_0007`, 5356.297562224994 | 13984.181 | Exhausted legal space |

The two horizon seals include about 2.24 s and 2.15 s of terminal bookkeeping beyond their cutoffs. Zero late or unfinished actions contributed service or updates to the accepted curves. The two exhausted arms keep their last eligible values through the common analysis horizon. Before baseline acceptance, improvement is unavailable and contributes zero to the full-horizon mean. Steps follow exact eligible timestamps. [Native step data](raw_study_mirror/report/aligned_steps.csv) · [Replayed step data](final_readback/reproduced_aligned_steps.csv) · [Exact readback](final_readback/REPRODUCED_SUMMARY.json)

![Aligned mapped area and reduction over elapsed time](final_readback/figures/comparison_anytime.svg)

The figure uses the original within-arm time axes. Its open markers show the first available baseline and the dashed horizontal line in panel B marks 3%. [Vector figure](final_readback/figures/comparison_anytime.svg) · [PNG figure](final_readback/figures/comparison_anytime.png)

## 4. Computational efficiency

| Method | Stage service (wall s) | C0 / C1 / Genus / C2 (wall s) | Native / supervisor / controller CPU (s) | C1 reuse hits / fresh starts | C2 starts / retries | Rejected action service (s) |
| --- | ---: | --- | --- | --- | --- | ---: |
| JOINT_GUIDED | 16367.500 | 82.395 / 200.246 / 14965.376 / 1119.483 | 16411.401 / 841.238 / 546.685 | 13 / 9 | 23 / 0 | 713.783 |
| P_ONLY | 8796.022 | 35.097 / 0 / 8126.780 / 634.145 | 8512.131 / 441.678 / 265.509 | 11 / 0 | 12 / 0 | 0 |
| JOINT_RANDOM | 16812.128 | 83.853 / 281.280 / 15376.508 / 1070.487 | 16957.071 / 860.852 / 531.486 | 9 / 12 | 22 / 0 | 726.191 |
| RTL_ONLY | 13459.284 | 67.760 / 393.105 / 12131.231 / 867.189 | 13641.922 / 703.694 / 450.515 | 0 / 17 | 18 / 0 | 719.338 |

A fresh original identity check requires no native C1 start. Three attempts were excluded for C2 `SOLVER_ABORT` (native exit 96, 3018 equivalent, zero non-equivalent, one aborted DFF and zero uncompared). They were guided `trial_0011`, random `trial_0009` and RTL-only `trial_0003`. Their failed-action service is a subset of stage service. Native, supervisor and controller CPU scopes are separate. Admission, preparation, acceptance, cleanup and wait categories reconcile to elapsed in the resource ledgers. [Comparison and exclusions](raw_study_mirror/report/COMPARISON_REPORT.json) · [Resource readback](final_readback/TERMINAL_READBACK_RECEIPT.json)

| Method | New advisory probes / wall s | Admission wait / no admissible path wait (s) | Median estimated / actual reserve-to-accept (s) | Reserved core-s / lane occupancy | Peak RSS / available floor (GiB) |
| --- | --- | --- | --- | --- | --- |
| JOINT_GUIDED | 87 / 14.603 | 0 / 1008.696 | 1189.608 / 720.175 | 32735.151 / 90.92% | 2.633 / 54.741 |
| P_ONLY | 36 / 6.228 | 0 / 0 | 1185.133 / 759.675 | 17592.100 / 96.73% | 2.672 / 54.650 |
| JOINT_RANDOM | 90 / 13.613 | 0 / 583.706 | 1221.880 / 766.870 | 33624.415 / 93.39% | 2.771 / 54.483 |
| RTL_ONLY | 88 / 13.751 | 0 / 0 | 1233.306 / 757.714 | 26918.732 / 96.25% | 2.686 / 54.181 |

The medians use paired estimate and realized reservation-to-acceptance records. Advisory probe wall is a subset of admission overhead. No native checkout failures or license waits were recorded. The one lane reserved CPUs 10 and 11 in a pool of four distinct physical cores (logical CPUs 10–13). Peak active native core count was two in each arm. Lane occupancy is reserved core-seconds divided by twice the elapsed seal time, and memory values are sampled. Initial SSH observation and transfer helpers used host-default affinity. Subsequent readback and archive helpers selected CPUs 12 and 13. The native stage CPU masks, ownership cleanup and resource bounds were checked from the stage receipts. [Resource readback](final_readback/TERMINAL_READBACK_RECEIPT.json) · [Qualification matrix](QUALIFICATION_MATRIX.md)

## 5. Guided policy and limited attribution

All 75 decision records replayed with exact action order and selection provenance. The three references used seeded permutations independent of observed area. Guided used four anchors, five exploration-floor actions, eleven opportunity-scoped factor-rank actions, one conditional second recipe, one forward/inverse pairing and one Pareto recipe pair. Ranking used within-arm evidence and the declared opportunity set. Frozen qualification priors initialized the remaining-path cost estimator, with separate hard kill caps and a durable acceptance deadline. [Policy replay](final_readback/REPRODUCED_SUMMARY.json) · [Guided ledger](raw_study_mirror/study/JOINT_GUIDED/events.jsonl)

In this seed RTL_ONLY reached the strict target first, tied the guided best area, and had the highest full-horizon mean reduction. JOINT_RANDOM had a lower final reduction and a higher full-horizon mean than JOINT_GUIDED. P_ONLY's entire recipe space on the original RTL yielded about 0.009245% improvement. The single seed supports descriptive comparisons on this AES benchmark. Statistical superiority, unseen-design performance and the model's isolated contribution remain unmeasured. [Native comparison](raw_study_mirror/report/COMPARISON_REPORT.json)

## 6. Locked fresh 2×2

The parent is new guided `trial_0016`, whose original mapped netlist SHA-256 is `8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81`. The child binds the parent protocol, SQLite database and sealed result. The four distinct actions ran under one fresh 7200-second confirmation context and sealed at 2973.281 s. Each corner ran fresh Genus and complete C2. C1 used the original identity on A00 and a fresh full proof on A10, then reused those same-context identities on A01 and A11 respectively. [Winner lock](locked_guided_winner/WINNER.json) · [Confirmation readback](final_readback/TERMINAL_READBACK_RECEIPT.json)

| Corner | RTL | Recipe | Area (library_area) | Setup WNS / TNS (ps) | Acceptance (s) |
| --- | --- | --- | ---: | --- | ---: |
| A00 | Original | MHH | 2207.92230 | 16.9 / 0 | 749.647315 |
| A01 | Original | HHE | 2207.71818 | 16.9 / 0 | 1507.577446 |
| A10 | Locked | MHH | 2053.08270 | 0.1 / 0 | 2249.224785 |
| A11 | Locked | HHE | 2053.08270 | 0.1 / 0 | 2972.789193 |

All corners passed setup, electrical and proof acceptance. A positive saving means lower area. HHE saves 0.20412 (0.0092448905%) on the original RTL and 0.00000 on the locked RTL. The structural saving is 154.83960 (7.0129098293%) at MHH and 154.63548 (7.0043124798% against A01) at HHE. The total A00-to-A11 saving is 154.83960 (7.0129098293%). The interaction, defined as incremental recipe saving on the locked RTL minus that on original RTL, is `A10 + A01 − A00 − A11 = −0.20412`. The strict target persisted at A11. [Native 2×2 result](raw_study_mirror/study/locked_2x2/confirmation_report.json)

## 7. Physical confirmation

Physical prequalification used a separate 7200-second context. Innovus 21.16-s078_1 imported the pinned historical original baseline for this capability probe and produced a floorplan. Innovus logged `Threads Configured:2` and two timing threads. Both capability and import-stage receipts bind CPUs 10 and 11. After 149.279 s, the context sealed `BLOCKED_TECHNOLOGY_CONTRACT` with the original diagnostic during `route_special`.

> `**ERROR: (IMPTR-2101): Layer M10: Pitch=11520x9 is still less than min width=32000 + min spacing=640.`

The surrounding native report gives pitch 1280 DBU and 937 of 937 gaps below the required 8.160 coordinate µm. The technology and DEF use 4000 DBU per coordinate µm. The LEF `Pad` rule matches the diagnostic's nominal pitch and rule dimensions. The generated `Pad` track steps were 1440 DBU in X and 1536 DBU in Y. The correspondence to the router's M10 name remains an inference. The native time and capacitance getters read 1 ps and 1 fF before and after import. Two unsupported `set_units` warnings left full effective SDC equality unqualified. Typed CTS fixtures passed at software scope. The native stop preceded placement and CTS readback. [Physical diagnosis](PHYSICAL_DIAGNOSIS.md) · [Native outcome](PHYSICAL_PREQUALIFICATION_RESULT.json) · [Raw archive](physical_qualification.tar.gz)

The matched pair's 21,600-second allowance remained unused. A qualified pair would use the same resolved floorplan, pins, routing, timing and RC contract for original MHH and locked guided HHE. Routed standard-cell area, setup and hold, electrical, connectivity, DRC, congestion and complete original-to-final proof are unavailable. Foundry sign-off is outside this predictive ASAP7 evaluation. [Status](IMPLEMENTATION_STATUS.json)

## 8. Historical eight-hour result

The sealed historical main began 2026-11-05 02:34:02.588757 UTC and used its original amended 28,800-second horizon. Its first strict crossing was at 2454.959902 s. Its observed prefix at 18,000 s ended at 2065.34448 and 6.457556047%, first accepted as `trial_0015` at 11153.866921 s. The historical 8h winner `trial_0031` was accepted at 23303.340164 s and achieved 7.012909829299699541057219269%. The campaign recorded 35 attempts, 31 eligible results and four C2 UNKNOWN outcomes. The historical 2×2 showed structural benefit with zero incremental recipe saving on the chosen RTL. The prefix inherits the original longer-horizon decisions and is excluded from the new cold comparison. [Original pins](HISTORICAL_INTEGRITY.json) · [Final preservation receipt](HISTORICAL_FINAL_READBACK.json)

The original 184,205,835-byte archive and all 16 pinned members match their prior hashes. The separately derived abort diagnostics retain the original UNKNOWN dispositions. [Historical receipt](HISTORICAL_FINAL_READBACK.json) · [Abort diagnostics](HISTORICAL_ABORT_DIAGNOSTICS.json)

## 9. Limitations and next work

This policy was developed after inspecting prior implementation behavior on this known AES benchmark. The new arms used frozen method contracts, and historical target measurements stayed outside their cold state. The comparison uses one seed and a single serial profile. Genus uses its installed default internal seeding. Equal area across fresh runs can accompany distinct mapped netlist bytes, so proof and artifact identity remain specific to each run. A repeat or new DUT would require a separate frozen study specification. [Scope and source inventory](INPUT_INVENTORY.json) · [Common protocol](raw_study_mirror/common_protocol.json)

The residual native engineering obligation is to bind the router's M10 name to the source layer on the actual database and demonstrate a documented, rule-clean track configuration with the original pin, power, via, signal and clock requirements. Effective SDC parity and typed native CTS readback would then be required before either role of the matched pair could enter. [Physical diagnosis](PHYSICAL_DIAGNOSIS.md)

## 10. Reproduction and handoff

The handoff contains the frozen source, exact guided RTL/netlist/SDC/proofs, four sealed arm databases and ledgers, raw attempts and per-arm costs, the fresh 2×2 database, the physical qualification archive and the historical pins. The native comparison export is 151,792 bytes with SHA-256 `a9c010424ce0424611fdc91f44b11f5e42bd42690aca7e95c87b240b1b278e39`. Local replay re-derived the strict crossing, every eligible curve transition, the horizon mean and the selection sequences. Protected Cadence and course technology inputs remain external, with exact references in the common protocol. [Reproduction commands](REPRODUCTION.md) · [Durable evidence hashes](FINAL_EVIDENCE.sha256) · [Source bindings](native_correction_inputs/SOURCE_REVISION.json) · [Readback receipt](final_readback/TERMINAL_READBACK_RECEIPT.json)
