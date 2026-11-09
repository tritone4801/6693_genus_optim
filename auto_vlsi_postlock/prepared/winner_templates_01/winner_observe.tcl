# Winner physical readbacks. Database fields use the installed 21.16 DB schema.
proc av_layer_inventory {} {
    global av
    set fields {name type direction route_index cut_index pitch_x pitch_y offset_x offset_y width min_width min_spacing mfg_grid spacing_tables}
    set f [open [file join $av(out) routing_layers.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list object {*}$fields]
    foreach layer [get_db layers] {
        set row [list $layer]
        foreach attr $fields {lappend row [get_db $layer .$attr]}
        puts $f $row
    }
    close $f
}

proc av_track_table {tag} {
    global av
    report_tracks > [file join $av(out) tracks_${tag}.rpt]
    report_tracks -prefer_only > [file join $av(out) tracks_${tag}_preferred.rpt]
}

proc av_apply_track_policy {} {
    global av
    av_require {[llength $av(track_replacement)] > 0} "No independently frozen winner track repair"
    set pitches {}
    set offsets {}
    foreach row $av(track_replacement) {
        lassign $row layer direction count start step
        av_require {$count > 0 && $step > 0} "Invalid frozen track replacement"
        set coordinate [expr {$direction eq "X" ? "horiz" : "vert"}]
        lappend pitches $layer $coordinate $step
        lappend offsets $layer $coordinate die_box $start
    }
    # Incremental regeneration gives the router a technology-backed grid
    # override. Explicit DEF-style create_tracks did not change its import rule.
    add_tracks -mode replace -offsets $offsets -pitches $pitches
    av_track_table corrected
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
    extract_rc
    av_require {[get_db $design .is_rc_extracted]} "Native database does not report final RC extraction"
    write_parasitics -spef_file [file join $target route.spef] -rc_corner $av(rc_corner) -cap_unit ff
    set files [glob -nocomplain -directory $target route.spef*]
    av_require {[llength $files] == 1} "Missing or ambiguous SPEF from the final RC database"
    set av(final_spef) [lindex $files 0]
    read_parasitics -force -rc_corner $av(rc_corner) $av(final_spef)
    set f [open [file join $target extraction.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list rc [get_db $design .name] AV_TT [get_db $corner .name] $qrc \
        [get_db $design .is_detail_routed] [get_db $design .is_rc_extracted] \
        [get_time_unit] [get_capacitance_unit] $av(final_spef)]
    close $f
}

proc av_final_rc_readback {} {
    global av
    set target [file join $av(out) final_rc]
    report_annotated_parasitics -view AV_TT > [file join $target annotation_summary.rpt]
    report_annotated_parasitics -view AV_TT -list_not_annotated -max_missing 200000 > [file join $target unannotated.rpt]
    set f [open [file join $target nets.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list name is_power is_ground drivers loads is_clock wire_capacitance_max]
    foreach net [get_db nets] {
        puts $f [list [get_db $net .name] [get_db $net .is_power] [get_db $net .is_ground] \
            [get_db $net .num_drivers] [get_db $net .num_loads] [get_db $net .is_clock] \
            [get_db $net .wire_capacitance_max]]
    }
    close $f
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

proc av_cts_sinks {} {
    global av
    set f [open [file join $av(out) cts_sinks.tcllist] {WRONLY CREAT EXCL}]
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
    set f [open [file join $av(out) final_state.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list native_state $av(plan_sha256) [get_db current_design .name] [clock seconds]]
    foreach path $paths {
        set abs [file join $av(out) $path]
        puts $f [list $path [file size $abs] [lindex [exec /usr/bin/sha256sum -- $abs] 0]]
    }
    close $f
}
