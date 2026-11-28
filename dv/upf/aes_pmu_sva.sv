// Power-sequencing rules for aes_pmu (bound in simulation; JasperGold proves them in
// dv/upf/pmu_formal.tcl):  bind aes_pmu aes_pmu_sva u_pmu_sva (.*);
module aes_pmu_sva (
  input logic clk, reset_n, pwr_down_req,
  input logic core_pwr_en, core_iso_en, core_rst_n
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);

  // Isolation is on whenever the core is unpowered or in its power-up reset.
  a_iso_when_off:    assert property (!core_pwr_en |-> core_iso_en);
  a_iso_when_reset:  assert property (!core_rst_n |-> core_iso_en);
  // The core is held in reset while unpowered.
  a_reset_when_off:  assert property (!core_pwr_en |-> !core_rst_n);
  // Isolation goes on at least one cycle before the switch opens ...
  a_iso_before_off:  assert property ($fell(core_pwr_en) |-> $past(core_iso_en));
  // ... and comes off only after the core has been powered and out of reset for a cycle.
  a_on_before_deiso: assert property ($fell(core_iso_en) |-> $past(core_pwr_en) && $past(core_rst_n));
  // Supply settles for at least 4 cycles before the core reset is released.
  a_settle: assert property ($rose(core_rst_n) |-> $past(core_pwr_en, 4) && $past(core_pwr_en, 1));
  // A request is served: off within 2 cycles, back on within 8 cycles after release.
  a_down_live: assert property (pwr_down_req && !core_iso_en |-> ##[1:2] !core_pwr_en or ##[1:2] !pwr_down_req);
  a_up_live:   assert property ($fell(pwr_down_req) && !core_pwr_en |-> ##[1:8] !core_iso_en or ##[1:8] pwr_down_req);

  c_full_cycle: cover property (!core_pwr_en ##[1:$] !core_iso_en);
  c_req_during_up: cover property (core_pwr_en && !core_rst_n && pwr_down_req);
endmodule
