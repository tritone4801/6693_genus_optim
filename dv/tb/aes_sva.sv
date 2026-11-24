// Assertions bound into the AES top (RTL only: uses aes.v internal nets).
//   bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
module aes_sva #(parameter int MAX_BUSY = 300) (
  input logic         clk, reset_n,
  input logic         cs, we,
  input logic [7:0]   address,
  input logic [31:0]  write_data, read_data,
  input logic         core_init, core_next, core_ready, core_valid, core_encdec,
  input logic [127:0] core_result
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);

  // Bus: control and address never X/Z out of reset.
  a_bus_known:   assert property (!$isunknown({cs, we}));
  a_addr_known:  assert property (cs |-> !$isunknown({we, address}));
  a_wdata_known: assert property (cs && we |-> !$isunknown(write_data));

  // Unmapped and write-only addresses read as zero.
  a_unmapped_zero: assert property (
    cs && !we && !(address inside {[8'h00:8'h02], 8'h08, 8'h09, [8'h30:8'h33]}) |-> read_data == 32'h0);

  // An idle core accepts init/next: ready and valid drop the next cycle.
  a_start: assert property ((core_init || core_next) && core_ready |=> !core_ready && !core_valid);

  // Every operation finishes: once busy, ready returns within MAX_BUSY cycles.
  a_finishes: assert property ($fell(core_ready) |-> ##[1:MAX_BUSY] core_ready);

  // valid only while idle.
  a_valid_ready:   assert property (core_valid |-> core_ready);

  // Finding (first run): aes_core.result is a combinational mux on the live
  // CONFIG.encdec bit, and result_valid is not cleared when CONFIG changes. So the
  // result only holds while valid AND the direction is unchanged; switching
  // direction after an operation changes RESULT while STATUS.valid still reads 1.
  a_result_stable: assert property (core_valid && $past(core_valid) && $stable(core_encdec) |-> $stable(core_result));
  c_result_changes_while_valid: cover property (core_valid && $past(core_valid) && !$stable(core_result));

  // Interesting scenarios worth seeing in coverage.
  c_init:           cover property (core_init && core_ready);
  c_next:           cover property (core_next && core_ready);
  c_cmd_while_busy: cover property ((core_init || core_next) && !core_ready);
  c_back_to_back:   cover property (core_valid ##[1:20] (core_next && core_ready));
endmodule
