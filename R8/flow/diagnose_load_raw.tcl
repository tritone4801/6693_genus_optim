# Follow-up within the SAME persisted load-diagnosis window. No synthesis.
proc lr_clean {x} {return [string map [list "\t" " " "\n" "\\n" "\r" ""] $x]}
proc lr {name script} {
    global lr_file
    set code [catch {uplevel 1 $script} value]
    puts $lr_file "$name\t$code\t[lr_clean $value]"; flush $lr_file
    puts "LOAD_RAW $name $code [lr_clean $value]"
    return [list $code $value]
}
foreach n {SHA_DB SHA_OUT} {if {![info exists ::env($n)]} {error "Missing $n"}}
file mkdir $::env(SHA_OUT); cd $::env(SHA_OUT)
set lr_file [open load_raw.tsv w]; puts $lr_file "query\tstatus\tvalue"
set code [catch {
    set_db max_cpus_per_server 8
    read_db $::env(SHA_DB)
    set p [lindex [get_db [all_outputs]] 0]
    foreach attr {ui_precision ui_precision_timing ui_precision_capacitance} {set_db $attr 6}
    set_db enable_ui_precision true
    lr set_load_body {info body set_load}
    lr set_units_body {info body set_units}
    set_units -capacitance fF
    foreach value {1.0 2.572712} {
        lr set_$value [list set_load $value $p]
        lr plain_$value {get_db $p .external_capacitance_max}
        lr dbu_$value {get_db -dbu $p .external_capacitance_max}
        lr computed_$value {get_db -computed $p .external_capacitance_max}
        lr expr_$value {get_db -expr {[lindex $obj(.external_capacitance_max) 0] * 1000000.0} $p}
        lr foreach_$value {get_db -foreach {puts "RAW_FOREACH [format %.17g [lindex $obj(.external_capacitance_max) 0]]"} $p}
    }
    lr fast_load {set_load_fast 2.572712 $p}
    lr fast_dbu {get_db -dbu $p .external_capacitance_max}
    lr reference_dbu {get_db -dbu [get_db lib_pins *INVx1_ASAP7_75t_L/A] .capacitance}
    foreach pattern {*capacitance* *cap*unit* *precision*} {lr help_$pattern [list help $pattern]}
    puts $lr_file "complete\t0\tdiagnostic_only"
} error options]
if {$code} {puts stderr $error; puts $lr_file "failed\t1\t[lr_clean $error]"}
close $lr_file
if {$code} {exit 3}
puts SHA_LOAD_RAW_DIAGNOSTIC_COMPLETE
exit 0
