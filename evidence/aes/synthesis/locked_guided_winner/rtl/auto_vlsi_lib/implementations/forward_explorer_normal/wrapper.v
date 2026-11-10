module av_explorer_normal(input wire [7:0] data_i, output wire [7:0] data_o);
AES_SBox_GF_2_2_2_PolyNormMixBasis_361 leaf(.in(data_i), .out(data_o));
endmodule
