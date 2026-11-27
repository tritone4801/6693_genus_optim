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

  aes dut (
    .clk(clk), .reset_n(vif.reset_n), .cs(vif.cs), .we(vif.we),
    .address(vif.address), .write_data(vif.write_data), .read_data(vif.read_data));

`ifndef GATE_LEVEL
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
`endif

  initial begin
`ifdef GATE_LEVEL
    // Bus inputs at a defined idle value from time 0 (not X until the driver's first
    // clocking-block drive), as a real bus master holds them during reset.
    vif.cs = 1'b0; vif.we = 1'b0; vif.address = '0; vif.write_data = '0;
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
    run_test();
  end
endmodule
