// Port-level checks for aes128_pipe (ports only, so they also run on the gate-level
// netlist):  bind aes128_pipe aes_pipe_sva #(.LATENCY(12)) u_sva (.*);
module aes_pipe_sva #(parameter int LATENCY = 12) (
  input logic         clk, reset_n,
  input logic         in_valid,
  input logic [127:0] in_key, in_block,
  input logic         out_valid,
  input logic [127:0] out_block
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);

  // Cycles since reset release (saturating): the latency check needs LATENCY
  // cycles of history inside the same reset period.
  int unsigned since_reset;
  always_ff @(posedge clk or negedge reset_n)
    if (!reset_n) since_reset <= 0;
    else if (since_reset < LATENCY + 1) since_reset <= since_reset + 1;

  // Fixed latency, nothing created or dropped.
  a_latency: assert property (since_reset >= LATENCY |-> out_valid == $past(in_valid, LATENCY));
  // A reset empties the pipeline: no output until a block has had LATENCY cycles.
  a_empty_after_reset: assert property (since_reset < LATENCY |-> !out_valid);
  a_valid_known: assert property (!$isunknown(out_valid));
  a_data_known:  assert property (out_valid |-> !$isunknown(out_block));

  c_back_to_back: cover property (in_valid [*16]);
  c_full_pipe:    cover property (in_valid [*LATENCY] ##1 out_valid);
  c_bubble:       cover property (in_valid ##1 !in_valid ##1 in_valid);
endmodule
