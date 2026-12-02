//======================================================================
// aes_axil_xbar.v
// 2 x 2 AXI4-Lite crossbar, 12-bit byte address, 32-bit data.
//   masters: 0 = CPU port, 1 = DMA register port
//   slaves : 0 = 0x000-0x3FF (AES registers)   1 = 0x400-0x41F (DMA registers)
//            any other address: DECERR from the crossbar (no slave access;
//            reads return 0)
//
// Per master, one write and one read in flight (AWREADY/WREADY/ARREADY stay low
// from acceptance until the response is taken). A write is forwarded once its
// AW and W are both buffered; AW and W may arrive in either order.
// Per slave, a write arbiter and a read arbiter, round robin between the
// masters. A grant holds the slave's write (read) channels until that
// transaction's response comes back, so responses need no ID routing. Different
// slaves serve different masters at the same time (master 0 -> slave 1 while
// master 1 -> slave 0).
// Every output is registered or a function of registered state only: no
// combinational path from any input to any output (READY included).
// Latency (no backpressure): AW+W accepted -> slave AWVALID/WVALID 3 cycles;
// slave B -> master BVALID 1 cycle (reads the same).
//======================================================================
`default_nettype none

module aes_axil_xbar (
  input  wire        clk,
  input  wire        rst_n,
  // masters, index i in bits [i*W +: W]
  input  wire [23:0] m_awaddr,  input  wire [1:0] m_awvalid, output wire [1:0] m_awready,
  input  wire [63:0] m_wdata,   input  wire [7:0] m_wstrb,   input  wire [1:0] m_wvalid,  output wire [1:0] m_wready,
  output wire [3:0]  m_bresp,   output wire [1:0] m_bvalid,  input  wire [1:0] m_bready,
  input  wire [23:0] m_araddr,  input  wire [1:0] m_arvalid, output wire [1:0] m_arready,
  output wire [63:0] m_rdata,   output wire [3:0] m_rresp,   output wire [1:0] m_rvalid,  input  wire [1:0] m_rready,
  // slaves, index j in bits [j*W +: W]
  output reg  [23:0] s_awaddr,  output reg  [1:0] s_awvalid, input  wire [1:0] s_awready,
  output reg  [63:0] s_wdata,   output reg  [7:0] s_wstrb,   output reg  [1:0] s_wvalid,  input  wire [1:0] s_wready,
  input  wire [3:0]  s_bresp,   input  wire [1:0] s_bvalid,  output reg  [1:0] s_bready,
  output reg  [23:0] s_araddr,  output reg  [1:0] s_arvalid, input  wire [1:0] s_arready,
  input  wire [63:0] s_rdata,   input  wire [3:0] s_rresp,   input  wire [1:0] s_rvalid,  output reg  [1:0] s_rready
);

  localparam [1:0] DECERR_T = 2'd2;
  localparam [2:0] W_IDLE = 3'd0, W_REQ = 3'd1, W_FWD = 3'd2, W_WAITB = 3'd3, W_RESP = 3'd4;
  localparam [1:0] R_IDLE = 2'd0, R_REQ = 2'd1, R_FWD = 2'd2, R_RESP = 2'd3;

  function [1:0] decode(input [11:0] a);
    decode = a[11:10] == 2'b00 ? 2'd0 : a[11:5] == 7'h20 ? 2'd1 : DECERR_T;
  endfunction

  // master-side state
  reg [2:0]  wst [0:1];
  reg        aw_have [0:1], w_have [0:1], aw_done [0:1], w_done [0:1];
  reg [11:0] aw_a [0:1];
  reg [31:0] w_d [0:1];
  reg [3:0]  w_s [0:1];
  reg [1:0]  wtgt [0:1], b_r [0:1];
  reg [1:0]  rst [0:1];
  reg        ar_done [0:1];
  reg [11:0] ar_a [0:1];
  reg [1:0]  rtgt [0:1], r_r [0:1];
  reg [31:0] r_d [0:1];
  // slave-side arbiters
  reg        wlock [0:1], wown [0:1], wlast [0:1];
  reg        rlock [0:1], rown [0:1], rlast [0:1];

  genvar g;
  generate for (g = 0; g < 2; g = g + 1) begin : g_m
    assign m_awready[g]       = wst[g] == W_IDLE && !aw_have[g];
    assign m_wready[g]        = wst[g] == W_IDLE && !w_have[g];
    assign m_bvalid[g]        = wst[g] == W_RESP;
    assign m_bresp[2*g +: 2]  = b_r[g];
    assign m_arready[g]       = rst[g] == R_IDLE;
    assign m_rvalid[g]        = rst[g] == R_RESP;
    assign m_rresp[2*g +: 2]  = r_r[g];
    assign m_rdata[32*g +: 32] = r_d[g];
  end endgenerate

  // slave-side outputs: from the owning master's buffers
  integer j;
  always @(*) begin
    for (j = 0; j < 2; j = j + 1) begin
      s_awvalid[j] = wlock[j] && wst[wown[j]] == W_FWD && !aw_done[wown[j]];
      s_wvalid[j]  = wlock[j] && wst[wown[j]] == W_FWD && !w_done[wown[j]];
      s_bready[j]  = wlock[j] && wst[wown[j]] == W_WAITB;
      s_awaddr[12*j +: 12] = aw_a[wown[j]];
      s_wdata[32*j +: 32]  = w_d[wown[j]];
      s_wstrb[4*j +: 4]    = w_s[wown[j]];
      s_arvalid[j] = rlock[j] && rst[rown[j]] == R_FWD && !ar_done[rown[j]];
      s_rready[j]  = rlock[j] && rst[rown[j]] == R_FWD && ar_done[rown[j]];
      s_araddr[12*j +: 12] = ar_a[rown[j]];
    end
  end

  // requests per slave
  wire [1:0] wreq0 = {wst[1] == W_REQ && wtgt[1] == 2'd0, wst[0] == W_REQ && wtgt[0] == 2'd0};
  wire [1:0] wreq1 = {wst[1] == W_REQ && wtgt[1] == 2'd1, wst[0] == W_REQ && wtgt[0] == 2'd1};
  wire [1:0] rreq0 = {rst[1] == R_REQ && rtgt[1] == 2'd0, rst[0] == R_REQ && rtgt[0] == 2'd0};
  wire [1:0] rreq1 = {rst[1] == R_REQ && rtgt[1] == 2'd1, rst[0] == R_REQ && rtgt[0] == 2'd1};

  // round robin: with both requesting, the master that was not served last wins
  function pick(input [1:0] req, input last);
    pick = req == 2'b11 ? !last : req[1];
  endfunction

  integer i;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      for (i = 0; i < 2; i = i + 1) begin
        wst[i] <= W_IDLE; aw_have[i] <= 1'b0; w_have[i] <= 1'b0; aw_done[i] <= 1'b0; w_done[i] <= 1'b0;
        aw_a[i] <= 12'h0; w_d[i] <= 32'h0; w_s[i] <= 4'h0; wtgt[i] <= 2'd0; b_r[i] <= 2'b00;
        rst[i] <= R_IDLE; ar_done[i] <= 1'b0; ar_a[i] <= 12'h0; rtgt[i] <= 2'd0; r_r[i] <= 2'b00; r_d[i] <= 32'h0;
        wlock[i] <= 1'b0; wown[i] <= 1'b0; wlast[i] <= 1'b0;
        rlock[i] <= 1'b0; rown[i] <= 1'b0; rlast[i] <= 1'b0;
      end
    end else begin
      // ---------------------------------------------------------- arbiters
      if (!wlock[0] && wreq0 != 2'b00) begin wlock[0] <= 1'b1; wown[0] <= pick(wreq0, wlast[0]); end
      if (!wlock[1] && wreq1 != 2'b00) begin wlock[1] <= 1'b1; wown[1] <= pick(wreq1, wlast[1]); end
      if (!rlock[0] && rreq0 != 2'b00) begin rlock[0] <= 1'b1; rown[0] <= pick(rreq0, rlast[0]); end
      if (!rlock[1] && rreq1 != 2'b00) begin rlock[1] <= 1'b1; rown[1] <= pick(rreq1, rlast[1]); end

      for (i = 0; i < 2; i = i + 1) begin
        // ---------------------------------------------------------- write path of master i
        case (wst[i])
          W_IDLE: begin
            if (m_awvalid[i] && m_awready[i]) begin aw_have[i] <= 1'b1; aw_a[i] <= m_awaddr[12*i +: 12]; end
            if (m_wvalid[i] && m_wready[i]) begin
              w_have[i] <= 1'b1; w_d[i] <= m_wdata[32*i +: 32]; w_s[i] <= m_wstrb[4*i +: 4];
            end
            if (aw_have[i] && w_have[i]) begin
              wtgt[i] <= decode(aw_a[i]);
              if (decode(aw_a[i]) == DECERR_T) begin b_r[i] <= 2'b11; wst[i] <= W_RESP; end
              else wst[i] <= W_REQ;
            end
          end
          W_REQ: if (wlock[wtgt[i][0]] && wown[wtgt[i][0]] == i[0]) begin
            wst[i] <= W_FWD; aw_done[i] <= 1'b0; w_done[i] <= 1'b0;
          end
          W_FWD: begin
            if (s_awvalid[wtgt[i][0]] && s_awready[wtgt[i][0]]) aw_done[i] <= 1'b1;
            if (s_wvalid[wtgt[i][0]] && s_wready[wtgt[i][0]])   w_done[i]  <= 1'b1;
            if ((aw_done[i] || (s_awvalid[wtgt[i][0]] && s_awready[wtgt[i][0]])) &&
                (w_done[i]  || (s_wvalid[wtgt[i][0]]  && s_wready[wtgt[i][0]])))
              wst[i] <= W_WAITB;
          end
          W_WAITB: if (s_bvalid[wtgt[i][0]]) begin
            b_r[i] <= s_bresp[2*wtgt[i][0] +: 2]; wst[i] <= W_RESP;
            wlock[wtgt[i][0]] <= 1'b0; wlast[wtgt[i][0]] <= i[0];
          end
          W_RESP: if (m_bready[i]) begin wst[i] <= W_IDLE; aw_have[i] <= 1'b0; w_have[i] <= 1'b0; end
          default: wst[i] <= W_IDLE;
        endcase

        // ---------------------------------------------------------- read path of master i
        case (rst[i])
          R_IDLE: if (m_arvalid[i]) begin
            ar_a[i] <= m_araddr[12*i +: 12];
            rtgt[i] <= decode(m_araddr[12*i +: 12]);
            if (decode(m_araddr[12*i +: 12]) == DECERR_T) begin
              r_r[i] <= 2'b11; r_d[i] <= 32'h0; rst[i] <= R_RESP;
            end else rst[i] <= R_REQ;
          end
          R_REQ: if (rlock[rtgt[i][0]] && rown[rtgt[i][0]] == i[0]) begin rst[i] <= R_FWD; ar_done[i] <= 1'b0; end
          R_FWD: begin
            if (s_arvalid[rtgt[i][0]] && s_arready[rtgt[i][0]]) ar_done[i] <= 1'b1;
            if (s_rready[rtgt[i][0]] && s_rvalid[rtgt[i][0]]) begin
              r_r[i] <= s_rresp[2*rtgt[i][0] +: 2]; r_d[i] <= s_rdata[32*rtgt[i][0] +: 32]; rst[i] <= R_RESP;
              rlock[rtgt[i][0]] <= 1'b0; rlast[rtgt[i][0]] <= i[0];
            end
          end
          R_RESP: if (m_rready[i]) rst[i] <= R_IDLE;
          default: rst[i] <= R_IDLE;
        endcase
      end
    end
  end

endmodule

`default_nettype wire
