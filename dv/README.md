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
| JTAG + cross-trigger | `tb/aes_jtag_pkg.sv`, `tb/aes_jtag_sva.sv`, `formal/jtag_formal.tcl`, `formal/jtag_mutants.sh` | JTAG probe on its own clock, debug-bus log, TAP/DBGACC/cross-trigger tests; SVA, two-clock proofs and mutants |
| DMA subsystem | `tb_dma/`, `tb/aes_dma_sva.sv`, `formal/dma_fv.sv`, `formal/dma_formal.tcl` | CPU AXI4-Lite BFM, AXI4 memory model, C-model scoreboard; protocol, crossbar and DMA checks; formal harnesses |
| Runner | `run.sh` | `compile`, `sim`, `regress` for Xcelium (default) or VCS (`SIM=vcs`); `gls` gate-level runs and `saif` activity capture (VCS); `AXI=1`, `LP=1`, `PIPE=1`, `DBG=1`, `JTAG=1`, `DMA=1` select the other DUTs |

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
| JasperGold, `aes_axi4l_dbg` with aes.v black-boxed | **37/37 assertions proven** (16 wrapper + 21 monitor, incl. the 2 cross-trigger freeze checks), covers including B+R in one cycle, two writes and two reads in flight, two entries pushed in one cycle, trace_clr with a pending beat |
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

## JTAG debug port and cross-trigger (`JTAG=1`)

`pnr_opt/rtl_ext/aes_axi4l_jtag.v` is the debug-monitor design plus three blocks. Register maps
and protocols are in each RTL header.

- **`aes_jtag_dap.v`: an IEEE 1149.1 TAP with a JTAG-to-APB access port, on its own clock (TCK).**
  - 16-state TAP and a 4-bit IR: IDCODE (selected in Test-Logic-Reset), BYPASS (and every
    unused code), and DBGACC.
  - DBGACC is a 42-bit DR: op (read, write, or poll), address and write data in; busy, PSLVERR,
    overrun and read data captured out.
  - Each read or write becomes one APB transfer in the aclk domain through a toggle handshake
    with 2-flop synchronizers both ways. The request and response buses are read only after their
    synchronized toggle.
- **`aes_apb_arb.v`: round-robin arbiter.** It puts the external APB port and the JTAG port on one
  debug bus. A master that waited still gets a setup phase on the slave side.
- **`aes_cti.v`: cross-trigger interface.** 4 inputs, 4 channels, 4 sticky outputs, programmed
  over the debug bus at 0x80-0xFF.
  - Inputs: monitor trigger match, trace full, SLVERR, and an asynchronous external input.
  - Outputs: freeze the trace, freeze the counters, an external trigger out, and `dbg_irq`.

Two design fixes came out of verification:

- **Polls must not start accesses.** With the first DR layout every scan was a request, so a poll
  issued a new read of address 0. A probe that scans faster than the bus round trip (here, no
  Run-Test/Idle cycles) then saw its own previous poll busy forever. The simulation livelocked;
  the formal liveness proof did not catch it, because busy did clear between polls. The op field
  now has a poll code that starts nothing (`a_poll_inert`).
- **The captured value is a poll.** Capture-DR followed by Update-DR with no shift is a legal TAP
  walk, and it updates with whatever was captured. The status bits used to sit where the op field
  is, so `busy = 1` read back as op = read. Status moved up and the captured op is always 00
  (`a_cap_poll`).

Verification:

- **Testbench (`tb/aes_jtag_pkg.sv`).** A JTAG probe on a 33 ns TCK, asynchronous to the 10 ns
  aclk: it drives TMS/TDI on the falling edge and samples TDO on the rising edge.
  - A log of every transfer the JTAG port wins on the debug bus. Each DBGACC result must match
    exactly one logged transfer with the same request.
  - The debug-monitor reference model watches the monitor's own APB port behind the arbiter, so it
    checks JTAG and APB accesses alike, and follows the freeze inputs.
- **Tests.**
  - `aes_jtag_tap_test`: IDCODE after reset, IR capture pattern, BYPASS on all 14 non-IDCODE/DBGACC
    codes, 20 random TMS walks each ended by five TMS = 1, TRST, unshifted scans, then DBGACC
    reads/writes of both blocks and PSLVERR.
  - `aes_jtag_dbg_test`: JTAG and the external APB master on the bus at once, during random AES
    traffic with the trace running. Two seeds use no Run-Test/Idle cycles, so most polls find the
    port busy.
  - `aes_jtag_gls_test`: both debug masters during AES traffic, checked from the top-level ports
    only (written for the flat gate-level netlist): APB writes and reads back the monitor's TRIG,
    JTAG writes and reads back the cross-trigger's INEN/OUTEN, reads both ID registers and the
    cycle counter (which must increase), then PSLVERR on unmapped words and a final TRIG read by
    both masters.
  - `aes_cti_test`: the four routing scenarios (trigger match to trace freeze and trigger out;
    asynchronous input to `dbg_irq`; SLVERR to counter freeze; software pulse), INTACK, and
    glben = 0.
- **SVA (`tb/aes_jtag_sva.sv`)** in simulation and in JasperGold with both clocks.
  - TAP: an independent model of the 1149.1 state diagram; five TMS = 1 reach Test-Logic-Reset;
    IDCODE reselected; TDO and TDO enable from the falling edge.
  - Crossing: the APB transfer carries the TCK-side request; exactly one transfer per accepted
    request; response registers change only while the TCK side is busy; busy always clears.
  - Arbiter: slave-side APB rules (setup before access, fields stable), routing, round robin as a
    bounded safety property, no starvation.
  - Cross-trigger: routing, end-to-end latency, stickiness, INTACK vs a new event, glben.

| Check | Result |
|---|---|
| UVM regression, `JTAG=1` (all `DBG=1` tests on the new top + 2 TAP + 4 JTAG/APB + 3 cross-trigger seeds + 2 ports-only JTAG/APB) | **41/41 pass** |
| `DBG=1` regression after the monitor changes (freeze inputs tied off) | **30/30 pass** |
| Coverage (simulation) | DAP line 96.4%, branch 96.8%, FSM 67.5% (TAP arcs: the formal model covers all 16 states); arbiter and cross-trigger line and branch 100% |
| JasperGold, `aes_axi4l_jtag` (aes.v black-boxed), aclk = TCK | **all 175 assertions proven** (TAP, crossing, arbiter, cross-trigger, monitor, AXI wrapper), 193 covers, 16 min |
| Same, TCK 3x slower / 3x faster than aclk | **all 172 safety assertions proven** (2-3 min each); the three liveness checks (busy clears, both masters served) undetermined after 40 min |
| Bug injection (`formal/jtag_mutants.sh`, 12 mutants) | **12/12 caught** |

| Mutant | Caught by |
|---|---|
| Exit2-DR with TMS = 0 goes to Pause-DR | `a_tap_model` |
| Test-Logic-Reset does not reselect IDCODE | `a_tlr_idcode` |
| request accepted while one is in flight | `a_req_hold`, `a_xfer_fields`, `a_one_xfer_a`, `a_rsp_safe`, `a_done_when_idle` |
| acknowledge in the setup phase, before the slave answers | `a_xfer_fields`, `a_one_xfer_a`, `a_rsp_safe`, `a_done_when_idle` |
| capture reads the response while it may change | `a_cap_busy` |
| status bits in the op field of the capture | `a_cap_busy`, `a_cap_poll` |
| a poll starts a bus access | `a_cap_poll` |
| arbiter: access phase without a setup phase | `a_s_access`, `a_s_done`, `m_apb_end` |
| arbiter: fixed priority | `a_rr_m1` |
| cross-trigger: INTACK wins over a new event | `a_win`, `a_route`, `a_e2e` |
| cross-trigger: glben ignored | `a_glben` |
| monitor: trace freeze ignored for reads | `a_freeze_trace` |

Formal does not model metastability: with a one-flop synchronizer the proofs still pass. Synchronizer
depth and the crossing constraints are checked structurally and in STA (`pnr_opt/README.md`,
extension tops).

## DMA subsystem (`DMA=1`)

`pnr_opt/rtl_ext/aes_dma_sys.v`: a CPU AXI4-Lite port into a 2x2 AXI4-Lite crossbar. The crossbar's
slaves are the AES registers (0x000-0x3FF) and the DMA registers (0x400-0x41F); any other address
gets DECERR. Its second master is the DMA's register port. The DMA (`aes_dma.v`) reads 16-byte
blocks from memory with AXI4 4-beat INCR bursts, runs each through the core's registers, and
writes the results back with AXI4 bursts. A reader, the AES sequencer and a writer are decoupled by
two-block FIFOs. Register map and design notes are in the RTL headers.

Verification:

- **Testbench (`tb_dma/`).**
  - A CPU BFM (AW and W in random order, random BREADY/RREADY).
  - An AXI4 memory model with random AR/AW/W ready, gaps between R beats, B delay, and SLVERR
    injection. It checks the burst form: INCR, 4 x 32 bit, 16-byte aligned, no 4 KB crossing,
    WLAST.
  - A scoreboard that checks every destination block against the C model for the key, key length
    and direction the CPU set.
- **Tests.**
  - `dma_basic_test`: 8 transfers of 1-24 blocks with new keys and modes, ideal and slow memory;
    NBLK = 0; start and SRC written while busy (ignored); partial WSTRB (SLVERR); DECERR; IDs.
  - `dma_stress_test`: 24-48-block transfers on slow, bursty memory, with CPU reads of both slaves
    and DECERR reads/writes throughout.
  - `dma_err_test`: SLVERR on one read word and one write burst (STATUS.err, ERRINFO, irq, every
    other block correct), then a clean transfer clears ERRINFO.
- **SVA (`tb/aes_dma_sva.sv`).**
  - AXI4-Lite protocol on the CPU port and on all four crossbar ports.
  - Crossbar: routing by address, request/answer integrity per master through shadow copies,
    DECERR, one transaction per master and per slave, no starvation.
  - DMA: AXI4 burst rules, FIFO bounds, block-counter order, and data order. The k-th memory read
    beat is the k-th BLOCK write; the k-th RESULT read is the k-th memory write beat.
  - The AES wrapper's slave SVA, whose master is now the crossbar.

| Check | Result |
|---|---|
| UVM regression, `DMA=1` (4 basic + 3 stress + 2 error seeds) | **9/9 pass, 835 blocks checked against the C model**, 5,964 CPU accesses during transfers (2,060 DECERR) |
| Throughput, ideal memory | 125.5 cycles per block (core busy 52; see `pnr_opt/README.md`) |
| Coverage (simulation) | DMA line 96.3%, branch 90.5%; crossbar line 98.8%, branch 100% |
| JasperGold, crossbar with two free masters and two free slaves | **all 44 assertions proven, liveness included** (every accepted transaction is answered), 73 covers |
| JasperGold, DMA engine with free CSR master, AES-register slave and AXI4 memory (block counters 4 bits wide) | **43 assertions proven**: AXI4 burst rules, one burst in flight each way, WLAST, FIFO bounds and word accounting, block-counter order, idle after done. The data-order checks are **bounded only**: no counterexample up to 80 cycles (about 2-3 blocks); their helper invariants up to 80-315 cycles. Data integrity over whole transfers is covered in simulation (835 blocks) |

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

JTAG top netlist (`JTAG=1`, two clocks; P&R and signoff in `pnr_opt/README.md`), 6 tests per
corner: TAP, `aes_jtag_gls_test` x 2 (one with no Run-Test/Idle cycles), cross-trigger, FIPS,
random 60 ops:

| Netlist | zero | min (FF) | typ (TT) | max (SS) |
|---|---|---|---|---|
| synthesis netlist (Genus, standalone two-clock flow) | 6/6 | — | — | — |
| route step, useful skew on, d0.55 (before signoff; route-step SDF) | — | — | — | 6/6 |
| **signoff ECO pass 2, useful skew off, d0.55 (closed in Innovus and Tempus)** | **6/6** | **6/6** | **6/6** | **6/6** |

All runs pass with 0 timing violations and 0 scoreboard errors. What differs for this top:

- **Ports only.** The flat netlist has no debug-bus probe or monitor hierarchy, so under
  `GATE_LEVEL` the debug-monitor reference model, the debug-bus log and the SVA binds are not
  built. The AES scoreboard checks the AXI side; the JTAG and APB side is checked by values read
  back (`aes_jtag_gls_test`), and `cti_trig_out` / `dbg_irq` are ports.
- **First synchronizer stages.** Their inputs change asynchronously to their clock by design,
  so a setup/hold violation there is expected, and the cell model would turn it into X. The
  runner removes the SDF timing checks of the three data synchronizers' first stages
  (`GLS_ASYNC_FF`, default `u_dap_req_sync_reg[0] u_dap_ack_sync_reg[0]
  u_cti_async_sync_reg[0]`) and stops if any is missing from the SDF. Every other flop,
  including both second stages, keeps its checks.
- **Clocks and drive.** TCK runs at 20 ns, the SDC period (`GLS_TCK_NS`); the APB and AXI-Stream
  drivers use the same drive skew as the AXI bus (`AES_DRV_SKEW`); TRST is released on a falling
  TCK edge, half a period from the rising one (also in RTL runs).
- **SDF annotation:** 0 errors, ~28k warnings, the same ASAP7 model/SDF mismatch categories as
  below.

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
