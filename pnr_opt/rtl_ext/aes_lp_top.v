//======================================================================
// aes_lp_top.v
// AES behind the AXI4-Lite wrapper, with the AES core in a switchable power
// domain (power intent: dv/upf/aes_lp_top.upf).
//
//   PD_AON  : aes_axi4l (AXI buffers, response registers) + aes_pmu  - always on
//   PD_CORE : aes_axi4l/u_aes (registers, key memory, datapath)     - switchable
//
// The core's only output into the always-on domain, read_data, is isolated
// (clamped to 0) while the core is off. There is no retention: power-down loses
// the key and state, and software must re-initialize after power-up.
//
// Power sequence (sideband request from an SoC power controller):
//   ON --pwr_down_req--> ISO (isolate) --> OFF (switch open)
//   OFF --!pwr_down_req--> UP (switch closed, core reset held, PWR_UP_CYCLES for
//   the supply to settle) --> REL (release core reset) --> ON (remove isolation)
// Each step lasts at least one cycle, so isolation is always on before the
// supply goes away and stays on until the core is powered and out of reset.
//======================================================================
`default_nettype none

module aes_pmu #(parameter PWR_UP_CYCLES = 4) (
  input  wire clk,
  input  wire reset_n,
  input  wire pwr_down_req,
  output wire core_pwr_en,     // power switch enable (1 = core supply on)
  output wire core_iso_en,     // isolation enable (1 = clamp core outputs)
  output wire core_rst_n,      // core reset (ANDed with the system reset)
  output wire [2:0] pwr_state
);
  localparam [2:0] S_ON = 3'd0, S_ISO = 3'd1, S_OFF = 3'd2, S_UP = 3'd3, S_REL = 3'd4;
  reg [2:0] state;
  reg [3:0] cnt;

  always @(posedge clk or negedge reset_n) begin
    if (!reset_n) begin
      state <= S_ON; cnt <= 4'd0;
    end else begin
      case (state)
        S_ON:  if (pwr_down_req) state <= S_ISO;
        S_ISO: state <= S_OFF;
        S_OFF: if (!pwr_down_req) begin state <= S_UP; cnt <= 4'd0; end
        S_UP:  if (cnt == PWR_UP_CYCLES - 1) state <= S_REL; else cnt <= cnt + 4'd1;
        S_REL: state <= S_ON;
        default: state <= S_ON;
      endcase
    end
  end

  assign core_pwr_en = (state != S_OFF);
  assign core_iso_en = (state != S_ON);
  assign core_rst_n  = (state != S_UP) && (state != S_OFF);
  assign pwr_state   = state;
endmodule

module aes_lp_top (
  input  wire         aclk,
  input  wire         aresetn,
  input  wire         pwr_down_req,
  output wire [2:0]   pwr_state,
  output wire         core_pwr_en,
  output wire         core_iso_en,
  input  wire [9:0]   s_axi_awaddr,
  input  wire [2:0]   s_axi_awprot,
  input  wire         s_axi_awvalid,
  output wire         s_axi_awready,
  input  wire [31:0]  s_axi_wdata,
  input  wire [3:0]   s_axi_wstrb,
  input  wire         s_axi_wvalid,
  output wire         s_axi_wready,
  output wire [1:0]   s_axi_bresp,
  output wire         s_axi_bvalid,
  input  wire         s_axi_bready,
  input  wire [9:0]   s_axi_araddr,
  input  wire [2:0]   s_axi_arprot,
  input  wire         s_axi_arvalid,
  output wire         s_axi_arready,
  output wire [31:0]  s_axi_rdata,
  output wire [1:0]   s_axi_rresp,
  output wire         s_axi_rvalid,
  input  wire         s_axi_rready
);
  wire core_rst_n;

  aes_pmu u_pmu (
    .clk(aclk), .reset_n(aresetn), .pwr_down_req(pwr_down_req),
    .core_pwr_en(core_pwr_en), .core_iso_en(core_iso_en), .core_rst_n(core_rst_n), .pwr_state(pwr_state));

  aes_axi4l u_axi (
    .aclk(aclk), .aresetn(aresetn), .core_rst_n(core_rst_n),
    .s_axi_awaddr(s_axi_awaddr), .s_axi_awprot(s_axi_awprot), .s_axi_awvalid(s_axi_awvalid), .s_axi_awready(s_axi_awready),
    .s_axi_wdata(s_axi_wdata), .s_axi_wstrb(s_axi_wstrb), .s_axi_wvalid(s_axi_wvalid), .s_axi_wready(s_axi_wready),
    .s_axi_bresp(s_axi_bresp), .s_axi_bvalid(s_axi_bvalid), .s_axi_bready(s_axi_bready),
    .s_axi_araddr(s_axi_araddr), .s_axi_arprot(s_axi_arprot), .s_axi_arvalid(s_axi_arvalid), .s_axi_arready(s_axi_arready),
    .s_axi_rdata(s_axi_rdata), .s_axi_rresp(s_axi_rresp), .s_axi_rvalid(s_axi_rvalid), .s_axi_rready(s_axi_rready));
endmodule

`default_nettype wire
