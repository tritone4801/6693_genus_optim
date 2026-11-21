# Separate headless process. The owner binds the exact mapped input or routed
# checkpoint and confines writes to a new observation directory.
proc inspect_route {} {
    global env av
    set base $env(AV_OBSERVE_BUNDLE)
    set destination $env(AV_OBSERVE_OUT)
    source [file join $base inputs.tcl]
    if {[get_db program_version] ne $av(expected_version)} {error "Unexpected Innovus build"}
    set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 2 -keep_license true
    set cores [get_multi_cpu_usage -local_cpu]
    if {$cores != 2} {error "Unexpected native CPU readback"}
    puts [list AV_OBSERVE_PROGRAM [get_db program_version] $cores $av(plan_sha256)]
    if {$env(AV_OBSERVE_MODE) eq "import"} {
        set digest [lindex [exec /usr/bin/sha256sum -- $av(mapped_netlist)] 0]
        if {$digest ne "8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81"} {
            error "The observation import must use the locked mapped AES"
        }
        set_library_unit -time 1ps -cap 1ff
        set_db design_process_node 7
        set_db timing_allow_input_delay_on_clock_source false
        set_db init_power_nets DVDD
        set_db init_ground_nets DVSS
        read_mmmc [file join $base mmmc.tcl]
        read_physical -lefs $av(lefs)
        read_netlist $av(mapped_netlist)
        init_design
        if {[get_db current_design .name] ne "aes"} {error "Unexpected imported design"}
        puts [list AV_OBSERVE_LOCKED_IMPORT $digest]
        return
    }
    if {$env(AV_OBSERVE_MODE) ne "route"} {error "Unknown observation mode"}
    set marker [file join $base output final_state.tcllist]
    set marker_sha [lindex [exec /usr/bin/sha256sum -- $marker] 0]
    if {$marker_sha ne $env(AV_OBSERVE_MARKER_SHA)} {error "Changed final state marker"}
    read_db [file join $base output postroute.db]
    set design [get_db current_design]
    if {[get_db $design .name] ne "aes" || ![get_db $design .is_detail_routed]} {
        error "The restored checkpoint is not the routed AES design"
    }
    set counts [list [llength [get_db insts]] [llength [get_db nets]] [llength [get_db ports]]]
    set f [open [file join $destination state.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list state $marker_sha $av(plan_sha256) [get_db program_version] $cores aes $counts]
    puts $f [list analysis [get_db analysis_views .name] [get_db rc_corners .name] [get_time_unit] [get_capacitance_unit]]
    close $f
    write_def [file join $destination restored.def] -routing
    report_timing -late -view AV_TT -max_paths 1 > [file join $destination restored_setup.rpt]
    set primary [get_clocks primary]
    if {[sizeof_collection $primary] != 1} {error "Ambiguous primary clock"}
    set traced [all_registers -clock $primary -clock_pins]
    set f [open [file join $destination primary_sinks.tcllist] {WRONLY CREAT EXCL}]
    foreach_in_collection pin $traced {puts $f [list [get_object_name $pin]]}
    close $f
    # The NanoRoute map belongs to the last global route and may be absent on
    # restore. Keep the native diagnostic exactly as returned.
    set nano_file [file join $destination nanoroute_gcells.rpt]
    set nano_status [catch {eval_legacy [list dumpNanoCongestArea $nano_file -all]} nano_message]
    set f [open [file join $destination nano_command.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list dumpNanoCongestArea $nano_status $nano_message]
    close $f
    # Obtain the specified Innovus global overflow report on this disposable
    # copy of the final topology/placement. The original checkpoint, RC, DEF
    # and proof inputs are read-only and are verified after the native process.
    route_early_global
    report_congestion -overflow > [file join $destination overflow.rpt]
    write_congested_area_report [file join $destination congestion_gcells.rpt] -all
    puts [list AV_OBSERVE_COMPLETE $marker_sha $av(plan_sha256)]
}
if {[catch {inspect_route} diagnostic options]} {
    puts stderr [list AV_OBSERVE_FATAL $diagnostic]
    puts stderr [dict get $options -errorinfo]
    exit 1
}
exit 0
