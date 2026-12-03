// Testbench for the JTAG debug port and the cross-trigger interface of
// aes_axi4l_jtag (JTAG=1 in run.sh), on top of the debug-monitor environment
// (aes_dbg_pkg: its reference model checks every access that reaches the
// monitor, whichever master made it).
//  - aes_jtag_driver: a JTAG probe on its own clock (TCK asynchronous to aclk):
//    TAP walks, IR/DR scans, and DBGACC accesses with busy polling and retry.
//  - aes_dbgbus_log: records every transfer the JTAG port wins on the debug bus;
//    each DBGACC result must match the next logged transfer with the same
//    request (end-to-end check across both clock crossings).
//  - tests: TAP (IDCODE, IR capture, BYPASS, unknown codes, TMS and TRST reset),
//    JTAG accesses concurrent with APB and AES traffic, cross-trigger scenarios.
// GATE_LEVEL (flat routed netlist, ports only): the debug-bus log and the monitor
// model are not available; accesses are checked by the values read back over JTAG
// and APB (aes_jtag_gls_test is written for that), cti_trig_out / dbg_irq are ports.
package aes_jtag_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  import aes_tb_pkg::*;
  import aes_dbg_pkg::*;

  localparam bit [3:0]  IR_IDCODE = 4'b0001, IR_DBGACC = 4'b1000, IR_BYPASS = 4'b1111;
  localparam bit [31:0] JTAG_IDCODE = 32'h1AE5_D001, CTI_ID = 32'hC710_0001, MON_ID = 32'hAE5D_0001;
  localparam bit [7:0]  X_CTRL = 8'h80, X_INEN = 8'h84, X_OUTEN = 8'h88, X_APP = 8'h8c,
                        X_INST = 8'h90, X_OUTST = 8'h94, X_ACK = 8'h98, X_ID = 8'h9c;

  typedef struct packed { bit wr; bit [7:0] addr; bit [31:0] wdata; bit [31:0] rdata; bit err; } dbg_xfer_t;
  typedef struct packed { bit [31:0] rdata; bit ovr; bit err; bit busy; } dbg_cap_t;

  // ---------------------------------------------------------------- debug-bus log
  class aes_dbgbus_log extends uvm_component;
    `uvm_component_utils(aes_dbgbus_log)
    virtual dbgbus_if b;
    dbg_xfer_t q[$];
    int unsigned n_jtag, n_ext, n_contend;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual dbgbus_if)::get(this, "", "dbgbus", b)) `uvm_fatal("NOVIF", "no dbgbus")
    endfunction
    task run_phase(uvm_phase phase);
      forever begin
        @(b.cb);
        if (b.cb.psel && b.cb.penable && b.cb.pready) begin
          if (b.cb.gnt == 2'd2) begin
            q.push_back('{b.cb.pwrite, b.cb.paddr, b.cb.pwdata, b.cb.prdata, b.cb.pslverr});
            n_jtag++;
          end else n_ext++;
        end
      end
    endtask
  endclass

  // ---------------------------------------------------------------- JTAG probe
  class aes_jtag_driver extends uvm_component;
    `uvm_component_utils(aes_jtag_driver)
    virtual jtag_if j;
    aes_dbgbus_log log;
    int unsigned n_acc, n_retry, n_poll;
    // TCK cycles in Run-Test/Idle after each DBGACC scan (fewer = more busy polls)
    int unsigned rti_idle = 4;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual jtag_if)::get(this, "", "jtag_vif", j)) `uvm_fatal("NOVIF", "no jtag_vif")
    endfunction

    // one TCK cycle: TMS/TDI change on the falling edge, TDO sampled on the rising edge
    task tclk(bit tms, bit tdi, output bit tdo);
      @(negedge j.tck); j.tms = tms; j.tdi = tdi;
      @(posedge j.tck); tdo = j.tdo;
    endtask
    task tms_seq(bit [31:0] bits, int n); bit x; for (int i = 0; i < n; i++) tclk(bits[i], 0, x); endtask
    task idle(int n = 2); tms_seq(0, n); endtask
    task trst(); @(negedge j.tck); j.trst_n = 0; repeat (2) @(negedge j.tck); j.trst_n = 1; endtask
    // TRST released on a falling TCK edge, half a period from the rising edge (recovery/removal)
    task trst_release(); @(negedge j.tck); j.trst_n = 1; endtask
    task tlr(); tms_seq(32'h1f, 5); idle(1); endtask    // to Test-Logic-Reset, then Run-Test/Idle

    // from Run-Test/Idle, back to Run-Test/Idle
    task shift_ir(bit [3:0] ir, output bit [3:0] out);
      bit x;
      tms_seq(4'b0011, 4);                              // SEL_DR, SEL_IR, CAP_IR, SH_IR
      for (int i = 0; i < 4; i++) tclk(i == 3, ir[i], out[i]);
      tms_seq(2'b01, 2);                                // UP_IR, RTI
    endtask
    task shift_dr(int n, bit [63:0] din, output bit [63:0] dout);
      dout = 0;
      tms_seq(3'b001, 3);                               // SEL_DR, CAP_DR, SH_DR
      for (int i = 0; i < n; i++) begin bit b; tclk(i == n - 1, din[i], b); dout[i] = b; end
      tms_seq(2'b01, 2);                                // UP_DR, RTI
    endtask

    // op: 1 read, 2 write, 0 poll (no access)
    task dbg_scan(bit [1:0] op, bit [7:0] a, bit [31:0] d, output dbg_cap_t c);
      bit [63:0] o;
      shift_dr(42, {22'h0, d, a, op}, o);
      idle(rti_idle);
      c = '{o[41:10], o[4], o[3], o[2]};
    endtask

    // One debug-bus access through DBGACC (IR must hold DBGACC). The request's
    // own scan returns the previous result; the next scan (a poll) reports
    // whether it was dropped (overrun: send it again); its result is the first
    // poll capture without busy.
    task acc(bit wr, bit [7:0] a, bit [31:0] d, output bit [31:0] rd, output bit err);
      dbg_cap_t c; int guard = 0;
      forever begin
        dbg_scan(wr ? 2'd2 : 2'd1, a, d, c);
        dbg_scan(0, 0, 0, c);
        if (!c.ovr) break;
        n_retry++;
        if (++guard > 200) `uvm_fatal("JTAG", "DBGACC request never accepted")
      end
      while (c.busy) begin
        n_poll++; dbg_scan(0, 0, 0, c);
        if (++guard > 400) `uvm_fatal("JTAG", "DBGACC busy never cleared")
      end
      rd = c.rdata; err = c.err; n_acc++;
      check_log(wr, a, d, rd, err);
    endtask
    task write(bit [7:0] a, bit [31:0] d); bit [31:0] x; bit e; acc(1, a, d, x, e); endtask
    task read(bit [7:0] a, output bit [31:0] d); bit e; acc(0, a, 0, d, e); endtask

    // exactly one bus transfer per access, in order, carrying this request
    function void check_log(bit wr, bit [7:0] a, bit [31:0] d, bit [31:0] rd, bit err);
      dbg_xfer_t t;
`ifdef GATE_LEVEL
      return;   // no debug-bus probe in the flat netlist
`endif
      if (log.q.size() != 1) begin
        `uvm_error("JTAG", $sformatf("DBGACC %s 0x%02h: %0d bus transfers logged, expected 1", wr ? "write" : "read", a, log.q.size()))
        if (!log.q.size()) return;
      end
      t = log.q.pop_front();
      if (t.wr !== wr || t.addr !== a || (wr && t.wdata !== d))
        `uvm_error("JTAG", $sformatf("DBGACC %s 0x%02h %h: bus transfer was %s 0x%02h %h", wr ? "write" : "read", a, d,
                                     t.wr ? "write" : "read", t.addr, t.wdata))
      else if ((wr ? 32'h0 : t.rdata) !== rd || t.err !== err)
        `uvm_error("JTAG", $sformatf("DBGACC %s 0x%02h returned %h err=%b, bus had %h err=%b",
                                     wr ? "write" : "read", a, rd, err, t.rdata, t.err))
    endfunction

    function void report_phase(uvm_phase phase);
      `uvm_info("JTAG", $sformatf("%0d DBGACC accesses checked end to end (%0d retries after overrun, %0d busy polls)",
                n_acc, n_retry, n_poll), UVM_NONE)
    endfunction
  endclass

  // ---------------------------------------------------------------- tests
  class aes_jtag_base_test extends aes_dbg_base_test;
    `uvm_component_utils(aes_jtag_base_test)
    aes_jtag_driver jtag; aes_dbgbus_log log; virtual dbgbus_if bus;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      jtag = aes_jtag_driver::type_id::create("jtag", this);
      void'($value$plusargs("RTI_IDLE=%d", jtag.rti_idle));
      log = aes_dbgbus_log::type_id::create("log", this);
      if (!uvm_config_db#(virtual dbgbus_if)::get(this, "", "dbgbus", bus)) `uvm_fatal("NOVIF", "no dbgbus")
    endfunction
    function void connect_phase(uvm_phase phase); jtag.log = log; endfunction
    // TRST is held from time 0 (tb_top) and released after the bus reset
    task jtag_start(); bit [3:0] x; jtag.trst_release(); jtag.idle(2); jtag.shift_ir(IR_DBGACC, x); endtask
    task expect_eq(string what, bit [31:0] got, bit [31:0] exp);
      if (got !== exp) `uvm_error("CHECK", $sformatf("%s = %h, expected %h", what, got, exp))
    endtask
    function void check_log_empty();
      foreach (log.q[i]) `uvm_error("JTAG", $sformatf("JTAG bus transfer 0x%02h never matched to a request", log.q[i].addr))
    endfunction
  endclass

  // TAP: IDCODE after reset, IR capture pattern, BYPASS and unknown codes, TMS
  // reset from random states, TRST, then DBGACC reads and writes of both blocks.
  class aes_jtag_tap_test extends aes_jtag_base_test;
    `uvm_component_utils(aes_jtag_tap_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task check_idcode(string when);
      bit [63:0] o; shift_dr_chk(32, $urandom, o);
      expect_eq({"IDCODE ", when}, o[31:0], JTAG_IDCODE);
    endtask
    task shift_dr_chk(int n, bit [63:0] din, output bit [63:0] o); jtag.shift_dr(n, din, o); endtask
    task check_bypass(bit [3:0] ir);
      bit [3:0] cap; bit [63:0] din = {$urandom, $urandom}, o;
      jtag.shift_ir(ir, cap);
      expect_eq("IR capture", cap, 4'b0101);
      jtag.shift_dr(40, din, o);
      if (o[0] !== 0 || o[39:1] !== din[38:0])
        `uvm_error("CHECK", $sformatf("IR %b: DR is not a 1-bit bypass (in %h out %h)", ir, din[39:0], o[39:0]))
    endtask
    task run_phase(uvm_phase phase);
      bit [3:0] cap; bit [31:0] d; bit e;
      phase.raise_objection(this); wait_reset_done();
      jtag.trst_release(); jtag.idle(1);
      check_idcode("after TRST");
      check_bypass(IR_BYPASS);
      for (int c = 0; c < 16; c++) if (c != IR_IDCODE && c != IR_DBGACC) check_bypass(c[3:0]);
      jtag.shift_ir(IR_IDCODE, cap); check_idcode("selected by IR");
      repeat (20) begin
        // random TMS walk, then five TMS = 1 must reach Test-Logic-Reset (IR = IDCODE)
        jtag.shift_ir(IR_BYPASS, cap);
        jtag.tms_seq($urandom, $urandom_range(1, 32));
        jtag.tlr();
        check_idcode("after TMS reset");
      end
      jtag.shift_ir(IR_BYPASS, cap); jtag.trst(); jtag.idle(1);
      check_idcode("after TRST in BYPASS");
      // DBGACC
      jtag.shift_ir(IR_DBGACC, cap);
      jtag.read(D_ID, d);   expect_eq("monitor ID", d, MON_ID);
      jtag.read(X_ID, d);   expect_eq("CTI ID", d, CTI_ID);
      jtag.write(D_TRIG, 32'h1a5); jtag.read(D_TRIG, d); expect_eq("TRIG via JTAG", d, 32'h1a5);
      apb.read(D_TRIG, d); expect_eq("TRIG via APB", d, 32'h1a5);
      apb.write(D_TRIG, 32'h05a);  jtag.read(D_TRIG, d); expect_eq("TRIG written via APB", d, 32'h05a);
      jtag.write(X_INEN, 32'hbeef); jtag.read(X_INEN, d); expect_eq("CTI INEN", d, 32'hbeef);
      jtag.acc(0, 8'h1c, 0, d, e); if (!e) `uvm_error("CHECK", "unmapped monitor word: no PSLVERR via JTAG")
      jtag.acc(1, 8'hc0, 1, d, e); if (!e) `uvm_error("CHECK", "unmapped CTI word: no PSLVERR via JTAG")
      jtag.read(D_ID, d);   expect_eq("monitor ID after an error", d, MON_ID);
      // Capture-DR -> Exit1-DR -> Update-DR without shifting: a poll, no bus access
      repeat (3) begin jtag.tms_seq(5'b01101, 5); jtag.idle(4); end
      repeat (10) @(posedge vif.clk);
      if (log.q.size()) `uvm_error("CHECK", $sformatf("unshifted DBGACC scans made %0d bus transfers", log.q.size()))
      begin aes_fips_seq f = aes_fips_seq::type_id::create("fips"); f.start(env.agent.sqr); end   // the AES scoreboard needs ops
      repeat (10) @(posedge vif.clk);
      check_log_empty();
      phase.drop_objection(this);
    endtask
  endclass

  // JTAG and the external APB master on the debug bus at the same time, during
  // random AES traffic with the trace running; JTAG also pops trace entries.
  class aes_jtag_dbg_test extends aes_jtag_base_test;
    `uvm_component_utils(aes_jtag_dbg_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      bit [31:0] d; bit e; bit [15:0] inen;
      phase.raise_objection(this); wait_reset_done();
      jtag_start();
      apb.write(D_CTRL, C_TRACE | C_CNT);
      fork
        traffic();
        while (!traffic_done) begin
          repeat ($urandom_range(0, 30)) @(posedge vif.clk);
          if ($urandom_range(0, 3) == 0) apb.read(D_THI, d); else poke();
        end
        while (!traffic_done) begin
          case ($urandom_range(0, 9))
            0: begin jtag.read(D_ID, d); expect_eq("monitor ID", d, MON_ID); end
            1: begin jtag.read(X_ID, d); expect_eq("CTI ID", d, CTI_ID); end
            2: begin inen = $urandom; jtag.write(X_INEN, inen); jtag.read(X_INEN, d); expect_eq("CTI INEN", d, inen); end
            3: jtag.write(D_TRIG, $urandom);
            4: jtag.read(D_THI, d);
            5: jtag.acc(0, 8'h40 + 4 * $urandom_range(0, 15), 0, d, e);   // unmapped monitor words
            default: jtag.read(D_STATUS + 4 * $urandom_range(0, 8), d);  // STATUS .. CNT
          endcase
        end
      join
      repeat (20) @(posedge vif.clk);
      read_all(); jtag.read(D_CNT0, d); drain_apb();
      repeat (10) @(posedge vif.clk);
      check_log_empty();
      `uvm_info("JTAG", $sformatf("debug bus: %0d JTAG and %0d APB transfers", log.n_jtag, log.n_ext), UVM_NONE)
      phase.drop_objection(this);
    endtask
  endclass

  // Cross-trigger, programmed over JTAG:
  //  A. monitor trigger match -> ch0 -> freeze trace + cti_trig_out; INTACK resumes
  //  B. cti_trig_in pulse (asynchronous) -> ch1 -> dbg_irq; TRIGINSTATUS; INTACK
  //  C. SLVERR response -> ch2 -> freeze counters; INTACK
  //  D. APPPULSE ch3 -> dbg_irq; nothing with glben = 0
  class aes_cti_test extends aes_jtag_base_test;
    `uvm_component_utils(aes_cti_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    // wait up to n aclk cycles for cti_trig_out (irq = 0) or dbg_irq (irq = 1)
    task wait_out(string what, bit irq, int n);
      int i = 0;
      while ((irq ? bus.dbg_irq : bus.cti_trig_out) !== 1'b1) begin
        @(posedge vif.clk);
        if (++i > n) begin `uvm_error("CTI", {what, " did not rise"}) return; end
      end
    endtask
    task run_phase(uvm_phase phase);
      bit [31:0] d, c0, c1; int lvl;
      phase.raise_objection(this); wait_reset_done();
      jtag_start();
      // A
      jtag.write(X_INEN, 16'h0001);                       // in0 -> ch0
      jtag.write(X_OUTEN, 16'h0101);                      // ch0 -> out0, out2
      jtag.write(X_CTRL, 1);
      apb.write(D_TRIG, {1'b1, ADDR_CTRL});
      apb.write(D_CTRL, C_TRACE | C_CNT | C_TRIG);
      fork traffic(); wait_out("cti_trig_out (A)", 0, 1_000_000); join_any
      @(posedge vif.clk);
`ifndef GATE_LEVEL   // internal; the frozen trace level below checks it from the ports
      if (!bus.trig_out[0]) `uvm_error("CTI", "trace not frozen with cti_trig_out")
`endif
      wait (traffic_done);
      apb.read(D_STATUS, d); lvl = d[4:0];
      if (!d[8]) `uvm_error("CTI", "monitor trigger not recorded")
      if (lvl < 1 || lvl > 2) `uvm_error("CTI", $sformatf("frozen trace holds %0d entries, expected the trigger transaction (1-2)", lvl))
      jtag.read(X_OUTST, d); expect_eq("TRIGOUTSTATUS (A)", d, 4'b0101);
      jtag.read(X_INST, d); if (!d[0]) `uvm_error("CTI", "TRIGINSTATUS[0] not set")
      jtag.write(X_ACK, 4'b0101); jtag.read(X_OUTST, d); expect_eq("TRIGOUTSTATUS after INTACK", d, 0);
      if (bus.cti_trig_out) `uvm_error("CTI", "cti_trig_out still high after INTACK")
      jtag.write(X_INST, 4'hf); jtag.read(X_INST, d); expect_eq("TRIGINSTATUS after clear", d, 0);
      drain_apb();
      // B
      jtag.write(X_INEN, 16'h2000);                       // in3 -> ch1
      jtag.write(X_OUTEN, 16'h2000);                      // ch1 -> out3
      #(3.7ns); bus.cti_trig_in = 1; #(23.3ns); bus.cti_trig_in = 0;
      wait_out("dbg_irq (B)", 1, 10);
      jtag.read(X_INST, d); expect_eq("TRIGINSTATUS (B)", d, 4'b1000);
      jtag.write(X_ACK, 4'b1000);
      @(posedge vif.clk); if (bus.dbg_irq) `uvm_error("CTI", "dbg_irq still high after INTACK")
      jtag.write(X_INST, 4'hf);
      // C
      jtag.write(X_INEN, 16'h0400);                       // in2 -> ch2
      jtag.write(X_OUTEN, 16'h0040);                      // ch2 -> out1
      apb.write(D_CTRL, C_TRACE | C_CNT);
      begin aes_axi_strobe_seq s = aes_axi_strobe_seq::type_id::create("strb"); s.start(env.agent.sqr); end
      repeat (4) @(posedge vif.clk);
`ifndef GATE_LEVEL   // internal; the counter reads below check it from the ports
      if (!bus.trig_out[1]) `uvm_error("CTI", "counters not frozen after SLVERR")
`endif
      apb.read(D_CNT0, c0); repeat (50) @(posedge vif.clk); apb.read(D_CNT0, c1);
      expect_eq("cycle counter while frozen", c1, c0);
      jtag.write(X_ACK, 4'b0010);
      apb.read(D_CNT0, c0); repeat (50) @(posedge vif.clk); apb.read(D_CNT0, c1);
      if (c1 <= c0) `uvm_error("CTI", "cycle counter did not resume after INTACK")
      // D
      jtag.write(X_INEN, 0); jtag.write(X_OUTEN, 16'h8000);   // ch3 -> out3
      jtag.write(X_APP, 4'b1000);
      wait_out("dbg_irq (D)", 1, 4);
      jtag.write(X_ACK, 4'b1000); jtag.write(X_CTRL, 0); jtag.write(X_APP, 4'b1000);
      repeat (10) @(posedge vif.clk);
      if (bus.dbg_irq) `uvm_error("CTI", "APPPULSE set dbg_irq with glben = 0")
      read_all(); drain_apb();
      check_log_empty();
      phase.drop_objection(this);
    endtask
  endclass

  // Both debug masters and AES traffic at once, checked from the ports only (written
  // for gate-level runs, passes on RTL too). Each master owns its registers: APB
  // writes and reads back the monitor's TRIG; JTAG writes and reads back the CTI's
  // INEN / OUTEN (channel gate off, so they act on nothing), reads both ID registers
  // and the monitor's cycle counter, which must increase from read to read.
  class aes_jtag_gls_test extends aes_jtag_base_test;
    `uvm_component_utils(aes_jtag_gls_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      bit [31:0] d, cyc, last_cyc = 0; bit e; bit [15:0] v16; bit [8:0] v9;
      int unsigned n_apb = 0, n_jtag = 0;
      phase.raise_objection(this); wait_reset_done();
      jtag_start();
      apb.write(D_CTRL, C_TRACE | C_CNT);
      fork
        traffic();
        while (!traffic_done) begin
          v9 = $urandom; apb.write(D_TRIG, v9); apb.read(D_TRIG, d); expect_eq("TRIG via APB", d, v9);
          apb.read(D_ID, d); expect_eq("monitor ID via APB", d, MON_ID);
          n_apb += 3;
          repeat ($urandom_range(0, 20)) @(posedge vif.clk);
        end
        while (!traffic_done) begin
          case ($urandom_range(0, 4))
            0: begin jtag.read(D_ID, d); expect_eq("monitor ID via JTAG", d, MON_ID); end
            1: begin jtag.read(X_ID, d); expect_eq("CTI ID via JTAG", d, CTI_ID); end
            2: begin v16 = $urandom; jtag.write(X_INEN, v16); jtag.read(X_INEN, d); expect_eq("CTI INEN", d, v16); n_jtag++; end
            3: begin v16 = $urandom; jtag.write(X_OUTEN, v16); jtag.read(X_OUTEN, d); expect_eq("CTI OUTEN", d, v16); n_jtag++; end
            4: begin
                 jtag.read(D_CNT0, cyc);
                 if (cyc <= last_cyc) `uvm_error("CHECK", $sformatf("cycle counter via JTAG went %0d -> %0d", last_cyc, cyc))
                 last_cyc = cyc;
               end
          endcase
          n_jtag++;
        end
      join
      jtag.acc(0, 8'h1c, 0, d, e); if (!e) `uvm_error("CHECK", "unmapped monitor word: no PSLVERR via JTAG")
      jtag.acc(1, 8'hc0, 1, d, e); if (!e) `uvm_error("CHECK", "unmapped CTI word: no PSLVERR via JTAG")
      jtag.read(D_TRIG, d); apb.read(D_TRIG, cyc); expect_eq("TRIG seen by JTAG and APB", d, cyc);
      `uvm_info("JTAG", $sformatf("ports-only check: %0d JTAG and %0d APB accesses during AES traffic", n_jtag, n_apb), UVM_NONE)
      phase.drop_objection(this);
    endtask
  endclass
endpackage
