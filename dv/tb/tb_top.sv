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
`elsif AES_JTAG
  // DUT = AXI4-Lite wrapper + debug monitor + JTAG access port + cross-trigger.
  // TCK (33 ns) is asynchronous to aclk; the reference model watches the monitor's
  // own APB port (behind the arbiter), so it checks JTAG and APB accesses alike.
  parameter real TCK_PERIOD_NS = 33.0;
  logic tck = 0;
  initial begin #1.3; forever #(TCK_PERIOD_NS / 2) tck = ~tck; end
  apb_if apb (clk);
  axis_if axis (clk);
  dbg_obs_if obs (clk);
  jtag_if jtag (tck);
  dbgbus_if dbus (clk);
  initial begin jtag.trst_n = 1'b0; jtag.tms = 1'b1; jtag.tdi = 1'b0; dbus.cti_trig_in = 1'b0; end
  aes_axi4l_jtag dut (
    .aclk(clk), .aresetn(vif.reset_n), .core_rst_n(1'b1),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready),
    .dbg_psel(apb.psel), .dbg_penable(apb.penable), .dbg_pwrite(apb.pwrite), .dbg_paddr(apb.paddr),
    .dbg_pwdata(apb.pwdata), .dbg_prdata(apb.prdata), .dbg_pready(apb.pready), .dbg_pslverr(apb.pslverr),
    .m_axis_trace_tdata(axis.tdata), .m_axis_trace_tvalid(axis.tvalid),
    .m_axis_trace_tready(axis.tready), .m_axis_trace_tlast(axis.tlast),
    .tck(tck), .trst_n(jtag.trst_n), .tms(jtag.tms), .tdi(jtag.tdi), .tdo(jtag.tdo), .tdo_en(jtag.tdo_en),
    .cti_trig_in(dbus.cti_trig_in), .cti_trig_out(dbus.cti_trig_out), .dbg_irq(dbus.dbg_irq));
  assign obs.aresetn = vif.reset_n;
  assign {obs.awaddr, obs.awvalid, obs.awready, obs.wdata, obs.wvalid, obs.wready, obs.bresp, obs.bvalid, obs.bready}
       = {axi.awaddr, axi.awvalid, axi.awready, axi.wdata, axi.wvalid, axi.wready, axi.bresp, axi.bvalid, axi.bready};
  assign {obs.araddr, obs.arvalid, obs.arready, obs.rdata, obs.rresp, obs.rvalid, obs.rready}
       = {axi.araddr, axi.arvalid, axi.arready, axi.rdata, axi.rresp, axi.rvalid, axi.rready};
  assign {obs.tdata, obs.tvalid, obs.tready, obs.tlast} = {axis.tdata, axis.tvalid, axis.tready, axis.tlast};
`ifdef GATE_LEVEL
  // Flat netlist: only ports. The debug-monitor reference model and the debug-bus log
  // are not built (aes_dbg_pkg / aes_jtag_pkg); the tests check values read back over
  // JTAG and APB, the AES scoreboard checks the AXI side, and cti_trig_out / dbg_irq
  // are ports.
  assign {obs.psel, obs.penable, obs.pwrite, obs.paddr, obs.pwdata, obs.prdata, obs.pready, obs.pslverr}
       = {apb.psel, apb.penable, apb.pwrite, apb.paddr, apb.pwdata, apb.prdata, apb.pready, apb.pslverr};
  assign {obs.freeze_trace, obs.freeze_cnt} = 2'b00;
  assign {dbus.psel, dbus.penable, dbus.pwrite, dbus.pready, dbus.pslverr, dbus.paddr, dbus.pwdata, dbus.prdata, dbus.gnt} = '0;
  assign dbus.trig_out = '0;
`else
  always @* begin
    vif.cs = dut.u_axi.u_aes.cs; vif.we = dut.u_axi.u_aes.we; vif.address = dut.u_axi.u_aes.address;
    vif.write_data = dut.u_axi.u_aes.write_data; vif.read_data = dut.u_axi.u_aes.read_data;
  end
  assign {obs.psel, obs.penable, obs.pwrite, obs.paddr, obs.pwdata, obs.prdata, obs.pready, obs.pslverr}
       = {dut.u_dbg.psel, dut.u_dbg.penable, dut.u_dbg.pwrite, dut.u_dbg.paddr, dut.u_dbg.pwdata,
          dut.u_dbg.prdata, dut.u_dbg.pready, dut.u_dbg.pslverr};
  assign {obs.freeze_trace, obs.freeze_cnt} = {dut.u_dbg.freeze_trace, dut.u_dbg.freeze_cnt};
  assign {dbus.psel, dbus.penable, dbus.pwrite, dbus.pready, dbus.pslverr, dbus.paddr, dbus.pwdata, dbus.prdata, dbus.gnt}
       = {dut.u_arb.s_psel, dut.u_arb.s_penable, dut.u_arb.s_pwrite, dut.u_arb.s_pready, dut.u_arb.s_pslverr,
          dut.u_arb.s_paddr, dut.u_arb.s_pwdata, dut.u_arb.s_prdata, dut.u_arb.gnt};
  assign dbus.trig_out = dut.trig_out;
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_dbg_mon aes_dbg_mon_sva #(.DEPTH(DEPTH), .AW(AW)) u_dbg_sva (.*);
  bind aes_jtag_dap aes_jtag_dap_sva u_dap_sva (.*);
  bind aes_apb_arb aes_apb_arb_sva u_arb_sva (.*);
  bind aes_cti aes_cti_sva u_cti_sva (.*);
`endif
  initial begin
    uvm_config_db#(virtual apb_if)::set(null, "uvm_test_top*", "apb_vif", apb);
    uvm_config_db#(virtual axis_if)::set(null, "uvm_test_top*", "axis_vif", axis);
    uvm_config_db#(virtual dbg_obs_if)::set(null, "uvm_test_top*", "dbg_obs", obs);
    uvm_config_db#(virtual jtag_if)::set(null, "uvm_test_top*", "jtag_vif", jtag);
    uvm_config_db#(virtual dbgbus_if)::set(null, "uvm_test_top*", "dbgbus", dbus);
  end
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
  assign {obs.freeze_trace, obs.freeze_cnt} = {dut.u_dbg.freeze_trace, dut.u_dbg.freeze_cnt};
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
`ifdef AES_JTAG
    axi.awvalid = 0; axi.wvalid = 0; axi.arvalid = 0; axi.bready = 0; axi.rready = 0;
    axi.awaddr = '0; axi.araddr = '0; axi.wdata = '0; axi.wstrb = '0; axi.awprot = '0; axi.arprot = '0;
    apb.psel = 0; apb.penable = 0; apb.pwrite = 0; apb.paddr = '0; apb.pwdata = '0; axis.tready = 0;
`elsif AES_AXI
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
`ifdef AES_JTAG
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
`ifdef AES_LP
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
    run_test();
  end
endmodule
