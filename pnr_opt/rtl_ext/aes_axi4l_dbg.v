//======================================================================
// aes_axi4l_dbg.v
// AES AXI4-Lite slave (aes_axi4l.v, unchanged) plus the debug monitor
// (aes_dbg_mon.v): performance counters and a bus trace, read over an APB
// debug access port or streamed out on AXI-Stream. Same clock for all ports.
// The monitor has its own reset synchronizer (asynchronous assert, release on
// the second aclk edge), the same scheme as the AXI wrapper's.
//======================================================================
`default_nettype none

module aes_axi4l_dbg (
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
  output wire         m_axis_trace_tlast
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

  aes_dbg_mon u_dbg (
    .clk(aclk), .rst_n(dbg_rst_sync[1]),
    .awaddr(s_axi_awaddr), .awvalid(s_axi_awvalid), .awready(s_axi_awready),
    .wdata(s_axi_wdata),   .wvalid(s_axi_wvalid),   .wready(s_axi_wready),
    .bresp(s_axi_bresp),   .bvalid(s_axi_bvalid),   .bready(s_axi_bready),
    .araddr(s_axi_araddr), .arvalid(s_axi_arvalid), .arready(s_axi_arready),
    .rdata(s_axi_rdata),   .rresp(s_axi_rresp),     .rvalid(s_axi_rvalid), .rready(s_axi_rready),
    .psel(dbg_psel), .penable(dbg_penable), .pwrite(dbg_pwrite), .paddr(dbg_paddr),
    .pwdata(dbg_pwdata), .prdata(dbg_prdata), .pready(dbg_pready), .pslverr(dbg_pslverr),
    .m_axis_tdata(m_axis_trace_tdata), .m_axis_tvalid(m_axis_trace_tvalid),
    .m_axis_tready(m_axis_trace_tready), .m_axis_tlast(m_axis_trace_tlast),
    .freeze_trace(1'b0), .freeze_cnt(1'b0), .trig_hit(), .trace_full(), .resp_err());

endmodule

`default_nettype wire
