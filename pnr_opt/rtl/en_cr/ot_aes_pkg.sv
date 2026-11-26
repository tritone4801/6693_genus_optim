// Copyright lowRISC contributors. Apache-2.0; see retained LICENSE.
// Deterministic dependency projection from the pinned aes_pkg.sv.
package aes_pkg;
parameter int AES_OP_WIDTH             = 2;
typedef enum logic [AES_OP_WIDTH-1:0] {
  CIPH_FWD = 2'b01,
  CIPH_INV = 2'b10
} ciph_op_e;
function automatic logic [7:0] aes_mvm(
  logic [7:0] vec_b,
  logic [63:0] mat_a
);
  logic [7:0] vec_c;
  vec_c = '0;
  for (int i = 0; i < 8; i++) begin
    for (int j = 0; j < 8; j++) begin
      vec_c[i] = vec_c[i] ^ (mat_a[8*(7-j)+i] & vec_b[7-j]);
    end
  end
  return vec_c;
endfunction
endpackage
