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
    bit [31:0]        rdata;
    bit               is_reset;   // monitor-only: reset_n was asserted
    constraint c_delay { delay inside {[0:3]}; }
    `uvm_object_utils_begin(aes_bus_item)
      `uvm_field_int(we, UVM_ALL_ON) `uvm_field_int(addr, UVM_ALL_ON)
      `uvm_field_int(wdata, UVM_ALL_ON) `uvm_field_int(rdata, UVM_ALL_ON)
      `uvm_field_int(is_reset, UVM_ALL_ON)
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

  // ---------------------------------------------------------------- agent
  class aes_agent extends uvm_agent;
    `uvm_component_utils(aes_agent)
    aes_sequencer sqr; aes_driver drv; aes_monitor mon;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      sqr = aes_sequencer::type_id::create("sqr", this);
      drv = aes_driver::type_id::create("drv", this);
      mon = aes_monitor::type_id::create("mon", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      drv.seq_item_port.connect(sqr.seq_item_export);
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
    int unsigned n_ops, n_compared, n_errors, ops_since_init, ops_since_reset, n_busy_cmds;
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

    function void check_word(string what, bit [31:0] got, bit [31:0] exp);
      n_compared++;
      if (got !== exp) begin
        n_errors++;
        `uvm_error("SB", $sformatf("%s mismatch: got %08h expected %08h", what, got, exp))
      end
    endfunction

    function void write(aes_bus_item t);
      if (t.is_reset) begin reset_model(); return; end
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
      agent.mon.ap.connect(sb.analysis_export);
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
