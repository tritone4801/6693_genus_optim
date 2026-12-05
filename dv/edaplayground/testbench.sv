// AES UVM testbench, concatenated from dv/tb. C reference model: aes_ref.c (DPI-C).

// ===== aes_if.sv =====
// Bus interface of the secworks AES top: single-cycle cs/we access,
// combinational read_data during the access cycle.
interface aes_if (input logic clk);
  logic        reset_n;
  logic        cs;
  logic        we;
  logic [7:0]  address;
  logic [31:0] write_data;
  logic [31:0] read_data;

  // Driver: outputs change AES_DRV_SKEW ns after the edge (1 ns for RTL at 10 ns;
  // gate-level at 1 ns uses 0.3, inside the IO-latency-shifted STA input window, see run.sh);
  // read_data is sampled at the end of the access cycle (#1step before the next edge).
`ifndef AES_DRV_SKEW
`define AES_DRV_SKEW 1
`endif
  clocking drv_cb @(posedge clk);
    default input #1step output #(`AES_DRV_SKEW);
    output cs, we, address, write_data;
    input  read_data;
  endclocking

  clocking mon_cb @(posedge clk);
    default input #1step;
    input reset_n, cs, we, address, write_data, read_data;
  endclocking
endinterface

// ===== axi4l_if.sv =====
// AXI4-Lite master-side interface for aes_axi4l (32-bit data, 10-bit byte address).
interface axi4l_if (input logic aclk, input logic aresetn);
  logic [9:0]  awaddr;  logic [2:0] awprot; logic awvalid, awready;
  logic [31:0] wdata;   logic [3:0] wstrb;  logic wvalid,  wready;
  logic [1:0]  bresp;   logic bvalid, bready;
  logic [9:0]  araddr;  logic [2:0] arprot; logic arvalid, arready;
  logic [31:0] rdata;   logic [1:0] rresp;  logic rvalid,  rready;

`ifndef AES_DRV_SKEW
`define AES_DRV_SKEW 1
`endif
  clocking drv_cb @(posedge aclk);
    default input #1step output #(`AES_DRV_SKEW);
    output awaddr, awprot, awvalid, wdata, wstrb, wvalid, bready, araddr, arprot, arvalid, rready;
    input  awready, wready, bresp, bvalid, arready, rdata, rresp, rvalid;
  endclocking

  clocking mon_cb @(posedge aclk);
    default input #1step;
    input aresetn, awaddr, awvalid, awready, wdata, wstrb, wvalid, wready, bresp, bvalid, bready,
          araddr, arvalid, arready, rdata, rresp, rvalid, rready;
  endclocking
endinterface

// ===== aes_lp_if.sv =====
// Power-control sideband of aes_lp_top (power-down request and observed state).
interface aes_lp_if (input logic clk);
  logic       pwr_down_req;
  logic [2:0] pwr_state;     // 0 ON, 1 ISO, 2 OFF, 3 UP, 4 REL (aes_pmu)
  logic       core_pwr_en, core_iso_en;
endinterface

// ===== aes_tb_pkg.sv =====
// UVM environment for the secworks AES top (aes.v).
//   bus layer  : aes_bus_item / driver / monitor   (one register access)
//   op layer   : aes_op_seq                         (key -> init -> block -> next -> result)
//   checking   : aes_scoreboard predicts every result with the C model via DPI-C,
//                tracking the register state from monitored traffic only.
package aes_tb_pkg;   // not "aes_pkg": that name is taken by the OpenTitan Canright package
  import uvm_pkg::*;
  `include "uvm_macros.svh"

  // Register map (aes.v)
  localparam bit [7:0] ADDR_NAME0 = 8'h00, ADDR_NAME1 = 8'h01, ADDR_VERSION = 8'h02;
  localparam bit [7:0] ADDR_CTRL = 8'h08, ADDR_STATUS = 8'h09, ADDR_CONFIG = 8'h0a;
  localparam bit [7:0] ADDR_KEY0 = 8'h10, ADDR_BLOCK0 = 8'h20, ADDR_RESULT0 = 8'h30;
  localparam bit [31:0] CORE_NAME0 = 32'h61657320, CORE_NAME1 = 32'h20202020, CORE_VERSION = 32'h302e3630;

  import "DPI-C" function void dpi_aes(input int encdec, input int keylen, input bit [255:0] key,
                                       input bit [127:0] block, output bit [127:0] result);

  // ---------------------------------------------------------------- bus item
  class aes_bus_item extends uvm_sequence_item;
    rand bit          we;
    rand bit [7:0]    addr;
    rand bit [31:0]   wdata;
    rand int unsigned delay;      // idle cycles before the access
    logic [31:0]      rdata;        // 4-state: an X on the bus must not read as 0
    bit               is_reset;   // monitor-only: reset_n was asserted
    bit [3:0]         wstrb = 4'hf;  // AXI only: write strobes (aes.v has no byte enables)
    bit [1:0]         resp;          // AXI only: BRESP / RRESP
    constraint c_delay { delay inside {[0:3]}; }
    `uvm_object_utils_begin(aes_bus_item)
      `uvm_field_int(we, UVM_ALL_ON) `uvm_field_int(addr, UVM_ALL_ON)
      `uvm_field_int(wdata, UVM_ALL_ON) `uvm_field_int(rdata, UVM_ALL_ON)
      `uvm_field_int(is_reset, UVM_ALL_ON)
      `uvm_field_int(wstrb, UVM_ALL_ON) `uvm_field_int(resp, UVM_ALL_ON)
    `uvm_object_utils_end
    function new(string name = "aes_bus_item"); super.new(name); endfunction
  endclass

  typedef uvm_sequencer #(aes_bus_item) aes_sequencer;

  // ---------------------------------------------------------------- driver
  class aes_driver extends uvm_driver #(aes_bus_item);
    `uvm_component_utils(aes_driver)
    virtual aes_if vif;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual aes_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no vif")
    endfunction
    task run_phase(uvm_phase phase);
      vif.drv_cb.cs <= 1'b0; vif.drv_cb.we <= 1'b0;
      vif.drv_cb.address <= '0; vif.drv_cb.write_data <= '0;
      forever begin
        seq_item_port.get_next_item(req);
        repeat (req.delay) @(vif.drv_cb);
        @(vif.drv_cb);
        vif.drv_cb.cs <= 1'b1; vif.drv_cb.we <= req.we;
        vif.drv_cb.address <= req.addr; vif.drv_cb.write_data <= req.we ? req.wdata : $urandom;
        @(vif.drv_cb);
        req.rdata = vif.drv_cb.read_data;
        vif.drv_cb.cs <= 1'b0; vif.drv_cb.we <= 1'b0;
        seq_item_port.item_done();
      end
    endtask
  endclass

  // ---------------------------------------------------------------- monitor
  class aes_monitor extends uvm_monitor;
    `uvm_component_utils(aes_monitor)
    virtual aes_if vif;
    uvm_analysis_port #(aes_bus_item) ap;
    function new(string name, uvm_component parent); super.new(name, parent); ap = new("ap", this); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual aes_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no vif")
    endfunction
    task run_phase(uvm_phase phase);
      bit in_reset = 0;
      forever begin
        @(vif.mon_cb);
        if (!vif.mon_cb.reset_n) begin
          if (!in_reset) begin
            aes_bus_item r = aes_bus_item::type_id::create("reset");
            r.is_reset = 1; ap.write(r);
          end
          in_reset = 1;
        end else begin
          in_reset = 0;
          if (vif.mon_cb.cs) begin
            aes_bus_item t = aes_bus_item::type_id::create("tr");
            t.we = vif.mon_cb.we; t.addr = vif.mon_cb.address;
            t.wdata = vif.mon_cb.write_data; t.rdata = vif.mon_cb.read_data;
            ap.write(t);
          end
        end
      end
    endtask
  endclass


  // ---------------------------------------------------------------- AXI4-Lite driver
  // One register access per item, through aes_axi4l. Randomized per access: AW/W order
  // (AW first, W first, together) and gap, BREADY/RREADY asserted early or 0-3 cycles
  // after VALID (backpressure). A reset aborts the access in progress (the wrapper drops
  // it): every wait loop also ends when the reset count changes.
  class aes_axi_driver extends uvm_driver #(aes_bus_item);
    `uvm_component_utils(aes_axi_driver)
    virtual axi4l_if vif;
    int unsigned n_resets, start_resets;
    function bit aborted(); return n_resets != start_resets || vif.aresetn !== 1'b1; endfunction
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual axi4l_if)::get(this, "", "axi_vif", vif)) `uvm_fatal("NOVIF", "no axi_vif")
    endfunction
    task idle();
      vif.drv_cb.awvalid <= 0; vif.drv_cb.wvalid <= 0; vif.drv_cb.arvalid <= 0;
      vif.drv_cb.bready <= 0;  vif.drv_cb.rready <= 0;
      vif.drv_cb.awprot <= 0;  vif.drv_cb.arprot <= 0;
      vif.drv_cb.awaddr <= 0;  vif.drv_cb.araddr <= 0; vif.drv_cb.wdata <= 0; vif.drv_cb.wstrb <= 0;
    endtask
    task run_phase(uvm_phase phase);
      idle();
      // A reset clears the master's VALIDs at once, as a real master is reset (AXI: VALID low
      // during reset), so no VALID is dropped later without a handshake.
      fork forever begin
        @(negedge vif.aresetn); n_resets++;
        vif.awvalid = 1'b0; vif.wvalid = 1'b0; vif.arvalid = 1'b0;
      end join_none
      forever begin
        seq_item_port.get_next_item(req);
        repeat (req.delay) @(vif.drv_cb);
        while (vif.aresetn !== 1'b1) @(vif.drv_cb);   // no access starts while reset is asserted
        start_resets = n_resets;
        if (req.we) do_write(req); else do_read(req);
        if (aborted()) idle();
        seq_item_port.item_done();
      end
    endtask
    // Response channel: READY early (before VALID) or 0-3 cycles after VALID.
    task wait_resp(bit is_b);
      bit early = $urandom_range(0, 1); int unsigned d = $urandom_range(0, 3);
      if (early) begin
        if (is_b) vif.drv_cb.bready <= 1; else vif.drv_cb.rready <= 1;
        do @(vif.drv_cb); while (!(is_b ? vif.drv_cb.bvalid : vif.drv_cb.rvalid) && !aborted());
      end else begin
        do @(vif.drv_cb); while (!(is_b ? vif.drv_cb.bvalid : vif.drv_cb.rvalid) && !aborted());
        repeat (d) @(vif.drv_cb);
        if (is_b) vif.drv_cb.bready <= 1; else vif.drv_cb.rready <= 1;
        @(vif.drv_cb);
      end
      if (is_b) vif.drv_cb.bready <= 0; else vif.drv_cb.rready <= 0;
    endtask
    task do_write(aes_bus_item t);
      int unsigned order = $urandom_range(0, 2), gap = $urandom_range(1, 2);
      @(vif.drv_cb);
      fork
        begin
          if (order == 1) repeat (gap) @(vif.drv_cb);
          if (!aborted()) begin   // a reset during the gap ends the access before VALID
            vif.drv_cb.awvalid <= 1; vif.drv_cb.awaddr <= {t.addr, 2'b00};
            do @(vif.drv_cb); while (!vif.drv_cb.awready && !aborted());
            vif.drv_cb.awvalid <= 0;
          end
        end
        begin
          if (order == 0) repeat (gap) @(vif.drv_cb);
          if (!aborted()) begin
            vif.drv_cb.wvalid <= 1; vif.drv_cb.wdata <= t.wdata; vif.drv_cb.wstrb <= t.wstrb;
            do @(vif.drv_cb); while (!vif.drv_cb.wready && !aborted());
            vif.drv_cb.wvalid <= 0;
          end
        end
      join
      if (!aborted()) wait_resp(1);
      t.resp = vif.drv_cb.bresp;
    endtask
    task do_read(aes_bus_item t);
      @(vif.drv_cb);
      if (aborted()) return;
      vif.drv_cb.arvalid <= 1; vif.drv_cb.araddr <= {t.addr, 2'b00};
      do @(vif.drv_cb); while (!vif.drv_cb.arready && !aborted());
      vif.drv_cb.arvalid <= 0;
      if (!aborted()) wait_resp(0);
      t.rdata = vif.drv_cb.rdata; t.resp = vif.drv_cb.rresp;
    endtask
  endclass

  // ---------------------------------------------------------------- AXI4-Lite monitor
  // Rebuilds register accesses from the AXI channels (end to end, no DUT internals):
  // an item per B handshake (with the matching AW/W) and per R handshake (with its AR).
  class aes_axi_monitor extends uvm_monitor;
    `uvm_component_utils(aes_axi_monitor)
    virtual axi4l_if vif;
    uvm_analysis_port #(aes_bus_item) ap;
    int cv_order, cv_wait, cv_resp; bit cv_is_b;
    covergroup cg_axi;
      option.per_instance = 1;
      cp_chan  : coverpoint cv_is_b { bins read = {0}; bins write = {1}; }
      cp_order : coverpoint cv_order iff (cv_is_b) { bins aw_first = {0}; bins w_first = {1}; bins together = {2}; }
      cp_wait  : coverpoint cv_wait { bins none = {0}; bins one = {1}; bins two_three = {[2:3]}; }
      cp_resp  : coverpoint cv_resp { bins okay = {0}; bins slverr = {2}; }
      x_chan_wait : cross cp_chan, cp_wait;
    endgroup
    function new(string name, uvm_component parent);
      super.new(name, parent); ap = new("ap", this); cg_axi = new();
    endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual axi4l_if)::get(this, "", "axi_vif", vif)) `uvm_fatal("NOVIF", "no axi_vif")
    endfunction
    task run_phase(uvm_phase phase);
      bit [7:0] aw_q[$], ar_q[$]; bit [31:0] w_q[$]; bit [3:0] s_q[$]; longint aw_t[$], w_t[$];
      longint cyc = 0, b_start, r_start; bit b_wait = 0, r_wait = 0, in_reset = 0;
      forever begin
        @(vif.mon_cb); cyc++;
        if (!vif.mon_cb.aresetn) begin
          if (!in_reset) begin
            aes_bus_item r = aes_bus_item::type_id::create("reset");
            r.is_reset = 1; ap.write(r);
          end
          in_reset = 1; aw_q.delete(); ar_q.delete(); w_q.delete(); s_q.delete(); aw_t.delete(); w_t.delete();
          b_wait = 0; r_wait = 0;
          continue;
        end
        in_reset = 0;
        if (vif.mon_cb.awvalid && vif.mon_cb.awready) begin aw_q.push_back(vif.mon_cb.awaddr[9:2]); aw_t.push_back(cyc); end
        if (vif.mon_cb.wvalid && vif.mon_cb.wready) begin
          w_q.push_back(vif.mon_cb.wdata); s_q.push_back(vif.mon_cb.wstrb); w_t.push_back(cyc);
        end
        if (vif.mon_cb.arvalid && vif.mon_cb.arready) ar_q.push_back(vif.mon_cb.araddr[9:2]);
        if (vif.mon_cb.bvalid && !b_wait) begin b_wait = 1; b_start = cyc; end
        if (vif.mon_cb.rvalid && !r_wait) begin r_wait = 1; r_start = cyc; end
        if (vif.mon_cb.bvalid && vif.mon_cb.bready) begin
          aes_bus_item t = aes_bus_item::type_id::create("axi_wr");
          longint ta, tw;
          if (!aw_q.size() || !w_q.size()) `uvm_error("AXIMON", "B without an accepted AW and W")
          else begin
            t.we = 1; t.addr = aw_q.pop_front(); t.wdata = w_q.pop_front(); t.wstrb = s_q.pop_front();
            t.resp = vif.mon_cb.bresp; ta = aw_t.pop_front(); tw = w_t.pop_front();
            cv_is_b = 1; cv_order = (ta < tw) ? 0 : (ta > tw) ? 1 : 2; cv_wait = cyc - b_start; cv_resp = t.resp;
            cg_axi.sample(); ap.write(t);
          end
          b_wait = 0;
        end
        if (vif.mon_cb.rvalid && vif.mon_cb.rready) begin
          aes_bus_item t = aes_bus_item::type_id::create("axi_rd");
          if (!ar_q.size()) `uvm_error("AXIMON", "R without an accepted AR")
          else begin
            t.we = 0; t.addr = ar_q.pop_front(); t.rdata = vif.mon_cb.rdata; t.resp = vif.mon_cb.rresp;
            cv_is_b = 0; cv_wait = cyc - r_start; cv_resp = t.resp;
            cg_axi.sample(); ap.write(t);
          end
          r_wait = 0;
        end
      end
    endtask
    function void report_phase(uvm_phase phase);
      `uvm_info("AXIMON", $sformatf("AXI coverage %.1f%%", cg_axi.get_inst_coverage()), UVM_NONE)
    endfunction
  endclass

  // ---------------------------------------------------------------- agent
  // use_axi (config_db, set by tb_top under AES_AXI): drive and monitor through the
  // AXI4-Lite wrapper instead of the native cs/we port.
  class aes_agent extends uvm_agent;
    `uvm_component_utils(aes_agent)
    aes_sequencer sqr; uvm_driver #(aes_bus_item) drv; aes_monitor mon; aes_axi_monitor amon;
    uvm_analysis_port #(aes_bus_item) ap;
    bit use_axi;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      void'(uvm_config_db#(bit)::get(this, "", "use_axi", use_axi));
      sqr = aes_sequencer::type_id::create("sqr", this);
      if (use_axi) begin
        drv  = aes_axi_driver::type_id::create("drv", this);
        amon = aes_axi_monitor::type_id::create("amon", this);
      end else begin
        drv = aes_driver::type_id::create("drv", this);
        mon = aes_monitor::type_id::create("mon", this);
      end
    endfunction
    function void connect_phase(uvm_phase phase);
      drv.seq_item_port.connect(sqr.seq_item_export);
      ap = use_axi ? amon.ap : mon.ap;
    endfunction
  endclass

  // ---------------------------------------------------------------- scoreboard + coverage
  // Predicts from bus traffic only (black box): shadow registers, the key/keylen
  // latched at CTRL.init, and the expected result computed at CTRL.next.
  class aes_scoreboard extends uvm_subscriber #(aes_bus_item);
    `uvm_component_utils(aes_scoreboard)
    bit [31:0]  key_sh[8], block_sh[4];
    bit         encdec_sh, keylen_sh;
    bit [255:0] init_key;  bit init_keylen;  bit have_key;
    bit [127:0] expected;  bit expect_result;  bit status_valid_seen;
    int unsigned n_ops, n_compared, n_errors, ops_since_init, ops_since_reset, n_busy_cmds, n_slverr;
    // Busy model: a command is accepted only when the core is idle. The scoreboard
    // knows the core is idle once software has read STATUS.ready = 1 after the
    // last accepted command; commands written before that are expected to be ignored.
    bit busy; bit busy_with_init;
    bit cv_busy_cmd_init, cv_busy_during_init;
    covergroup cg_busy;
      option.per_instance = 1;
      cp_cmd   : coverpoint cv_busy_cmd_init    { bins next_cmd = {0}; bins init_cmd = {1}; }
      cp_phase : coverpoint cv_busy_during_init { bins during_next = {0}; bins during_init = {1}; }
      x_cmd_phase : cross cp_cmd, cp_phase;
    endgroup
    bit          last_encdec, first_op_after_reset = 1;
    // values sampled by the op covergroup
    bit cv_encdec, cv_keylen, cv_switch; int cv_reuse; int cv_block_kind;

    covergroup cg_op;
      option.per_instance = 1;
      cp_encdec : coverpoint cv_encdec { bins dec = {0}; bins enc = {1}; }
      cp_keylen : coverpoint cv_keylen { bins k128 = {0}; bins k256 = {1}; }
      cp_reuse  : coverpoint cv_reuse  { bins first = {0}; bins second = {1}; bins many = {[2:$]}; }
      cp_switch : coverpoint cv_switch { bins same_dir = {0}; bins dir_switched_same_key = {1}; }
      cp_block  : coverpoint cv_block_kind { bins zeros = {0}; bins ones = {1}; bins other = {2}; }
      cp_after_reset : coverpoint first_op_after_reset { bins first_after_reset = {1}; bins later = {0}; }
      x_mode    : cross cp_encdec, cp_keylen;
      x_reuse   : cross cp_keylen, cp_reuse;
      x_switch  : cross cp_keylen, cp_switch;
    endgroup

    bit [7:0] cv_addr; bit cv_we;
    covergroup cg_reg;
      option.per_instance = 1;
      cp_addr : coverpoint cv_addr {
        bins id[] = {ADDR_NAME0, ADDR_NAME1, ADDR_VERSION};
        bins ctrl = {ADDR_CTRL}; bins status = {ADDR_STATUS}; bins cfg = {ADDR_CONFIG};
        bins key[] = {[ADDR_KEY0:ADDR_KEY0+7]}; bins blk[] = {[ADDR_BLOCK0:ADDR_BLOCK0+3]};
        bins res[] = {[ADDR_RESULT0:ADDR_RESULT0+3]}; bins unmapped = default; }
      cp_we : coverpoint cv_we;
      x_access : cross cp_addr, cp_we;
    endgroup

    function new(string name, uvm_component parent);
      super.new(name, parent); cg_op = new(); cg_reg = new(); cg_busy = new();
    endfunction

    function void reset_model();
      foreach (key_sh[i]) key_sh[i] = 0;
      foreach (block_sh[i]) block_sh[i] = 0;
      encdec_sh = 0; keylen_sh = 0; have_key = 0; expect_result = 0; status_valid_seen = 0;
      first_op_after_reset = 1; busy = 0;
    endfunction

    function void check_word(string what, logic [31:0] got, bit [31:0] exp);
      n_compared++;
      if (got !== exp) begin
        n_errors++;
        `uvm_error("SB", $sformatf("%s mismatch: got %08h expected %08h", what, got, exp))
      end
    endfunction

    // Power-down (aes_lp_top): while the core is off or powering up, reads must return the
    // isolation clamp value 0 (never X) and writes are lost; the core comes back from reset.
    bit core_off; int unsigned n_iso_reads;
    function void set_core_off(bit off);
      core_off = off; reset_model();
    endfunction

    function void write(aes_bus_item t);
      if (t.is_reset) begin reset_model(); return; end
      if (core_off) begin
        if (t.resp !== 2'b00 && !(t.we && t.wstrb != 4'hf)) begin
          n_errors++; `uvm_error("SB", $sformatf("access %02h while core off answered %0d", t.addr, t.resp))
        end
        if (!t.we) begin n_iso_reads++; check_word($sformatf("isolated read %02h", t.addr), t.rdata, 32'h0); end
        return;
      end
      // AXI responses (native port: wstrb = 4'hf, resp = 0 always): a write without all
      // four strobes must answer SLVERR and change nothing; everything else OKAY.
      if (t.we && t.wstrb != 4'hf) begin
        n_slverr++;
        if (t.resp !== 2'b10) begin n_errors++; `uvm_error("SB", $sformatf("partial-strobe write %02h answered %0d, expected SLVERR", t.addr, t.resp)) end
        return;
      end
      if (t.resp !== 2'b00) begin
        n_errors++; `uvm_error("SB", $sformatf("%s %02h answered %0d, expected OKAY", t.we ? "write" : "read", t.addr, t.resp))
      end
      cv_addr = t.addr; cv_we = t.we; cg_reg.sample();
      if (t.we) begin
        if (t.addr inside {[ADDR_KEY0:ADDR_KEY0+7]})       key_sh[t.addr[2:0]] = t.wdata;
        else if (t.addr inside {[ADDR_BLOCK0:ADDR_BLOCK0+3]}) block_sh[t.addr[1:0]] = t.wdata;
        else if (t.addr == ADDR_CONFIG) begin encdec_sh = t.wdata[0]; keylen_sh = t.wdata[1]; end
        else if (t.addr == ADDR_CTRL && (t.wdata[0] || t.wdata[1]) && busy) begin
          n_busy_cmds++;
          cv_busy_cmd_init = t.wdata[0]; cv_busy_during_init = busy_with_init; cg_busy.sample();
          `uvm_info("SB", $sformatf("%s written while busy with %s: expected to be ignored",
                    t.wdata[0] ? "init" : "next", busy_with_init ? "init" : "next"), UVM_MEDIUM)
        end
        else if (t.addr == ADDR_CTRL) begin
          if (t.wdata[0] || t.wdata[1]) begin busy = 1; busy_with_init = t.wdata[0]; end
          if (t.wdata[0]) begin            // init: core expands the key held now
            init_key = {key_sh[0], key_sh[1], key_sh[2], key_sh[3], key_sh[4], key_sh[5], key_sh[6], key_sh[7]};
            init_keylen = keylen_sh; have_key = 1; expect_result = 0; ops_since_init = 0;
          end
          if (t.wdata[1] && !t.wdata[0]) predict();   // init+next together: init is served, next dropped
        end
      end else begin
        case (t.addr)
          ADDR_NAME0:   check_word("NAME0", t.rdata, CORE_NAME0);
          ADDR_NAME1:   check_word("NAME1", t.rdata, CORE_NAME1);
          ADDR_VERSION: check_word("VERSION", t.rdata, CORE_VERSION);
          ADDR_STATUS: begin
            if (t.rdata[0]) busy = 0;
            if (expect_result && t.rdata[1] && t.rdata[0]) status_valid_seen = 1;
          end
          ADDR_CTRL, ADDR_CONFIG: ;
          default:
            if (t.addr inside {[ADDR_RESULT0:ADDR_RESULT0+3]}) begin
              if (expect_result && status_valid_seen)
                check_word($sformatf("RESULT%0d", t.addr - ADDR_RESULT0), t.rdata,
                           expected[(3 - (t.addr - ADDR_RESULT0)) * 32 +: 32]);
            end else if (!(t.addr inside {[ADDR_KEY0:ADDR_KEY0+7], [ADDR_BLOCK0:ADDR_BLOCK0+3]}))
              check_word($sformatf("unmapped %02h", t.addr), t.rdata, 32'h0);
            else
              check_word($sformatf("write-only %02h", t.addr), t.rdata, 32'h0);
        endcase
      end
    endfunction

    function void predict();
      bit [127:0] blk = {block_sh[0], block_sh[1], block_sh[2], block_sh[3]};
      if (!have_key) begin
        `uvm_info("SB", "next without a prior init: result not checked", UVM_MEDIUM)
        expect_result = 0; return;
      end
      if (keylen_sh != init_keylen) begin   // core uses the live keylen for the round count
        `uvm_warning("SB", "CONFIG.keylen changed after init: result not checked")
        expect_result = 0; return;
      end
      dpi_aes(encdec_sh, init_keylen, init_key, blk, expected);
      expect_result = 1; status_valid_seen = 0; n_ops++;
      cv_encdec = encdec_sh; cv_keylen = init_keylen; cv_reuse = ops_since_init;
      cv_switch = (ops_since_init > 0) && (encdec_sh != last_encdec);
      cv_block_kind = (blk == '0) ? 0 : (blk == '1) ? 1 : 2;
      cg_op.sample();
      last_encdec = encdec_sh; ops_since_init++; first_op_after_reset = 0;
    endfunction

    function void report_phase(uvm_phase phase);
      `uvm_info("SB", $sformatf("ops predicted %0d, words compared %0d, errors %0d, busy cmds %0d, op coverage %.1f%%, reg coverage %.1f%%",
                n_ops, n_compared, n_errors, n_busy_cmds, cg_op.get_inst_coverage(), cg_reg.get_inst_coverage()), UVM_NONE)
      if (n_slverr) `uvm_info("SB", $sformatf("partial-strobe writes rejected with SLVERR: %0d", n_slverr), UVM_NONE)
      if (n_iso_reads) `uvm_info("SB", $sformatf("reads while core powered down (isolated, expect 0): %0d", n_iso_reads), UVM_NONE)
      if (n_errors == 0 && n_compared > 0) `uvm_info("SB", "TEST PASSED", UVM_NONE)
      else `uvm_error("SB", "TEST FAILED")
    endfunction
  endclass

  // ---------------------------------------------------------------- env
  class aes_env extends uvm_env;
    `uvm_component_utils(aes_env)
    aes_agent agent; aes_scoreboard sb;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      agent = aes_agent::type_id::create("agent", this);
      sb = aes_scoreboard::type_id::create("sb", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      agent.ap.connect(sb.analysis_export);
    endfunction
  endclass

  // ---------------------------------------------------------------- sequences
  class aes_base_seq extends uvm_sequence #(aes_bus_item);
    `uvm_object_utils(aes_base_seq)
    function new(string name = "aes_base_seq"); super.new(name); endfunction
    task wr(bit [7:0] a, bit [31:0] d, int unsigned dly = 0);
      aes_bus_item t = aes_bus_item::type_id::create("wr");
      start_item(t);
      if (!t.randomize() with { we == 1; addr == a; wdata == d; }) `uvm_fatal("RND", "wr")
      if (dly) t.delay = dly;
      finish_item(t);
    endtask
    // AXI only: write with partial strobes (expected: SLVERR, register unchanged)
    task wr_strb(bit [7:0] a, bit [31:0] d, bit [3:0] strb);
      aes_bus_item t = aes_bus_item::type_id::create("wr_strb");
      start_item(t);
      if (!t.randomize() with { we == 1; addr == a; wdata == d; }) `uvm_fatal("RND", "wr_strb")
      t.wstrb = strb;
      finish_item(t);
    endtask
    task rd(bit [7:0] a, output bit [31:0] d, input int unsigned dly = 0);
      aes_bus_item t = aes_bus_item::type_id::create("rd");
      start_item(t);
      if (!t.randomize() with { we == 0; addr == a; }) `uvm_fatal("RND", "rd")
      if (dly) t.delay = dly;
      finish_item(t);
      d = t.rdata;
    endtask
    // ready (STATUS bit 0) is registered twice after a CTRL write, so the first
    // poll waits 4 cycles; the bound catches a hung core.
    task wait_ready(output bit valid);
      bit [31:0] s; int n = 0;
      rd(ADDR_STATUS, s, 4);
      while (!s[0]) begin
        rd(ADDR_STATUS, s);
        if (++n > 500) `uvm_fatal("HANG", "core never returned ready")
      end
      valid = s[1];
    endtask
  endclass

  // One AES operation through the register interface.
  class aes_op_seq extends aes_base_seq;
    `uvm_object_utils(aes_op_seq)
    rand bit         encdec, keylen, do_init;
    rand bit [255:0] key;
    rand bit [127:0] block;
    bit [127:0]      result;
    bit              check_valid = 1;   // off when a reset may hit mid-operation
    constraint c_key { keylen == 0 -> key[127:0] == '0; }
    // Without an ordering the solver picks uniformly over whole solutions, and a
    // 128-bit key (low half forced to 0) has 2^128 fewer of them: the first
    // regression generated zero AES-128 random operations. Choose mode bits first.
    constraint c_order { solve do_init before keylen; solve keylen before key; }
    function new(string name = "aes_op_seq"); super.new(name); endfunction
    task body();
      bit v; bit [31:0] w;
      if (do_init) begin
        for (int i = 0; i < 8; i++) wr(ADDR_KEY0 + i, key[(7 - i) * 32 +: 32]);
        wr(ADDR_CONFIG, {30'b0, keylen, encdec});
        wr(ADDR_CTRL, 32'h1);
        wait_ready(v);
      end else
        wr(ADDR_CONFIG, {30'b0, keylen, encdec});   // keylen must match the last init
      for (int i = 0; i < 4; i++) wr(ADDR_BLOCK0 + i, block[(3 - i) * 32 +: 32]);
      wr(ADDR_CTRL, 32'h2);
      wait_ready(v);
      if (!v && check_valid) `uvm_error("SEQ", "STATUS.valid not set after next completed")
      for (int i = 0; i < 4; i++) begin rd(ADDR_RESULT0 + i, w); result[(3 - i) * 32 +: 32] = w; end
    endtask
  endclass

  // FIPS-197 / SP800-38A directed vectors, both directions.
  class aes_fips_seq extends aes_base_seq;
    `uvm_object_utils(aes_fips_seq)
    function new(string name = "aes_fips_seq"); super.new(name); endfunction
    task run_vec(bit kl, bit [255:0] k, bit [127:0] pt, bit [127:0] ct);
      aes_op_seq op = aes_op_seq::type_id::create("op");
      if (!op.randomize() with { keylen == kl; key == k; block == pt; encdec == 1; do_init == 1; }) `uvm_fatal("RND", "fips")
      op.start(m_sequencer, this);
      if (op.result !== ct) `uvm_error("FIPS", $sformatf("encrypt %h -> %h, standard says %h", pt, op.result, ct))
      if (!op.randomize() with { keylen == kl; key == k; block == ct; encdec == 0; do_init == 0; }) `uvm_fatal("RND", "fips")
      op.start(m_sequencer, this);
      if (op.result !== pt) `uvm_error("FIPS", $sformatf("decrypt %h -> %h, standard says %h", ct, op.result, pt))
    endtask
    task body();
      run_vec(0, {128'h000102030405060708090a0b0c0d0e0f, 128'h0},
              128'h00112233445566778899aabbccddeeff, 128'h69c4e0d86a7b0430d8cdb78070b4c55a);
      run_vec(1, 256'h000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f,
              128'h00112233445566778899aabbccddeeff, 128'h8ea2b7ca516745bfeafc49904b496089);
      run_vec(0, {128'h2b7e151628aed2a6abf7158809cf4f3c, 128'h0},
              128'h6bc1bee22e409f96e93d7e117393172a, 128'h3ad77bb40d7a3660a89ecaf32466ef97);
      run_vec(1, 256'h603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4,
              128'h6bc1bee22e409f96e93d7e117393172a, 128'hf3eed1bdb5d2a03c064b5a7e3db181f8);
    endtask
  endclass

  // Random operations: new key ~1/3 of the time, otherwise reuse it (possibly switching direction).
  class aes_rand_seq extends aes_base_seq;
    `uvm_object_utils(aes_rand_seq)
    int unsigned n_ops = 50;
    bit          check_valid = 1;
    function new(string name = "aes_rand_seq"); super.new(name); endfunction
    task body();
      bit have = 0, kl;
      for (int i = 0; i < n_ops; i++) begin
        aes_op_seq op = aes_op_seq::type_id::create($sformatf("op%0d", i));
        if (!op.randomize() with {
              do_init dist {1 := 1, 0 := 2};
              (!have) -> do_init == 1;
              (!do_init) -> keylen == kl;
              block dist {128'h0 := 1, {128{1'b1}} := 1, [128'h1 : {{127{1'b1}}, 1'b0}] :/ 8}; })
          `uvm_fatal("RND", "rand op")
        op.check_valid = check_valid;
        `uvm_info("RAND", $sformatf("op %0d init=%0d keylen=%0d encdec=%0d", i, op.do_init, op.keylen, op.encdec), UVM_HIGH)
        op.start(m_sequencer, this);
        have = 1; kl = op.keylen;
      end
    endtask
  endclass

  // Commands written while the core is busy (intent: ignored).
  //   NEXT_DURING_NEXT : second next 1-3 cycles after the first
  //   INIT_DURING_NEXT : init (same key) while an encryption/decryption runs
  //   NEXT_DURING_INIT : next while the key is still being expanded
  //   INIT_WITH_NEXT   : init and next in one CTRL write while idle (init served, next dropped)
  // Each scenario is followed by a normal checked operation on the same key.
  typedef enum {NEXT_DURING_NEXT, INIT_DURING_NEXT, NEXT_DURING_INIT, INIT_DURING_INIT, INIT_WITH_NEXT} busy_kind_e;
  class aes_busy_seq extends aes_base_seq;
    `uvm_object_utils(aes_busy_seq)
    rand busy_kind_e kind;
    rand bit encdec, keylen;
    rand bit [255:0] key;
    rand bit [127:0] blk1, blk2;
    constraint c_key { keylen == 0 -> key[127:0] == '0; }
    constraint c_order { solve keylen before key; }
    function new(string name = "aes_busy_seq"); super.new(name); endfunction
    task load_key();
      for (int i = 0; i < 8; i++) wr(ADDR_KEY0 + i, key[(7 - i) * 32 +: 32]);
      wr(ADDR_CONFIG, {30'b0, keylen, encdec});
    endtask
    task load_block(bit [127:0] b);
      for (int i = 0; i < 4; i++) wr(ADDR_BLOCK0 + i, b[(3 - i) * 32 +: 32]);
    endtask
    task read_result(output bit [127:0] r);
      bit [31:0] w;
      for (int i = 0; i < 4; i++) begin rd(ADDR_RESULT0 + i, w); r[(3 - i) * 32 +: 32] = w; end
    endtask
    task body();
      bit v; bit [127:0] r;
      load_key();
      case (kind)
        NEXT_DURING_INIT, INIT_DURING_INIT: begin
          load_block(blk1);
          wr(ADDR_CTRL, 32'h1);       // init
          wr(ADDR_CTRL, kind == NEXT_DURING_INIT ? 32'h2 : 32'h1);   // while the key expands
          wait_ready(v);
        end
        INIT_WITH_NEXT: begin
          load_block(blk1);
          wr(ADDR_CTRL, 32'h3);       // init and next together
          wait_ready(v);
          if (v) `uvm_error("BUSY", "INIT_WITH_NEXT: valid set, the next should have been dropped")
        end
        default: begin
          wr(ADDR_CTRL, 32'h1); wait_ready(v);
          load_block(blk1);
          wr(ADDR_CTRL, 32'h2);       // next
          wr(ADDR_CTRL, kind == NEXT_DURING_NEXT ? 32'h2 : 32'h1);   // while busy
          wait_ready(v);
          read_result(r);
        end
      endcase
      // A normal operation afterwards must be correct.
      load_block(blk2);
      wr(ADDR_CTRL, 32'h2); wait_ready(v);
      if (!v) `uvm_error("BUSY", $sformatf("%s: valid not set on the follow-up operation", kind.name()))
      read_result(r);
    endtask
  endclass

  // Register sweep: ID reads, every address read and written once.
  class aes_reg_seq extends aes_base_seq;
    `uvm_object_utils(aes_reg_seq)
    function new(string name = "aes_reg_seq"); super.new(name); endfunction
    task body();
      bit [31:0] d;
      for (int a = 0; a < 256; a++) rd(a[7:0], d);
      for (int a = 0; a < 256; a++) if (a != ADDR_CTRL) wr(a[7:0], $urandom);
      for (int a = 0; a < 256; a++) rd(a[7:0], d);
    endtask
  endclass


  // AXI only: partial-strobe writes to every writable register class, interleaved
  // with real operations. The wrapper must answer SLVERR and leave aes.v untouched:
  // a write that leaked through would change the key, block, config or start the
  // core, and the next checked result would mismatch.
  class aes_axi_strobe_seq extends aes_base_seq;
    `uvm_object_utils(aes_axi_strobe_seq)
    function new(string name = "aes_axi_strobe_seq"); super.new(name); endfunction
    function bit [3:0] bad_strb(); return 4'($urandom_range(0, 14)); endfunction
    task body();
      for (int n = 0; n < 6; n++) begin
        aes_op_seq op = aes_op_seq::type_id::create($sformatf("op%0d", n));
        if (!op.randomize() with { do_init == (n % 3 == 0); keylen == 0; }) `uvm_fatal("RND", "strobe op")
        if (n % 3 == 0) op.start(m_sequencer, this);   // fresh key
        for (int i = 0; i < 8; i++) wr_strb(ADDR_KEY0 + i, $urandom, bad_strb());
        for (int i = 0; i < 4; i++) wr_strb(ADDR_BLOCK0 + i, $urandom, bad_strb());
        wr_strb(ADDR_CONFIG, 32'h2, bad_strb());       // would switch to 256-bit keys
        wr_strb(ADDR_CTRL, 32'h1, bad_strb());         // would re-run init
        wr_strb(ADDR_CTRL, 32'h2, bad_strb());         // would start an operation
        if (!op.randomize() with { do_init == 0; keylen == 0; }) `uvm_fatal("RND", "strobe op")
        op.start(m_sequencer, this);
      end
    endtask
  endclass


  // Accesses while the core is powered down: every readable register, plus writes
  // (lost) to key, block, config and control.
  class aes_lp_off_seq extends aes_base_seq;
    `uvm_object_utils(aes_lp_off_seq)
    function new(string name = "aes_lp_off_seq"); super.new(name); endfunction
    task body();
      bit [31:0] d;
      rd(ADDR_NAME0, d); rd(ADDR_NAME1, d); rd(ADDR_VERSION, d); rd(ADDR_CTRL, d); rd(ADDR_STATUS, d);
      for (int i = 0; i < 4; i++) rd(ADDR_RESULT0 + i, d);
      for (int i = 0; i < 8; i++) wr(ADDR_KEY0 + i, $urandom);
      wr(ADDR_CONFIG, 32'h1); wr(ADDR_CTRL, 32'h1);
      rd(ADDR_STATUS, d);
    endtask
  endclass

  // ---------------------------------------------------------------- tests
  class aes_base_test extends uvm_test;
    `uvm_component_utils(aes_base_test)
    aes_env env; virtual aes_if vif;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      env = aes_env::type_id::create("env", this);
      if (!uvm_config_db#(virtual aes_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no vif")
    endfunction
    task wait_reset_done(); @(posedge vif.reset_n); repeat (2) @(posedge vif.clk); endtask
    function void report_phase(uvm_phase phase);
      uvm_report_server rs = uvm_report_server::get_server();
      if (rs.get_severity_count(UVM_ERROR) + rs.get_severity_count(UVM_FATAL) == 0)
        `uvm_info("RESULT", "*** UVM TEST PASSED ***", UVM_NONE)
      else `uvm_info("RESULT", "*** UVM TEST FAILED ***", UVM_NONE)
    endfunction
  endclass

  class aes_fips_test extends aes_base_test;
    `uvm_component_utils(aes_fips_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      aes_fips_seq s = aes_fips_seq::type_id::create("s");
      phase.raise_objection(this); wait_reset_done(); s.start(env.agent.sqr); phase.drop_objection(this);
    endtask
  endclass

  class aes_rand_test extends aes_base_test;
    `uvm_component_utils(aes_rand_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      aes_rand_seq s = aes_rand_seq::type_id::create("s");
      void'($value$plusargs("N_OPS=%d", s.n_ops));
      phase.raise_objection(this); wait_reset_done(); s.start(env.agent.sqr); phase.drop_objection(this);
    endtask
  endclass

  class aes_reg_test extends aes_base_test;
    `uvm_component_utils(aes_reg_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      aes_reg_seq r = aes_reg_seq::type_id::create("r");
      aes_fips_seq f = aes_fips_seq::type_id::create("f");
      phase.raise_objection(this); wait_reset_done(); r.start(env.agent.sqr); f.start(env.agent.sqr);
      phase.drop_objection(this);
    endtask
  endclass

  class aes_busy_test extends aes_base_test;
    `uvm_component_utils(aes_busy_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this); wait_reset_done();
      for (int k = 0; k < 5; k++)
        for (int e = 0; e < 2; e++)
          for (int l = 0; l < 2; l++) begin
            aes_busy_seq s = aes_busy_seq::type_id::create("busy");
            if (!s.randomize() with { kind == busy_kind_e'(k); encdec == e; keylen == l; }) `uvm_fatal("RND", "busy")
            `uvm_info("BUSY", $sformatf("scenario %s encdec=%0d keylen=%0d", s.kind.name(), e, l), UVM_LOW)
            s.start(env.agent.sqr);
          end
      phase.drop_objection(this);
    endtask
  endclass

  class aes_axi_strobe_test extends aes_base_test;
    `uvm_component_utils(aes_axi_strobe_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      aes_axi_strobe_seq s = aes_axi_strobe_seq::type_id::create("s");
      aes_fips_seq f = aes_fips_seq::type_id::create("f");
      phase.raise_objection(this); wait_reset_done(); s.start(env.agent.sqr); f.start(env.agent.sqr);
      phase.drop_objection(this);
    endtask
  endclass


  // aes_lp_top only: power the core down and up three times. Before each power-down a
  // checked operation; while off, reads of every readable register must return the
  // isolation value 0 and writes are lost; after power-up the core starts from reset
  // (key gone), STATUS shows ready, and a re-initialized operation must be correct.
  class aes_lp_test extends aes_base_test;
    `uvm_component_utils(aes_lp_test)
    virtual aes_lp_if lp;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if (!uvm_config_db#(virtual aes_lp_if)::get(this, "", "lp_vif", lp)) `uvm_fatal("NOVIF", "no lp_vif")
    endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this); wait_reset_done();
      for (int n = 0; n < 3; n++) begin
        aes_rand_seq r = aes_rand_seq::type_id::create($sformatf("r%0d", n));
        aes_lp_off_seq off = aes_lp_off_seq::type_id::create($sformatf("off%0d", n));
        r.n_ops = 4; r.start(env.agent.sqr);
        // power down
        env.sb.set_core_off(1);
        @(posedge vif.clk); lp.pwr_down_req <= 1'b1;
        wait (lp.pwr_state == 3'd2); repeat (2) @(posedge vif.clk);
        if (lp.core_pwr_en !== 1'b0 || lp.core_iso_en !== 1'b1) `uvm_error("LP", "OFF state: switch closed or isolation off")
        off.start(env.agent.sqr);           // accesses while off
        repeat ($urandom_range(5, 50)) @(posedge vif.clk);
        // power up
        @(posedge vif.clk); lp.pwr_down_req <= 1'b0;
        wait (lp.pwr_state == 3'd0); @(posedge vif.clk);
        env.sb.set_core_off(0);
        begin aes_fips_seq f = aes_fips_seq::type_id::create($sformatf("f%0d", n)); f.start(env.agent.sqr); end
      end
      phase.drop_objection(this);
    endtask
  endclass

  // Directed: reset lands in the one-cycle INIT state of key_mem / enc_block /
  // dec_block (the state is entered 1 cycle after the CTRL write is captured).
  class aes_fsm_reset_test extends aes_base_test;
    `uvm_component_utils(aes_fsm_reset_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task reset_after_ctrl(bit [1:0] cmd);
      @(posedge vif.clk iff (vif.reset_n && vif.cs && vif.we && vif.address == ADDR_CTRL && (vif.write_data[1:0] & cmd)));
      @(posedge vif.clk); #2;
      vif.reset_n = 1'b0; #20; vif.reset_n = 1'b1;
    endtask
    task run_phase(uvm_phase phase);
      phase.raise_objection(this); wait_reset_done();
      // key_mem INIT (init), then enc_block INIT (next, encrypt), then dec_block INIT (next, decrypt)
      for (int step = 0; step < 3; step++) begin
        aes_op_seq op = aes_op_seq::type_id::create("op");
        if (step > 0) begin   // load a key first so the next is a real operation
          aes_op_seq pre = aes_op_seq::type_id::create("pre");
          if (!pre.randomize() with { do_init == 1; keylen == 0; encdec == (step == 1); }) `uvm_fatal("RND", "pre")
          pre.start(env.agent.sqr);
        end
        if (!op.randomize() with { do_init == (step == 0); keylen == 0; encdec == (step == 1); }) `uvm_fatal("RND", "op")
        op.check_valid = 0;
        fork
          op.start(env.agent.sqr);
          reset_after_ctrl(step == 0 ? 2'b01 : 2'b10);
        join
        repeat (5) @(posedge vif.clk);
      end
      begin aes_fips_seq f = aes_fips_seq::type_id::create("f"); f.start(env.agent.sqr); end
      phase.drop_objection(this);
    endtask
  endclass

  // Asserts reset_n in the middle of random traffic, then checks the core recovers.
  class aes_reset_test extends aes_base_test;
    `uvm_component_utils(aes_reset_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      wait_reset_done();
      // Traffic keeps running through each reset; the scoreboard drops any
      // result the reset made unpredictable (its shadow state resets too).
      for (int k = 0; k < 4; k++) begin
        aes_rand_seq s = aes_rand_seq::type_id::create($sformatf("s%0d", k));
        s.n_ops = 6; s.check_valid = 0;
        fork
          s.start(env.agent.sqr);
          begin
            repeat ($urandom_range(40, 600)) @(posedge vif.clk);
            vif.reset_n <= 1'b0;
            repeat ($urandom_range(1, 5)) @(posedge vif.clk);
            vif.reset_n <= 1'b1;
          end
        join
        repeat (5) @(posedge vif.clk);
      end
      begin  // after the resets, a clean directed pass must still be correct
        aes_fips_seq f = aes_fips_seq::type_id::create("f");
        f.start(env.agent.sqr);
      end
      phase.drop_objection(this);
    endtask
  endclass
endpackage

// ===== aes_sva.sv =====
// Assertions bound into the AES top (RTL only: uses aes.v internal nets).
//   bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
module aes_sva #(parameter int MAX_BUSY = 300) (
  input logic         clk, reset_n,
  input logic         cs, we,
  input logic [7:0]   address,
  input logic [31:0]  write_data, read_data,
  input logic         core_init, core_next, core_ready, core_valid, core_encdec,
  input logic [127:0] core_result
);
  default clocking @(posedge clk); endclocking
  default disable iff (!reset_n);

  // Bus: control and address never X/Z out of reset.
  a_bus_known:   assert property (!$isunknown({cs, we}));
  a_addr_known:  assert property (cs |-> !$isunknown({we, address}));
  a_wdata_known: assert property (cs && we |-> !$isunknown(write_data));

  // Unmapped and write-only addresses read as zero.
  a_unmapped_zero: assert property (
    cs && !we && !(address inside {[8'h00:8'h02], 8'h08, 8'h09, [8'h30:8'h33]}) |-> read_data == 32'h0);

  // An idle core accepts init/next: ready and valid drop the next cycle.
  a_start: assert property ((core_init || core_next) && core_ready |=> !core_ready && !core_valid);

  // Every operation finishes: once busy, ready returns within MAX_BUSY cycles.
  a_finishes: assert property ($fell(core_ready) |-> ##[1:MAX_BUSY] core_ready);

  // valid only while idle.
  a_valid_ready:   assert property (core_valid |-> core_ready);

  // Finding (first run): aes_core.result is a combinational mux on the live
  // CONFIG.encdec bit, and result_valid is not cleared when CONFIG changes. So the
  // result only holds while valid AND the direction is unchanged; switching
  // direction after an operation changes RESULT while STATUS.valid still reads 1.
  a_result_stable: assert property (core_valid && $past(core_valid) && $stable(core_encdec) |-> $stable(core_result));
  c_result_changes_while_valid: cover property (core_valid && $past(core_valid) && !$stable(core_result));

  // Interesting scenarios worth seeing in coverage.
  c_init:           cover property (core_init && core_ready);
  c_next:           cover property (core_next && core_ready);
  c_cmd_while_busy: cover property ((core_init || core_next) && !core_ready);
  c_back_to_back:   cover property (core_valid ##[1:20] (core_next && core_ready));
endmodule

// ===== tb_top.sv =====
`timescale 1ns/1ps
module tb_top;
  import uvm_pkg::*;
  import aes_tb_pkg::*;

  parameter real CLK_PERIOD_NS = 10.0;
  logic clk = 0;
`ifdef GATE_LEVEL
  // Gate level: hold the clock for 5 ns while reset is asserted, so the netlist settles
  // from its time-0 X state before the first edge (otherwise the slow corner flags
  // setup checks on that edge while every flop is still in reset).
  initial begin
    #5;
    forever #(CLK_PERIOD_NS / 2) clk = ~clk;
  end
`else
  always #(CLK_PERIOD_NS / 2) clk = ~clk;
`endif

  aes_if vif (clk);
  axi4l_if axi (clk, vif.reset_n);
  aes_lp_if lp (clk);

`ifdef AES_LP
  // DUT = AXI wrapper with the AES core in a switchable power domain (dv/upf/aes_lp_top.upf).
  import UPF::*;
  initial begin
    void'(supply_on("VDD", 0.70));
    void'(supply_on("VSS", 0.0));
  end
  initial lp.pwr_down_req = 1'b0;
  aes_lp_top dut (
    .aclk(clk), .aresetn(vif.reset_n), .pwr_down_req(lp.pwr_down_req), .pwr_state(lp.pwr_state),
    .core_pwr_en(lp.core_pwr_en), .core_iso_en(lp.core_iso_en),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready));
  always @* begin
    vif.cs = dut.u_axi.cs; vif.we = dut.u_axi.we; vif.address = dut.u_axi.address;
    vif.write_data = dut.u_axi.write_data; vif.read_data = dut.u_axi.read_data;
  end
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_pmu aes_pmu_sva u_pmu_sva (.*);
`elsif AES_JTAG
  // DUT = AXI4-Lite wrapper + debug monitor + JTAG access port + cross-trigger.
  // TCK (33 ns) is asynchronous to aclk; the reference model watches the monitor's
  // own APB port (behind the arbiter), so it checks JTAG and APB accesses alike.
  parameter real TCK_PERIOD_NS = 33.0;
  logic tck = 0;
  initial begin #1.3; forever #(TCK_PERIOD_NS / 2) tck = ~tck; end
  apb_if apb (clk);
  axis_if axis (clk);
  dbg_obs_if obs (clk);
  jtag_if jtag (tck);
  dbgbus_if dbus (clk);
  initial begin jtag.trst_n = 1'b0; jtag.tms = 1'b1; jtag.tdi = 1'b0; dbus.cti_trig_in = 1'b0; end
  aes_axi4l_jtag dut (
    .aclk(clk), .aresetn(vif.reset_n), .core_rst_n(1'b1),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready),
    .dbg_psel(apb.psel), .dbg_penable(apb.penable), .dbg_pwrite(apb.pwrite), .dbg_paddr(apb.paddr),
    .dbg_pwdata(apb.pwdata), .dbg_prdata(apb.prdata), .dbg_pready(apb.pready), .dbg_pslverr(apb.pslverr),
    .m_axis_trace_tdata(axis.tdata), .m_axis_trace_tvalid(axis.tvalid),
    .m_axis_trace_tready(axis.tready), .m_axis_trace_tlast(axis.tlast),
    .tck(tck), .trst_n(jtag.trst_n), .tms(jtag.tms), .tdi(jtag.tdi), .tdo(jtag.tdo), .tdo_en(jtag.tdo_en),
    .cti_trig_in(dbus.cti_trig_in), .cti_trig_out(dbus.cti_trig_out), .dbg_irq(dbus.dbg_irq));
  assign obs.aresetn = vif.reset_n;
  assign {obs.awaddr, obs.awvalid, obs.awready, obs.wdata, obs.wvalid, obs.wready, obs.bresp, obs.bvalid, obs.bready}
       = {axi.awaddr, axi.awvalid, axi.awready, axi.wdata, axi.wvalid, axi.wready, axi.bresp, axi.bvalid, axi.bready};
  assign {obs.araddr, obs.arvalid, obs.arready, obs.rdata, obs.rresp, obs.rvalid, obs.rready}
       = {axi.araddr, axi.arvalid, axi.arready, axi.rdata, axi.rresp, axi.rvalid, axi.rready};
  assign {obs.tdata, obs.tvalid, obs.tready, obs.tlast} = {axis.tdata, axis.tvalid, axis.tready, axis.tlast};
`ifdef GATE_LEVEL
  // Flat netlist: only ports. The debug-monitor reference model and the debug-bus log
  // are not built (aes_dbg_pkg / aes_jtag_pkg); the tests check values read back over
  // JTAG and APB, the AES scoreboard checks the AXI side, and cti_trig_out / dbg_irq
  // are ports.
  assign {obs.psel, obs.penable, obs.pwrite, obs.paddr, obs.pwdata, obs.prdata, obs.pready, obs.pslverr}
       = {apb.psel, apb.penable, apb.pwrite, apb.paddr, apb.pwdata, apb.prdata, apb.pready, apb.pslverr};
  assign {obs.freeze_trace, obs.freeze_cnt} = 2'b00;
  assign {dbus.psel, dbus.penable, dbus.pwrite, dbus.pready, dbus.pslverr, dbus.paddr, dbus.pwdata, dbus.prdata, dbus.gnt} = '0;
  assign dbus.trig_out = '0;
`else
  always @* begin
    vif.cs = dut.u_axi.u_aes.cs; vif.we = dut.u_axi.u_aes.we; vif.address = dut.u_axi.u_aes.address;
    vif.write_data = dut.u_axi.u_aes.write_data; vif.read_data = dut.u_axi.u_aes.read_data;
  end
  assign {obs.psel, obs.penable, obs.pwrite, obs.paddr, obs.pwdata, obs.prdata, obs.pready, obs.pslverr}
       = {dut.u_dbg.psel, dut.u_dbg.penable, dut.u_dbg.pwrite, dut.u_dbg.paddr, dut.u_dbg.pwdata,
          dut.u_dbg.prdata, dut.u_dbg.pready, dut.u_dbg.pslverr};
  assign {obs.freeze_trace, obs.freeze_cnt} = {dut.u_dbg.freeze_trace, dut.u_dbg.freeze_cnt};
  assign {dbus.psel, dbus.penable, dbus.pwrite, dbus.pready, dbus.pslverr, dbus.paddr, dbus.pwdata, dbus.prdata, dbus.gnt}
       = {dut.u_arb.s_psel, dut.u_arb.s_penable, dut.u_arb.s_pwrite, dut.u_arb.s_pready, dut.u_arb.s_pslverr,
          dut.u_arb.s_paddr, dut.u_arb.s_pwdata, dut.u_arb.s_prdata, dut.u_arb.gnt};
  assign dbus.trig_out = dut.trig_out;
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_dbg_mon aes_dbg_mon_sva #(.DEPTH(DEPTH), .AW(AW)) u_dbg_sva (.*);
  bind aes_jtag_dap aes_jtag_dap_sva u_dap_sva (.*);
  bind aes_apb_arb aes_apb_arb_sva u_arb_sva (.*);
  bind aes_cti aes_cti_sva u_cti_sva (.*);
`endif
  initial begin
    uvm_config_db#(virtual apb_if)::set(null, "uvm_test_top*", "apb_vif", apb);
    uvm_config_db#(virtual axis_if)::set(null, "uvm_test_top*", "axis_vif", axis);
    uvm_config_db#(virtual dbg_obs_if)::set(null, "uvm_test_top*", "dbg_obs", obs);
    uvm_config_db#(virtual jtag_if)::set(null, "uvm_test_top*", "jtag_vif", jtag);
    uvm_config_db#(virtual dbgbus_if)::set(null, "uvm_test_top*", "dbgbus", dbus);
  end
`elsif AES_DBG
  // DUT = AXI4-Lite wrapper + debug monitor (APB debug port, AXI-Stream trace port).
  apb_if apb (clk);
  axis_if axis (clk);
  dbg_obs_if obs (clk);
  aes_axi4l_dbg dut (
    .aclk(clk), .aresetn(vif.reset_n), .core_rst_n(1'b1),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready),
    .dbg_psel(apb.psel), .dbg_penable(apb.penable), .dbg_pwrite(apb.pwrite), .dbg_paddr(apb.paddr),
    .dbg_pwdata(apb.pwdata), .dbg_prdata(apb.prdata), .dbg_pready(apb.pready), .dbg_pslverr(apb.pslverr),
    .m_axis_trace_tdata(axis.tdata), .m_axis_trace_tvalid(axis.tvalid),
    .m_axis_trace_tready(axis.tready), .m_axis_trace_tlast(axis.tlast));
  always @* begin
    vif.cs = dut.u_axi.u_aes.cs; vif.we = dut.u_axi.u_aes.we; vif.address = dut.u_axi.u_aes.address;
    vif.write_data = dut.u_axi.u_aes.write_data; vif.read_data = dut.u_axi.u_aes.read_data;
  end
  assign obs.aresetn = vif.reset_n;
  assign {obs.awaddr, obs.awvalid, obs.awready, obs.wdata, obs.wvalid, obs.wready, obs.bresp, obs.bvalid, obs.bready}
       = {axi.awaddr, axi.awvalid, axi.awready, axi.wdata, axi.wvalid, axi.wready, axi.bresp, axi.bvalid, axi.bready};
  assign {obs.araddr, obs.arvalid, obs.arready, obs.rdata, obs.rresp, obs.rvalid, obs.rready}
       = {axi.araddr, axi.arvalid, axi.arready, axi.rdata, axi.rresp, axi.rvalid, axi.rready};
  assign {obs.psel, obs.penable, obs.pwrite, obs.paddr, obs.pwdata, obs.prdata, obs.pready, obs.pslverr}
       = {apb.psel, apb.penable, apb.pwrite, apb.paddr, apb.pwdata, apb.prdata, apb.pready, apb.pslverr};
  assign {obs.tdata, obs.tvalid, obs.tready, obs.tlast} = {axis.tdata, axis.tvalid, axis.tready, axis.tlast};
  assign {obs.freeze_trace, obs.freeze_cnt} = {dut.u_dbg.freeze_trace, dut.u_dbg.freeze_cnt};
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
  bind aes_dbg_mon aes_dbg_mon_sva #(.DEPTH(DEPTH), .AW(AW)) u_dbg_sva (.*);
  initial begin
    uvm_config_db#(virtual apb_if)::set(null, "uvm_test_top*", "apb_vif", apb);
    uvm_config_db#(virtual axis_if)::set(null, "uvm_test_top*", "axis_vif", axis);
    uvm_config_db#(virtual dbg_obs_if)::set(null, "uvm_test_top*", "dbg_obs", obs);
  end
`elsif AES_AXI
  // DUT = AXI4-Lite wrapper; the UVM agent drives the AXI channels.
  aes_axi4l dut (
    .aclk(clk), .aresetn(vif.reset_n), .core_rst_n(1'b1),
    .s_axi_awaddr(axi.awaddr), .s_axi_awprot(axi.awprot), .s_axi_awvalid(axi.awvalid), .s_axi_awready(axi.awready),
    .s_axi_wdata(axi.wdata), .s_axi_wstrb(axi.wstrb), .s_axi_wvalid(axi.wvalid), .s_axi_wready(axi.wready),
    .s_axi_bresp(axi.bresp), .s_axi_bvalid(axi.bvalid), .s_axi_bready(axi.bready),
    .s_axi_araddr(axi.araddr), .s_axi_arprot(axi.arprot), .s_axi_arvalid(axi.arvalid), .s_axi_arready(axi.arready),
    .s_axi_rdata(axi.rdata), .s_axi_rresp(axi.rresp), .s_axi_rvalid(axi.rvalid), .s_axi_rready(axi.rready));
`ifndef GATE_LEVEL
  // vif mirrors the inner aes.v port (read only), for tests that time events to it.
  always @* begin
    vif.cs = dut.u_aes.cs; vif.we = dut.u_aes.we; vif.address = dut.u_aes.address;
    vif.write_data = dut.u_aes.write_data; vif.read_data = dut.u_aes.read_data;
  end
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
  bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
`endif
`else
  aes dut (
    .clk(clk), .reset_n(vif.reset_n), .cs(vif.cs), .we(vif.we),
    .address(vif.address), .write_data(vif.write_data), .read_data(vif.read_data));

`ifndef GATE_LEVEL
  bind aes aes_sva #(.MAX_BUSY(300)) u_sva (.*);
`endif
`endif

  initial begin
`ifdef GATE_LEVEL
    // Bus inputs at a defined idle value from time 0 (not X until the driver's first
    // clocking-block drive), as a real bus master holds them during reset.
`ifdef AES_JTAG
    axi.awvalid = 0; axi.wvalid = 0; axi.arvalid = 0; axi.bready = 0; axi.rready = 0;
    axi.awaddr = '0; axi.araddr = '0; axi.wdata = '0; axi.wstrb = '0; axi.awprot = '0; axi.arprot = '0;
    apb.psel = 0; apb.penable = 0; apb.pwrite = 0; apb.paddr = '0; apb.pwdata = '0; axis.tready = 0;
`elsif AES_AXI
    axi.awvalid = 0; axi.wvalid = 0; axi.arvalid = 0; axi.bready = 0; axi.rready = 0;
    axi.awaddr = '0; axi.araddr = '0; axi.wdata = '0; axi.wstrb = '0; axi.awprot = '0; axi.arprot = '0;
`else
    vif.cs = 1'b0; vif.we = 1'b0; vif.address = '0; vif.write_data = '0;
`endif
`endif
    vif.reset_n = 1'b0;
    repeat (5) @(posedge clk);
`ifdef GATE_LEVEL
    // Release the asynchronous reset mid-cycle, away from the capturing edge
    // (recovery/removal checks in the cell models; the SDC false-paths reset_n).
    @(negedge clk);
`endif
    vif.reset_n <= 1'b1;
  end

`ifdef DUMP_SAIF
  // Switching activity of the DUT for power analysis: from reset release to the end of
  // the test (zero-delay = functional toggles only; with SDF, glitches are included).
  initial begin
    $set_toggle_region(tb_top.dut);
    @(posedge vif.reset_n);
    $toggle_start;
  end
  final begin
    $toggle_stop;
    $toggle_report("aes.saif", 1.0e-12, "tb_top.dut");
  end
`endif

  initial begin
    uvm_config_db#(virtual aes_if)::set(null, "uvm_test_top*", "vif", vif);
    uvm_config_db#(virtual axi4l_if)::set(null, "uvm_test_top*", "axi_vif", axi);
    uvm_config_db#(virtual aes_lp_if)::set(null, "uvm_test_top*", "lp_vif", lp);
`ifdef AES_AXI
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
`ifdef AES_DBG
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
`ifdef AES_JTAG
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
`ifdef AES_LP
    uvm_config_db#(bit)::set(null, "uvm_test_top*", "use_axi", 1'b1);
`endif
    run_test();
  end
endmodule
