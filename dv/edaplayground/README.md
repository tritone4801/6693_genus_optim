# AES UVM testbench on EDA Playground (Cadence Xcelium)

The UVM environment in `dv/` normally runs on VCS (`SIM=vcs ./run.sh ...`). These three files
run the same base testbench on Cadence Xcelium through EDA Playground, which needs only a
free registered account (username and password; Google login does not unlock the commercial
simulators).

| File | Contents | Paste into |
|---|---|---|
| `testbench.sv` | interfaces, `aes_tb_pkg`, SVA, `tb_top` from `dv/tb` | the `testbench.sv` tab |
| `design.sv` | AES core RTL of `pnr_opt/rtl/original` | the `design.sv` tab |
| `aes_ref.c` | C reference model (DPI-C), header inlined | a new file named `aes_ref.c` (the "+" next to the testbench tab) |

Rebuild them after any change to the sources (`./make_bundle.sh`, or `./make_bundle.sh winner`
for the winner S-box tree). EDA Playground limits each file to 100,000 characters, so the RTL
and the testbench must stay in separate tabs.

## Settings

- Languages & Libraries: SystemVerilog/Verilog, UVM / OVM = **UVM 1.2**
- Tools & Simulators: **Cadence Xcelium 25.03**
- Compile Options: `-timescale 1ns/1ps -sysv -coverage U aes_ref.c`
  (`aes_ref.c` compiles the C model; without `-coverage U` Xcelium leaves the covergroups
  disabled and the scoreboard reports 0% coverage)
- Run Options, one test per run:

| Test | Run Options |
|---|---|
| FIPS-197 / SP800-38A vectors | `-access +rw +UVM_TESTNAME=aes_fips_test -svseed 1` |
| Random operations | `-access +rw +UVM_TESTNAME=aes_rand_test -svseed 1 +N_OPS=60` |
| Commands written while busy | `-access +rw +UVM_TESTNAME=aes_busy_test -svseed 1` |

A pass ends with `*** UVM TEST PASSED ***` and `UVM_ERROR : 0`, `UVM_FATAL : 0`.

## Results (Xcelium 25.03, original design)

Identical to the VCS runs of the same tests and seeds:

| Test | Ops checked | Scoreboard errors | Notes |
|---|---:|---:|---|
| `aes_fips_test` seed 1 | 8 | 0 | |
| `aes_rand_test` seed 1, 60 ops | 60 | 0 | op coverage 100% |
| `aes_busy_test` seed 1 | 28 | 0 | 16 commands while busy, op coverage 74.1% |

The only compile warnings are `NODNTW`: the RTL's `` `default_nettype none `` carries into the
testbench file and Xcelium declares the interface ports as wires.

## Not covered here

- Only the base configuration; the AXI, low-power (UPF), debug-monitor, JTAG, DMA and pipeline
  testbenches still run through `run.sh` on VCS.
- No code coverage or merged regression: EDA Playground runs one test per run.
