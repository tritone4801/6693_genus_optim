# Last targeted getter/precision query within the original diagnostic deadline.
proc lp {name script} {
    global lp_file
    set code [catch {uplevel 1 $script} value]
    set clean [string map [list "\t" " " "\n" "\\n" "\r" ""] $value]
    puts $lp_file "$name\t$code\t$clean"; flush $lp_file
    puts "LOAD_PRECISION $name $code $clean"
}
file mkdir $::env(SHA_OUT); cd $::env(SHA_OUT)
set lp_file [open load_precision.tsv w]; puts $lp_file "query\tstatus\tvalue"
set code [catch {
    set_db max_cpus_per_server 8
    read_db $::env(SHA_DB)
    set p [lindex [get_db [all_outputs]] 0]
    set mode [retrieve_mode [find_unique_design]]
    set_units -capacitance fF
    foreach flag {false true} {
        lp set_precision_$flag [list set_db change_cap_precision $flag]
        lp read_precision_$flag {get_db change_cap_precision}
        lp set_load_$flag {set_load 2.572712 $p}
        lp mode_raw_$flag {get_mode_attribute $mode external_pin_cap $p}
        lp legacy_raw_$flag {::legacy::get_attribute -quiet external_pin_cap $p}
        lp database_$flag {get_db $p .external_capacitance_max}
        lp computed_net_$flag {get_db $p .capacitance_max_rise}
    }
    puts $lp_file "complete\t0\tdiagnostic_only"
} error options]
if {$code} {puts stderr $error; puts $lp_file "failed\t1\t$error"}
close $lp_file
if {$code} {exit 3}
puts SHA_LOAD_PRECISION_DIAGNOSTIC_COMPLETE
exit 0
