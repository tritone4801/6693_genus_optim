// Checks for the debug monitor aes_dbg_mon, bound into it:
//   bind aes_dbg_mon aes_dbg_mon_sva u_dbg_sva (.*);
// Simulation: every property is an assertion (the APB rules check the TB driver).
// JasperGold (DBG_FORMAL): the APB master rules become assumptions; the AXI slave
// in front of the monitor is the real aes_axi4l RTL (aes.v black-boxed), so the
// in-flight bounds below are proven against the wrapper, not assumed.
//
// Properties: the in-flight write/read queues never over- or underflow and pair
// each response with the request it answers (independent shadow queues built
// from the AXI handshakes); trace FIFO level bound, push/pop accounting and
// overflow counting, entry contents (write first, both entries when B and R
// complete together); AXI-Stream TVALID/TDATA held until TREADY, also across
// stream_en clears, APB pops and trace_clr; APB response rules.
`ifdef DBG_FORMAL
  `define APB_MASTER(name, prop) name: assume property (prop);
`else
  `define APB_MASTER(name, prop) name: assert property (prop);
`endif

module aes_dbg_mon_sva #(parameter integer DEPTH = 16, parameter integer AW = 4) (
  input logic        clk, rst_n,
  input logic [9:0]  awaddr, input logic awvalid, awready,
  input logic [31:0] wdata,  input logic wvalid, wready,
  input logic        bvalid, bready,
  input logic [9:0]  araddr, input logic arvalid, arready,
  input logic        rvalid, rready,
  input logic        psel, penable, pwrite, pslverr, pready,
  input logic [7:0]  paddr,
  input logic [31:0] pwdata,
  input logic [63:0] m_axis_tdata,
  input logic        m_axis_tvalid, m_axis_tready, m_axis_tlast,
  // internals
  input logic [1:0]  wq_n, rq_n, n_cap, n_push,
  input logic [23:0] wq [0:1],
  input logic [7:0]  rq [0:1],
  input logic [AW:0] level,
  input logic        stream_en, trace_clr, pop, tv_hold, full, empty, c_wr,
  input logic [31:0] ovf,
  input logic [63:0] mem [0:DEPTH-1],
  input logic [63:0] e_wr, e_rd,
  input logic [AW:0] wptr,
  // cross-trigger hooks
  input logic        freeze_trace, freeze_cnt, cnt_clr,
  input logic [31:0] cnt [0:7]
);
  default clocking @(posedge clk); endclocking
  default disable iff (!rst_n);

  wire aw_hs = awvalid && awready, w_hs = wvalid && wready, b_hs = bvalid && bready;
  wire ar_hs = arvalid && arready, r_hs = rvalid && rready;

  // ------------------------------------------------ APB master (TB driver / assumption)
  `APB_MASTER(m_apb_setup,  psel && !penable |=> psel && penable)
  `APB_MASTER(m_apb_end,    psel && penable |=> !penable)
  `APB_MASTER(m_apb_stable, psel && !penable |=> $stable({pwrite, paddr, pwdata}))
  `APB_MASTER(m_apb_enable, penable |-> psel)

  // ------------------------------------------------ independent shadow queues of requests
  logic [7:0] s_aw [2]; logic [15:0] s_w [2]; logic [7:0] s_ar [2];
  logic [1:0] s_awn, s_wn, s_arn;
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n) begin s_awn <= 0; s_wn <= 0; s_arn <= 0; end
    else begin
      if (b_hs) begin s_aw[0] <= s_aw[1]; s_w[0] <= s_w[1]; end
      if (aw_hs) s_aw[s_awn - b_hs] <= awaddr[9:2];
      if (w_hs)  s_w[s_wn - b_hs]   <= wdata[15:0];
      s_awn <= s_awn + aw_hs - b_hs;
      s_wn  <= s_wn  + w_hs  - b_hs;
      if (r_hs) s_ar[0] <= s_ar[1];
      if (ar_hs) s_ar[s_arn - r_hs] <= araddr[9:2];
      s_arn <= s_arn + ar_hs - r_hs;
    end

  a_wq_bound:  assert property (wq_n <= 2 && rq_n <= 2);
  a_b_paired:  assert property (b_hs |-> wq_n > 0 && wq[0] == {s_aw[0], s_w[0]});
  a_r_paired:  assert property (r_hs |-> rq_n > 0 && rq[0] == s_ar[0]);
  a_wq_count:  assert property (wq_n == ((s_awn < s_wn) ? s_awn : s_wn));
  a_rq_count:  assert property (rq_n == s_arn);

  // ------------------------------------------------ trace FIFO
  a_level:     assert property (level <= DEPTH);
  a_flags:     assert property (full == (level == DEPTH) && empty == (level == 0));
  a_no_pop_empty: assert property (pop |-> !empty);
  a_push_room: assert property (!trace_clr |-> n_push <= n_cap && (n_push == n_cap || level + n_push == DEPTH));
  a_level_next: assert property (!trace_clr |=> level == $past(level) + $past(n_push) - $past(pop));
  a_ovf_count: assert property (!trace_clr && n_cap != n_push |=> ovf == $past(ovf) + $past(n_cap - n_push));
  // what is written: the write entry first, and both entries when B and R complete together
  wire [AW-1:0] wi = wptr[AW-1:0];
  a_push_first:  assert property (!trace_clr && n_push != 0 |=> mem[$past(wi)] == $past(c_wr ? e_wr : e_rd));
  a_push_second: assert property (!trace_clr && n_push == 2 |=> mem[$past(wi) + 1'b1] == $past(e_rd));
  a_clr_level: assert property (trace_clr |=> level == ($past(m_axis_tvalid && !m_axis_tready) ? 1 : 0) && ovf == 0);

  // ------------------------------------------------ cross-trigger freeze
  a_freeze_trace: assert property (freeze_trace |-> n_cap == 0);
  a_freeze_cnt:   assert property (freeze_cnt && !cnt_clr |=> cnt[0] == $past(cnt[0]) && cnt[1] == $past(cnt[1]));

  // ------------------------------------------------ AXI-Stream source rules
  a_axis_hold: assert property (m_axis_tvalid && !m_axis_tready |=> m_axis_tvalid && $stable(m_axis_tdata));
  a_axis_last: assert property (m_axis_tvalid |-> m_axis_tlast == (level == 1));
  a_axis_off:  assert property (!stream_en && !tv_hold |-> !m_axis_tvalid);

  // ------------------------------------------------ APB slave
  a_pready:    assert property (pready);
  a_pslverr:   assert property (pslverr |-> psel && penable);

  // ------------------------------------------------ covers
  c_full:         cover property (full);
  c_overflow:     cover property (n_cap != n_push);
  c_b_and_r:      cover property (b_hs && r_hs);
  c_two_pushed:   cover property (n_push == 2);
  c_two_in_flight: cover property (wq_n == 2 && rq_n == 2);
  c_clr_pending:  cover property (trace_clr && m_axis_tvalid && !m_axis_tready);
  c_stop_pending: cover property (m_axis_tvalid && !m_axis_tready && !stream_en);
  c_stream_drain: cover property (m_axis_tvalid && m_axis_tready && m_axis_tlast);
endmodule

`undef APB_MASTER
