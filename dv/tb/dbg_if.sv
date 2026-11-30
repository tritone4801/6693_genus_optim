// APB debug access port and AXI-Stream trace port of aes_axi4l_dbg (testbench side).
interface apb_if (input logic pclk);
  logic        psel, penable, pwrite;
  logic [7:0]  paddr;
  logic [31:0] pwdata, prdata;
  logic        pready, pslverr;
  clocking drv_cb @(posedge pclk);
    default input #1step output #1;
    output psel, penable, pwrite, paddr, pwdata;
    input  prdata, pready, pslverr;
  endclocking
  clocking mon_cb @(posedge pclk);
    default input #1step;
    input psel, penable, pwrite, paddr, pwdata, prdata, pready, pslverr;
  endclocking
endinterface

// Everything the debug reference model observes, sampled by one clocking block
// (tb_top drives these with continuous assignments from the bus interfaces).
interface dbg_obs_if (input logic clk);
  logic        aresetn;
  logic [9:0]  awaddr, araddr;
  logic [31:0] wdata, rdata, pwdata, prdata;
  logic [1:0]  bresp, rresp;
  logic        awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready;
  logic        psel, penable, pwrite, pslverr, pready;
  logic [7:0]  paddr;
  logic [63:0] tdata;
  logic        tvalid, tready, tlast;
  clocking cb @(posedge clk);
    default input #1step;
    input aresetn, awaddr, araddr, wdata, rdata, pwdata, prdata, bresp, rresp,
          awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready,
          psel, penable, pwrite, pslverr, pready, paddr, tdata, tvalid, tready, tlast;
  endclocking
endinterface

interface axis_if (input logic aclk);
  logic [63:0] tdata;
  logic        tvalid, tready, tlast;
  clocking drv_cb @(posedge aclk);
    default input #1step output #1;
    output tready;
  endclocking
  clocking mon_cb @(posedge aclk);
    default input #1step;
    input tdata, tvalid, tready, tlast;
  endclocking
endinterface
