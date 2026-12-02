//======================================================================
// aes_dma.v
// Block DMA for the AES core: reads N 16-byte blocks from memory (AXI4 master,
// 4-beat INCR bursts), runs each through the AES core over its AXI4-Lite
// register port (BLOCK0-3, CTRL.next, STATUS poll, RESULT0-3), and writes the
// results back to memory (AXI4 bursts).
//
// The key, CONFIG (encrypt/decrypt, key length) and CTRL.init are set by the
// CPU before the DMA starts; the DMA only issues "next" per block.
// Memory word k of a block (address base + 4k) is AES block bits [127-32k -: 32]
// (BLOCK0/RESULT0 = word 0, as the register map orders them).
//
// Three engines decoupled by two 8-word (two-block) FIFOs, so memory reads and
// writes overlap with the AES computation:
//   reader    : one read burst in flight, issued when the input FIFO has room
//               for a whole block
//   sequencer : one block at a time through the AES registers, one AXI4-Lite
//               transaction at a time; starts a block when a whole input block is
//               buffered and the output FIFO has room for its result
//   writer    : one write burst in flight, issued when a whole result is
//               buffered; AWVALID and the W beats are driven together
// Bursts are 16-byte aligned (SRC/DST bits [3:0] are 0), so none crosses 4 KB.
// Errors (memory SLVERR/DECERR on read or write, AES register access error) set
// STATUS.err and ERRINFO; the transfer still runs to the end (no abort), and irq
// reports the end of the transfer, with STATUS.err saying whether it had errors.
// The DMA relies on the AES core finishing each block (STATUS ready+valid);
// the first STATUS poll reaches the core at least 3 cycles after the CTRL.next
// write, after the core has cleared ready (aes.v registers STATUS 2 cycles late).
//
// Registers (CSR AXI4-Lite slave, byte offset; WSTRB != 4'hF answers SLVERR and
// writes nothing):
//   0x00 CTRL    W1 [0] start (ignored while busy)   RW [1] irq_en
//   0x04 STATUS  RO [0] busy   W1C [1] done   W1C [2] err
//   0x08 SRC     RW [31:4] source address (read-only while busy)
//   0x0C DST     RW [31:4] destination address (read-only while busy)
//   0x10 NBLK    RW [NBLK_W-1:0] blocks (read-only while busy; 0 = done at once)
//   0x14 BLKCNT  RO [NBLK_W-1:0] blocks written back in this transfer
//   0x18 ERRINFO RO [0] memory read error [1] memory write error [2] AES register
//                   access error (cleared by start)
//   0x1C ID      RO 32'hD3A0_0001
// irq = irq_en && done.
//======================================================================
`default_nettype none

module aes_dma #(
  parameter integer NBLK_W = 16   // block counter width (NBLK field); formal runs use a smaller one
) (
  input  wire        clk,
  input  wire        rst_n,
  // CSR slave (AXI4-Lite)
  input  wire [4:0]  c_awaddr,  input  wire c_awvalid, output wire c_awready,
  input  wire [31:0] c_wdata,   input  wire [3:0] c_wstrb, input wire c_wvalid, output wire c_wready,
  output wire [1:0]  c_bresp,   output wire c_bvalid,  input  wire c_bready,
  input  wire [4:0]  c_araddr,  input  wire c_arvalid, output wire c_arready,
  output wire [31:0] c_rdata,   output wire [1:0] c_rresp, output wire c_rvalid, input wire c_rready,
  // AES register master (AXI4-Lite)
  output wire [11:0] a_awaddr,  output wire a_awvalid, input  wire a_awready,
  output wire [31:0] a_wdata,   output wire [3:0] a_wstrb, output wire a_wvalid, input wire a_wready,
  input  wire [1:0]  a_bresp,   input  wire a_bvalid,  output wire a_bready,
  output wire [11:0] a_araddr,  output wire a_arvalid, input  wire a_arready,
  input  wire [31:0] a_rdata,   input  wire [1:0] a_rresp, input wire a_rvalid, output wire a_rready,
  // memory master (AXI4)
  output wire [31:0] m_awaddr,  output wire [7:0] m_awlen, output wire [2:0] m_awsize, output wire [1:0] m_awburst,
  output wire        m_awvalid, input  wire m_awready,
  output wire [31:0] m_wdata,   output wire [3:0] m_wstrb, output wire m_wlast, output wire m_wvalid, input wire m_wready,
  input  wire [1:0]  m_bresp,   input  wire m_bvalid,  output wire m_bready,
  output wire [31:0] m_araddr,  output wire [7:0] m_arlen, output wire [2:0] m_arsize, output wire [1:0] m_arburst,
  output wire        m_arvalid, input  wire m_arready,
  input  wire [31:0] m_rdata,   input  wire [1:0] m_rresp, input wire m_rlast, input wire m_rvalid, output wire m_rready,
  output wire        irq
);

  localparam [11:0] A_CTRL = 12'h020, A_STATUS = 12'h024, A_BLOCK0 = 12'h080, A_RESULT0 = 12'h0C0;

  //------------------------------------------------------------------
  // Registers
  //------------------------------------------------------------------
  reg        busy, done, err, irq_en;
  reg [27:0] src, dst;
  reg [NBLK_W-1:0] nblk, done_blk;
  reg [2:0]  errinfo;
  assign irq = irq_en && done;

  //------------------------------------------------------------------
  // CSR slave: one write and one read at a time
  //------------------------------------------------------------------
  reg        c_aw_have, c_w_have, c_bv, c_rv;
  reg [4:0]  c_aw;
  reg [31:0] c_wd, c_rd;
  reg [3:0]  c_ws;
  reg [1:0]  c_br;
  assign c_awready = !c_aw_have && !c_bv;
  assign c_wready  = !c_w_have && !c_bv;
  assign c_bvalid  = c_bv;
  assign c_bresp   = c_br;
  assign c_arready = !c_rv;
  assign c_rvalid  = c_rv;
  assign c_rdata   = c_rd;
  assign c_rresp   = 2'b00;
  wire       c_wr     = c_aw_have && c_w_have && !c_bv;   // perform the write this cycle
  wire       c_wr_ok  = c_wr && c_ws == 4'hF;
  wire [2:0] c_wa     = c_aw[4:2];
  wire       start    = c_wr_ok && c_wa == 3'd0 && c_wd[0] && !busy;

  function [31:0] csr(input [2:0] a);
    case (a)
      3'd0: csr = {30'h0, irq_en, 1'b0};
      3'd1: csr = {29'h0, err, done, busy};
      3'd2: csr = {src, 4'h0};
      3'd3: csr = {dst, 4'h0};
      3'd4: csr = {{(32-NBLK_W){1'b0}}, nblk};
      3'd5: csr = {{(32-NBLK_W){1'b0}}, done_blk};
      3'd6: csr = {29'h0, errinfo};
      default: csr = 32'hD3A0_0001;
    endcase
  endfunction

  //------------------------------------------------------------------
  // FIFOs (8 words each)
  //------------------------------------------------------------------
  reg [31:0] inq [0:7], outq [0:7];
  reg [2:0]  in_wp, in_rp, out_wp, out_rp;
  reg [3:0]  in_cnt, out_cnt;

  //------------------------------------------------------------------
  // Reader
  //------------------------------------------------------------------
  reg        ar_v, rd_out;
  reg [NBLK_W-1:0] rd_blk;
  reg [31:0] ar_addr;
  assign m_araddr  = ar_addr;
  assign m_arlen   = 8'd3;
  assign m_arsize  = 3'd2;
  assign m_arburst = 2'b01;
  assign m_arvalid = ar_v;
  assign m_rready  = rd_out;
  wire   rd_issue  = busy && !rd_out && rd_blk != nblk && in_cnt <= 4'd4;
  wire   in_push   = m_rvalid && m_rready;

  //------------------------------------------------------------------
  // Sequencer: AES register accesses, one at a time
  //------------------------------------------------------------------
  localparam [1:0] Q_IDLE = 2'd0, Q_WR = 2'd1, Q_POLL = 2'd2, Q_RES = 2'd3;
  reg [1:0]  q;
  reg [2:0]  q_idx;
  reg [NBLK_W-1:0] sq_blk;
  reg        a_aw_v, a_w_v, a_wait_b, a_ar_v, a_wait_r;
  reg [11:0] a_addr;
  reg [31:0] a_wd;
  assign a_awaddr  = a_addr;
  assign a_araddr  = a_addr;
  assign a_awvalid = a_aw_v;
  assign a_wvalid  = a_w_v;
  assign a_wdata   = a_wd;
  assign a_wstrb   = 4'hF;
  assign a_bready  = a_wait_b && !a_aw_v && !a_w_v;
  assign a_arvalid = a_ar_v;
  assign a_rready  = a_wait_r && !a_ar_v;
  wire   a_b_done  = a_bvalid && a_bready;
  wire   a_r_done  = a_rvalid && a_rready;
  wire   q_start   = busy && q == Q_IDLE && sq_blk != nblk && in_cnt >= 4'd4 && out_cnt <= 4'd4;
  wire   q_pop     = q_start || (q == Q_WR && a_b_done && q_idx < 3'd3);
  wire   q_push    = q == Q_RES && a_r_done;

  //------------------------------------------------------------------
  // Writer
  //------------------------------------------------------------------
  reg        aw_v, w_act, wr_out;
  reg [1:0]  w_beat;
  reg [NBLK_W-1:0] wr_blk;
  reg [31:0] aw_addr;
  assign m_awaddr  = aw_addr;
  assign m_awlen   = 8'd3;
  assign m_awsize  = 3'd2;
  assign m_awburst = 2'b01;
  assign m_awvalid = aw_v;
  assign m_wvalid  = w_act;
  assign m_wdata   = outq[out_rp];
  assign m_wstrb   = 4'hF;
  assign m_wlast   = w_beat == 2'd3;
  assign m_bready  = wr_out && !w_act && !aw_v;
  wire   wr_issue  = busy && !wr_out && wr_blk != nblk && out_cnt >= 4'd4;
  wire   out_pop   = m_wvalid && m_wready;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      busy <= 1'b0; done <= 1'b0; err <= 1'b0; irq_en <= 1'b0;
      src <= 28'h0; dst <= 28'h0; nblk <= 0; done_blk <= 0; errinfo <= 3'h0;
      c_aw_have <= 1'b0; c_w_have <= 1'b0; c_bv <= 1'b0; c_rv <= 1'b0;
      c_aw <= 5'h0; c_wd <= 32'h0; c_ws <= 4'h0; c_br <= 2'b00; c_rd <= 32'h0;
      in_wp <= 3'd0; in_rp <= 3'd0; out_wp <= 3'd0; out_rp <= 3'd0; in_cnt <= 4'd0; out_cnt <= 4'd0;
      ar_v <= 1'b0; rd_out <= 1'b0; rd_blk <= 0; ar_addr <= 32'h0;
      q <= Q_IDLE; q_idx <= 3'd0; sq_blk <= 0;
      a_aw_v <= 1'b0; a_w_v <= 1'b0; a_wait_b <= 1'b0; a_ar_v <= 1'b0; a_wait_r <= 1'b0;
      a_addr <= 12'h0; a_wd <= 32'h0;
      aw_v <= 1'b0; w_act <= 1'b0; wr_out <= 1'b0; w_beat <= 2'd0; wr_blk <= 0; aw_addr <= 32'h0;
    end else begin
      //---------------------------------------------------------- CSR slave
      if (c_awvalid && c_awready) begin c_aw_have <= 1'b1; c_aw <= c_awaddr; end
      if (c_wvalid && c_wready)   begin c_w_have <= 1'b1; c_wd <= c_wdata; c_ws <= c_wstrb; end
      if (c_wr) begin
        c_aw_have <= 1'b0; c_w_have <= 1'b0; c_bv <= 1'b1;
        c_br <= c_ws == 4'hF ? 2'b00 : 2'b10;
      end else if (c_bready) c_bv <= 1'b0;
      if (c_arvalid && c_arready) begin c_rv <= 1'b1; c_rd <= csr(c_araddr[4:2]); end
      else if (c_rready) c_rv <= 1'b0;

      if (c_wr_ok) case (c_wa)
        3'd0: irq_en <= c_wd[1];
        3'd1: begin if (c_wd[1]) done <= 1'b0; if (c_wd[2]) err <= 1'b0; end
        3'd2: if (!busy) src  <= c_wd[31:4];
        3'd3: if (!busy) dst  <= c_wd[31:4];
        3'd4: if (!busy) nblk <= c_wd[NBLK_W-1:0];
        default: ;
      endcase

      //---------------------------------------------------------- start / finish
      if (start) begin
        busy <= nblk != 0; done <= nblk == 0;
        errinfo <= 3'h0; done_blk <= 0; rd_blk <= 0; sq_blk <= 0; wr_blk <= 0;
      end else if (busy && done_blk == nblk) begin
        busy <= 1'b0; done <= 1'b1;
      end

      //---------------------------------------------------------- reader
      if (rd_issue) begin
        ar_v <= 1'b1; rd_out <= 1'b1; rd_blk <= rd_blk + 1'b1;
        ar_addr <= {src, 4'h0} + {{(28-NBLK_W){1'b0}}, rd_blk, 4'h0};
      end else if (m_arready) ar_v <= 1'b0;
      if (in_push) begin
        inq[in_wp] <= m_rdata; in_wp <= in_wp + 3'd1;
        if (m_rresp != 2'b00) begin errinfo[0] <= 1'b1; err <= 1'b1; end
        if (m_rlast) rd_out <= 1'b0;
      end

      //---------------------------------------------------------- sequencer
      if (a_aw_v && a_awready) a_aw_v <= 1'b0;
      if (a_w_v && a_wready)   a_w_v  <= 1'b0;
      if (a_ar_v && a_arready) a_ar_v <= 1'b0;
      if (a_b_done) begin
        a_wait_b <= 1'b0;
        if (a_bresp != 2'b00) begin errinfo[2] <= 1'b1; err <= 1'b1; end
      end
      if (a_r_done) begin
        a_wait_r <= 1'b0;
        if (a_rresp != 2'b00) begin errinfo[2] <= 1'b1; err <= 1'b1; end
      end
      case (q)
        Q_IDLE: if (q_start) begin
          q <= Q_WR; q_idx <= 3'd0;
          a_aw_v <= 1'b1; a_w_v <= 1'b1; a_wait_b <= 1'b1; a_addr <= A_BLOCK0; a_wd <= inq[in_rp];
        end
        Q_WR: if (a_b_done) begin
          q_idx <= q_idx + 3'd1;
          if (q_idx < 3'd3) begin                       // next BLOCK word
            a_aw_v <= 1'b1; a_w_v <= 1'b1; a_wait_b <= 1'b1;
            a_addr <= A_BLOCK0 + {7'h0, q_idx + 3'd1, 2'b00}; a_wd <= inq[in_rp];
          end else if (q_idx == 3'd3) begin             // CTRL.next
            a_aw_v <= 1'b1; a_w_v <= 1'b1; a_wait_b <= 1'b1; a_addr <= A_CTRL; a_wd <= 32'h2;
          end else begin                                // poll STATUS
            q <= Q_POLL; a_ar_v <= 1'b1; a_wait_r <= 1'b1; a_addr <= A_STATUS;
          end
        end
        Q_POLL: if (a_r_done) begin
          a_ar_v <= 1'b1; a_wait_r <= 1'b1;
          if (a_rdata[1:0] == 2'b11) begin q <= Q_RES; q_idx <= 3'd0; a_addr <= A_RESULT0; end
          else a_addr <= A_STATUS;
        end
        Q_RES: if (a_r_done) begin
          if (q_idx == 3'd3) begin q <= Q_IDLE; sq_blk <= sq_blk + 1'b1; end
          else begin
            q_idx <= q_idx + 3'd1; a_ar_v <= 1'b1; a_wait_r <= 1'b1;
            a_addr <= A_RESULT0 + {7'h0, q_idx + 3'd1, 2'b00};
          end
        end
        default: q <= Q_IDLE;
      endcase
      if (q_pop) in_rp <= in_rp + 3'd1;
      in_cnt <= in_cnt + {3'h0, in_push} - {3'h0, q_pop};
      if (q_push) begin outq[out_wp] <= a_rdata; out_wp <= out_wp + 3'd1; end

      //---------------------------------------------------------- writer
      if (wr_issue) begin
        aw_v <= 1'b1; w_act <= 1'b1; w_beat <= 2'd0; wr_out <= 1'b1; wr_blk <= wr_blk + 1'b1;
        aw_addr <= {dst, 4'h0} + {{(28-NBLK_W){1'b0}}, wr_blk, 4'h0};
      end else begin
        if (aw_v && m_awready) aw_v <= 1'b0;
        if (out_pop) begin w_beat <= w_beat + 2'd1; if (m_wlast) w_act <= 1'b0; end
        if (m_bvalid && m_bready) begin
          wr_out <= 1'b0; done_blk <= done_blk + 1'b1;
          if (m_bresp != 2'b00) begin errinfo[1] <= 1'b1; err <= 1'b1; end
        end
      end
      if (out_pop) out_rp <= out_rp + 3'd1;
      out_cnt <= out_cnt + {3'h0, q_push} - {3'h0, out_pop};
    end
  end

endmodule

`default_nettype wire
