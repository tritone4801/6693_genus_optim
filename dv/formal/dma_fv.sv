// Formal harnesses for the DMA subsystem blocks (dma_formal.tcl). Every input of
// the block is a harness input (free), constrained by the protocol checkers'
// assumptions; the block's own checks are bound inside it.

// 2x2 AXI4-Lite crossbar: two free masters, two free slaves
module xbar_fv (
  input  logic        clk, rst_n,
  input  logic [23:0] m_awaddr, m_araddr,
  input  logic [63:0] m_wdata, s_rdata,
  input  logic [7:0]  m_wstrb,
  input  logic [3:0]  s_bresp, s_rresp,
  input  logic [1:0]  m_awvalid, m_wvalid, m_bready, m_arvalid, m_rready,
  input  logic [1:0]  s_awready, s_wready, s_bvalid, s_arready, s_rvalid
);
  wire [23:0] s_awaddr, s_araddr;
  wire [63:0] s_wdata, m_rdata;
  wire [7:0]  s_wstrb;
  wire [3:0]  m_bresp, m_rresp;
  wire [1:0]  m_awready, m_wready, m_bvalid, m_arready, m_rvalid;
  wire [1:0]  s_awvalid, s_wvalid, s_bready, s_arvalid, s_rready;
  aes_axil_xbar dut (.*);
  for (genvar i = 0; i < 2; i++) begin : g_m
    axil_chk #(.AW(12), .DUT_IS_MASTER(0)) chk (.clk, .rst_n,
      .awaddr(m_awaddr[12*i +: 12]), .awvalid(m_awvalid[i]), .awready(m_awready[i]),
      .wdata(m_wdata[32*i +: 32]), .wstrb(m_wstrb[4*i +: 4]), .wvalid(m_wvalid[i]), .wready(m_wready[i]),
      .bresp(m_bresp[2*i +: 2]), .bvalid(m_bvalid[i]), .bready(m_bready[i]),
      .araddr(m_araddr[12*i +: 12]), .arvalid(m_arvalid[i]), .arready(m_arready[i]),
      .rdata(m_rdata[32*i +: 32]), .rresp(m_rresp[2*i +: 2]), .rvalid(m_rvalid[i]), .rready(m_rready[i]));
  end
  for (genvar j = 0; j < 2; j++) begin : g_s
    axil_chk #(.AW(12), .DUT_IS_MASTER(1)) chk (.clk, .rst_n,
      .awaddr(s_awaddr[12*j +: 12]), .awvalid(s_awvalid[j]), .awready(s_awready[j]),
      .wdata(s_wdata[32*j +: 32]), .wstrb(s_wstrb[4*j +: 4]), .wvalid(s_wvalid[j]), .wready(s_wready[j]),
      .bresp(s_bresp[2*j +: 2]), .bvalid(s_bvalid[j]), .bready(s_bready[j]),
      .araddr(s_araddr[12*j +: 12]), .arvalid(s_arvalid[j]), .arready(s_arready[j]),
      .rdata(s_rdata[32*j +: 32]), .rresp(s_rresp[2*j +: 2]), .rvalid(s_rvalid[j]), .rready(s_rready[j]));
  end
endmodule

// DMA engine: free CSR master, free AES-register slave, free AXI4 memory slave
module dma_fv #(parameter int NBLK_W = 4) (
  input  logic        clk, rst_n,
  input  logic [4:0]  c_awaddr, c_araddr,
  input  logic [31:0] c_wdata, a_rdata, m_rdata,
  input  logic [3:0]  c_wstrb,
  input  logic        c_awvalid, c_wvalid, c_bready, c_arvalid, c_rready,
  input  logic [1:0]  a_bresp, a_rresp, m_bresp, m_rresp,
  input  logic        a_awready, a_wready, a_bvalid, a_arready, a_rvalid,
  input  logic        m_awready, m_wready, m_bvalid, m_arready, m_rvalid, m_rlast
);
  wire [31:0] c_rdata, a_wdata, m_awaddr, m_araddr, m_wdata;
  wire [11:0] a_awaddr, a_araddr;
  wire [7:0]  m_awlen, m_arlen;
  wire [2:0]  m_awsize, m_arsize;
  wire [1:0]  c_bresp, c_rresp, m_awburst, m_arburst;
  wire [3:0]  a_wstrb, m_wstrb;
  wire        c_awready, c_wready, c_bvalid, c_arready, c_rvalid;
  wire        a_awvalid, a_wvalid, a_bready, a_arvalid, a_rready;
  wire        m_awvalid, m_wvalid, m_wlast, m_bready, m_arvalid, m_rready, irq;
  aes_dma #(.NBLK_W(NBLK_W)) dut (.*);
  axil_chk #(.AW(5), .DUT_IS_MASTER(0)) csr_chk (.clk, .rst_n,
    .awaddr(c_awaddr), .awvalid(c_awvalid), .awready(c_awready), .wdata(c_wdata), .wstrb(c_wstrb),
    .wvalid(c_wvalid), .wready(c_wready), .bresp(c_bresp), .bvalid(c_bvalid), .bready(c_bready),
    .araddr(c_araddr), .arvalid(c_arvalid), .arready(c_arready), .rdata(c_rdata), .rresp(c_rresp),
    .rvalid(c_rvalid), .rready(c_rready));
  axil_chk #(.AW(12), .DUT_IS_MASTER(1)) aes_chk (.clk, .rst_n,
    .awaddr(a_awaddr), .awvalid(a_awvalid), .awready(a_awready), .wdata(a_wdata), .wstrb(a_wstrb),
    .wvalid(a_wvalid), .wready(a_wready), .bresp(a_bresp), .bvalid(a_bvalid), .bready(a_bready),
    .araddr(a_araddr), .arvalid(a_arvalid), .arready(a_arready), .rdata(a_rdata), .rresp(a_rresp),
    .rvalid(a_rvalid), .rready(a_rready));
endmodule

bind aes_axil_xbar aes_axil_xbar_sva u_xbar_sva (.*);
bind aes_dma      aes_dma_sva #(.NBLK_W(NBLK_W)) u_dma_sva (.*);
