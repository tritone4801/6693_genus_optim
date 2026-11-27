# AES top-level UVM verification

UVM 1.2 environment for the secworks AES top (`aes.v`), run on both the original
RTL and the area-optimized winner (trial_0016) from `pnr_opt/rtl/`.

## Structure

| Part | File | What it does |
|---|---|---|
| Reference model | `model/aes_ref.c` | AES-128/256 from FIPS-197 (S-box derived from GF(2^8) inverse + affine map); DPI-C entry `dpi_aes` |
| Model self-test | `model/test_aes_ref.c` | FIPS-197 C.1/C.3 and SP 800-38A F.1.1/F.1.5, both directions, plus DPI word order |
| Interface | `tb/aes_if.sv` | cs/we bus, clocking blocks for driver and monitor |
| UVM env | `tb/aes_tb_pkg.sv` | bus agent (driver, monitor), op sequence (key → init → block → next → result), scoreboard, coverage, tests |
| Assertions | `tb/aes_sva.sv` | bound into `aes`: bus X checks, unmapped reads = 0, start/finish protocol, bounded completion, result stability |
| Formal | `formal/aes_formal.sv`, `formal/aes_formal.tcl` | JasperGold: unreachable-encoding proofs, AES-1 command-gating proofs and covers |
| Runner | `run.sh` | `compile`, `sim`, `regress` for Xcelium (default) or VCS (`SIM=vcs`); `gls` gate-level runs and `saif` activity capture (VCS) |

The scoreboard is black-box: it rebuilds register state from monitored bus traffic,
latches key/keylen at `CTRL.init`, computes the expected block with the C model at
`CTRL.next`, and compares the four RESULT words read after `STATUS` shows ready+valid.
Resets clear the shadow state, so results a reset made unpredictable are not checked.

Tests: `aes_fips_test` (standard vectors, enc+dec), `aes_reg_test` (every address read/written,
then FIPS), `aes_rand_test` (`+N_OPS=`, new key 1/3 of ops, key reuse and direction switches),
`aes_reset_test` (four random asynchronous resets during traffic, then FIPS), `aes_fsm_reset_test`
(reset in each submodule's one-cycle INIT state), `aes_busy_test` (init/next written while busy,
and init+next in one write).

Formal (`formal/`): JasperGold properties bound into the RTL; run with
`RTL_DIR=... DV_DIR=... jg -batch -tcl formal/aes_formal.tcl`.

```bash
SIM=vcs ./run.sh regress original
```

## Results (VCS U-2023.03; JasperGold 2024.06)

Regression per design: 2 directed, 8 random seeds x 60 ops, 4 random-reset seeds, the directed
FSM-reset test, and the busy-command test (20 scenarios).
**16/16 runs pass on both original and winner** (RTL with the AES-1 fix). On the vendor
`aes_core.v` (`make_rtl.py --unfixed`) the busy test fails with 66 scoreboard errors.

### Coverage after closure (DUT, merged)

| design | line | cond | toggle | FSM | branch (raw) | assert/cover | cg_op | cg_reg | cg_busy |
|---|---|---|---|---|---|---|---|---|---|
| original | 100% | 100% | 99.96% | 100% | 95.8% | 100% | 100% | 100% | 100% |
| winner | 100% | 99.9% | 99.85% | 100% | 95.8% | 100% | 100% | 100% | 100% |

How each hole from the first regression was closed:

| Hole | Cause | Closed by |
|---|---|---|
| FSM `CTRL_INIT -> CTRL_IDLE` (key_mem, enc, dec) | Reachable only by an asynchronous reset during the 1-cycle INIT state | `aes_fsm_reset_test` lands reset 1 cycle after the CTRL write: covered, no exclusion |
| cover `c_cmd_while_busy` | No test wrote init/next while busy | `aes_busy_test` (5 scenarios x enc/dec x 128/256): found bug AES-1 |
| `cg_op` k128 x reuse>=2 | Stimulus bug: solver bias, 0 of 200 random ops were AES-128 | `solve do_init before keylen; solve keylen before key;` -> 86/200 AES-128 |
| `cg_busy` init during init | Scenario missing | added `INIT_DURING_INIT` (harmless) |
| Branch `default` arms | Unreachable encodings | waived with proof, table below |

Branch waivers (the remaining 4.2%):

| Branch | Reason | Evidence |
|---|---|---|
| `aes_core.v:331` default | state `2'h3` never reached | JasperGold `a_core_state_legal` proven (unbounded) |
| `aes_key_mem.v:424` default | states 4..7 never reached | `a_keymem_state_legal` proven |
| `aes_encipher_block.v:341`, `aes_decipher_block.v:386` default | `update_type` 5..7 never assigned | `a_update_type_legal` proven (enc, dec) |
| `aes_key_mem.v:302` default | `case (keylen)` on a 1-bit selector, both values have arms | structural |
| enc/dec `case (*_ctrl_reg)` default; `SBOX_UPDATE` inner case | 2-bit selector, all four values have arms | structural |

Formal results: `formal/summary_original.txt`, `formal/summary_winner.txt` (fixed RTL: 6/6 assertions
proven, 4/4 covers hit), `formal/summary_unfixed.txt` (vendor `aes_core.v`: the two AES-1 assertions fail).

## Bugs found

**AES-1 (RTL, fixed): commands written while the core is busy corrupt results.**
`aes_core` accepts init/next only in IDLE, but forwards `init` directly to `key_mem` and `next`
directly to enc_block/dec_block in every state. The shared S-box is arbitrated by the core FSM.

| Scenario | Effect (all 4 modes: enc/dec x 128/256) |
|---|---|
| next during next | ignored, correct |
| init during init | ignored, correct |
| init during next | key_mem re-expands using the encryptor's S-box outputs: the in-flight result **and every later operation** are wrong until the next proper init |
| next during init | enc/dec block starts with half-expanded keys; the follow-up next is ignored by the still-busy block, and the core reports **valid with the stale result** |

Found by `aes_busy_test` (scoreboard mismatches) and confirmed by JasperGold:
`a_init_only_when_idle` / `a_next_only_when_idle` fail with 2- and 3-cycle counterexamples.
Software that always waits for STATUS.ready never triggers it.

Fix (applied by `pnr_opt/make_rtl.py` to both designs): `aes_core` forwards init to key_mem only
in IDLE, and next to the enc/dec block only in IDLE and without init in the same cycle (the FSM
serves init first; before the fix that next also started a block on stale round keys).

| Check | Result |
|---|---|
| JasperGold, assertions checked at the key_mem / enc / dec ports | both proven (unbounded) on original and winner; cex on the vendor RTL |
| UVM regression incl. `aes_busy_test` | 16/16 pass on both designs |
| Coverage | unchanged: line 100%, cond 100% / 99.9%, FSM 100%, covergroups 100% |
| Conformal LEC, RTL vs Genus netlist (course flow, 1 ns) | PASS on both, 0 non-equivalent, 0 aborted |
| Synthesis area (ASAP7, 1 ns) | original 2200.08 -> 2202.47 (+0.11%); winner 2077.27 -> 2084.05 (+0.33%); winner still -5.4% |

The first P&R baselines and sweeps in `pnr_opt/` used the vendor `aes_core.v`.

**AES-2 (RTL, behavior): RESULT changes while STATUS.valid = 1.** `aes_core.result` is a combinational
mux on the live CONFIG.encdec bit and `result_valid` is not cleared when CONFIG changes. Caught by
`a_result_stable` on the first run; the assertion now encodes the real rule and
`c_result_changes_while_valid` counts occurrences.

**TB-1 (testbench, fixed): random stimulus never produced AES-128.** See the coverage table above.

## Gate-level simulation (routed netlist + SDF)

`gls` runs a routed netlist with the ASAP7 cell models at 1 ns (the signoff period), with the
RTL-only SVA bind off. Modes: `zero` (no specify blocks or timing checks: functional equivalence
of the netlist) and `min`/`typ`/`max` (SDF back-annotation with timing checks on; FF 0.77 V 0 C /
TT 0.70 V 25 C / SS 0.63 V 100 C). A run fails on any scoreboard error or any timing-check
violation. Tests: FIPS, register, 3 random seeds x 60 ops, busy.

```bash
GLS_ROOT=<dir with one subdirectory per netlist> SIM=vcs ./run.sh gls original max
```

**Input drive skew: 0.3 ns after the clock edge (`GLS_SKEW`).** The SDC gives the inputs a
200 ps max input delay, but CTS (`update_io_latency`) sets the input ports' clock source latency
to minus the clock-tree insertion delay (126-224 ps, per corner and design). STA therefore times
the input window relative to the clock at the flops, i.e. roughly [0.22, 0.33] ns after the edge
at the `clk` pin. An earlier 0.1 ns skew lies before that window: it passed on the sweep netlists
below but gave 2,556 hold violations at TT on the winner's signoff netlist. At 0.3 ns all
netlists pass.

| Netlist (`pnr_opt/README.md`) | zero | min (FF) | typ (TT) | max (SS) |
|---|---|---|---|---|
| sweep best, original d0.70 (route step, skew 0.1 ns) | 6/6 | 6/6 | 6/6 | 6/6 |
| sweep best, winner d0.50 (route step, skew 0.1 ns) | 6/6 | 6/6 | 6/6 | 6/6 |
| signoff ECO, original (0 failing paths in Innovus and Tempus) | 6/6 | 6/6 | 6/6 | 6/6 |
| signoff ECO, winner hm10 (Tempus clean; Innovus 1 hold path at -0.29 ps) | 6/6 | 6/6 | 6/6 | 6/6 |

**All runs pass with 0 timing violations and 0 scoreboard errors** (the busy test also confirms
the AES-1 fix survives synthesis and P&R). The winner's remaining Innovus hold path is on the FF
corner, which passes in simulation with SDF.

Switching activity for power (`saif` mode, `DUMP_SAIF`): one random run of 200 ops (new key on 1/3
of ops, enc/dec, 128/256), toggles recorded in the DUT from reset release to the end of the test.
`zero` gives functional toggles only; `typ` (SDF) adds glitches. Both pass and annotate 100% of
nets in Innovus; results are in `pnr_opt/README.md`.

Testbench start-up for gate level (all under `GATE_LEVEL`; RTL runs unchanged, 16/16):

| First max-corner result | Cause | Fix |
|---|---|---|
| 105 (original) / 92 (winner) setup violations per test, all on the first clock edge (673-744 ps) while reset was asserted | flops start X at time 0; the SS corner needs ~650 ps to settle | clock starts after 5 ns |
| 1 violation (winner `init_reg_reg`), first edge | bus inputs X until the driver's first clocking-block drive | inputs driven to 0 from time 0, as a bus master holds them in reset |
| (preventive) | asynchronous reset released on the clock edge | reset released at the falling edge |

SDF annotation: 0 errors, ~22k warnings, all model/SDF mismatches in the ASAP7 cell library rather
than the design: recovery/removal checks whose conditions the cell models lack (~12k), negative
recovery/removal values VCS does not support (~10k), negative setup/hold limits that did not converge
and were clamped at zero (~3k), half-adder IOPATHs missing from the model (744), interconnect to top
ports (32). Reset recovery/removal is therefore not checked in simulation, and the SDC false-paths `reset_n`, so
STA does not check it either; the secworks top has no reset synchronizer, so an SoC integration
would need one (deassertion synchronized to `clk`).

## Xcelium status

Xcelium 21.09 `xmsim` crashes with `*F,INTERR` at time 0 on every cadpc and micro host since
the host kernel update to `4.18.0-553.189.1.el8_10` (SELinux enforcing), even for a one-line
`$display` module; `setarch -R` does not help. The environment compiles and elaborates cleanly
in Xcelium; simulation runs on VCS until the tool is fixed. Switching back is `SIM=xcelium`.
