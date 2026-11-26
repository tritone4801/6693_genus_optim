// Adapter for the pinned OpenTitan unmasked combinational Canright implementation.
module av_canright_inverse(input wire [7:0] data_i, output wire [7:0] data_o);
aes_sbox_canright leaf(.op_i(aes_pkg::CIPH_INV), .data_i(data_i), .data_o(data_o));
endmodule
