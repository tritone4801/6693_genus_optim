# Questa CDC: aes_axi4l_jtag (aclk + tck)

`run_cdc_jtag.sh [design]` runs Siemens Questa CDC 2022.3 (`qverify`) on the
RTL of `pnr_opt/rtl_ext/aes_axi4l_jtag.v` with the core from
`pnr_opt/rtl/<design>` (default `original`). Clock and port domains follow
`pnr_opt/mclk/aes_axi4l_jtag.sdc`: `aclk` and `tck` unrelated, AXI/APB/trace
ports on `aclk`, `tms`/`tdi`/`tdo` on `tck`, `cti_trig_in` asynchronous.

Result (original core, 2026-12-02):

| Violations | Cautions | Evaluations |
|---|---|---|
| **0** | 36: partial DMUX, the DAP request (`req_addr`, `req_wdata`, `req_wnr`; TCK -> ACLK) and response (`rsp_rdata[31:0]`, `rsp_err`; ACLK -> TCK) buses | 3: 2-flop synchronizers on `req_tgl`, `ack_tgl` and `cti_trig_in` |

The 36 cautions are the data half of the DAP's toggle handshake
(`aes_jtag_dap.v` header): `req_*` load only on Update-DR while not busy and
`rsp_*` change only in the cycle `ack_tgl` flips, so each bus is stable while
the other domain samples it behind its synchronized toggle. Reviewed, by
design; not waived in the tool.

# Questa RDC: aes_axi4l_jtag

`run_rdc_jtag.sh [design]` runs Questa RDC (`resetcheck`) with the same clock
and port setup. Resets: `aresetn` (AXI wrapper, 701 flops), `trst_n` (JTAG,
134 flops), and the AES core reset, which Questa derives as
`u_axi.rst_sync[1] & core_rst_n` (940 flops).

| Run | Violations | Cautions | Evaluations |
|---|---|---|---|
| raw (`ORDER=""`) | 9 | 5 | 2 |
| with reset order (default) | **7** | 5 | 4 |

- **2 resolved by reset order:** `u_axi.w_data` (aresetn) into the core's
  `key_reg` and `block_reg`. The core reset asserts whenever `aresetn` does
  (the reset synchronizer asserts asynchronously), so the destination is in
  reset whenever the source is. Declared with
  `resetcheck order assert -from u_axi.u_aes.reset_n -to aresetn`; the other
  direction would wrongly hide the 7 below.
- **7 open, a usage constraint:** core registers `result_reg`, `ready_reg`,
  `valid_reg`, `init_reg`, `next_reg`, `encdec_reg`, `keylen_reg` are read
  into `u_axi.rdata_r`, which `core_rst_n` does not reset. If `core_rst_n`
  asserts on its own during an AXI read, `rdata_r` can capture a value that is
  changing asynchronously. `mclk/aes_axi4l_jtag.sdc` treats `core_rst_n` as
  static during operation; nothing in the RTL enforces it. Fix options: assert
  `core_rst_n` only with the bus idle (system rule), or hold `rdata_r` while
  the core reset is asserted (isolation). The RTL is unchanged here.
- **5 cautions + 2 evaluations:** the DAP handshake (data buses and the
  `req_tgl`/`ack_tgl` synchronizers) between `aresetn` and `trst_n`, the same
  crossings as in the CDC run.
