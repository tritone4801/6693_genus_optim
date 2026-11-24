`timescale 1ns/1ps
module tb_top;
  import uvm_pkg::*;
  import aes_pkg::*;

  parameter real CLK_PERIOD_NS = 10.0;
  logic clk = 0;
  always #(CLK_PERIOD_NS / 2) clk = ~clk;

  aes_if vif (clk);

  aes dut (
    .clk(clk), .reset_n(vif.reset_n), .cs(vif.cs), .we(vif.we),
    .address(vif.address), .write_data(vif.write_data), .read_data(vif.read_data));

`ifndef GATE_LEVEL
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
`endif

  initial begin
    vif.reset_n = 1'b0;
    repeat (5) @(posedge clk);
    vif.reset_n <= 1'b1;
  end

  initial begin
    uvm_config_db#(virtual aes_if)::set(null, "uvm_test_top*", "vif", vif);
    run_test();
  end
endmodule
