// Bus interface of the secworks AES top: single-cycle cs/we access,
// combinational read_data during the access cycle.
interface aes_if (input logic clk);
  logic        reset_n;
  logic        cs;
  logic        we;
  logic [7:0]  address;
  logic [31:0] write_data;
  logic [31:0] read_data;

  // Driver: outputs change 1 ns after the edge; read_data is sampled at the
  // end of the access cycle (#1step before the next edge).
  clocking drv_cb @(posedge clk);
    default input #1step output #1;
    output cs, we, address, write_data;
    input  read_data;
  endclocking

  clocking mon_cb @(posedge clk);
    default input #1step;
    input reset_n, cs, we, address, write_data, read_data;
  endclocking
endinterface
