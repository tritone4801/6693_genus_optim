# Genus 21.16 synthesis of a multi-clock top (aes_axi4l_jtag) at the slow corner
# (SS, all VT flavours, as the course flow), outside the course flow because that
# flow's SDC template has a single clock.
# Env: CODE (pnr_opt dir) DESIGN (core RTL under rtl/) TOP EXT_FILES (rtl_ext files)
#      SDC OUT PDK_DIGITAL
set code $::env(CODE)
set top  $::env(TOP)
set out  $::env(OUT)
file mkdir $out
set_db library [glob $::env(PDK_DIGITAL)/LIB/NLDM/*VT_SS*]
set_db information_level 7

set files {}
set fl [open $code/rtl/$::env(DESIGN)/filelist.txt]
foreach f [split [string trim [read $fl]] "\n"] { lappend files $code/rtl/$::env(DESIGN)/$f }
close $fl
foreach f $::env(EXT_FILES) { lappend files $code/rtl_ext/$f }
read_hdl -sv $files
elaborate $top
check_design -unresolved > $out/check_design.rpt

set_time_unit -picoseconds 1.0
set_load_unit -femtofarads 1.0
read_sdc $::env(SDC)

# Synchronizer and reset-synchronizer flops stay plain flop pairs (no merging,
# retiming or logic between the two stages).
set syncs [get_cells -hierarchical -filter {is_sequential == true} *sync_reg*]
puts "MCLK_SYN synchronizer flops: [sizeof_collection $syncs]"
foreach c [get_db $syncs .name] { puts "MCLK_SYN   $c" }
set_dont_touch $syncs

check_timing_intent -verbose > $out/check_timing_intent.rpt

set_db syn_generic_effort medium
set_db syn_map_effort high
set_db syn_opt_effort high
syn_generic
syn_map
syn_opt

report_qor > $out/qor.rpt
report_area > $out/area.rpt
report_gates > $out/gates.rpt
report_clocks > $out/clocks.rpt
report_timing -max_paths 10 > $out/timing_worst.rpt
foreach {f t} [expr {[sizeof_collection [get_clocks *]] > 1 ? {aclk aclk tck tck tck aclk aclk tck} : {aclk aclk}}] {
  report_timing -from [get_clocks $f] -to [get_clocks $t] -max_paths 5 > $out/timing_${f}_to_${t}.rpt
}
report_timing -lint -verbose > $out/timing_lint.rpt

write_hdl > $out/$top.syn.v
write_sdc > $out/$top.syn.sdc
write_sdf -edges check_edge -setuphold split > $out/$top.syn.sdf
write_do_lec -golden_design rtl -revised_design $out/$top.syn.v -logfile $out/lec.log > $out/rtl2syn.do
puts "MCLK_SYN done"
exit
