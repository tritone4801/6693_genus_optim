module closure_ple_tiny(input clk,input reset_n,input en,input [3:0] a,input [3:0] b,output reg [3:0] q,output [3:0] comb);
assign comb=(a ^ b) + 4'b0001;
always @(posedge clk or negedge reset_n) if (!reset_n) q<=4'b0000; else if(en) q<=a+b;
endmodule
