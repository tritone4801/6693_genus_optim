# Raw candidate probe only. Never emits MODEL_EXPORT_COMPLETE or qualified TSV.
# The admitted worker chooses a fresh owned CWD and provides the bound Tcl input
# declaration via SHA_MODEL_CANDIDATE_BINDING. No remote paths are guessed here.
proc mc_clean {x} {return [string map [list "\\" "\\\\" "\t" "\\t" "\n" "\\n" "\r" "\\r"] $x]}
proc mc_read {label script} {
    global mc_raw mc_failures
    set code [catch {uplevel 1 $script} value]
    puts $mc_raw "$label\t$code\t[mc_clean $value]"
    flush $mc_raw
    puts "CANDIDATE_READBACK $label code=$code value=$value"
    flush stdout
    if {$code} {lappend mc_failures $label}
    return $value
}
set mc_failures {}
set mc_raw ""
set mc_code [catch {
    if {![info exists ::env(SHA_MODEL_CANDIDATE_BINDING)]} {error "Explicit input binding required"}
    set mc_binding_path $::env(SHA_MODEL_CANDIDATE_BINDING)
    if {![file isfile $mc_binding_path] || ![file readable $mc_binding_path]} {error "Input binding is unreadable"}
    source $mc_binding_path
    if {![info exists ::model_candidate_binding]} {error "Binding dictionary missing"}
    set mc_binding $::model_candidate_binding
    if {[dict get $mc_binding schema] ne "asap7_candidate_runtime_binding_v2"} {error "Unknown runtime binding"}
    set mc_stage [dict get $mc_binding stage]
    if {$mc_stage ni {first_load repeat_stability tiny_qualification}} {error "Unknown candidate stage"}
    if {$mc_stage ne "first_load"} {
        # This receipt is a worker admission precondition, not independent proof.
        # The controller must verify its bound first evidence before rendering.
        foreach mc_key {first_operation_id first_validation_path first_validation_sha256} {
            if {[dict get $mc_binding $mc_key] eq ""} {error "Repeat lacks prior validation binding"}
        }
        set mc_first [dict get $mc_binding first_validation_path]
        if {![file isfile $mc_first] || ![file readable $mc_first]} {error "Repeat first-validation file is unavailable"}
    }
    foreach mc_name {candidate_readbacks.tsv current_ple.rpt raw_complete.txt} {
        if {[file exists $mc_name]} {error "Fresh output directory required: $mc_name exists"}
    }
    set mc_raw [open candidate_readbacks.tsv {WRONLY CREAT EXCL}]
    puts $mc_raw "name\tcode\tvalue"
    puts "CANDIDATE_STAGE $mc_stage"
    puts "CANDIDATE_REPEAT_PURPOSE repeat_stability_only_after_first_valid"
    set_db max_cpus_per_server 8
    set mc_version [mc_read tool_version {get_db program_version}]
    if {$mc_version ne [dict get $mc_binding tool_build]} {error "Unexpected actual Genus build: $mc_version"}
    mc_read max_cpus {get_db max_cpus_per_server}
    # Current Genus comref/general documents wildcard unsuppress_msg. Retain
    # all physical-input diagnostics instead of losing repeated LEF messages.
    unsuppress_msg PHYS-*
    set libs [dict get $mc_binding libraries]
    set lefs [dict get $mc_binding lefs]
    set qrc [dict get $mc_binding qrc]
    set ::env(SHA_MODEL_LAYER_MAP) [dict get $mc_binding layer_map]
    set mc_loader [dict get $mc_binding loading_script]
    if {![file isfile $mc_loader] || ![file readable $mc_loader]} {error "Common loader unavailable"}
    puts "CANDIDATE_DECLARED_TECHNOLOGY_ID [dict get $mc_binding technology_input_sha256]"
    puts "CANDIDATE_DECLARED_SETUP_ID [dict get $mc_binding model_setup_sha256]"
    source $mc_loader
    # Preserve the technology-only state, then create the design context that
    # report_ple requires. No native optimization occurs in load/repeat stages.
    mc_read pre_elaboration_layers {get_db layers}
    mc_read pre_elaboration_layer_attributes {get_db [get_db layers] .*}
    set mc_fixture [dict get $mc_binding tiny_source]
    set mc_top [dict get $mc_binding tiny_top]
    if {$mc_top ne "closure_ple_tiny"} {error "Unexpected bound tiny top"}
    if {![file isfile $mc_fixture] || ![file readable $mc_fixture]} {error "Bound tiny HDL is unavailable"}
    mc_read fixture_source {set mc_fixture}
    mc_read fixture_top {set mc_top}
    read_hdl $mc_fixture
    elaborate $mc_top
    set mc_design [mc_read current_design {get_db current_design}]
    if {$mc_design eq "" || $mc_design eq "no_value"} {error "Bound tiny design was not elaborated"}
    if {$mc_stage eq "tiny_qualification"} {
        # Separately admitted 600-second tiny stage, never a full-SHA result.
        # These units/constraints follow the archived working tiny flow.
        mc_read pre_synthesis_layers {get_db layers}
        mc_read pre_synthesis_layer_attributes {get_db [get_db layers] .*}
        mc_read pre_synthesis_report_ple {report_ple > pre_synthesis_ple.rpt}
        set_units -time ns -capacitance pF
        create_clock -name clk -period 1.0 -waveform {0 0.5} [get_ports clk]
        set_clock_transition 0.020 [get_clocks clk]
        set_input_transition 0.050 [get_ports {a* b* en reset_n}]
        set_input_delay -max -clock clk 0.200 [get_ports {a* b* en}]
        set_input_delay -min -clock clk 0.0 [get_ports {a* b* en}]
        set_output_delay -max -clock clk 0.200 [all_outputs]
        set_output_delay -min -clock clk 0.0 [all_outputs]
        set_load 0.002573 [all_outputs]
        set_max_transition 0.200 [get_db current_design]
        set_db syn_generic_effort medium
        set_db syn_map_effort medium
        set_db syn_opt_effort medium
        syn_generic
        syn_map
        syn_opt
        report_area > tiny_area.rpt
        report_timing > tiny_timing.rpt
        write_hdl > tiny_final.v
        write_sdc > tiny_final.sdc
    }
    foreach mc_attr {library lef_library qrc_tech_file extract_rc_lef_tech_file_map interconnect_mode shrink_factor scale_of_cap_per_unit_length scale_of_res_per_unit_length} {
        mc_read $mc_attr [list get_db $mc_attr]
    }
    set mc_layers [mc_read layers {get_db layers}]
    mc_read layer_attributes [list get_db $mc_layers .*]
    # pitch_x/pitch_y preserve the two-axis M2 and top-metal declarations.
    # These properties are visible in the historical Genus 21.16 actual dump.
    foreach mc_layer $mc_layers {
        foreach mc_attr {name cap_table_name direction width pitch pitch_x pitch_y type used utilization} {
            mc_read "layer/$mc_layer/$mc_attr" [list get_db $mc_layer .$mc_attr]
        }
    }
    # Native site dimensions remain in their documented micron coordinates.
    # Genus physical attributes define width, height, class, symmetry and size.
    set mc_sites [mc_read sites {get_db sites}]
    mc_read site_attributes [list get_db $mc_sites .*]
    if {[llength $mc_sites] == 0} {error "Loaded physical site inventory is empty"}
    foreach mc_site $mc_sites {
        foreach mc_attr {name class width height size symmetry} {
            mc_read "site/$mc_site/$mc_attr" [list get_db $mc_site .$mc_attr]
        }
    }
    mc_read report_ple {report_ple > current_ple.rpt}
    if {![file isfile current_ple.rpt] || [file size current_ple.rpt] == 0} {error "Raw PLE report absent/empty"}
    if {[llength $mc_failures]} {error "Native getter/report failures: $mc_failures"}
    puts $mc_raw END_RAW_TABLE
    close $mc_raw
    set mc_raw ""
    set mc_done [open raw_complete.txt {WRONLY CREAT EXCL}]
    puts $mc_done RAW_OBSERVATION_COMPLETE_NOT_QUALIFICATION
    close $mc_done
    puts CANDIDATE_RAW_COMPLETE_NOT_QUALIFICATION
} mc_why]
if {$mc_raw ne ""} {catch {close $mc_raw}}
if {$mc_code} {puts stderr "CANDIDATE_RAW_ERROR $mc_why"; exit 2}
exit 0
