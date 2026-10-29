# Pure Tcl replay of the current twenty helper behaviors plus real POSIX
# filesystem cases. write_sdc remains mocked; this is not Innovus validation.
if {[llength $argv] != 4} {error "helper mock_source sdc_fixture fresh_test_root required"}
lassign $argv helper mock_source sdc_fixture test_root
set channel [open $sdc_fixture rb];set sdc [read $channel];close $channel
set original_cwd [pwd]
set passed 0;set failed 0;set results {}

proc check {expression message} {
    if {![uplevel 1 [list expr $expression]]} {error $message}
}
proc c {args} {global child;return [interp eval $child [list {*}$args]]}
proc script {body} {global child;return [interp eval $child $body]}
proc binary_read {path} {set f [open $path rb];set bytes [read $f];close $f;return $bytes}
proc export {mode {destination {}}} {
    global owned target
    if {$destination eq {}} {set destination $target}
    c set ::mode $mode
    return [c r9_2_export_sdc $owned $destination R9_TT]
}
proc evidence {} {
    global owned
    set files [glob -nocomplain -- [file join $owned .r9_2_sdc_export_* evidence.tcllist]]
    check {[llength $files] == 1} "Expected one retained evidence file"
    return [binary_read [lindex $files 0]]
}
proc failure {mode pattern {destination {}}} {
    global caller target
    set code [catch {export $mode $destination} message options]
    check {$code == 1} "Expected failure, got Tcl code $code"
    check {[regexp $pattern $message]} "Unexpected failure: $message"
    check {[c pwd] eq $caller} "Caller cwd was not restored"
    set record [evidence]
    check {[dict get $record status] eq "error"} "Failure evidence missing error status"
    check {[dict get $record cwd_restored] == 1} "Restoration not recorded"
    return $record
}
proc test {name body} {
    global passed failed results child base owned target caller helper mock_source sdc original_cwd test_root
    set base [file join $test_root $name]
    file mkdir $base
    set owned [file join $base output];file mkdir $owned
    set caller [file join $base caller];file mkdir $caller
    set target [file join $owned imported.sdc]
    set child [interp create]
    interp eval $child [list source $helper]
    foreach {key value} [list mode valid calls 0 sdc $sdc requested_target $target mock_link_paths {}] {c set ::$key $value}
    interp eval $child [list source $mock_source]
    c cd $caller
    set code [catch {uplevel #0 $body} message options]
    interp delete $child
    cd $original_cwd
    if {$code} {
        incr failed;lappend results [list $name failed]
        puts "LINUX_TEST_FAIL $name [list $message]"
        if {[dict exists $options -errorinfo]} {puts [dict get $options -errorinfo]}
    } else {incr passed;lappend results [list $name passed];puts "LINUX_TEST_PASS $name"}
}

test test_discovers_unknown_basename_without_filename_or_redirect {
    set result [export valid]
    check {[binary_read $target] eq $sdc} "Export bytes differ"
    check {[c set ::seen_args] eq {-view R9_TT}} "Filename or other undocumented argument supplied"
    check {[c pwd] eq $caller} "cwd not restored"
    check {[dict get $result status] eq "exported" && [dict get $result native_qualification_claim] == 0} "Incorrect export status"
    set source [dict get $result source]
    check {[file tail $source] eq "unknown_basename.sdc" && [file isfile $source]} "Output not discovered/preserved"
    check {[c set ::seen_cwd] eq [file dirname $source]} "Tool did not run in the fresh files directory"
    check {[file dirname $source] ne [file dirname $target]} "No isolated export directory"
    check {[dict get $result substantive_commands] eq {create_clock set_input_delay set_output_delay}} "Substantive command set mismatch"
    evidence
}
test test_proc_namespace_and_body_provenance_are_retained {
    set result [export valid]
    check {[dict get $result command_before resolved] eq "::write_sdc"} "Command namespace not captured"
    check {[dict get $result command_before is_proc] == 1} "Proc provenance missing"
    check {[string first mock_implementation [dict get $result command_before proc_body]] >= 0} "Proc body provenance missing"
    check {[dict get $result command_before] eq [dict get $result command_after]} "Command changed unexpectedly"
}
test test_alias_provenance_is_retained {
    script {rename ::write_sdc {};interp alias {} ::write_sdc {} ::mock_implementation}
    set result [export valid]
    check {[dict get $result command_before is_alias] == 1} "Alias provenance missing"
    check {[dict get $result command_before alias_target] eq {::mock_implementation}} "Alias target differs"
}
test test_nested_declared_target_is_supported {
    set destination [file join $owned reports place effective.sdc];file mkdir [file dirname $destination]
    export valid $destination
    check {[binary_read $destination] eq $sdc} "Nested export bytes differ"
}
test test_no_file_and_returned_sdc_text_are_rejected {
    foreach mode {no_file return_only} {
        set code [catch {export $mode} message]
        check {$code == 1 && [string first "exactly one" $message]>=0} "No-file result was accepted"
    }
    check {[c pwd] eq $caller && ![file exists $target]} "No-file result changed target/cwd"
    check {[llength [glob -nocomplain -- [file join $owned .r9_2_sdc_export_* evidence.tcllist]]] == 2} "Failed evidence not retained"
}
test test_multiple_outputs_are_rejected_and_preserved {
    set result [failure multiple {exactly one}]
    check {[llength [glob -- [file join [dict get $result workspace] *]]] == 2} "Multiple raw outputs not retained"
    check {![file exists $target]} "Multiple outputs reached destination"
}
test test_hidden_companion_output_is_not_ignored {failure hidden_extra {exactly one};check {![file exists $target]} "Hidden extra accepted"}
test test_empty_output_is_rejected {failure empty empty}
test test_logs_comments_and_clock_only_are_not_substantive_project_sdc {
    foreach mode {log_only comment_only clock_only} {
        set code [catch {export $mode} message]
        check {$code == 1 && [string first substantive $message]>=0} "Non-substantive output accepted"
    }
    check {[c pwd] eq $caller && ![file exists $target]} "Invalid content altered target/cwd"
}
test test_output_directory_is_rejected {failure directory {regular file}}
test test_mock_lstat_output_symlink_is_rejected {failure output_link {regular file}}
test test_mock_lstat_parent_symlink_is_rejected {
    set parent [file join $owned linked];file mkdir $parent;c set ::mock_link_paths [list $parent]
    failure valid symlink [file join $parent effective.sdc]
    check {[c set ::calls] == 0} "Tool invoked through mocked symlink parent"
}
test test_existing_destination_is_never_overwritten {
    c ::mock_write $target {original bytes}
    failure valid {already exists}
    check {[binary_read $target] eq {original bytes} && [c set ::calls] == 0} "Existing destination changed"
}
test test_destination_appearing_during_command_is_preserved {
    failure destination_appears {appeared during export}
    check {[binary_read $target] eq {existing user data}} "Appearing destination overwritten"
}
test test_target_escape_is_rejected_before_command {
    failure valid escapes [file join $base outside.sdc]
    check {[c set ::calls] == 0} "Tool invoked for escaped target"
}
test test_command_error_restores_cwd_and_retains_partial_output {
    set result [failure error {mock native command failure}]
    check {[dict get $result command_return_code] == 1} "Native error not recorded"
    check {[file isfile [file join [dict get $result workspace] partial.sdc]] && ![file exists $target]} "Partial raw output not retained or copied"
}
test test_nonlocal_tcl_return_fails_closed {failure exceptional_return {Tcl code 2};check {![file exists $target]} "Exceptional return copied output"}
test test_tool_cwd_change_does_not_escape_final_restore {
    set result [export changes_cwd]
    check {[dict get $result status] eq "exported" && [c pwd] eq $caller} "Tool cwd change not restored"
}
test test_missing_command_fails_closed {
    c rename ::write_sdc {};failure valid unavailable
    check {[c set ::calls] == 0} "Missing command somehow invoked"
}
test test_invalid_view_fails_before_command {
    set code [catch {c r9_2_export_sdc $owned $target {}} message]
    check {$code == 1 && [string first "Invalid declared" $message]>=0} "Invalid view accepted"
    check {[c set ::calls] == 0 && [c pwd] eq $caller} "Invalid view invoked tool or changed cwd"
}

# Additional Linux filesystem cases use actual symbolic links, with mock lstat
# injection disabled. Targets are inside this newly owned test case directory.
test linux_real_output_symlink_is_rejected {
    set sentinel [file join $base sentinel.sdc];c ::mock_write $sentinel $sdc
    c set ::sentinel $sentinel
    script {rename ::write_sdc {};proc ::write_sdc {args} {incr ::calls;::real_file link -symbolic linked.sdc $::sentinel}}
    set result [failure valid {regular file}]
    set link [file join [dict get $result workspace] linked.sdc]
    check {[file type $link] eq "link" && [binary_read $sentinel] eq $sdc && ![file exists $target]} "Real output symlink was followed/copied"
}
test linux_real_destination_symlink_is_rejected {
    set sentinel [file join $base sentinel.sdc];c ::mock_write $sentinel {sentinel user bytes}
    file link -symbolic $target $sentinel
    failure valid {already exists}
    check {[file type $target] eq "link" && [binary_read $sentinel] eq {sentinel user bytes} && [c set ::calls] == 0} "Real destination symlink was overwritten"
}
test linux_real_parent_symlink_is_rejected {
    set external [file join $base external_directory];file mkdir $external
    set link [file join $owned linked];file link -symbolic $link $external
    failure valid symlink [file join $link effective.sdc]
    check {[file type $link] eq "link" && [llength [glob -nocomplain -directory $external -- * .*]] <= 2 && [c set ::calls] == 0} "Real parent link escaped guard"
}
test linux_real_owned_root_symlink_is_rejected {
    set link [file join $base owned_alias];file link -symbolic $link $owned
    set code [catch {c r9_2_export_sdc $link [file join $link effective.sdc] R9_TT} message]
    check {$code == 1 && [string first symlink $message]>=0 && [c set ::calls] == 0 && [c pwd] eq $caller} "Owned-root link was accepted"
}
test linux_repeated_exports_keep_unique_empty_workspaces {
    set first [export valid]
    set second [export valid [file join $owned second.sdc]]
    check {[dict get $first workspace] ne [dict get $second workspace]} "Export workspace was reused"
    check {[binary_read $target] eq $sdc && [binary_read [file join $owned second.sdc]] eq $sdc} "Repeated export content mismatch"
    check {[llength [glob -nocomplain -- [file join $owned .r9_2_sdc_export_* evidence.tcllist]]] == 2} "Repeated evidence missing"
}
test linux_crlf_bytes_are_preserved {
    set crlf [string map [list "\n" "\r\n"] $sdc]
    c set ::sdc $crlf
    set result [export valid]
    check {[binary_read $target] eq $crlf && [binary_read [dict get $result source]] eq $crlf} "SDC byte copy normalized line endings"
}

puts "LINUX_MOCK_SUMMARY passed=$passed failed=$failed total=[expr {$passed+$failed}] tcl=[info patchlevel] platform=$::tcl_platform(platform) native_tools_launched=0"
puts [list LINUX_MOCK_RESULTS $results]
if {$failed} {exit 1}
