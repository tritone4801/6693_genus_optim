#######################################################
#                                                     
#  Innovus Command Logging File                     
#  Created on Sat Nov 21 11:04:25 2026                
#                                                     
#######################################################

#@(#)CDS: Innovus v21.18-s099_1 (64bit) 07/18/2023 13:03 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: NanoRoute 21.18-s099_1 NR230707-1955/21_18-UB (database version 18.20.605) {superthreading v2.17}
#@(#)CDS: AAE 21.18-s017 (64bit) 07/18/2023 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: CTE 21.18-s022_1 () Jul 11 2023 23:10:24 ( )
#@(#)CDS: SYNTECH 21.18-s010_1 () Jul  5 2023 06:32:03 ( )
#@(#)CDS: CPE v21.18-s053
#@(#)CDS: IQuantus/TQuantus 21.1.1-s966 (64bit) Wed Mar 8 10:22:20 PST 2023 (Linux 3.10.0-693.el7.x86_64)

#@ source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/b23e0682fe6917a0e53f1b56c042b9678bdd70c4/source/auto_vlsi_postlock/prepared/winner_templates_01/inspect_route.tcl
#@ Begin verbose source (pre): source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/b23e0682fe6917a0e53f1b56c042b9678bdd70c4/source/auto_vlsi_postlock/prepared/winner_templates_01/inspect_route.tcl
proc inspect_route {} {
    global env av
    set base $env(AV_OBSERVE_BUNDLE)
    set destination $env(AV_OBSERVE_OUT)
    source [file join $base inputs.tcl]
    if {[get_db program_version] ne $av(expected_version)} {error "Unexpected Innovus build"}
    set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 2 -keep_license true
    set cores [get_multi_cpu_usage -local_cpu]
    if {$cores != 2} {error "Unexpected native CPU readback"}
    puts [list AV_OBSERVE_PROGRAM [get_db program_version] $cores $av(plan_sha256)]
    if {$env(AV_OBSERVE_MODE) eq "import"} {
        set digest [lindex [exec /usr/bin/sha256sum -- $av(mapped_netlist)] 0]
        if {$digest ne "8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81"} {
            error "The observation import must use the locked mapped AES"
        }
        set_library_unit -time 1ps -cap 1ff
        set_db design_process_node 7
        set_db timing_allow_input_delay_on_clock_source false
        set_db init_power_nets DVDD
        set_db init_ground_nets DVSS
        read_mmmc [file join $base mmmc.tcl]
        read_physical -lefs $av(lefs)
        read_netlist $av(mapped_netlist)
        init_design
        if {[get_db current_design .name] ne "aes"} {error "Unexpected imported design"}
        puts [list AV_OBSERVE_LOCKED_IMPORT $digest]
        return
    }
    if {$env(AV_OBSERVE_MODE) ne "route"} {error "Unknown observation mode"}
    set marker [file join $base output final_state.tcllist]
    set marker_sha [lindex [exec /usr/bin/sha256sum -- $marker] 0]
    if {$marker_sha ne $env(AV_OBSERVE_MARKER_SHA)} {error "Changed final state marker"}
    read_db [file join $base output postroute.db]
    set design [get_db current_design]
    if {[get_db $design .name] ne "aes" || ![get_db $design .is_detail_routed]} {
        error "The restored checkpoint is not the routed AES design"
    }
    set counts [list [llength [get_db insts]] [llength [get_db nets]] [llength [get_db ports]]]
    set f [open [file join $destination state.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list state $marker_sha $av(plan_sha256) [get_db program_version] $cores aes $counts]
    puts $f [list analysis [get_db analysis_views .name] [get_db rc_corners .name] [get_time_unit] [get_capacitance_unit]]
    close $f
    write_def [file join $destination restored.def] -routing
    report_timing -late -view AV_TT -max_paths 1 > [file join $destination restored_setup.rpt]
    set primary [get_clocks primary]
    if {[sizeof_collection $primary] != 1} {error "Ambiguous primary clock"}
    set traced [all_registers -clock $primary -clock_pins]
    set f [open [file join $destination primary_sinks.tcllist] {WRONLY CREAT EXCL}]
    foreach_in_collection pin $traced {puts $f [list [get_object_name $pin]]}
    close $f
    # The NanoRoute map belongs to the last global route and may be absent on
    # restore. Keep the native diagnostic exactly as returned.
    set nano_file [file join $destination nanoroute_gcells.rpt]
    set nano_status [catch {eval_legacy [list dumpNanoCongestArea $nano_file -all]} nano_message]
    set f [open [file join $destination nano_command.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list dumpNanoCongestArea $nano_status $nano_message]
    close $f
    # Obtain the specified Innovus global overflow report on this disposable
    # copy of the final topology/placement. The original checkpoint, RC, DEF
    # and proof inputs are read-only and are verified after the native process.
    route_early_global
    report_congestion -overflow > [file join $destination overflow.rpt]
    write_congested_area_report [file join $destination congestion_gcells.rpt] -all
    puts [list AV_OBSERVE_COMPLETE $marker_sha $av(plan_sha256)]
}
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_frozen_2118_03/winner/inputs.tcl (pre)
set av(top) {aes}
set av(port_count) {76}
set av(expected_version) {21.18-s099_1}
set av(innovus_release) {21.18}
set av(plan_sha256) {4e2814526d018ec3a962dc8797b1233d68620bc46a2fa3b2d0ef4167b86ae2e7}
set av(site) {asap7sc7p5t}
set av(phase) {final}
set av(power_grid_mode) {original_rules_ring_stripe_core_pin_v1}
set av(power_grid_def) {}
set av(trim_power_ends) {1}
set av(manufacturing_grid) {.004}
set av(mapped_netlist) {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/0eda8295a6e9e3752d9f52d4781a5441103bdfea/mapped_netlist.v}
set av(emitted_sdc) {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_frozen_2118_03/winner/winner_compat.sdc}
set av(QRC) {/courses/ee6693/tech/asap7/asap7sc7p5t_28/qrc/qrcTechFile_typ03_scaled4xV06}
set av(rc_corner) {AV_RC_TYP_4X}
set av(pad_rule_width) {0.16}
set av(pad_pitch_target) {8.16}
set av(pad_pitch_source_dbu) {1280}
set av(pad_pitch_target_dbu) {32640}
set av(pad_pitch_dbu_per_micron) {4000}
set av(track_variant) {width_pitch}
set av(die_box) [list {0} {0} {348.192} {348.84}]
set av(io_box) [list {0} {0} {348.192} {348.84}]
set av(core_box) [list {8.64} {8.64} {339.552} {340.2}]
set av(libs) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib.gz} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib.gz}]
set av(lefs) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/techlef_misc/asap7_tech_4x_201209.lef} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_L_4x_220121a.lef} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_R_4x_220121a.lef} {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_SL_4x_220121a.lef}]
set av(cts_buffers) [list {BUFx10_ASAP7_75t_L} {BUFx12_ASAP7_75t_L} {BUFx12f_ASAP7_75t_L} {BUFx16f_ASAP7_75t_L} {BUFx24_ASAP7_75t_L} {BUFx2_ASAP7_75t_L} {BUFx3_ASAP7_75t_L} {BUFx4_ASAP7_75t_L} {BUFx4f_ASAP7_75t_L} {BUFx5_ASAP7_75t_L} {BUFx6f_ASAP7_75t_L} {BUFx8_ASAP7_75t_L}]
set av(cts_inverters) [list {CKINVDCx10_ASAP7_75t_L} {CKINVDCx11_ASAP7_75t_L} {CKINVDCx12_ASAP7_75t_L} {CKINVDCx14_ASAP7_75t_L} {CKINVDCx16_ASAP7_75t_L} {CKINVDCx20_ASAP7_75t_L} {CKINVDCx5p33_ASAP7_75t_L} {CKINVDCx6p67_ASAP7_75t_L} {CKINVDCx8_ASAP7_75t_L} {CKINVDCx9p33_ASAP7_75t_L}]
set av(dont_use_cells) [list ]
set av(pins) {}
lappend av(pins) [list {clk} {M4} {0} {25.164}]
lappend av(pins) [list {address[0]} {M4} {0} {41.868}]
lappend av(pins) [list {address[4]} {M4} {0} {58.38}]
lappend av(pins) [list {write_data[0]} {M4} {0} {74.892}]
lappend av(pins) [list {write_data[4]} {M4} {0} {91.596}]
lappend av(pins) [list {write_data[8]} {M4} {0} {108.108}]
lappend av(pins) [list {write_data[12]} {M4} {0} {124.62}]
lappend av(pins) [list {write_data[16]} {M4} {0} {141.324}]
lappend av(pins) [list {write_data[20]} {M4} {0} {157.836}]
lappend av(pins) [list {write_data[24]} {M4} {0} {174.348}]
lappend av(pins) [list {write_data[28]} {M4} {0} {191.052}]
lappend av(pins) [list {read_data[0]} {M4} {0} {207.564}]
lappend av(pins) [list {read_data[4]} {M4} {0} {224.076}]
lappend av(pins) [list {read_data[8]} {M4} {0} {240.78}]
lappend av(pins) [list {read_data[12]} {M4} {0} {257.292}]
lappend av(pins) [list {read_data[16]} {M4} {0} {273.804}]
lappend av(pins) [list {read_data[20]} {M4} {0} {290.508}]
lappend av(pins) [list {read_data[24]} {M4} {0} {307.02}]
lappend av(pins) [list {read_data[28]} {M4} {0} {323.532}]
lappend av(pins) [list {reset_n} {M3} {25.2} {348.84}]
lappend av(pins) [list {address[1]} {M3} {41.76} {348.84}]
lappend av(pins) [list {address[5]} {M3} {58.32} {348.84}]
lappend av(pins) [list {write_data[1]} {M3} {74.88} {348.84}]
lappend av(pins) [list {write_data[5]} {M3} {91.296} {348.84}]
lappend av(pins) [list {write_data[9]} {M3} {107.856} {348.84}]
lappend av(pins) [list {write_data[13]} {M3} {124.416} {348.84}]
lappend av(pins) [list {write_data[17]} {M3} {140.976} {348.84}]
lappend av(pins) [list {write_data[21]} {M3} {157.536} {348.84}]
lappend av(pins) [list {write_data[25]} {M3} {174.096} {348.84}]
lappend av(pins) [list {write_data[29]} {M3} {190.656} {348.84}]
lappend av(pins) [list {read_data[1]} {M3} {207.216} {348.84}]
lappend av(pins) [list {read_data[5]} {M3} {223.776} {348.84}]
lappend av(pins) [list {read_data[9]} {M3} {240.336} {348.84}]
lappend av(pins) [list {read_data[13]} {M3} {256.896} {348.84}]
lappend av(pins) [list {read_data[17]} {M3} {273.312} {348.84}]
lappend av(pins) [list {read_data[21]} {M3} {289.872} {348.84}]
lappend av(pins) [list {read_data[25]} {M3} {306.432} {348.84}]
lappend av(pins) [list {read_data[29]} {M3} {322.992} {348.84}]
lappend av(pins) [list {cs} {M4} {348.192} {25.164}]
lappend av(pins) [list {address[2]} {M4} {348.192} {41.868}]
lappend av(pins) [list {address[6]} {M4} {348.192} {58.38}]
lappend av(pins) [list {write_data[2]} {M4} {348.192} {74.892}]
lappend av(pins) [list {write_data[6]} {M4} {348.192} {91.596}]
lappend av(pins) [list {write_data[10]} {M4} {348.192} {108.108}]
lappend av(pins) [list {write_data[14]} {M4} {348.192} {124.62}]
lappend av(pins) [list {write_data[18]} {M4} {348.192} {141.324}]
lappend av(pins) [list {write_data[22]} {M4} {348.192} {157.836}]
lappend av(pins) [list {write_data[26]} {M4} {348.192} {174.348}]
lappend av(pins) [list {write_data[30]} {M4} {348.192} {191.052}]
lappend av(pins) [list {read_data[2]} {M4} {348.192} {207.564}]
lappend av(pins) [list {read_data[6]} {M4} {348.192} {224.076}]
lappend av(pins) [list {read_data[10]} {M4} {348.192} {240.78}]
lappend av(pins) [list {read_data[14]} {M4} {348.192} {257.292}]
lappend av(pins) [list {read_data[18]} {M4} {348.192} {273.804}]
lappend av(pins) [list {read_data[22]} {M4} {348.192} {290.508}]
lappend av(pins) [list {read_data[26]} {M4} {348.192} {307.02}]
lappend av(pins) [list {read_data[30]} {M4} {348.192} {323.532}]
lappend av(pins) [list {we} {M3} {25.2} {0}]
lappend av(pins) [list {address[3]} {M3} {41.76} {0}]
lappend av(pins) [list {address[7]} {M3} {58.32} {0}]
lappend av(pins) [list {write_data[3]} {M3} {74.88} {0}]
lappend av(pins) [list {write_data[7]} {M3} {91.296} {0}]
lappend av(pins) [list {write_data[11]} {M3} {107.856} {0}]
lappend av(pins) [list {write_data[15]} {M3} {124.416} {0}]
lappend av(pins) [list {write_data[19]} {M3} {140.976} {0}]
lappend av(pins) [list {write_data[23]} {M3} {157.536} {0}]
lappend av(pins) [list {write_data[27]} {M3} {174.096} {0}]
lappend av(pins) [list {write_data[31]} {M3} {190.656} {0}]
lappend av(pins) [list {read_data[3]} {M3} {207.216} {0}]
lappend av(pins) [list {read_data[7]} {M3} {223.776} {0}]
lappend av(pins) [list {read_data[11]} {M3} {240.336} {0}]
lappend av(pins) [list {read_data[15]} {M3} {256.896} {0}]
lappend av(pins) [list {read_data[19]} {M3} {273.312} {0}]
lappend av(pins) [list {read_data[23]} {M3} {289.872} {0}]
lappend av(pins) [list {read_data[27]} {M3} {306.432} {0}]
lappend av(pins) [list {read_data[31]} {M3} {322.992} {0}]
set av(input_bindings) {}
lappend av(input_bindings) [list {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/0eda8295a6e9e3752d9f52d4781a5441103bdfea/mapped_netlist.v} {8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81} {2157503}]
lappend av(input_bindings) [list {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/0eda8295a6e9e3752d9f52d4781a5441103bdfea/final.sdc} {365299ba7ade714868ed88ffa7f57eb1423f9c7e12cb1ead26651d2487dffd55} {454214}]
lappend av(input_bindings) [list {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_frozen_2118_03/winner/winner_compat.sdc} {9ecfcb72ea6a08db59436d86c87ba0af264b47deb7a9d301d469d20befea6206} {454167}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/techlef_misc/asap7_tech_4x_201209.lef} {b4827d6695a02d1110a269ccb6818e3f4330925ca01c7fcdf4069d25f479855e} {22318}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_L_4x_220121a.lef} {345483307799712942ba9c40c856707ab2247ca95ffc9e1321b77db1fcab4af7} {388399}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_R_4x_220121a.lef} {2b54ea5b087ee7cbfa003446d8ac7d5761e68511221bb9e2b1b3b4d49137dfe6} {388399}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LEF/scaled/asap7sc7p5t_28_SL_4x_220121a.lef} {fbd51cce79384ea312e047a1fe89edd45f2c26c9db7bbc9361bd1e9e7a5e839b} {389035}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib.gz} {d71c2cbd8778e331c6dc12538648f37a9064781e8d5b339ac2a29e612dcc3a6a} {4274330}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib.gz} {91af942beed0a3ee641700f8d83c3dddea72df1d8b5b405ab4926d7e39f2f871} {69603}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib.gz} {fc057a5767eecb9bcf6ad9b2aff8caf3f8653e757a5e3babea38cbff509caee9} {3844312}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib.gz} {589bdb6a2d30f37695d91197dd51f23f81533791e1d58fcd0e7f9c2fee83b821} {249143}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib.gz} {dbdf280dc229085ece9eb188f4cc6562fcd860ef00601b2a76ff9b007f696708} {451970}]
lappend av(input_bindings) [list {/courses/ee6693/tech/asap7/asap7sc7p5t_28/qrc/qrcTechFile_typ03_scaled4xV06} {e72a2ae01c97013cb9c385d36e242cd714479d82d8ebb3662692a9d2bc97a9cb} {67737346}]
set av(track_replacement) {}
lappend av(track_replacement) [list {Pad} {X} {43} {0.504} {8.16}]
lappend av(track_replacement) [list {Pad} {Y} {43} {0.528} {8.16}]
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_frozen_2118_03/winner/inputs.tcl
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_frozen_2118_03/winner/mmmc.tcl (pre)
create_library_set -name AV_LVT_TT -timing $av(libs)
create_opcond -name AV_TT_0p7_25 -process 1 -voltage 0.70 -temperature 25
create_timing_condition -name AV_TIMING -library_sets AV_LVT_TT -opcond AV_TT_0p7_25
create_rc_corner -name AV_RC_TYP_4X -qrc_tech $av(QRC)
create_delay_corner -name AV_DELAY -timing_condition AV_TIMING -rc_corner AV_RC_TYP_4X
create_constraint_mode -name AV_FUNCTIONAL -sdc_files $av(emitted_sdc)
create_analysis_view -name AV_TT -constraint_mode AV_FUNCTIONAL -delay_corner AV_DELAY
set_analysis_view -setup AV_TT -hold AV_TT
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_frozen_2118_03/winner/mmmc.tcl
if {[catch {inspect_route} diagnostic options]} {...}
exit 0
