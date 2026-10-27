# Single bounded diagnostic on an in-memory restored tiny DB. No synthesis,
# netlist writing, baseline promotion or modification of the original DB.
proc ld_clean {x} {return [string map [list "\t" " " "\n" "\\n" "\r" ""] $x]}
proc ld_probe {name script} {
    global ld_file
    set code [catch {uplevel 1 $script} value]
    puts $ld_file "$name\t$code\t[ld_clean $value]"; flush $ld_file
    puts "LOAD_DIAG $name $code [ld_clean $value]"
    return [list $code $value]
}
foreach n {SHA_DB SHA_OUT} {if {![info exists ::env($n)]} {error "Missing $n"}}
file mkdir $::env(SHA_OUT)
cd $::env(SHA_OUT)
set ld_file [open load_diagnostic.tsv w]; puts $ld_file "query\tstatus\tvalue"
set ld_code [catch {
    set_db max_cpus_per_server 8
    read_db $::env(SHA_DB)
    foreach command {get_db get_attribute get_property set_load set_units write_sdc} {ld_probe help_$command [list help $command]}
    foreach attribute {ui_precision_capacitance enable_ui_precision capacitance_unit capacitance_per_unit cap_unit capacitance_precision} {ld_probe help_$attribute [list help $attribute]}
    set output [lindex [get_db [all_outputs]] 0]
    ld_probe object {get_db $output .name}
    ld_probe original {get_db $output .external_capacitance_max}
    ld_probe original_pin_cap {get_db $output .external_pin_cap}
    foreach attribute {ui_precision ui_precision_timing ui_precision_capacitance} {ld_probe precision_$attribute [list set_db $attribute 6]}
    ld_probe precision_enable {set_db enable_ui_precision true}
    ld_probe formatted {format %.12g [lindex [get_db $output .external_capacitance_max] 0]}
    foreach {unit literal} {fF 2.572712 pF 0.002572712 aF 2572.712} {
        set result [ld_probe input_units_$unit [list set_units -capacitance $unit]]
        if {[lindex $result 0]} {continue}
        ld_probe literal_$unit [list format %.17g $literal]
        ld_probe set_load_$unit [list set_load $literal $output]
        ld_probe readback_$unit [list get_db $output .external_capacitance_max]
        ld_probe pin_cap_$unit [list get_db $output .external_pin_cap]
        ld_probe format_$unit {format %.12g [lindex [get_db $output .external_capacitance_max] 0]}
    }
    ld_probe direct_set {set_db $output .external_capacitance_max {2.572712 2.572712}}
    ld_probe direct_read {get_db $output .external_capacitance_max}
    set_units -capacitance fF
    foreach value {2.512345 2.572712 3.141592} {
        ld_probe variation_set_$value [list set_load $value $output]
        ld_probe variation_read_$value [list get_db $output .external_capacitance_max]
    }
    ld_probe reference_pin_attributes {get_db [get_db lib_pins *INVx1_ASAP7_75t_L/A] .*}
    ld_probe design_attributes {get_db current_design .*}
    puts $ld_file "complete\t0\tdiagnostic_only"
} ld_error ld_options]
if {$ld_code} {puts stderr $ld_error; puts $ld_file "failed\t1\t[ld_clean $ld_error]"}
close $ld_file
if {$ld_code} {exit 3}
puts SHA_LOAD_DIAGNOSTIC_COMPLETE
exit 0
