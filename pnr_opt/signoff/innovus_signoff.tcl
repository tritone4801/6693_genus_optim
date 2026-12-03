# Signoff timing and activity-based power on a routed course-flow database.
# Run by run_signoff.sh in <rundir>/pnr/work.  Env: AES_SAIF_DIR (zero.saif, sdf.saif),
# AES_SAIF_SCOPE (testbench instance of the DUT, default tb_top/dut).
#
#  1. Course signoff_qrc: QRC signoff-effort coupled extraction, SI-aware delay calculation,
#     CPPR; SPEF per RC corner (../output/export_signoff_RC_*.spef) and setup/hold reports.
#  2. Netlist for Tempus.
#  3. Power at the TT and SS views with the flow's default activity (0.2) and with the
#     switching activity of a gate-level run (zero-delay: functional toggles; SDF: + glitches).
source ../../input/project_setup.tcl
source ../../code/tcl/adam_flow_procs.tcl
set_asap7_units
read_db ../output/dbs/[expr {[info exists env(AES_DB)] ? $env(AES_DB) : "route.db"}]
set_multi_cpu_usage -local_cpu 4
source ../scripts/signoff_timing_analysis.tcl
signoff_qrc signoff
write_netlist ../output/aes.signoff.v
# Constraints as Innovus holds them, per view: includes the input-port clock source latency that
# CTS (update_io_latency) sets per view, which the synthesis SDC does not have.
foreach v {min typ max} { write_sdc -view av_normal_$v ../output/aes.signoff_$v.sdc }
# Gate-level inputs from the signoff extraction.
write_sdf -edges check_edge -min_view av_normal_min -typical_view av_normal_typ -max_view av_normal_max \
    -recompute_delaycal ../output/aes.signoff.sdf

# Synchronizers (multi-clock tops): placement distance and signoff slack from each first stage
# to its second stage (the resolution time a metastable first stage gets).
set aes_s0 [get_db insts -if {.name == *sync_reg*0*}]
if {[llength $aes_s0]} {
    set f [open ../report/signoff_synchronizers.rpt w]
    puts $f [format "%-40s %-40s %8s %8s %10s" first_stage second_stage dx_um dy_um slack_ps]
    foreach i $aes_s0 {
        set n [get_db $i .name]
        if {![regsub {sync_reg(.)0(.)} $n {sync_reg\11\2} n1] || ![llength [set j [get_db insts $n1]]]} { continue }
        set p [report_timing -from $n -to $n1 -max_paths 1 -collection]
        set s [expr {[sizeof_collection $p] ? [get_db $p .slack] : "n/a"}]
        puts $f [format "%-40s %-40s %8.2f %8.2f %10s" $n $n1 [expr {abs([get_db $i .location.x] - [get_db $j .location.x])}] \
                     [expr {abs([get_db $i .location.y] - [get_db $j .location.y])}] $s]
    }
    close $f
    puts "AES_SIGNOFF synchronizers [llength $aes_s0]"
}

set_db power_handle_glitch true
proc aes_power {tag} {
    foreach view {av_normal_typ av_normal_max} {
        eval_legacy "set_power_analysis_mode -analysis_view $view"
        report_power -out_file ../report/aes_power_${tag}_${view}.rpt
    }
}
aes_power default
foreach tag {zero sdf} {
    set f $env(AES_SAIF_DIR)/$tag.saif
    if {![file exists $f]} { puts "AES_SIGNOFF missing $f"; continue }
    read_activity_file -reset -format SAIF -scope [expr {[info exists env(AES_SAIF_SCOPE)] ? $env(AES_SAIF_SCOPE) : "tb_top/dut"}] $f
    aes_power saif_$tag
}
puts "AES_SIGNOFF innovus done"
exit
