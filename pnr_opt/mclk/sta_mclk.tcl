# Standalone Tempus STA of the synthesized multi-clock netlist (ideal clocks, no
# parasitics: a constraint check, not signoff), slow corner. Run once per SDC to
# compare what each set of constraints leaves untimed.
# Env: NETLIST TOP SDC OUT PDK_DIGITAL
# Library units are ps / fF (ASAP7), and the SDC is in those units.
set out $::env(OUT)
file mkdir $out
if {[catch {
read_libs [glob $::env(PDK_DIGITAL)/LIB/NLDM/*VT_SS*]
read_netlist $::env(NETLIST) -top $::env(TOP)
init_design
read_sdc $::env(SDC)
# Pre-layout: the reset synchronizer outputs drive ~3,000 reset pins through one
# gate (Genus leaves high-fanout reset nets to P&R, which builds a buffer tree,
# as for the clock). Treated as ideal here, like the clocks; recovery/removal on
# them is a post-route check.
set rsts [get_nets -of_objects [get_pins -hierarchical {*/SETN */RESETN}]]
puts "MCLK_STA ideal reset nets: [sizeof_collection $rsts]"
set_ideal_network -no_propagate $rsts
set_db timing_report_unconstrained_paths true
report_clocks > $out/clocks.rpt

check_timing -verbose > $out/check_timing.rpt
report_analysis_coverage > $out/coverage.rpt
report_analysis_coverage -verbose untested -check_type setup > $out/coverage_untested_setup.rpt
foreach {check flag} {setup -late hold -early} {
  report_timing $flag -max_paths 10 > $out/${check}_worst.rpt
  report_timing -check_type $check -max_paths 3 > $out/${check}_only_worst.rpt
  report_timing -check_type $check -max_slack 0 -max_paths 10000 -path_type summary > $out/${check}_only_violators.rpt
  report_timing $flag -max_slack 0 -max_paths 10000 -path_type summary > $out/${check}_violators.rpt
}
foreach {f t} [expr {[sizeof_collection [get_clocks *]] > 1 ? {aclk aclk tck tck tck aclk aclk tck} : {aclk aclk}}] {
  report_timing -late -from [get_clocks $f] -to [get_clocks $t] -max_paths 50 -path_type summary > $out/setup_${f}_to_${t}.rpt
  report_timing -late -from [get_clocks $f] -to [get_clocks $t] -max_paths 1 -path_type full_clock > $out/setup_${f}_to_${t}_worst.rpt
}
if {[sizeof_collection [get_clocks *]] > 1} {
  # every path from the JTAG request / response registers, whatever the constraints say
  report_timing -late -unconstrained -from [get_cells -hierarchical {*req_addr_reg* *req_wdata_reg* *req_wnr_reg*}] \
    -max_paths 100 -path_type summary > $out/cdc_req_paths.rpt
  report_timing -late -unconstrained -from [get_cells -hierarchical {*rsp_rdata_reg* *rsp_err_reg*}] \
    -max_paths 100 -path_type summary > $out/cdc_rsp_paths.rpt
}
report_analysis_summary > $out/analysis_summary.rpt
} err]} { puts "MCLK_STA error: $err"; exit 1 }
puts "MCLK_STA done"
exit
