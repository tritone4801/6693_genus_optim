//======================================================================
// aes128_pipe.v
// Fully unrolled AES-128 encryptor: one block per cycle, a new key with every
// block (key expansion runs in a parallel pipeline), fixed latency.
//
//   stage 0      input register (in_valid, in_key, in_block)
//   stage 1      round 0: S = block ^ key            K = expand(key, rcon 1)
//   stage 2..10  rounds 1..9: S = MixColumns(ShiftRows(SubBytes(S))) ^ K
//                                                  K = expand(K, rcon r+1)
//   stage 11     round 10: S = ShiftRows(SubBytes(S)) ^ K   -> out_block
//
// Round key r is computed one stage ahead of the round that uses it, so a stage
// is one S-box layer plus either MixColumns+AddRoundKey or the 4-word XOR chain
// of the key schedule, never both in series.
// Latency: out_valid = in_valid delayed by LATENCY = 12 cycles. No backpressure:
// a block accepted is a block delivered LATENCY cycles later.
//
// S-boxes come from the design tree's aes_sbox module (4 S-boxes per 32-bit
// word): 16 per round + 4 per key-expansion step = 200 in total, so the S-box
// implementation dominates area and power. Only the valid bits are reset; the
// data registers load only on a valid stage (an enable, used by clock gating).
//
// Reset: reset_n is sampled by a 2-flop synchronizer and clears the valid chain
// synchronously, so assertion and release both take effect RST_SYNC = 2 cycles after
// reset_n is sampled, and no register changes off the clock edge. (With an asynchronous
// clear of v, a reset asserted during traffic moved the stage load enables at an
// arbitrary time, inside the setup/hold window of the data registers at slow corners.)
// The clock must run for a reset to take effect.
//======================================================================
`default_nettype none

module aes128_pipe (
  input  wire           clk,
  input  wire           reset_n,
  input  wire           in_valid,
  input  wire [127 : 0] in_key,
  input  wire [127 : 0] in_block,
  output wire           out_valid,
  output wire [127 : 0] out_block
);

  localparam LATENCY = 12;

  //----------------------------------------------------------------
  // GF(2^8) and round helpers (byte 0 = bits [127:120], column c = word c).
  //----------------------------------------------------------------
  function [7 : 0] gm2(input [7 : 0] b);
    gm2 = {b[6 : 0], 1'b0} ^ (8'h1b & {8{b[7]}});
  endfunction

  function [7 : 0] gm3(input [7 : 0] b);
    gm3 = gm2(b) ^ b;
  endfunction

  function [31 : 0] mixw(input [31 : 0] w);
    reg [7 : 0] b0, b1, b2, b3;
    begin
      b0 = w[31 : 24]; b1 = w[23 : 16]; b2 = w[15 : 8]; b3 = w[7 : 0];
      mixw = {gm2(b0) ^ gm3(b1) ^ b2 ^ b3,
              b0 ^ gm2(b1) ^ gm3(b2) ^ b3,
              b0 ^ b1 ^ gm2(b2) ^ gm3(b3),
              gm3(b0) ^ b1 ^ b2 ^ gm2(b3)};
    end
  endfunction

  function [127 : 0] mixcolumns(input [127 : 0] d);
    mixcolumns = {mixw(d[127 : 96]), mixw(d[95 : 64]), mixw(d[63 : 32]), mixw(d[31 : 0])};
  endfunction

  function [127 : 0] shiftrows(input [127 : 0] d);
    reg [31 : 0] w0, w1, w2, w3;
    begin
      w0 = d[127 : 96]; w1 = d[95 : 64]; w2 = d[63 : 32]; w3 = d[31 : 0];
      shiftrows = {w0[31 : 24], w1[23 : 16], w2[15 : 8], w3[7 : 0],
                   w1[31 : 24], w2[23 : 16], w3[15 : 8], w0[7 : 0],
                   w2[31 : 24], w3[23 : 16], w0[15 : 8], w1[7 : 0],
                   w3[31 : 24], w0[23 : 16], w1[15 : 8], w2[7 : 0]};
    end
  endfunction

  function [7 : 0] rcon(input integer r);   // round constant for round key r (1..10)
    case (r)
      1: rcon = 8'h01; 2: rcon = 8'h02; 3: rcon = 8'h04; 4: rcon = 8'h08; 5: rcon = 8'h10;
      6: rcon = 8'h20; 7: rcon = 8'h40; 8: rcon = 8'h80; 9: rcon = 8'h1b; default: rcon = 8'h36;
    endcase
  endfunction

  //----------------------------------------------------------------
  // Pipeline registers. st[i]/rk[i]/v[i] are the outputs of stage i.
  //   stage 0: st = block, rk = key (raw inputs)
  //   stage i (1..10): st = state after round i-1, rk = round key i
  //   stage 11: st = ciphertext
  // Next-state values come from the generate blocks below as slices of the
  // st_nx / rk_nx buses; one always block updates every stage.
  //----------------------------------------------------------------
  reg [LATENCY - 1 : 0] v;
  reg  [127 : 0] st [0 : LATENCY - 1];
  reg  [127 : 0] rk [0 : LATENCY - 2];
  wire [128 * LATENCY - 1 : 0]       st_nx;   // slice i: next st[i] (i = 1..11)
  wire [128 * (LATENCY - 1) - 1 : 0] rk_nx;   // slice i: next rk[i] (i = 1..10)

  // Reset synchronizer (no asynchronous clear): rst_sync[1] is reset_n two edges late.
  reg [1 : 0] rst_sync;
  always @(posedge clk) rst_sync <= {rst_sync[0], reset_n};

  always @(posedge clk) begin
    if (!rst_sync[1]) v <= {LATENCY{1'b0}};
    else              v <= {v[LATENCY - 2 : 0], in_valid};
  end

  integer s;
  always @(posedge clk) begin
    if (in_valid) begin st[0] <= in_block; rk[0] <= in_key; end
    for (s = 1; s < LATENCY; s = s + 1)
      if (v[s - 1]) st[s] <= st_nx[128 * s +: 128];
    for (s = 1; s < LATENCY - 1; s = s + 1)
      if (v[s - 1]) rk[s] <= rk_nx[128 * s +: 128];
  end

  assign st_nx[127 : 0] = 128'h0;   // slice 0 unused
  assign rk_nx[127 : 0] = 128'h0;

  genvar i, c;
  generate
    // Key schedule: stage i (1..10) turns round key i-1 into round key i.
    for (i = 1; i <= 10; i = i + 1) begin : g_key
      wire [31 : 0] w0 = rk[i - 1][127 : 96];
      wire [31 : 0] w1 = rk[i - 1][95 : 64];
      wire [31 : 0] w2 = rk[i - 1][63 : 32];
      wire [31 : 0] w3 = rk[i - 1][31 : 0];
      wire [31 : 0] sub;
      aes_sbox u_ksbox (.sboxw({w3[23 : 0], w3[31 : 24]}), .new_sboxw(sub));   // SubWord(RotWord(w3))
      wire [31 : 0] n0 = w0 ^ sub ^ {rcon(i), 24'h0};
      wire [31 : 0] n1 = w1 ^ n0;
      wire [31 : 0] n2 = w2 ^ n1;
      wire [31 : 0] n3 = w3 ^ n2;
      assign rk_nx[128 * i +: 128] = {n0, n1, n2, n3};
    end

    // Stage 1: round 0 (AddRoundKey with the cipher key)
    assign st_nx[128 +: 128] = st[0] ^ rk[0];

    // Stages 2..11: rounds 1..10, round r uses rk[r] (computed in stage r)
    for (i = 2; i <= 11; i = i + 1) begin : g_round
      wire [127 : 0] sb;
      for (c = 0; c < 4; c = c + 1) begin : g_sbox
        aes_sbox u_sbox (.sboxw(st[i - 1][127 - 32 * c -: 32]), .new_sboxw(sb[127 - 32 * c -: 32]));
      end
      wire [127 : 0] sr = shiftrows(sb);
      if (i == 11) begin : g_final
        assign st_nx[128 * i +: 128] = sr ^ rk[i - 1];
      end else begin : g_mid
        assign st_nx[128 * i +: 128] = mixcolumns(sr) ^ rk[i - 1];
      end
    end
  endgenerate

  assign out_valid = v[LATENCY - 1];
  assign out_block = st[LATENCY - 1];

endmodule

`default_nettype wire
