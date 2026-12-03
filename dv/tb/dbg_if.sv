// APB debug access port and AXI-Stream trace port of aes_axi4l_dbg (testbench side).
// Driver outputs change AES_DRV_SKEW ns after the edge (as aes_if/axi4l_if: 1 ns for RTL,
// set below the 1 ns period for gate-level runs).
`ifndef AES_DRV_SKEW
`define AES_DRV_SKEW 1
`endif
interface apb_if (input logic pclk);
  logic        psel, penable, pwrite;
  logic [7:0]  paddr;
  logic [31:0] pwdata, prdata;
  logic        pready, pslverr;
  clocking drv_cb @(posedge pclk);
    default input #1step output #(`AES_DRV_SKEW);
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
  logic        freeze_trace, freeze_cnt;   // cross-trigger hooks (0 in aes_axi4l_dbg)
  clocking cb @(posedge clk);
    default input #1step;
    input aresetn, awaddr, araddr, wdata, rdata, pwdata, prdata, bresp, rresp,
          awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready,
          psel, penable, pwrite, pslverr, pready, paddr, tdata, tvalid, tready, tlast,
          freeze_trace, freeze_cnt;
  endclocking
endinterface

interface axis_if (input logic aclk);
  logic [63:0] tdata;
  logic        tvalid, tready, tlast;
  clocking drv_cb @(posedge aclk);
    default input #1step output #(`AES_DRV_SKEW);
    output tready;
  endclocking
  clocking mon_cb @(posedge aclk);
    default input #1step;
    input tdata, tvalid, tready, tlast;
  endclocking
endinterface

// JTAG port of aes_axi4l_jtag (TCK comes from tb_top). The driver changes TMS/TDI
// on the falling edge and samples TDO on the rising edge, as a JTAG probe does.
interface jtag_if (input logic tck);
  logic trst_n, tms, tdi, tdo, tdo_en;
endinterface

// Debug bus behind the arbiter of aes_axi4l_jtag (observed only) and the
// cross-trigger pins.
interface dbgbus_if (input logic clk);
  logic        psel, penable, pwrite, pready, pslverr;
  logic [7:0]  paddr;
  logic [31:0] pwdata, prdata;
  logic [1:0]  gnt;
  logic        cti_trig_in, cti_trig_out, dbg_irq;
  logic [3:0]  trig_out;
  clocking cb @(posedge clk);
    default input #1step;
    input psel, penable, pwrite, pready, pslverr, paddr, pwdata, prdata, gnt,
          cti_trig_out, dbg_irq, trig_out;
  endclocking
endinterface
