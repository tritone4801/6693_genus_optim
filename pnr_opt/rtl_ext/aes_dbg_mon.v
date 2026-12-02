//======================================================================
// aes_dbg_mon.v
// Passive debug monitor for the AES AXI4-Lite slave (aes_axi4l.v): performance
// counters, a bus-transaction trace FIFO, an APB debug access port and an
// AXI-Stream trace output.
//
// Observation: the five AXI4-Lite channels at the slave's ports. The slave buffers
// one AW, one W and one AR, and can accept the next AW/W (AR) while the previous
// write's B (read's R) is still held by backpressure, so up to two writes and two
// reads are in flight. The monitor keeps the AW/W half that arrived first in a
// one-entry latch, and the paired write {address, data[15:0]} (read address) in a
// two-entry queue that B (R) pops in order.
//
// Trace entry (64 bits), recorded when B or R completes (both may complete in
// the same cycle: the write entry goes first):
//   [63:32] timestamp (free-running cycle count since reset)
//   [31]    kind: 1 = write, 0 = read
//   [30:29] response (BRESP / RRESP)
//   [28:24] 0
//   [23:16] word address (AxADDR[9:2])
//   [15:0]  data[15:0] (WDATA for writes, RDATA for reads)
// The FIFO holds DEPTH entries. When it is full, new entries are dropped and
// TRACE_OVF counts them. Entries leave the FIFO either by an APB read of
// TRACE_HI or on the AXI-Stream port.
//
// APB debug registers (paddr[7:2] word address; pready is always 1, pslverr
// for unmapped addresses):
//   0x00 ID         RO  32'hAE5D_0001
//   0x04 CTRL       RW  [0] trace_en [1] stream_en [2] cnt_en [3] trig_en
//                   W1  [8] cnt_clr  [9] trace_clr (self-clearing, read 0)
//   0x08 TRIG       RW  [7:0] word address [8] kind (1 = write) for the trigger
//   0x0C STATUS     RO  [4:0] FIFO level [8] triggered [9] full [10] empty
//                       [11] stream beat pending (TVALID held without TREADY)
//   0x10 TRACE_OVF  RO  entries dropped while full
//   0x14 TRACE_LO   RO  head entry [31:0] (no side effect)
//   0x18 TRACE_HI   RO  head entry [63:32]; reading it pops the head when
//                       stream_en = 0 and no stream beat is pending
//   0x20..0x3C CNT0..CNT7 RO, 32-bit wrapping, counting while cnt_en:
//     CNT0 cycles            CNT1 write transfers (B)   CNT2 read transfers (R)
//     CNT3 SLVERR responses  CNT4 AW or W stall cycles  CNT5 AR stall cycles
//     CNT6 B or R backpressure cycles (VALID && !READY)
//     CNT7 operations started (write to CTRL, word 0x08, with WDATA[1:0] != 0),
//          counted when the write's AW and W have both been accepted
// Trigger: with trig_en, capture starts with the first completed transaction
// whose address and kind match TRIG (that transaction is recorded). STATUS.triggered
// stays set until trace_clr. With trig_en = 0 every transaction is captured.
//
// AXI-Stream: m_axis_tdata = head entry, TVALID = !empty while stream_en.
// AXI-Stream rule: once TVALID is high, TVALID and TDATA hold until TREADY.
// So a pending beat (TVALID && !TREADY) stays valid even if software clears
// stream_en, an APB TRACE_HI read does not pop it, and trace_clr keeps it
// (the FIFO is cleared down to that one entry). TLAST marks the last entry
// currently in the FIFO.
//
// Cross-trigger hooks (aes_cti.v in aes_axi4l_jtag.v; tied off in aes_axi4l_dbg.v):
//   freeze_trace = 1: no new trace entries are captured (the FIFO, the stream port
//                     and the trigger state work as before)
//   freeze_cnt   = 1: the counters hold
//   trig_hit   : a completed transaction matches TRIG while trace_en && trig_en
//   trace_full : the FIFO is full
//   resp_err   : a B or R handshake with SLVERR in this cycle
//======================================================================
`default_nettype none

module aes_dbg_mon #(
  parameter integer DEPTH = 16,   // power of two, >= 2
  parameter integer AW    = 4     // log2(DEPTH)
) (
  input  wire        clk,
  input  wire        rst_n,       // synchronized, active low
  // observed AXI4-Lite channels
  input  wire [9:0]  awaddr,  input wire awvalid, input wire awready,
  input  wire [31:0] wdata,   input wire wvalid,  input wire wready,
  input  wire [1:0]  bresp,   input wire bvalid,  input wire bready,
  input  wire [9:0]  araddr,  input wire arvalid, input wire arready,
  input  wire [31:0] rdata,   input wire [1:0] rresp, input wire rvalid, input wire rready,
  // APB debug access port
  input  wire        psel,
  input  wire        penable,
  input  wire        pwrite,
  input  wire [7:0]  paddr,
  input  wire [31:0] pwdata,
  output reg  [31:0] prdata,
  output wire        pready,
  output wire        pslverr,
  // AXI-Stream trace output
  output wire [63:0] m_axis_tdata,
  output wire        m_axis_tvalid,
  input  wire        m_axis_tready,
  output wire        m_axis_tlast,
  // cross-trigger hooks
  input  wire        freeze_trace,
  input  wire        freeze_cnt,
  output wire        trig_hit,
  output wire        trace_full,
  output wire        resp_err
);

  localparam [31:0] ID = 32'hAE5D_0001;
  localparam [5:0]  A_ID = 6'h00, A_CTRL = 6'h01, A_TRIG = 6'h02, A_STATUS = 6'h03,
                    A_OVF = 6'h04, A_TLO = 6'h05, A_THI = 6'h06;   // CNTn at 6'h08 + n
  localparam [AW:0] DEPTH_W = DEPTH;

  //------------------------------------------------------------------
  // Handshakes and transaction tracking
  //------------------------------------------------------------------
  wire aw_fire = awvalid && awready;
  wire w_fire  = wvalid  && wready;
  wire b_fire  = bvalid  && bready;
  wire ar_fire = arvalid && arready;
  wire r_fire  = rvalid  && rready;

  // First-arrived half of a write
  reg        p_aw_v, p_w_v;
  reg [7:0]  p_aw;
  reg [15:0] p_w;
  wire       pair     = (aw_fire || p_aw_v) && (w_fire || p_w_v);
  wire [7:0] pair_a   = aw_fire ? awaddr[9:2] : p_aw;
  wire [15:0] pair_d  = w_fire  ? wdata[15:0] : p_w;
  wire       op_start = pair && pair_a == 8'h08 && pair_d[1:0] != 2'b00;

  // In-flight queues (index 0 = oldest)
  reg [23:0] wq [0:1];  reg [1:0] wq_n;   // {addr, data[15:0]}
  reg [7:0]  rq [0:1];  reg [1:0] rq_n;

  //------------------------------------------------------------------
  // Control registers
  //------------------------------------------------------------------
  reg trace_en, stream_en, cnt_en, trig_en;
  reg [8:0] trig;
  reg triggered;

  wire apb_wr = psel && penable &&  pwrite;
  wire apb_rd = psel && penable && !pwrite;
  wire [5:0] wa = paddr[7:2];
  wire ctrl_wr   = apb_wr && wa == A_CTRL;
  wire cnt_clr   = ctrl_wr && pwdata[8];
  wire trace_clr = ctrl_wr && pwdata[9];

  //------------------------------------------------------------------
  // Trace FIFO
  //------------------------------------------------------------------
  reg [63:0] mem [0:DEPTH-1];
  reg [AW:0] wptr, rptr;
  wire [AW:0] level = wptr - rptr;
  wire empty = level == 0;
  wire full  = level == DEPTH_W;

  // B and R can complete in the same cycle, so up to two entries per cycle: write first.
  reg [31:0] ts;
  wire [63:0] e_wr = {ts, 1'b1, bresp, 5'b0, wq[0]};
  wire [63:0] e_rd = {ts, 1'b0, rresp, 5'b0, rq[0], rdata[15:0]};
  wire  t_wr = b_fire && wq[0][23:16] == trig[7:0] &&  trig[8];
  wire  t_rd = r_fire && rq[0]        == trig[7:0] && !trig[8];
  wire  arm0 = !trig_en || triggered;
  wire  c_wr = trace_en && !freeze_trace && b_fire && (arm0 || t_wr);
  wire  c_rd = trace_en && !freeze_trace && r_fire && (arm0 || t_wr || t_rd);
  wire [1:0]  n_cap  = {1'b0, c_wr} + {1'b0, c_rd};
  wire [AW:0] room   = DEPTH_W - level;
  wire [1:0]  n_push = ({{(AW-1){1'b0}}, n_cap} <= room) ? n_cap : room[1:0];   // room < 2 here

  // AXI-Stream
  reg  tv_hold;                                  // TVALID was high without TREADY
  wire [63:0] head = mem[rptr[AW-1:0]];
  assign m_axis_tdata  = head;
  assign m_axis_tvalid = !empty && (stream_en || tv_hold);
  assign m_axis_tlast  = level == 1;
  wire pop_axis = m_axis_tvalid && m_axis_tready;
  wire pop_apb  = apb_rd && wa == A_THI && !stream_en && !tv_hold && !empty;
  wire pop      = pop_axis || pop_apb;

  //------------------------------------------------------------------
  // Counters
  //------------------------------------------------------------------
  reg [31:0] cnt [0:7];
  reg [31:0] ovf;
  wire [7:0] inc = {op_start,
                    (bvalid && !bready) || (rvalid && !rready),
                    arvalid && !arready,
                    (awvalid && !awready) || (wvalid && !wready),
                    (b_fire && bresp == 2'b10) || (r_fire && rresp == 2'b10),
                    r_fire, b_fire, 1'b1};

  assign trig_hit   = trace_en && trig_en && (t_wr || t_rd);
  assign trace_full = full;
  assign resp_err   = inc[3];

  integer i;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      p_aw_v <= 1'b0; p_w_v <= 1'b0; p_aw <= 8'h0; p_w <= 16'h0;
      wq[0] <= 24'h0; wq[1] <= 24'h0; wq_n <= 2'd0;
      rq[0] <= 8'h0;  rq[1] <= 8'h0;  rq_n <= 2'd0;
      trace_en <= 1'b0; stream_en <= 1'b0; cnt_en <= 1'b0; trig_en <= 1'b0;
      trig <= 9'h0; triggered <= 1'b0; tv_hold <= 1'b0;
      wptr <= 0; rptr <= 0; ts <= 32'h0; ovf <= 32'h0;
      for (i = 0; i < 8; i = i + 1) cnt[i] <= 32'h0;
    end else begin
      ts <= ts + 32'd1;

      // write halves and pairs
      if (pair) begin p_aw_v <= 1'b0; p_w_v <= 1'b0; end
      else begin
        if (aw_fire) begin p_aw_v <= 1'b1; p_aw <= awaddr[9:2]; end
        if (w_fire)  begin p_w_v  <= 1'b1; p_w  <= wdata[15:0]; end
      end
      case ({pair, b_fire})
        2'b10: begin wq[wq_n[0]] <= {pair_a, pair_d}; wq_n <= wq_n + 2'd1; end
        2'b01: begin wq[0] <= wq[1]; wq_n <= wq_n - 2'd1; end
        2'b11: if (wq_n == 2'd1) wq[0] <= {pair_a, pair_d};
               else begin wq[0] <= wq[1]; wq[1] <= {pair_a, pair_d}; end
        default: ;
      endcase
      case ({ar_fire, r_fire})
        2'b10: begin rq[rq_n[0]] <= araddr[9:2]; rq_n <= rq_n + 2'd1; end
        2'b01: begin rq[0] <= rq[1]; rq_n <= rq_n - 2'd1; end
        2'b11: if (rq_n == 2'd1) rq[0] <= araddr[9:2];
               else begin rq[0] <= rq[1]; rq[1] <= araddr[9:2]; end
        default: ;
      endcase

      // control
      if (ctrl_wr) begin
        trace_en <= pwdata[0]; stream_en <= pwdata[1]; cnt_en <= pwdata[2]; trig_en <= pwdata[3];
      end
      if (apb_wr && wa == A_TRIG) trig <= pwdata[8:0];
      tv_hold <= m_axis_tvalid && !m_axis_tready;

      // trace FIFO
      if (trace_clr) begin
        // keep a pending stream beat (it must not be withdrawn), drop everything else
        // (a beat leaving in this cycle is gone: the FIFO restarts empty after it)
        wptr <= rptr + {{AW{1'b0}}, (m_axis_tvalid && !m_axis_tready) || pop};
        rptr <= rptr + {{AW{1'b0}}, pop};
        ovf <= 32'h0; triggered <= 1'b0;
      end else begin
        if (trace_en && trig_en && (t_wr || t_rd)) triggered <= 1'b1;
        if (n_push != 2'd0) mem[wptr[AW-1:0]] <= c_wr ? e_wr : e_rd;
        if (n_push == 2'd2) mem[wptr[AW-1:0] + 1'b1] <= e_rd;
        wptr <= wptr + {{(AW-1){1'b0}}, n_push};
        if (n_cap != n_push) ovf <= ovf + {30'h0, n_cap - n_push};
        if (pop) rptr <= rptr + 1'b1;
      end

      // counters
      for (i = 0; i < 8; i = i + 1)
        if (cnt_clr)               cnt[i] <= 32'h0;
        else if (cnt_en && !freeze_cnt && inc[i]) cnt[i] <= cnt[i] + 32'd1;
    end
  end

  //------------------------------------------------------------------
  // APB read data (combinational from paddr, valid in the access phase)
  //------------------------------------------------------------------
  wire mapped = wa <= A_THI || (wa >= 6'h08 && wa <= 6'h0F);
  assign pready  = 1'b1;
  assign pslverr = psel && penable && !mapped;

  always @(*) begin
    case (wa)
      A_ID:     prdata = ID;
      A_CTRL:   prdata = {28'h0, trig_en, cnt_en, stream_en, trace_en};
      A_TRIG:   prdata = {23'h0, trig};
      A_STATUS: prdata = {20'h0, tv_hold, empty, full, triggered, {(8-AW-1){1'b0}}, level};
      A_OVF:    prdata = ovf;
      A_TLO:    prdata = empty ? 32'h0 : head[31:0];
      A_THI:    prdata = empty ? 32'h0 : head[63:32];
      default:  prdata = (wa >= 6'h08 && wa <= 6'h0F) ? cnt[wa[2:0]] : 32'h0;
    endcase
  end

endmodule

`default_nettype wire
