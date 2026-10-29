`timescale 1ns/1ps
// Exercise the actual generated core's combinational round network. No clock
// edge or reset/legal-reachable-state assumption constrains these operands.
module tb_sha256_r9_2_arithmetic;
  candidate_sha256 dut(.clk(1'b0),.reset_n(1'b1),.cs(1'b0),.we(1'b0),
    .address(8'b0),.write_data(32'b0),.read_data(),.error());
  reg [351:0] vectors[0:6677];
  reg [351:0] v;
  integer i;
  initial begin
    $readmemh("arithmetic_vectors.mem",vectors);
    force dut.core.state_update=1'b1;
    force dut.core.state_init=1'b0;
    for(i=0;i<6678;i=i+1) begin
      v=vectors[i];
      force dut.core.h_reg=v[351:320];
      force dut.core.round_sum1=v[319:288];
      force dut.core.round_ch=v[287:256];
      force dut.core.w_data=v[255:224];
      force dut.core.k_data=v[223:192];
      force dut.core.round_sum0=v[191:160];
      force dut.core.round_maj=v[159:128];
      force dut.core.d_reg=v[127:96];
      // csa_t1 retains the original separate T2 network; its two independent
      // operands are supplied through T2. Fused variants consume sum0/maj above.
`ifdef R9_2_T1_ONLY
      force dut.core.t2=v[191:160]+v[159:128];
`endif
      #2;
      if({dut.core.t1,dut.core.a_new,dut.core.e_new} !== v[95:0]) begin
        $display("ARITH_MISMATCH sample=%0d expected=%h actual=%h",i+1,v[95:0],{dut.core.t1,dut.core.a_new,dut.core.e_new});
        $fatal(1,"Generated round arithmetic mismatch");
      end
    end
    $display("ARITH_PASS samples=6678 directed=678 random=6000");
    $finish;
  end
  initial begin #100000; $fatal(1,"Arithmetic watchdog"); end
endmodule
