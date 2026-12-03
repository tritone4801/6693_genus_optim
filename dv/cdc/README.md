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
