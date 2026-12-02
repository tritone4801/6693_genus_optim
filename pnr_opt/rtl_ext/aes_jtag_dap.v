//======================================================================
// aes_jtag_dap.v
// IEEE 1149.1 TAP controller with a JTAG-to-APB debug access port (in the
// spirit of an ARM JTAG-DP + APB-AP, much reduced).
//
// TCK domain (tck, trst_n):
//   - 16-state TAP controller; TMS high for 5 TCK edges reaches Test-Logic-Reset
//     from any state. trst_n resets it asynchronously.
//   - 4-bit IR, Capture-IR loads 4'b0101. Instructions:
//       4'b0001 IDCODE  (selected in Test-Logic-Reset) 32-bit DR = IDCODE
//       4'b1000 DBGACC  42-bit DR, an APB access to the debug bus (below)
//       4'b1111 BYPASS  1-bit DR; every other code selects BYPASS too
//   - IR and DR shift LSB first (TDI enters at the MSB, TDO is bit 0). TDO
//     changes on the falling edge of TCK; tdo_en is high in Shift-IR/Shift-DR.
//   - Update-IR / Update-DR act on the rising TCK edge that leaves the Update state.
//
// DBGACC DR (42 bits):
//   shifted in : [1:0] op: 01 read, 10 write, 00/11 none (a poll: no bus access,
//                      no state change)   [9:2] paddr  [41:10] pwdata
//   captured   : [1:0] 00 (so Capture-DR -> Update-DR with no shift is a poll)
//                [2] busy (the previous access has not completed)
//                [3] PSLVERR of the last completed access
//                [4] overrun: the last read/write Update-DR came while busy and
//                    was dropped (cleared by the next accepted one)
//                [9:5] 0   [41:10] PRDATA of the last completed read (0 after a write)
//   While busy the captured [3] and [41:10] read 0. A debugger shifts in a
//   request, then polls (op 00) until busy is clear: that capture holds the
//   result. A request that came back with overrun set is repeated. A poll never
//   starts an access, so polling cannot keep the port busy however fast TCK is.
//
// Clock crossing (TCK -> aclk -> TCK), a toggle handshake:
//   Update-DR (not busy) loads req_* and flips req_tgl. aclk sees the flip after a
//   2-flop synchronizer and runs one APB transfer from req_* (held stable: no new
//   request is accepted while busy). It stores PRDATA/PSLVERR in rsp_* and flips
//   ack_tgl; TCK sees that after its own 2-flop synchronizer, and busy =
//   req_tgl != ack_tgl (synchronized) drops. rsp_* change only in the cycle ack_tgl
//   flips, so TCK reads them only after the synchronized ack: req_* and rsp_* are
//   multi-bit buses qualified by a synchronized single-bit control, and the only
//   paths between the domains are those buses (set_max_delay -datapath_only) and
//   the two toggles (into synchronizer flops).
//
// Resets: trst_n (TCK domain) and arst_n (aclk domain, already synchronized) are
// expected together at power-up. After arst_n alone, the bus side spends 4 aclk
// cycles re-aligning ack_tgl to req_tgl; a request in flight across that reset
// completes with PSLVERR = 1 and no transfer. trst_n alone (or Test-Logic-Reset,
// which does not touch the handshake) may produce one read of debug address 0
// (the ID register, no side effects) before busy clears.
//======================================================================
`default_nettype none

module aes_jtag_dap #(
  parameter [31:0] IDCODE = 32'h1AE5_D001   // [0] = 1 as 1149.1 requires
) (
  // JTAG
  input  wire        tck,
  input  wire        trst_n,
  input  wire        tms,
  input  wire        tdi,
  output reg         tdo,
  output reg         tdo_en,
  // APB master (aclk domain)
  input  wire        aclk,
  input  wire        arst_n,
  output reg         psel,
  output reg         penable,
  output reg         pwrite,
  output reg  [7:0]  paddr,
  output reg  [31:0] pwdata,
  input  wire [31:0] prdata,
  input  wire        pready,
  input  wire        pslverr
);

  //------------------------------------------------------------------
  // TAP controller
  //------------------------------------------------------------------
  localparam [3:0] TLR = 4'hF, RTI = 4'hC, SEL_DR = 4'h7, CAP_DR = 4'h6, SH_DR = 4'h2,
                   EX1_DR = 4'h1, PA_DR = 4'h3, EX2_DR = 4'h0, UP_DR = 4'h5,
                   SEL_IR = 4'h4, CAP_IR = 4'hE, SH_IR = 4'hA, EX1_IR = 4'h9,
                   PA_IR = 4'hB, EX2_IR = 4'h8, UP_IR = 4'hD;
  localparam [3:0] I_IDCODE = 4'b0001, I_DBGACC = 4'b1000, I_BYPASS = 4'b1111;

  reg [3:0] state, nstate;
  always @(*) begin
    case (state)
      TLR:     nstate = tms ? TLR    : RTI;
      RTI:     nstate = tms ? SEL_DR : RTI;
      SEL_DR:  nstate = tms ? SEL_IR : CAP_DR;
      CAP_DR:  nstate = tms ? EX1_DR : SH_DR;
      SH_DR:   nstate = tms ? EX1_DR : SH_DR;
      EX1_DR:  nstate = tms ? UP_DR  : PA_DR;
      PA_DR:   nstate = tms ? EX2_DR : PA_DR;
      EX2_DR:  nstate = tms ? UP_DR  : SH_DR;
      UP_DR:   nstate = tms ? SEL_DR : RTI;
      SEL_IR:  nstate = tms ? TLR    : CAP_IR;
      CAP_IR:  nstate = tms ? EX1_IR : SH_IR;
      SH_IR:   nstate = tms ? EX1_IR : SH_IR;
      EX1_IR:  nstate = tms ? UP_IR  : PA_IR;
      PA_IR:   nstate = tms ? EX2_IR : PA_IR;
      EX2_IR:  nstate = tms ? UP_IR  : SH_IR;
      UP_IR:   nstate = tms ? SEL_DR : RTI;
      default: nstate = TLR;
    endcase
  end

  reg  [3:0]  ir, ir_sr;
  reg         bypass_sr;
  reg  [31:0] id_sr;
  reg  [41:0] dbg_sr;
  wire        sel_id  = ir == I_IDCODE;
  wire        sel_dbg = ir == I_DBGACC;
  wire        dbg_req = dbg_sr[1:0] == 2'b01 || dbg_sr[1:0] == 2'b10;   // read or write

  // handshake, TCK side
  reg         req_tgl, req_wnr, ovr;
  reg  [7:0]  req_addr;
  reg  [31:0] req_wdata;
  reg  [1:0]  ack_sync;
  wire        busy = req_tgl != ack_sync[1];
  // response, aclk side (read in TCK only while !busy)
  reg         ack_tgl, rsp_err;
  reg  [31:0] rsp_rdata;

  always @(posedge tck or negedge trst_n) begin
    if (!trst_n) begin
      state <= TLR; ir <= I_IDCODE; ir_sr <= 4'h0;
      bypass_sr <= 1'b0; id_sr <= 32'h0; dbg_sr <= 42'h0;
      req_tgl <= 1'b0; req_wnr <= 1'b0; req_addr <= 8'h0; req_wdata <= 32'h0; ovr <= 1'b0;
      ack_sync <= 2'b00;
    end else begin
      state    <= nstate;
      ack_sync <= {ack_sync[0], ack_tgl};
      case (state)
        TLR:    ir <= I_IDCODE;
        CAP_IR: ir_sr <= 4'b0101;
        SH_IR:  ir_sr <= {tdi, ir_sr[3:1]};
        UP_IR:  ir <= ir_sr;
        CAP_DR: begin
          bypass_sr <= 1'b0;
          id_sr     <= IDCODE;
          dbg_sr    <= {busy ? 32'h0 : rsp_rdata, 5'h0, ovr, busy ? 1'b0 : rsp_err, busy, 2'b00};
        end
        SH_DR: begin
          bypass_sr <= tdi;
          id_sr     <= {tdi, id_sr[31:1]};
          dbg_sr    <= {tdi, dbg_sr[41:1]};
        end
        UP_DR: if (sel_dbg && dbg_req) begin
          if (busy) ovr <= 1'b1;
          else begin
            ovr <= 1'b0; req_tgl <= !req_tgl;
            req_wnr <= dbg_sr[1]; req_addr <= dbg_sr[9:2]; req_wdata <= dbg_sr[41:10];
          end
        end
        default: ;
      endcase
    end
  end

  // TDO on the falling edge
  wire dr_out = sel_id ? id_sr[0] : sel_dbg ? dbg_sr[0] : bypass_sr;
  always @(negedge tck or negedge trst_n) begin
    if (!trst_n) begin tdo <= 1'b0; tdo_en <= 1'b0; end
    else begin
      tdo    <= state == SH_IR ? ir_sr[0] : state == SH_DR ? dr_out : 1'b0;
      tdo_en <= state == SH_IR || state == SH_DR;
    end
  end

  //------------------------------------------------------------------
  // APB master, aclk side
  //------------------------------------------------------------------
  reg [1:0] req_sync;
  reg       req_seen;
  reg [2:0] init;      // cycles since arst_n released, saturating at 4
  wire      armed = init[2];
  always @(posedge aclk or negedge arst_n) begin
    if (!arst_n) begin
      req_sync <= 2'b00; req_seen <= 1'b0; ack_tgl <= 1'b0; init <= 3'd0;
      psel <= 1'b0; penable <= 1'b0; pwrite <= 1'b0; paddr <= 8'h0; pwdata <= 32'h0;
      rsp_err <= 1'b0; rsp_rdata <= 32'h0;
    end else begin
      req_sync <= {req_sync[0], req_tgl};
      if (!armed) begin
        // re-align with the TCK side: a request already pending completes with an error
        init <= init + 3'd1;
        if (init == 3'd3 && req_sync[1] != ack_tgl) begin
          ack_tgl <= req_sync[1]; rsp_err <= 1'b1; rsp_rdata <= 32'h0;
        end
        req_seen <= req_sync[1];
      end else if (!psel) begin
        if (req_sync[1] != req_seen) begin
          psel <= 1'b1; pwrite <= req_wnr; paddr <= req_addr; pwdata <= req_wdata;
        end
      end else if (!penable) begin
        penable <= 1'b1;
      end else if (pready) begin
        psel <= 1'b0; penable <= 1'b0;
        rsp_err <= pslverr; rsp_rdata <= pwrite ? 32'h0 : prdata;
        req_seen <= !req_seen; ack_tgl <= !ack_tgl;
      end
    end
  end

endmodule

`default_nettype wire
