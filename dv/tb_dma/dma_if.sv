// CPU port of aes_dma_sys (AXI4-Lite, testbench = master)
interface axil12_if (input logic clk);
  logic [11:0] awaddr, araddr;
  logic [31:0] wdata, rdata;
  logic [3:0]  wstrb;
  logic [1:0]  bresp, rresp;
  logic        awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready;
  clocking cb @(posedge clk);
    default input #1step output #1;
    output awaddr, awvalid, wdata, wstrb, wvalid, bready, araddr, arvalid, rready;
    input  awready, wready, bvalid, bresp, arready, rvalid, rdata, rresp;
  endclocking
endinterface

// Memory port of aes_dma_sys (AXI4, testbench = slave)
interface axi4_mem_if (input logic clk);
  logic [31:0] awaddr, araddr, wdata, rdata;
  logic [7:0]  awlen, arlen;
  logic [2:0]  awsize, arsize;
  logic [1:0]  awburst, arburst, bresp, rresp;
  logic [3:0]  wstrb;
  logic        awvalid, awready, wvalid, wready, wlast, bvalid, bready;
  logic        arvalid, arready, rvalid, rready, rlast;
  clocking cb @(posedge clk);
    default input #1step output #1;
    input  awaddr, awlen, awsize, awburst, awvalid, wdata, wstrb, wlast, wvalid, bready,
           araddr, arlen, arsize, arburst, arvalid, rready;
    output awready, wready, bvalid, bresp, arready, rvalid, rdata, rresp, rlast;
  endclocking
endinterface

// Reset and interrupt
interface dma_ctl_if (input logic clk);
  logic aresetn, irq, busy;   // busy: DMA STATUS.busy, observed
endinterface
