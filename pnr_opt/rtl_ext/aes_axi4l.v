//======================================================================
// aes_axi4l.v
// AXI4-Lite slave wrapper for the secworks AES top (aes.v).
//
// - 32-bit data, 10-bit byte address: word address awaddr[9:2] / araddr[9:2]
//   maps one-to-one onto aes.v's 8-bit register address (KEY0 = 0x040, ...).
//   Address bits [1:0] and AxPROT are ignored.
// - One-entry buffers on AW, W and AR. AW and W may arrive in either order or
//   together; the write is issued to aes.v once both are held.
// - aes.v has a single cs/we port: a held write and a held read are issued
//   one per cycle, alternating when both are waiting (no starvation).
// - Writes with WSTRB != 4'hF are not issued (aes.v has no byte enables) and
//   answer SLVERR; every other access answers OKAY (unmapped addresses behave
//   as in aes.v: writes ignored, reads return 0).
// - No combinational path from any AXI input to any AXI output: the READY
//   outputs depend only on the buffer and reset state, VALID/data outputs are registered.
// - Throughput: one write (or read) every 2 cycles; latency AW/W accepted ->
//   BVALID 2 cycles, AR accepted -> RVALID 2 cycles.
// - core_rst_n: extra reset for the AES core only (power-up sequencing in
//   aes_lp_top.v); the core is reset by aresetn OR core_rst_n. Tie to 1 if unused.
// - Reset: aresetn goes through a 2-flop synchronizer (asynchronous assert,
//   release on the second aclk edge), so the release reaching the ~3,000 reset
//   pins is a timed recovery path from a flop rather than an untimed port path.
//   READY is held low until the synchronized reset releases: a master may start
//   a transfer on the first edge after aresetn rises.
//======================================================================
`default_nettype none

module aes_axi4l (
  input  wire         aclk,
  input  wire         aresetn,
  input  wire         core_rst_n,
  // write address
  input  wire [9:0]   s_axi_awaddr,
  input  wire [2:0]   s_axi_awprot,
  input  wire         s_axi_awvalid,
  output wire         s_axi_awready,
  // write data
  input  wire [31:0]  s_axi_wdata,
  input  wire [3:0]   s_axi_wstrb,
  input  wire         s_axi_wvalid,
  output wire         s_axi_wready,
  // write response
  output wire [1:0]   s_axi_bresp,
  output wire         s_axi_bvalid,
  input  wire         s_axi_bready,
  // read address
  input  wire [9:0]   s_axi_araddr,
  input  wire [2:0]   s_axi_arprot,
  input  wire         s_axi_arvalid,
  output wire         s_axi_arready,
  // read data
  output wire [31:0]  s_axi_rdata,
  output wire [1:0]   s_axi_rresp,
  output wire         s_axi_rvalid,
  input  wire         s_axi_rready
);

  localparam [1:0] RESP_OKAY = 2'b00, RESP_SLVERR = 2'b10;

  // Channel buffers
  reg         aw_full;  reg [7:0]  aw_addr;
  reg         w_full;   reg [31:0] w_data;  reg [3:0] w_strb;
  reg         ar_full;  reg [7:0]  ar_addr;
  // Response registers
  reg         bvalid_r; reg [1:0]  bresp_r;
  reg         rvalid_r; reg [31:0] rdata_r;
  // Arbitration: 1 = the last access issued was a write
  reg         last_wr;

  // A held access can be issued when its response register is free this cycle.
  wire wr_req   = aw_full && w_full && (!bvalid_r || s_axi_bready);
  wire rd_req   = ar_full && (!rvalid_r || s_axi_rready);
  wire grant_wr = wr_req && (!rd_req || !last_wr);
  wire grant_rd = rd_req && (!wr_req ||  last_wr);
  wire full_strb = (w_strb == 4'hf);

  // Inner aes.v port (one access per cycle)
  wire        cs         = (grant_wr && full_strb) || grant_rd;
  wire        we         = grant_wr && full_strb;
  wire [7:0]  address    = grant_wr ? aw_addr : ar_addr;
  wire [31:0] write_data = w_data;
  wire [31:0] read_data;

  // Reset synchronizer: rst_n_s releases on the second aclk edge after aresetn rises.
  reg [1:0] rst_sync;
  always @(posedge aclk or negedge aresetn)
    if (!aresetn) rst_sync <= 2'b00;
    else          rst_sync <= {rst_sync[0], 1'b1};
  wire rst_n_s = rst_sync[1];

  assign s_axi_awready = !aw_full && rst_n_s;
  assign s_axi_wready  = !w_full  && rst_n_s;
  assign s_axi_arready = !ar_full && rst_n_s;
  assign s_axi_bvalid  = bvalid_r;
  assign s_axi_bresp   = bresp_r;
  assign s_axi_rvalid  = rvalid_r;
  assign s_axi_rdata   = rdata_r;
  assign s_axi_rresp   = RESP_OKAY;

  always @(posedge aclk or negedge rst_n_s) begin
    if (!rst_n_s) begin
      aw_full  <= 1'b0; aw_addr <= 8'h0;
      w_full   <= 1'b0; w_data  <= 32'h0; w_strb <= 4'h0;
      ar_full  <= 1'b0; ar_addr <= 8'h0;
      bvalid_r <= 1'b0; bresp_r <= RESP_OKAY;
      rvalid_r <= 1'b0; rdata_r <= 32'h0;
      last_wr  <= 1'b0;
    end else begin
      // Accept (READY = !full, so accept and issue never coincide on a channel)
      if (s_axi_awvalid && s_axi_awready) begin aw_full <= 1'b1; aw_addr <= s_axi_awaddr[9:2]; end
      if (s_axi_wvalid  && s_axi_wready)  begin w_full  <= 1'b1; w_data  <= s_axi_wdata; w_strb <= s_axi_wstrb; end
      if (s_axi_arvalid && s_axi_arready) begin ar_full <= 1'b1; ar_addr <= s_axi_araddr[9:2]; end

      // Write issue -> B
      if (grant_wr) begin
        aw_full  <= 1'b0;
        w_full   <= 1'b0;
        bvalid_r <= 1'b1;
        bresp_r  <= full_strb ? RESP_OKAY : RESP_SLVERR;
        last_wr  <= 1'b1;
      end else if (s_axi_bready) begin
        bvalid_r <= 1'b0;
      end

      // Read issue -> R (aes.v read_data is combinational in the access cycle)
      if (grant_rd) begin
        ar_full  <= 1'b0;
        rvalid_r <= 1'b1;
        rdata_r  <= read_data;
        last_wr  <= 1'b0;
      end else if (s_axi_rready) begin
        rvalid_r <= 1'b0;
      end
    end
  end

  aes u_aes (
    .clk       (aclk),
    .reset_n   (rst_n_s & core_rst_n),
    .cs        (cs),
    .we        (we),
    .address   (address),
    .write_data(write_data),
    .read_data (read_data)
  );

endmodule

`default_nettype wire
