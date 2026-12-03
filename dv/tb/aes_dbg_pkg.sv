// Testbench for the debug monitor of aes_axi4l_dbg (DBG=1 in run.sh):
//  - aes_dbg_model: cycle-level reference model of pnr_opt/rtl_ext/aes_dbg_mon.v
//    written from its specification (queues instead of pointers). It observes the
//    AXI, APB and AXI-Stream ports and checks every APB read (data and PSLVERR) and
//    every AXI-Stream cycle (TVALID, TDATA, TLAST) against its prediction.
//  - aes_apb_master: APB3 master tasks; aes_axis_sink: random TREADY.
//  - tests: APB drain under random AES traffic, AXI-Stream drain with random
//    backpressure and stream_en / trace_clr changes during pending beats, trigger.
// The AES traffic is the existing random sequence (AXI driver with random
// AW/W order and B/R backpressure); the AES scoreboard keeps checking results.
package aes_dbg_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  import aes_tb_pkg::*;

  localparam int DEPTH = 16;
  localparam bit [7:0] D_ID = 8'h00, D_CTRL = 8'h04, D_TRIG = 8'h08, D_STATUS = 8'h0c,
                       D_OVF = 8'h10, D_TLO = 8'h14, D_THI = 8'h18, D_CNT0 = 8'h20;
  localparam bit [31:0] C_TRACE = 1, C_STREAM = 2, C_CNT = 4, C_TRIG = 8, C_CNT_CLR = 32'h100, C_TRACE_CLR = 32'h200;

  // ---------------------------------------------------------------- reference model
  class aes_dbg_model extends uvm_component;
    `uvm_component_utils(aes_dbg_model)
    virtual dbg_obs_if o;
    // state
    bit [1:0]  sync;
    bit        p_aw_v, p_w_v; bit [7:0] p_aw; bit [15:0] p_w;
    bit [23:0] wq[$]; bit [7:0] rq[$];
    bit        trace_en, stream_en, cnt_en, trig_en, triggered, tv_hold;
    bit [8:0]  trig;
    bit [63:0] fifo[$];
    bit [31:0] ts, ovf, cnt[8];
    // statistics / coverage
    int unsigned n_frozen;
    int unsigned n_apb_rd, n_axis_beats, n_apb_pops, n_dropped, n_both, n_clr_pending, n_stop_pending, n_trig, max_level;
    bit cv_pop_axis, cv_pop_apb, cv_ovf, cv_both, cv_clr_pend, cv_stop_pend, cv_trig, cv_full, cv_slverr;
    covergroup cg;
      option.per_instance = 1;
      cp_pop_axis: coverpoint cv_pop_axis { bins hit = {1}; }
      cp_pop_apb:  coverpoint cv_pop_apb  { bins hit = {1}; }
      cp_ovf:      coverpoint cv_ovf      { bins hit = {1}; }
      cp_both:     coverpoint cv_both     { bins hit = {1}; }
      cp_clr_pend: coverpoint cv_clr_pend { bins hit = {1}; }
      cp_stop_pend: coverpoint cv_stop_pend { bins hit = {1}; }
      cp_trig:     coverpoint cv_trig     { bins hit = {1}; }
      cp_full:     coverpoint cv_full     { bins hit = {1}; }
      cp_slverr:   coverpoint cv_slverr   { bins hit = {1}; }
    endgroup

    function new(string name, uvm_component parent); super.new(name, parent); cg = new(); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual dbg_obs_if)::get(this, "", "dbg_obs", o)) `uvm_fatal("NOVIF", "no dbg_obs")
    endfunction

    function void reset_state();
      p_aw_v = 0; p_w_v = 0; wq.delete(); rq.delete();
      trace_en = 0; stream_en = 0; cnt_en = 0; trig_en = 0; triggered = 0; tv_hold = 0; trig = 0;
      fifo.delete(); ts = 0; ovf = 0; foreach (cnt[i]) cnt[i] = 0;
    endfunction

    function bit mapped(bit [7:0] a); return a[7:2] <= 6'h06 || (a[7:2] >= 6'h08 && a[7:2] <= 6'h0f); endfunction

    function bit [31:0] reg_value(bit [7:0] a);
      int l = fifo.size();
      case (a[7:2])
        6'h00: return 32'hAE5D_0001;
        6'h01: return {28'h0, trig_en, cnt_en, stream_en, trace_en};
        6'h02: return {23'h0, trig};
        6'h03: return {20'h0, tv_hold, l == 0, l == DEPTH, triggered, 3'b0, 5'(l)};
        6'h04: return ovf;
        6'h05: return l ? fifo[0][31:0] : 0;
        6'h06: return l ? fifo[0][63:32] : 0;
        default: return (a[7:2] >= 6'h08 && a[7:2] <= 6'h0f) ? cnt[a[4:2]] : 0;
      endcase
    endfunction

    task run_phase(uvm_phase phase);
      reset_state(); sync = 0;
      forever begin
        @(o.cb);
        if (!o.cb.aresetn) begin sync = 0; reset_state(); continue; end
        if (!sync[1]) begin sync = {sync[0], 1'b1}; reset_state(); continue; end
        step();
      end
    endtask

    function void step();
      // ------------------------------------------------ sampled inputs
      bit aw_f = o.cb.awvalid && o.cb.awready, w_f = o.cb.wvalid && o.cb.wready;
      bit b_f  = o.cb.bvalid && o.cb.bready,   ar_f = o.cb.arvalid && o.cb.arready;
      bit r_f  = o.cb.rvalid && o.cb.rready;
      bit apb_acc = o.cb.psel && o.cb.penable;
      bit apb_wr = apb_acc && o.cb.pwrite, apb_rd = apb_acc && !o.cb.pwrite;
      bit [7:0] pa = o.cb.paddr; bit [31:0] pd = o.cb.pwdata;
      bit ctrl_wr = apb_wr && pa[7:2] == D_CTRL[7:2];
      bit cnt_clr = ctrl_wr && pd[8], trace_clr = ctrl_wr && pd[9];
      bit pair = (aw_f || p_aw_v) && (w_f || p_w_v);
      bit [7:0] pair_a = aw_f ? o.cb.awaddr[9:2] : p_aw;
      bit [15:0] pair_d = w_f ? o.cb.wdata[15:0] : p_w;
      bit exp_tvalid = fifo.size() > 0 && (stream_en || tv_hold);
      bit pending = exp_tvalid && !o.cb.tready;
      bit pop_axis = exp_tvalid && o.cb.tready;
      bit pop_apb = apb_rd && pa[7:2] == D_THI[7:2] && !stream_en && !tv_hold && fifo.size() > 0;
      bit [63:0] cap[$]; bit [7:0] inc; bit t_wr, t_rd, arm0;
      int room;

      // ------------------------------------------------ check outputs (state before this edge)
      if (apb_acc) begin
        if (o.cb.pslverr !== !mapped(pa))
          `uvm_error("DBGMOD", $sformatf("APB %s 0x%02h: PSLVERR=%b, expected %b", o.cb.pwrite ? "write" : "read", pa, o.cb.pslverr, !mapped(pa)))
        if (!mapped(pa)) cv_slverr = 1;
        if (apb_rd) begin
          n_apb_rd++;
          if (o.cb.prdata !== reg_value(pa))
            `uvm_error("DBGMOD", $sformatf("APB read 0x%02h = %h, expected %h", pa, o.cb.prdata, reg_value(pa)))
        end
      end
      if (o.cb.tvalid !== exp_tvalid)
        `uvm_error("DBGMOD", $sformatf("TVALID=%b, expected %b (level %0d)", o.cb.tvalid, exp_tvalid, fifo.size()))
      else if (exp_tvalid) begin
        if (o.cb.tdata !== fifo[0]) `uvm_error("DBGMOD", $sformatf("TDATA=%h, expected %h", o.cb.tdata, fifo[0]))
        if (o.cb.tlast !== (fifo.size() == 1)) `uvm_error("DBGMOD", $sformatf("TLAST=%b with %0d entries", o.cb.tlast, fifo.size()))
      end

      // ------------------------------------------------ trace capture (from the state before the edge)
      t_wr = b_f && wq.size() && wq[0][23:16] == trig[7:0] && trig[8];
      t_rd = r_f && rq.size() && rq[0] == trig[7:0] && !trig[8];
      arm0 = !trig_en || triggered;
      // cross-trigger freeze (aes_axi4l_jtag): no capture, counters hold
      if (trace_en && !o.cb.freeze_trace && b_f && (arm0 || t_wr))        cap.push_back({ts, 1'b1, o.cb.bresp, 5'b0, wq[0]});
      if (trace_en && !o.cb.freeze_trace && r_f && (arm0 || t_wr || t_rd)) cap.push_back({ts, 1'b0, o.cb.rresp, 5'b0, rq[0], o.cb.rdata[15:0]});
      if (b_f && r_f) begin n_both++; cv_both = 1; end
      if (o.cb.freeze_trace && trace_en && (b_f || r_f)) n_frozen++;
      inc = {pair && pair_a == 8'h08 && pair_d[1:0] != 0,
             (o.cb.bvalid && !o.cb.bready) || (o.cb.rvalid && !o.cb.rready),
             o.cb.arvalid && !o.cb.arready,
             (o.cb.awvalid && !o.cb.awready) || (o.cb.wvalid && !o.cb.wready),
             (b_f && o.cb.bresp == 2'b10) || (r_f && o.cb.rresp == 2'b10),
             r_f, b_f, 1'b1};
      if (pending && ctrl_wr && !pd[1]) begin n_stop_pending++; cv_stop_pend = 1; end

      // ------------------------------------------------ update
      // in-flight queues
      if (b_f) begin if (!wq.size()) `uvm_error("DBGMOD", "B without a paired write") else void'(wq.pop_front()); end
      if (r_f) begin if (!rq.size()) `uvm_error("DBGMOD", "R without a read address") else void'(rq.pop_front()); end
      if (pair) begin wq.push_back({pair_a, pair_d}); p_aw_v = 0; p_w_v = 0; end
      else begin
        if (aw_f) begin p_aw_v = 1; p_aw = o.cb.awaddr[9:2]; end
        if (w_f)  begin p_w_v = 1;  p_w = o.cb.wdata[15:0]; end
      end
      if (ar_f) rq.push_back(o.cb.araddr[9:2]);
      // FIFO
      if (trace_clr) begin
        if (pending) begin n_clr_pending++; cv_clr_pend = 1; end
        if (pop_axis) void'(fifo.pop_front());
        if (pending) fifo = fifo[0:0]; else fifo.delete();
        ovf = 0; triggered = 0;
      end else begin
        if (trace_en && trig_en && (t_wr || t_rd)) begin if (!triggered) n_trig++; triggered = 1; cv_trig = 1; end
        room = DEPTH - fifo.size();
        if (pop_axis) begin void'(fifo.pop_front()); n_axis_beats++; cv_pop_axis = 1; end
        if (pop_apb)  begin void'(fifo.pop_front()); n_apb_pops++;  cv_pop_apb = 1; end
        foreach (cap[i]) begin
          if (i < room) fifo.push_back(cap[i]);
          else begin ovf++; n_dropped++; cv_ovf = 1; end
        end
        if (fifo.size() > max_level) max_level = fifo.size();
        if (fifo.size() == DEPTH) cv_full = 1;
      end
      tv_hold = pending;
      // counters (with the enable of the cycle before this edge)
      foreach (cnt[i]) if (cnt_clr) cnt[i] = 0; else if (cnt_en && !o.cb.freeze_cnt && inc[i]) cnt[i]++;
      // control (last: every update above uses the values before this edge)
      if (ctrl_wr) begin trace_en = pd[0]; stream_en = pd[1]; cnt_en = pd[2]; trig_en = pd[3]; end
      if (apb_wr && pa[7:2] == D_TRIG[7:2]) trig = pd[8:0];
      ts++;
      cg.sample();
    endfunction

    function void report_phase(uvm_phase phase);
      `uvm_info("DBGMOD", $sformatf("checked %0d APB reads, %0d stream beats; %0d APB pops, %0d entries dropped, %0d B+R same cycle, %0d clears with a pending beat, %0d stream stops with a pending beat, %0d triggers, %0d responses not captured (frozen), max level %0d, coverage %.1f%%",
                n_apb_rd, n_axis_beats, n_apb_pops, n_dropped, n_both, n_clr_pending, n_stop_pending, n_trig, n_frozen, max_level, cg.get_inst_coverage()), UVM_NONE)
    endfunction
  endclass

  // ---------------------------------------------------------------- APB master
  class aes_apb_master extends uvm_component;
    `uvm_component_utils(aes_apb_master)
    virtual apb_if vif;
    semaphore lock = new(1);
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual apb_if)::get(this, "", "apb_vif", vif)) `uvm_fatal("NOVIF", "no apb_vif")
    endfunction
    task run_phase(uvm_phase phase);
      vif.drv_cb.psel <= 0; vif.drv_cb.penable <= 0; vif.drv_cb.pwrite <= 0;
      vif.drv_cb.paddr <= 0; vif.drv_cb.pwdata <= 0;
    endtask
    task xfer(bit wr, bit [7:0] a, bit [31:0] d, output bit [31:0] rd, output bit err);
      lock.get();
      @(vif.drv_cb);
      vif.drv_cb.psel <= 1; vif.drv_cb.penable <= 0; vif.drv_cb.pwrite <= wr;
      vif.drv_cb.paddr <= a; vif.drv_cb.pwdata <= wr ? d : $urandom;
      @(vif.drv_cb);
      vif.drv_cb.penable <= 1;
      do @(vif.drv_cb); while (!vif.drv_cb.pready);
      rd = vif.drv_cb.prdata; err = vif.drv_cb.pslverr;
      vif.drv_cb.psel <= 0; vif.drv_cb.penable <= 0;
      lock.put();
    endtask
    task write(bit [7:0] a, bit [31:0] d); bit [31:0] x; bit e; xfer(1, a, d, x, e); endtask
    task read(bit [7:0] a, output bit [31:0] d); bit e; xfer(0, a, 0, d, e); endtask
  endclass

  // ---------------------------------------------------------------- AXI-Stream sink
  class aes_axis_sink extends uvm_component;
    `uvm_component_utils(aes_axis_sink)
    virtual axis_if vif;
    int unsigned ready_pct = 70;   // TREADY probability per cycle
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual axis_if)::get(this, "", "axis_vif", vif)) `uvm_fatal("NOVIF", "no axis_vif")
    endfunction
    task run_phase(uvm_phase phase);
      forever begin
        vif.drv_cb.tready <= ($urandom_range(1, 100) <= ready_pct);
        @(vif.drv_cb);
      end
    endtask
  endclass

  // ---------------------------------------------------------------- tests
  class aes_dbg_base_test extends aes_base_test;
    `uvm_component_utils(aes_dbg_base_test)
    aes_dbg_model model; aes_apb_master apb; aes_axis_sink sink;
    int unsigned n_ops = 40;
    bit traffic_done;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
`ifndef GATE_LEVEL   // the model observes the monitor's own APB port, not a port of the flat netlist
      model = aes_dbg_model::type_id::create("model", this);
`endif
      apb = aes_apb_master::type_id::create("apb", this);
      sink = aes_axis_sink::type_id::create("sink", this);
      void'($value$plusargs("N_OPS=%d", n_ops));
    endfunction
    task traffic();
      aes_rand_seq s = aes_rand_seq::type_id::create("traffic");
      s.n_ops = n_ops; s.start(env.agent.sqr); traffic_done = 1;
    endtask
    // Random debug-port activity: status, counters, OVF, an unmapped address.
    task poke();
      bit [31:0] d;
      case ($urandom_range(0, 9))
        0, 1, 2: apb.read(D_STATUS, d);
        3, 4:    apb.read(D_CNT0 + 4 * $urandom_range(0, 7), d);
        5:       apb.read(D_OVF, d);
        6:       apb.read(D_TLO, d);
        7:       apb.read(8'h1c + 4 * $urandom_range(0, 0), d);   // unmapped (word 7)
        8:       apb.read(D_ID, d);
        9:       apb.read(8'h40 + 4 * $urandom_range(0, 47), d); // unmapped (words 0x10-0x3f)
      endcase
    endtask
    task drain_apb();
      bit [31:0] st, d;
      forever begin
        apb.read(D_STATUS, st);
        if (st[10]) break;
        apb.read(D_TLO, d); apb.read(D_THI, d);
      end
    endtask
    task read_all();
      bit [31:0] d;
      apb.read(D_ID, d); apb.read(D_CTRL, d); apb.read(D_TRIG, d); apb.read(D_STATUS, d); apb.read(D_OVF, d);
      for (int i = 0; i < 8; i++) apb.read(D_CNT0 + 4 * i, d);
    endtask
  endclass

  // APB mode: trace + counters on, the FIFO drained over APB at random times while
  // AES traffic runs (it overflows when the drain is slow); occasional clears.
  class aes_dbg_apb_test extends aes_dbg_base_test;
    `uvm_component_utils(aes_dbg_apb_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this); wait_reset_done();
      read_all();
      apb.write(D_CTRL, C_TRACE | C_CNT);
      fork
        traffic();
        while (!traffic_done) begin
          bit [31:0] st, d;
          repeat ($urandom_range(0, 80)) @(posedge vif.clk);
          case ($urandom_range(0, 9))
            0:       apb.write(D_CTRL, C_TRACE | C_CNT | C_CNT_CLR);
            1:       apb.write(D_CTRL, C_TRACE | C_CNT | C_TRACE_CLR);
            2, 3:    poke();
            default: begin
              apb.read(D_STATUS, st);
              repeat ($urandom_range(1, 8)) begin apb.read(D_TLO, d); apb.read(D_THI, d); end
            end
          endcase
        end
      join
      repeat (20) @(posedge vif.clk);
      read_all(); drain_apb(); read_all();
      phase.drop_objection(this);
    endtask
  endclass

  // AXI-Stream mode: random TREADY; stream_en toggled off/on and trace_clr issued at
  // random times (also while a beat is pending); TRACE_HI reads must not pop then.
  class aes_dbg_stream_test extends aes_dbg_base_test;
    `uvm_component_utils(aes_dbg_stream_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this); wait_reset_done();
      sink.ready_pct = 40;
      apb.write(D_CTRL, C_TRACE | C_STREAM | C_CNT);
      fork
        traffic();
        while (!traffic_done) begin
          bit [31:0] d;
          repeat ($urandom_range(0, 60)) @(posedge vif.clk);
          case ($urandom_range(0, 7))
            0: begin apb.write(D_CTRL, C_TRACE | C_CNT); repeat ($urandom_range(0, 40)) @(posedge vif.clk);
                     apb.write(D_CTRL, C_TRACE | C_STREAM | C_CNT); end
            1: apb.write(D_CTRL, C_TRACE | C_STREAM | C_CNT | C_TRACE_CLR);
            2: begin apb.read(D_THI, d); apb.read(D_TLO, d); end
            3: sink.ready_pct = $urandom_range(0, 100);
            default: poke();
          endcase
        end
      join
      sink.ready_pct = 100;
      repeat (100) @(posedge vif.clk);
      read_all();
      phase.drop_objection(this);
    endtask
  endclass

  // Trigger: capture starts at the first write to CTRL (word 0x08); then a read
  // trigger on STATUS (word 0x09) after a clear.
  class aes_dbg_trig_test extends aes_dbg_base_test;
    `uvm_component_utils(aes_dbg_trig_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      bit [31:0] d;
      phase.raise_objection(this); wait_reset_done();
      apb.write(D_TRIG, {1'b1, ADDR_CTRL});
      apb.write(D_CTRL, C_TRACE | C_CNT | C_TRIG);
      n_ops = n_ops / 2; traffic();
      drain_apb(); read_all();
      apb.write(D_TRIG, {1'b0, ADDR_STATUS});
      apb.write(D_CTRL, C_TRACE | C_CNT | C_TRIG | C_TRACE_CLR);
      traffic_done = 0; traffic();
      read_all(); drain_apb();
      phase.drop_objection(this);
    endtask
  endclass
endpackage
