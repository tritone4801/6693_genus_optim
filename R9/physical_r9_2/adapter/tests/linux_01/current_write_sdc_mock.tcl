
proc ::mock_write {path text} {
    set c [open $path {WRONLY CREAT EXCL}]
    fconfigure $c -translation lf -encoding utf-8
    puts -nonewline $c $text
    close $c
}
proc ::mock_implementation {args} {
    incr ::calls
    set ::seen_args $args
    set ::seen_cwd [pwd]
    if {$args ne {-view R9_TT}} {error "wrong invocation arguments"}
    switch -- $::mode {
        no_file {return {}
        }
        return_only {return $::sdc}
        empty {::mock_write arbitrary_name.sdc {}}
        log_only {::mock_write arbitrary_name.sdc "INFO: exporting timing constraints\n"}
        comment_only {::mock_write arbitrary_name.sdc "# create_clock -period 1000 clk\n# set_input_delay 200 cs\n"}
        clock_only {::mock_write arbitrary_name.sdc "create_clock -period 1000 clk\n"}
        multiple {::mock_write first.sdc $::sdc;::mock_write second.sdc $::sdc}
        hidden_extra {::mock_write first.sdc $::sdc;::mock_write .unexpected {log}}
        directory {file mkdir not_a_file}
        output_link {::mock_write linked.sdc $::sdc;lappend ::mock_link_paths [file normalize linked.sdc]}
        error {::mock_write partial.sdc $::sdc;error "mock native command failure"}
        exceptional_return {return -code return -level 2 "unexpected nonlocal return"}
        destination_appears {::mock_write arbitrary_name.sdc $::sdc;::mock_write $::requested_target {existing user data}}
        changes_cwd {::mock_write unknown_basename.sdc $::sdc;cd ..}
        default {::mock_write unknown_basename.sdc $::sdc}
    }
    return {ordinary tool return value, not assumed to be SDC}
}
proc ::write_sdc {args} {::mock_implementation {*}$args}
# Only the lstat type response is mocked for selected generated paths.
rename ::file ::real_file
proc ::file {subcommand args} {
    if {$subcommand eq "lstat"} {
        set path [lindex $args 0]
        if {[lsearch -exact $::mock_link_paths [::real_file normalize $path]]>=0} {
            if {[llength $args]==2} {upvar 1 [lindex $args 1] out;array set out {type link size 1};return}
            return {type link size 1}
        }
        if {[llength $args]==2} {return [uplevel 1 [list ::real_file lstat {*}$args]]}
    }
    return [uplevel 1 [list ::real_file $subcommand {*}$args]]
}
