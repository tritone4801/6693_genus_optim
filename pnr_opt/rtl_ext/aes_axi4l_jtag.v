//======================================================================
// aes_axi4l_jtag.v
// aes_axi4l_dbg plus a JTAG debug port and a cross-trigger interface:
//
//   AXI4-Lite --> aes_axi4l (AES registers) ...observed by... aes_dbg_mon
//   dbg APB  ---\
//                aes_apb_arb --> debug bus: 0x00-0x7F aes_dbg_mon, 0x80-0xFF aes_cti
//   JTAG -------/ (aes_jtag_dap: TAP + DBGACC, TCK -> aclk handshake)
//
// Cross-trigger wiring (aes_cti.v):
//   inputs : 0 monitor trigger match   1 trace FIFO full   2 SLVERR response
//            3 cti_trig_in (asynchronous, synchronized in the CTI)
//   outputs: 0 freeze the trace capture   1 freeze the counters
//            2 cti_trig_out (sticky level until INTACK, for a receiver in any domain)
//            3 dbg_irq
// Clocks: aclk (bus, monitor, CTI, APB side of the DAP) and tck (TAP side),
// asynchronous to each other. Resets: aresetn (synchronized here, as in
// aes_axi4l_dbg) and trst_n (TAP, asynchronous).
//======================================================================
`default_nettype none

module aes_axi4l_jtag (
  input  wire         aclk,
  input  wire         aresetn,
  input  wire         core_rst_n,
  // AXI4-Lite slave (AES registers)
  input  wire [9:0]   s_axi_awaddr,  input  wire [2:0] s_axi_awprot,
  input  wire         s_axi_awvalid, output wire       s_axi_awready,
  input  wire [31:0]  s_axi_wdata,   input  wire [3:0] s_axi_wstrb,
  input  wire         s_axi_wvalid,  output wire       s_axi_wready,
  output wire [1:0]   s_axi_bresp,   output wire       s_axi_bvalid,
  input  wire         s_axi_bready,
  input  wire [9:0]   s_axi_araddr,  input  wire [2:0] s_axi_arprot,
  input  wire         s_axi_arvalid, output wire       s_axi_arready,
  output wire [31:0]  s_axi_rdata,   output wire [1:0] s_axi_rresp,
  output wire         s_axi_rvalid,  input  wire       s_axi_rready,
  // APB debug access port
  input  wire         dbg_psel,
  input  wire         dbg_penable,
  input  wire         dbg_pwrite,
  input  wire [7:0]   dbg_paddr,
  input  wire [31:0]  dbg_pwdata,
  output wire [31:0]  dbg_prdata,
  output wire         dbg_pready,
  output wire         dbg_pslverr,
  // AXI-Stream trace output
  output wire [63:0]  m_axis_trace_tdata,
  output wire         m_axis_trace_tvalid,
  input  wire         m_axis_trace_tready,
  output wire         m_axis_trace_tlast,
  // JTAG
  input  wire         tck,
  input  wire         trst_n,
  input  wire         tms,
  input  wire         tdi,
  output wire         tdo,
  output wire         tdo_en,
  // cross-trigger
  input  wire         cti_trig_in,
  output wire         cti_trig_out,
  output wire         dbg_irq
);

  aes_axi4l u_axi (
    .aclk(aclk), .aresetn(aresetn), .core_rst_n(core_rst_n),
    .s_axi_awaddr(s_axi_awaddr), .s_axi_awprot(s_axi_awprot),
    .s_axi_awvalid(s_axi_awvalid), .s_axi_awready(s_axi_awready),
    .s_axi_wdata(s_axi_wdata), .s_axi_wstrb(s_axi_wstrb),
    .s_axi_wvalid(s_axi_wvalid), .s_axi_wready(s_axi_wready),
    .s_axi_bresp(s_axi_bresp), .s_axi_bvalid(s_axi_bvalid), .s_axi_bready(s_axi_bready),
    .s_axi_araddr(s_axi_araddr), .s_axi_arprot(s_axi_arprot),
    .s_axi_arvalid(s_axi_arvalid), .s_axi_arready(s_axi_arready),
    .s_axi_rdata(s_axi_rdata), .s_axi_rresp(s_axi_rresp),
    .s_axi_rvalid(s_axi_rvalid), .s_axi_rready(s_axi_rready));

  reg [1:0] dbg_rst_sync;
  always @(posedge aclk or negedge aresetn)
    if (!aresetn) dbg_rst_sync <= 2'b00;
    else          dbg_rst_sync <= {dbg_rst_sync[0], 1'b1};
  wire drst_n = dbg_rst_sync[1];

  // JTAG access port
  wire        j_psel, j_penable, j_pwrite, j_pready, j_pslverr;
  wire [7:0]  j_paddr;
  wire [31:0] j_pwdata, j_prdata;
  aes_jtag_dap u_dap (
    .tck(tck), .trst_n(trst_n), .tms(tms), .tdi(tdi), .tdo(tdo), .tdo_en(tdo_en),
    .aclk(aclk), .arst_n(drst_n),
    .psel(j_psel), .penable(j_penable), .pwrite(j_pwrite), .paddr(j_paddr), .pwdata(j_pwdata),
    .prdata(j_prdata), .pready(j_pready), .pslverr(j_pslverr));

  // debug bus
  wire        b_psel, b_penable, b_pwrite, b_pready, b_pslverr;
  wire [7:0]  b_paddr;
  wire [31:0] b_pwdata, b_prdata;
  wire [1:0]  gnt;
  aes_apb_arb u_arb (
    .clk(aclk), .rst_n(drst_n),
    .m0_psel(dbg_psel), .m0_penable(dbg_penable), .m0_pwrite(dbg_pwrite), .m0_paddr(dbg_paddr),
    .m0_pwdata(dbg_pwdata), .m0_prdata(dbg_prdata), .m0_pready(dbg_pready), .m0_pslverr(dbg_pslverr),
    .m1_psel(j_psel), .m1_penable(j_penable), .m1_pwrite(j_pwrite), .m1_paddr(j_paddr),
    .m1_pwdata(j_pwdata), .m1_prdata(j_prdata), .m1_pready(j_pready), .m1_pslverr(j_pslverr),
    .s_psel(b_psel), .s_penable(b_penable), .s_pwrite(b_pwrite), .s_paddr(b_paddr),
    .s_pwdata(b_pwdata), .s_prdata(b_prdata), .s_pready(b_pready), .s_pslverr(b_pslverr),
    .gnt(gnt));

  wire        sel_cti = b_paddr[7];
  wire [31:0] mon_prdata, cti_prdata;
  wire        mon_pready, mon_pslverr, cti_pready, cti_pslverr;
  assign b_prdata  = sel_cti ? cti_prdata  : mon_prdata;
  assign b_pready  = sel_cti ? cti_pready  : mon_pready;
  assign b_pslverr = sel_cti ? cti_pslverr : mon_pslverr;

  // monitor + cross-trigger
  wire [3:0] trig_out;
  wire       trig_hit, trace_full, resp_err;
  aes_dbg_mon u_dbg (
    .clk(aclk), .rst_n(drst_n),
    .awaddr(s_axi_awaddr), .awvalid(s_axi_awvalid), .awready(s_axi_awready),
    .wdata(s_axi_wdata),   .wvalid(s_axi_wvalid),   .wready(s_axi_wready),
    .bresp(s_axi_bresp),   .bvalid(s_axi_bvalid),   .bready(s_axi_bready),
    .araddr(s_axi_araddr), .arvalid(s_axi_arvalid), .arready(s_axi_arready),
    .rdata(s_axi_rdata),   .rresp(s_axi_rresp),     .rvalid(s_axi_rvalid), .rready(s_axi_rready),
    .psel(b_psel && !sel_cti), .penable(b_penable && !sel_cti), .pwrite(b_pwrite), .paddr(b_paddr),
    .pwdata(b_pwdata), .prdata(mon_prdata), .pready(mon_pready), .pslverr(mon_pslverr),
    .m_axis_tdata(m_axis_trace_tdata), .m_axis_tvalid(m_axis_trace_tvalid),
    .m_axis_tready(m_axis_trace_tready), .m_axis_tlast(m_axis_trace_tlast),
    .freeze_trace(trig_out[0]), .freeze_cnt(trig_out[1]),
    .trig_hit(trig_hit), .trace_full(trace_full), .resp_err(resp_err));

  aes_cti u_cti (
    .clk(aclk), .rst_n(drst_n),
    .psel(b_psel && sel_cti), .penable(b_penable && sel_cti), .pwrite(b_pwrite), .paddr(b_paddr[6:2]),
    .pwdata(b_pwdata), .prdata(cti_prdata), .pready(cti_pready), .pslverr(cti_pslverr),
    .trig_in({resp_err, trace_full, trig_hit}), .trig_in_async(cti_trig_in),
    .trig_out(trig_out));

  assign cti_trig_out = trig_out[2];
  assign dbg_irq      = trig_out[3];

endmodule

`default_nettype wire
