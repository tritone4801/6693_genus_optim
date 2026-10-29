`timescale 1ns/1ps
// Full wrapper differential regression. No internal-register equivalence assumed.
// The runner binds separately renamed immutable-golden and candidate source sets.
module tb_sha256_differential;
  reg clk = 0;
  always #5 clk = ~clk;
  reg reset_n = 1;
  reg cs = 0, we = 0;
  reg [7:0] address = 0;
  reg [31:0] write_data = 0;
  wire [31:0] golden_read, candidate_read;
  wire golden_error, candidate_error;
  integer cycles = 0, known_answers = 0, reads = 0, writes = 0;
  reg checking = 0;
  reg [31:0] rng = 32'h125b7a91;
  reg [255:0] last_snapshot = 0;
  reg [31:0] rd;
  integer i, j;

  golden_sha256 golden_dut(.clk(clk), .reset_n(reset_n), .cs(cs), .we(we),
    .address(address), .write_data(write_data), .read_data(golden_read), .error(golden_error));
  candidate_sha256 candidate_dut(.clk(clk), .reset_n(reset_n), .cs(cs), .we(we),
    .address(address), .write_data(write_data), .read_data(candidate_read), .error(candidate_error));

  task compare_outputs;
    begin
      if (checking && ((golden_read !== candidate_read) ||
                       (golden_error !== candidate_error))) begin
        $display("DIFF_FAIL cycle=%0d reset=%b cs=%b we=%b address=%h golden=%h candidate=%h ge=%b ce=%b",
          cycles, reset_n, cs, we, address, golden_read, candidate_read, golden_error, candidate_error);
        $fatal(1, "Externally visible mismatch");
      end
    end
  endtask

  always @(posedge clk) begin
    cycles = cycles + 1;
    #1; compare_outputs;
  end

  task idle;
    begin
      @(negedge clk); cs = 0; we = 0; address = 0; write_data = 0;
      #1; compare_outputs;
    end
  endtask

  task reset_dut;
    begin
      @(negedge clk); cs = 0; we = 0; address = 0; write_data = 0;
      #2; reset_n = 0; checking = 1;
      #1; compare_outputs;
      repeat (2) @(negedge clk);
      #2; reset_n = 1;
      last_snapshot = 0;
      repeat (2) idle;
    end
  endtask

  task bus_write;
    input [7:0] addr;
    input [31:0] data;
    begin
      @(negedge clk); cs = 1; we = 1; address = addr; write_data = data;
      writes = writes + 1;
      #1; compare_outputs;
      idle;
    end
  endtask

  task bus_read;
    input [7:0] addr;
    output [31:0] data;
    begin
      @(negedge clk); cs = 1; we = 0; address = addr; write_data = 0;
      reads = reads + 1;
      #1; compare_outputs; data = golden_read;
      idle;
    end
  endtask

  task load_block;
    input [511:0] block;
    integer k;
    begin
      for (k = 0; k < 16; k = k + 1)
        bus_write(8'h10 + k, block[511 - k * 32 -: 32]);
    end
  endtask

  task start_block;
    input mode;
    input first;
    begin
      bus_write(8'h08, (mode ? 32'd4 : 32'd0) | (first ? 32'd1 : 32'd2));
      repeat (2) idle;
    end
  endtask

  task finish_block;
    integer guard;
    reg [31:0] status;
    reg [31:0] digest_word;
    integer k;
    begin
      guard = 0;
      status = 0;
      while ((status[1:0] != 2'b11) && (guard < 130)) begin
        bus_read(8'h09, status);
        guard = guard + 1;
      end
      if (guard >= 130) $fatal(1, "Golden did not finish within bounded latency");
      for (k = 0; k < 8; k = k + 1) begin
        bus_read(8'h20 + k, digest_word);
        last_snapshot[255-k*32 -: 32] = digest_word;
      end
    end
  endtask

  task check_snapshot;
    integer k;
    reg [31:0] data;
    begin
      for (k = 0; k < 8; k = k + 1) begin
        bus_read(8'h20 + k, data);
        if (data !== last_snapshot[255-k*32 -: 32])
          $fatal(1, "Previous completed digest snapshot changed while busy");
      end
    end
  endtask

  task check_digest;
    input mode;
    input [255:0] expected;
    begin
      if (mode && (last_snapshot !== expected)) begin
        $display("KAT256 expected=%h actual=%h", expected, last_snapshot);
        $fatal(1, "SHA256 known answer failed");
      end
      if (!mode && (last_snapshot[255:32] !== expected[255:32])) begin
        $display("KAT224 expected=%h actual=%h", expected[255:32], last_snapshot[255:32]);
        $fatal(1, "SHA224 known answer failed");
      end
      known_answers = known_answers + 1;
    end
  endtask

  task next_random;
    begin
      rng = rng ^ (rng << 13);
      rng = rng ^ (rng >> 17);
      rng = rng ^ (rng << 5);
    end
  endtask

  initial begin
    reset_dut;
    // Includes initial invalid address/status reads and all readable block words.
    for (i = 0; i < 256; i = i + 1) bus_read(i, rd);

    // Python hashlib produces the independent expected digests and padded blocks.
    `include "kat_calls.vh"

    // Async resets at different offsets in active compression, followed by restart.
    for (j = 0; j < 6; j = j + 1) begin
      load_block(512'h61626380000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000018);
      start_block(1, 1);
      repeat (j * 9 + 1) idle;
      reset_dut;
      for (i = 0; i < 8; i = i + 1) begin
        bus_read(8'h20 + i, rd);
        if (rd !== 0) $fatal(1, "Digest was not reset to zero");
      end
    end

    // Exercise simultaneous init+next, mode writes and block writes while busy.
    load_block(512'h61626380000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000018);
    bus_write(8'h08, 32'h7);
    for (i = 0; i < 24; i = i + 1) begin
      next_random;
      bus_write(8'h10 + (i % 16), rng);
      if ((i % 3) == 0) bus_write(8'h08, i & 7);
      bus_read(8'h20 + (i % 8), rd);
    end
    repeat (80) idle;

    // Fixed-seed binary bus stress: controls, invalid addresses, read/write gating.
    // This checks observable timing and behavior; no assumed software legality.
    for (i = 0; i < 2500; i = i + 1) begin
      next_random;
      @(negedge clk);
      cs = rng[0] | rng[1]; we = rng[2];
      case (rng[5:3])
        0: address = 8'h08;
        1: address = 8'h09;
        2,3: address = 8'h10 | rng[9:6];
        4,5: address = 8'h20 | rng[8:6];
        default: address = rng[15:8];
      endcase
      write_data = rng;
      if ((i == 417) || (i == 1109) || (i == 1733)) begin
        #2; reset_n = 0;
      end
      if ((i == 419) || (i == 1111) || (i == 1735)) begin
        #2; reset_n = 1;
      end
      #1; compare_outputs;
    end
    idle;
    repeat (100) idle;
    reset_dut;
    // A final known answer verifies recovery from randomized partial operations.
    load_block(512'h61626380000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000018);
    start_block(1, 1); finish_block;
    check_digest(1, 256'hba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad);
    $display("REGRESSION_PASS cycles=%0d known_answers=%0d reads=%0d writes=%0d", cycles, known_answers, reads, writes);
    $finish;
  end

  initial begin
    #5000000;
    $fatal(1, "Global simulation watchdog");
  end

  integer rel_i;
  integer rel_j;
  integer rel_t;
  integer rotation_checks = 0;
  integer aligned_checks = 0;
  integer boundary16_checks = 0;
  always @(posedge clk) begin
    #1;
    if (checking) begin
      if (golden_dut.core.w_init && golden_dut.core.w_next)
        $fatal(1, "Core protocol mutual exclusion failed");
      if (golden_dut.core.w_mem_inst.w_ctr_reg !== candidate_dut.core.w_mem_inst.w_ctr_reg)
        $fatal(1, "Counter correspondence failed");
      if (golden_dut.core.w_mem_inst.w_ctr_reg !== golden_dut.core.t_ctr_reg)
        $fatal(1, "Original redundant counters do not match");
      rel_t = golden_dut.core.w_mem_inst.w_ctr_reg;
      for (rel_i=0; rel_i<16; rel_i=rel_i+1) begin
        rel_j = (rel_t < 16) ? (rel_i+rel_t)%16 : rel_i;
        if (candidate_dut.core.w_mem_inst.w_mem[rel_i] !== golden_dut.core.w_mem_inst.w_mem[rel_j])
          $fatal(1, "STATE_REL_FAIL cycle=%0d t=%0d Q_index=%0d O_index=%0d", cycles, rel_t, rel_i, rel_j);
      end
      if (rel_t < 16) rotation_checks = rotation_checks + 1;
      else aligned_checks = aligned_checks + 1;
      if (rel_t == 16) boundary16_checks = boundary16_checks + 1;
      if (golden_dut.core.w_data !== candidate_dut.core.w_data)
        $fatal(1, "W output correspondence failed");
    end
  end
  final begin
    $display("RELATION_CHECKS rotation=%0d aligned=%0d boundary16=%0d", rotation_checks, aligned_checks, boundary16_checks);
  end


endmodule
