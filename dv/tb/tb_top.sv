`timescale 1ns/1ps
module tb_top;
  import uvm_pkg::*;
  import aes_tb_pkg::*;

  parameter real CLK_PERIOD_NS = 10.0;
  logic clk = 0;
`ifdef GATE_LEVEL
  // Gate level: hold the clock for 5 ns while reset is asserted, so the netlist settles
  // from its time-0 X state before the first edge (otherwise the slow corner flags
  // setup checks on that edge while every flop is still in reset).
  initial begin
    #5;
    forever #(CLK_PERIOD_NS / 2) clk = ~clk;
  end
`else
  always #(CLK_PERIOD_NS / 2) clk = ~clk;
`endif

  aes_if vif (clk);
  axi4l_if axi (clk, vif.reset_n);
  aes_lp_if lp (clk);

`ifdef AES_LP
  // DUT = AXI wrapper with the AES core in a switchable power domain (dv/upf/aes_lp_top.upf).
  import UPF::*;
  initial begin
    void'(supply_on("VDD", 0.70));
    void'(supply_on("VSS", 0.0));
  end
  initial lp.pwr_down_req = 1'b0;
  aes_lp_top dut (
    .aclk(clk), .aresetn(vif.reset_n), .pwr_down_req(lp.pwr_down_req), .pwr_state(lp.pwr_state),
    .core_pwr_en(lp.core_pwr_en), .core_iso_en(lp.core_iso_en),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready));
  always @* begin
    vif.cs = dut.u_axi.cs; vif.we = dut.u_axi.we; vif.address = dut.u_axi.address;
    vif.write_data = dut.u_axi.write_data; vif.read_data = dut.u_axi.read_data;
  end
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_pmu aes_pmu_sva u_pmu_sva (.*);
`elsif AES_DBG
  // DUT = AXI4-Lite wrapper + debug monitor (APB debug port, AXI-Stream trace port).
  apb_if apb (clk);
  axis_if axis (clk);
  dbg_obs_if obs (clk);
  aes_axi4l_dbg dut (
    .aclk(clk), .aresetn(vif.reset_n), .core_rst_n(1'b1),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready),
    .dbg_psel(apb.psel), .dbg_penable(apb.penable), .dbg_pwrite(apb.pwrite), .dbg_paddr(apb.paddr),
    .dbg_pwdata(apb.pwdata), .dbg_prdata(apb.prdata), .dbg_pready(apb.pready), .dbg_pslverr(apb.pslverr),
    .m_axis_trace_tdata(axis.tdata), .m_axis_trace_tvalid(axis.tvalid),
    .m_axis_trace_tready(axis.tready), .m_axis_trace_tlast(axis.tlast));
  always @* begin
    vif.cs = dut.u_axi.u_aes.cs; vif.we = dut.u_axi.u_aes.we; vif.address = dut.u_axi.u_aes.address;
    vif.write_data = dut.u_axi.u_aes.write_data; vif.read_data = dut.u_axi.u_aes.read_data;
  end
  assign obs.aresetn = vif.reset_n;
  assign {obs.awaddr, obs.awvalid, obs.awready, obs.wdata, obs.wvalid, obs.wready, obs.bresp, obs.bvalid, obs.bready}
       = {axi.awaddr, axi.awvalid, axi.awready, axi.wdata, axi.wvalid, axi.wready, axi.bresp, axi.bvalid, axi.bready};
  assign {obs.araddr, obs.arvalid, obs.arready, obs.rdata, obs.rresp, obs.rvalid, obs.rready}
       = {axi.araddr, axi.arvalid, axi.arready, axi.rdata, axi.rresp, axi.rvalid, axi.rready};
  assign {obs.psel, obs.penable, obs.pwrite, obs.paddr, obs.pwdata, obs.prdata, obs.pready, obs.pslverr}
       = {apb.psel, apb.penable, apb.pwrite, apb.paddr, apb.pwdata, apb.prdata, apb.pready, apb.pslverr};
  assign {obs.tdata, obs.tvalid, obs.tready, obs.tlast} = {axis.tdata, axis.tvalid, axis.tready, axis.tlast};
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_dbg_mon aes_dbg_mon_sva #(.DEPTH(DEPTH), .AW(AW)) u_dbg_sva (.*);
  initial begin
    uvm_config_db#(virtual apb_if)::set(null, "uvm_test_top*", "apb_vif", apb);
    uvm_config_db#(virtual axis_if)::set(null, "uvm_test_top*", "axis_vif", axis);
    uvm_config_db#(virtual dbg_obs_if)::set(null, "uvm_test_top*", "dbg_obs", obs);
  end
`elsif AES_AXI
  // DUT = AXI4-Lite wrapper; the UVM agent drives the AXI channels.
  aes_axi4l dut (
    .aclk(clk), .aresetn(vif.reset_n), .core_rst_n(1'b1),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready));
`ifndef GATE_LEVEL
  // vif mirrors the inner aes.v port (read only), for tests that time events to it.
  always @* begin
    vif.cs = dut.u_aes.cs; vif.we = dut.u_aes.we; vif.address = dut.u_aes.address;
    vif.write_data = dut.u_aes.write_data; vif.read_data = dut.u_aes.read_data;
  end
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
`endif
`else
  aes dut (
    .clk(clk), .reset_n(vif.reset_n), .cs(vif.cs), .we(vif.we),
    .address(vif.address), .write_data(vif.write_data), .read_data(vif.read_data));

`ifndef GATE_LEVEL
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
`endif
`endif

  initial begin
`ifdef GATE_LEVEL
    // Bus inputs at a defined idle value from time 0 (not X until the driver's first
    // clocking-block drive), as a real bus master holds them during reset.
`ifdef AES_AXI
    axi.awvalid = 0; axi.wvalid = 0; axi.arvalid = 0; axi.bready = 0; axi.rready = 0;
    axi.awaddr = '0; axi.araddr = '0; axi.wdata = '0; axi.wstrb = '0; axi.awprot = '0; axi.arprot = '0;
`else
    vif.cs = 1'b0; vif.we = 1'b0; vif.address = '0; vif.write_data = '0;
`endif
`endif
    vif.reset_n = 1'b0;
    repeat (5) @(posedge clk);
`ifdef GATE_LEVEL
    // Release the asynchronous reset mid-cycle, away from the capturing edge
    // (recovery/removal checks in the cell models; the SDC false-paths reset_n).
    @(negedge clk);
`endif
    vif.reset_n <= 1'b1;
  end

`ifdef DUMP_SAIF
  // Switching activity of the DUT for power analysis: from reset release to the end of
  // the test (zero-delay = functional toggles only; with SDF, glitches are included).
  initial begin
    $set_toggle_region(tb_top.dut);
    @(posedge vif.reset_n);
    $toggle_start;
  end
  final begin
    $toggle_stop;
    $toggle_report("aes.saif", 1.0e-12, "tb_top.dut");
  end
`endif

  initial begin
    uvm_config_db#(virtual aes_if)::set(null, "uvm_test_top*", "vif", vif);
    uvm_config_db#(virtual axi4l_if)::set(null, "uvm_test_top*", "axi_vif", axi);
    uvm_config_db#(virtual aes_lp_if)::set(null, "uvm_test_top*", "lp_vif", lp);
`ifdef AES_AXI
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
`ifdef AES_DBG
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
`ifdef AES_LP
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
    run_test();
  end
endmodule
