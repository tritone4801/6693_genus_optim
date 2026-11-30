// UVM environment for aes128_pipe (fully unrolled AES-128 encryptor).
//   item       : one (key, block) and the idle cycles before it
//   driver     : in_valid/in_key/in_block; idle cycles drive random data with in_valid = 0
//   monitor    : input and output transactions with their cycle numbers
//   scoreboard : C model (dpi_aes) per accepted block, in-order compare, exact latency,
//                nothing lost at the end; a reset drops whatever was in flight
package aes_pipe_tb_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"

  localparam int LATENCY = 12;

  import "DPI-C" function void dpi_aes(input int encdec, input int keylen, input bit [255:0] key,
                                       input bit [127:0] block, output bit [127:0] result);

  // ---------------------------------------------------------------- item
  class pipe_item extends uvm_sequence_item;
    rand bit [127:0]  key, block;
    rand int unsigned gap;            // idle cycles before this block
    logic [127:0]     data;           // monitor: block (input side) or ciphertext (output side), 4-state
    longint           cyc;            // monitor: cycle number
    bit               is_reset;
    constraint c_gap { gap dist {0 := 6, 1 := 2, [2:5] := 1, [6:20] := 1}; }
    `uvm_object_utils_begin(pipe_item)
      `uvm_field_int(key, UVM_ALL_ON) `uvm_field_int(block, UVM_ALL_ON) `uvm_field_int(gap, UVM_ALL_ON)
    `uvm_object_utils_end
    function new(string name = "pipe_item"); super.new(name); endfunction
  endclass

  typedef uvm_sequencer #(pipe_item) pipe_sequencer;

  // ---------------------------------------------------------------- driver
  class pipe_driver extends uvm_driver #(pipe_item);
    `uvm_component_utils(pipe_driver)
    virtual aes_pipe_if vif;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual aes_pipe_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no vif")
    endfunction
    task run_phase(uvm_phase phase);
      vif.drv_cb.in_valid <= 0; vif.drv_cb.in_key <= '0; vif.drv_cb.in_block <= '0;
      forever begin
        seq_item_port.try_next_item(req);
        if (req == null) begin   // no traffic: idle cycle with random data
          @(vif.drv_cb);
          vif.drv_cb.in_valid <= 0;
          vif.drv_cb.in_key <= {4{$urandom}}; vif.drv_cb.in_block <= {4{$urandom}};
          continue;
        end
        repeat (req.gap) begin
          @(vif.drv_cb);
          vif.drv_cb.in_valid <= 0;
          vif.drv_cb.in_key <= {4{$urandom}}; vif.drv_cb.in_block <= {4{$urandom}};
        end
        @(vif.drv_cb);
        vif.drv_cb.in_valid <= 1; vif.drv_cb.in_key <= req.key; vif.drv_cb.in_block <= req.block;
        seq_item_port.item_done();
      end
    endtask
  endclass

  // ---------------------------------------------------------------- monitor
  class pipe_monitor extends uvm_monitor;
    `uvm_component_utils(pipe_monitor)
    virtual aes_pipe_if vif;
    uvm_analysis_port #(pipe_item) ap_in, ap_out;
    function new(string name, uvm_component parent);
      super.new(name, parent); ap_in = new("ap_in", this); ap_out = new("ap_out", this);
    endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual aes_pipe_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no vif")
    endfunction
    task run_phase(uvm_phase phase);
      longint cyc = 0; bit in_reset = 0;
      bit [1:0] rst_hist = '0;   // the DUT sees reset_n RST_SYNC = 2 edges late (synchronizer)
      forever begin
        bit rst_eff_n;
        @(vif.mon_cb); cyc++;
        rst_eff_n = rst_hist[1]; rst_hist = {rst_hist[0], vif.mon_cb.reset_n};
        if (!rst_eff_n) begin
          if (!in_reset) begin pipe_item r = pipe_item::type_id::create("reset"); r.is_reset = 1; ap_in.write(r); end
          in_reset = 1; continue;
        end
        in_reset = 0;
        if (vif.mon_cb.in_valid) begin
          pipe_item t = pipe_item::type_id::create("in");
          t.key = vif.mon_cb.in_key; t.data = vif.mon_cb.in_block; t.cyc = cyc; ap_in.write(t);
        end
        if (vif.mon_cb.out_valid) begin
          pipe_item t = pipe_item::type_id::create("out");
          t.data = vif.mon_cb.out_block; t.cyc = cyc; ap_out.write(t);
        end
      end
    endtask
  endclass

  // ---------------------------------------------------------------- scoreboard + coverage
  `uvm_analysis_imp_decl(_in)
  `uvm_analysis_imp_decl(_out)
  class pipe_scoreboard extends uvm_component;
    `uvm_component_utils(pipe_scoreboard)
    uvm_analysis_imp_in  #(pipe_item, pipe_scoreboard) in_export;
    uvm_analysis_imp_out #(pipe_item, pipe_scoreboard) out_export;
    typedef struct { bit [127:0] exp; longint cyc; } pend_t;
    pend_t pend[$];
    int unsigned n_in, n_out, n_errors, n_dropped;
    longint last_in_cyc = -1; bit [127:0] last_key; bit have_last;
    int cv_gap; bit cv_new_key; int cv_kind;
    covergroup cg_in;
      option.per_instance = 1;
      cp_gap  : coverpoint cv_gap { bins back_to_back = {0}; bins one = {1}; bins short_gap = {[2:5]}; bins long_gap = {[6:$]}; }
      cp_key  : coverpoint cv_new_key { bins same_key = {0}; bins new_key = {1}; }
      cp_kind : coverpoint cv_kind { bins zeros = {0}; bins ones = {1}; bins other = {2}; }
      x_gap_key : cross cp_gap, cp_key;
    endgroup
    function new(string name, uvm_component parent);
      super.new(name, parent); in_export = new("in_export", this); out_export = new("out_export", this); cg_in = new();
    endfunction
    function void write_in(pipe_item t);
      pend_t p;
      if (t.is_reset) begin n_dropped += pend.size(); pend.delete(); have_last = 0; last_in_cyc = -1; return; end
      dpi_aes(1, 0, {t.key, 128'h0}, t.data, p.exp); p.cyc = t.cyc; pend.push_back(p); n_in++;
      cv_gap = (last_in_cyc < 0) ? 99 : t.cyc - last_in_cyc - 1;
      cv_new_key = !have_last || (t.key != last_key);
      cv_kind = (t.data == '0) ? 0 : (t.data == '1) ? 1 : 2;
      cg_in.sample();
      last_in_cyc = t.cyc; last_key = t.key; have_last = 1;
    endfunction
    function void write_out(pipe_item t);
      pend_t p;
      if (!pend.size()) begin n_errors++; `uvm_error("SB", "output with no block in flight") return; end
      p = pend.pop_front(); n_out++;
      if (t.data !== p.exp) begin
        n_errors++; `uvm_error("SB", $sformatf("ciphertext mismatch: got %h expected %h", t.data, p.exp))
      end
      if (t.cyc - p.cyc != LATENCY) begin
        n_errors++; `uvm_error("SB", $sformatf("latency %0d, expected %0d", t.cyc - p.cyc, LATENCY))
      end
    endfunction
    function void check_phase(uvm_phase phase);
      if (pend.size()) begin n_errors++; `uvm_error("SB", $sformatf("%0d blocks never came out", pend.size())) end
    endfunction
    function void report_phase(uvm_phase phase);
      `uvm_info("SB", $sformatf("blocks in %0d, out %0d, dropped by reset %0d, errors %0d, input coverage %.1f%%",
                n_in, n_out, n_dropped, n_errors, cg_in.get_inst_coverage()), UVM_NONE)
      if (n_errors == 0 && n_out > 0) `uvm_info("SB", "TEST PASSED", UVM_NONE)
      else `uvm_error("SB", "TEST FAILED")
    endfunction
  endclass

  // ---------------------------------------------------------------- env
  class pipe_env extends uvm_env;
    `uvm_component_utils(pipe_env)
    pipe_sequencer sqr; pipe_driver drv; pipe_monitor mon; pipe_scoreboard sb;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      sqr = pipe_sequencer::type_id::create("sqr", this);
      drv = pipe_driver::type_id::create("drv", this);
      mon = pipe_monitor::type_id::create("mon", this);
      sb  = pipe_scoreboard::type_id::create("sb", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      drv.seq_item_port.connect(sqr.seq_item_export);
      mon.ap_in.connect(sb.in_export); mon.ap_out.connect(sb.out_export);
    endfunction
  endclass

  // ---------------------------------------------------------------- sequences
  class pipe_base_seq extends uvm_sequence #(pipe_item);
    `uvm_object_utils(pipe_base_seq)
    function new(string name = "pipe_base_seq"); super.new(name); endfunction
    task send(bit [127:0] k, bit [127:0] b, int unsigned g = 0);
      pipe_item t = pipe_item::type_id::create("t");
      start_item(t);
      if (!t.randomize() with { key == k; block == b; gap == g; }) `uvm_fatal("RND", "send")
      finish_item(t);
    endtask
  endclass

  // FIPS-197 C.1 and SP 800-38A F.1.1 (AES-128 ECB), back to back.
  class pipe_fips_seq extends pipe_base_seq;
    `uvm_object_utils(pipe_fips_seq)
    function new(string name = "pipe_fips_seq"); super.new(name); endfunction
    task body();
      bit [127:0] k2 = 128'h2b7e151628aed2a6abf7158809cf4f3c;
      send(128'h000102030405060708090a0b0c0d0e0f, 128'h00112233445566778899aabbccddeeff);
      send(k2, 128'h6bc1bee22e409f96e93d7e117393172a);
      send(k2, 128'hae2d8a571e03ac9c9eb76fac45af8e51);
      send(k2, 128'h30c81c46a35ce411e5fbc1191a0a52ef);
      send(k2, 128'hf69f2445df4f9b17ad2b417be66c3710);
    endtask
  endclass

  // Random blocks: new key with probability p_new_key %, gaps from the item constraint
  // (or all back to back), special blocks (all 0 / all 1) mixed in.
  class pipe_rand_seq extends pipe_base_seq;
    `uvm_object_utils(pipe_rand_seq)
    int unsigned n = 200, p_new_key = 50; bit back_to_back;
    function new(string name = "pipe_rand_seq"); super.new(name); endfunction
    task body();
      bit [127:0] k = {4{$urandom}};
      for (int i = 0; i < n; i++) begin
        pipe_item t = pipe_item::type_id::create($sformatf("b%0d", i));
        start_item(t);
        if (!t.randomize() with {
              block dist {128'h0 := 1, {128{1'b1}} := 1, [128'h1 : {{127{1'b1}}, 1'b0}] :/ 8};
              back_to_back -> gap == 0; }) `uvm_fatal("RND", "rand")
        if ($urandom_range(99) >= p_new_key) t.key = k;
        k = t.key;
        finish_item(t);
      end
    endtask
  endclass

  // ---------------------------------------------------------------- tests
  class pipe_base_test extends uvm_test;
    `uvm_component_utils(pipe_base_test)
    pipe_env env; virtual aes_pipe_if vif;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      env = pipe_env::type_id::create("env", this);
      if (!uvm_config_db#(virtual aes_pipe_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no vif")
    endfunction
    task wait_reset_done(); @(posedge vif.reset_n); repeat (2) @(posedge vif.clk); endtask
    task drain(); repeat (LATENCY + 4) @(posedge vif.clk); endtask
    function void report_phase(uvm_phase phase);
      uvm_report_server rs = uvm_report_server::get_server();
      if (rs.get_severity_count(UVM_ERROR) + rs.get_severity_count(UVM_FATAL) == 0)
        `uvm_info("RESULT", "*** UVM TEST PASSED ***", UVM_NONE)
      else `uvm_info("RESULT", "*** UVM TEST FAILED ***", UVM_NONE)
    endfunction
  endclass

  class pipe_fips_test extends pipe_base_test;
    `uvm_component_utils(pipe_fips_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      pipe_fips_seq s = pipe_fips_seq::type_id::create("s");
      phase.raise_objection(this); wait_reset_done(); s.start(env.sqr); drain(); phase.drop_objection(this);
    endtask
  endclass

  // +N_OPS=<blocks>, +B2B (all back to back), +NEWKEY=<percent>
  class pipe_rand_test extends pipe_base_test;
    `uvm_component_utils(pipe_rand_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      pipe_rand_seq s = pipe_rand_seq::type_id::create("s");
      void'($value$plusargs("N_OPS=%d", s.n));
      void'($value$plusargs("NEWKEY=%d", s.p_new_key));
      s.back_to_back = $test$plusargs("B2B");
      phase.raise_objection(this); wait_reset_done(); s.start(env.sqr); drain(); phase.drop_objection(this);
    endtask
  endclass

  // Resets in the middle of back-to-back traffic: in-flight blocks are dropped, no
  // stale output may appear afterwards, and traffic after each reset is correct.
  class pipe_reset_test extends pipe_base_test;
    `uvm_component_utils(pipe_reset_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this); wait_reset_done();
      for (int k = 0; k < 4; k++) begin
        pipe_rand_seq s = pipe_rand_seq::type_id::create($sformatf("s%0d", k));
        s.n = 40; s.back_to_back = (k % 2 == 0);
        fork
          s.start(env.sqr);
          begin
            repeat ($urandom_range(3, 30)) @(posedge vif.clk);
            @(negedge vif.clk); vif.reset_n = 1'b0;
            repeat ($urandom_range(1, 3)) @(posedge vif.clk);
            @(negedge vif.clk); vif.reset_n = 1'b1;
          end
        join
        drain();
      end
      begin pipe_fips_seq f = pipe_fips_seq::type_id::create("f"); f.start(env.sqr); end
      drain();
      phase.drop_objection(this);
    endtask
  endclass
endpackage
