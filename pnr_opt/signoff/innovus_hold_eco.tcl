# Targeted hold ECO on the signoff hold violators that post-route optimization leaves (useful-skew
# endpoints, where the setup pass undoes the hold fix).  For each violating endpoint whose setup
# slack is large enough, insert one ASAP7 hold-delay cell at the D pin, ECO place/route, re-time
# under the signoff_qrc conditions, and repeat (up to 4 rounds).  Run in <rundir>/pnr/work.
# Env: AES_ECO_IN, AES_ECO_OUT (in ../output/dbs), AES_HOLD_MARGIN (ns, default 0.003),
#      AES_MIN_SETUP (ns of setup slack an endpoint must keep, default 0.020).
source ../../input/project_setup.tcl
source ../../code/tcl/adam_flow_procs.tcl
set_asap7_units
read_db ../output/dbs/$env(AES_ECO_IN)
set_multi_cpu_usage -local_cpu 8
set hm   [expr {[info exists env(AES_HOLD_MARGIN)] ? $env(AES_HOLD_MARGIN) : 0.003}]
set minS [expr {[info exists env(AES_MIN_SETUP)]   ? $env(AES_MIN_SETUP)   : 0.020}]
source [file dirname [info script]]/signoff_settings.tcl
set_db check_drc_disable_rules out_of_die

set added 0
for {set round 1} {$round <= 4} {incr round} {
    set viol [report_timing -early -max_slack [expr {$hm * 1000}] -max_paths 200 -collection]
    set pins {}
    foreach_in_collection p $viol {
        set pin [get_db $p .capturing_point.name]
        if {[lsearch $pins $pin] < 0} { lappend pins $pin; set hs($pin) [get_db $p .slack] }
    }
    puts "AES_HOLD round $round: [llength $pins] endpoints below $hm ns hold slack"
    if {![llength $pins]} break
    delete_filler -prefix FILLER_
    foreach pin $pins {
        set sp [report_timing -late -to $pin -max_paths 1 -collection]
        set ss [get_db $sp .slack]
        # slack attributes are in ps (set_asap7_units); margins are in ns
        if {$ss < $minS * 1000} { puts "AES_HOLD skip $pin hold=$hs($pin) setup=$ss"; continue }
        set cell [expr {$hs($pin) < -6 ? "HB2xp67_ASAP7_75t_R" : "HB1xp67_ASAP7_75t_R"}]
        eco_add_repeater -cells $cell -pins $pin -name AES_HOLD_${round}_$added
        puts "AES_HOLD add $cell at $pin hold=$hs($pin) setup=$ss"
        incr added
    }
    place_detail
    route_eco
    add_fillers -base_cells {DECAPx10_ASAP7_75t_R  } -prefix FILLER_DECAP_
    add_fillers -base_cells {DECAPx6_ASAP7_75t_R   } -prefix FILLER_DECAP_
    add_fillers -base_cells {DECAPx4_ASAP7_75t_R   } -prefix FILLER_DECAP_
    add_fillers -base_cells {TAPCELL_ASAP7_75t_R } -prefix FILLER_TAP_
    add_fillers -base_cells {FILLER_ASAP7_75t_R FILLERxp5_ASAP7_75t_R } -prefix FILLER_
    route_eco -target
    extract_rc
}
delete_drc_markers
check_drc -out_file ../report/hold_eco.verifyGeometry.rpt -limit 100000
puts "AES_HOLD drc=[llength [get_db markers]] added=$added"
check_connectivity -out_file ../report/hold_eco.connectivity.rpt
time_design -post_route -expanded_views -report_prefix hold_eco -report_dir ../report/eco.rpt
time_design -post_route -hold -expanded_views -report_prefix hold_eco -report_dir ../report/eco.rpt
write_db ../output/dbs/$env(AES_ECO_OUT)
puts "AES_HOLD done"
exit
