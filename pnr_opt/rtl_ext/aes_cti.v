//======================================================================
// aes_cti.v
// Cross-trigger interface (in the spirit of a CoreSight CTI, reduced): 4 trigger
// inputs, 4 channels, 4 trigger outputs, programmed over APB.
//
// Trigger inputs are levels; an event is a rising edge. trig_in[2:0] are in the
// clk domain; trig_in_async comes from another clock domain and goes through a
// 2-flop synchronizer first.
// An input event i drives channel c when INEN[4*i + c] = 1; a software pulse
// (APPPULSE) drives channels directly. A channel event drives output o when
// OUTEN[4*o + c] = 1. Outputs are sticky levels: set by a channel event, cleared
// by writing 1 to INTACK (a new event in the same cycle wins), so a receiver in
// any clock domain can sample them. With CTRL.glben = 0 no channel events happen
// (inputs are still latched in TRIGINSTATUS).
// Latency: input edge sampled at edge t -> trigger output high after edge t+1
// (synchronized input: 2 more cycles).
//
// APB registers (paddr[6:2]; pready = 1; pslverr for words 8-31):
//   0x00 CTRL          RW [0] glben
//   0x04 INEN          RW [15:0] input i -> channel c at bit 4*i + c
//   0x08 OUTEN         RW [15:0] channel c -> output o at bit 4*o + c
//   0x0C APPPULSE      WO [3:0] one-cycle event on these channels (reads 0)
//   0x10 TRIGINSTATUS  RO [3:0] inputs that had an event; write 1 to clear
//   0x14 TRIGOUTSTATUS RO [3:0] trigger outputs
//   0x18 INTACK        WO [3:0] write 1 to clear trigger outputs (reads 0)
//   0x1C ID            RO 32'hC7100001
//======================================================================
`default_nettype none

module aes_cti (
  input  wire        clk,
  input  wire        rst_n,
  input  wire        psel,
  input  wire        penable,
  input  wire        pwrite,
  input  wire [6:2]  paddr,
  input  wire [31:0] pwdata,
  output reg  [31:0] prdata,
  output wire        pready,
  output wire        pslverr,
  input  wire [2:0]  trig_in,
  input  wire        trig_in_async,
  output reg  [3:0]  trig_out
);

  reg        glben;
  reg [15:0] inen, outen;
  reg [3:0]  in_status, in_prev;
  reg [1:0]  async_sync;

  wire       wr  = psel && penable && pwrite;
  wire [4:0] wa  = paddr[6:2];
  wire [3:0] app = (wr && wa == 5'd3) ? pwdata[3:0] : 4'h0;
  wire [3:0] ack = (wr && wa == 5'd6) ? pwdata[3:0] : 4'h0;

  wire [3:0] in_lvl = {async_sync[1], trig_in};
  wire [3:0] in_evt = in_lvl & ~in_prev;

  reg  [3:0] ch, out_set;
  integer i, c;
  always @(*) begin
    for (c = 0; c < 4; c = c + 1) begin
      ch[c] = app[c];
      for (i = 0; i < 4; i = i + 1) ch[c] = ch[c] | (in_evt[i] & inen[4*i + c]);
      ch[c] = ch[c] & glben;
    end
    for (i = 0; i < 4; i = i + 1) out_set[i] = |(ch & outen[4*i +: 4]);
  end

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      glben <= 1'b0; inen <= 16'h0; outen <= 16'h0;
      in_status <= 4'h0; in_prev <= 4'h0; async_sync <= 2'b00; trig_out <= 4'h0;
    end else begin
      async_sync <= {async_sync[0], trig_in_async};
      in_prev    <= in_lvl;
      if (wr && wa == 5'd0) glben <= pwdata[0];
      if (wr && wa == 5'd1) inen  <= pwdata[15:0];
      if (wr && wa == 5'd2) outen <= pwdata[15:0];
      in_status <= (in_status & ~((wr && wa == 5'd4) ? pwdata[3:0] : 4'h0)) | in_evt;
      trig_out  <= (trig_out & ~ack) | out_set;
    end
  end

  assign pready  = 1'b1;
  assign pslverr = psel && penable && wa[4:3] != 2'b00;
  always @(*) begin
    case (wa)
      5'd0:    prdata = {31'h0, glben};
      5'd1:    prdata = {16'h0, inen};
      5'd2:    prdata = {16'h0, outen};
      5'd4:    prdata = {28'h0, in_status};
      5'd5:    prdata = {28'h0, trig_out};
      5'd7:    prdata = 32'hC710_0001;
      default: prdata = 32'h0;
    endcase
  end

endmodule

`default_nettype wire
