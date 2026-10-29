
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

