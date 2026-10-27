# Parameterized tiny native effort-stage probe.  Root launches one fresh Genus job with SHA_ROOT and
# SHA_OUT set to absolute project/unique-operation paths.  This is NOT a SHA256
# measurement or a qualified technology receipt.
proc sha_clean {value} { return [string map [list "\t" " " "\n" "\\n" "\r" ""] $value] }
proc sha_row {kind name status value} {
    global sha_channel
    puts $sha_channel "$kind\t[sha_clean $name]\t$status\t[sha_clean $value]"
    flush $sha_channel
    puts "SHA_DISCOVERY $kind $name $status [sha_clean $value]"
}
proc sha_probe {kind name script} {
    set code [catch {uplevel 1 $script} value]
    if {$code} { sha_row $kind $name unsupported $value } else { sha_row $kind $name ok $value }
    return [list $code $value]
}
proc sha_required {name script} {
    set result [uplevel 1 [list sha_probe required $name $script]]
    if {[lindex $result 0]} { error "Required discovery action failed: $name" }
    return [lindex $result 1]
}
if {![info exists ::env(SHA_ROOT)] || ![info exists ::env(SHA_OUT)]} {
    puts stderr "SHA_ROOT and SHA_OUT are required absolute paths"
    exit 2
}
set sha_root [file normalize $::env(SHA_ROOT)]
set sha_out [file normalize $::env(SHA_OUT)]
file mkdir $sha_out
if {[file exists [file join $sha_out discovery.tsv]]} { puts stderr "Refusing to overwrite discovery.tsv"; exit 2 }
foreach {variable default} {SHA_GENERIC medium SHA_MAP medium SHA_OPT medium} {
    if {![info exists ::env($variable)]} { set ::env($variable) $default }
}
set sha_channel [open [file join $sha_out discovery.tsv] w]
puts $sha_channel "kind\tname\tstatus\tvalue"
set sha_code [catch {
    cd $sha_out
    sha_row context project_root ok $sha_root
    sha_probe context hostname {exec hostname}
    sha_probe context tool_version {get_db program_version}
    sha_probe context tool_version_alt {get_db program_version_string}
    sha_required max_cpus {set_db max_cpus_per_server 8}
    foreach name {report_units get_units set_units report_timing report_qor report_design_rules report_area report_gates check_design write_do_lec} {
        sha_probe command_help $name [list help $name]
    }
    foreach name {time_unit capacitance_unit library_unit ui_precision ui_precision_timing enable_ui_precision interconnect_mode wireload_mode lef_library qrc_tech_file lp_insert_clock_gating retime syn_generic_effort syn_map_effort syn_opt_effort} {
        sha_probe attribute_help $name [list help $name]
        sha_probe before_load $name [list get_db $name]
    }
    set sha_vendor [file join $sha_root vendor tutorial_genus]
    set sha_libs {}
    foreach name {asap7sc7p5t_AO_LVT_TT_nldm_211120.lib asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib asap7sc7p5t_OA_LVT_TT_nldm_211120.lib asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib} {
        set path [file join $sha_vendor lib $name]
        if {![file readable $path]} { error "Unreadable selected Liberty: $path" }
        lappend sha_libs $path
    }
    set sha_lefs [list [file join $sha_vendor techlef asap7_tech_4x_201209.lef]]
    foreach name {asap7sc7p5t_28_L_4x_220121a.lef asap7sc7p5t_28_R_4x_220121a.lef asap7sc7p5t_28_SL_4x_220121a.lef} {
        lappend sha_lefs [file join $sha_vendor lef scaled $name]
    }
    set sha_qrc [file join $sha_vendor qrc qrcTechFile_typ03_scaled4xV06]
    foreach path [concat $sha_lefs [list $sha_qrc]] {
        if {![file readable $path]} { error "Unreadable selected physical view: $path" }
    }
    # These setters follow the exact locked tutorial's Genus Common UI syntax.
    sha_required library {set_db / .library $sha_libs}
    sha_required lef_library {set_db lef_library $sha_lefs}
    sha_required qrc_tech_file {set_db qrc_tech_file $sha_qrc}
    sha_required no_clock_gating {set_db lp_insert_clock_gating false}
    foreach name {library lef_library qrc_tech_file interconnect_mode wireload_mode max_cpus_per_server lp_insert_clock_gating} {
        sha_probe after_load $name [list get_db $name]
    }
    set fixture [open [file join $sha_out discovery_fixture.v] w]
    puts $fixture {module sha_discovery(input clk,input reset_n,input en,input [3:0] a,input [3:0] b,output reg [3:0] q,output [3:0] comb);
assign comb=(a ^ b) + 4'b0001;
always @(posedge clk or negedge reset_n) if (!reset_n) q<=4'b0000; else if(en) q<=a+b;
endmodule}
    close $fixture
    sha_required read_fixture {read_hdl [file join $sha_out discovery_fixture.v]}
    sha_required elaborate_fixture {elaborate sha_discovery}
    sha_probe fixed_transform retime {get_db current_design .retime}
    sha_probe fixed_transform set_retime_false {set_db [get_db current_design] .retime false}
    # Explicit input units are a probe, not an assertion about DB/report units.
    sha_required input_units_ns_pf {set_units -time ns -capacitance pF}
    sha_probe input_units get_units {get_units}
    sha_probe input_units report_units {report_units}
    sha_required clock_1ns {create_clock -name clk -period 1.0 -waveform {0 0.5} [get_ports clk]}
    sha_required clock_slew_20ps {set_clock_transition 0.020 [get_clocks clk]}
    sha_required input_slew_50ps {set_input_transition 0.050 [get_ports {a* b* en reset_n}]}
    sha_required input_max_200ps {set_input_delay -max -clock clk 0.200 [get_ports {a* b* en}]}
    sha_required input_min_0ps {set_input_delay -min -clock clk 0.0 [get_ports {a* b* en}]}
    sha_required output_max_200ps {set_output_delay -max -clock clk 0.200 [all_outputs]}
    sha_required output_min_0ps {set_output_delay -min -clock clk 0.0 [all_outputs]}
    sha_required probe_load_1ff {set_load 0.001 [all_outputs]}
    sha_probe limit project_slew_200ps {set_max_transition 0.200 [get_db current_design]}
    sha_probe readback clocks {get_db clocks}
    sha_probe readback clock_attributes {get_db [get_db clocks] .*}
    sha_probe readback port_attributes {get_db [get_db ports] .*}
    sha_probe readback libraries {get_db libs}
    sha_probe readback library_attributes {get_db [get_db libs] .*}
    sha_probe readback reference_cell {get_db lib_cells *INVx1_ASAP7_75t_L*}
    sha_probe readback reference_pin {get_db [get_db lib_cells *INVx1_ASAP7_75t_L*] .lib_pins}
    foreach attribute {syn_generic_effort syn_map_effort syn_opt_effort} {
        foreach value {low medium high extreme} {
            if {$value eq "extreme" && $attribute ne "syn_opt_effort"} { continue }
            sha_probe proposed_set "$attribute=$value" [list set_db $attribute $value]
            sha_probe proposed_readback "$attribute=$value" [list get_db $attribute]
        }
        switch $attribute {
            syn_generic_effort {set requested $::env(SHA_GENERIC)}
            syn_map_effort {set requested $::env(SHA_MAP)}
            syn_opt_effort {set requested $::env(SHA_OPT)}
        }
        sha_required "requested_$attribute" [list set_db $attribute $requested]
        sha_row requested_setting $attribute ok $requested
    }
    foreach stage {syn_generic syn_map syn_opt} {
        set started [clock milliseconds]
        sha_required stage_start_$stage [list get_db ${stage}_effort]
        sha_required stage_$stage [list $stage]
        sha_row stage_elapsed_ms $stage ok [expr {[clock milliseconds]-$started}]
    }
    foreach attribute {ui_precision ui_precision_timing ui_precision_capacitance} {
        sha_required precision_$attribute [list set_db $attribute 6]
    }
    sha_required precision_enable {set_db enable_ui_precision true}
    set scalars [open scalar_attributes.tsv w]
    puts $scalars "object\tattribute\tstatus\tvalue"
    set objects [concat [list [get_db current_design]] [get_db clocks] [get_db [all_outputs]] [list [lindex [get_db insts] 0]] [list [lindex [get_db lib_cells *INVx1_ASAP7_75t_L*] 0]] [list [lindex [get_db pins] 0]]]
    foreach object $objects {
        foreach attribute {name obj_type area cell_area lib_cell lib_cells lib_pin lib_pins library base_cell is_sequential is_latch is_flop is_hierarchical is_async is_clock is_data period max_transition max_capacitance max_fanout ideal_seq_async_pins input_slew_max_rise input_slew_max_fall external_capacitance_max capacitance_max_rise slew_max_rise is_clock_used_as_clock is_clock_used_as_data} {
            set code [catch {get_db $object .$attribute} value]
            puts $scalars "[sha_clean $object]\t$attribute\t$code\t[sha_clean $value]"
        }
    }
    close $scalars
    foreach command {all_registers all_fanin all_fanout report_timing_summary check_timing_intent} {
        sha_probe followup_help $command [list help $command]
    }
    foreach attribute {ideal_seq_async_pins area cell_area timing_analysis_check_type timing_analysis_type} {
        sha_probe followup_help $attribute [list help $attribute]
    }
    sha_probe followup external_delay_objects {get_db external_delays}
    foreach port [get_db [all_inputs]] {
        set delays [get_db $port .external_delays]
        foreach delay $delays {sha_probe external_delay_attributes $delay [list get_db $delay .*]}
    }
    foreach port [get_db [all_outputs]] {
        foreach delay [get_db $port .external_delays] {sha_probe external_delay_attributes $delay [list get_db $delay .*]}
    }
    sha_probe followup reset_fanout {get_db [all_fanout -from [get_ports reset_n] -flat -endpoints_only]}
    sha_probe followup async_register_pins {get_db [all_registers -async_pins]}
    sha_probe followup no_ideal_async {set_db [get_db current_design] .ideal_seq_async_pins false}
    set pin_values [open pin_values.tsv w]
    puts $pin_values "object\tattribute\tstatus\tvalue"
    foreach object [concat [get_db pins] [get_db ports]] {
        foreach attribute {slew_max_rise slew_max_fall capacitance_max_rise capacitance_max_fall max_transition max_capacitance max_fanout is_clock_used_as_clock is_clock_used_as_data is_async constant drivers lib_pins} {
            set code [catch {get_db $object .$attribute} value]
            puts $pin_values "[sha_clean $object]\t$attribute\t$code\t[sha_clean $value]"
        }
    }
    close $pin_values
    sha_probe followup reference_pin_attributes {get_db [get_db lib_cells *INVx1_ASAP7_75t_L*] .lib_pins .*}
    sha_probe report units_saved {report_units > discovery_units.rpt}
    sha_probe report logical_area {report_area -detail > discovery_area_detail.rpt}
    sha_required final_netlist {write_hdl > discovery_final.v}
    sha_probe artifact final_database {write_db discovery_final.db}
    sha_probe report area {report_area > discovery_area.rpt}
    sha_probe report timing {report_timing -max_paths 10 > discovery_timing.rpt}
    sha_probe report clocks {report_clocks > discovery_clocks.rpt}
    sha_probe report qor {report_qor > discovery_qor.rpt}
    sha_probe report gates {report_gates > discovery_gates.rpt}
    sha_probe report rules {report_design_rules > discovery_rules.rpt}
    sha_probe report checks {check_design -all > discovery_checks.rpt}
    sha_probe final pins {get_db pins}
    sha_probe final pin_attributes {get_db [get_db pins] .*}
    sha_probe final net_attributes {get_db [get_db nets] .*}
    sha_probe final design_attributes {get_db current_design .*}
    sha_probe timing signed_paths {report_timing -max_paths 1 -collection}
    set result [sha_probe timing path_collection {report_timing -max_paths 1 -collection}]
    if {![lindex $result 0] && [llength [lindex $result 1]]} {
        set path [lindex [lindex $result 1] 0]
        sha_probe timing path_attributes [list get_db $path .*]
        sha_probe timing signed_slack [list get_db $path .slack]
    }
    sha_row completion discovery complete "fixture only; not a qualified SHA256 measurement"
} sha_error sha_options]
if {$sha_code} {
    sha_row completion discovery failed $sha_error
    puts stderr "SHA_DISCOVERY_FAILED $sha_error"
    if {[dict exists $sha_options -errorinfo]} { puts stderr [dict get $sha_options -errorinfo] }
}
close $sha_channel
if {$sha_code} { exit 3 }
puts "SHA_EFFORT_PROBE_COMPLETE"
exit 0
