# JasperGold FPV for the JTAG debug port + cross-trigger top (aes_axi4l_jtag).
# Two asynchronous clocks (aclk, tck), run at three ratios: equal, TCK 3x slower,
# TCK 3x faster (factors are even: TDO changes on the falling edge of TCK, so
# both TCK edges must fall on edges of the formal clock). The AES core (aes.v) is a black box; the AXI master and the
# external APB master are constrained by the bound assumptions (AXI_FORMAL,
# JTAG_FORMAL); tms, tdi, cti_trig_in and TREADY are free. The debug monitor's
# APB rules are assertions here: its APB port is driven by the arbiter.
# Usage (from a run directory):
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> jg -batch -tcl jtag_formal.tcl
set ext $::env(RTL_EXT)
set dv  $::env(DV_DIR)
set ratios [expr {[info exists ::env(RATIOS)] ? $::env(RATIOS) : "equal 2 2 tck_slow 2 6 tck_fast 6 2"}]
foreach {tag fa ft} $ratios {
  clear -all
  analyze -sv12 $ext/aes_axi4l.v $ext/aes_dbg_mon.v $ext/aes_jtag_dap.v $ext/aes_apb_arb.v \
                $ext/aes_cti.v $ext/aes_axi4l_jtag.v
  analyze -sv12 +define+AXI_FORMAL $dv/tb/aes_axi4l_sva.sv
  analyze -sv12 $dv/tb/aes_dbg_mon_sva.sv
  analyze -sv12 +define+JTAG_FORMAL $dv/tb/aes_jtag_sva.sv
  analyze -sv12 $dv/formal/jtag_bind.sv
  elaborate -top aes_axi4l_jtag -bbox_m aes
  clock aclk -factor $fa -phase 1
  clock tck  -factor $ft -phase 1
  reset -expression {!aresetn} {!trst_n}
  # SKIP_LIVENESS=1 (mutation runs): leave out the s_eventually checks, the slowest
  if {[info exists ::env(SKIP_LIVENESS)] && $::env(SKIP_LIVENESS)} {
    foreach p [get_property_list -include {name {*a_busy_clears *a_m0_served *a_m1_served}}] { assert -disable $p }
  }
  set_prove_time_limit [expr {[info exists ::env(PROVE_LIMIT)] ? $::env(PROVE_LIMIT) : "40m"}]
  set t0 [::tcl::clock::seconds]
  prove -all
  set dt [expr {[::tcl::clock::seconds] - $t0}]
  foreach p [get_property_list -include {type {assert cover}}] {
    puts "JTAG_RESULT $tag $p [get_property_info -list status $p]"
  }
  puts "JTAG_TIME $tag ${dt}s"
  report -summary -force -results -file summary_jtag_$tag.txt
}
exit -force
