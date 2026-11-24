`default_nettype wire   // the secworks RTL leaves `default_nettype none in effect
// JasperGold properties for the AES top (inputs unconstrained: any bus traffic, any time).
//  1. Unreachable encodings: justify excluding the case `default` branches that
//     simulation cannot hit (coverage closure).
//  2. Bug AES-1: aes_core accepts commands only when idle, but forwards init/next
//     to key_mem / enc_block / dec_block regardless of its state.

module aes_core_props (
  input logic       clk, reset_n,
  input logic [1:0] aes_core_ctrl_reg,
  input logic       init, next, encdec
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);
  localparam logic [1:0] CTRL_IDLE = 2'h0, CTRL_INIT = 2'h1, CTRL_NEXT = 2'h2;

  // (1) aes_core.v:331 default arm: state 2'h3 is never reached.
  a_core_state_legal: assert property (aes_core_ctrl_reg != 2'h3);

  // (2) AES-1, design-intent check: a command reaches the datapath only while idle.
  a_init_only_when_idle: assert property (init |-> aes_core_ctrl_reg == CTRL_IDLE);
  a_next_only_when_idle: assert property (next |-> aes_core_ctrl_reg == CTRL_IDLE);
  c_init_during_next: cover property (init && aes_core_ctrl_reg == CTRL_NEXT);
  c_next_during_init: cover property (next && aes_core_ctrl_reg == CTRL_INIT);
endmodule

module aes_key_mem_props (
  input logic       clk, reset_n,
  input logic [2:0] key_mem_ctrl_reg
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);
  // aes_key_mem.v:424 default arm: states 4..7 are never reached.
  a_keymem_state_legal: assert property (key_mem_ctrl_reg <= 3'h3);
endmodule

module aes_round_props (
  input logic       clk, reset_n,
  input logic [2:0] update_type
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);
  // aes_encipher_block.v:341 / aes_decipher_block.v:386 default arm: update_type 5..7 never occur.
  a_update_type_legal: assert property (update_type <= 3'h4);
endmodule

bind aes_core           aes_core_props     u_core_props  (.*);
bind aes_key_mem        aes_key_mem_props  u_keymem_props(.*);
bind aes_encipher_block aes_round_props    u_enc_props   (.*);
bind aes_decipher_block aes_round_props    u_dec_props   (.*);
