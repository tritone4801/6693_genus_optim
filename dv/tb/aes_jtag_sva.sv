// Checks for the JTAG debug port, the debug-bus arbiter and the cross-trigger
// interface of aes_axi4l_jtag, bound into each block:
//   bind aes_jtag_dap aes_jtag_dap_sva u_dap_sva (.*);
//   bind aes_apb_arb  aes_apb_arb_sva  u_arb_sva (.*);
//   bind aes_cti      aes_cti_sva      u_cti_sva (.*);
// Simulation: every property is an assertion except the two liveness checks
// (JTAG_FORMAL only). JasperGold (JTAG_FORMAL): the external APB master rules
// (arbiter port m0) become assumptions; the JTAG master (port m1) is the real
// aes_jtag_dap, so its APB rules are proven, not assumed. tms/tdi are free.

`ifdef JTAG_FORMAL
  `define EXT_APB(name, prop) name: assume property (prop);
`else
  `define EXT_APB(name, prop) name: assert property (prop);
`endif

//======================================================================
// TAP + JTAG-to-APB handshake (two clocks)
//======================================================================
module aes_jtag_dap_sva (
  input logic        tck, trst_n, tms, tdo, tdo_en, aclk, arst_n,
  input logic        psel, penable, pwrite, pready, pslverr,
  input logic [7:0]  paddr,
  input logic [31:0] pwdata, prdata,
  // internals
  input logic [3:0]  state, ir, ir_sr,
  input logic        sel_dbg, sel_id, dr_out, busy, armed, dbg_req, ovr,
  input logic        req_tgl, req_wnr, ack_tgl, rsp_err,
  input logic [7:0]  req_addr,
  input logic [31:0] req_wdata, rsp_rdata,
  input logic [41:0] dbg_sr
);
  localparam [3:0] TLR = 4'hF, CAP_DR = 4'h6, SH_DR = 4'h2, UP_DR = 4'h5, CAP_IR = 4'hE, SH_IR = 4'hA;

  // ------------------------------------------------ TAP (TCK)
  // independent model of the 1149.1 state diagram (its own state names)
  typedef enum logic [3:0] {M_TLR, M_RTI, M_SDR, M_CDR, M_SHDR, M_E1DR, M_PDR, M_E2DR, M_UDR,
                            M_SIR, M_CIR, M_SHIR, M_E1IR, M_PIR, M_E2IR, M_UIR} tap_t;
  tap_t m;
  always_ff @(posedge tck or negedge trst_n)
    if (!trst_n) m <= M_TLR;
    else case (m)
      M_TLR:  m <= tms ? M_TLR : M_RTI;   M_RTI:  m <= tms ? M_SDR : M_RTI;
      M_SDR:  m <= tms ? M_SIR : M_CDR;   M_CDR:  m <= tms ? M_E1DR : M_SHDR;
      M_SHDR: m <= tms ? M_E1DR : M_SHDR; M_E1DR: m <= tms ? M_UDR : M_PDR;
      M_PDR:  m <= tms ? M_E2DR : M_PDR;  M_E2DR: m <= tms ? M_UDR : M_SHDR;
      M_UDR:  m <= tms ? M_SDR : M_RTI;   M_SIR:  m <= tms ? M_TLR : M_CIR;
      M_CIR:  m <= tms ? M_E1IR : M_SHIR; M_SHIR: m <= tms ? M_E1IR : M_SHIR;
      M_E1IR: m <= tms ? M_UIR : M_PIR;   M_PIR:  m <= tms ? M_E2IR : M_PIR;
      M_E2IR: m <= tms ? M_UIR : M_SHIR;  M_UIR:  m <= tms ? M_SDR : M_RTI;
    endcase
  localparam logic [3:0] ENC [16] = '{4'hF, 4'hC, 4'h7, 4'h6, 4'h2, 4'h1, 4'h3, 4'h0, 4'h5,
                                      4'h4, 4'hE, 4'hA, 4'h9, 4'hB, 4'h8, 4'hD};
  a_tap_model: assert property (@(posedge tck) disable iff (!trst_n) state == ENC[m]);
  a_tlr_5tms: assert property (@(posedge tck) disable iff (!trst_n)
                               tms ##1 tms ##1 tms ##1 tms ##1 tms |=> state == TLR);
  a_tlr_idcode: assert property (@(posedge tck) disable iff (!trst_n) state == TLR |=> ir == 4'b0001);
  a_cap_ir:   assert property (@(posedge tck) disable iff (!trst_n) state == CAP_IR |=> ir_sr == 4'b0101);
  // TDO / TDO enable were set on the falling edge from the state of this TCK cycle
  a_tdo_en:   assert property (@(posedge tck) disable iff (!trst_n) tdo_en == (state == SH_IR || state == SH_DR));
  a_tdo:      assert property (@(posedge tck) disable iff (!trst_n)
                               tdo == (state == SH_IR ? ir_sr[0] : state == SH_DR ? dr_out : 1'b0));
  // a request is held while busy (the bus side reads it during that time)
  a_req_hold: assert property (@(posedge tck) disable iff (!trst_n)
                               busy |=> $stable({req_wnr, req_addr, req_wdata}));
  a_cap_busy: assert property (@(posedge tck) disable iff (!trst_n)
                               state == CAP_DR && sel_dbg && busy |=> dbg_sr[2] && dbg_sr[41:10] == 0 && !dbg_sr[3]);
  a_cap_poll: assert property (@(posedge tck) disable iff (!trst_n) state == CAP_DR && sel_dbg |=> !dbg_req);
  // a poll (op 00/11) starts nothing and changes nothing
  a_poll_inert: assert property (@(posedge tck) disable iff (!trst_n)
                                 state == UP_DR && sel_dbg && !dbg_req |=> $stable({req_tgl, ovr}));

  // ------------------------------------------------ APB master (aclk)
  a_m_setup:  assert property (@(posedge aclk) disable iff (!arst_n)
                               psel && !penable |=> psel && penable && $stable({pwrite, paddr, pwdata}));
  a_m_wait:   assert property (@(posedge aclk) disable iff (!arst_n)
                               psel && penable && !pready |=> psel && penable && $stable({pwrite, paddr, pwdata}));
  a_m_end:    assert property (@(posedge aclk) disable iff (!arst_n) psel && penable && pready |=> !psel);
  a_m_en:     assert property (@(posedge aclk) disable iff (!arst_n) penable |-> psel);

  // ------------------------------------------------ crossing
  // the transfer carries the request the TCK side issued
  a_xfer_fields: assert property (@(posedge aclk) disable iff (!arst_n || !trst_n)
                                  psel |-> pwrite == req_wnr && paddr == req_addr && pwdata == req_wdata);
  // the response registers change only while the TCK side is busy (it ignores them then)
  a_rsp_safe: assert property (@(posedge aclk) disable iff (!arst_n || !trst_n)
                               psel && penable && pready |-> busy);
`ifdef JTAG_FORMAL
  // exactly one transfer per accepted request (counts from a common reset)
  logic [1:0] n_acc, n_xfer;
  always_ff @(posedge tck or negedge trst_n)
    if (!trst_n) n_acc <= 2'd0;
    else if (state == UP_DR && sel_dbg && dbg_req && !busy) n_acc <= n_acc + 2'd1;
  always_ff @(posedge aclk or negedge arst_n)
    if (!arst_n) n_xfer <= 2'd0;
    else if (psel && penable && pready) n_xfer <= n_xfer + 2'd1;
  a_one_xfer_a: assert property (@(posedge aclk) disable iff (!arst_n || !trst_n)
                                 n_acc - n_xfer inside {2'd0, 2'd1});
  a_done_when_idle: assert property (@(posedge tck) disable iff (!arst_n || !trst_n)
                                     !busy |-> n_acc == n_xfer);
  a_busy_clears: assert property (@(posedge tck) disable iff (!arst_n || !trst_n) busy |-> s_eventually !busy);
`endif

  // ------------------------------------------------ covers
  c_read:    cover property (@(posedge aclk) psel && penable && pready && !pwrite);
  c_write:   cover property (@(posedge aclk) psel && penable && pready && pwrite);
  c_overrun: cover property (@(posedge tck) state == UP_DR && sel_dbg && dbg_req && busy);
  c_poll_busy: cover property (@(posedge tck) state == UP_DR && sel_dbg && !dbg_req && busy);
  c_idcode_shift: cover property (@(posedge tck) state == SH_DR && sel_id);
endmodule

//======================================================================
// Debug-bus arbiter
//======================================================================
module aes_apb_arb_sva (
  input logic        clk, rst_n,
  input logic        m0_psel, m0_penable, m0_pwrite, m0_pready, m0_pslverr,
  input logic [7:0]  m0_paddr,
  input logic [31:0] m0_pwdata,
  input logic        m1_psel, m1_penable, m1_pwrite, m1_pready, m1_pslverr,
  input logic [7:0]  m1_paddr,
  input logic [31:0] m1_pwdata,
  input logic        s_psel, s_penable, s_pwrite, s_pready, s_pslverr,
  input logic [7:0]  s_paddr,
  input logic [31:0] s_pwdata,
  input logic [1:0]  gnt
);
  default clocking @(posedge clk); endclocking
  default disable iff (!rst_n);

  // external master (m0): testbench driver, or an assumption in formal
  `EXT_APB(m0_setup, m0_psel && !m0_penable |=> m0_psel && m0_penable && $stable({m0_pwrite, m0_paddr, m0_pwdata}))
  `EXT_APB(m0_wait,  m0_psel && m0_penable && !m0_pready |=> m0_psel && m0_penable && $stable({m0_pwrite, m0_paddr, m0_pwdata}))
  `EXT_APB(m0_en,    m0_penable |-> m0_psel)
  // JTAG master (m1) rules are proven in aes_jtag_dap_sva

  // slave side: setup then access, fields stable, held while not ready
  a_s_setup: assert property (s_psel && !s_penable |=> s_psel && s_penable && $stable({s_pwrite, s_paddr, s_pwdata}));
  a_s_wait:  assert property (s_psel && s_penable && !s_pready |=> s_psel && s_penable && $stable({s_pwrite, s_paddr, s_pwdata}));
  a_s_en:    assert property (s_penable |-> s_psel);
  // an access phase follows the setup phase (or a waited access) of the same transfer
  a_s_access: assert property (s_psel && s_penable |-> $past(s_psel && (!s_penable || !s_pready)));
  // routing
  a_one_ready: assert property (!(m0_pready && m1_pready));
  a_m0_done: assert property (m0_psel && m0_penable && m0_pready |-> s_psel && s_penable && s_pready && gnt == 2'd1);
  a_m1_done: assert property (m1_psel && m1_penable && m1_pready |-> s_psel && s_penable && s_pready && gnt == 2'd2);
  a_s_done:  assert property (s_psel && s_penable && s_pready |->
                              (gnt == 2'd1 && m0_psel && m0_penable && m0_pready) ||
                              (gnt == 2'd2 && m1_psel && m1_penable && m1_pready));
  a_s_fields: assert property (s_psel |-> gnt == 2'd1 ? {s_pwrite, s_paddr, s_pwdata} == {m0_pwrite, m0_paddr, m0_pwdata}
                                                      : {s_pwrite, s_paddr, s_pwdata} == {m1_pwrite, m1_paddr, m1_pwdata});
  a_err_routed: assert property (!(m0_pslverr && gnt != 2'd1) && !(m1_pslverr && gnt != 2'd2));
`ifdef JTAG_FORMAL
  // no starvation (the slaves behind the arbiter are always ready)
  a_m0_served: assert property (m0_psel |-> s_eventually m0_pready);
  a_m1_served: assert property (m1_psel |-> s_eventually m1_pready);
`endif
  // round robin, as bounded safety: a master left waiting when the other finishes is next
  a_rr_m1: assert property (s_psel && s_penable && s_pready && gnt == 2'd1 && m1_psel |=> gnt == 2'd2);
  a_rr_m0: assert property (s_psel && s_penable && s_pready && gnt == 2'd2 && m0_psel |=> gnt == 2'd1);
  c_contend: cover property (m0_psel && m1_psel);
  c_late_grant: cover property (m0_penable && !m0_pready ##1 m0_pready);
endmodule

//======================================================================
// Cross-trigger interface
//======================================================================
module aes_cti_sva (
  input logic        clk, rst_n, glben,
  input logic [15:0] inen, outen,
  input logic [3:0]  trig_out, in_lvl, in_prev, in_evt, in_status, app, ack, out_set, ch,
  input logic        trig_in_async,
  input logic [1:0]  async_sync,
  input logic        psel, penable, pslverr
);
  default clocking @(posedge clk); endclocking
  default disable iff (!rst_n);

  genvar o, i, c;
  generate for (o = 0; o < 4; o++) begin : g_out
    a_set:    assert property ($rose(trig_out[o]) |-> $past(out_set[o]));
    a_sticky: assert property (trig_out[o] && !ack[o] |=> trig_out[o]);
    a_ack:    assert property (ack[o] && !out_set[o] |=> !trig_out[o]);
    a_win:    assert property (out_set[o] |=> trig_out[o]);
    c_out:    cover property ($rose(trig_out[o]));
    for (c = 0; c < 4; c++) begin : g_ch
      a_route: assert property (glben && ch[c] && outen[4*o + c] |=> trig_out[o]);
      for (i = 0; i < 4; i++) begin : g_in
        // end to end: an input edge routed through a channel sets the output on the next edge
        a_e2e: assert property (glben && in_evt[i] && inen[4*i + c] && outen[4*o + c] |=> trig_out[o]);
      end
    end
  end endgenerate
  a_glben:  assert property (!glben |-> out_set == 4'h0);
  a_evt:    assert property (in_evt == (in_lvl & ~in_prev));
  a_status: assert property (in_evt != 0 |=> (in_status & $past(in_evt)) == $past(in_evt));
  a_sync:   assert property (##2 1 |-> in_lvl[3] == $past(trig_in_async, 2));
  a_err:    assert property (pslverr |-> psel && penable);
  c_async:  cover property (in_evt[3]);
endmodule

`undef EXT_APB
