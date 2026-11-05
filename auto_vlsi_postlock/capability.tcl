# Finite native physical startup/command qualification, without a design import.
proc av_capability {} {
    foreach command {get_db set_db set_multi_cpu_usage get_multi_cpu_usage read_mmmc read_physical read_netlist init_design create_floorplan place_opt_design ccopt_design route_design write_sdc write_netlist} {
        if {[llength [info commands $command]] != 1} {error "Missing native physical command: $command"}
    }
    puts [list AV_PHYSICAL_PROGRAM [get_db program_name] [get_db program_version] [info nameofexecutable]]
    set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 2 -keep_license true
    set cpus [get_multi_cpu_usage -local_cpu]
    puts [list AV_PHYSICAL_CPU_GETTER $cpus]
    if {![string is integer -strict $cpus] || $cpus != 2} {error "Two native CPUs were not retained"}
    puts "AV_WRITE_SDC_HELP_BEGIN"
    write_sdc -help
    puts "AV_WRITE_SDC_HELP_END"
    puts "AV_PHYSICAL_CAPABILITY_COMPLETE"
}
if {[catch {av_capability} message options]} {
    puts stderr [list AV_PHYSICAL_CAPABILITY_ERROR $message]
    puts stderr [dict get $options -errorinfo]
    exit 1
}
exit 0
