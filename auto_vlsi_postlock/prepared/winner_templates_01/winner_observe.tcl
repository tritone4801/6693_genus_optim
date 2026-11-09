# Winner physical readbacks. Database fields use the installed 21.16 DB schema.
proc av_layer_inventory {{filename routing_layers.tcllist}} {
    global av
    set fields {name type direction route_index cut_index pitch_x pitch_y offset_x offset_y width min_width min_spacing mfg_grid spacing_tables}
    set f [open [file join $av(out) $filename] {WRONLY CREAT EXCL}]
    puts $f [list object {*}$fields]
    foreach layer [get_db layers] {
        set row [list $layer]
        foreach attr $fields {lappend row [get_db $layer .$attr]}
        puts $f $row
    }
    close $f
}

proc av_pad_wire_pitch {} {
    return [eval_legacy {dbLayerWirePitch [dbGetLayerByName Pad]}]
}

proc av_set_pad_nominal_pitch {} {
    global av
    if {$av(pad_pitch_target) eq ""} {return}
    foreach name {get_common_ui_map eval_legacy} {
        av_require {[llength [info commands $name]] == 1} "Missing documented interface: $name"
    }
    set mapping_status [catch {get_common_ui_map dbSetLayerWirePitch} mapping]
    puts [list AV_PAD_PITCH_COMMON_UI_MAP $mapping_status $mapping]
    set available [eval_legacy {list [llength [info commands dbGetLayerByName]] \
        [llength [info commands dbLayerWirePitch]] [llength [info commands dbSetLayerWirePitch]]}]
    av_require {$available eq {1 1 1}} "Documented Legacy pitch API is unavailable"
    av_require {[get_db layer:Pad .route_index] == 10 && [get_db tech_db_units] == $av(pad_pitch_dbu_per_micron)} \
        "Pad route index or native coordinate scale differs"
    set before [av_pad_wire_pitch]
    puts [list AV_PAD_NOMINAL_PITCH_BEFORE $before [get_db layer:Pad .pitch_x] [get_db layer:Pad .pitch_y]]
    av_require {[string is integer -strict $before] && $before == $av(pad_pitch_source_dbu)} \
        "Legacy getter does not match the source Pad nominal pitch in DBU"
    av_require {[string is integer -strict $av(pad_pitch_target_dbu)]} "Invalid derived Pad pitch in DBU"
    eval_legacy [format {dbSetLayerWirePitch [dbGetLayerByName Pad] %d} $av(pad_pitch_target_dbu)]
    set after [av_pad_wire_pitch]
    puts [list AV_PAD_NOMINAL_PITCH_AFTER $after [get_db layer:Pad .pitch_x] [get_db layer:Pad .pitch_y]]
    av_require {[string is integer -strict $after] && $after == $av(pad_pitch_target_dbu)} \
        "Documented setter did not establish the rule-derived Pad nominal pitch"
    av_layer_inventory routing_layers_effective.tcllist
}

proc av_verify_pad_nominal_pitch {stage} {
    global av
    if {$av(pad_pitch_target) eq ""} {return}
    set actual [av_pad_wire_pitch]
    puts [list AV_PAD_NOMINAL_PITCH_AT $stage $actual]
    av_require {[string is integer -strict $actual] && $actual == $av(pad_pitch_target_dbu)} \
        "Pad nominal pitch changed during $stage"
}

proc av_track_table {tag} {
    global av
    report_tracks > [file join $av(out) tracks_${tag}.rpt]
    report_tracks -prefer_only > [file join $av(out) tracks_${tag}_preferred.rpt]
}

proc av_apply_track_policy {} {
    global av
    av_require {[llength $av(track_replacement)] == 2} "No independently frozen winner Pad track repair"
    lassign [lindex $av(track_replacement) 0] xlayer xaxis xcount xstart xstep
    lassign [lindex $av(track_replacement) 1] ylayer yaxis ycount ystart ystep
    av_require {$xlayer eq "Pad" && $ylayer eq "Pad" && $xaxis eq "X" && $yaxis eq "Y"
        && $xcount > 0 && $ycount > 0 && $xstep > 0 && $ystep > 0} "Invalid frozen Pad replacement"
    if {$av(track_variant) eq "restrict_unused_pad"} {
        delete_tracks -layer Pad
        av_require {[get_db layer:Pad .route_index] == 10} "The original Pad technology layer changed"
        puts [list AV_PAD_TRACK_RESTRICTION Pad generated_tracks_only]
        av_track_table corrected
        return
    }
    if {$av(innovus_release) eq "19.10"} {
        delete_tracks -layer Pad
        foreach track $av(track_replacement) {
            lassign $track layer axis count start step
            create_tracks -layer $layer -direction $axis -num $count -start $start -step $step
        }
        av_track_table corrected
        return
    }
    set preferred_offset [format %.3f [expr {$ystart-[lindex $av(core_box) 1]}]]
    set pattern [list Pad offset $preferred_offset width $av(pad_rule_width) pitch $ystep]
    add_tracks -mode replace -offsets [list Pad vert die_box $xstart] -pitches [list Pad vert $xstep] \
        -width_pitch_pattern $pattern
    puts [list AV_PAD_WIDTH_PITCH [get_db layer:Pad .wsp_offset] [get_db layer:Pad .wsp_pattern]]
    av_track_table corrected
}

proc av_cts_api_probe {} {
    global av
    av_require {[llength [info commands reset_clock_latency]] == 1} "Unsupported native source latency reset"
    if {$av(trim_power_ends)} {
        av_require {[llength [info commands edit_trim_routes]] == 1} "Unsupported M1 supply trim interface"
        puts "AV_PG_TRIM_INTERFACE_AVAILABLE"
        av_analysis_coverage [file join $av(out) coverage_api]
    }
    av_require {[av_setting_number cts_target_skew [get_time_unit]] == 1.0} "Unverified CTS time unit"
    av_require {[av_setting_number cts_target_max_capacitance [get_capacitance_unit]] == 1.0} "Unverified CTS capacitance unit"
    puts "AV_WINNER_CTS_API_BEGIN"
    av_set cts_target_max_transition_time 100ps
    av_set cts_target_skew 100ps
    av_set cts_max_fanout 32
    av_set cts_target_max_capacitance 10
    av_set cts_buffer_cells $av(cts_buffers)
    av_set cts_inverter_cells $av(cts_inverters)
    puts "AV_WINNER_CTS_API_COMPLETE"
}

proc av_restore_clock_source_latency {} {
    global av
    set clock [get_clocks primary]
    set root [get_ports clk]
    av_require {[sizeof_collection $clock] == 1 && [sizeof_collection $root] == 1} "Ambiguous physical clock source"
    set directory [file join $av(out) clock_source_latency]
    file mkdir $directory
    write_sdc -view AV_TT > [file join $directory before.sdc]
    # Remove the source-only assertion added by CCOpt on the exact root.
    reset_clock_latency -source -clock $clock $root
    set after [file join $directory after.sdc]
    write_sdc -view AV_TT > $after
    set stream [open $after RDONLY]
    set contents [read $stream]
    close $stream
    av_require {![regexp -line {^[ \t]*set_clock_latency[ \t]} $contents]} "Native clock latency assertion remains after the scoped reset"
    puts [list AV_CLOCK_SOURCE_LATENCY_RESTORED primary clk]
}

proc av_bind_supply_pins {} {
    connect_global_net DVDD -type pg_pin -pin_base_name VDD -inst *
    connect_global_net DVSS -type pg_pin -pin_base_name VSS -inst *
    connect_global_net DVDD -type tiehi
    connect_global_net DVSS -type tielo
}

proc av_replay_power_grid {} {
    global av
    puts "AV_WINNER_POWER_GRID_REPLAY_BEGIN"
    read_def $av(power_grid_def) -special_nets
    av_bind_supply_pins
    foreach direction {horiz vert} {
        check_tracks -layer Pad -direction $direction -grid $av(manufacturing_grid)
    }
    write_def [file join $av(out) power_grid.def] -routing
    check_drc -check_only special -out_file [file join $av(out) power_grid_geometry.rpt]
    puts "AV_WINNER_POWER_GRID_REPLAY_COMPLETE"
}

proc av_winner_semantics {stage} {
    global av
    set target [file join $av(out) semantics $stage]
    file mkdir $target
    report_clocks -view AV_TT > [file join $target clocks.rpt]
    report_clocks -uncertainty_table -view AV_TT > [file join $target clock_uncertainty.rpt]
    report_ports -view AV_TT > [file join $target ports.rpt]
    write_sdc -view AV_TT > [file join $target effective.sdc]
    set f [open [file join $target objects.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list units [get_time_unit] [get_capacitance_unit]]
    foreach port [get_db ports] {
        puts $f [list port [get_db $port .name]]
    }
    foreach clock [get_db clocks] {
        puts $f [list clock [get_db $clock .name] [get_db $clock .period]]
        set mode [get_db $clock .is_propagated]
        av_require {[string is boolean -strict $mode]} "Unknown actual clock propagation flag"
        puts $f [list propagation [expr {$mode ? "propagated" : "ideal"}]]
    }
    foreach pin [get_db insts .pins] {
        set base [file tail [get_db $pin .base_pin.name]]
        if {$base in {SETN RESETN}} {
            puts $f [list asynchronous_pin [get_db $pin .name] $base [get_db $pin .net.name]]
        }
    }
    close $f
}

proc av_extract_final {} {
    global av
    set target [file join $av(out) final_rc]
    file mkdir $target
    set design [get_db current_design]
    av_require {[get_db $design .is_detail_routed]} "Final RC requires an actual detailed-routed database"
    set corner [get_db rc_corners $av(rc_corner)]
    av_require {[llength $corner] == 1} "Missing bound final RC corner"
    set qrc [file normalize [get_db $corner .qrc_tech_file]]
    av_require {$qrc eq [file normalize $av(QRC)]} "Native RC corner uses another QRC file"
    av_set extract_rc_engine post_route
    av_set extract_rc_effort_level medium
    extract_rc
    av_require {[get_db $design .is_rc_extracted]} "Native database does not report final RC extraction"
    write_parasitics -spef_file [file join $target route.spef] -rc_corner $av(rc_corner) -cap_unit ff
    set files [glob -nocomplain -directory $target route.spef*]
    av_require {[llength $files] == 1} "Missing or ambiguous SPEF from the final RC database"
    set av(final_spef) [lindex $files 0]
    read_parasitics -rc_corner $av(rc_corner) $av(final_spef)
    set f [open [file join $target extraction.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list rc [get_db $design .name] AV_TT [get_db $corner .name] $qrc \
        [get_db $design .is_detail_routed] [get_db $design .is_rc_extracted] \
        [get_time_unit] [get_capacitance_unit] $av(final_spef) \
        [get_db extract_rc_engine] [get_db extract_rc_effort_level]]
    close $f
}

proc av_final_rc_readback {} {
    global av
    set target [file join $av(out) final_rc]
    report_annotated_parasitics -view AV_TT > [file join $target annotation_summary.rpt]
    set missing_switch [expr {$av(innovus_release) eq "19.10" ? "-not_annotated_nets" : "-list_not_annotated"}]
    set issue_args [list $missing_switch]
    if {$av(innovus_release) ne "19.10"} {lappend issue_args -broken_nets}
    report_annotated_parasitics -view AV_TT {*}$issue_args -max_missing 200000 > [file join $target unannotated.rpt]
    set f [open [file join $target nets.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list name is_power is_ground drivers loads is_clock wire_capacitance_max]
    foreach net [get_db nets] {
        puts $f [list [get_db $net .name] [get_db $net .is_power] [get_db $net .is_ground] \
            [get_db $net .num_drivers] [get_db $net .num_loads] [get_db $net .is_clock] \
            [get_db $net .wire_capacitance_max]]
    }
    close $f
}

proc av_analysis_coverage {directory} {
    file mkdir $directory
    set original [get_db timing_analysis_check_type]
    set simultaneous [get_db timing_enable_simultaneous_setup_hold_mode]
    av_require {$original in {setup hold} && [string is boolean -strict $simultaneous]} "Unknown native STA report mode"
    set f [open [file join $directory analysis_modes.tcllist] {WRONLY CREAT EXCL}]
    if {$simultaneous} {set_db timing_enable_simultaneous_setup_hold_mode false}
    set status [catch {
        foreach check {setup hold} {
            set_db timing_analysis_check_type $check
            av_require {[get_db timing_analysis_check_type] eq $check} "Native analysis check type did not select $check"
            puts $f [list $check [get_db timing_analysis_check_type] [get_time_unit]]
            set report [file join $directory analysis_coverage_${check}.rpt]
            report_analysis_coverage -view AV_TT -verbose {met violated untested} > $report
        }
    } message options]
    set_db timing_analysis_check_type $original
    if {$simultaneous} {set_db timing_enable_simultaneous_setup_hold_mode true}
    close $f
    if {$status} {return -options $options $message}
    av_require {[get_db timing_analysis_check_type] eq $original && [get_db timing_enable_simultaneous_setup_hold_mode] eq $simultaneous} "Native analysis mode was not restored"
}

proc av_final_timing {directory} {
    set f [open [file join $directory full_precision_wns.tcllist] {WRONLY CREAT EXCL}]
    foreach {check sense} {setup -late hold -early} {
        report_timing_summary -checks $check -views AV_TT > [file join $directory [format "%s_summary.rpt" $check]]
        set paths [report_timing -collection $sense -max_paths 1 -view AV_TT]
        av_require {[sizeof_collection $paths] == 1} "No exact worst path for $check"
        foreach_in_collection path $paths {
            set slack [get_property $path slack]
            av_require {[string is double -strict $slack]} "Missing full-precision slack for $check"
            puts $f [list $check [format %.17g $slack]]
        }
    }
    close $f
}

proc av_cts_sinks {path} {
    set f [open $path {WRONLY CREAT EXCL}]
    foreach inst [get_db insts] {
        if {[get_db $inst .base_cell.is_sequential] in {true 1}} {
            set sinks 0
            foreach pin [get_db $inst .pins] {
                if {[get_db $pin .is_clock] in {true 1}} {
                    incr sinks
                    set arrivals {}
                    foreach clk [get_db $pin .clocks] {lappend arrivals [get_db $clk .name]}
                    puts $f [list [get_db $pin .name] [get_db $inst .base_cell.name] $arrivals]
                }
            }
            av_require {$sinks > 0} "Native sequential cell has no typed clock pin"
        }
    }
    close $f
}

proc av_check_power {path} {
    check_connectivity -type special -check_pg_ports -error 100000 -warning 100000 -out_file $path
}

proc av_trim_power_ends {stage} {
    global av
    if {!$av(trim_power_ends)} {return}
    av_require {[llength [info commands edit_trim_routes]] == 1} "Unsupported M1 supply trim interface"
    set directory [file join $av(out) reports $stage]
    file mkdir $directory
    av_check_power [file join $directory pg_connectivity_before_trim.rpt]
    write_def [file join $directory before_pg_trim.def] -routing
    edit_trim_routes -nets {DVDD DVSS} -layers {M1}
    check_drc -check_only special -limit 100000 -out_file [file join $directory pg_geometry_after_trim.rpt]
    puts [list AV_PG_TRIM $stage M1 {DVDD DVSS}]
}

proc av_pg_inventory {directory} {
    set f [open [file join $directory pg_pins.tcllist] {WRONLY CREAT EXCL}]
    foreach inst [get_db insts] {
        foreach pin [get_db $inst .pg_pins] {
            puts $f [list [get_db $inst .name] [get_db $pin .name] \
                [get_db $pin .pg_base_pin.use] [get_db $pin .net.name]]
        }
    }
    close $f
}

proc av_final_identity {} {
    global av
    set paths [list postroute.v postroute_pg.v postroute.sdc postroute.def \
        final_rc/extraction.tcllist final_rc/nets.tcllist final_rc/annotation_summary.rpt \
        final_rc/unannotated.rpt reports/route/full_precision_wns.tcllist \
        reports/route/setup_summary.rpt reports/route/hold_summary.rpt]
    lappend paths [file join final_rc [file tail $av(final_spef)]]
    foreach tree {postroute.db reports/route semantics/route} {
        foreach path [av_regular_files [file join $av(out) $tree]] {
            set relative [string range $path [expr {[string length $av(out)]+1}] end]
            if {$relative ni $paths} {lappend paths $relative}
        }
    }
    set f [open [file join $av(out) final_state.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list native_state $av(plan_sha256) [get_db current_design .name] [clock seconds]]
    foreach path $paths {
        set abs [file join $av(out) $path]
        puts $f [list $path [file size $abs] [lindex [exec /usr/bin/sha256sum -- $abs] 0]]
    }
    close $f
}

proc av_regular_files {path} {
    switch -- [file type $path] {
        file {return [list $path]}
        link {return {}}
        directory {
            set result {}
            foreach child [lsort -unique [glob -nocomplain -directory $path * .*]] {
                if {[file tail $child] ni {. ..}} {
                    lappend result {*}[av_regular_files $child]
                }
            }
            return $result
        }
        default {error "Unsupported final output member $path"}
    }
}
