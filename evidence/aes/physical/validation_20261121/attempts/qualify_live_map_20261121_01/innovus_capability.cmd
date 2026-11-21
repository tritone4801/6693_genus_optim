#######################################################
#                                                     
#  Innovus Command Logging File                     
#  Created on Sat Nov 21 11:18:13 2026                
#                                                     
#######################################################

#@(#)CDS: Innovus v21.18-s099_1 (64bit) 07/18/2023 13:03 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: NanoRoute 21.18-s099_1 NR230707-1955/21_18-UB (database version 18.20.605) {superthreading v2.17}
#@(#)CDS: AAE 21.18-s017 (64bit) 07/18/2023 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: CTE 21.18-s022_1 () Jul 11 2023 23:10:24 ( )
#@(#)CDS: SYNTECH 21.18-s010_1 () Jul  5 2023 06:32:03 ( )
#@(#)CDS: CPE v21.18-s053
#@(#)CDS: IQuantus/TQuantus 21.1.1-s966 (64bit) Wed Mar 8 10:22:20 PST 2023 (Linux 3.10.0-693.el7.x86_64)

#@ source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/579efd5c701ecd5d7b29de654d5c99eadb667fc5/source/auto_vlsi_postlock/capability.tcl
#@ Begin verbose source (pre): source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/579efd5c701ecd5d7b29de654d5c99eadb667fc5/source/auto_vlsi_postlock/capability.tcl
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
if {[catch {av_capability} message options]} {...}
exit 0
