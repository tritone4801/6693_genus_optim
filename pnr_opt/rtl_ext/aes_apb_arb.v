//======================================================================
// aes_apb_arb.v
// Two APB3 masters (m0 = external debug APB port, m1 = JTAG access port) onto
// one APB3 slave bus.
//
// - A master that raises psel while the bus is free is granted in that cycle,
//   and the slave sees that cycle as the setup phase. When both request a free
//   bus, the one that did not have the last transfer wins (round robin).
// - The grant is held until the slave completes the transfer (psel && penable &&
//   pready); the waiting master sees pready = 0 and holds its transfer as APB
//   requires.
// - A master granted while already in its access phase (it waited) gets a setup
//   phase on the slave side first: the slave always sees setup then access, with
//   paddr/pwrite/pwdata stable over both.
// - pslverr goes to the granted master only; prdata is shared (it is valid for
//   the master that sees pready).
// No combinational path from one master's inputs to the other master's outputs
// except through the grant (pready = 0 while not granted).
//======================================================================
`default_nettype none

module aes_apb_arb (
  input  wire        clk,
  input  wire        rst_n,
  // master 0
  input  wire        m0_psel, m0_penable, m0_pwrite,
  input  wire [7:0]  m0_paddr,
  input  wire [31:0] m0_pwdata,
  output wire [31:0] m0_prdata,
  output wire        m0_pready, m0_pslverr,
  // master 1
  input  wire        m1_psel, m1_penable, m1_pwrite,
  input  wire [7:0]  m1_paddr,
  input  wire [31:0] m1_pwdata,
  output wire [31:0] m1_prdata,
  output wire        m1_pready, m1_pslverr,
  // slave
  output wire        s_psel, s_penable, s_pwrite,
  output wire [7:0]  s_paddr,
  output wire [31:0] s_pwdata,
  input  wire [31:0] s_prdata,
  input  wire        s_pready, s_pslverr,
  // grant, for monitors: 0 = none, 1 = m0, 2 = m1
  output wire [1:0]  gnt
);

  reg  [1:0] owner;     // 0 = bus free
  reg        setup_done; // the slave has seen the setup phase of the owner's transfer
  reg        last_m1;    // the last completed transfer was m1's

  assign gnt = owner != 2'd0 ? owner :
               (m0_psel && (!m1_psel || last_m1)) ? 2'd1 :
               m1_psel ? 2'd2 : 2'd0;
  wire g0 = gnt == 2'd1, g1 = gnt == 2'd2;

  assign s_psel    = g0 ? m0_psel : g1 ? m1_psel : 1'b0;
  assign s_penable = setup_done && (g0 ? m0_penable : g1 ? m1_penable : 1'b0);
  assign s_pwrite  = g1 ? m1_pwrite : m0_pwrite;
  assign s_paddr   = g1 ? m1_paddr  : m0_paddr;
  assign s_pwdata  = g1 ? m1_pwdata : m0_pwdata;
  wire   done      = s_psel && s_penable && s_pready;

  assign m0_pready  = g0 && setup_done && s_pready;
  assign m1_pready  = g1 && setup_done && s_pready;
  assign m0_pslverr = g0 && s_pslverr;
  assign m1_pslverr = g1 && s_pslverr;
  assign m0_prdata  = s_prdata;
  assign m1_prdata  = s_prdata;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      owner <= 2'd0; setup_done <= 1'b0; last_m1 <= 1'b0;
    end else if (done) begin
      owner <= 2'd0; setup_done <= 1'b0; last_m1 <= g1;
    end else if (s_psel) begin
      owner <= gnt; setup_done <= 1'b1;
    end
  end

endmodule

`default_nettype wire
