#######################################################
#                                                     
#  Innovus Command Logging File                     
#  Created on Thu Oct 29 16:55:41 2026                
#                                                     
#######################################################

#@(#)CDS: Innovus v21.16-s078_1 (64bit) 12/07/2022 12:07 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: NanoRoute 21.16-s078_1 NR221206-1807/21_16-UB (database version 18.20.600) {superthreading v2.17}
#@(#)CDS: AAE 21.16-s035 (64bit) 12/07/2022 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: CTE 21.16-s024_1 () Dec  5 2022 05:41:45 ( )
#@(#)CDS: SYNTECH 21.16-s009_1 () Nov  9 2022 03:47:50 ( )
#@(#)CDS: CPE v21.16-s066
#@(#)CDS: IQuantus/TQuantus 21.1.1-s939 (64bit) Wed Nov 9 09:34:24 PST 2022 (Linux 3.10.0-693.el7.x86_64)

#@ source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/run.tcl
#@ Begin verbose source (pre): source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/run.tcl
set r9_bundle [file dirname [file normalize [info script]]]
#@ source [file join $r9_bundle inputs.tcl]
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/inputs.tcl (pre)
set r9_bundle [file dirname [info script]]
set r9(top) {sha256}
set r9(expected_version) {21.16-s078_1}
set r9(plan_sha256) {76e0612c71e1bbc7f1756f8485b0299ad07ed71b8d11fb736ba4020403749a62}
set r9(site) {asap7sc7p5t}
set r9(power_grid_mode) {original_rules_ring_stripe_core_pin_v1}
set r9(liberty_AO) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib.gz}
set r9(liberty_INVBUF) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib.gz}
set r9(liberty_OA) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib.gz}
set r9(liberty_SEQ) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib.gz}
set r9(liberty_SIMPLE) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib.gz}
set r9(technology_LEF) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/techlef_misc/asap7_tech_4x_201209.lef}
set r9(cell_LEF_L) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_L_4x_220121a.lef}
set r9(cell_LEF_R) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_R_4x_220121a.lef}
set r9(cell_LEF_SL) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_SL_4x_220121a.lef}
set r9(QRC) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/qrc/qrcTechFile_typ03_scaled4xV06}
set r9(libs) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib.gz}]
set r9(lefs) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/techlef_misc/asap7_tech_4x_201209.lef} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_L_4x_220121a.lef} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_R_4x_220121a.lef} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_SL_4x_220121a.lef}]
set r9(cts_buffers) [list {BUFx10_ASAP7_75t_L} {BUFx12_ASAP7_75t_L} {BUFx12f_ASAP7_75t_L} {BUFx16f_ASAP7_75t_L} {BUFx24_ASAP7_75t_L} {BUFx2_ASAP7_75t_L} {BUFx3_ASAP7_75t_L} {BUFx4_ASAP7_75t_L} {BUFx4f_ASAP7_75t_L} {BUFx5_ASAP7_75t_L} {BUFx6f_ASAP7_75t_L} {BUFx8_ASAP7_75t_L}]
set r9(cts_inverters) [list {CKINVDCx10_ASAP7_75t_L} {CKINVDCx11_ASAP7_75t_L} {CKINVDCx12_ASAP7_75t_L} {CKINVDCx14_ASAP7_75t_L} {CKINVDCx16_ASAP7_75t_L} {CKINVDCx20_ASAP7_75t_L} {CKINVDCx5p33_ASAP7_75t_L} {CKINVDCx6p67_ASAP7_75t_L} {CKINVDCx8_ASAP7_75t_L} {CKINVDCx9p33_ASAP7_75t_L}]
set r9(dont_use_cells) [list ]
set r9(die_box) [list 0 0 281.232 281.88]
set r9(io_box) [list 0 0 281.232 281.88]
set r9(core_box) [list 8.64 8.64 272.592 273.24]
set r9(pins) {}
lappend r9(pins) [list {clk} {M2} {0} {21.312}]
lappend r9(pins) [list {address[0]} {M2} {0} {33.84}]
lappend r9(pins) [list {address[4]} {M2} {0} {46.512}]
lappend r9(pins) [list {write_data[0]} {M2} {0} {59.04}]
lappend r9(pins) [list {write_data[4]} {M2} {0} {71.712}]
lappend r9(pins) [list {write_data[8]} {M2} {0} {84.24}]
lappend r9(pins) [list {write_data[12]} {M2} {0} {96.912}]
lappend r9(pins) [list {write_data[16]} {M2} {0} {109.44}]
lappend r9(pins) [list {write_data[20]} {M2} {0} {122.112}]
lappend r9(pins) [list {write_data[24]} {M2} {0} {134.64}]
lappend r9(pins) [list {write_data[28]} {M2} {0} {147.312}]
lappend r9(pins) [list {read_data[0]} {M2} {0} {159.84}]
lappend r9(pins) [list {read_data[4]} {M2} {0} {172.512}]
lappend r9(pins) [list {read_data[8]} {M2} {0} {185.04}]
lappend r9(pins) [list {read_data[12]} {M2} {0} {197.712}]
lappend r9(pins) [list {read_data[16]} {M2} {0} {210.24}]
lappend r9(pins) [list {read_data[20]} {M2} {0} {222.912}]
lappend r9(pins) [list {read_data[24]} {M2} {0} {235.44}]
lappend r9(pins) [list {read_data[28]} {M2} {0} {248.112}]
lappend r9(pins) [list {error} {M2} {0} {260.64}]
lappend r9(pins) [list {reset_n} {M3} {21.888} {281.88}]
lappend r9(pins) [list {address[1]} {M3} {34.992} {281.88}]
lappend r9(pins) [list {address[5]} {M3} {48.24} {281.88}]
lappend r9(pins) [list {write_data[1]} {M3} {61.488} {281.88}]
lappend r9(pins) [list {write_data[5]} {M3} {74.592} {281.88}]
lappend r9(pins) [list {write_data[9]} {M3} {87.84} {281.88}]
lappend r9(pins) [list {write_data[13]} {M3} {101.088} {281.88}]
lappend r9(pins) [list {write_data[17]} {M3} {114.192} {281.88}]
lappend r9(pins) [list {write_data[21]} {M3} {127.44} {281.88}]
lappend r9(pins) [list {write_data[25]} {M3} {140.544} {281.88}]
lappend r9(pins) [list {write_data[29]} {M3} {153.792} {281.88}]
lappend r9(pins) [list {read_data[1]} {M3} {167.04} {281.88}]
lappend r9(pins) [list {read_data[5]} {M3} {180.144} {281.88}]
lappend r9(pins) [list {read_data[9]} {M3} {193.392} {281.88}]
lappend r9(pins) [list {read_data[13]} {M3} {206.64} {281.88}]
lappend r9(pins) [list {read_data[17]} {M3} {219.744} {281.88}]
lappend r9(pins) [list {read_data[21]} {M3} {232.992} {281.88}]
lappend r9(pins) [list {read_data[25]} {M3} {246.24} {281.88}]
lappend r9(pins) [list {read_data[29]} {M3} {259.344} {281.88}]
lappend r9(pins) [list {cs} {M2} {281.232} {21.888}]
lappend r9(pins) [list {address[2]} {M2} {281.232} {35.136}]
lappend r9(pins) [list {address[6]} {M2} {281.232} {48.384}]
lappend r9(pins) [list {write_data[2]} {M2} {281.232} {61.632}]
lappend r9(pins) [list {write_data[6]} {M2} {281.232} {74.736}]
lappend r9(pins) [list {write_data[10]} {M2} {281.232} {87.984}]
lappend r9(pins) [list {write_data[14]} {M2} {281.232} {101.232}]
lappend r9(pins) [list {write_data[18]} {M2} {281.232} {114.48}]
lappend r9(pins) [list {write_data[22]} {M2} {281.232} {127.728}]
lappend r9(pins) [list {write_data[26]} {M2} {281.232} {140.976}]
lappend r9(pins) [list {write_data[30]} {M2} {281.232} {154.224}]
lappend r9(pins) [list {read_data[2]} {M2} {281.232} {167.472}]
lappend r9(pins) [list {read_data[6]} {M2} {281.232} {180.576}]
lappend r9(pins) [list {read_data[10]} {M2} {281.232} {193.824}]
lappend r9(pins) [list {read_data[14]} {M2} {281.232} {207.072}]
lappend r9(pins) [list {read_data[18]} {M2} {281.232} {220.32}]
lappend r9(pins) [list {read_data[22]} {M2} {281.232} {233.568}]
lappend r9(pins) [list {read_data[26]} {M2} {281.232} {246.816}]
lappend r9(pins) [list {read_data[30]} {M2} {281.232} {260.064}]
lappend r9(pins) [list {we} {M3} {21.888} {0}]
lappend r9(pins) [list {address[3]} {M3} {34.992} {0}]
lappend r9(pins) [list {address[7]} {M3} {48.24} {0}]
lappend r9(pins) [list {write_data[3]} {M3} {61.488} {0}]
lappend r9(pins) [list {write_data[7]} {M3} {74.592} {0}]
lappend r9(pins) [list {write_data[11]} {M3} {87.84} {0}]
lappend r9(pins) [list {write_data[15]} {M3} {101.088} {0}]
lappend r9(pins) [list {write_data[19]} {M3} {114.192} {0}]
lappend r9(pins) [list {write_data[23]} {M3} {127.44} {0}]
lappend r9(pins) [list {write_data[27]} {M3} {140.544} {0}]
lappend r9(pins) [list {write_data[31]} {M3} {153.792} {0}]
lappend r9(pins) [list {read_data[3]} {M3} {167.04} {0}]
lappend r9(pins) [list {read_data[7]} {M3} {180.144} {0}]
lappend r9(pins) [list {read_data[11]} {M3} {193.392} {0}]
lappend r9(pins) [list {read_data[15]} {M3} {206.64} {0}]
lappend r9(pins) [list {read_data[19]} {M3} {219.744} {0}]
lappend r9(pins) [list {read_data[23]} {M3} {232.992} {0}]
lappend r9(pins) [list {read_data[27]} {M3} {246.24} {0}]
lappend r9(pins) [list {read_data[31]} {M3} {259.344} {0}]
set r9(input_bindings) {}
set r9(mapped_netlist) [file join $r9_bundle inputs {mapped_netlist}]
lappend r9(input_bindings) [list $r9(mapped_netlist) {2a94561052aad88976a4e392b4ada0fe514b408124c4efb521d2929e867a0b3d} 1196485]
set r9(emitted_sdc) [file join $r9_bundle inputs {emitted_sdc}]
lappend r9(input_bindings) [list $r9(emitted_sdc) {bc2286425a599d7a62749063bbf764bf154a9a50cafff5cc30c62ecd430c6cbc} 259704]
set r9(main_contract) [file join $r9_bundle inputs {main_contract}]
lappend r9(input_bindings) [list $r9(main_contract) {905d1ec92a843fadb375f0f7f3e39ac68f346eb5da8206523a107a2cd0cf9322} 8523]
set r9(main_receipt) [file join $r9_bundle inputs {main_receipt}]
lappend r9(input_bindings) [list $r9(main_receipt) {38fa8cf1f229580d776c0822560f22b38d7833ad3e3fdcfb6557f58c8a1b0456} 8340]
set r9(main_selection_lock) [file join $r9_bundle inputs {main_selection_lock}]
lappend r9(input_bindings) [list $r9(main_selection_lock) {1d180b5589f58f084ad452759fa59e24e6e270658d08c42304bd363b7867871b} 354]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib.gz} {d71c2cbd8778e331c6dc12538648f37a9064781e8d5b339ac2a29e612dcc3a6a} 4274330]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib.gz} {91af942beed0a3ee641700f8d83c3dddea72df1d8b5b405ab4926d7e39f2f871} 69603]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib.gz} {fc057a5767eecb9bcf6ad9b2aff8caf3f8653e757a5e3babea38cbff509caee9} 3844312]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib.gz} {589bdb6a2d30f37695d91197dd51f23f81533791e1d58fcd0e7f9c2fee83b821} 249143]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib.gz} {dbdf280dc229085ece9eb188f4cc6562fcd860ef00601b2a76ff9b007f696708} 451970]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/techlef_misc/asap7_tech_4x_201209.lef} {b4827d6695a02d1110a269ccb6818e3f4330925ca01c7fcdf4069d25f479855e} 22318]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_L_4x_220121a.lef} {345483307799712942ba9c40c856707ab2247ca95ffc9e1321b77db1fcab4af7} 388399]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_R_4x_220121a.lef} {2b54ea5b087ee7cbfa003446d8ac7d5761e68511221bb9e2b1b3b4d49137dfe6} 388399]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_SL_4x_220121a.lef} {fbd51cce79384ea312e047a1fe89edd45f2c26c9db7bbc9361bd1e9e7a5e839b} 389035]
lappend r9(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/qrc/qrcTechFile_typ03_scaled4xV06} {e72a2ae01c97013cb9c385d36e242cd714479d82d8ebb3662692a9d2bc97a9cb} 67737346]
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/inputs.tcl
#@ source [file join $r9_bundle sdc_export.tcl]
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/sdc_export.tcl (pre)
namespace eval ::r9_2_sdc { variable sequence 0 }
proc ::r9_2_sdc::kind {path} {
    if {[catch {file lstat $path state} message options]} {
        set code [dict get $options -errorcode]
        if {[lindex $code 0] eq "POSIX" && [lindex $code 1] in {ENOENT ENOTDIR}} { return missing }
        return -options $options $message
    }
    return $state(type)
}
proc ::r9_2_sdc::no_link_directories {path} {
    if {[file pathtype $path] ne "absolute"} { set path [file join [pwd] $path] }
    set parts [file split $path]
    set current [lindex $parts 0]
    foreach part [lrange $parts 1 end] {
        if {$part eq "."} { continue }
        if {$part eq ".."} { set current [file dirname $current]; continue }
        set current [file join $current $part]
        set type [kind $current]
        if {$type ne "directory"} { error "SDC export directory is missing, non-directory or symlink: $current ($type)" }
    }
}
proc ::r9_2_sdc::within {root target} {
    set a [file split [file normalize $root]]
    set b [file split [file normalize $target]]
    if {[llength $b] <= [llength $a]} { return 0 }
    for {set i 0} {$i < [llength $a]} {incr i} {
        if {$::tcl_platform(platform) eq "windows"} {
            if {![string equal -nocase [lindex $a $i] [lindex $b $i]]} { return 0 }
        } elseif {[lindex $a $i] ne [lindex $b $i]} { return 0 }
    }
    return 1
}
proc ::r9_2_sdc::entries {directory} {
    no_link_directories $directory
    set found {}
    foreach path [glob -nocomplain -directory $directory -- * .*] {
        if {[file tail $path] in {. ..}} { continue }
        lappend found $path
    }
    return [lsort -unique $found]
}
proc ::r9_2_sdc::read_binary {path} {
    set channel [open $path rb]
    set code [catch {read $channel} data options]
    set closed [catch {close $channel} close_message close_options]
    if {$code} { return -options $options $data }
    if {$closed} { return -options $close_options $close_message }
    return $data
}
proc ::r9_2_sdc::substantive_commands {bytes} {
    set text [string map [list "\r\n" "\n" "\r" "\n"] $bytes]
    set commands {}
    foreach line [split $text "\n"] {
        # Inspect as data, never source or eval exported constraints.
        if {[regexp {^[ \t]*(?:::)?(create_clock|create_generated_clock|set_input_delay|set_output_delay|set_clock_uncertainty|set_clock_latency|set_load|set_max_transition|set_max_capacitance|set_max_fanout|set_false_path|set_multicycle_path|set_clock_groups|set_max_delay|set_min_delay)([ \t;]|$)} $line -> command]} {
            lappend commands $command
        }
    }
    set commands [lsort -unique $commands]
    # This fixed full-top flow always has a primary clock and I/O/timing
    # constraints. A header, log, set_units alone, or lone clock is insufficient.
    if {[lsearch -exact $commands create_clock] < 0 || [llength $commands] < 2} {
        error "Discovered output does not contain substantive project SDC constraints"
    }
    return $commands
}
proc ::r9_2_sdc::command_provenance {} {
    set command [uplevel #0 {namespace which -command write_sdc}]
    set value [dict create requested write_sdc resolved $command namespace {} is_proc 0 is_alias 0]
    if {$command eq ""} { return $value }
    dict set value namespace [namespace qualifiers $command]
    if {[llength [info procs $command]] == 1} {
        dict set value is_proc 1
        dict set value proc_arguments [info args $command]
        dict set value proc_body [info body $command]
    }
    if {![catch {interp alias {} $command} alias] && [llength $alias] > 0} {
        dict set value is_alias 1
        dict set value alias_target $alias
    }
    return $value
}
proc ::r9_2_sdc::write_evidence {directory value} {
    no_link_directories $directory
    set channel [open [file join $directory evidence.tcllist] {WRONLY CREAT EXCL}]
    fconfigure $channel -encoding utf-8 -translation lf
    set code [catch {puts $channel $value} message options]
    set closed [catch {close $channel} close_message close_options]
    if {$code} { return -options $options $message }
    if {$closed} { return -options $close_options $close_message }
}
proc r9_2_export_sdc {owned_root target view} {
    set original_cwd [pwd]
    ::r9_2_sdc::no_link_directories $owned_root
    if {[::r9_2_sdc::kind $owned_root] ne "directory"} { error "Owned SDC export root is not a real directory" }
    set owned_root [file normalize $owned_root]
    if {[file dirname $owned_root] eq $owned_root} { error "A filesystem root is not an owned SDC output directory" }
    variable ::r9_2_sdc::sequence
    set attempt [file join $owned_root .r9_2_sdc_export_[pid]_[clock clicks]_[incr sequence]]
    # The serial owner controls this root. A claim file reserves the unique
    # attempt name without allowing a pre-existing directory to be reused.
    set claim [open ${attempt}.claim {WRONLY CREAT EXCL}]
    close $claim
    if {[::r9_2_sdc::kind $attempt] ne "missing"} { error "SDC export attempt already exists: $attempt" }
    file mkdir $attempt
    set workspace [file join $attempt files]
    file mkdir $workspace
    set record [dict create schema r9_2_sdc_export_v1 status started owned_root $owned_root requested_target $target view $view original_cwd $original_cwd workspace $workspace attempt $attempt native_qualification_claim 0 interface omitted_filename_current_directory_discovery]
    set code [catch {
        if {$view eq "" || ![regexp {^[A-Za-z_][A-Za-z0-9_:.+-]*$} $view]} { error "Invalid declared SDC analysis view" }
        ::r9_2_sdc::no_link_directories [file dirname $target]
        if {![::r9_2_sdc::within $owned_root $target]} { error "Declared SDC target escapes owned output root" }
        if {[::r9_2_sdc::kind $target] ne "missing"} { error "Declared SDC destination already exists or is a symlink" }
        set target [file normalize $target]
        dict set record target $target
        if {[llength [::r9_2_sdc::entries $workspace]] != 0} { error "SDC export workspace is not fresh and empty" }
        set provenance [::r9_2_sdc::command_provenance]
        dict set record command_before $provenance
        set resolved [dict get $provenance resolved]
        if {$resolved eq ""} { error "write_sdc command is unavailable" }
        set invocation [list $resolved -view $view]
        dict set record invocation $invocation
        cd $workspace
        # No file-name argument, guessed flag, redirect or stdout assumption.
        set command_code [catch {uplevel #0 $invocation} command_result command_options]
        dict set record command_return_code $command_code
        dict set record command_return_value $command_result
        dict set record command_options $command_options
        dict set record command_after [::r9_2_sdc::command_provenance]
        if {$command_code} { error "write_sdc failed (Tcl code $command_code): $command_result" }
        cd $original_cwd
        set outputs [::r9_2_sdc::entries $workspace]
        dict set record discovered_outputs $outputs
        if {[llength $outputs] != 1} { error "Expected exactly one new write_sdc output, found [llength $outputs]" }
        set source [lindex $outputs 0]
        if {[::r9_2_sdc::kind $source] ne "file"} { error "write_sdc output is not a regular file (symlinks are forbidden)" }
        if {[file size $source] == 0} { error "write_sdc output is empty" }
        set bytes [::r9_2_sdc::read_binary $source]
        dict set record substantive_commands [::r9_2_sdc::substantive_commands $bytes]
        dict set record source $source
        dict set record source_bytes [file size $source]
        # Repeat path and exclusivity checks after the tool command returns.
        ::r9_2_sdc::no_link_directories [file dirname $target]
        if {[::r9_2_sdc::kind $target] ne "missing"} { error "SDC destination appeared during export; refusing overwrite" }
        set destination [open $target {WRONLY CREAT EXCL}]
        fconfigure $destination -translation binary -encoding binary
        set write_code [catch {puts -nonewline $destination $bytes} write_message write_options]
        set close_code [catch {close $destination} close_message close_options]
        if {$write_code} { return -options $write_options $write_message }
        if {$close_code} { return -options $close_options $close_message }
        if {[::r9_2_sdc::kind $target] ne "file" || [::r9_2_sdc::read_binary $target] ne $bytes ||
            [::r9_2_sdc::kind $source] ne "file" || [::r9_2_sdc::read_binary $source] ne $bytes} { error "Copied/source SDC readback differs" }
        dict set record status exported
    } message options]
    # This path executes on success, tool errors, validation errors and Tcl
    # exceptional returns. Retain the fresh workspace and its raw files.
    set restore_code [catch {cd $original_cwd} restore_message restore_options]
    dict set record cwd_restored [expr {!$restore_code}]
    if {$restore_code} {
        set code 1
        set message "Could not restore original cwd: $restore_message"
        set options $restore_options
    }
    if {$code} {
        dict set record status error
        dict set record error $message
        dict set record error_options $options
    }
    set evidence_code [catch {::r9_2_sdc::write_evidence $attempt $record} evidence_message evidence_options]
    if {$evidence_code} { error "SDC export evidence could not be retained at $attempt: $evidence_message; original result: $message" }
    puts [list R9_2_SDC_EXPORT status [dict get $record status] target $target evidence [file join $attempt evidence.tcllist]]
    if {$code} { return -options $options $message }
    return $record
}
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/sdc_export.tcl
proc r9_require {condition message} {
    if {![uplevel 1 [list expr $condition]]} {error $message}
}
proc r9_file_binding {path expected_sha expected_bytes} {
    r9_require {[file isfile $path] && [file size $path] == $expected_bytes} "Input size/file mismatch: $path"
    set actual [lindex [exec /usr/bin/sha256sum -- $path] 0]
    r9_require {$actual eq $expected_sha} "Input content changed: $path"
}
proc r9_setting_number {attribute value} {
    r9_require {[regexp {^([-+0-9.eE]+)([A-Za-z]*)$} $value -> number unit]} "Nonnumeric setting readback: $attribute $value"
    set unit [string tolower $unit]
    set scales [dict create {} 1]
    if {$attribute in {cts_target_max_transition_time cts_target_skew}} {set scales [dict create {} 1 ps 1 ns 1000 fs 0.001]}
    if {$attribute eq "cts_target_max_capacitance"} {set scales [dict create {} 1 ff 1 pf 1000 f 1e15]}
    r9_require {[dict exists $scales $unit]} "Unsupported setting unit: $attribute $unit"
    return [expr {double($number)*[dict get $scales $unit]}]
}
proc r9_set {attribute value} {
    set_db $attribute $value
    set actual [get_db $attribute]
    puts [list R9_SETTING $attribute requested $value actual $actual]
    if {$value in {true false}} {
        r9_require {[string is boolean -strict $actual]} "Unknown boolean readback: $attribute"
        r9_require {($value ? 1 : 0) == ($actual ? 1 : 0)} "Setting was not applied: $attribute"
    } elseif {[regexp {^[-+0-9.]} $value]} {
        set wanted [r9_setting_number $attribute $value]
        set observed [r9_setting_number $attribute $actual]
        r9_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "Numeric setting was not applied: $attribute"
    } else {
        r9_require {[list {*}$actual] eq [list {*}$value]} "Enum/list setting was not applied: $attribute"
    }
}
proc r9_flat {value} {
    while {[llength $value] == 1 && [llength [lindex $value 0]] > 1} {set value [lindex $value 0]}
    return $value
}
proc r9_same_rect {actual expected} {
    set actual [r9_flat $actual]
    r9_require {[llength $actual] == 4} "Missing rectangle readback"
    foreach x $actual y $expected {
        r9_require {abs($x-$y) < 0.000001} "Fixed geometry changed: $actual versus $expected"
    }
}
proc r9_geometry {} {
    global r9
    r9_same_rect [get_db current_design .bbox] $r9(die_box)
    r9_same_rect [get_db current_design .core_bbox] $r9(core_box)
    set observed [dict create]
    foreach p [get_db ports] {
        dict set observed [get_db $p .name] $p
    }
    r9_require {[dict size $observed] == 77} "Full top public pin set changed"
    foreach pin $r9(pins) {
        lassign $pin name layer x y
        r9_require {[dict exists $observed $name]} "Missing public pin: $name"
        set p [dict get $observed $name]
        set xy [r9_flat [get_db $p .location]]
        r9_require {[llength $xy] == 2} "No pin location: $name"
        r9_require {abs([lindex $xy 0]-$x) < 0.000001 && abs([lindex $xy 1]-$y) < 0.000001} "Fixed pin moved: $name"
        r9_require {[get_db $p .place_status] eq "fixed"} "Pin no longer fixed: $name"
        r9_require {[get_db $p .layer.name] eq $layer} "Pin layer changed: $name"
    }
}
proc r9_stage {stage body} {
    global r9 env
    r9_require {[clock seconds] < $env(R9_PHYSICAL_EXECUTION_DEADLINE)} "Execution deadline reached before $stage"
    puts [list R9_STAGE_BEGIN $stage [clock seconds]]
    uplevel 1 $body
    foreach binding $r9(input_bindings) {r9_file_binding {*}$binding}
    puts [list R9_STAGE_END $stage [clock seconds]]
}
proc r9_connect_power {} {
    route_special -nets {DVDD DVSS} -connect {core_pin floating_stripe} -allow_jogging 1 -allow_layer_change 1 -core_pin_target {ring stripe} -floating_stripe_target {ring stripe followpin} -crossover_via_layer_range {M1 M7} -target_via_layer_range {M1 M7}
}
proc r9_reports {stage timing_stage} {
    global r9
    set directory [file join $r9(out) reports $stage]
    file mkdir $directory
    # Checks emit raw evidence; a completed command does not mean zero violations.
    check_timing -verbose > [file join $directory timing_coverage.rpt]
    report_analysis_coverage -view R9_TT -verbose {met violated untested} > [file join $directory analysis_coverage.rpt]
    report_clocks -view R9_TT > [file join $directory clocks.rpt]
    report_clocks -uncertainty_table -view R9_TT > [file join $directory clock_uncertainty.rpt]
    report_ports -view R9_TT > [file join $directory ports.rpt]
    report_design -view R9_TT > [file join $directory operating_conditions.rpt]
    report_constraint -all_violators -view R9_TT > [file join $directory constraints.rpt]
    foreach violation {max_transition max_capacitance max_fanout} {
        report_constraint -all_violators -drv_violation_type $violation -view R9_TT > [file join $directory $violation.rpt]
        report_constraint -drv_violation_type $violation -view R9_TT > [file join $directory ${violation}_all.rpt]
    }
    report_timing -late -path_type full_clock -max_paths 10000 -view R9_TT > [file join $directory setup_paths.rpt]
    report_timing -early -path_type full_clock -max_paths 10000 -view R9_TT > [file join $directory hold_paths.rpt]
    report_timing -unconstrained -max_paths 10000 -view R9_TT > [file join $directory unconstrained_paths.rpt]
    time_design $timing_stage -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000
    if {$stage ne "place"} {
        time_design $timing_stage -hold -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000
        get_propagated_clock -clock {*} > [file join $directory propagated_clock.rpt]
        set propagation [open [file join $directory propagated_clock_return.tcllist] {WRONLY CREAT EXCL}]
        puts $propagation [list R9_PROPAGATED_RETURN [get_propagated_clock -clock {*}]]
        close $propagation
    }
    check_connectivity -type all -out_file [file join $directory connectivity.rpt]
    check_drc -check_only all -out_file [file join $directory geometry.rpt]
    check_place [file join $directory placement.rpt]
    report_summary -no_html -out_dir [file join $directory summary]
    set table [open [file join $directory instances.tcllist] {WRONLY CREAT EXCL}]
    puts $table "instance\tbase_cell\tcoordinate_area\tis_physical"
    foreach instance [get_db insts] {
        puts $table [join [list [get_db $instance .name] [get_db $instance .base_cell.name] [get_db $instance .area] [get_db $instance .is_physical]] "\t"]
    }
    close $table
    set table [open [file join $directory geometry_and_pins.tcllist] {WRONLY CREAT EXCL}]
    puts $table [list die_bbox [get_db current_design .bbox] core_bbox [get_db current_design .core_bbox]]
    foreach p [get_db ports] {puts $table [list [get_db $p .name] [get_db $p .location] [get_db $p .layer.name] [get_db $p .place_status]]}
    close $table
    r9_geometry
    r9_2_export_sdc $r9(out) [file join $directory effective.sdc] R9_TT
    write_db [file join $r9(out) $stage.db]
    write_def [file join $r9(out) $stage.def] -routing
    if {$stage eq "route"} {
        report_route -summary > [file join $directory route_summary.rpt]
        report_route -multi_cut > [file join $directory route_multi_cut.rpt]
        report_congestion -overflow > [file join $directory congestion.rpt]
    }
}
proc r9_main {} {
    global r9 env r9_bundle
    # The registered physical worker supplies admission; variables alone are
    # insufficient without its bound job and external ownership supervisor.
    foreach name {R9_PHYSICAL_RUNTIME_READY R9_PHYSICAL_OWNER_ID R9_PHYSICAL_PLAN_SHA256 R9_PHYSICAL_EXECUTION_DEADLINE} {
        r9_require {[info exists env($name)] && $env($name) ne ""} "Physical runtime/admission integration missing: $name"
    }
    r9_require {$env(R9_PHYSICAL_RUNTIME_READY) eq "1"} "Physical owner has not admitted this trial"
    r9_require {$env(R9_PHYSICAL_PLAN_SHA256) eq $r9(plan_sha256)} "Owner/input plan identity mismatch"
    r9_require {[string is integer -strict $env(R9_PHYSICAL_EXECUTION_DEADLINE)]} "Finite absolute deadline required"
    r9_require {$env(R9_PHYSICAL_EXECUTION_DEADLINE) > [clock seconds] && $env(R9_PHYSICAL_EXECUTION_DEADLINE) <= [clock seconds]+7200} "Trial wall bound invalid"
    r9_require {![file exists [file join $r9_bundle output]]} "Output exists; no automatic retry or overwrite"
    foreach command {get_db set_db read_mmmc read_physical read_netlist init_design create_floorplan edit_pin read_def place_opt_design create_route_type create_clock_tree_spec ccopt_design opt_design route_design report_timing report_constraint check_timing write_netlist write_sdc write_def write_db} {
        r9_require {[llength [info commands $command]] == 1} "Unsupported installed command: $command"
    }
    puts [list R9_PROGRAM [get_db program_name] [get_db program_version] [info nameofexecutable]]
    r9_require {[get_db program_version] eq $r9(expected_version)} "Innovus version differs from frozen physical input"
    foreach binding $r9(input_bindings) {r9_file_binding {*}$binding}
    set r9(out) [file join $r9_bundle output]
    file mkdir $r9(out)
    puts [list R9_OWNER $env(R9_PHYSICAL_OWNER_ID) PLAN $r9(plan_sha256) SEED_CONTROL unknown]
    set_library_unit -time 1ps -cap 1ff
    puts [list R9_UNITS time [get_time_unit] capacitance [get_capacitance_unit]]
    set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 8 -keep_license true
    r9_stage import {
        r9_set design_process_node 7
        r9_set timing_allow_input_delay_on_clock_source false
        r9_set init_power_nets DVDD
        r9_set init_ground_nets DVSS
        read_mmmc [file join $r9_bundle mmmc.tcl]
        read_physical -lefs $r9(lefs)
        read_netlist $r9(mapped_netlist)
        init_design
        r9_require {[get_db current_design .name] eq "sha256"} "Wrong imported top"
        r9_require {[llength [get_db clocks]] == 1} "Expected one primary clock"
        foreach clock [get_db clocks] {
            r9_require {abs([get_db $clock .period]-1000.0) < 0.000001} "1 ns constraint changed"
        }
        report_analysis_views -type all
        # No extra VT Liberty can enter optimization. Other bound LEFs remain
        # geometry-only; resulting cell names are independently checked later.
        foreach cell [concat $r9(cts_buffers) $r9(cts_inverters)] {
            r9_require {[llength [get_db base_cells $cell]] == 1} "Missing CTS cell: $cell"
        }
        r9_require {[llength $r9(dont_use_cells)] == 0} "Nonempty policy requires explicit qualified Innovus mapping"
        connect_global_net DVDD -type pg_pin -pin_base_name VDD -inst *
        connect_global_net DVSS -type pg_pin -pin_base_name VSS -inst *
        connect_global_net DVDD -type tiehi
        connect_global_net DVSS -type tielo
        r9_2_export_sdc $r9(out) [file join $r9(out) imported.sdc] R9_TT
        write_db [file join $r9(out) import.db]
    }
    r9_stage floorplan {
        create_floorplan -site $r9(site) -box_size [concat $r9(die_box) $r9(io_box) $r9(core_box)]
        r9_set design_bottom_routing_layer 2
        r9_set design_top_routing_layer 7
        r9_set generate_special_via_ignore_rule_enclosure false
        if {$r9(power_grid_mode) eq "bound_def"} {
            read_def $r9(power_grid_def) -special_nets
        } else {
            source [file join $r9_bundle power_grid.tcl]
        }
        foreach pin $r9(pins) {
            lassign $pin name layer x y
            edit_pin -pin [list $name] -layer $layer -assign [list $x $y] -fixed_pin -snap mgrid
        }
        r9_geometry
        check_pin_assignment -out_file [file join $r9(out) floorplan_pin_check.rpt]
        check_drc -out_file [file join $r9(out) floorplan_geometry.rpt]
        reset_path_group -all
        create_basic_path_groups -expanded
    }
    r9_stage place {
        reset_db -category place
        foreach {attribute value} {
            place_global_cong_effort high place_global_ignore_scan true
            place_global_reorder_scan false place_global_place_io_pins false
            place_detail_swap_eeq_cells false opt_buffer_assign_nets true
            route_early_global_effort_level low route_early_global_bottom_routing_layer 2
            route_early_global_top_routing_layer 7
        } {r9_set $attribute $value}
        place_opt_design -expanded_views
        r9_connect_power
        r9_reports place -pre_cts
    }
    r9_stage cts {
        foreach {attribute value} {
            timing_analysis_type ocv timing_analysis_cppr both
            cts_target_max_transition_time 100ps cts_target_skew 100ps
            cts_max_fanout 32 cts_target_max_capacitance 10
            cts_use_inverters true cts_rename_clock_tree_nets true
            opt_max_density 0.90 opt_setup_target_slack 0 opt_hold_target_slack 0
            opt_fix_hold_allow_setup_tns_degradation false opt_fix_hold_allow_resize true
            opt_fix_hold_on_excluded_clock_nets false opt_useful_skew false
        } {r9_set $attribute $value}
        r9_set cts_buffer_cells $r9(cts_buffers)
        r9_set cts_inverter_cells $r9(cts_inverters)
        create_route_type -name R9_CLOCK -bottom_preferred_layer M2 -top_preferred_layer M7 -preferred_routing_layer_effort high
        foreach attribute {cts_route_type_leaf cts_route_type_trunk cts_route_type_top} {r9_set $attribute R9_CLOCK}
        create_clock_tree_spec -views R9_TT -keep_all_sdc_clocks -out_file [file join $r9(out) cts_spec.tcl]
        source [file join $r9(out) cts_spec.tcl]
        ccopt_design -check_cts_config
        ccopt_design -report_dir [file join $r9(out) ccopt]
        set_propagated_clock [all_clocks]
        opt_design -post_cts
        opt_design -post_cts -hold -hold_violation_report [file join $r9(out) cts_hold_violations]
        r9_connect_power
        report_clock_trees -out_file [file join $r9(out) clock_trees.rpt]
        report_skew_groups -out_file [file join $r9(out) skew_groups.rpt]
        r9_reports cts -post_cts
    }
    r9_stage route {
        foreach {attribute value} {
            design_bottom_routing_layer 2 design_top_routing_layer 7
            route_design_with_timing_driven false route_design_with_si_driven false
            route_design_strict_honor_route_rule true route_design_detail_use_multi_cut_via_effort high
            route_design_concurrent_minimize_via_count_effort high route_design_detail_search_and_repair true
            route_design_detail_end_iteration 20 route_design_detail_fix_antenna false
            route_design_antenna_diode_insertion false route_design_diode_insertion_for_clock_nets false
            opt_post_route_allow_overlap false opt_area_recovery true opt_remove_redundant_insts true
            opt_move_insts true opt_delete_insts true opt_max_density 0.90 opt_drv_margin 0
            opt_fix_hold_allow_setup_tns_degradation false opt_useful_skew false
        } {r9_set $attribute $value}
        set_route_attributes -skip_routing true -nets DVDD
        set_route_attributes -skip_routing true -nets DVSS
        route_design -global_detail
        opt_design -post_route -setup
        opt_design -post_route -hold
        opt_design -post_route -drv
        route_eco -target
        r9_connect_power
        r9_reports route -post_route
        write_netlist [file join $r9(out) sha256.postroute.v]
        write_netlist [file join $r9(out) sha256.postroute_pg.v] -include_pg_ports
        r9_2_export_sdc $r9(out) [file join $r9(out) sha256.postroute.sdc] R9_TT
        write_def [file join $r9(out) sha256.postroute.def] -routing
        write_db [file join $r9(out) sha256.postroute.db]
    }
    # The external runner must now hash the exact final netlist, run ORIGINAL
    # golden -> this netlist LEC, parse all raw checks and settle owner costs.
    puts [list R9_TOOL_STAGES_FINISHED [clock seconds] FINAL_LEC_PENDING RESULT_GATE_PENDING]
}
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/mmmc.tcl (pre)
create_library_set -name R9_LVT_TT -timing $r9(libs)
create_opcond -name R9_TT_0p7_25 -process 1 -voltage 0.70 -temperature 25
create_timing_condition -name R9_TIMING -library_sets R9_LVT_TT -opcond R9_TT_0p7_25
create_rc_corner -name R9_RC_TYP_4X -qrc_tech $r9(QRC)
create_delay_corner -name R9_DELAY -timing_condition R9_TIMING -rc_corner R9_RC_TYP_4X
create_constraint_mode -name R9_FUNCTIONAL -sdc_files $r9(emitted_sdc)
create_analysis_view -name R9_TT -constraint_mode R9_FUNCTIONAL -delay_corner R9_DELAY
set_analysis_view -setup R9_TT -hold R9_TT
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029/operations/physical_r9_2_01_baseline_pilot_physical/bundle/mmmc.tcl
if {[catch {r9_main} message options]} {
puts stderr [list R9_PHYSICAL_ERROR $message]
puts stderr [dict get $options -errorinfo]
exit 1
