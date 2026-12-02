// Checks for the AES DMA subsystem (aes_dma_sys): AXI4-Lite crossbar, DMA engine.
//   axil_chk        : AXI4-Lite protocol on one port. DUT_IS_MASTER says which side
//                     the design drives; the design's side is asserted, the other
//                     side is assumed under DMA_FORMAL (asserted in simulation),
//                     with liveness assumptions (the environment answers eventually).
//   aes_axil_xbar_sva: routing, data integrity, DECERR, one transaction per
//                     master and per slave, no starvation (bound into the crossbar)
//   aes_dma_sva     : AXI4 burst rules on the memory port, FIFO bounds, block
//                     counters, and data order: the k-th memory read beat is the
//                     k-th BLOCK write, the k-th RESULT read is the k-th memory
//                     write beat (k symbolic in formal) (bound into the DMA)
`ifdef DMA_FORMAL
  `define ENV(name, prop) name: assume property (prop);
`else
  `define ENV(name, prop) name: assert property (prop);
`endif

//======================================================================
module axil_chk #(parameter int AW = 12, parameter bit DUT_IS_MASTER = 0) (
  input logic clk, rst_n,
  input logic [AW-1:0] awaddr, input logic awvalid, awready,
  input logic [31:0] wdata, input logic [3:0] wstrb, input logic wvalid, wready,
  input logic [1:0] bresp, input logic bvalid, bready,
  input logic [AW-1:0] araddr, input logic arvalid, arready,
  input logic [31:0] rdata, input logic [1:0] rresp, input logic rvalid, rready
);
  default clocking @(posedge clk); endclocking
  default disable iff (!rst_n);
  // transactions in flight (writes: AW and W both accepted)
  logic [3:0] n_aw, n_w, n_b, n_ar, n_r;
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n) {n_aw, n_w, n_b, n_ar, n_r} <= '0;
    else begin
      n_aw <= n_aw + (awvalid && awready); n_w <= n_w + (wvalid && wready); n_b <= n_b + (bvalid && bready);
      n_ar <= n_ar + (arvalid && arready); n_r <= n_r + (rvalid && rready);
    end
  wire [3:0] wr_open = ((n_aw - n_b) < (n_w - n_b) ? (n_aw - n_b) : (n_w - n_b));
  wire [3:0] rd_open = n_ar - n_r;

  generate if (DUT_IS_MASTER) begin : g_m
    a_aw_hold: assert property (awvalid && !awready |=> awvalid && $stable(awaddr));
    a_w_hold:  assert property (wvalid && !wready |=> wvalid && $stable({wdata, wstrb}));
    a_ar_hold: assert property (arvalid && !arready |=> arvalid && $stable(araddr));
    `ENV(s_b_hold, bvalid && !bready |=> bvalid && $stable(bresp))
    `ENV(s_r_hold, rvalid && !rready |=> rvalid && $stable({rdata, rresp}))
    `ENV(s_b_open, bvalid |-> wr_open != 0)
    `ENV(s_r_open, rvalid |-> rd_open != 0)
`ifdef DMA_FORMAL
    s_aw_live: assume property (awvalid |-> s_eventually awready);
    s_w_live:  assume property (wvalid |-> s_eventually wready);
    s_ar_live: assume property (arvalid |-> s_eventually arready);
    s_b_live:  assume property (wr_open != 0 |-> s_eventually bvalid);
    s_r_live:  assume property (rd_open != 0 |-> s_eventually rvalid);
`endif
  end else begin : g_s
    `ENV(m_aw_hold, awvalid && !awready |=> awvalid && $stable(awaddr))
    `ENV(m_w_hold,  wvalid && !wready |=> wvalid && $stable({wdata, wstrb}))
    `ENV(m_ar_hold, arvalid && !arready |=> arvalid && $stable(araddr))
    a_b_hold: assert property (bvalid && !bready |=> bvalid && $stable(bresp));
    a_r_hold: assert property (rvalid && !rready |=> rvalid && $stable({rdata, rresp}));
    a_b_open: assert property (bvalid |-> wr_open != 0);
    a_r_open: assert property (rvalid |-> rd_open != 0);
`ifdef DMA_FORMAL
    m_b_live: assume property (bvalid |-> s_eventually bready);
    m_r_live: assume property (rvalid |-> s_eventually rready);
`endif
  end endgenerate
endmodule

//======================================================================
module aes_axil_xbar_sva (
  input logic        clk, rst_n,
  input logic [23:0] m_awaddr, m_araddr, s_awaddr, s_araddr,
  input logic [63:0] m_wdata, m_rdata, s_wdata, s_rdata,
  input logic [7:0]  m_wstrb, s_wstrb,
  input logic [3:0]  m_bresp, m_rresp, s_bresp, s_rresp,
  input logic [1:0]  m_awvalid, m_awready, m_wvalid, m_wready, m_bvalid, m_bready,
  input logic [1:0]  m_arvalid, m_arready, m_rvalid, m_rready,
  input logic [1:0]  s_awvalid, s_awready, s_wvalid, s_wready, s_bvalid, s_bready,
  input logic [1:0]  s_arvalid, s_arready, s_rvalid, s_rready,
  // internals: owner of each slave's write / read channels
  input logic        wown [0:1], rown [0:1]
);
  default clocking @(posedge clk); endclocking
  default disable iff (!rst_n);
  function automatic logic [1:0] dec(logic [11:0] a);
    return a[11:10] == 2'b00 ? 2'd0 : a[11:5] == 7'h20 ? 2'd1 : 2'd2;
  endfunction

  // shadow of each master's transaction: request at acceptance, slave answer
  logic [11:0] sa [2], sr [2]; logic [31:0] sw [2]; logic [3:0] ss [2];
  logic [1:0]  sb [2], srr [2]; logic [31:0] srd [2];
  logic [1:0]  aw_o, w_o, b_o, ar_o, r_o, fw_aw, fw_w, fw_ar;   // per master: accepted, open
  for (genvar i = 0; i < 2; i++) begin : g_mst
    always_ff @(posedge clk or negedge rst_n)
      if (!rst_n) begin aw_o[i] <= 0; w_o[i] <= 0; ar_o[i] <= 0; end
      else begin
        if (m_awvalid[i] && m_awready[i]) begin aw_o[i] <= 1; sa[i] <= m_awaddr[12*i +: 12]; end
        if (m_wvalid[i] && m_wready[i]) begin w_o[i] <= 1; sw[i] <= m_wdata[32*i +: 32]; ss[i] <= m_wstrb[4*i +: 4]; end
        if (m_bvalid[i] && m_bready[i]) begin aw_o[i] <= 0; w_o[i] <= 0; end
        if (m_arvalid[i] && m_arready[i]) begin ar_o[i] <= 1; sr[i] <= m_araddr[12*i +: 12]; end
        if (m_rvalid[i] && m_rready[i]) ar_o[i] <= 0;
      end
    // one write and one read per master
    a_one_w: assert property (aw_o[i] |-> !m_awready[i]);
    a_one_r: assert property (ar_o[i] |-> !m_arready[i]);
    a_b_has_req: assert property (m_bvalid[i] |-> aw_o[i] && w_o[i]);
    a_r_has_req: assert property (m_rvalid[i] |-> ar_o[i]);
    // DECERR for unmapped addresses, otherwise the slave's answer
    a_b_decerr: assert property (m_bvalid[i] && dec(sa[i]) == 2'd2 |-> m_bresp[2*i +: 2] == 2'b11);
    a_r_decerr: assert property (m_rvalid[i] && dec(sr[i]) == 2'd2 |-> m_rresp[2*i +: 2] == 2'b11 && m_rdata[32*i +: 32] == 0);
    a_b_answer: assert property (m_bvalid[i] && dec(sa[i]) != 2'd2 |-> m_bresp[2*i +: 2] == sb[i]);
    a_r_answer: assert property (m_rvalid[i] && dec(sr[i]) != 2'd2 |-> {m_rresp[2*i +: 2], m_rdata[32*i +: 32]} == {srr[i], srd[i]});
`ifdef DMA_FORMAL
    a_w_served: assert property (aw_o[i] && w_o[i] |-> s_eventually m_bvalid[i]);
    a_r_served: assert property (ar_o[i] |-> s_eventually m_rvalid[i]);
`endif
    c_decerr: cover property (m_bvalid[i] && m_bresp[2*i +: 2] == 2'b11);
  end

  // per slave: what is forwarded belongs to the owner, which addressed this slave
  logic [1:0] s_wopen, s_ropen;
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n) begin s_wopen <= 0; s_ropen <= 0; end
    else for (int j = 0; j < 2; j++) begin
      if (s_awvalid[j] && s_awready[j]) s_wopen[j] <= 1;
      if (s_bvalid[j] && s_bready[j]) begin s_wopen[j] <= 0; sb[wown[j]] <= s_bresp[2*j +: 2]; end
      if (s_arvalid[j] && s_arready[j]) s_ropen[j] <= 1;
      if (s_rvalid[j] && s_rready[j]) begin s_ropen[j] <= 0; srr[rown[j]] <= s_rresp[2*j +: 2]; srd[rown[j]] <= s_rdata[32*j +: 32]; end
    end
  for (genvar j = 0; j < 2; j++) begin : g_slv
    wire o_w = wown[j], o_r = rown[j];
    a_aw_fwd: assert property (s_awvalid[j] |-> aw_o[o_w] && w_o[o_w] && dec(sa[o_w]) == j && s_awaddr[12*j +: 12] == sa[o_w]);
    a_w_fwd:  assert property (s_wvalid[j]  |-> aw_o[o_w] && w_o[o_w] && dec(sa[o_w]) == j && s_wdata[32*j +: 32] == sw[o_w]
                                                 && s_wstrb[4*j +: 4] == ss[o_w]);
    a_ar_fwd: assert property (s_arvalid[j] |-> ar_o[o_r] && dec(sr[o_r]) == j && s_araddr[12*j +: 12] == sr[o_r]);
    a_one_sw: assert property (s_wopen[j] |-> !s_awvalid[j]);
    a_one_sr: assert property (s_ropen[j] |-> !s_arvalid[j]);
    c_both_slaves: cover property (s_awvalid[0] && s_awvalid[1]);
  end
  c_cross: cover property (s_awvalid[0] && s_arvalid[1] && wown[0] != rown[1]);
endmodule

//======================================================================
module aes_dma_sva #(parameter int NBLK_W = 16) (
  input logic        clk, rst_n,
  // memory port
  input logic [31:0] m_awaddr, m_araddr, m_wdata, m_rdata,
  input logic [7:0]  m_awlen, m_arlen,
  input logic [2:0]  m_awsize, m_arsize,
  input logic [1:0]  m_awburst, m_arburst, m_bresp, m_rresp,
  input logic        m_awvalid, m_awready, m_wvalid, m_wready, m_wlast, m_bvalid, m_bready,
  input logic        m_arvalid, m_arready, m_rvalid, m_rready, m_rlast,
  input logic [3:0]  m_wstrb,
  // AES register port
  input logic [11:0] a_awaddr, a_araddr,
  input logic [31:0] a_wdata, a_rdata,
  input logic        a_awvalid, a_awready, a_wvalid, a_wready, a_bvalid, a_bready,
  input logic        a_arvalid, a_arready, a_rvalid, a_rready,
  // internals
  input logic        busy, start,
  input logic [NBLK_W-1:0] nblk, done_blk, rd_blk, sq_blk, wr_blk,
  input logic [3:0]  in_cnt, out_cnt,
  input logic        q_pop, q_push, in_push, out_pop,
  input logic [2:0]  in_wp, in_rp, out_wp, out_rp, q_idx,
  input logic [1:0]  q, w_beat,
  input logic        rd_out, ar_v, w_act, aw_v, wr_out,
  input logic        a_aw_v, a_w_v, a_ar_v, a_wait_b, a_wait_r,
  input logic [31:0] inq [0:7], outq [0:7], a_wd
);
  default clocking @(posedge clk); endclocking
  default disable iff (!rst_n);

  // ------------------------------------------------ AXI4 master rules, memory port
  a_ar_hold: assert property (m_arvalid && !m_arready |=> m_arvalid && $stable({m_araddr, m_arlen, m_arsize, m_arburst}));
  a_aw_hold: assert property (m_awvalid && !m_awready |=> m_awvalid && $stable({m_awaddr, m_awlen, m_awsize, m_awburst}));
  a_w_hold:  assert property (m_wvalid && !m_wready |=> m_wvalid && $stable({m_wdata, m_wstrb, m_wlast}));
  a_ar_burst: assert property (m_arvalid |-> m_arlen == 3 && m_arsize == 2 && m_arburst == 2'b01 && m_araddr[3:0] == 0);
  a_aw_burst: assert property (m_awvalid |-> m_awlen == 3 && m_awsize == 2 && m_awburst == 2'b01 && m_awaddr[3:0] == 0);
  // W beats: exactly four per burst, WLAST on the fourth, never more W than AW allows
  logic [2:0] wbeats; logic [3:0] n_aw_open, n_ar_open; logic [2:0] rbeats;
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n) begin wbeats <= 0; n_aw_open <= 0; n_ar_open <= 0; rbeats <= 0; end
    else begin
      if (m_wvalid && m_wready) wbeats <= m_wlast ? 0 : wbeats + 1;
      n_aw_open <= n_aw_open + (m_awvalid && m_awready) - (m_bvalid && m_bready);
      n_ar_open <= n_ar_open + (m_arvalid && m_arready) - (m_rvalid && m_rready && m_rlast);
      if (m_rvalid && m_rready) rbeats <= m_rlast ? 0 : rbeats + 1;
    end
  a_wlast: assert property (m_wvalid |-> m_wlast == (wbeats == 3));
  a_one_wr: assert property (m_awvalid |-> n_aw_open == 0);
  a_one_rd: assert property (m_arvalid |-> n_ar_open == 0);
  // memory slave (environment): R beats only for an open burst, RLAST on the fourth; B after the last W
  `ENV(e_r_open, m_rvalid |-> n_ar_open != 0)
  `ENV(e_rlast, m_rvalid |-> m_rlast == (rbeats == 3))
  `ENV(e_r_hold, m_rvalid && !m_rready |=> m_rvalid && $stable({m_rdata, m_rresp, m_rlast}))
  `ENV(e_b_hold, m_bvalid && !m_bready |=> m_bvalid && $stable(m_bresp))
  `ENV(e_b_open, m_bvalid |-> n_aw_open != 0 && !m_wvalid && wbeats == 0)

  // ------------------------------------------------ FIFOs and counters
  a_in_bound:  assert property (in_cnt <= 8 && out_cnt <= 8);
  a_in_pop:    assert property (q_pop |-> in_cnt != 0);
  a_out_pop:   assert property (out_pop |-> out_cnt != 0);
  a_in_push:   assert property (in_push |-> in_cnt != 8 || q_pop);
  a_out_push:  assert property (q_push |-> out_cnt != 8 || out_pop);
  a_order:     assert property (busy |-> done_blk <= wr_blk && wr_blk <= sq_blk && sq_blk <= rd_blk && rd_blk <= nblk);
  a_done:      assert property ($fell(busy) && !start |-> done_blk == nblk);
  a_idle:      assert property (!busy && !$past(busy) |-> !m_arvalid && !m_awvalid && !m_wvalid && !a_awvalid && !a_arvalid);

  // ------------------------------------------------ helper invariants (FIFO accounting)
  h_in_ptr:   assert property (in_wp - in_rp == in_cnt[2:0]);
  h_out_ptr:  assert property (out_wp - out_rp == out_cnt[2:0]);
  h_rd_room:  assert property (rd_out |-> in_cnt + 4 - rbeats <= 8);
  h_rd_beats: assert property (!rd_out |-> rbeats == 0 && !ar_v);
  h_seq_room: assert property (q == 2'd3 |-> out_cnt + 4 - q_idx <= 8);
  h_seq_room2: assert property (q == 2'd1 || q == 2'd2 |-> out_cnt <= 4);
  h_w_words:  assert property (w_act |-> out_cnt >= 4 - w_beat && wbeats == w_beat);
  h_w_idle:   assert property (!w_act |-> wbeats == 0);
  h_wr_open:  assert property (!wr_out |-> !w_act && !aw_v && n_aw_open == 0);
  h_rd_open:  assert property (n_ar_open == (rd_out && !ar_v));

  // ------------------------------------------------ helper invariants (block accounting)
  // words through each FIFO, from the engine counters and their position in the block
  int unsigned pushed_in, popped_in, pushed_out, popped_out;
  always_comb begin
    pushed_in  = 4 * rd_blk - (rd_out ? 4 - rbeats : 0);
    popped_in  = 4 * sq_blk + (q == 2'd1 ? (q_idx >= 3 ? 4 : q_idx + 1) : q >= 2'd2 ? 4 : 0);
    pushed_out = 4 * sq_blk + (q == 2'd3 ? q_idx : 0);
    popped_out = 4 * wr_blk - (w_act ? 4 - w_beat : 0);
  end
  h_in_count:  assert property (in_cnt == pushed_in - popped_in);
  h_out_count: assert property (out_cnt == pushed_out - popped_out);
  h_wr_done:   assert property (wr_blk == done_blk + wr_out);
  h_sq_bound:  assert property (busy |-> sq_blk <= nblk && wr_blk <= nblk && rd_blk <= nblk);
  h_idle:      assert property (!busy |-> q == 2'd0 && !rd_out && !wr_out && !a_aw_v && !a_w_v && !a_ar_v
                                          && !a_wait_b && !a_wait_r && in_cnt == 0 && out_cnt == 0);

  // ------------------------------------------------ data order (symbolic k)
  logic [7:0] k;   // free and constant in formal (stopat + assumption), +DMA_K in simulation
`ifdef DMA_FORMAL
  m_k_stable: assume property ($stable(k));
`else
  initial if (!$value$plusargs("DMA_K=%d", k)) k = 8'd5;
`endif
  logic [7:0] n_rbeat, n_blkw, n_res, n_wbeat, n_pop;
  logic [31:0] d_r, d_res; logic got_r, got_res;
  logic [2:0] slot_r, slot_res;   // FIFO slots that word k entered
  wire blk_w = a_wvalid && a_wready && a_awaddr[11:4] == 8'h08;   // BLOCK0-3 (0x080-0x08C)
  wire res_r = a_rvalid && a_rready && a_araddr[11:4] == 8'h0C;   // RESULT0-3 (0x0C0-0x0CC)
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n) begin n_rbeat <= 0; n_blkw <= 0; n_res <= 0; n_wbeat <= 0; n_pop <= 0; got_r <= 0; got_res <= 0; end
    else if (start) begin n_rbeat <= 0; n_blkw <= 0; n_res <= 0; n_wbeat <= 0; n_pop <= 0; got_r <= 0; got_res <= 0; end
    else begin
      if (m_rvalid && m_rready) begin
        n_rbeat <= n_rbeat + 1;
        if (n_rbeat == k) begin d_r <= m_rdata; got_r <= 1; slot_r <= in_wp; end
      end
      if (q_pop) n_pop <= n_pop + 1;
      if (blk_w) n_blkw <= n_blkw + 1;
      if (res_r) begin
        n_res <= n_res + 1;
        if (n_res == k) begin d_res <= a_rdata; got_res <= 1; slot_res <= out_wp; end
      end
      if (m_wvalid && m_wready) n_wbeat <= n_wbeat + 1;
    end
  // word k sits in its slot, at distance k - (words taken) from the read pointer,
  // until taken; then the AES write register holds it until its BLOCK write
  h_n_in:     assert property (n_rbeat - n_pop == 8'(in_cnt));
  h_pop_blk:  assert property (n_blkw <= n_pop && n_pop - n_blkw <= 1);
  h_r_got:    assert property (n_rbeat > k |-> got_r);
  h_r_held:   assert property (got_r && n_pop <= k |-> inq[slot_r] == d_r && slot_r - in_rp == 3'(k - n_pop));
  h_wd:       assert property (n_pop == k + 8'd1 && n_blkw == k |-> a_wd == d_r);
  h_n_out:    assert property (n_res - n_wbeat == 8'(out_cnt));
  h_res_got:  assert property (n_res > k |-> got_res);
  h_res_held: assert property (got_res && n_wbeat <= k |-> outq[slot_res] == d_res && slot_res - out_rp == 3'(k - n_wbeat));
  a_blk_data: assert property (blk_w && n_blkw == k |-> got_r && a_wdata == d_r);
  a_wr_data:  assert property (m_wvalid && m_wready && n_wbeat == k |-> got_res && m_wdata == d_res);
  c_two_blocks: cover property (done_blk == 2);
  c_overlap:    cover property (m_arvalid && a_wvalid);
endmodule

`undef ENV
