# Native command/getter qualification only. No target RTL or quality result.
set_db max_cpus_per_server 2
if {[get_db max_cpus_per_server] != 2} {error "Two-CPU readback differs"}
set f [open $::env(AV_SETTINGS_TABLE) w]
puts $f "recipe\tgeneric\tmap\topt\tcpus"
foreach generic {medium high} {
    foreach map {medium high} {
        foreach opt {medium high extreme} {
            set_db syn_generic_effort $generic
            set_db syn_map_effort $map
            set_db syn_opt_effort $opt
            set actual_g [get_db syn_generic_effort]
            set actual_m [get_db syn_map_effort]
            set actual_o [get_db syn_opt_effort]
            if {$actual_g ne $generic || $actual_m ne $map || $actual_o ne $opt} {error "Requested effort is not retained"}
            set codes [dict create medium M high H extreme E]
            set recipe "[dict get $codes $generic][dict get $codes $map][dict get $codes $opt]"
            puts $f "$recipe\t$actual_g\t$actual_m\t$actual_o\t[get_db max_cpus_per_server]"
        }
    }
}
puts $f END_NATIVE_SETTINGS
close $f
puts AUTO_VLSI_SETTINGS_COMPLETE
exit
