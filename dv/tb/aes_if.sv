// Bus interface of the secworks AES top: single-cycle cs/we access,
// combinational read_data during the access cycle.
interface aes_if (input logic clk);
  logic        reset_n;
  logic        cs;
  logic        we;
  logic [7:0]  address;
  logic [31:0] write_data;
  logic [31:0] read_data;

  // Driver: outputs change AES_DRV_SKEW ns after the edge (1 ns for RTL at 10 ns;
  // gate-level at 1 ns uses 0.3, inside the IO-latency-shifted STA input window, see run.sh);
  // read_data is sampled at the end of the access cycle (#1step before the next edge).
`ifndef AES_DRV_SKEW
`define AES_DRV_SKEW 1
`endif
  clocking drv_cb @(posedge clk);
    default input #1step output #(`AES_DRV_SKEW);
    output cs, we, address, write_data;
    input  read_data;
  endclocking

  clocking mon_cb @(posedge clk);
    default input #1step;
    input reset_n, cs, we, address, write_data, read_data;
  endclocking
endinterface
