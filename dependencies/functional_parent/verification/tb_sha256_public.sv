`timescale 1ns/1ps
// Public ports only. No force, hierarchy probe or alternate algorithm in DUT.
module tb_sha256_public;
  reg clk=0;
  reg reset_n=1;
  reg cs=0, we=0;
  reg [7:0] address=0;
  reg [31:0] write_data=0;
  wire [31:0] read_data;
  wire error;
  sha256 dut(.clk(clk),.reset_n(reset_n),.cs(cs),.we(we),.address(address),
             .write_data(write_data),.read_data(read_data),.error(error));
  always #5 clk=~clk;

  integer cycles=0, case_start=0, current_case=-1;
  integer total_cases=0, completed_cases=0, completed_blocks=0, protocol_count=0;
  integer fd, scan, file_index, mode, reset_kind, block_count;
  integer i,j,k,wait_cycles,end_count;
  reg [511:0] blocks[0:16];
  integer gaps[0:16];
  reg [255:0] expected_digest, observed_digest;
  reg [31:0] value;
  string vector_path,end_tag,extra;

  task automatic fail(input string code, input string detail);
    begin
      $display("SHA_FUNC_FAIL code=%s case=%0d %s",code,current_case,detail);
      $fatal(1,"public-port SHA functional suite failed");
    end
  endtask
  task automatic protocol(input string name);
    begin protocol_count=protocol_count+1; $display("SHA_FUNC_PROTOCOL name=%s",name); end
  endtask
  always @(posedge clk) begin
    #1;
    cycles=cycles+1;
    if (error !== 1'b0) fail("error_output","expected_constant_zero");
    if (current_case>=0 && cycles-case_start>10000) fail("message_watchdog","limit=10000");
    if (total_cases>0 && cycles>(total_cases+1)*10000) fail("suite_watchdog","cycle_bound");
  end

  task automatic bus_write(input [7:0] a,input [31:0] data);
    begin
      @(negedge clk); cs=1;we=1;address=a;write_data=data;
      @(posedge clk);#1;
      if (read_data !== 32'b0) fail("write_read_data","source_default_must_be_zero");
      @(negedge clk);cs=0;we=0;address=0;write_data=0;
    end
  endtask
  task automatic bus_read(input [7:0] a,output [31:0] data);
    begin
      @(negedge clk);cs=1;we=0;address=a;write_data=0;
      @(posedge clk);#1;data=read_data;
      if ((^data) === 1'bx) fail("unknown_read","four_state_unknown");
      @(negedge clk);cs=0;address=0;
    end
  endtask
  task automatic expect_read(input [7:0] a,input [31:0] expected);
    reg [31:0] actual;
    begin
      bus_read(a,actual);
      if (actual !== expected) fail("register",$sformatf("address=%02x expected=%08x observed=%08x",a,expected,actual));
    end
  endtask
  task automatic idle(input integer count);
    integer n;
    begin
      for(n=0;n<count;n=n+1) begin @(negedge clk);cs=0;we=0;address=0;write_data=0; end
    end
  endtask
  task automatic check_reset_registers;
    integer n;
    reg [31:0] status;
    begin
      expect_read(8'h08,32'h4); // mode resets SHA256; commands are pulses.
      for(n=0;n<16;n=n+1)expect_read(8'h10+n,32'b0);
      for(n=0;n<8;n=n+1)expect_read(8'h20+n,32'b0);
      bus_read(8'h09,status);
      if (status !== 32'h1) fail("reset_status",$sformatf("observed=%08x",status));
    end
  endtask
  task automatic external_reset(input string kind);
    begin
      @(negedge clk);cs=1;we=0;address=8'h20;write_data=0;reset_n=0;
      #1; // Check observable reset before another sampling edge.
      if (read_data !== 32'b0) fail("asynchronous_reset","digest_did_not_clear_off_edge");
      cs=0;address=0;
      repeat(5) @(posedge clk);
      @(negedge clk);reset_n=1;
      repeat(2) @(posedge clk);#1;
      check_reset_registers();
      $display("SHA_FUNC_RESET kind=%s",kind);
    end
  endtask
  task automatic load_block(input [511:0] block_value);
    integer n;
    reg [31:0] word_value;
    begin
      for(n=0;n<16;n=n+1)bus_write(8'h10+n,block_value[511-n*32 -:32]);
      for(n=0;n<16;n=n+1)begin
        bus_read(8'h10+n,word_value);
        if(word_value !== block_value[511-n*32 -:32])fail("block_readback",$sformatf("word=%0d",n));
      end
    end
  endtask
  task automatic accepted;
    integer start;
    reg [31:0] status;
    begin
      start=cycles;status=32'h1;
      while(status[0]!==1'b0) begin
        if(cycles-start>=16)fail("accept_watchdog","limit=16");
        bus_read(8'h09,status);
      end
      if(status[1]!==1'b0)fail("accept_valid","stale_digest_valid_not_cleared");
      if(status[31:2]!==30'b0)fail("status_reserved","nonzero_reserved_bits");
    end
  endtask
  task automatic command_block(input integer block_index);
    integer start;
    reg [31:0] status;
    begin
      bus_write(8'h08,(mode==256?32'h4:32'h0)+(block_index==0?32'h1:32'h2));
      start=cycles;
      accepted();
      status=0;
      while(status[1:0]!==2'b11)begin
        if(cycles-start>=256)fail("completion_watchdog","limit=256");
        bus_read(8'h09,status);
        if(status[31:2]!==30'b0)fail("status_reserved","nonzero_reserved_bits");
      end
      completed_blocks=completed_blocks+1;
      $display("SHA_FUNC_BLOCK case=%0d index=%0d accepted=1 wait_cycles=%0d",current_case,block_index,cycles-start);
    end
  endtask
  task automatic basic_protocol;
    integer n;
    reg [31:0] data;
    begin
      expect_read(8'h00,32'h73686132);expect_read(8'h01,32'h2d323536);expect_read(8'h02,32'h312e3830);
      protocol("identity");check_reset_registers();protocol("reset_registers");
      @(negedge clk);cs=0;we=1;address=8'h10;write_data=32'hffffffff;
      @(posedge clk);#1;if(read_data!==32'b0)fail("inactive_cs","read_data_not_zero");
      @(negedge clk);address=8'h08;write_data=32'h7;
      @(posedge clk);#1;if(read_data!==32'b0)fail("inactive_cs","control_read_not_zero");
      @(negedge clk);cs=0;we=0;address=8'h00;write_data=0;
      #1;if(read_data!==32'b0)fail("inactive_cs","name_read_not_zero");
      expect_read(8'h10,32'b0);expect_read(8'h08,32'h4);protocol("inactive_cs");
      expect_read(8'h03,0);expect_read(8'h0a,0);expect_read(8'h2f,0);expect_read(8'hff,0);
      bus_write(8'h03,32'hffffffff);bus_write(8'hff,32'hffffffff);
      expect_read(8'h00,32'h73686132);expect_read(8'h08,32'h4);protocol("unsupported");
      for(n=0;n<16;n=n+1)bus_write(8'h10+n,32'h5a5a0000+n);
      for(n=0;n<16;n=n+1)expect_read(8'h10+n,32'h5a5a0000+n);
      protocol("block_access");external_reset("clean");
    end
  endtask

  initial begin
    if(!$value$plusargs("vectors=%s",vector_path))fail("vectors","missing_plusarg");
    fd=$fopen(vector_path,"r");if(fd==0)fail("vectors","cannot_open");
    scan=$fscanf(fd,"%d\n",total_cases);if(scan!=1 || total_cases<=0 || total_cases>1000)fail("vectors","bad_count");
    $display("SHA_FUNC_BEGIN cases=%0d",total_cases);
    // An actual high-to-low transition also initializes a two-state simulator.
    #1;reset_n=0;
    repeat(5) @(posedge clk);
    @(negedge clk);reset_n=1;
    repeat(2) @(posedge clk);#1;
    $display("SHA_FUNC_RESET kind=boot");basic_protocol();
    for(i=0;i<total_cases;i=i+1)begin
      scan=$fscanf(fd,"%d %d %d %d %h\n",file_index,mode,reset_kind,block_count,expected_digest);
      if(scan!=5 || file_index!=i || (mode!=224 && mode!=256) || block_count<1 || block_count>17)fail("vectors","bad_case_header");
      for(j=0;j<block_count;j=j+1)begin
        scan=$fscanf(fd,"%h %d\n",blocks[j],gaps[j]);
        if(scan!=2 || gaps[j]<0 || gaps[j]>5)fail("vectors","bad_block_or_schedule");
      end
      current_case=i;case_start=cycles;
      $display("SHA_FUNC_CASE_BEGIN index=%0d mode=%0d blocks=%0d",i,mode,block_count);
      if(reset_kind==1)begin idle(20);external_reset("idle");protocol("reset_idle");end
      else if(reset_kind==2)begin
        load_block(blocks[0]);bus_write(8'h08,(mode==256?32'h5:32'h1));accepted();
        $display("SHA_FUNC_RESET_ABORT case=%0d accepted=1",i);
        idle(7);external_reset("mid");protocol("reset_mid");
      end
      else if(reset_kind==3)begin external_reset("after");protocol("reset_after");end
      else if(reset_kind!=0)fail("vectors","unknown_reset_kind");
      for(j=0;j<block_count;j=j+1)begin
        idle(gaps[j]);load_block(blocks[j]);command_block(j);
      end
      observed_digest=0;
      for(k=0;k<8;k=k+1)begin
        bus_read(8'h20+k,value);observed_digest[255-k*32 -:32]=value;
        if((mode==256 || k<7) && value!==expected_digest[255-k*32 -:32])
          fail("digest",$sformatf("word=%0d expected=%08x observed=%08x",k,expected_digest[255-k*32 -:32],value));
      end
      $display("SHA_FUNC_CASE index=%0d mode=%0d blocks=%0d digest=%064x cycles=%0d",i,mode,block_count,observed_digest,cycles-case_start);
      completed_cases=completed_cases+1;current_case=-1;
    end
    scan=$fscanf(fd,"%s %d",end_tag,end_count);
    if(scan!=2 || end_tag!="END" || end_count!=total_cases)fail("vectors","missing_end_marker");
    scan=$fscanf(fd,"%s",extra);if(scan==1)fail("vectors","trailing_tokens");
    $fclose(fd);
    protocol("command_sequence");protocol("idle_gaps");protocol("consecutive");protocol("alternating_modes");
    $display("SHA_FUNC_DONE cases=%0d blocks=%0d protocol=%0d mismatches=0 cycles=%0d",completed_cases,completed_blocks,protocol_count,cycles);
    $finish;
  end
endmodule
