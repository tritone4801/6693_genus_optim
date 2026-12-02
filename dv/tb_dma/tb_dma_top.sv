`timescale 1ns/1ps
// Top of the DMA subsystem testbench: aes_dma_sys with the CPU BFM on its AXI4-Lite
// port and the memory model on its AXI4 port. Checkers bound in: AES core SVA,
// AXI4-Lite slave SVA of the AES wrapper (its master is the crossbar), crossbar
// and DMA checks, AXI4-Lite protocol on the CPU port and on all four crossbar ports.
module tb_dma_top;
  import uvm_pkg::*;
  import dma_tb_pkg::*;

  logic clk = 0;
  always #5 clk = ~clk;

  axil12_if   cpu (clk);
  axi4_mem_if mem (clk);
  dma_ctl_if  ctl (clk);

  aes_dma_sys dut (
    .aclk(clk), .aresetn(ctl.aresetn),
    .s_axi_awaddr(cpu.awaddr), .s_axi_awprot(3'b000), .s_axi_awvalid(cpu.awvalid), .s_axi_awready(cpu.awready),
    .s_axi_wdata(cpu.wdata), .s_axi_wstrb(cpu.wstrb), .s_axi_wvalid(cpu.wvalid), .s_axi_wready(cpu.wready),
    .s_axi_bresp(cpu.bresp), .s_axi_bvalid(cpu.bvalid), .s_axi_bready(cpu.bready),
    .s_axi_araddr(cpu.araddr), .s_axi_arprot(3'b000), .s_axi_arvalid(cpu.arvalid), .s_axi_arready(cpu.arready),
    .s_axi_rdata(cpu.rdata), .s_axi_rresp(cpu.rresp), .s_axi_rvalid(cpu.rvalid), .s_axi_rready(cpu.rready),
    .m_axi_awaddr(mem.awaddr), .m_axi_awlen(mem.awlen), .m_axi_awsize(mem.awsize), .m_axi_awburst(mem.awburst),
    .m_axi_awvalid(mem.awvalid), .m_axi_awready(mem.awready),
    .m_axi_wdata(mem.wdata), .m_axi_wstrb(mem.wstrb), .m_axi_wlast(mem.wlast), .m_axi_wvalid(mem.wvalid),
    .m_axi_wready(mem.wready), .m_axi_bresp(mem.bresp), .m_axi_bvalid(mem.bvalid), .m_axi_bready(mem.bready),
    .m_axi_araddr(mem.araddr), .m_axi_arlen(mem.arlen), .m_axi_arsize(mem.arsize), .m_axi_arburst(mem.arburst),
    .m_axi_arvalid(mem.arvalid), .m_axi_arready(mem.arready),
    .m_axi_rdata(mem.rdata), .m_axi_rresp(mem.rresp), .m_axi_rlast(mem.rlast), .m_axi_rvalid(mem.rvalid),
    .m_axi_rready(mem.rready), .irq(ctl.irq));
  assign ctl.busy = dut.u_dma.busy;

  // checkers
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_axil_xbar aes_axil_xbar_sva u_xbar_sva (.*);
  bind aes_dma aes_dma_sva #(.NBLK_W(NBLK_W)) u_dma_sva (.*);
  axil_chk #(.AW(12), .DUT_IS_MASTER(0)) cpu_chk (.clk, .rst_n(ctl.aresetn),
    .awaddr(cpu.awaddr), .awvalid(cpu.awvalid), .awready(cpu.awready), .wdata(cpu.wdata), .wstrb(cpu.wstrb),
    .wvalid(cpu.wvalid), .wready(cpu.wready), .bresp(cpu.bresp), .bvalid(cpu.bvalid), .bready(cpu.bready),
    .araddr(cpu.araddr), .arvalid(cpu.arvalid), .arready(cpu.arready), .rdata(cpu.rdata), .rresp(cpu.rresp),
    .rvalid(cpu.rvalid), .rready(cpu.rready));
  for (genvar j = 0; j < 2; j++) begin : g_s
    axil_chk #(.AW(12), .DUT_IS_MASTER(1)) chk (.clk, .rst_n(dut.rst_n),
      .awaddr(dut.s_awaddr[12*j +: 12]), .awvalid(dut.s_awvalid[j]), .awready(dut.s_awready[j]),
      .wdata(dut.s_wdata[32*j +: 32]), .wstrb(dut.s_wstrb[4*j +: 4]), .wvalid(dut.s_wvalid[j]), .wready(dut.s_wready[j]),
      .bresp(dut.s_bresp[2*j +: 2]), .bvalid(dut.s_bvalid[j]), .bready(dut.s_bready[j]),
      .araddr(dut.s_araddr[12*j +: 12]), .arvalid(dut.s_arvalid[j]), .arready(dut.s_arready[j]),
      .rdata(dut.s_rdata[32*j +: 32]), .rresp(dut.s_rresp[2*j +: 2]), .rvalid(dut.s_rvalid[j]), .rready(dut.s_rready[j]));
  end
  axil_chk #(.AW(12), .DUT_IS_MASTER(0)) dma_m_chk (.clk, .rst_n(dut.rst_n),
    .awaddr(dut.m_awaddr[23:12]), .awvalid(dut.m_awvalid[1]), .awready(dut.m_awready[1]),
    .wdata(dut.m_wdata[63:32]), .wstrb(dut.m_wstrb[7:4]), .wvalid(dut.m_wvalid[1]), .wready(dut.m_wready[1]),
    .bresp(dut.m_bresp[3:2]), .bvalid(dut.m_bvalid[1]), .bready(dut.m_bready[1]),
    .araddr(dut.m_araddr[23:12]), .arvalid(dut.m_arvalid[1]), .arready(dut.m_arready[1]),
    .rdata(dut.m_rdata[63:32]), .rresp(dut.m_rresp[3:2]), .rvalid(dut.m_rvalid[1]), .rready(dut.m_rready[1]));

  initial begin
    cpu.awvalid = 0; cpu.wvalid = 0; cpu.bready = 0; cpu.arvalid = 0; cpu.rready = 0;
    mem.arready = 0; mem.awready = 0; mem.wready = 0; mem.rvalid = 0; mem.bvalid = 0;
    ctl.aresetn = 0;
    repeat (5) @(posedge clk);
    ctl.aresetn <= 1;
  end

  // +DUMP: this level and one below (interfaces, the DUT top) to dma.vcd
  initial if ($test$plusargs("DUMP")) begin
    $dumpfile("dma.vcd"); $dumpvars(2, tb_dma_top);
  end

  initial begin
    uvm_config_db#(virtual axil12_if)::set(null, "uvm_test_top*", "cpu_vif", cpu);
    uvm_config_db#(virtual axi4_mem_if)::set(null, "uvm_test_top*", "mem_vif", mem);
    uvm_config_db#(virtual dma_ctl_if)::set(null, "uvm_test_top*", "ctl", ctl);
    run_test();
  end
endmodule
