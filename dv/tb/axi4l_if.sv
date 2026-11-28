// AXI4-Lite master-side interface for aes_axi4l (32-bit data, 10-bit byte address).
interface axi4l_if (input logic aclk, input logic aresetn);
  logic [9:0]  awaddr;  logic [2:0] awprot; logic awvalid, awready;
  logic [31:0] wdata;   logic [3:0] wstrb;  logic wvalid,  wready;
  logic [1:0]  bresp;   logic bvalid, bready;
  logic [9:0]  araddr;  logic [2:0] arprot; logic arvalid, arready;
  logic [31:0] rdata;   logic [1:0] rresp;  logic rvalid,  rready;

`ifndef AES_DRV_SKEW
`define AES_DRV_SKEW 1
`endif
  clocking drv_cb @(posedge aclk);
    default input #1step output #(`AES_DRV_SKEW);
    output awaddr, awprot, awvalid, wdata, wstrb, wvalid, bready, araddr, arprot, arvalid, rready;
    input  awready, wready, bresp, bvalid, arready, rdata, rresp, rvalid;
  endclocking

  clocking mon_cb @(posedge aclk);
    default input #1step;
    input aresetn, awaddr, awvalid, awready, wdata, wstrb, wvalid, wready, bresp, bvalid, bready,
          araddr, arvalid, arready, rdata, rresp, rvalid, rready;
  endclocking
endinterface
