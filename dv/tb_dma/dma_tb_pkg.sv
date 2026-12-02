// UVM testbench for the AES DMA subsystem (aes_dma_sys; DMA=1 in run.sh).
//  - axil_cpu : AXI4-Lite master BFM for the CPU port (AW/W in random order, random
//               BREADY/RREADY delay); a write and a read may be in flight together
//  - axi4_mem : AXI4 memory slave with random AR/AW/W ready, gaps between R beats,
//               B delay, and SLVERR injection on chosen read words / write bursts;
//               checks the burst form (INCR, 4 x 32-bit, 16-byte aligned, no 4 KB
//               crossing, WLAST on the last beat)
//  - tests    : the CPU loads the key and runs init, programs the DMA, waits for
//               irq; every destination block is checked against the C model
//               (dpi_aes) for the key, key length and direction in force
package dma_tb_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  import "DPI-C" function void dpi_aes(input int encdec, input int keylen, input bit [255:0] key,
                                       input bit [127:0] block, output bit [127:0] result);

  localparam bit [11:0] AES_NAME0 = 12'h000, AES_CTRL = 12'h020, AES_STATUS = 12'h024, AES_CONFIG = 12'h028,
                        AES_KEY0 = 12'h040, AES_RESULT0 = 12'h0C0;
  localparam bit [11:0] DMA_CTRL = 12'h400, DMA_STATUS = 12'h404, DMA_SRC = 12'h408, DMA_DST = 12'h40C,
                        DMA_NBLK = 12'h410, DMA_BLKCNT = 12'h414, DMA_ERRINFO = 12'h418, DMA_ID = 12'h41C;
  localparam bit [1:0]  OKAY = 2'b00, SLVERR = 2'b10, DECERR = 2'b11;

  // ---------------------------------------------------------------- CPU BFM
  class axil_cpu extends uvm_component;
    `uvm_component_utils(axil_cpu)
    virtual axil12_if v;
    semaphore wlock = new(1), rlock = new(1);
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual axil12_if)::get(this, "", "cpu_vif", v)) `uvm_fatal("NOVIF", "no cpu_vif")
    endfunction
    task run_phase(uvm_phase phase);
      v.cb.awvalid <= 0; v.cb.wvalid <= 0; v.cb.bready <= 0; v.cb.arvalid <= 0; v.cb.rready <= 0;
    endtask
    // Every drive is made right after a clock edge: a clocking-block drive issued
    // between edges takes effect at the next edge, the same edge at which the
    // following @(v.cb) returns, so a VALID raised there would be lowered again
    // before the DUT ever saw it.
    task write(bit [11:0] a, bit [31:0] d, output bit [1:0] resp, input bit [3:0] strb = 4'hF);
      wlock.get();
      @(v.cb);
      fork
        begin
          repeat ($urandom_range(0, 2)) @(v.cb);
          v.cb.awaddr <= a; v.cb.awvalid <= 1;
          do @(v.cb); while (!v.cb.awready);
          v.cb.awvalid <= 0;
        end
        begin
          repeat ($urandom_range(0, 2)) @(v.cb);
          v.cb.wdata <= d; v.cb.wstrb <= strb; v.cb.wvalid <= 1;
          do @(v.cb); while (!v.cb.wready);
          v.cb.wvalid <= 0;
        end
      join
      repeat ($urandom_range(0, 2)) @(v.cb);
      v.cb.bready <= 1;
      do @(v.cb); while (!v.cb.bvalid);
      resp = v.cb.bresp; v.cb.bready <= 0;
      wlock.put();
    endtask
    task read(bit [11:0] a, output bit [31:0] d, output bit [1:0] resp);
      rlock.get();
      @(v.cb);
      v.cb.araddr <= a; v.cb.arvalid <= 1;
      do @(v.cb); while (!v.cb.arready);
      v.cb.arvalid <= 0;
      repeat ($urandom_range(0, 2)) @(v.cb);
      v.cb.rready <= 1;
      do @(v.cb); while (!v.cb.rvalid);
      d = v.cb.rdata; resp = v.cb.rresp; v.cb.rready <= 0;
      rlock.put();
    endtask
  endclass

  // ---------------------------------------------------------------- memory model
  class axi4_mem extends uvm_component;
    `uvm_component_utils(axi4_mem)
    typedef struct { bit [31:0] addr; int len; } burst_t;
    virtual axi4_mem_if v;
    bit [31:0] mem [bit [29:0]];
    int unsigned ready_pct = 100, gap_pct = 0, bdly_max = 0;
    bit [29:0] rd_err [$];     // word addresses answered with SLVERR (data still returned)
    bit [31:0] wr_err [$];     // burst addresses answered with SLVERR (nothing written)
    burst_t arq [$], awq [$];
    bit [31:0] wq [$]; bit wlq [$];
    int unsigned n_rbursts, n_wbursts, n_rbeats, n_wbeats, n_rerr, n_werr;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      if (!uvm_config_db#(virtual axi4_mem_if)::get(this, "", "mem_vif", v)) `uvm_fatal("NOVIF", "no mem_vif")
    endfunction
    function bit [31:0] rd(bit [31:0] a);
      return mem.exists(a[31:2]) ? mem[a[31:2]] : {a[31:2], 2'b00} ^ 32'hA5A5_0000;
    endfunction
    function void check_burst(string ch, bit [31:0] a, bit [7:0] len, bit [2:0] size, bit [1:0] burst);
      if (len != 3 || size != 2 || burst != 2'b01 || a[3:0] != 0 || a[11:0] > 12'hFF0)
        `uvm_error("MEM", $sformatf("%s burst addr %h len %0d size %0d burst %0d: expected 16-byte aligned INCR 4 x 32 bit",
                                    ch, a, len, size, burst))
    endfunction
    function bit rnd(int unsigned pct); return $urandom_range(1, 100) <= pct; endfunction
    task run_phase(uvm_phase phase);
      v.cb.arready <= 0; v.cb.awready <= 0; v.cb.wready <= 0; v.cb.rvalid <= 0; v.cb.bvalid <= 0;
      fork
        begin : ar bit rdy = 0;
          forever begin
            @(v.cb);
            if (v.cb.arvalid && rdy) begin
              check_burst("read", v.cb.araddr, v.cb.arlen, v.cb.arsize, v.cb.arburst);
              arq.push_back('{v.cb.araddr, v.cb.arlen}); n_rbursts++;
            end
            rdy = rnd(ready_pct); v.cb.arready <= rdy;
          end
        end
        begin : r
          forever begin
            burst_t b;
            while (!arq.size()) @(v.cb);
            b = arq.pop_front();
            for (int i = 0; i <= b.len; i++) begin
              bit [31:0] a = b.addr + 4 * i; bit err = a[31:2] inside {rd_err};
              while (rnd(gap_pct)) @(v.cb);
              v.cb.rvalid <= 1; v.cb.rdata <= rd(a); v.cb.rresp <= err ? SLVERR : OKAY; v.cb.rlast <= (i == b.len);
              do @(v.cb); while (!v.cb.rready);
              v.cb.rvalid <= 0; n_rbeats++; n_rerr += err;
            end
          end
        end
        begin : aw bit rdy = 0;
          forever begin
            @(v.cb);
            if (v.cb.awvalid && rdy) begin
              check_burst("write", v.cb.awaddr, v.cb.awlen, v.cb.awsize, v.cb.awburst);
              awq.push_back('{v.cb.awaddr, v.cb.awlen}); n_wbursts++;
            end
            rdy = rnd(ready_pct); v.cb.awready <= rdy;
          end
        end
        begin : w bit rdy = 0;
          forever begin
            @(v.cb);
            if (v.cb.wvalid && rdy) begin
              if (v.cb.wstrb != 4'hF) `uvm_error("MEM", "partial WSTRB")
              wq.push_back(v.cb.wdata); wlq.push_back(v.cb.wlast); n_wbeats++;
            end
            rdy = rnd(ready_pct); v.cb.wready <= rdy;
          end
        end
        begin : b
          forever begin
            burst_t x; bit err;
            while (!(awq.size() && wq.size() >= awq[0].len + 1)) @(v.cb);
            x = awq.pop_front(); err = x.addr inside {wr_err};
            for (int i = 0; i <= x.len; i++) begin
              bit [31:0] d = wq.pop_front(); bit l = wlq.pop_front();
              if (l != (i == x.len)) `uvm_error("MEM", $sformatf("WLAST=%b on beat %0d of a %0d-beat burst", l, i, x.len + 1))
              if (!err) mem[(x.addr + 4 * i) >> 2] = d;
            end
            repeat ($urandom_range(0, bdly_max)) @(v.cb);
            v.cb.bvalid <= 1; v.cb.bresp <= err ? SLVERR : OKAY;
            do @(v.cb); while (!v.cb.bready);
            v.cb.bvalid <= 0; n_werr += err;
          end
        end
      join_none
    endtask
  endclass

  // ---------------------------------------------------------------- tests
  class dma_base_test extends uvm_test;
    `uvm_component_utils(dma_base_test)
    axil_cpu cpu; axi4_mem mem; virtual dma_ctl_if ctl;
    bit [255:0] key; bit keylen, encdec;
    int unsigned n_blocks, n_xfers, n_decerr, n_cpu_during;
    real best_cpb = 1e9;
    covergroup cg with function sample(int unsigned n, bit kl, bit ed, int unsigned rdy, bit err);
      option.per_instance = 1;
      cp_n:   coverpoint n { bins one = {1}; bins few = {[2:4]}; bins many = {[5:32]}; bins lots = {[33:$]}; }
      cp_mode: cross kl, ed;
      cp_rdy: coverpoint rdy { bins ideal = {100}; bins busy = {[40:99]}; bins slow = {[1:39]}; }
      cp_err: coverpoint err;
    endgroup
    function new(string name, uvm_component parent); super.new(name, parent); cg = new(); endfunction
    function void build_phase(uvm_phase phase);
      cpu = axil_cpu::type_id::create("cpu", this);
      mem = axi4_mem::type_id::create("mem", this);
      if (!uvm_config_db#(virtual dma_ctl_if)::get(this, "", "ctl", ctl)) `uvm_fatal("NOVIF", "no ctl")
    endfunction
    task wait_reset(); @(posedge ctl.aresetn); repeat (4) @(posedge ctl.clk); endtask
    task wr(bit [11:0] a, bit [31:0] d, bit [1:0] exp = OKAY, bit [3:0] strb = 4'hF);
      bit [1:0] r; cpu.write(a, d, r, strb);
      if (r !== exp) `uvm_error("CPU", $sformatf("write %h: BRESP %b, expected %b", a, r, exp))
    endtask
    task rd(bit [11:0] a, output bit [31:0] d, input bit [1:0] exp = OKAY);
      bit [1:0] r; cpu.read(a, d, r);
      if (r !== exp) `uvm_error("CPU", $sformatf("read %h: RRESP %b, expected %b", a, r, exp))
    endtask
    task expect_rd(bit [11:0] a, bit [31:0] exp, string what);
      bit [31:0] d; rd(a, d);
      if (d !== exp) `uvm_error("CHECK", $sformatf("%s = %h, expected %h", what, d, exp))
    endtask
    // key, CONFIG and init through the CPU port (the DMA only issues next)
    task aes_setup();
      bit [31:0] s;
      key = {$urandom, $urandom, $urandom, $urandom, $urandom, $urandom, $urandom, $urandom};
      keylen = $urandom_range(0, 1); encdec = $urandom_range(0, 1);
      for (int i = 0; i < 8; i++) wr(AES_KEY0 + 4 * i, key[255 - 32 * i -: 32]);
      wr(AES_CONFIG, {keylen, encdec});
      wr(AES_CTRL, 1);
      repeat (4) @(posedge ctl.clk);
      do rd(AES_STATUS, s); while (!s[0]);
    endtask
    function void fill(bit [31:0] src, int unsigned n);
      for (int i = 0; i < 4 * n; i++) mem.mem[(src >> 2) + i] = $urandom;
    endfunction
    function bit [127:0] blk(bit [31:0] a);
      return {mem.rd(a), mem.rd(a + 4), mem.rd(a + 8), mem.rd(a + 12)};
    endfunction
    function void check_blocks(bit [31:0] src, bit [31:0] dst, int unsigned n, int skip = -1);
      for (int b = 0; b < n; b++) begin
        bit [127:0] exp, got = blk(dst + 16 * b);
        if (b == skip) continue;
        dpi_aes(encdec, keylen, key, blk(src + 16 * b), exp);
        if (got !== exp) `uvm_error("SB", $sformatf("block %0d at %h: %h, expected %h", b, dst + 16 * b, got, exp))
        n_blocks++;
      end
    endfunction
    // program and run one transfer; returns cycles from CTRL.start to irq
    task run_dma(bit [31:0] src, bit [31:0] dst, int unsigned n, output int unsigned cyc, input bit exp_err = 0);
      bit [31:0] st; int unsigned t = 0;
      wr(DMA_SRC, src); wr(DMA_DST, dst); wr(DMA_NBLK, n);
      wr(DMA_CTRL, 3);                               // start, irq_en
      while (!ctl.irq) begin @(posedge ctl.clk); if (++t > 2000 + 400 * n) begin `uvm_error("DMA", "no irq") break; end end
      cyc = t;
      rd(DMA_STATUS, st);
      if (st[2:0] !== {exp_err, 2'b10}) `uvm_error("DMA", $sformatf("STATUS = %b, expected err=%b done=1 busy=0", st[2:0], exp_err))
      expect_rd(DMA_BLKCNT, n, "BLKCNT");
      wr(DMA_STATUS, 32'h6);                          // clear done and err
      @(posedge ctl.clk);
      if (ctl.irq) `uvm_error("DMA", "irq still high after clearing STATUS")
      n_xfers++;
      if (n >= 8 && mem.ready_pct == 100 && mem.gap_pct == 0 && 1.0 * cyc / n < best_cpb) best_cpb = 1.0 * cyc / n;
      cg.sample(n, keylen, encdec, mem.ready_pct, exp_err);
    endtask
    // CPU traffic during a transfer: reads of both slaves and of unmapped addresses
    task cpu_noise(ref bit stop);
      bit [31:0] d, prev = 0;
      wait (ctl.busy || stop);          // BLKCNT holds the last transfer's count until start
      while (!stop) begin
        case ($urandom_range(0, 5))
          0: expect_rd(AES_NAME0, 32'h61657320, "AES NAME0");
          1: expect_rd(DMA_ID, 32'hD3A0_0001, "DMA ID");
          2: begin rd(DMA_BLKCNT, d); if (d < prev) `uvm_error("DMA", $sformatf("BLKCNT went down: %0d after %0d", d, prev)); prev = d; end
          3: begin rd(12'h420 + 4 * $urandom_range(0, 759), d, DECERR); if (d !== 0) `uvm_error("XBAR", "DECERR read data not 0"); n_decerr++; end
          4: begin wr(12'h800 + 4 * $urandom_range(0, 511), $urandom, DECERR); n_decerr++; end
          5: rd(DMA_STATUS, d);
        endcase
        n_cpu_during++;
        repeat ($urandom_range(0, 10)) @(posedge ctl.clk);
      end
    endtask
    function void report_phase(uvm_phase phase);
      uvm_report_server rs = uvm_report_server::get_server();
      `uvm_info("DMA", $sformatf("blocks in %0d transfers: %0d checked against the C model; %0d CPU accesses during transfers (%0d DECERR); memory: %0d/%0d read/write bursts, %0d/%0d error responses%s; coverage %.1f%%",
                n_xfers, n_blocks, n_cpu_during, n_decerr, mem.n_rbursts, mem.n_wbursts, mem.n_rerr, mem.n_werr,
                best_cpb < 1e9 ? $sformatf("; best %.1f cycles/block (ideal memory)", best_cpb) : "", cg.get_inst_coverage()), UVM_NONE)
      if (rs.get_severity_count(UVM_ERROR) + rs.get_severity_count(UVM_FATAL) == 0 && n_blocks > 0)
        `uvm_info("RESULT", "*** UVM TEST PASSED ***", UVM_NONE)
      else `uvm_info("RESULT", "*** UVM TEST FAILED ***", UVM_NONE)
    endfunction
  endclass

  // Transfers of 1 to 24 blocks with new keys and modes, ideal and slow memory,
  // plus register corner cases: NBLK = 0, start and SRC writes while busy,
  // partial WSTRB, unmapped addresses (DECERR), IDs.
  class dma_basic_test extends dma_base_test;
    `uvm_component_utils(dma_basic_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      int unsigned cyc; bit [31:0] d, src, dst; bit stop;
      phase.raise_objection(this); wait_reset();
      expect_rd(DMA_ID, 32'hD3A0_0001, "DMA ID");
      expect_rd(AES_NAME0, 32'h61657320, "AES NAME0");
      rd(12'hFFC, d, DECERR); wr(12'h420, 1, DECERR);
      wr(DMA_NBLK, 5, SLVERR, 4'h3); expect_rd(DMA_NBLK, 0, "NBLK after a partial-strobe write");
      // NBLK = 0: done at once
      wr(DMA_NBLK, 0); wr(DMA_CTRL, 3);
      repeat (2) @(posedge ctl.clk);
      if (!ctl.irq) `uvm_error("DMA", "NBLK = 0: no irq")
      expect_rd(DMA_STATUS, 2, "STATUS after NBLK = 0"); wr(DMA_STATUS, 2);
      for (int x = 0; x < 8; x++) begin
        int unsigned n = x == 0 ? 1 : x == 1 ? 16 : $urandom_range(2, 24);
        mem.ready_pct = x < 3 ? 100 : $urandom_range(30, 100); mem.gap_pct = x < 3 ? 0 : $urandom_range(0, 40);
        mem.bdly_max = x < 3 ? 0 : 6;
        if (x % 3 == 0) aes_setup();
        src = 32'h1000_0000 + 16 * $urandom_range(0, 4000);
        dst = 32'h2000_0000 + 16 * $urandom_range(0, 4000);
        fill(src, n);
        if (x == 4) begin
          // start and SRC writes while busy are ignored
          fork
            run_dma(src, dst, n, cyc);
            begin
              @(posedge ctl.clk iff ctl.busy);
              wr(DMA_SRC, 32'h3000_0000); wr(DMA_CTRL, 3);
              expect_rd(DMA_SRC, src, "SRC written while busy");
            end
          join
        end else run_dma(src, dst, n, cyc);
        check_blocks(src, dst, n);
      end
      phase.drop_objection(this);
    endtask
  endclass

  // Slow, bursty memory, long transfers, CPU traffic on both slaves and on unmapped
  // addresses during every transfer.
  class dma_stress_test extends dma_base_test;
    `uvm_component_utils(dma_stress_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      int unsigned cyc; bit [31:0] src, dst; bit stop;
      phase.raise_objection(this); wait_reset();
      for (int x = 0; x < 4; x++) begin
        int unsigned n = $urandom_range(24, 48);
        mem.ready_pct = $urandom_range(20, 60); mem.gap_pct = $urandom_range(20, 60); mem.bdly_max = 12;
        aes_setup();
        src = 32'h4000_0000 + 16 * $urandom_range(0, 1000);
        dst = 32'h5000_0000 + 16 * $urandom_range(0, 1000);
        fill(src, n);
        stop = 0;
        fork
          begin run_dma(src, dst, n, cyc); stop = 1; end
          cpu_noise(stop);
        join
        check_blocks(src, dst, n);
      end
      phase.drop_objection(this);
    endtask
  endclass

  // Memory errors: SLVERR on one read word and on one write burst. The transfer
  // still completes (BLKCNT = NBLK), STATUS.err and ERRINFO report both, irq fires;
  // every block except the failed write is correct; the next start clears ERRINFO.
  class dma_err_test extends dma_base_test;
    `uvm_component_utils(dma_err_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      int unsigned cyc, n = 8, rb, wb; bit [31:0] src = 32'h6000_0ff0, dst = 32'h7000_0000;
      phase.raise_objection(this); wait_reset();
      mem.ready_pct = 70; mem.gap_pct = 20; mem.bdly_max = 4;
      aes_setup(); fill(src, n);
      rb = $urandom_range(0, n - 1); wb = $urandom_range(0, n - 1);
      mem.rd_err.push_back((src + 16 * rb + 4 * $urandom_range(0, 3)) >> 2);
      mem.wr_err.push_back(dst + 16 * wb);
      run_dma(src, dst, n, cyc, 1);
      expect_rd(DMA_ERRINFO, 3'b011, "ERRINFO");
      check_blocks(src, dst, n, wb);
      mem.rd_err.delete(); mem.wr_err.delete();
      dst = 32'h7100_0000;
      run_dma(src, dst, n, cyc, 0);
      expect_rd(DMA_ERRINFO, 0, "ERRINFO after a clean transfer");
      check_blocks(src, dst, n);
      phase.drop_objection(this);
    endtask
  endclass
endpackage
