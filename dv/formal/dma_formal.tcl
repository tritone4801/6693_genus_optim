# JasperGold FPV for the DMA subsystem blocks, each in a harness with free
# neighbours constrained by protocol assumptions (dv/formal/dma_fv.sv):
#   xbar : aes_axil_xbar, two AXI4-Lite masters and two slaves (liveness included:
#          every accepted transaction is answered, under fair masters/slaves)
#   dma  : aes_dma, free CSR master, AES-register slave and AXI4 memory slave;
#          the data-order checks use a symbolic, constant beat index k. The block
#          counters are 4 bits wide here (NBLK_W = 4, up to 15 blocks; 16 in the
#          design): the logic is the same at every width.
# Usage (from a run directory):
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> [TASKS="xbar dma"] jg -batch -tcl dma_formal.tcl
set ext $::env(RTL_EXT)
set dv  $::env(DV_DIR)
set tasks [expr {[info exists ::env(TASKS)] ? $::env(TASKS) : "xbar dma"}]
foreach t $tasks {
  clear -all
  analyze -sv12 $ext/aes_axil_xbar.v $ext/aes_dma.v
  analyze -sv12 +define+DMA_FORMAL $dv/tb/aes_dma_sva.sv $dv/formal/dma_fv.sv
  elaborate -top ${t}_fv
  clock clk
  reset -expression {!rst_n}
  if {$t eq "dma"} { stopat dut.u_dma_sva.k }
  set_prove_time_limit [expr {[info exists ::env(PROVE_LIMIT)] ? $::env(PROVE_LIMIT) : "60m"}]
  set t0 [::tcl::clock::seconds]
  prove -all
  set dt [expr {[::tcl::clock::seconds] - $t0}]
  foreach p [get_property_list -include {type {assert cover}}] {
    set st [get_property_info -list status $p]
    if {$st eq "undetermined" && ![catch {get_property_info -list min_length $p} b]} { append st " (no cex up to $b cycles)" }
    puts "DMA_RESULT $t $p $st"
  }
  puts "DMA_TIME $t ${dt}s"
  report -summary -force -results -file summary_dma_$t.txt
}
exit -force
