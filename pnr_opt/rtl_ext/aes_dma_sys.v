//======================================================================
// aes_dma_sys.v
// AES subsystem with a block DMA:
//
//   CPU  s_axi (AXI4-Lite) ---> aes_axil_xbar --> 0x000-0x3FF aes_axi4l (AES registers)
//   DMA register port ------/                \-> 0x400-0x41F aes_dma CSRs
//   DMA memory port m_axi (AXI4, 4-beat INCR bursts) ---> memory
//
// The CPU loads the key, CONFIG and CTRL.init through s_axi, programs the DMA
// (SRC, DST, NBLK, CTRL.start) and waits for irq; the DMA moves the blocks
// through the core. The CPU may keep accessing either slave meanwhile (the
// crossbar arbitrates the AES registers between the CPU and the DMA).
// One clock. aresetn goes through a 2-flop synchronizer (asynchronous assert,
// release on the second aclk edge) for the crossbar and the DMA; aes_axi4l has
// its own, the same.
//======================================================================
`default_nettype none

module aes_dma_sys (
  input  wire         aclk,
  input  wire         aresetn,
  // CPU port (AXI4-Lite slave)
  input  wire [11:0]  s_axi_awaddr,  input  wire [2:0] s_axi_awprot,
  input  wire         s_axi_awvalid, output wire       s_axi_awready,
  input  wire [31:0]  s_axi_wdata,   input  wire [3:0] s_axi_wstrb,
  input  wire         s_axi_wvalid,  output wire       s_axi_wready,
  output wire [1:0]   s_axi_bresp,   output wire       s_axi_bvalid,
  input  wire         s_axi_bready,
  input  wire [11:0]  s_axi_araddr,  input  wire [2:0] s_axi_arprot,
  input  wire         s_axi_arvalid, output wire       s_axi_arready,
  output wire [31:0]  s_axi_rdata,   output wire [1:0] s_axi_rresp,
  output wire         s_axi_rvalid,  input  wire       s_axi_rready,
  // memory port (AXI4 master)
  output wire [31:0]  m_axi_awaddr,  output wire [7:0] m_axi_awlen, output wire [2:0] m_axi_awsize,
  output wire [1:0]   m_axi_awburst, output wire       m_axi_awvalid, input wire m_axi_awready,
  output wire [31:0]  m_axi_wdata,   output wire [3:0] m_axi_wstrb, output wire m_axi_wlast,
  output wire         m_axi_wvalid,  input  wire       m_axi_wready,
  input  wire [1:0]   m_axi_bresp,   input  wire       m_axi_bvalid, output wire m_axi_bready,
  output wire [31:0]  m_axi_araddr,  output wire [7:0] m_axi_arlen, output wire [2:0] m_axi_arsize,
  output wire [1:0]   m_axi_arburst, output wire       m_axi_arvalid, input wire m_axi_arready,
  input  wire [31:0]  m_axi_rdata,   input  wire [1:0] m_axi_rresp, input wire m_axi_rlast,
  input  wire         m_axi_rvalid,  output wire       m_axi_rready,
  output wire         irq
);

  reg [1:0] rst_sync;
  always @(posedge aclk or negedge aresetn)
    if (!aresetn) rst_sync <= 2'b00;
    else          rst_sync <= {rst_sync[0], 1'b1};
  wire rst_n = rst_sync[1];

  // crossbar ports: masters {DMA, CPU}, slaves {DMA CSR, AES}
  wire [23:0] m_awaddr, m_araddr, s_awaddr, s_araddr;
  wire [63:0] m_wdata, m_rdata, s_wdata, s_rdata;
  wire [7:0]  m_wstrb, s_wstrb;
  wire [3:0]  m_bresp, m_rresp, s_bresp, s_rresp;
  wire [1:0]  m_awvalid, m_awready, m_wvalid, m_wready, m_bvalid, m_bready, m_arvalid, m_arready, m_rvalid, m_rready;
  wire [1:0]  s_awvalid, s_awready, s_wvalid, s_wready, s_bvalid, s_bready, s_arvalid, s_arready, s_rvalid, s_rready;

  aes_axil_xbar u_xbar (
    .clk(aclk), .rst_n(rst_n),
    .m_awaddr(m_awaddr), .m_awvalid(m_awvalid), .m_awready(m_awready),
    .m_wdata(m_wdata), .m_wstrb(m_wstrb), .m_wvalid(m_wvalid), .m_wready(m_wready),
    .m_bresp(m_bresp), .m_bvalid(m_bvalid), .m_bready(m_bready),
    .m_araddr(m_araddr), .m_arvalid(m_arvalid), .m_arready(m_arready),
    .m_rdata(m_rdata), .m_rresp(m_rresp), .m_rvalid(m_rvalid), .m_rready(m_rready),
    .s_awaddr(s_awaddr), .s_awvalid(s_awvalid), .s_awready(s_awready),
    .s_wdata(s_wdata), .s_wstrb(s_wstrb), .s_wvalid(s_wvalid), .s_wready(s_wready),
    .s_bresp(s_bresp), .s_bvalid(s_bvalid), .s_bready(s_bready),
    .s_araddr(s_araddr), .s_arvalid(s_arvalid), .s_arready(s_arready),
    .s_rdata(s_rdata), .s_rresp(s_rresp), .s_rvalid(s_rvalid), .s_rready(s_rready));

  // master 0: CPU port
  assign m_awaddr[11:0] = s_axi_awaddr;  assign m_awvalid[0] = s_axi_awvalid; assign s_axi_awready = m_awready[0];
  assign m_wdata[31:0]  = s_axi_wdata;   assign m_wstrb[3:0]  = s_axi_wstrb;  assign m_wvalid[0] = s_axi_wvalid;
  assign s_axi_wready   = m_wready[0];
  assign s_axi_bresp    = m_bresp[1:0];  assign s_axi_bvalid  = m_bvalid[0];  assign m_bready[0] = s_axi_bready;
  assign m_araddr[11:0] = s_axi_araddr;  assign m_arvalid[0] = s_axi_arvalid; assign s_axi_arready = m_arready[0];
  assign s_axi_rdata    = m_rdata[31:0]; assign s_axi_rresp   = m_rresp[1:0];  assign s_axi_rvalid = m_rvalid[0];
  assign m_rready[0]    = s_axi_rready;

  // slave 0: AES registers
  aes_axi4l u_aes (
    .aclk(aclk), .aresetn(aresetn), .core_rst_n(1'b1),
    .s_axi_awaddr(s_awaddr[9:0]), .s_axi_awprot(3'b000), .s_axi_awvalid(s_awvalid[0]), .s_axi_awready(s_awready[0]),
    .s_axi_wdata(s_wdata[31:0]), .s_axi_wstrb(s_wstrb[3:0]), .s_axi_wvalid(s_wvalid[0]), .s_axi_wready(s_wready[0]),
    .s_axi_bresp(s_bresp[1:0]), .s_axi_bvalid(s_bvalid[0]), .s_axi_bready(s_bready[0]),
    .s_axi_araddr(s_araddr[9:0]), .s_axi_arprot(3'b000), .s_axi_arvalid(s_arvalid[0]), .s_axi_arready(s_arready[0]),
    .s_axi_rdata(s_rdata[31:0]), .s_axi_rresp(s_rresp[1:0]), .s_axi_rvalid(s_rvalid[0]), .s_axi_rready(s_rready[0]));

  // slave 1: DMA registers; master 1: DMA register port
  aes_dma u_dma (
    .clk(aclk), .rst_n(rst_n),
    .c_awaddr(s_awaddr[16:12]), .c_awvalid(s_awvalid[1]), .c_awready(s_awready[1]),
    .c_wdata(s_wdata[63:32]), .c_wstrb(s_wstrb[7:4]), .c_wvalid(s_wvalid[1]), .c_wready(s_wready[1]),
    .c_bresp(s_bresp[3:2]), .c_bvalid(s_bvalid[1]), .c_bready(s_bready[1]),
    .c_araddr(s_araddr[16:12]), .c_arvalid(s_arvalid[1]), .c_arready(s_arready[1]),
    .c_rdata(s_rdata[63:32]), .c_rresp(s_rresp[3:2]), .c_rvalid(s_rvalid[1]), .c_rready(s_rready[1]),
    .a_awaddr(m_awaddr[23:12]), .a_awvalid(m_awvalid[1]), .a_awready(m_awready[1]),
    .a_wdata(m_wdata[63:32]), .a_wstrb(m_wstrb[7:4]), .a_wvalid(m_wvalid[1]), .a_wready(m_wready[1]),
    .a_bresp(m_bresp[3:2]), .a_bvalid(m_bvalid[1]), .a_bready(m_bready[1]),
    .a_araddr(m_araddr[23:12]), .a_arvalid(m_arvalid[1]), .a_arready(m_arready[1]),
    .a_rdata(m_rdata[63:32]), .a_rresp(m_rresp[3:2]), .a_rvalid(m_rvalid[1]), .a_rready(m_rready[1]),
    .m_awaddr(m_axi_awaddr), .m_awlen(m_axi_awlen), .m_awsize(m_axi_awsize), .m_awburst(m_axi_awburst),
    .m_awvalid(m_axi_awvalid), .m_awready(m_axi_awready),
    .m_wdata(m_axi_wdata), .m_wstrb(m_axi_wstrb), .m_wlast(m_axi_wlast), .m_wvalid(m_axi_wvalid), .m_wready(m_axi_wready),
    .m_bresp(m_axi_bresp), .m_bvalid(m_axi_bvalid), .m_bready(m_axi_bready),
    .m_araddr(m_axi_araddr), .m_arlen(m_axi_arlen), .m_arsize(m_axi_arsize), .m_arburst(m_axi_arburst),
    .m_arvalid(m_axi_arvalid), .m_arready(m_axi_arready),
    .m_rdata(m_axi_rdata), .m_rresp(m_axi_rresp), .m_rlast(m_axi_rlast), .m_rvalid(m_axi_rvalid), .m_rready(m_axi_rready),
    .irq(irq));

endmodule

`default_nettype wire
