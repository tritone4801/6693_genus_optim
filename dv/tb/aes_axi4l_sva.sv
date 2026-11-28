// AXI4-Lite slave checks for aes_axi4l, bound into the wrapper:
//   bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
// Used in simulation (all properties are assertions: the master-side rules check
// the UVM driver) and in JasperGold (AXI_FORMAL: master-side rules become
// assumptions, the aes.v core is a black box, so read_data is unconstrained).
//
// Slave rules: VALID held and payload stable until READY; a response only for an
// accepted request; responses in request order with the right payload (shadow FIFOs
// of accepted AW/W/AR); every request answered within a bound; one inner aes.v access
// per OKAY write and per read, none for a SLVERR write.
`ifdef AXI_FORMAL
  `define AXI_MASTER(name, prop) name: assume property (prop);
`else
  `define AXI_MASTER(name, prop) name: assert property (prop);
`endif

module aes_axi4l_sva (
  input logic        aclk, aresetn,
  input logic [9:0]  s_axi_awaddr,  input logic s_axi_awvalid, s_axi_awready,
  input logic [31:0] s_axi_wdata,   input logic [3:0] s_axi_wstrb,
  input logic        s_axi_wvalid,  s_axi_wready,
  input logic [1:0]  s_axi_bresp,   input logic s_axi_bvalid, s_axi_bready,
  input logic [9:0]  s_axi_araddr,  input logic s_axi_arvalid, s_axi_arready,
  input logic [31:0] s_axi_rdata,   input logic [1:0] s_axi_rresp,
  input logic        s_axi_rvalid,  s_axi_rready,
  // inner aes.v port
  input logic        cs, we,
  input logic [7:0]  address,
  input logic [31:0] write_data, read_data
);
  default clocking @(posedge aclk); endclocking
  default disable iff (!aresetn);

  wire aw_hs = s_axi_awvalid && s_axi_awready;
  wire w_hs  = s_axi_wvalid  && s_axi_wready;
  wire b_hs  = s_axi_bvalid  && s_axi_bready;
  wire ar_hs = s_axi_arvalid && s_axi_arready;
  wire r_hs  = s_axi_rvalid  && s_axi_rready;

  // ---------------------------------------------------------- master side
  `AXI_MASTER(m_aw_hold, s_axi_awvalid && !s_axi_awready |=> s_axi_awvalid && $stable(s_axi_awaddr))
  `AXI_MASTER(m_w_hold,  s_axi_wvalid && !s_axi_wready |=> s_axi_wvalid && $stable(s_axi_wdata) && $stable(s_axi_wstrb))
  `AXI_MASTER(m_ar_hold, s_axi_arvalid && !s_axi_arready |=> s_axi_arvalid && $stable(s_axi_araddr))

  // ---------------------------------------------------------- shadow FIFOs (depth 2:
  // one request in the buffer, one waiting in the response register)
  logic [7:0]  aw_q [2]; logic [1:0] aw_n;
  logic [31:0] w_q  [2]; logic       wf_q [2]; logic [1:0] w_n;
  logic [7:0]  ar_q [2]; logic [1:0] ar_n;
  logic [31:0] rd_q;     // read data the inner port returned for the read now in R
  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      aw_n <= 0; w_n <= 0; ar_n <= 0;
    end else begin
      // pop on response handshake, push on request handshake
      if (b_hs) begin aw_q[0] <= aw_q[1]; w_q[0] <= w_q[1]; wf_q[0] <= wf_q[1]; end
      if (aw_hs) aw_q[aw_n - b_hs] <= s_axi_awaddr[9:2];
      if (w_hs)  begin w_q[w_n - b_hs] <= s_axi_wdata; wf_q[w_n - b_hs] <= (s_axi_wstrb == 4'hf); end
      aw_n <= aw_n + aw_hs - b_hs;
      w_n  <= w_n  + w_hs  - b_hs;
      if (r_hs) ar_q[0] <= ar_q[1];
      if (ar_hs) ar_q[ar_n - r_hs] <= s_axi_araddr[9:2];
      ar_n <= ar_n + ar_hs - r_hs;
      if (cs && !we) rd_q <= read_data;
    end
  end

  // ---------------------------------------------------------- slave side: handshake
  a_b_hold: assert property (s_axi_bvalid && !s_axi_bready |=> s_axi_bvalid && $stable(s_axi_bresp));
  a_r_hold: assert property (s_axi_rvalid && !s_axi_rready |=> s_axi_rvalid && $stable(s_axi_rdata) && $stable(s_axi_rresp));
  a_b_has_req: assert property (s_axi_bvalid |-> aw_n > 0 && w_n > 0);
  a_r_has_req: assert property (s_axi_rvalid |-> ar_n > 0);
  a_depth: assert property (aw_n <= 2 && w_n <= 2 && ar_n <= 2);
  a_valid_known: assert property (!$isunknown({s_axi_awready, s_axi_wready, s_axi_arready, s_axi_bvalid, s_axi_rvalid}));

  // ---------------------------------------------------------- slave side: payload
  // B answers the oldest write: OKAY iff its WSTRB was full; R carries the inner read data.
  a_bresp: assert property (s_axi_bvalid |-> s_axi_bresp == (wf_q[0] ? 2'b00 : 2'b10));
  a_rresp: assert property (s_axi_rvalid |-> s_axi_rresp == 2'b00);
  a_rdata: assert property (s_axi_rvalid |-> s_axi_rdata == rd_q);

  // The write being issued is the oldest one without a response yet (index 1 if the
  // previous write's B is still in the register this cycle).
  wire wi = s_axi_bvalid;
  a_inner_wr: assert property (cs && we |-> address == aw_q[wi] && write_data == w_q[wi] && wf_q[wi]
                                            && aw_n > wi && w_n > wi);
  wire ri = s_axi_rvalid;
  a_inner_rd: assert property (cs && !we |-> address == ar_q[ri] && ar_n > ri);
  // Exactly one response per issued access: an inner write/read sets B/R the next cycle.
  a_wr_to_b: assert property (cs && we |=> s_axi_bvalid && s_axi_bresp == 2'b00);
  a_rd_to_r: assert property (cs && !we |=> s_axi_rvalid);
  a_no_partial_wr: assert property (cs && we |-> wf_q[wi]);

  // ---------------------------------------------------------- bounded response
  // A request whose response register is free is answered within 3 cycles
  // (arbitration delays a write or read by at most one cycle).
  a_b_live: assert property (aw_n > 0 && w_n > 0 && !s_axi_bvalid |-> ##[1:3] s_axi_bvalid);
  a_r_live: assert property (ar_n > 0 && !s_axi_rvalid |-> ##[1:3] s_axi_rvalid);

  // ---------------------------------------------------------- covers
  c_w_before_aw:   cover property (w_hs && !aw_hs && aw_n == 0 ##[1:3] aw_hs);
  c_aw_before_w:   cover property (aw_hs && !w_hs && w_n == 0 ##[1:3] w_hs);
  c_aw_w_together: cover property (aw_hs && w_hs);
  c_wr_rd_contend: cover property (aw_n > 0 && w_n > 0 && ar_n > 0 && !s_axi_bvalid && !s_axi_rvalid);
  c_slverr:        cover property (b_hs && s_axi_bresp == 2'b10);
  c_b_backpressure: cover property (s_axi_bvalid && !s_axi_bready [*3]);
  c_r_backpressure: cover property (s_axi_rvalid && !s_axi_rready [*3]);
  c_wr_every_2:    cover property (b_hs ##2 b_hs ##2 b_hs);
endmodule

`undef AXI_MASTER
