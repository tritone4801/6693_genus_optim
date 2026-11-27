# Post-route timing ECO against signoff timing.  Run in <rundir>/pnr/work on a kept export run.
# The course route step optimizes with default-effort extraction; signoff_qrc (QRC signoff
# extraction + SI) then finds a few ps of setup/hold failures.  This step:
#   1. switches extraction and delay calculation to the signoff_qrc settings (and reports the
#      starting point, which should match signoff_qrc),
#   2. removes fillers, runs post-route setup then hold optimization with small margins,
#      ECO-routes, re-inserts fillers as the course flow does, and checks DRC.
# Env: AES_SETUP_MARGIN, AES_HOLD_MARGIN (ns, default 0.005); AES_HOLD_SETUP_TRADE (0/1); AES_ECO_IN / AES_ECO_OUT (databases
# in ../output/dbs, default route.db -> route_eco.db; a second pass reads the first pass's output).
source ../../input/project_setup.tcl
source ../../code/tcl/adam_flow_procs.tcl
set_asap7_units
set eco_in  [expr {[info exists env(AES_ECO_IN)]  ? $env(AES_ECO_IN)  : "route.db"}]
set eco_out [expr {[info exists env(AES_ECO_OUT)] ? $env(AES_ECO_OUT) : "route_eco.db"}]
read_db ../output/dbs/$eco_in
check_connectivity -out_file ../report/eco.connectivity_pre.rpt
set_multi_cpu_usage -local_cpu 8
set smargin [expr {[info exists env(AES_SETUP_MARGIN)] ? $env(AES_SETUP_MARGIN) : 0.005}]
set hmargin [expr {[info exists env(AES_HOLD_MARGIN)] ? $env(AES_HOLD_MARGIN) : 0.005}]

# Exactly the signoff_qrc conditions (pnr/scripts/signoff_timing_analysis.tcl): QRC signoff
# extraction, 100 ps default input transition (also on the clk port, which slows the clock-tree
# root by ~30 ps versus the route step and is what fails the in2reg hold checks), 0.1 pF default
# net load, SI-aware AAE.  The optimizer uses AAE opt_signoff mode, as the route step's Tempus block.
source [file dirname [info script]]/signoff_settings.tcl
time_design -post_route -expanded_views -report_prefix eco_pre -report_dir ../report/eco.rpt
time_design -post_route -hold -expanded_views -report_prefix eco_pre -report_dir ../report/eco.rpt
eval_legacy { setDelayCalMode -siAware true -engine aae -mode opt_signoff }

delete_filler -prefix FILLER_
set_db opt_post_route_allow_overlap false
set_db opt_move_insts true
set_db opt_delete_insts false
set_db opt_area_recovery false
set_db opt_useful_skew false
set_db opt_max_density 0.90
set_db opt_setup_target_slack $smargin
set_db opt_hold_target_slack $hmargin
# AES_HOLD_SETUP_TRADE=1 lets hold fixing spend setup slack (the setup pass afterwards repairs it).
set_db opt_fix_hold_allow_setup_tns_degradation [expr {[info exists env(AES_HOLD_SETUP_TRADE)] && $env(AES_HOLD_SETUP_TRADE)}]
set_db opt_fix_hold_allow_resize true
opt_design -post_route -setup
opt_design -post_route -hold
opt_design -post_route -setup

route_eco
add_fillers -base_cells {DECAPx10_ASAP7_75t_R  } -prefix FILLER_DECAP_
add_fillers -base_cells {DECAPx6_ASAP7_75t_R   } -prefix FILLER_DECAP_
add_fillers -base_cells {DECAPx4_ASAP7_75t_R   } -prefix FILLER_DECAP_
add_fillers -base_cells {TAPCELL_ASAP7_75t_R } -prefix FILLER_TAP_
add_fillers -base_cells {FILLER_ASAP7_75t_R FILLERxp5_ASAP7_75t_R } -prefix FILLER_
route_eco -target
delete_drc_markers
set_db check_drc_disable_rules out_of_die
check_drc -out_file ../report/eco.verifyGeometry.rpt -limit 100000
puts "AES_ECO drc=[llength [get_db markers]]"
check_connectivity -out_file ../report/eco.connectivity.rpt
eval_legacy { setDelayCalMode -siAware true -engine aae -mode signoff }
time_design -post_route -expanded_views -report_prefix eco_post -report_dir ../report/eco.rpt
time_design -post_route -hold -expanded_views -report_prefix eco_post -report_dir ../report/eco.rpt
set std [get_db insts -if {.name != FILLER_*}]
set a 0.0; foreach i $std { set a [expr {$a + [get_db $i .area]}] }
puts "AES_ECO cells=[llength $std] cell_area=$a"
write_db ../output/dbs/$eco_out
puts "AES_ECO done"
exit
