// Streaming interface of aes128_pipe: one (key, block) per cycle in, ciphertext out
// LATENCY cycles later. No backpressure.
interface aes_pipe_if (input logic clk);
  logic           reset_n;
  logic           in_valid;
  logic [127:0]   in_key, in_block;
  logic           out_valid;
  logic [127:0]   out_block;

`ifndef AES_DRV_SKEW
`define AES_DRV_SKEW 1
`endif
  clocking drv_cb @(posedge clk);
    default input #1step output #(`AES_DRV_SKEW);
    output in_valid, in_key, in_block;
  endclocking

  clocking mon_cb @(posedge clk);
    default input #1step;
    input reset_n, in_valid, in_key, in_block, out_valid, out_block;
  endclocking
endinterface
