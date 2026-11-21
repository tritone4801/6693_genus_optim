# Read the live qualified state before its native identity is sealed.
proc av_live_clock_report {stage} {
    global av
    set directory [file join $av(out) reports $stage]
    set primary [get_clocks primary]
    av_require {[sizeof_collection $primary] == 1} "Expected the single native primary clock"
    foreach {check sense} {setup late hold early} {
        report_clock_tree_structure -check_type $check -delay_type $sense -show_sinks -update_timing \
            -out_file [file join $directory clock_tree_${sense}.rpt]
    }
    set pins [all_registers -clock $primary -clock_pins]
    set out [open [file join $directory primary_sinks.tcllist] {WRONLY CREAT EXCL}]
    foreach_in_collection pin $pins {puts $out [list [get_object_name $pin]]}
    close $out
    puts [list AV_LIVE_CLOCK_REPORT $stage AV_TT primary [sizeof_collection $pins]]
}

proc av_live_congestion {} {
    global av
    set design [get_db current_design]
    av_require {[get_db $design .name] eq "aes" && [get_db $design .is_detail_routed]} "Expected detailed-routed AES"
    av_verify_pad_nominal_pitch live_congestion
    set target [file join $av(out) reports route nanoroute_gcells.rpt]
    eval_legacy [list dumpNanoCongestArea $target -all]
    av_require {[file isfile $target] && [file size $target] > 0} "Missing actual NanoRoute congestion map"
    puts [list AV_LIVE_NANOROUTE_MAP $av(plan_sha256) [lindex [exec /usr/bin/sha256sum -- $target] 0]]
}
