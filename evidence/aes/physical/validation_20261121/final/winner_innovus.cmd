#######################################################
#                                                     
#  Innovus Command Logging File                     
#  Created on Sat Nov 21 12:07:13 2026                
#                                                     
#######################################################

#@(#)CDS: Innovus v21.18-s099_1 (64bit) 07/18/2023 13:03 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: NanoRoute 21.18-s099_1 NR230707-1955/21_18-UB (database version 18.20.605) {superthreading v2.17}
#@(#)CDS: AAE 21.18-s017 (64bit) 07/18/2023 (Linux 3.10.0-693.el7.x86_64)
#@(#)CDS: CTE 21.18-s022_1 () Jul 11 2023 23:10:24 ( )
#@(#)CDS: SYNTECH 21.18-s010_1 () Jul  5 2023 06:32:03 ( )
#@(#)CDS: CPE v21.18-s053
#@(#)CDS: IQuantus/TQuantus 21.1.1-s966 (64bit) Wed Mar 8 10:22:20 PST 2023 (Linux 3.10.0-693.el7.x86_64)

#@ source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/run.tcl
#@ Begin verbose source (pre): source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/run.tcl
set av_bundle [file dirname [file normalize [info script]]]
#@ source [file join $av_bundle inputs.tcl]
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/inputs.tcl (pre)
set av(top) {aes}
set av(port_count) {76}
set av(expected_version) {21.18-s099_1}
set av(innovus_release) {21.18}
set av(plan_sha256) {8f1ee169860a69df2af96456b60cdf3950422dd9c8b51cbf8cbc7679c2566e90}
set av(site) {asap7sc7p5t}
set av(phase) {final}
set av(power_grid_mode) {original_rules_ring_stripe_core_pin_v1}
set av(power_grid_def) {}
set av(trim_power_ends) {1}
set av(manufacturing_grid) {.004}
set av(mapped_netlist) {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/e67c37e278fef5e0b41b880c6c0068daa1ece2d8/mapped_netlist.v}
set av(emitted_sdc) {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/winner_compat.sdc}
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
lappend av(input_bindings) [list {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/e67c37e278fef5e0b41b880c6c0068daa1ece2d8/mapped_netlist.v} {8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81} {2157503}]
lappend av(input_bindings) [list {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/e67c37e278fef5e0b41b880c6c0068daa1ece2d8/final.sdc} {365299ba7ade714868ed88ffa7f57eb1423f9c7e12cb1ead26651d2487dffd55} {454214}]
lappend av(input_bindings) [list {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/winner_compat.sdc} {9ecfcb72ea6a08db59436d86c87ba0af264b47deb7a9d301d469d20befea6206} {454167}]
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
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/inputs.tcl
#@ source [file join $av_bundle winner_observe.tcl]
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/winner_observe.tcl (pre)
proc av_layer_inventory {{filename routing_layers.tcllist}} {
    global av
    set fields {name type direction route_index cut_index pitch_x pitch_y offset_x offset_y width min_width min_spacing mfg_grid spacing_tables}
    set f [open [file join $av(out) $filename] {WRONLY CREAT EXCL}]
    puts $f [list object {*}$fields]
    foreach layer [get_db layers] {
        set row [list $layer]
        foreach attr $fields {lappend row [get_db $layer .$attr]}
        puts $f $row
    }
    close $f
}
proc av_pad_wire_pitch {} {
    return [eval_legacy {dbLayerWirePitch [dbGetLayerByName Pad]}]
}
proc av_set_pad_nominal_pitch {} {
    global av
    if {$av(pad_pitch_target) eq ""} {return}
    foreach name {get_common_ui_map eval_legacy} {
        av_require {[llength [info commands $name]] == 1} "Missing documented interface: $name"
    }
    set mapping_status [catch {get_common_ui_map dbSetLayerWirePitch} mapping]
    puts [list AV_PAD_PITCH_COMMON_UI_MAP $mapping_status $mapping]
    set available [eval_legacy {list [llength [info commands dbGetLayerByName]] \
        [llength [info commands dbLayerWirePitch]] [llength [info commands dbSetLayerWirePitch]]}]
    av_require {$available eq {1 1 1}} "Documented Legacy pitch API is unavailable"
    av_require {[get_db layer:Pad .route_index] == 10 && [get_db tech_db_units] == $av(pad_pitch_dbu_per_micron)} \
        "Pad route index or native coordinate scale differs"
    set before [av_pad_wire_pitch]
    puts [list AV_PAD_NOMINAL_PITCH_BEFORE $before [get_db layer:Pad .pitch_x] [get_db layer:Pad .pitch_y]]
    av_require {[string is integer -strict $before] && $before == $av(pad_pitch_source_dbu)} \
        "Legacy getter does not match the source Pad nominal pitch in DBU"
    av_require {[string is integer -strict $av(pad_pitch_target_dbu)]} "Invalid derived Pad pitch in DBU"
    eval_legacy [format {dbSetLayerWirePitch [dbGetLayerByName Pad] %d} $av(pad_pitch_target_dbu)]
    set after [av_pad_wire_pitch]
    puts [list AV_PAD_NOMINAL_PITCH_AFTER $after [get_db layer:Pad .pitch_x] [get_db layer:Pad .pitch_y]]
    av_require {[string is integer -strict $after] && $after == $av(pad_pitch_target_dbu)} \
        "Documented setter did not establish the rule-derived Pad nominal pitch"
    av_layer_inventory routing_layers_effective.tcllist
}
proc av_verify_pad_nominal_pitch {stage} {
    global av
    if {$av(pad_pitch_target) eq ""} {return}
    set actual [av_pad_wire_pitch]
    puts [list AV_PAD_NOMINAL_PITCH_AT $stage $actual]
    av_require {[string is integer -strict $actual] && $actual == $av(pad_pitch_target_dbu)} \
        "Pad nominal pitch changed during $stage"
}
proc av_track_table {tag} {
    global av
    report_tracks > [file join $av(out) tracks_${tag}.rpt]
    report_tracks -prefer_only > [file join $av(out) tracks_${tag}_preferred.rpt]
}
proc av_apply_track_policy {} {
    global av
    av_require {[llength $av(track_replacement)] == 2} "No independently frozen winner Pad track repair"
    lassign [lindex $av(track_replacement) 0] xlayer xaxis xcount xstart xstep
    lassign [lindex $av(track_replacement) 1] ylayer yaxis ycount ystart ystep
    av_require {$xlayer eq "Pad" && $ylayer eq "Pad" && $xaxis eq "X" && $yaxis eq "Y"
        && $xcount > 0 && $ycount > 0 && $xstep > 0 && $ystep > 0} "Invalid frozen Pad replacement"
    if {$av(track_variant) eq "restrict_unused_pad"} {
        delete_tracks -layer Pad
        av_require {[get_db layer:Pad .route_index] == 10} "The original Pad technology layer changed"
        puts [list AV_PAD_TRACK_RESTRICTION Pad generated_tracks_only]
        av_track_table corrected
        return
    }
    if {$av(innovus_release) eq "19.10"} {
        delete_tracks -layer Pad
        foreach track $av(track_replacement) {
            lassign $track layer axis count start step
            create_tracks -layer $layer -direction $axis -num $count -start $start -step $step
        }
        av_track_table corrected
        return
    }
    set preferred_offset [format %.3f [expr {$ystart-[lindex $av(core_box) 1]}]]
    set pattern [list Pad offset $preferred_offset width $av(pad_rule_width) pitch $ystep]
    add_tracks -mode replace -offsets [list Pad vert die_box $xstart] -pitches [list Pad vert $xstep] \
        -width_pitch_pattern $pattern
    puts [list AV_PAD_WIDTH_PITCH [get_db layer:Pad .wsp_offset] [get_db layer:Pad .wsp_pattern]]
    av_track_table corrected
}
proc av_cts_api_probe {} {
    global av
    av_require {[llength [info commands reset_clock_latency]] == 1} "Unsupported native source latency reset"
    if {$av(trim_power_ends)} {
        av_require {[llength [info commands edit_trim_routes]] == 1} "Unsupported M1 supply trim interface"
        puts "AV_PG_TRIM_INTERFACE_AVAILABLE"
        av_analysis_coverage [file join $av(out) coverage_api]
    }
    av_require {[av_setting_number cts_target_skew [get_time_unit]] == 1.0} "Unverified CTS time unit"
    av_require {[av_setting_number cts_target_max_capacitance [get_capacitance_unit]] == 1.0} "Unverified CTS capacitance unit"
    puts "AV_WINNER_CTS_API_BEGIN"
    av_set cts_target_max_transition_time 100ps
    av_set cts_target_skew 100ps
    av_set cts_max_fanout 32
    av_set cts_target_max_capacitance 10
    av_set cts_buffer_cells $av(cts_buffers)
    av_set cts_inverter_cells $av(cts_inverters)
    puts "AV_WINNER_CTS_API_COMPLETE"
}
proc av_restore_clock_source_latency {} {
    global av
    set clock [get_clocks primary]
    set root [get_ports clk]
    av_require {[sizeof_collection $clock] == 1 && [sizeof_collection $root] == 1} "Ambiguous physical clock source"
    set directory [file join $av(out) clock_source_latency]
    file mkdir $directory
    write_sdc -view AV_TT > [file join $directory before.sdc]
    # Remove the source-only assertion added by CCOpt on the exact root.
    reset_clock_latency -source -clock $clock $root
    set after [file join $directory after.sdc]
    write_sdc -view AV_TT > $after
    set stream [open $after RDONLY]
    set contents [read $stream]
    close $stream
    av_require {![regexp -line {^[ \t]*set_clock_latency[ \t]} $contents]} "Native clock latency assertion remains after the scoped reset"
    puts [list AV_CLOCK_SOURCE_LATENCY_RESTORED primary clk]
}
proc av_bind_supply_pins {} {
    connect_global_net DVDD -type pg_pin -pin_base_name VDD -inst *
    connect_global_net DVSS -type pg_pin -pin_base_name VSS -inst *
    connect_global_net DVDD -type tiehi
    connect_global_net DVSS -type tielo
}
proc av_replay_power_grid {} {
    global av
    puts "AV_WINNER_POWER_GRID_REPLAY_BEGIN"
    read_def $av(power_grid_def) -special_nets
    av_bind_supply_pins
    foreach direction {horiz vert} {
        check_tracks -layer Pad -direction $direction -grid $av(manufacturing_grid)
    }
    write_def [file join $av(out) power_grid.def] -routing
    check_drc -check_only special -out_file [file join $av(out) power_grid_geometry.rpt]
    puts "AV_WINNER_POWER_GRID_REPLAY_COMPLETE"
}
proc av_winner_semantics {stage} {
    global av
    set target [file join $av(out) semantics $stage]
    file mkdir $target
    report_clocks -view AV_TT > [file join $target clocks.rpt]
    report_clocks -uncertainty_table -view AV_TT > [file join $target clock_uncertainty.rpt]
    report_ports -view AV_TT > [file join $target ports.rpt]
    write_sdc -view AV_TT > [file join $target effective.sdc]
    set f [open [file join $target objects.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list units [get_time_unit] [get_capacitance_unit]]
    foreach port [get_db ports] {
        puts $f [list port [get_db $port .name]]
    }
    foreach clock [get_db clocks] {
        puts $f [list clock [get_db $clock .name] [get_db $clock .period]]
        set mode [get_db $clock .is_propagated]
        av_require {[string is boolean -strict $mode]} "Unknown actual clock propagation flag"
        puts $f [list propagation [expr {$mode ? "propagated" : "ideal"}]]
    }
    foreach pin [get_db insts .pins] {
        set base [file tail [get_db $pin .base_pin.name]]
        if {$base in {SETN RESETN}} {
            puts $f [list asynchronous_pin [get_db $pin .name] $base [get_db $pin .net.name]]
        }
    }
    close $f
}
proc av_extract_final {} {
    global av
    set target [file join $av(out) final_rc]
    file mkdir $target
    set design [get_db current_design]
    av_require {[get_db $design .is_detail_routed]} "Final RC requires an actual detailed-routed database"
    set corner [get_db rc_corners $av(rc_corner)]
    av_require {[llength $corner] == 1} "Missing bound final RC corner"
    set qrc [file normalize [get_db $corner .qrc_tech_file]]
    av_require {$qrc eq [file normalize $av(QRC)]} "Native RC corner uses another QRC file"
    av_set extract_rc_engine post_route
    av_set extract_rc_effort_level medium
    extract_rc
    av_require {[get_db $design .is_rc_extracted]} "Native database does not report final RC extraction"
    write_parasitics -spef_file [file join $target route.spef] -rc_corner $av(rc_corner) -cap_unit ff
    set files [glob -nocomplain -directory $target route.spef*]
    av_require {[llength $files] == 1} "Missing or ambiguous SPEF from the final RC database"
    set av(final_spef) [lindex $files 0]
    read_parasitics -rc_corner $av(rc_corner) $av(final_spef)
    set f [open [file join $target extraction.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list rc [get_db $design .name] AV_TT [get_db $corner .name] $qrc \
        [get_db $design .is_detail_routed] [get_db $design .is_rc_extracted] \
        [get_time_unit] [get_capacitance_unit] $av(final_spef) \
        [get_db extract_rc_engine] [get_db extract_rc_effort_level]]
    close $f
}
proc av_final_rc_readback {} {
    global av
    set target [file join $av(out) final_rc]
    report_annotated_parasitics -view AV_TT > [file join $target annotation_summary.rpt]
    set missing_switch [expr {$av(innovus_release) eq "19.10" ? "-not_annotated_nets" : "-list_not_annotated"}]
    set issue_args [list $missing_switch]
    if {$av(innovus_release) ne "19.10"} {lappend issue_args -broken_nets}
    report_annotated_parasitics -view AV_TT {*}$issue_args -max_missing 200000 > [file join $target unannotated.rpt]
    set f [open [file join $target nets.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list name is_power is_ground drivers loads is_clock wire_capacitance_max]
    foreach net [get_db nets] {
        puts $f [list [get_db $net .name] [get_db $net .is_power] [get_db $net .is_ground] \
            [get_db $net .num_drivers] [get_db $net .num_loads] [get_db $net .is_clock] \
            [get_db $net .wire_capacitance_max]]
    }
    close $f
}
proc av_analysis_coverage {directory} {
    file mkdir $directory
    set original [get_db timing_analysis_check_type]
    set simultaneous [get_db timing_enable_simultaneous_setup_hold_mode]
    av_require {$original in {setup hold} && [string is boolean -strict $simultaneous]} "Unknown native STA report mode"
    set f [open [file join $directory analysis_modes.tcllist] {WRONLY CREAT EXCL}]
    if {$simultaneous} {set_db timing_enable_simultaneous_setup_hold_mode false}
    set status [catch {
        foreach check {setup hold} {
            set_db timing_analysis_check_type $check
            av_require {[get_db timing_analysis_check_type] eq $check} "Native analysis check type did not select $check"
            puts $f [list $check [get_db timing_analysis_check_type] [get_time_unit]]
            set report [file join $directory analysis_coverage_${check}.rpt]
            report_analysis_coverage -view AV_TT -verbose {met violated untested} > $report
        }
    } message options]
    set_db timing_analysis_check_type $original
    if {$simultaneous} {set_db timing_enable_simultaneous_setup_hold_mode true}
    close $f
    if {$status} {return -options $options $message}
    av_require {[get_db timing_analysis_check_type] eq $original && [get_db timing_enable_simultaneous_setup_hold_mode] eq $simultaneous} "Native analysis mode was not restored"
}
proc av_final_timing {directory} {
    set f [open [file join $directory full_precision_wns.tcllist] {WRONLY CREAT EXCL}]
    foreach {check sense} {setup -late hold -early} {
        report_timing_summary -checks $check -views AV_TT > [file join $directory [format "%s_summary.rpt" $check]]
        set paths [report_timing -collection $sense -max_paths 1 -view AV_TT]
        av_require {[sizeof_collection $paths] == 1} "No exact worst path for $check"
        foreach_in_collection path $paths {
            set slack [get_property $path slack]
            av_require {[string is double -strict $slack]} "Missing full-precision slack for $check"
            puts $f [list $check [format %.17g $slack]]
        }
    }
    close $f
}
proc av_cts_sinks {path} {
    set f [open $path {WRONLY CREAT EXCL}]
    foreach inst [get_db insts] {
        if {[get_db $inst .base_cell.is_sequential] in {true 1}} {
            set sinks 0
            foreach pin [get_db $inst .pins] {
                if {[get_db $pin .is_clock] in {true 1}} {
                    incr sinks
                    set arrivals {}
                    foreach clk [get_db $pin .clocks] {lappend arrivals [get_db $clk .name]}
                    puts $f [list [get_db $pin .name] [get_db $inst .base_cell.name] $arrivals]
                }
            }
            av_require {$sinks > 0} "Native sequential cell has no typed clock pin"
        }
    }
    close $f
}
proc av_check_power {path} {
    check_connectivity -type special -check_pg_ports -error 100000 -warning 100000 -out_file $path
}
proc av_trim_power_ends {stage} {
    global av
    if {!$av(trim_power_ends)} {return}
    av_require {[llength [info commands edit_trim_routes]] == 1} "Unsupported M1 supply trim interface"
    set directory [file join $av(out) reports $stage]
    file mkdir $directory
    av_check_power [file join $directory pg_connectivity_before_trim.rpt]
    write_def [file join $directory before_pg_trim.def] -routing
    edit_trim_routes -nets {DVDD DVSS} -layers {M1}
    check_drc -check_only special -limit 100000 -out_file [file join $directory pg_geometry_after_trim.rpt]
    puts [list AV_PG_TRIM $stage M1 {DVDD DVSS}]
}
proc av_pg_inventory {directory} {
    set f [open [file join $directory pg_pins.tcllist] {WRONLY CREAT EXCL}]
    foreach inst [get_db insts] {
        foreach pin [get_db $inst .pg_pins] {
            puts $f [list [get_db $inst .name] [get_db $pin .name] \
                [get_db $pin .pg_base_pin.use] [get_db $pin .net.name]]
        }
    }
    close $f
}
proc av_final_identity {} {
    global av
    set paths [list postroute.v postroute_pg.v postroute.sdc postroute.def \
        final_rc/extraction.tcllist final_rc/nets.tcllist final_rc/annotation_summary.rpt \
        final_rc/unannotated.rpt reports/route/full_precision_wns.tcllist \
        reports/route/setup_summary.rpt reports/route/hold_summary.rpt]
    lappend paths [file join final_rc [file tail $av(final_spef)]]
    foreach tree {postroute.db reports/route semantics/route} {
        foreach path [av_regular_files [file join $av(out) $tree]] {
            set relative [string range $path [expr {[string length $av(out)]+1}] end]
            if {$relative ni $paths} {lappend paths $relative}
        }
    }
    set f [open [file join $av(out) final_state.tcllist] {WRONLY CREAT EXCL}]
    puts $f [list native_state $av(plan_sha256) [get_db current_design .name] [clock seconds]]
    foreach path $paths {
        set abs [file join $av(out) $path]
        puts $f [list $path [file size $abs] [lindex [exec /usr/bin/sha256sum -- $abs] 0]]
    }
    close $f
}
proc av_regular_files {path} {
    switch -- [file type $path] {
        file {return [list $path]}
        link {return {}}
        directory {
            set result {}
            foreach child [lsort -unique [glob -nocomplain -directory $path * .*]] {
                if {[file tail $child] ni {. ..}} {
                    lappend result {*}[av_regular_files $child]
                }
            }
            return $result
        }
        default {error "Unsupported final output member $path"}
    }
}
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/winner_observe.tcl
#@ source [file join $av_bundle live_route_reports.tcl]
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/live_route_reports.tcl (pre)
proc av_live_clock_report {stage} {
    global av
    set directory [file join $av(out) reports $stage]
    set primary [get_clocks primary]
    av_require {[sizeof_collection $primary] == 1} "Expected the single native primary clock"
    foreach {check sense} {setup late hold early} {
        report_clock_tree_structure -check_type $check -delay_type $sense -show_sinks -update_timing \
            -out_file [file join $directory clock_tree_${sense}.rpt]
    }
    set pins [all_registers -clock $primary -clock_pins]
    set out [open [file join $directory primary_sinks.tcllist] {WRONLY CREAT EXCL}]
    foreach_in_collection pin $pins {puts $out [list [get_object_name $pin]]}
    close $out
    puts [list AV_LIVE_CLOCK_REPORT $stage AV_TT primary [sizeof_collection $pins]]
}
proc av_live_congestion {} {
    global av
    set design [get_db current_design]
    av_require {[get_db $design .name] eq "aes" && [get_db $design .is_detail_routed]} "Expected detailed-routed AES"
    av_verify_pad_nominal_pitch live_congestion
    set target [file join $av(out) reports route nanoroute_gcells.rpt]
    eval_legacy [list dumpNanoCongestArea $target -all]
    av_require {[file isfile $target] && [file size $target] > 0} "Missing actual NanoRoute congestion map"
    puts [list AV_LIVE_NANOROUTE_MAP $av(plan_sha256) [lindex [exec /usr/bin/sha256sum -- $target] 0]]
}
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/live_route_reports.tcl
proc av_require {condition message} {
    if {![uplevel 1 [list expr $condition]]} {error $message}
}
proc av_file_binding {path expected_sha expected_bytes} {
    av_require {[file isfile $path] && [file size $path] == $expected_bytes} "Input size/file mismatch: $path"
    set actual [lindex [exec /usr/bin/sha256sum -- $path] 0]
    av_require {$actual eq $expected_sha} "Input content changed: $path"
}
proc av_setting_number {attribute value} {
    av_require {[regexp {^([-+0-9.eE]+)([A-Za-z]*)$} $value -> number unit]} "Nonnumeric setting readback: $attribute $value"
    set unit [string tolower $unit]
    set scales [dict create {} 1]
    if {$attribute in {cts_target_max_transition_time cts_target_skew}} {set scales [dict create {} 1 ps 1 ns 1000 fs 0.001]}
    if {$attribute eq "cts_target_max_capacitance"} {set scales [dict create {} 1 ff 1 pf 1000 f 1e15]}
    av_require {[dict exists $scales $unit]} "Unsupported setting unit: $attribute $unit"
    return [expr {double($number)*[dict get $scales $unit]}]
}
proc av_set {attribute value} {
    set_db $attribute $value
    set actual [get_db $attribute]
    puts [list AV_SETTING $attribute requested $value actual $actual]
    if {$value in {true false}} {
        av_require {[string is boolean -strict $actual]} "Unknown boolean readback: $attribute"
        av_require {($value ? 1 : 0) == ($actual ? 1 : 0)} "Setting was not applied: $attribute"
    } elseif {[regexp {^[-+0-9.]} $value]} {
        set wanted [av_setting_number $attribute $value]
        if {$attribute in {cts_target_max_transition_time cts_target_skew cts_target_max_capacitance cts_max_fanout} && [llength $actual] > 1} {
            av_require {[lsort [dict keys $actual]] eq {leaf top trunk} && [llength $actual] == 6} "Incomplete CTS branch map: $attribute"
            foreach branch {leaf top trunk} {
                set observed [av_setting_number $attribute [dict get $actual $branch]]
                av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "CTS branch setting was not applied: $attribute $branch"
            }
        } else {
            set observed [av_setting_number $attribute $actual]
            av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "Numeric setting was not applied: $attribute"
        }
    } else {
        av_require {[list {*}$actual] eq [list {*}$value]} "Enum/list setting was not applied: $attribute"
    }
}
proc av_flat {value} {
    while {[llength $value] == 1 && [llength [lindex $value 0]] > 1} {set value [lindex $value 0]}
    return $value
}
proc av_same_rect {actual expected} {
    set actual [av_flat $actual]
    av_require {[llength $actual] == 4} "Missing rectangle readback"
    foreach x $actual y $expected {
        av_require {abs($x-$y) < 0.000001} "Fixed geometry changed: $actual versus $expected"
    }
}
proc av_geometry {} {
    global av
    av_same_rect [get_db current_design .bbox] $av(die_box)
    av_same_rect [get_db current_design .core_bbox] $av(core_box)
    set observed [dict create]
    foreach p [get_db ports] {
        dict set observed [get_db $p .name] $p
    }
    av_require {[dict size $observed] == $av(port_count)} "Full top public pin set changed"
    foreach pin $av(pins) {
        lassign $pin name layer x y
        av_require {[dict exists $observed $name]} "Missing public pin: $name"
        set p [dict get $observed $name]
        set xy [av_flat [get_db $p .location]]
        av_require {[llength $xy] == 2} "No pin location: $name"
        av_require {abs([lindex $xy 0]-$x) < 0.000001 && abs([lindex $xy 1]-$y) < 0.000001} "Fixed pin moved: $name"
        av_require {[get_db $p .place_status] eq "fixed"} "Pin no longer fixed: $name"
        av_require {[get_db $p .layer.name] eq $layer} "Pin layer changed: $name"
    }
}
proc av_stage {stage body} {
    global av env
    av_require {[clock seconds] < $env(AV_PHYSICAL_EXECUTION_DEADLINE)} "Execution deadline reached before $stage"
    puts [list AV_STAGE_BEGIN $stage [clock seconds]]
    uplevel 1 $body
    av_verify_pad_nominal_pitch $stage
    foreach binding $av(input_bindings) {av_file_binding {*}$binding}
    puts [list AV_STAGE_END $stage [clock seconds]]
}
proc av_connect_power {} {
    global av
    if {$av(power_grid_mode) eq "bound_def"} {
        av_bind_supply_pins
        return
    }
    route_special -nets {DVDD DVSS} -connect {core_pin floating_stripe} -allow_jogging 1 -allow_layer_change 1 -core_pin_target {ring stripe} -floating_stripe_target {ring stripe followpin} -crossover_via_layer_range {M1 M7} -target_via_layer_range {M1 M7}
}
proc av_reports {stage timing_stage} {
    global av
    set directory [file join $av(out) reports $stage]
    file mkdir $directory
    # Checks emit raw evidence; a completed command does not mean zero violations.
    check_timing -verbose > [file join $directory timing_coverage.rpt]
    if {$stage eq "place"} {
        report_analysis_coverage -view AV_TT -verbose {met violated untested} > [file join $directory analysis_coverage.rpt]
    } else {
        av_analysis_coverage $directory
    }
    report_clocks -view AV_TT > [file join $directory clocks.rpt]
    report_clocks -uncertainty_table -view AV_TT > [file join $directory clock_uncertainty.rpt]
    report_ports -view AV_TT > [file join $directory ports.rpt]
    report_design -view AV_TT > [file join $directory operating_conditions.rpt]
    report_constraint -all_violators -view AV_TT > [file join $directory constraints.rpt]
    foreach violation {max_transition max_capacitance max_fanout} {
        report_constraint -all_violators -drv_violation_type $violation -view AV_TT > [file join $directory $violation.rpt]
        report_constraint -drv_violation_type $violation -view AV_TT > [file join $directory ${violation}_all.rpt]
    }
    report_timing -late -path_type full_clock -max_paths 10000 -view AV_TT > [file join $directory setup_paths.rpt]
    report_timing -early -path_type full_clock -max_paths 10000 -view AV_TT > [file join $directory hold_paths.rpt]
    report_timing -unconstrained -max_paths 10000 -view AV_TT > [file join $directory unconstrained_paths.rpt]
    if {$stage eq "route"} {av_final_timing $directory} else {
        time_design $timing_stage -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000
    }
    if {$stage ne "place"} {
        if {$stage ne "route"} {time_design $timing_stage -hold -report_prefix $stage -report_dir [file join $directory timing] -timing_debug_report -num_paths 10000}
        get_propagated_clock -clock {*} > [file join $directory propagated_clock.rpt]
        set propagation [open [file join $directory propagated_clock_return.tcllist] {WRONLY CREAT EXCL}]
        puts $propagation [list AV_PROPAGATED_RETURN [get_propagated_clock -clock {*}]]
        close $propagation
    }
    if {$stage eq "route"} {
        check_connectivity -type all -error 100000 -warning 100000 -out_file [file join $directory connectivity.rpt]
    } else {
        check_connectivity -type all -out_file [file join $directory connectivity.rpt]
    }
    av_check_power [file join $directory pg_connectivity.rpt]
    av_pg_inventory $directory
    if {$stage eq "route"} {
        check_drc -check_only all -limit 100000 -out_file [file join $directory geometry.rpt]
    } else {
        check_drc -check_only all -out_file [file join $directory geometry.rpt]
    }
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
    av_geometry
    av_winner_semantics $stage
    write_sdc -view AV_TT > [file join $directory effective.sdc]
    write_db [file join $av(out) $stage.db]
    write_def [file join $av(out) $stage.def] -routing
    if {$stage eq "route"} {
        report_route -summary > [file join $directory route_summary.rpt]
        report_route -multi_cut > [file join $directory route_multi_cut.rpt]
        report_congestion -overflow > [file join $directory congestion.rpt]
    }
}
proc av_main {} {
    global av env av_bundle
    # The registered physical worker supplies admission; variables alone are
    # insufficient without its bound job and external ownership supervisor.
    foreach name {AV_PHYSICAL_RUNTIME_READY AV_PHYSICAL_OWNER_ID AV_PHYSICAL_PLAN_SHA256 AV_PHYSICAL_EXECUTION_DEADLINE} {
        av_require {[info exists env($name)] && $env($name) ne ""} "Physical runtime/admission integration missing: $name"
    }
    av_require {$env(AV_PHYSICAL_RUNTIME_READY) eq "1"} "Physical owner has not admitted this trial"
    av_require {$env(AV_PHYSICAL_PLAN_SHA256) eq $av(plan_sha256)} "Owner/input plan identity mismatch"
    av_require {[string is integer -strict $env(AV_PHYSICAL_EXECUTION_DEADLINE)]} "Finite absolute deadline required"
    av_require {$env(AV_PHYSICAL_EXECUTION_DEADLINE) > [clock seconds] && $env(AV_PHYSICAL_EXECUTION_DEADLINE) <= [clock seconds]+7200} "Trial wall bound invalid"
    av_require {![file exists [file join $av_bundle output]]} "Output exists; no automatic retry or overwrite"
    foreach command {get_db set_db get_multi_cpu_usage read_mmmc read_physical read_netlist init_design create_floorplan edit_pin read_def place_opt_design create_route_type create_clock_tree_spec ccopt_design opt_design route_design report_timing report_constraint check_timing write_netlist write_sdc write_def write_db} {
        av_require {[llength [info commands $command]] == 1} "Unsupported installed command: $command"
    }
    puts [list AV_PROGRAM [get_db program_name] [get_db program_version] [info nameofexecutable]]
    av_require {[get_db program_version] eq $av(expected_version)} "Innovus version differs from frozen physical input"
    foreach binding $av(input_bindings) {av_file_binding {*}$binding}
    set av(out) [file join $av_bundle output]
    file mkdir $av(out)
    puts [list AV_OWNER $env(AV_PHYSICAL_OWNER_ID) PLAN $av(plan_sha256) SEED_CONTROL unknown]
    set_library_unit -time 1ps -cap 1ff
    puts [list AV_UNITS time [get_time_unit] capacitance [get_capacitance_unit]]
    set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 2 -keep_license true
    set observed_cpus [get_multi_cpu_usage -local_cpu]
    av_require {[string is integer -strict $observed_cpus] && $observed_cpus == 2} "Native CPU getter differs"
    puts [list AV_CPU_USAGE $observed_cpus]
    av_stage import {
        av_set design_process_node 7
        av_set timing_allow_input_delay_on_clock_source false
        av_set init_power_nets DVDD
        av_set init_ground_nets DVSS
        read_mmmc [file join $av_bundle mmmc.tcl]
        read_physical -lefs $av(lefs)
        read_netlist $av(mapped_netlist)
        init_design
        av_require {[av_setting_number cts_target_skew [get_time_unit]] == 1.0} "Imported report time unit changed"
        av_require {[av_setting_number cts_target_max_capacitance [get_capacitance_unit]] == 1.0} "Imported report capacitance unit changed"
        av_require {[get_db current_design .name] eq $av(top)} "Wrong imported top"
        av_require {[llength [get_db clocks]] == 1} "Expected one primary clock"
        foreach clock [get_db clocks] {
            av_require {abs([get_db $clock .period]-1000.0) < 0.000001} "1 ns constraint changed"
        }
        report_analysis_views -type all
        # No extra VT Liberty can enter optimization. Other bound LEFs remain
        # geometry-only; resulting cell names are independently checked later.
        foreach cell [concat $av(cts_buffers) $av(cts_inverters)] {
            av_require {[llength [get_db base_cells $cell]] == 1} "Missing CTS cell: $cell"
        }
        av_require {[llength $av(dont_use_cells)] == 0} "Nonempty policy requires explicit qualified Innovus mapping"
        connect_global_net DVDD -type pg_pin -pin_base_name VDD -inst *
        connect_global_net DVSS -type pg_pin -pin_base_name VSS -inst *
        connect_global_net DVDD -type tiehi
        connect_global_net DVSS -type tielo
        write_sdc -view AV_TT > [file join $av(out) imported.sdc]
        av_winner_semantics import
        av_layer_inventory
        av_set_pad_nominal_pitch
        write_db [file join $av(out) import.db]
    }
    av_stage floorplan {
        av_set design_bottom_routing_layer 2
        av_set design_top_routing_layer 7
        create_floorplan -site $av(site) -no_snap_to_grid -box_size [concat $av(die_box) $av(io_box) $av(core_box)]
        av_track_table original
        av_set generate_special_via_ignore_rule_enclosure false
        if {$av(phase) ne "geometry"} {
            av_apply_track_policy
            if {$av(power_grid_mode) eq "bound_def"} {
                av_replay_power_grid
            } else {
                source [file join $av_bundle power_grid.tcl]
            }
        }
        foreach pin $av(pins) {
            lassign $pin name layer x y
            edit_pin -pin [list $name] -layer $layer -assign [list $x $y] -fixed_pin -snap mgrid
        }
        av_geometry
        av_verify_pad_nominal_pitch pin_assignment
        check_pin_assignment -out_file [file join $av(out) floorplan_pin_check.rpt]
        check_drc -out_file [file join $av(out) floorplan_geometry.rpt]
        reset_path_group -all
        create_basic_path_groups -expanded
        write_def [file join $av(out) floorplan.def] -routing
    }
    if {$av(phase) eq "geometry"} {puts "AV_WINNER_GEOMETRY_COMPLETE"; return}
    if {$av(phase) eq "pdn"} {av_cts_api_probe; puts "AV_WINNER_PDN_PROBE_COMPLETE"; return}
    av_stage place {
        reset_db -category place
        foreach {attribute value} {
            place_global_cong_effort high place_global_ignore_scan true
            place_global_reorder_scan false place_global_place_io_pins false
            place_detail_swap_eeq_cells false opt_buffer_assign_nets true
            route_early_global_effort_level low route_early_global_bottom_routing_layer 2
            route_early_global_top_routing_layer 7
        } {av_set $attribute $value}
        place_opt_design -expanded_views
        av_connect_power
        av_trim_power_ends place
        av_reports place -pre_cts
    }
    av_stage cts {
        foreach {attribute value} {
            timing_analysis_type ocv timing_analysis_cppr both
            cts_target_max_transition_time 100ps cts_target_skew 100ps
            cts_max_fanout 32 cts_target_max_capacitance 10
            cts_use_inverters true cts_rename_clock_tree_nets true
            opt_max_density 0.90 opt_setup_target_slack 0 opt_hold_target_slack 0
            opt_fix_hold_allow_setup_tns_degradation false opt_fix_hold_allow_resize true
            opt_fix_hold_on_excluded_clock_nets false opt_useful_skew false
        } {av_set $attribute $value}
        av_set cts_buffer_cells $av(cts_buffers)
        av_set cts_inverter_cells $av(cts_inverters)
        create_route_type -name AV_CLOCK -bottom_preferred_layer M2 -top_preferred_layer M7 -preferred_routing_layer_effort high
        foreach attribute {cts_route_type_leaf cts_route_type_trunk cts_route_type_top} {av_set $attribute AV_CLOCK}
        create_clock_tree_spec -views AV_TT -keep_all_sdc_clocks -out_file [file join $av(out) cts_spec.tcl]
        source [file join $av(out) cts_spec.tcl]
        ccopt_design -check_cts_config
        ccopt_design -report_dir [file join $av(out) ccopt]
        set_interactive_constraint_modes [list AV_FUNCTIONAL]
        av_restore_clock_source_latency
        set_propagated_clock [all_clocks]
        opt_design -post_cts
        opt_design -post_cts -hold -hold_violation_report [file join $av(out) cts_hold_violations]
        av_connect_power
        report_clock_trees -out_file [file join $av(out) clock_trees.rpt]
        report_skew_groups -out_file [file join $av(out) skew_groups.rpt]
        av_trim_power_ends cts
        av_reports cts -post_cts
        av_cts_sinks [file join $av(out) cts_sinks.tcllist]
        av_live_clock_report cts
        if {$av(phase) eq "qualify"} {av_final_timing [file join $av(out) reports cts]}
    }
    if {$av(phase) eq "qualify"} {puts "AV_WINNER_CTS_PROBE_COMPLETE"; return}
    av_stage route {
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
        } {av_set $attribute $value}
        set_route_attributes -skip_routing true -nets DVDD
        set_route_attributes -skip_routing true -nets DVSS
        route_design -global_detail
        opt_design -post_route -setup
        opt_design -post_route -hold
        opt_design -post_route -drv
        route_eco -target
        av_connect_power
        av_trim_power_ends route
        av_extract_final
        av_reports route -post_route
        av_cts_sinks [file join $av(out) reports route cts_sinks.tcllist]
        write_netlist [file join $av(out) postroute.v]
        write_netlist [file join $av(out) postroute_pg.v] -include_pg
        write_sdc -view AV_TT > [file join $av(out) postroute.sdc]
        write_def [file join $av(out) postroute.def] -routing
        av_final_rc_readback
        av_live_clock_report route
        av_live_congestion
        write_db [file join $av(out) postroute.db]
        av_final_identity
    }
    # The external runner must now hash the exact final netlist, run ORIGINAL
    # golden -> this netlist LEC, parse all raw checks and settle owner costs.
    puts [list AV_TOOL_STAGES_FINISHED [clock seconds] FINAL_LEC_PENDING RESULT_GATE_PENDING]
}
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/mmmc.tcl (pre)
create_library_set -name AV_LVT_TT -timing $av(libs)
create_opcond -name AV_TT_0p7_25 -process 1 -voltage 0.70 -temperature 25
create_timing_condition -name AV_TIMING -library_sets AV_LVT_TT -opcond AV_TT_0p7_25
create_rc_corner -name AV_RC_TYP_4X -qrc_tech $av(QRC)
create_delay_corner -name AV_DELAY -timing_condition AV_TIMING -rc_corner AV_RC_TYP_4X
create_constraint_mode -name AV_FUNCTIONAL -sdc_files $av(emitted_sdc)
create_analysis_view -name AV_TT -constraint_mode AV_FUNCTIONAL -delay_corner AV_DELAY
set_analysis_view -setup AV_TT -hold AV_TT
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/mmmc.tcl
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/power_grid.tcl (pre)
av_set generate_special_via_ignore_rule_enclosure false
av_set add_rings_stacked_via_bottom_layer M1
av_set add_rings_stacked_via_top_layer M7
add_rings -nets {DVDD DVSS} -type core_rings -follow core \
    -layer {top M4 bottom M4 left M5 right M5} \
    -width 0.864 -spacing 0.864 -offset 1.728 -center 0 -snap_wire_center_to_grid grid
av_set add_stripes_stacked_via_bottom_layer M1
av_set add_stripes_stacked_via_top_layer M5
add_stripes -nets {DVDD DVSS} -layer M3 -direction vertical \
    -width 0.936 -spacing 1.512 -set_to_set_distance 31.68 \
    -start_from left -start_offset 1.908 -snap_wire_center_to_grid grid
add_stripes -nets {DVDD DVSS} -layer M4 -direction horizontal \
    -width 0.864 -spacing 2.016 -set_to_set_distance 61.44 \
    -start_from bottom -start_offset 2.46 -snap_wire_center_to_grid grid
proc av_connect_power {} {
av_bind_supply_pins
route_special -nets {DVDD DVSS} -connect {core_pin} -allow_jogging 0 -allow_layer_change 1 -core_pin_target {stripe} -layer_change_range {M1 M3} -crossover_via_layer_range {M1 M3} -target_via_layer_range {M1 M3}
route_special -nets {DVDD DVSS} -connect {floating_stripe} -allow_jogging 1 -allow_layer_change 1 -floating_stripe_target {ring stripe} -layer_change_range {M3 M5} -crossover_via_layer_range {M3 M5} -target_via_layer_range {M3 M5}
}
av_connect_power
write_def [file join $av(out) power_grid.def] -routing
check_drc -check_only special -out_file [file join $av(out) power_grid_geometry.rpt]
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/power_grid.tcl
#@ Begin verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/output/cts_spec.tcl (pre)
if { [get_db clock_trees] != {} } {...}
namespace eval ::ccopt {}
namespace eval ::ccopt::ilm {}
set ::ccopt::ilm::ccoptSpecRestoreData {}
if { [catch {ccopt_check_and_flatten_ilms_no_restore}] } {...}
set ::ccopt::ilm::ccoptSpecRestoreData $::ccopt::ilm::ccoptRestoreILMState
set_db port:clk .cts_is_sdc_clock_root true
create_clock_tree -name primary -source clk -no_skew_group
set_db clock_tree:primary .cts_target_max_transition_time_sdc_early -index delay_corner:AV_DELAY 20.0
set_db clock_tree:primary .cts_target_max_transition_time_sdc_late -index delay_corner:AV_DELAY 20.0
set_db port:clk .cts_clock_period 1000
set_db cts_timing_connectivity_info {}
create_skew_group -name primary/AV_FUNCTIONAL -sources clk -auto_sinks
set_db skew_group:primary/AV_FUNCTIONAL .cts_skew_group_include_source_latency true
set_db skew_group:primary/AV_FUNCTIONAL .cts_skew_group_created_from_clock primary
set_db skew_group:primary/AV_FUNCTIONAL .cts_skew_group_created_from_constraint_mode AV_FUNCTIONAL
set_db skew_group:primary/AV_FUNCTIONAL .cts_skew_group_created_from_delay_corners AV_DELAY
check_clock_tree_convergence
if { [get_db ccopt_auto_design_state_for_ilms] == 0 } {...}
#@ End verbose source /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/contexts/route_live_map_20261121_02/winner/output/cts_spec.tcl
if {[catch {av_main} message options]} {...}
exit 0
