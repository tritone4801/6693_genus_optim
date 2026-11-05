# Matched post-lock physical confirmation; no synthesis or OpenAccess operation.
# Native execution requires a separately bounded registered owner.
set av_bundle [file dirname [file normalize [info script]]]
source [file join $av_bundle inputs.tcl]

proc av_require {condition message} {
    if {![uplevel 1 [list expr $condition]]} {error $message}
}
proc av_file_binding {path expected_sha expected_bytes} {
    av_require {[file isfile $path] && [file size $path] == $expected_bytes} "Input size/file mismatch: $path"
    set actual [lindex [exec /usr/bin/sha256sum -- $path] 0]
    av_require {$actual eq $expected_sha} "Input content changed: $path"
}
proc av_setting_number {attribute value} {
    av_require {[regexp {^([-+0-9.eE]+)([A-Za-z]*)$} $value -> number unit]} "Nonnumeric setting readback: $attribute $value"
    set unit [string tolower $unit]
    set scales [dict create {} 1]
    if {$attribute in {cts_target_max_transition_time cts_target_skew}} {set scales [dict create {} 1 ps 1 ns 1000 fs 0.001]}
    if {$attribute eq "cts_target_max_capacitance"} {set scales [dict create {} 1 ff 1 pf 1000 f 1e15]}
    av_require {[dict exists $scales $unit]} "Unsupported setting unit: $attribute $unit"
    return [expr {double($number)*[dict get $scales $unit]}]
}
proc av_set {attribute value} {
    set_db $attribute $value
    set actual [get_db $attribute]
    puts [list AV_SETTING $attribute requested $value actual $actual]
    if {$value in {true false}} {
        av_require {[string is boolean -strict $actual]} "Unknown boolean readback: $attribute"
        av_require {($value ? 1 : 0) == ($actual ? 1 : 0)} "Setting was not applied: $attribute"
    } elseif {[regexp {^[-+0-9.]} $value]} {
        set wanted [av_setting_number $attribute $value]
        if {$attribute in {cts_target_max_transition_time cts_target_skew cts_target_max_capacitance cts_max_fanout} && [llength $actual] > 1} {
            av_require {[lsort [dict keys $actual]] eq {leaf top trunk} && [llength $actual] == 6} "Incomplete CTS branch map: $attribute"
            foreach branch {leaf top trunk} {
                set observed [av_setting_number $attribute [dict get $actual $branch]]
                av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "CTS branch setting was not applied: $attribute $branch"
            }
        } else {
            set observed [av_setting_number $attribute $actual]
            av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "Numeric setting was not applied: $attribute"
        }
    } else {
        av_require {[list {*}$actual] eq [list {*}$value]} "Enum/list setting was not applied: $attribute"
    }
}
proc av_flat {value} {
    while {[llength $value] == 1 && [llength [lindex $value 0]] > 1} {set value [lindex $value 0]}
    return $value
}
proc av_same_rect {actual expected} {
    set actual [av_flat $actual]
    av_require {[llength $actual] == 4} "Missing rectangle readback"
    foreach x $actual y $expected {
        av_require {abs($x-$y) < 0.000001} "Fixed geometry changed: $actual versus $expected"
    }
}
proc av_geometry {} {
    global av
    av_same_rect [get_db current_design .bbox] $av(die_box)
    av_same_rect [get_db current_design .core_bbox] $av(core_box)
    set observed [dict create]
    foreach p [get_db ports] {
        dict set observed [get_db $p .name] $p
    }
    av_require {[dict size $observed] == $av(port_count)} "Full top public pin set changed"
    foreach pin $av(pins) {
        lassign $pin name layer x y
        av_require {[dict exists $observed $name]} "Missing public pin: $name"
        set p [dict get $observed $name]
        set xy [av_flat [get_db $p .location]]
        av_require {[llength $xy] == 2} "No pin location: $name"
        av_require {abs([lindex $xy 0]-$x) < 0.000001 && abs([lindex $xy 1]-$y) < 0.000001} "Fixed pin moved: $name"
        av_require {[get_db $p .place_status] eq "fixed"} "Pin no longer fixed: $name"
        av_require {[get_db $p .layer.name] eq $layer} "Pin layer changed: $name"
    }
}
proc av_stage {stage body} {
    global av env
    av_require {[clock seconds] < $env(AV_PHYSICAL_EXECUTION_DEADLINE)} "Execution deadline reached before $stage"
    puts [list AV_STAGE_BEGIN $stage [clock seconds]]
    uplevel 1 $body
    foreach binding $av(input_bindings) {av_file_binding {*}$binding}
    puts [list AV_STAGE_END $stage [clock seconds]]
}
# Also needed for a separately bound power DEF; use identical original rules.
proc av_connect_power {} {
    route_special -nets {DVDD DVSS} -connect {core_pin floating_stripe} -allow_jogging 1 -allow_layer_change 1 -core_pin_target {ring stripe} -floating_stripe_target {ring stripe followpin} -crossover_via_layer_range {M1 M7} -target_via_layer_range {M1 M7}
}
proc av_reports {stage timing_stage} {
    global av
    set directory [file join $av(out) reports $stage]
    file mkdir $directory
    # Checks emit raw evidence; a completed command does not mean zero violations.
    check_timing -verbose > [file join $directory timing_coverage.rpt]
    report_analysis_coverage -view AV_TT -verbose {met violated untested} > [file join $directory analysis_coverage.rpt]
    report_clocks -view AV_TT > [file join $directory clocks.rpt]
    report_clocks -uncertainty_table -view AV_TT > [file join $directory clock_uncertainty.rpt]
    report_ports -view AV_TT > [file join $directory ports.rpt]
    report_design -view AV_TT > [file join $directory operating_conditions.rpt]
    report_constraint -all_violators -view AV_TT > [file join $directory constraints.rpt]
    foreach violation {max_transition max_capacitance max_fanout} {
        report_constraint -all_violators -drv_violation_type $violation -view AV_TT > [file join $directory $violation.rpt]
        report_constraint -drv_violation_type $violation -view AV_TT > [file join $directory ${violation}_all.rpt]
    }
    report_timing -late -path_type full_clock -max_paths 10000 -view AV_TT > [file join $directory setup_paths.rpt]
    report_timing -early -path_type full_clock -max_paths 10000 -view AV_TT > [file join $directory hold_paths.rpt]
    report_timing -unconstrained -max_paths 10000 -view AV_TT > [file join $directory unconstrained_paths.rpt]
    time_design $timing_stage -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000
    if {$stage ne "place"} {
        time_design $timing_stage -hold -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000
        get_propagated_clock -clock {*} > [file join $directory propagated_clock.rpt]
        set propagation [open [file join $directory propagated_clock_return.tcllist] {WRONLY CREAT EXCL}]
        puts $propagation [list AV_PROPAGATED_RETURN [get_propagated_clock -clock {*}]]
        close $propagation
    }
    check_connectivity -type all -out_file [file join $directory connectivity.rpt]
    check_drc -check_only all -out_file [file join $directory geometry.rpt]
    check_place [file join $directory placement.rpt]
    report_summary -no_html -out_dir [file join $directory summary]
    set table [open [file join $directory instances.tcllist] {WRONLY CREAT EXCL}]
    puts $table "instance\tbase_cell\tcoordinate_area\tis_physical"
    foreach instance [get_db insts] {
        puts $table [join [list [get_db $instance .name] [get_db $instance .base_cell.name] [get_db $instance .area] [get_db $instance .is_physical]] "\t"]
    }
    close $table
    set table [open [file join $directory geometry_and_pins.tcllist] {WRONLY CREAT EXCL}]
    puts $table [list die_bbox [get_db current_design .bbox] core_bbox [get_db current_design .core_bbox]]
    foreach p [get_db ports] {puts $table [list [get_db $p .name] [get_db $p .location] [get_db $p .layer.name] [get_db $p .place_status]]}
    close $table
    av_geometry
    write_sdc -view AV_TT > [file join $directory effective.sdc]
    write_db [file join $av(out) $stage.db]
    write_def [file join $av(out) $stage.def] -routing
    if {$stage eq "route"} {
        report_route -summary > [file join $directory route_summary.rpt]
        report_route -multi_cut > [file join $directory route_multi_cut.rpt]
        report_congestion -overflow > [file join $directory congestion.rpt]
    }
}

proc av_main {} {
    global av env av_bundle
    # The registered physical worker supplies admission; variables alone are
    # insufficient without its bound job and external ownership supervisor.
    foreach name {AV_PHYSICAL_RUNTIME_READY AV_PHYSICAL_OWNER_ID AV_PHYSICAL_PLAN_SHA256 AV_PHYSICAL_EXECUTION_DEADLINE} {
        av_require {[info exists env($name)] && $env($name) ne ""} "Physical runtime/admission integration missing: $name"
    }
    av_require {$env(AV_PHYSICAL_RUNTIME_READY) eq "1"} "Physical owner has not admitted this trial"
    av_require {$env(AV_PHYSICAL_PLAN_SHA256) eq $av(plan_sha256)} "Owner/input plan identity mismatch"
    av_require {[string is integer -strict $env(AV_PHYSICAL_EXECUTION_DEADLINE)]} "Finite absolute deadline required"
    av_require {$env(AV_PHYSICAL_EXECUTION_DEADLINE) > [clock seconds] && $env(AV_PHYSICAL_EXECUTION_DEADLINE) <= [clock seconds]+7200} "Trial wall bound invalid"
    av_require {![file exists [file join $av_bundle output]]} "Output exists; no automatic retry or overwrite"
    foreach command {get_db set_db get_multi_cpu_usage read_mmmc read_physical read_netlist init_design create_floorplan edit_pin read_def place_opt_design create_route_type create_clock_tree_spec ccopt_design opt_design route_design report_timing report_constraint check_timing write_netlist write_sdc write_def write_db} {
        av_require {[llength [info commands $command]] == 1} "Unsupported installed command: $command"
    }
    puts [list AV_PROGRAM [get_db program_name] [get_db program_version] [info nameofexecutable]]
    av_require {[get_db program_version] eq $av(expected_version)} "Innovus version differs from frozen physical input"
    foreach binding $av(input_bindings) {av_file_binding {*}$binding}
    set av(out) [file join $av_bundle output]
    file mkdir $av(out)
    puts [list AV_OWNER $env(AV_PHYSICAL_OWNER_ID) PLAN $av(plan_sha256) SEED_CONTROL unknown]
    set_library_unit -time 1ps -cap 1ff
    puts [list AV_UNITS time [get_time_unit] capacitance [get_capacitance_unit]]
    set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 2 -keep_license true
    set observed_cpus [get_multi_cpu_usage -local_cpu]
    av_require {[string is integer -strict $observed_cpus] && $observed_cpus == 2} "Native CPU getter differs"
    puts [list AV_CPU_USAGE $observed_cpus]
    av_stage import {
        av_set design_process_node 7
        av_set timing_allow_input_delay_on_clock_source false
        av_set init_power_nets DVDD
        av_set init_ground_nets DVSS
        read_mmmc [file join $av_bundle mmmc.tcl]
        read_physical -lefs $av(lefs)
        read_netlist $av(mapped_netlist)
        init_design
        av_require {[av_setting_number cts_target_skew [get_time_unit]] == 1.0} "Imported report time unit changed"
        av_require {[av_setting_number cts_target_max_capacitance [get_capacitance_unit]] == 1.0} "Imported report capacitance unit changed"
        av_require {[get_db current_design .name] eq $av(top)} "Wrong imported top"
        av_require {[llength [get_db clocks]] == 1} "Expected one primary clock"
        foreach clock [get_db clocks] {
            av_require {abs([get_db $clock .period]-1000.0) < 0.000001} "1 ns constraint changed"
        }
        report_analysis_views -type all
        # No extra VT Liberty can enter optimization. Other bound LEFs remain
        # geometry-only; resulting cell names are independently checked later.
        foreach cell [concat $av(cts_buffers) $av(cts_inverters)] {
            av_require {[llength [get_db base_cells $cell]] == 1} "Missing CTS cell: $cell"
        }
        av_require {[llength $av(dont_use_cells)] == 0} "Nonempty policy requires explicit qualified Innovus mapping"
        connect_global_net DVDD -type pg_pin -pin_base_name VDD -inst *
        connect_global_net DVSS -type pg_pin -pin_base_name VSS -inst *
        connect_global_net DVDD -type tiehi
        connect_global_net DVSS -type tielo
        write_sdc -view AV_TT > [file join $av(out) imported.sdc]
        write_db [file join $av(out) import.db]
    }
    av_stage floorplan {
        av_set design_bottom_routing_layer 2
        av_set design_top_routing_layer 7
        create_floorplan -site $av(site) -no_snap_to_grid -box_size [concat $av(die_box) $av(io_box) $av(core_box)]
        av_set generate_special_via_ignore_rule_enclosure false
        if {$av(power_grid_mode) eq "bound_def"} {
            read_def $av(power_grid_def) -special_nets
        } else {
            source [file join $av_bundle power_grid.tcl]
        }
        foreach pin $av(pins) {
            lassign $pin name layer x y
            edit_pin -pin [list $name] -layer $layer -assign [list $x $y] -fixed_pin -snap mgrid
        }
        av_geometry
        check_pin_assignment -out_file [file join $av(out) floorplan_pin_check.rpt]
        check_drc -out_file [file join $av(out) floorplan_geometry.rpt]
        reset_path_group -all
        create_basic_path_groups -expanded
    }
    av_stage place {
        reset_db -category place
        foreach {attribute value} {
            place_global_cong_effort high place_global_ignore_scan true
            place_global_reorder_scan false place_global_place_io_pins false
            place_detail_swap_eeq_cells false opt_buffer_assign_nets true
            route_early_global_effort_level low route_early_global_bottom_routing_layer 2
            route_early_global_top_routing_layer 7
        } {av_set $attribute $value}
        place_opt_design -expanded_views
        av_connect_power
        av_reports place -pre_cts
    }
    av_stage cts {
        foreach {attribute value} {
            timing_analysis_type ocv timing_analysis_cppr both
            cts_target_max_transition_time 100ps cts_target_skew 100ps
            cts_max_fanout 32 cts_target_max_capacitance 10
            cts_use_inverters true cts_rename_clock_tree_nets true
            opt_max_density 0.90 opt_setup_target_slack 0 opt_hold_target_slack 0
            opt_fix_hold_allow_setup_tns_degradation false opt_fix_hold_allow_resize true
            opt_fix_hold_on_excluded_clock_nets false opt_useful_skew false
        } {av_set $attribute $value}
        av_set cts_buffer_cells $av(cts_buffers)
        av_set cts_inverter_cells $av(cts_inverters)
        create_route_type -name AV_CLOCK -bottom_preferred_layer M2 -top_preferred_layer M7 -preferred_routing_layer_effort high
        foreach attribute {cts_route_type_leaf cts_route_type_trunk cts_route_type_top} {av_set $attribute AV_CLOCK}
        create_clock_tree_spec -views AV_TT -keep_all_sdc_clocks -out_file [file join $av(out) cts_spec.tcl]
        source [file join $av(out) cts_spec.tcl]
        ccopt_design -check_cts_config
        ccopt_design -report_dir [file join $av(out) ccopt]
        set_propagated_clock [all_clocks]
        opt_design -post_cts
        opt_design -post_cts -hold -hold_violation_report [file join $av(out) cts_hold_violations]
        av_connect_power
        report_clock_trees -out_file [file join $av(out) clock_trees.rpt]
        report_skew_groups -out_file [file join $av(out) skew_groups.rpt]
        av_reports cts -post_cts
    }
    av_stage route {
        foreach {attribute value} {
            design_bottom_routing_layer 2 design_top_routing_layer 7
            route_design_with_timing_driven false route_design_with_si_driven false
            route_design_strict_honor_route_rule true route_design_detail_use_multi_cut_via_effort high
            route_design_concurrent_minimize_via_count_effort high route_design_detail_search_and_repair true
            route_design_detail_end_iteration 20 route_design_detail_fix_antenna false
            route_design_antenna_diode_insertion false route_design_diode_insertion_for_clock_nets false
            opt_post_route_allow_overlap false opt_area_recovery true opt_remove_redundant_insts true
            opt_move_insts true opt_delete_insts true opt_max_density 0.90 opt_drv_margin 0
            opt_fix_hold_allow_setup_tns_degradation false opt_useful_skew false
        } {av_set $attribute $value}
        set_route_attributes -skip_routing true -nets DVDD
        set_route_attributes -skip_routing true -nets DVSS
        route_design -global_detail
        opt_design -post_route -setup
        opt_design -post_route -hold
        opt_design -post_route -drv
        route_eco -target
        av_connect_power
        av_reports route -post_route
        write_netlist [file join $av(out) postroute.v]
        write_netlist [file join $av(out) postroute_pg.v] -include_pg_ports
        write_sdc -view AV_TT > [file join $av(out) postroute.sdc]
        write_def [file join $av(out) postroute.def] -routing
        write_db [file join $av(out) postroute.db]
    }
    # The external runner must now hash the exact final netlist, run ORIGINAL
    # golden -> this netlist LEC, parse all raw checks and settle owner costs.
    puts [list AV_TOOL_STAGES_FINISHED [clock seconds] FINAL_LEC_PENDING RESULT_GATE_PENDING]
}

if {[catch {av_main} message options]} {
    puts stderr [list AV_PHYSICAL_ERROR $message]
    puts stderr [dict get $options -errorinfo]
    exit 1
}
exit 0
