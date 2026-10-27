# PROPOSED ONLY: not executed and not native qualification evidence.
# Root must supply one externally supervised <=120-second, <=8-core job.
# Required absolute env paths: SHA_ROOT, SHA_OUT, SHA_FIXTURE. SHA_FIXTURE is
# the exact retained asap7_discovery_002/native/discovery_fixture.v input,
# bound by the future request. This uses only an in-memory elaborated tiny
# control. It never runs synthesis or writes a netlist or design database.

proc pr_clean {value} {
    return [string map [list "\t" " " "\n" "\\n" "\r" ""] $value]
}
proc pr_finite {value} {
    return [expr {[string is double -strict $value] && $value == $value && abs($value) < Inf}]
}
proc pr_context {key value} {
    global pr_context_channel
    puts $pr_context_channel "$key\t[pr_clean $value]"
    flush $pr_context_channel
}

foreach name {SHA_ROOT SHA_OUT SHA_FIXTURE} {
    if {![info exists ::env($name)] || [file pathtype $::env($name)] ne "absolute"} {
        puts stderr "Required absolute path missing: $name"
        exit 2
    }
}
set pr_root [file normalize $::env(SHA_ROOT)]
set pr_out [file normalize $::env(SHA_OUT)]
set fixture [file normalize $::env(SHA_FIXTURE)]
if {![file readable $fixture]} {
    puts stderr "Retained tiny fixture is unreadable: $fixture"
    exit 2
}
file mkdir $pr_out
foreach name {precision_context.tsv precision_nominal_requested.tsv precision_representable_requested.tsv precision_readback_complete.txt} {
    if {[file exists [file join $pr_out $name]]} {
        puts stderr "Refusing to overwrite precision evidence: $name"
        exit 2
    }
}
set pr_context_channel [open [file join $pr_out precision_context.tsv] {WRONLY CREAT EXCL}]
puts $pr_context_channel "key\tvalue"
set pr_case_channel ""
set pr_code [catch {
    cd $pr_out
    pr_context role "proposed_readonly_tiny_numeric_diagnostic_not_SHA_measurement"
    pr_context fixture $fixture
    pr_context started_utc [clock seconds]
    pr_context tool_build [get_db program_version]
    set_db max_cpus_per_server 8
    pr_context allocated_tool_cores [get_db max_cpus_per_server]

    # This setting must precede every selected library/physical-view load.
    set_db change_cap_precision true
    set pr_precision_before [get_db change_cap_precision]
    pr_context change_cap_precision_before_library $pr_precision_before
    if {$pr_precision_before ne "true"} {
        error "Fine capacitance precision was not true before library load"
    }
    set_db ui_precision 6
    set_db ui_precision_timing 6
    set_db enable_ui_precision true

    set pr_base [file join $pr_root vendor tutorial_genus]
    set pr_libraries {}
    foreach name {asap7sc7p5t_AO_LVT_TT_nldm_211120.lib asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib asap7sc7p5t_OA_LVT_TT_nldm_211120.lib asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib} {
        lappend pr_libraries [file join $pr_base lib $name]
    }
    set pr_lefs [list [file join $pr_base techlef asap7_tech_4x_201209.lef]]
    foreach name {asap7sc7p5t_28_L_4x_220121a.lef asap7sc7p5t_28_R_4x_220121a.lef asap7sc7p5t_28_SL_4x_220121a.lef} {
        lappend pr_lefs [file join $pr_base lef scaled $name]
    }
    set pr_qrc [file join $pr_base qrc qrcTechFile_typ03_scaled4xV06]
    foreach path [concat $pr_libraries $pr_lefs [list $pr_qrc]] {
        if {![file readable $path]} {error "Selected technology input is unreadable: $path"}
    }
    set_db / .library $pr_libraries
    set_db lef_library $pr_lefs
    set_db qrc_tech_file $pr_qrc
    pr_context loaded_libraries [get_db library]
    pr_context loaded_lefs [get_db lef_library]
    pr_context loaded_qrc [get_db qrc_tech_file]
    set pr_precision_after [get_db change_cap_precision]
    pr_context change_cap_precision_after_library $pr_precision_after
    if {$pr_precision_after ne "true"} {
        error "Fine capacitance precision did not remain true after library load"
    }

    # Use the read_hdl form already exercised in the installed native flow.
    read_hdl $fixture
    elaborate sha_discovery
    set pr_design [get_db current_design]
    if {[get_db $pr_design .name] ne "sha_discovery"} {
        error "The retained tiny control did not elaborate as sha_discovery"
    }
    set_units -time ns -capacitance pF
    set pr_ports [get_db [all_outputs]]
    if {[llength $pr_ports] != 8} {
        error "Retained tiny control must have all eight q/comb output bits"
    }
    set pr_names {}
    foreach port $pr_ports {lappend pr_names [get_db $port .name]}
    if {[llength [lsort -unique $pr_names]] != 8} {
        error "Duplicate tiny output inventory"
    }
    pr_context output_ports $pr_names
    pr_context input_capacitance_unit pF
    pr_context native_getter_capacitance_unit fF
    pr_context unchanged_nominal_command_pF 0.002572712
    pr_context nearest_representable_command_pF 0.002573
    pr_context required_actual_each_rise_fall_fF 2.573
    pr_context official_fine_quantum_fF 0.001
    pr_context nominal_to_grid_residual_fF 0.000288

    set pr_all_passed 1
    foreach {pr_case pr_requested_pF} {nominal_requested 0.002572712 representable_requested 0.002573} {
        set pr_case_channel [open [file join $pr_out precision_${pr_case}.tsv] {WRONLY CREAT EXCL}]
        puts $pr_case_channel "case\trequested_command_pF\tport\traw_external_capacitance_max_fF\trise_fF\tfall_fF\tstatus"
        # Both values are actually applied, in this fixed order. In particular
        # the nominal case is not merely a label on the representable setter.
        set_load $pr_requested_pF [all_outputs]
        if {[get_db change_cap_precision] ne "true"} {
            error "Fine capacitance precision changed during $pr_case"
        }
        set pr_case_passed 1
        foreach port $pr_ports {
            set pr_name [get_db $port .name]
            set pr_raw [get_db $port .external_capacitance_max]
            set pr_rise "missing"
            set pr_fall "missing"
            set pr_status "failed_shape"
            if {[llength $pr_raw] == 2} {
                set pr_rise [lindex $pr_raw 0]
                set pr_fall [lindex $pr_raw 1]
                set pr_status "failed_value"
                # Exact equality to the one declared grid point; no epsilon,
                # relative tolerance or signed-slack policy is introduced.
                if {[pr_finite $pr_rise] && [pr_finite $pr_fall] && $pr_rise == 2.573 && $pr_fall == 2.573} {
                    set pr_status "pass"
                }
            }
            puts $pr_case_channel "$pr_case\t$pr_requested_pF\t[pr_clean $pr_name]\t[pr_clean $pr_raw]\t$pr_rise\t$pr_fall\t$pr_status"
            flush $pr_case_channel
            if {$pr_status ne "pass"} {set pr_case_passed 0}
        }
        if {$pr_case_passed} {
            puts $pr_case_channel END_NATIVE_TABLE
            pr_context case_$pr_case "pass_all_8_output_rise_fall_pairs_exact_2.573fF"
        } else {
            puts $pr_case_channel FAILED_NATIVE_TABLE
            pr_context case_$pr_case "failed_actual_getter_did_not_match_required_grid_point"
            set pr_all_passed 0
        }
        close $pr_case_channel
        set pr_case_channel ""
    }
    if {!$pr_all_passed} {
        error "At least one actual nominal/representable getter case failed; measurement remains blocked"
    }
    pr_context completed_utc [clock seconds]
    pr_context status "diagnostic_complete_not_measurement_qualified"
    puts $pr_context_channel END_NATIVE_TABLE
    close $pr_context_channel
    set pr_context_channel ""
    # This global marker is created only after both actual setters and all
    # sixteen output rise/fall pairs have passed, never on a partial result.
    set pr_done [open [file join $pr_out precision_readback_complete.txt] {WRONLY CREAT EXCL}]
    puts $pr_done SHA_PRECISION_READBACK_COMPLETE_DIAGNOSTIC_ONLY
    close $pr_done
} pr_error pr_options]
if {$pr_code} {
    if {$pr_case_channel ne ""} {catch {close $pr_case_channel}}
    if {$pr_context_channel ne ""} {
        catch {pr_context status failed_still_blocked}
        catch {pr_context failure $pr_error}
        catch {close $pr_context_channel}
    }
    puts stderr "SHA_PRECISION_READBACK_FAILED $pr_error"
    if {[dict exists $pr_options -errorinfo]} {puts stderr [dict get $pr_options -errorinfo]}
    exit 3
}
puts SHA_PRECISION_READBACK_COMPLETE_DIAGNOSTIC_ONLY
exit 0
