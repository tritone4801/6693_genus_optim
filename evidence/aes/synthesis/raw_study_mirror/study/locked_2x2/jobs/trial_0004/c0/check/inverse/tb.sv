module av_target_leaf_check;
reg [31:0] word_i;
wire [31:0] original_word, candidate_word;
integer lane, value;
av_c0_original golden(.sboxw(word_i), .new_sboxw(original_word));
av_c0_candidate revised(.sboxw(word_i), .new_sboxw(candidate_word));
initial begin
 for(lane=0;lane<4;lane=lane+1) begin
  for(value=0;value<256;value=value+1) begin
   word_i = 32'h5aa59669;
   word_i[lane*8 +: 8] = value;
   #1;
   if ((^original_word === 1'bx) || (^candidate_word === 1'bx) || original_word !== candidate_word) begin
    $display("AV_TARGET_MISMATCH %0d %0d %h %h",lane,value,original_word,candidate_word);
    $fatal(1,"actual emitted target leaf mismatch or unknown output");
   end
   $display("AV_TARGET_VECTOR %0d %0d",lane,value);
  end
 end
 $display("AV_TARGET_COMPLETE 1024");
 $finish;
end
endmodule
