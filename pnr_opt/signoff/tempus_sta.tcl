# Standalone Tempus STA of the routed netlist with the signoff SPEF, correlated to the Innovus
# signoff run (signoff_qrc): per-view SDC written by Innovus (keeps the CTS input source latency),
# same derating, and the same SI / delay-calculation settings.  Run in <rundir>/pnr/work.
source ../../input/project_setup.tcl
set mmmc [open ../../tech/mmmc.tcl]; set m [read $mmmc]; close $mmmc
# One constraint mode per view, each with that view's Innovus SDC.
regsub {create_constraint_mode[^\n]*\n} $m {} m
foreach v {min typ max} {
    append pre "create_constraint_mode -name mode_$v -sdc_files ../output/aes.signoff_$v.sdc\n"
    regsub "(create_analysis_view -name av_normal_$v\\s+-constraint_mode )\\{mode_normal\\}" $m "\\1{mode_$v}" m
}
regsub {(create_delay_corner)} $m "$pre\\1" m
set f [open ../output/mmmc_tempus.tcl w]; puts $f $m; close $f
read_mmmc ../output/mmmc_tempus.tcl
read_netlist ../output/aes.signoff.v -top $TOPCELL
init_design
foreach rc {RC_BEST RC_TYP RC_WORST} {
    read_spef -rc_corner $rc ../output/export_signoff_$rc.spef
}
# Derates and clock settings are constraints: apply them to the active constraint modes.
set_interactive_constraint_modes [all_constraint_modes -active]
if {[file exists ../../input/SDC/user_timing_derating.tcl]} { source ../../input/SDC/user_timing_derating.tcl }
set_propagated_clock [all_clocks]
set_interactive_constraint_modes {}

# Settings from signoff_qrc in pnr/scripts/signoff_timing_analysis.tcl.
foreach cmd {
    {setInputTransitionDelay 100.0ps}
    {setDefaultLoadForAllNet 0.1pf}
    {setSIMode -use_si_slew_for_delay true}
    {setDelayCalMode -siAware true -engine aae -mode signoff}
} { if {[catch {eval_legacy $cmd} e]} { puts "AES_SIGNOFF tempus skipped: $cmd ($e)" } }
foreach {attr val} {
    timing_analysis_type ocv  timing_analysis_cppr both  timing_cppr_threshold_ps 0
    delaycal_enable_si true  delaycal_equivalent_waveform_model propagation
    si_delay_separate_on_data true  si_delay_delta_annotation_mode lumpedOnNet
    si_delay_delta_threshold 1e-12  si_enable_glitch_propagation true
    timing_enable_si_cppr true  timing_cppr_transition_sense same_transition_expanded
    timing_case_analysis_for_icg_propagation always  timing_report_unconstrained_paths true
    si_delay_enable_double_clocking_check true
} { if {[catch {set_db $attr $val} e]} { puts "AES_SIGNOFF tempus skipped: $attr ($e)" } }

foreach {check flag} {setup -late hold -early} {
    report_timing $flag -max_paths 1 -path_type full_clock > ../report/tempus_${check}_worst.rpt
    report_timing $flag -max_slack 0 -max_paths 100000 -path_type summary > ../report/tempus_${check}_violators.rpt
    foreach view {av_normal_min av_normal_typ av_normal_max} {
        report_timing $flag -view $view -max_paths 1 -path_type summary > ../report/tempus_${check}_$view.rpt
    }
}
if {$TOPCELL eq "aes"} {
    report_timing -late -to core_dec_block_block_w2_reg_reg[3]/D -view av_normal_max -path_type full_clock > ../report/tempus_corr_path.rpt
}
# Multi-clock tops (aes_axi4l_jtag): every clock pair, the crossing paths (set_max_delay,
# clock latency ignored) and what is left untimed, after layout with signoff parasitics.
if {[sizeof_collection [get_clocks *]] > 1} {
    report_clocks > ../report/tempus_clocks.rpt
    check_timing -verbose > ../report/tempus_check_timing.rpt
    report_analysis_coverage > ../report/tempus_coverage.rpt
    report_analysis_coverage -verbose untested -check_type setup > ../report/tempus_coverage_untested_setup.rpt
    foreach {f t} {aclk aclk tck tck tck aclk aclk tck} {
        report_timing -late  -from [get_clocks $f] -to [get_clocks $t] -max_paths 100 -path_type summary > ../report/tempus_setup_${f}_to_${t}.rpt
        report_timing -late  -from [get_clocks $f] -to [get_clocks $t] -max_paths 1 -path_type full_clock > ../report/tempus_setup_${f}_to_${t}_worst.rpt
        report_timing -early -from [get_clocks $f] -to [get_clocks $t] -max_paths 1 -path_type summary > ../report/tempus_hold_${f}_to_${t}.rpt
    }
    # every path out of the JTAG request / response registers, whatever the constraints say
    report_timing -late -unconstrained -from [get_cells {*req_addr_reg* *req_wdata_reg* *req_wnr_reg*}] \
        -max_paths 100 -path_type summary > ../report/tempus_cdc_req_paths.rpt
    report_timing -late -unconstrained -from [get_cells {*rsp_rdata_reg* *rsp_err_reg*}] \
        -max_paths 100 -path_type summary > ../report/tempus_cdc_rsp_paths.rpt
}
report_analysis_summary > ../report/tempus_analysis_summary.rpt
puts "AES_SIGNOFF tempus done"
exit
