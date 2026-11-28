`timescale 1ns/1ps
module tb_pipe_top;
  import uvm_pkg::*;
  import aes_pipe_tb_pkg::*;

  parameter real CLK_PERIOD_NS = 10.0;
  logic clk = 0;
`ifdef GATE_LEVEL
  // Gate level: hold the clock while reset settles the netlist (see dv/tb/tb_top.sv).
  initial begin
    #5;
    forever #(CLK_PERIOD_NS / 2) clk = ~clk;
  end
`else
  always #(CLK_PERIOD_NS / 2) clk = ~clk;
`endif

  aes_pipe_if vif (clk);

  aes128_pipe dut (
    .clk(clk), .reset_n(vif.reset_n), .in_valid(vif.in_valid), .in_key(vif.in_key),
    .in_block(vif.in_block), .out_valid(vif.out_valid), .out_block(vif.out_block));

  // Port-only checks: also bound at gate level.
  bind aes128_pipe aes_pipe_sva #(.LATENCY(12)) u_sva (.*);

  initial begin
`ifdef GATE_LEVEL
    vif.in_valid = 1'b0; vif.in_key = '0; vif.in_block = '0;
`endif
    vif.reset_n = 1'b0;
    repeat (5) @(posedge clk);
    @(negedge clk);
    vif.reset_n = 1'b1;
  end

`ifdef DUMP_SAIF
  initial begin
    $set_toggle_region(tb_pipe_top.dut);
    @(posedge vif.reset_n);
    $toggle_start;
  end
  final begin
    $toggle_stop;
    $toggle_report("aes.saif", 1.0e-12, "tb_pipe_top.dut");
  end
`endif

  initial begin
    uvm_config_db#(virtual aes_pipe_if)::set(null, "uvm_test_top*", "vif", vif);
    run_test();
  end
endmodule
