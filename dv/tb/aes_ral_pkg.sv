// UVM register model (RAL) for the secworks AES register map, used through the
// existing agent: native cs/we port or the AXI4-Lite wrapper (AES_AXI / AES_DBG).
//
// Register map (word addresses, aes.v):
//   0x00 NAME0, 0x01 NAME1, 0x02 VERSION   RO constants
//   0x08 CTRL     [0] init, [1] next: write-only pulses (read back for one cycle only)
//                 [2] encdec, [3] keylen: read-only copies of CONFIG
//   0x09 STATUS   [0] ready, [1] valid: RO, volatile
//   0x0a CONFIG   [0] encdec, [1] keylen: write-only (reads return 0)
//   0x10-0x17 KEY0-7, 0x20-0x23 BLOCK0-3: write-only
//   0x30-0x33 RESULT0-3: RO, volatile
// CONFIG is only visible through CTRL[3:2]: a callback on the CONFIG fields
// updates the CTRL mirror whenever CONFIG is predicted.
//
// Prediction is explicit: aes_reg_predictor listens to the agent's monitor, so
// accesses from any sequence (RAL or raw bus items) keep the mirror current.
// It drops SLVERR writes (the AXI wrapper does not issue them to aes.v) and
// resets the model on a bus reset.
package aes_ral_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  import aes_tb_pkg::*;

  // ---------------------------------------------------------------- registers
  class aes_reg_const extends uvm_reg;
    `uvm_object_utils(aes_reg_const)
    rand uvm_reg_field value;
    function new(string name = "aes_reg_const"); super.new(name, 32, UVM_NO_COVERAGE); endfunction
    function void build(bit [31:0] v);
      value = uvm_reg_field::type_id::create("value");
      value.configure(this, 32, 0, "RO", 0, v, 1, 0, 1);
    endfunction
  endclass

  class aes_reg_ctrl extends uvm_reg;
    `uvm_object_utils(aes_reg_ctrl)
    rand uvm_reg_field init, next;
    uvm_reg_field encdec, keylen;
    function new(string name = "aes_reg_ctrl"); super.new(name, 32, UVM_NO_COVERAGE); endfunction
    function void build();
      init   = uvm_reg_field::type_id::create("init");
      next   = uvm_reg_field::type_id::create("next");
      encdec = uvm_reg_field::type_id::create("encdec");
      keylen = uvm_reg_field::type_id::create("keylen");
      // configure(parent, size, lsb, access, volatile, reset, has_reset, is_rand, indv_access)
      init.configure  (this, 1, 0, "WO", 1, 0, 1, 1, 0);
      next.configure  (this, 1, 1, "WO", 1, 0, 1, 1, 0);
      encdec.configure(this, 1, 2, "RO", 0, 0, 1, 0, 0);
      keylen.configure(this, 1, 3, "RO", 0, 0, 1, 0, 0);
      init.set_compare(UVM_NO_CHECK);
      next.set_compare(UVM_NO_CHECK);
    endfunction
  endclass

  class aes_reg_status extends uvm_reg;
    `uvm_object_utils(aes_reg_status)
    uvm_reg_field ready, valid;
    function new(string name = "aes_reg_status"); super.new(name, 32, UVM_NO_COVERAGE); endfunction
    function void build();
      ready = uvm_reg_field::type_id::create("ready");
      valid = uvm_reg_field::type_id::create("valid");
      // ready: aes.v resets ready_reg to 0 and copies core_ready (1 when idle) on the
      // next edge, so software sees 1 after reset.
      ready.configure(this, 1, 0, "RO", 1, 1, 1, 0, 0);
      valid.configure(this, 1, 1, "RO", 1, 0, 1, 0, 0);
    endfunction
  endclass

  class aes_reg_config extends uvm_reg;
    `uvm_object_utils(aes_reg_config)
    rand uvm_reg_field encdec, keylen;
    function new(string name = "aes_reg_config"); super.new(name, 32, UVM_NO_COVERAGE); endfunction
    function void build();
      encdec = uvm_reg_field::type_id::create("encdec");
      keylen = uvm_reg_field::type_id::create("keylen");
      encdec.configure(this, 1, 0, "WO", 0, 0, 1, 1, 0);
      keylen.configure(this, 1, 1, "WO", 0, 0, 1, 1, 0);
    endfunction
  endclass

  class aes_reg_wo32 extends uvm_reg;
    `uvm_object_utils(aes_reg_wo32)
    rand uvm_reg_field value;
    function new(string name = "aes_reg_wo32"); super.new(name, 32, UVM_NO_COVERAGE); endfunction
    function void build();
      value = uvm_reg_field::type_id::create("value");
      value.configure(this, 32, 0, "WO", 0, 0, 1, 1, 1);
    endfunction
  endclass

  class aes_reg_result extends uvm_reg;
    `uvm_object_utils(aes_reg_result)
    uvm_reg_field value;
    function new(string name = "aes_reg_result"); super.new(name, 32, UVM_NO_COVERAGE); endfunction
    function void build();
      value = uvm_reg_field::type_id::create("value");
      // not volatile: a test predicts the expected result before mirror(UVM_CHECK)
      value.configure(this, 32, 0, "RO", 0, 0, 1, 0, 1);
    endfunction
  endclass

  // CONFIG side effect: CTRL[3:2] read back the CONFIG bits.
  class aes_config_cb extends uvm_reg_cbs;
    `uvm_object_utils(aes_config_cb)
    uvm_reg_field dst;
    function new(string name = "aes_config_cb"); super.new(name); endfunction
    virtual function void post_predict(input uvm_reg_field fld, input uvm_reg_data_t previous,
                                       inout uvm_reg_data_t value, input uvm_predict_e kind,
                                       input uvm_path_e path, input uvm_reg_map map);
      if (kind == UVM_PREDICT_WRITE) void'(dst.predict(value, .kind(UVM_PREDICT_DIRECT)));
    endfunction
  endclass

  // ---------------------------------------------------------------- block
  class aes_reg_block extends uvm_reg_block;
    `uvm_object_utils(aes_reg_block)
    aes_reg_const  NAME0, NAME1, VERSION;
    aes_reg_ctrl   CTRL;
    aes_reg_status STATUS;
    aes_reg_config CONFIG;
    aes_reg_wo32   KEY[8], BLOCK[4];
    aes_reg_result RESULT[4];
    function new(string name = "aes_reg_block"); super.new(name, UVM_NO_COVERAGE); endfunction

    function void build();
      aes_config_cb cb_e, cb_k;
      // word addresses: n_bytes 4, byte_addressing off
      default_map = create_map("map", 0, 4, UVM_LITTLE_ENDIAN, 0);
      NAME0 = aes_reg_const::type_id::create("NAME0");     NAME0.configure(this);   NAME0.build(CORE_NAME0);
      NAME1 = aes_reg_const::type_id::create("NAME1");     NAME1.configure(this);   NAME1.build(CORE_NAME1);
      VERSION = aes_reg_const::type_id::create("VERSION"); VERSION.configure(this); VERSION.build(CORE_VERSION);
      CTRL = aes_reg_ctrl::type_id::create("CTRL");        CTRL.configure(this);    CTRL.build();
      STATUS = aes_reg_status::type_id::create("STATUS");  STATUS.configure(this);  STATUS.build();
      CONFIG = aes_reg_config::type_id::create("CONFIG");  CONFIG.configure(this);  CONFIG.build();
      default_map.add_reg(NAME0, ADDR_NAME0, "RO");
      default_map.add_reg(NAME1, ADDR_NAME1, "RO");
      default_map.add_reg(VERSION, ADDR_VERSION, "RO");
      default_map.add_reg(CTRL, ADDR_CTRL, "RW");
      default_map.add_reg(STATUS, ADDR_STATUS, "RO");
      default_map.add_reg(CONFIG, ADDR_CONFIG, "RW");
      foreach (KEY[i]) begin
        KEY[i] = aes_reg_wo32::type_id::create($sformatf("KEY%0d", i));
        KEY[i].configure(this); KEY[i].build(); default_map.add_reg(KEY[i], ADDR_KEY0 + i, "RW");
      end
      foreach (BLOCK[i]) begin
        BLOCK[i] = aes_reg_wo32::type_id::create($sformatf("BLOCK%0d", i));
        BLOCK[i].configure(this); BLOCK[i].build(); default_map.add_reg(BLOCK[i], ADDR_BLOCK0 + i, "RW");
      end
      foreach (RESULT[i]) begin
        RESULT[i] = aes_reg_result::type_id::create($sformatf("RESULT%0d", i));
        RESULT[i].configure(this); RESULT[i].build(); default_map.add_reg(RESULT[i], ADDR_RESULT0 + i, "RO");
      end
      cb_e = aes_config_cb::type_id::create("cb_encdec"); cb_e.dst = CTRL.encdec;
      cb_k = aes_config_cb::type_id::create("cb_keylen"); cb_k.dst = CTRL.keylen;
      uvm_reg_field_cb::add(CONFIG.encdec, cb_e);
      uvm_reg_field_cb::add(CONFIG.keylen, cb_k);
      lock_model();
      // write-only registers have no readable reset value at their own address
      uvm_resource_db#(bit)::set({"REG::", CONFIG.get_full_name()}, "NO_REG_HW_RESET_TEST", 1, this);
      foreach (KEY[i])   uvm_resource_db#(bit)::set({"REG::", KEY[i].get_full_name()}, "NO_REG_HW_RESET_TEST", 1, this);
      foreach (BLOCK[i]) uvm_resource_db#(bit)::set({"REG::", BLOCK[i].get_full_name()}, "NO_REG_HW_RESET_TEST", 1, this);
    endfunction
  endclass

  // ---------------------------------------------------------------- adapter
  // One RAL access = one aes_bus_item. Byte enables map to WSTRB (AXI only), and an
  // AXI SLVERR comes back as UVM_NOT_OK. force_strb (test hook) overrides WSTRB once.
  class aes_reg_adapter extends uvm_reg_adapter;
    `uvm_object_utils(aes_reg_adapter)
    bit [3:0] force_strb; bit force_next;
    function new(string name = "aes_reg_adapter");
      super.new(name);
      supports_byte_enable = 1;
      provides_responses = 0;   // the driver fills rdata/resp into the request item
    endfunction
    virtual function uvm_sequence_item reg2bus(const ref uvm_reg_bus_op rw);
      aes_bus_item t = aes_bus_item::type_id::create("ral");
      t.we = (rw.kind == UVM_WRITE); t.addr = rw.addr[7:0]; t.wdata = rw.data[31:0];
      t.wstrb = rw.byte_en[3:0]; t.delay = 0;
      if (force_next) begin t.wstrb = force_strb; force_next = 0; end
      return t;
    endfunction
    virtual function void bus2reg(uvm_sequence_item bus_item, ref uvm_reg_bus_op rw);
      aes_bus_item t;
      if (!$cast(t, bus_item)) `uvm_fatal("ADAPT", "not an aes_bus_item")
      rw.kind = t.we ? UVM_WRITE : UVM_READ;
      rw.addr = t.addr;
      rw.data = t.we ? t.wdata : t.rdata;
      rw.byte_en = t.wstrb;
      rw.status = (t.resp == 2'b10) ? UVM_NOT_OK : UVM_IS_OK;
    endfunction
  endclass

  // ---------------------------------------------------------------- predictor
  class aes_reg_predictor extends uvm_reg_predictor #(aes_bus_item);
    `uvm_component_utils(aes_reg_predictor)
    int unsigned n_dropped;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    virtual function void write(aes_bus_item tr);
      if (tr.is_reset) begin
        aes_reg_block rb;
        if ($cast(rb, map.get_parent())) rb.reset();
        return;
      end
      if (tr.we && tr.resp == 2'b10) begin n_dropped++; return; end   // SLVERR: not issued
      super.write(tr);
    endfunction
  endclass

  // ---------------------------------------------------------------- env
  class aes_ral_env extends aes_env;
    `uvm_component_utils(aes_ral_env)
    aes_reg_block regmodel; aes_reg_adapter adapter; aes_reg_predictor predictor;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      regmodel = aes_reg_block::type_id::create("regmodel");
      regmodel.build();
      regmodel.reset();
      adapter = aes_reg_adapter::type_id::create("adapter");
      predictor = aes_reg_predictor::type_id::create("predictor", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      regmodel.default_map.set_sequencer(agent.sqr, adapter);
      regmodel.default_map.set_auto_predict(0);
      predictor.map = regmodel.default_map;
      predictor.adapter = adapter;
      agent.ap.connect(predictor.bus_in);
    endfunction
  endclass

  // ---------------------------------------------------------------- tests
  class aes_ral_base_test extends aes_base_test;
    `uvm_component_utils(aes_ral_base_test)
    aes_ral_env renv;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      set_type_override_by_type(aes_env::get_type(), aes_ral_env::get_type());
      super.build_phase(phase);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      if (!$cast(renv, env)) `uvm_fatal("RAL", "env is not aes_ral_env")
    endfunction
    function void chk(uvm_status_e s, string what);
      if (s != UVM_IS_OK) `uvm_error("RAL", {what, ": status not OK"})
    endfunction
    // Poll STATUS.ready through the model; returns STATUS.valid.
    task wait_ready(output bit valid);
      uvm_status_e s; uvm_reg_data_t v; int n = 0;
      repeat (4) @(posedge vif.clk);
      do begin
        renv.regmodel.STATUS.read(s, v); chk(s, "STATUS read");
        if (++n > 500) `uvm_fatal("HANG", "core never returned ready")
      end while (!v[0]);
      valid = v[1];
    endtask
  endclass

  // Reset values of every readable register (uvm_reg_hw_reset_seq), then a
  // register-level AES operation per (encdec, keylen) with RAL mirror checks.
  class aes_ral_test extends aes_ral_base_test;
    `uvm_component_utils(aes_ral_test)
    int unsigned n_ops = 8, n_checked;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction

    task ral_op(bit encdec, bit keylen, bit [255:0] key, bit [127:0] blk);
      aes_reg_block m = renv.regmodel; uvm_status_e s; bit valid; bit [127:0] exp;
      foreach (m.KEY[i]) begin m.KEY[i].write(s, key[(7 - i) * 32 +: 32]); chk(s, "KEY write"); end
      m.CONFIG.write(s, {keylen, encdec}); chk(s, "CONFIG write");
      m.CTRL.write(s, 'h1); chk(s, "CTRL init");
      wait_ready(valid);
      foreach (m.BLOCK[i]) begin m.BLOCK[i].write(s, blk[(3 - i) * 32 +: 32]); chk(s, "BLOCK write"); end
      m.CTRL.write(s, 'h2); chk(s, "CTRL next");
      wait_ready(valid);
      if (!valid) `uvm_error("RAL", "STATUS.valid not set after next")
      dpi_aes(encdec, keylen, key, blk, exp);
      foreach (m.RESULT[i]) begin
        void'(m.RESULT[i].predict(exp[(3 - i) * 32 +: 32]));
        m.RESULT[i].mirror(s, UVM_CHECK); chk(s, "RESULT mirror");
      end
      // CTRL[3:2] must equal the CONFIG written above (callback prediction)
      m.CTRL.mirror(s, UVM_CHECK); chk(s, "CTRL mirror");
      n_checked++;
    endtask

    task run_phase(uvm_phase phase);
      uvm_reg_hw_reset_seq rst = uvm_reg_hw_reset_seq::type_id::create("rst");
      phase.raise_objection(this);
      wait_reset_done();
      rst.model = renv.regmodel;
      rst.start(null);
      void'($value$plusargs("N_OPS=%d", n_ops));
      for (int i = 0; i < n_ops; i++) begin
        bit [255:0] key; bit [127:0] blk;
        key = {$urandom, $urandom, $urandom, $urandom, $urandom, $urandom, $urandom, $urandom};
        blk = {$urandom, $urandom, $urandom, $urandom};
        ral_op(i[0], i[1], key, blk);
      end
      `uvm_info("RAL", $sformatf("%0d RAL operations checked, %0d SLVERR writes dropped by the predictor",
                                 n_checked, renv.predictor.n_dropped), UVM_NONE)
      phase.drop_objection(this);
    endtask
  endclass

  // AXI only: a RAL write with partial strobes answers SLVERR (UVM_NOT_OK); the
  // predictor must not update the mirror and the register must keep its value.
  class aes_ral_slverr_test extends aes_ral_base_test;
    `uvm_component_utils(aes_ral_slverr_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      aes_reg_block m; uvm_status_e s;
      phase.raise_objection(this);
      wait_reset_done();
      m = renv.regmodel;
      m.CONFIG.write(s, 2'b01); chk(s, "CONFIG write");
      for (int i = 0; i < 8; i++) begin
        bit [3:0] strb = 4'($urandom_range(0, 14));
        renv.adapter.force_strb = strb; renv.adapter.force_next = 1;
        m.CONFIG.write(s, 2'b10);
        if (s != UVM_NOT_OK) `uvm_error("RAL", $sformatf("WSTRB=%h write returned %s, expected UVM_NOT_OK", strb, s.name()))
        m.CTRL.mirror(s, UVM_CHECK); chk(s, "CTRL mirror");   // still encdec=1, keylen=0
      end
      if (renv.predictor.n_dropped != 8) `uvm_error("RAL", $sformatf("predictor dropped %0d SLVERR writes, expected 8", renv.predictor.n_dropped))
      `uvm_info("RAL", "8 partial-strobe writes: UVM_NOT_OK, mirror unchanged", UVM_NONE)
      begin   // the core still works after the rejected writes
        aes_fips_seq f = aes_fips_seq::type_id::create("f");
        f.start(env.agent.sqr);
      end
      phase.drop_objection(this);
    endtask
  endclass
endpackage
