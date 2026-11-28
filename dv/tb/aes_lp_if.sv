// Power-control sideband of aes_lp_top (power-down request and observed state).
interface aes_lp_if (input logic clk);
  logic       pwr_down_req;
  logic [2:0] pwr_state;     // 0 ON, 1 ISO, 2 OFF, 3 UP, 4 REL (aes_pmu)
  logic       core_pwr_en, core_iso_en;
endinterface
