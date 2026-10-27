# Common loader: sourced in the caller's scope, which supplies libs/lefs/qrc.
# Compatible with flow/synthesize.tcl's sm_load source hook.
# Required environment: SHA_MODEL_LAYER_MAP. No path or file defaults.
# This is a candidate, not a qualified model or a numerical RC override.
foreach mc_required {libs lefs qrc} {
    if {![info exists $mc_required]} {error "Missing ordered input variable: $mc_required"}
}
if {[llength $libs] != 5 || [llength $lefs] != 4 || [llength $qrc] != 1} {
    error "Candidate requires five Liberty, technology LEF plus L/R/SL LEFs, and one QRC"
}
set mc_inputs [concat $libs $lefs [list $qrc]]
if {[llength [lsort -unique $mc_inputs]] != 10} {error "Duplicate candidate input path"}
foreach mc_path $mc_inputs {
    if {![file isfile $mc_path] || ![file readable $mc_path]} {error "Unreadable candidate input: $mc_path"}
}
if {![info exists ::env(SHA_MODEL_LAYER_MAP)] || $::env(SHA_MODEL_LAYER_MAP) eq ""} {
    error "Explicit bound candidate layer map required"
}
set mc_map $::env(SHA_MODEL_LAYER_MAP)
if {![file isfile $mc_map] || ![file readable $mc_map]} {error "Unreadable candidate layer map"}
# Refuse an already-populated physical database: PHYS-605 requires map before QRC.
set mc_prior_qrc [get_db qrc_tech_file]
if {$mc_prior_qrc ni {{} no_value}} {error "Fresh process required; QRC already loaded"}
set_db / .library $libs
set_db lef_library $lefs
# Genus PHYS-604/605 establish this exact LEF -> map -> QRC sequence.
set_db extract_rc_lef_tech_file_map $mc_map
if {[get_db extract_rc_lef_tech_file_map] ne $mc_map} {error "Candidate map readback differs"}
set_db qrc_tech_file $qrc
if {[get_db library] ne $libs || [get_db lef_library] ne $lefs || [get_db qrc_tech_file] ne $qrc} {
    error "Candidate technology input readback/order differs"
}
if {[get_db interconnect_mode] ne "ple"} {error "Candidate requires actual PLE mode"}
# Preserve explicit default scaling. Do not compensate for a wrong layer map.
if {[get_db shrink_factor] ne "no_value"} {error "Unexpected shrink_factor; no geometric correction admitted"}
foreach mc_attr {scale_of_cap_per_unit_length scale_of_res_per_unit_length} {
    set mc_value [get_db $mc_attr]
    if {![string is double -strict $mc_value] || $mc_value != 1.0} {error "Unexpected $mc_attr: $mc_value"}
}
unset mc_required mc_inputs mc_path mc_map mc_prior_qrc mc_attr mc_value
