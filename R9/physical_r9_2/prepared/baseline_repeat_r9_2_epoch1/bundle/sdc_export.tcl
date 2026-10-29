# Proposed R9.2 compatibility interface. Local mock tests are not Innovus
# qualification. The retained 21.16 write_sdc reference documents an optional
# file_name and generation in the current directory when it is omitted; it
# does not document the default basename or guarantee stdout/Tcl-return SDC.
# Therefore call only write_sdc -view VIEW in a fresh empty owned directory,
# discover its actual file, and fail closed rather than guess a filename/flag.

namespace eval ::r9_2_sdc { variable sequence 0 }

proc ::r9_2_sdc::kind {path} {
    if {[catch {file lstat $path state} message options]} {
        set code [dict get $options -errorcode]
        if {[lindex $code 0] eq "POSIX" && [lindex $code 1] in {ENOENT ENOTDIR}} { return missing }
        return -options $options $message
    }
    return $state(type)
}

proc ::r9_2_sdc::no_link_directories {path} {
    if {[file pathtype $path] ne "absolute"} { set path [file join [pwd] $path] }
    set parts [file split $path]
    set current [lindex $parts 0]
    foreach part [lrange $parts 1 end] {
        if {$part eq "."} { continue }
        if {$part eq ".."} { set current [file dirname $current]; continue }
        set current [file join $current $part]
        set type [kind $current]
        if {$type ne "directory"} { error "SDC export directory is missing, non-directory or symlink: $current ($type)" }
    }
}

proc ::r9_2_sdc::within {root target} {
    set a [file split [file normalize $root]]
    set b [file split [file normalize $target]]
    if {[llength $b] <= [llength $a]} { return 0 }
    for {set i 0} {$i < [llength $a]} {incr i} {
        if {$::tcl_platform(platform) eq "windows"} {
            if {![string equal -nocase [lindex $a $i] [lindex $b $i]]} { return 0 }
        } elseif {[lindex $a $i] ne [lindex $b $i]} { return 0 }
    }
    return 1
}

proc ::r9_2_sdc::entries {directory} {
    no_link_directories $directory
    set found {}
    foreach path [glob -nocomplain -directory $directory -- * .*] {
        if {[file tail $path] in {. ..}} { continue }
        lappend found $path
    }
    return [lsort -unique $found]
}

proc ::r9_2_sdc::read_binary {path} {
    set channel [open $path rb]
    set code [catch {read $channel} data options]
    set closed [catch {close $channel} close_message close_options]
    if {$code} { return -options $options $data }
    if {$closed} { return -options $close_options $close_message }
    return $data
}

proc ::r9_2_sdc::substantive_commands {bytes} {
    set text [string map [list "\r\n" "\n" "\r" "\n"] $bytes]
    set commands {}
    foreach line [split $text "\n"] {
        # Inspect as data, never source or eval exported constraints.
        if {[regexp {^[ \t]*(?:::)?(create_clock|create_generated_clock|set_input_delay|set_output_delay|set_clock_uncertainty|set_clock_latency|set_load|set_max_transition|set_max_capacitance|set_max_fanout|set_false_path|set_multicycle_path|set_clock_groups|set_max_delay|set_min_delay)([ \t;]|$)} $line -> command]} {
            lappend commands $command
        }
    }
    set commands [lsort -unique $commands]
    # This fixed full-top flow always has a primary clock and I/O/timing
    # constraints. A header, log, set_units alone, or lone clock is insufficient.
    if {[lsearch -exact $commands create_clock] < 0 || [llength $commands] < 2} {
        error "Discovered output does not contain substantive project SDC constraints"
    }
    return $commands
}

proc ::r9_2_sdc::command_provenance {} {
    set command [uplevel #0 {namespace which -command write_sdc}]
    set value [dict create requested write_sdc resolved $command namespace {} is_proc 0 is_alias 0]
    if {$command eq ""} { return $value }
    dict set value namespace [namespace qualifiers $command]
    if {[llength [info procs $command]] == 1} {
        dict set value is_proc 1
        dict set value proc_arguments [info args $command]
        dict set value proc_body [info body $command]
    }
    if {![catch {interp alias {} $command} alias] && [llength $alias] > 0} {
        dict set value is_alias 1
        dict set value alias_target $alias
    }
    return $value
}

proc ::r9_2_sdc::write_evidence {directory value} {
    no_link_directories $directory
    set channel [open [file join $directory evidence.tcllist] {WRONLY CREAT EXCL}]
    fconfigure $channel -encoding utf-8 -translation lf
    set code [catch {puts $channel $value} message options]
    set closed [catch {close $channel} close_message close_options]
    if {$code} { return -options $options $message }
    if {$closed} { return -options $close_options $close_message }
}

# API: r9_2_export_sdc OWNED_OUTPUT_ROOT DECLARED_TARGET VIEW
# OWNED_OUTPUT_ROOT and the target parent must already exist, and every path
# component must be a real directory. No existing destination is overwritten.
# The return/evidence dict describes one export only, never physical sign-off.
proc r9_2_export_sdc {owned_root target view} {
    set original_cwd [pwd]
    ::r9_2_sdc::no_link_directories $owned_root
    if {[::r9_2_sdc::kind $owned_root] ne "directory"} { error "Owned SDC export root is not a real directory" }
    set owned_root [file normalize $owned_root]
    if {[file dirname $owned_root] eq $owned_root} { error "A filesystem root is not an owned SDC output directory" }
    variable ::r9_2_sdc::sequence
    set attempt [file join $owned_root .r9_2_sdc_export_[pid]_[clock clicks]_[incr sequence]]
    # The serial owner controls this root. A claim file reserves the unique
    # attempt name without allowing a pre-existing directory to be reused.
    set claim [open ${attempt}.claim {WRONLY CREAT EXCL}]
    close $claim
    if {[::r9_2_sdc::kind $attempt] ne "missing"} { error "SDC export attempt already exists: $attempt" }
    file mkdir $attempt
    set workspace [file join $attempt files]
    file mkdir $workspace
    set record [dict create schema r9_2_sdc_export_v1 status started owned_root $owned_root requested_target $target view $view original_cwd $original_cwd workspace $workspace attempt $attempt native_qualification_claim 0 interface omitted_filename_current_directory_discovery]
    set code [catch {
        if {$view eq "" || ![regexp {^[A-Za-z_][A-Za-z0-9_:.+-]*$} $view]} { error "Invalid declared SDC analysis view" }
        ::r9_2_sdc::no_link_directories [file dirname $target]
        if {![::r9_2_sdc::within $owned_root $target]} { error "Declared SDC target escapes owned output root" }
        if {[::r9_2_sdc::kind $target] ne "missing"} { error "Declared SDC destination already exists or is a symlink" }
        set target [file normalize $target]
        dict set record target $target
        if {[llength [::r9_2_sdc::entries $workspace]] != 0} { error "SDC export workspace is not fresh and empty" }
        set provenance [::r9_2_sdc::command_provenance]
        dict set record command_before $provenance
        set resolved [dict get $provenance resolved]
        if {$resolved eq ""} { error "write_sdc command is unavailable" }
        set invocation [list $resolved -view $view]
        dict set record invocation $invocation
        cd $workspace
        # No file-name argument, guessed flag, redirect or stdout assumption.
        set command_code [catch {uplevel #0 $invocation} command_result command_options]
        dict set record command_return_code $command_code
        dict set record command_return_value $command_result
        dict set record command_options $command_options
        dict set record command_after [::r9_2_sdc::command_provenance]
        if {$command_code} { error "write_sdc failed (Tcl code $command_code): $command_result" }
        cd $original_cwd
        set outputs [::r9_2_sdc::entries $workspace]
        dict set record discovered_outputs $outputs
        if {[llength $outputs] != 1} { error "Expected exactly one new write_sdc output, found [llength $outputs]" }
        set source [lindex $outputs 0]
        if {[::r9_2_sdc::kind $source] ne "file"} { error "write_sdc output is not a regular file (symlinks are forbidden)" }
        if {[file size $source] == 0} { error "write_sdc output is empty" }
        set bytes [::r9_2_sdc::read_binary $source]
        dict set record substantive_commands [::r9_2_sdc::substantive_commands $bytes]
        dict set record source $source
        dict set record source_bytes [file size $source]
        # Repeat path and exclusivity checks after the tool command returns.
        ::r9_2_sdc::no_link_directories [file dirname $target]
        if {[::r9_2_sdc::kind $target] ne "missing"} { error "SDC destination appeared during export; refusing overwrite" }
        set destination [open $target {WRONLY CREAT EXCL}]
        fconfigure $destination -translation binary -encoding binary
        set write_code [catch {puts -nonewline $destination $bytes} write_message write_options]
        set close_code [catch {close $destination} close_message close_options]
        if {$write_code} { return -options $write_options $write_message }
        if {$close_code} { return -options $close_options $close_message }
        if {[::r9_2_sdc::kind $target] ne "file" || [::r9_2_sdc::read_binary $target] ne $bytes ||
            [::r9_2_sdc::kind $source] ne "file" || [::r9_2_sdc::read_binary $source] ne $bytes} { error "Copied/source SDC readback differs" }
        dict set record status exported
    } message options]
    # This path executes on success, tool errors, validation errors and Tcl
    # exceptional returns. Retain the fresh workspace and its raw files.
    set restore_code [catch {cd $original_cwd} restore_message restore_options]
    dict set record cwd_restored [expr {!$restore_code}]
    if {$restore_code} {
        set code 1
        set message "Could not restore original cwd: $restore_message"
        set options $restore_options
    }
    if {$code} {
        dict set record status error
        dict set record error $message
        dict set record error_options $options
    }
    set evidence_code [catch {::r9_2_sdc::write_evidence $attempt $record} evidence_message evidence_options]
    if {$evidence_code} { error "SDC export evidence could not be retained at $attempt: $evidence_message; original result: $message" }
    puts [list R9_2_SDC_EXPORT status [dict get $record status] target $target evidence [file join $attempt evidence.tcllist]]
    if {$code} { return -options $options $message }
    return $record
}
