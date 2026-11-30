# AES top-level UVM verification

UVM 1.2 environment for the secworks AES top (`aes.v`), run on both the original
RTL and the area-optimized winner (trial_0016) from `pnr_opt/rtl/`, plus three designs built
around it in `pnr_opt/rtl_ext/`: an AXI4-Lite wrapper, a low-power top with the core in a
switchable power domain (UPF), and a fully unrolled AES-128 pipeline.

## Structure

| Part | File | What it does |
|---|---|---|
| Reference model | `model/aes_ref.c` | AES-128/256 from FIPS-197 (S-box derived from GF(2^8) inverse + affine map); DPI-C entry `dpi_aes` |
| Model self-test | `model/test_aes_ref.c` | FIPS-197 C.1/C.3 and SP 800-38A F.1.1/F.1.5, both directions, plus DPI word order |
| Interface | `tb/aes_if.sv` | cs/we bus, clocking blocks for driver and monitor |
| UVM env | `tb/aes_tb_pkg.sv` | bus agent (driver, monitor), op sequence (key → init → block → next → result), scoreboard, coverage, tests |
| Assertions | `tb/aes_sva.sv` | bound into `aes`: bus X checks, unmapped reads = 0, start/finish protocol, bounded completion, result stability |
| Formal | `formal/aes_formal.sv`, `formal/aes_formal.tcl` | JasperGold: unreachable-encoding proofs, AES-1 command-gating proofs and covers |
| AXI4-Lite | `tb/axi4l_if.sv`, `tb/aes_axi4l_sva.sv`, `formal/axi_formal.tcl` | AXI driver/monitor in the same package; slave-side protocol checks (simulation and JasperGold) |
| Low power | `tb/aes_lp_if.sv`, `upf/aes_lp_top.upf`, `upf/aes_pmu_sva.sv`, `upf/pmu_formal.tcl`, `upf/clp_check.tcl` | power intent, sequencing assertions and proofs, Conformal Low Power check |
| Pipeline | `tb_pipe/` | streaming agent, latency/order scoreboard, port-level SVA for `aes128_pipe` |
| Register model | `tb/aes_ral_pkg.sv` | UVM RAL block, adapter, explicit predictor, RAL tests (all DUT modes) |
| Debug monitor | `tb/dbg_if.sv`, `tb/aes_dbg_pkg.sv`, `tb/aes_dbg_mon_sva.sv`, `formal/dbg_formal.tcl`, `formal/dbg_mutants.sh` | APB master, AXI-Stream sink, cycle-level reference model, tests; SVA, proofs and mutants for `aes_dbg_mon` |
| Runner | `run.sh` | `compile`, `sim`, `regress` for Xcelium (default) or VCS (`SIM=vcs`); `gls` gate-level runs and `saif` activity capture (VCS); `AXI=1`, `LP=1`, `PIPE=1`, `DBG=1` select the other DUTs |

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

## AXI4-Lite wrapper (`AXI=1`)

`pnr_opt/rtl_ext/aes_axi4l.v` puts the register interface behind an AXI4-Lite slave: one-entry
AW, W and AR buffers (AW and W in either order), one core access per cycle with alternating
priority when a read and a write wait together, SLVERR for writes without all four WSTRB bits
(aes.v has no byte enables), and no combinational path from an AXI input to an AXI output.
`aresetn` goes through a 2-flop reset synchronizer (asynchronous assert, release on the second
`aclk` edge), and READY stays low until it releases. Gate-level simulation of the first build,
which had no synchronizer, found recovery violations at reset release (`pnr_opt/README.md`).

The same UVM sequences, scoreboard and coverage run unchanged; only the agent differs. The AXI
driver randomizes AW/W order (AW first, W first, together) and READY timing (asserted early or
0-3 cycles after VALID), and the AXI monitor rebuilds each register access from the channels,
so the scoreboard checks the wrapper end to end. `aes_axi_strobe_test` interleaves partial-strobe
writes to every writable register with checked operations.

| Check | Result |
|---|---|
| UVM regression (native tests + strobe test) | **17/17 per design pass** (34 runs); 90 partial-strobe writes answered SLVERR with no effect |
| AXI covergroup (channel order, READY wait, response) | 100% |
| Wrapper code coverage (simulation) | line 100%, branch 100%, condition 86.9%, toggle 94.7% |
| JasperGold, core black-boxed (any `read_data`) | **16/16 assertions proven** (unbounded), 25/25 covers |
| Bug injection (5 wrapper mutants) | all 5 caught by JasperGold |

The JasperGold properties: VALID held and payload stable until READY; a response only for an
accepted request; responses in order with the right payload (shadow FIFOs of accepted AW/W/AR);
one inner access per OKAY write or read and none for SLVERR; every request answered within 3
cycles when its response channel is free. Master-side rules are assumptions in formal and
assertions in simulation (they check the driver). The mutants: wrong BRESP, read and write
issued together, RVALID dropped under backpressure, wrong address bits, B overwritten under
backpressure.

The UVM driver keeps one access in flight, so two covers are reached only in formal: a read and a
write competing in the same cycle, and back-to-back writes every 2 cycles. The condition-coverage
holes are the same arbitration terms.

Testbench bug found on the way: a reset during an AXI access left the driver waiting forever for
a response the wrapper had dropped, and an access started while reset was still asserted looked
accepted (READY is 1 in reset). The driver now aborts the access on reset and starts none while
reset is asserted. With the synchronizer, READY stays low for 2 cycles after reset. That
exposed a second driver bug: after a reset during the AW-to-W gap, the driver raised WVALID
for the aborted access and dropped it a cycle later without a handshake, which the
master-side SVA (`m_w_hold`) flagged. An aborted access no longer raises VALID, and a reset
clears the master's VALIDs at once.

## Register model (RAL)

`tb/aes_ral_pkg.sv` models the aes.v register map as a `uvm_reg_block` (word-addressed map)
and plugs it into the existing agent, so it works on the native port and through the AXI
wrapper:

- **Access policies from the RTL, not the documentation.** CONFIG (0x0a) is write-only: aes.v
  returns 0 at its address and shows its two bits in CTRL[3:2]. A `uvm_reg_cbs` on the CONFIG
  fields updates the CTRL mirror when CONFIG is predicted. CTRL init/next are write-only pulses,
  KEY and BLOCK are write-only, STATUS is volatile, NAME/VERSION are constants.
- **Explicit prediction.** `aes_reg_predictor` listens to the agent monitor, so accesses from any
  sequence keep the mirror current. It drops writes answered with SLVERR (the wrapper never issues
  them to aes.v) and resets the model on a bus reset. The stock predictor would have updated the
  mirror on a rejected write.
- **Adapter.** RAL byte enables become WSTRB and an AXI SLVERR comes back as `UVM_NOT_OK`.

Tests (added to `regress` in every mode):

| Test | What it checks |
|---|---|
| `aes_ral_test` | `uvm_reg_hw_reset_seq` on every readable register, then 8 AES operations written through the model (enc/dec x 128/256); RESULT is predicted from the C model and checked with `mirror(UVM_CHECK)`, and CTRL is mirrored to check the CONFIG side effect |
| `aes_ral_slverr_test` (AXI) | 8 RAL writes to CONFIG with random partial strobes: each returns `UVM_NOT_OK`, the predictor drops it, CTRL still mirrors the last accepted CONFIG; then a FIPS pass |

With the RAL tests the regressions are native 18 runs, AXI 20, DBG 30: **all pass on original and
winner**. The native regression also passes 18/18 on the synchronous-reset RTL used for scan
insertion (`pnr_opt/README.md`, Scan insertion and ATPG).

## Debug monitor (`DBG=1`)

`pnr_opt/rtl_ext/aes_dbg_mon.v` is a passive monitor on the AXI4-Lite slave, and
`aes_axi4l_dbg.v` wraps it with the unchanged `aes_axi4l`. It provides:

- **Counters:** 8 performance counters (cycles, write and read transfers, SLVERR, AW/W stall cycles,
  AR stall cycles, response backpressure, operations started).
- **Trace FIFO:** 16 entries of {timestamp, kind, response, address, data[15:0]}, with an
  address/kind trigger and an overflow counter.
- **APB3 debug access port:** register reads, and pops the trace (CTRL.stream_en = 0).
- **AXI-Stream trace output:** drains the trace (stream_en = 1).

The register map is in the RTL header.

The slave accepts the next AW/W (AR) while the previous response is still held, so up to two
writes and two reads are in flight. The monitor keeps them in two-entry queues. B and R can
complete in the same cycle, so the FIFO records two entries in one cycle (write first). A
pending stream beat follows the AXI-Stream rule (TVALID and TDATA held until TREADY):

- clearing stream_en does not withdraw the beat;
- an APB TRACE_HI read does not pop it;
- trace_clr clears the FIFO down to that one entry.

Verification:

- **Reference model (`aes_dbg_model`).** A cycle-level model written from the specification, using
  SV queues instead of pointers. It samples the AXI, APB and AXI-Stream ports through one clocking
  block and checks every APB read (data and PSLVERR) and every AXI-Stream cycle (TVALID, TDATA,
  TLAST). The AES scoreboard keeps checking results.
- **Tests.**
  - `aes_dbg_apb_test`: trace + counters, with the FIFO drained over APB at random times. It
    overflows when the drain is slow, and also issues counter and trace clears and unmapped reads.
  - `aes_dbg_stream_test`: random TREADY, and stream_en toggled and trace_clr issued while beats
    are pending.
  - `aes_dbg_trig_test`: write trigger on CTRL, then read trigger on STATUS.
- **SVA (`aes_dbg_mon_sva.sv`), in simulation and in JasperGold.** In formal the AXI slave in
  front of the monitor is the real wrapper (core black-boxed), so the in-flight bounds are proven,
  not assumed. The properties cover:
  - queue bounds, and B/R pairing with independent shadow queues;
  - FIFO level, push/pop and overflow accounting, and entry contents;
  - AXI-Stream hold rules;
  - APB response rules.

| Check | Result |
|---|---|
| UVM regression, `DBG=1` (native + strobe tests, RAL tests, 4 APB + 4 stream + 2 trigger seeds) | **30/30 pass** on original and winner |
| Reference-model checks per run | 820-910 APB reads in the APB tests (340-380 entries popped, 420-510 dropped on overflow); 910-990 stream beats in the stream tests, with 3-8 clears and 5-9 stream_en clears during a pending beat |
| Monitor code coverage (`u_dbg`, simulation) | line 91.8%, condition 91.8%, branch 91.7%, toggle 72.1% (upper counter/timestamp bits) |
| JasperGold, `aes_axi4l_dbg` with aes.v black-boxed | **35/35 assertions proven** (16 wrapper + 19 monitor), 50/50 covers including B+R in one cycle, two writes and two reads in flight, two entries pushed in one cycle, trace_clr with a pending beat |
| Bug injection (`formal/dbg_mutants.sh`, 7 mutants) | **7/7 caught** |

The mutants (each one a bug class the design has to avoid):

| Mutant | Caught by |
|---|---|
| one-entry pairing (B takes the newest write instead of the oldest), writes / reads | `a_b_paired`, `a_r_paired` |
| trace_clr in the cycle a stream beat leaves: write pointer behind the read pointer | `a_level`, `a_clr_level`, `a_axis_hold` |
| TVALID withdrawn when stream_en is cleared | `a_axis_hold` |
| APB pop of an entry pending on the stream | `a_axis_hold` |
| push without checking room | `a_level` |
| only one entry recorded when B and R complete together | `a_push_second` |

The first two were real bugs in the first draft of the monitor. They were found in review while
writing these properties, before any run. The mutants put each one back and show that the proofs
catch it.

Simulation limits: the UVM AXI driver keeps one access in flight, so B and R never complete in
the same cycle and the queues never hold two entries in simulation. Those paths are covered and
proven only in formal (they are most of the monitor's missing line coverage). One testbench bug
was found: the reference model applied a new CTRL.cnt_en in the same edge as the CTRL write (one
count early); the RTL was right.

## Low-power top with UPF (`LP=1`)

`pnr_opt/rtl_ext/aes_lp_top.v`: the AXI wrapper and a power sequencer (`aes_pmu`) are always on;
the AES core is in a switchable domain (`upf/aes_lp_top.upf`). Its only output, `read_data`, is
isolated (clamped to 0) while the core is off. There is no retention: after power-up the core
comes out of reset and software re-initializes the key. Sequence on a sideband request: isolate,
open the switch; on release, close the switch, hold the core in reset for 4 cycles, release reset,
remove isolation. The wrapper's new `core_rst_n` input resets the core alone, so the AXI side never
resets under an active master.

`aes_lp_test` powers the core down and up three times: a checked operation before each power-down;
while off, reads of every readable register must return 0 (never X) and writes are lost; after
power-up, a re-initialized FIPS pass must be correct. The scoreboard's read data is 4-state, so an
X on the bus is a mismatch.

| Check | Tool | Result |
|---|---|---|
| Power-aware simulation | VCS native low power (`-upf`) | **20/20 per design pass** (native tests, strobe test, 3 power cycles each); 30 isolated reads per power test all 0 |
| Sequencing (isolation before switch-off, reset while unpowered, 4-cycle settle, de-isolation last, bounded response) | JasperGold | **8/8 proven**, 2/2 covers |
| Power intent, static | Genus `read_power_intent` + Conformal Low Power | 0 errors in the intent; 2 library errors (below) |
| Bug injection | VCS LP + SVA | UPF without isolation: 30 X reads flagged by the scoreboard; no power-up reset: SVA fails, core hangs; isolation after switch-off: SVA fails |

Conformal Low Power found two real errors in the first version of the UPF: the ground net had no
supply state, so neither supply set was ever fully on in the power-state table. Both are fixed.
The remaining two errors are the library: ASAP7 has no isolation, retention or power-switch cells
(`1801_ISO_CELL_UNAVAIL`, `1801_LIB_MISSING_LP_CELL`, `upf/clp_report.txt`). The intent is
therefore verified in simulation and statically, not implemented in synthesis or P&R.

Sequencer code coverage: line 93.3%, FSM transitions 5/8; the three missed arcs are system resets
in the middle of a power sequence (ISO, OFF, UP back to ON).

Testbench bug found on the way: `aes_bus_item.rdata` was a 2-state `bit`, so an X read as 0 and the
no-isolation mutant first passed the scoreboard (only the AXI SVA caught it). It is `logic` now.

## Pipelined AES-128 (`PIPE=1`)

`pnr_opt/rtl_ext/aes128_pipe.v`: fully unrolled AES-128 encryptor, one block per cycle with a new
key per block, fixed 12-cycle latency, built from the design tree's S-box module (200 S-boxes).
Each stage is one S-box layer plus MixColumns/AddRoundKey or the key-schedule XOR chain; round key
r is computed one stage before round r uses it. Only the valid bits are reset, synchronously,
through a 2-flop synchronizer: `reset_n` takes effect on the second clock edge (`RST_SYNC=2`).
The first version cleared `v` asynchronously; its gate-level reset test failed at SS (below).

`tb_pipe/`: driver with random gaps (back to back, 1, 2-5, 6-20 idle cycles, random data while
idle), monitor of input and output transactions with cycle stamps, scoreboard that predicts every
ciphertext with the C model and checks order, exact latency and that every accepted block comes
out (a reset drops what is in flight). Port-level SVA (also bound at gate level): fixed latency,
empty after reset, no X on a valid output. The monitor and the SVA model the 2-cycle reset
delay; a mutant that resets `v` from the first synchronizer flop is caught by both the
scoreboard and the empty-after-reset assertion.

| Check | Result |
|---|---|
| UVM regression: FIPS-197 / SP 800-38A, 4 x 500 mixed-gap, 2 x 1000 back to back, same-key, 3 x resets in traffic | **11/11 per design pass** (22 runs) |
| DUT coverage | line 100%, branch 100%, assertions 100%, toggle 97.9% (original) / 99.1% (winner) |
| Input covergroup (gap x new/same key, block kind) | 100% in the mixed-gap runs |
| Verilator `-Wall` lint | clean |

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
| signoff ECO, original + clock gating d0.55 | 6/6 | 6/6 | 6/6 | 6/6 |
| signoff ECO, winner + clock gating d0.60 | 6/6 | 6/6 | 6/6 | 6/6 |
| signoff ECO, original in the AXI4-Lite wrapper (`AXI=1`) | 6/6 | 6/6 | 6/6 | 6/6 |

**All runs pass with 0 timing violations and 0 scoreboard errors** (the busy test also confirms
the AES-1 fix survives synthesis and P&R). The winner's remaining Innovus hold path is on the FF
corner, which passes in simulation with SDF.

Pipeline netlists (`PIPE=1`, 5 tests per corner: FIPS, 3 random including back-to-back, reset):

| Netlist | zero | min (FF) | typ (TT) | max (SS) |
|---|---|---|---|---|
| original S-box pipeline, d0.60, signoff ECO pass 2 (closed in Innovus and Tempus) | 5/5 | 5/5 | 5/5 | 5/5 |
| winner S-box pipeline, d0.55, signoff ECO pass 2 (1 FF hold path at -6.5 ps in STA) | 5/5 | 5/5 | 5/5 | 5/5 |

All runs pass with 0 timing violations and 0 scoreboard errors. With the first,
asynchronous-reset RTL, `pipe_reset_test` failed at SS on both netlists (original: 28
setup/hold violations in three cycles; winner: 5 in one cycle), all in the cycle where the
test asserted reset during traffic: a clearing `v[s-1]` moved the stage-s load enable inside
the setup/hold window. The synchronous reset removed them (`pnr_opt/README.md`). The winner's
remaining FF hold path is on a key-schedule bit; simulation at the FF corner does not flag
it, but STA covers all paths and simulation only the ones the tests exercise, so that
netlist is not counted as signed off. The SAIF for the pipelines is one random run of 1,000
blocks back to back.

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
ports (32). Many reset recovery/removal checks are therefore not annotated (the ones that are
caught the AXI reset-release problem above), and the SDC false-paths `reset_n`, so STA does not
check it either; the secworks top has no reset synchronizer, so an SoC integration would need
one (deassertion synchronized to `clk`), as the AXI wrapper and the pipeline now have.

## Xcelium status

Xcelium 21.09 `xmsim` crashes with `*F,INTERR` at time 0 on every cadpc and micro host since
the host kernel update to `4.18.0-553.189.1.el8_10` (SELinux enforcing), even for a one-line
`$display` module; `setarch -R` does not help. The environment compiles and elaborates cleanly
in Xcelium; simulation runs on VCS until the tool is fixed. Switching back is `SIM=xcelium`.
