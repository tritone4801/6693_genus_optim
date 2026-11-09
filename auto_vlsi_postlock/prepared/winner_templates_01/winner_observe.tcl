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
    foreach row $av(track_replacement) {
        lassign $row layer direction count start step
        av_require {$count > 0 && $step > 0} "Invalid frozen track replacement"
        delete_tracks -layer [list $layer] -direction $direction
        create_tracks -layer [list $layer] -direction $direction -num $count -start $start -step $step
    }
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
    }
    puts $f [list propagation [get_propagated_clock -clock {*}]]
    foreach pin [get_db pins] {
        set base [get_db $pin .base_pin.name]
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
    extract_rc
    write_parasitics -spef_file [file join $target route.spef] -rc_corner $av(rc_corner) -cap_unit ff
    report_annotated_parasitics -view AV_TT > [file join $target annotation_summary.rpt]
    report_annotated_parasitics -view AV_TT -list_not_annotated -max_missing 200000 > [file join $target unannotated.rpt]
}
