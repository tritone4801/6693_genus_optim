# AUTO_VLSI generic fresh-RTL producer, derived from R8's precise exporter.
# Fresh-RTL measurement entry. Required env: AV_ROOT AV_OUT AV_PERIOD_S
# AV_LOAD_F. Optional AV_TOP/CLOCK/RESET/RESET_KIND, AV_SOURCES (Tcl list),
# AV_GENERIC/MAP/OPT; explicit top and ordered source set are mandatory.
# No case analysis, retiming, clock gating, scan or incremental pass is used.
proc sm_clean {x} {return [string map [list "\t" " " "\n" "\\n" "\r" ""] $x]}
proc sm_finite {x} {return [expr {[string is double -strict $x] && $x == $x && abs($x) < Inf}]}
proc sm_table {name columns} {set f [open $name w]; puts $f [join $columns \t]; return $f}
proc sm_close {f} {puts $f END_NATIVE_TABLE; close $f}
proc sm_scalar {key value} {global sm_scalars; puts $sm_scalars "$key\t[sm_clean $value]"; flush $sm_scalars}
proc sm_env {name default} {if {[info exists ::env($name)]} {return $::env($name)}; return $default}
proc sm_objects {collection} {
    if {$collection eq "" || [sizeof_collection $collection] == 0} {return {}}
    return [get_db $collection]
}
proc sm_load {} {
    global sm_root
    set v [file join $sm_root vendor tutorial_genus]
    set libs {}; set lefs [list [file join $v techlef asap7_tech_4x_201209.lef]]
    foreach n {asap7sc7p5t_AO_LVT_TT_nldm_211120.lib asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib asap7sc7p5t_OA_LVT_TT_nldm_211120.lib asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib} {lappend libs [file join $v lib $n]}
    foreach n {asap7sc7p5t_28_L_4x_220121a.lef asap7sc7p5t_28_R_4x_220121a.lef asap7sc7p5t_28_SL_4x_220121a.lef} {lappend lefs [file join $v lef scaled $n]}
    set qrc [file join $v qrc qrcTechFile_typ03_scaled4xV06]
    # Explicit immutable readonly source locations may live outside a minimal
    # new workspace. Their exact identity/order is checked before admission,
    # by the worker before/after, and again by the raw metrics consumer.
    set libs [sm_env AV_LIBRARIES $libs]
    set lefs [sm_env AV_LEFS $lefs]
    set qrc [sm_env AV_QRC $qrc]
    if {[llength $libs] != 5 || [llength $lefs] != 4 || [llength $qrc] != 1} {error "Exact selected readonly profile required"}
    foreach p [concat $libs $lefs [list $qrc]] {if {![file readable $p]} {error "Missing selected technology input: $p"}}
    set setup [sm_env AV_MODEL_SETUP_TCL ""]
    if {$setup eq ""} {
        set_db / .library $libs
        set_db lef_library $lefs
        set_db qrc_tech_file $qrc
    } else {
        # A revised candidate supplies a separately bound, source-supported
        # common loader. It sees the exact ordered libs/lefs/qrc above and the
        # optional AV_MODEL_LAYER_MAP environment value. No map syntax or
        # alternative RC values are inferred by this measurement entry.
        if {![file readable $setup]} {error "Missing frozen common model loading script"}
        source $setup
        if {[get_db library] ne $libs || [get_db lef_library] ne $lefs || [get_db qrc_tech_file] ne $qrc} {
            error "Actual loaded technology order differs from the frozen input manifest"
        }
        sm_scalar model_setup_script $setup
        sm_scalar model_setup_identity [sm_env AV_MODEL_SETUP_SHA256 ""]
        sm_scalar model_layer_map [sm_env AV_MODEL_LAYER_MAP ""]
    }
    sm_scalar loaded_libraries [get_db library]
    sm_scalar loaded_lefs [get_db lef_library]
    sm_scalar loaded_qrc [get_db qrc_tech_file]
    sm_scalar root_interconnect_mode [get_db interconnect_mode]
    sm_scalar root_wireload_mode [get_db wireload_mode]
    if {[get_db interconnect_mode] ne [sm_env AV_INTERCONNECT_MODE "ple"]} {error "Selected QRC/LEF profile did not retain frozen interconnect mode"}
}
proc sm_effective {stage stream} {
    foreach {scope object attribute} [list root / lp_insert_clock_gating design [get_db current_design] retime root / auto_ungroup root / change_cap_precision] {
        set code [catch {get_db $object .$attribute} value]
        puts $stream "$stage\t$scope\t$attribute\t$code\t[sm_clean $value]"
    }
    flush $stream
}
proc sm_dont_use {} {
    set f [sm_table dont_use_readbacks.tsv {cell attribute status value}]
    set cells {}
    foreach cell [get_db lib_cells] {if {![string match */physical_cells/* $cell]} {lappend cells $cell}}
    if {![llength $cells]} {error "Selected native timing library contains no cells"}
    foreach attribute {dont_use avoid usable is_usable} {
        foreach cell $cells {
            set code [catch {get_db $cell .$attribute} value]
            puts $f "$cell\t$attribute\t$code\t[sm_clean $value]"
        }
    }
    sm_close $f
}
proc sm_constraints {} {
    global sm_period sm_load sm_clock sm_reset sm_reset_kind sm_inputs sm_outputs
    set_units -time ns -capacitance pF
    set ns [expr {$sm_period/1e-9}]
    create_clock -name primary -period $ns -waveform [list 0 [expr {$ns/2.0}]] [get_ports $sm_clock]
    set_clock_latency -source 0 [get_clocks primary]
    set_clock_latency 0 [get_clocks primary]
    set_clock_uncertainty -setup [expr {$ns*0.05}] [get_clocks primary]
    set_clock_uncertainty -hold 0.020 [get_clocks primary]
    set_clock_transition 0.020 [get_clocks primary]
    set_input_transition 0.050 [get_db $sm_inputs]
    set_input_delay -max -clock primary [expr {$ns*0.20}] [get_db $sm_inputs]
    set_input_delay -min -clock primary 0 [get_db $sm_inputs]
    if {$sm_reset_kind eq "asynchronous_active_low"} {set_input_transition 0.050 [get_ports $sm_reset]}
    set_output_delay -max -clock primary [expr {$ns*0.20}] [get_db $sm_outputs]
    set_output_delay -min -clock primary 0 [get_db $sm_outputs]
    set_load [expr {$sm_load/1e-12}] [get_db $sm_outputs]
    set_max_transition 0.200 [get_db current_design]
}
proc sm_reset_exceptions {filename} {
    global sm_reset sm_reset_kind
    set f [sm_table $filename {endpoint is_async is_clock source_selector disposition}]
    if {$sm_reset_kind eq "asynchronous_active_low"} {
        set reachable [sm_objects [all_fanout -from [get_ports $sm_reset] -flat -endpoints_only]]
        set asyncs [sm_objects [all_registers -async_pins]]
        foreach p $reachable {
            set name [get_db $p .name]
            set a [get_db $p .is_async]; set c [get_db $p .is_clock]
            if {$a ne "true" || $c ne "false" || [lsearch -exact $asyncs $p] < 0} {
                puts $f "$name\t$a\t$c\treset_fanout\tUNRESOLVED_RESET_DATA_RELEASE"
                close $f
                error "Reset reaches a non-asynchronous endpoint; explicit release treatment is unresolved: $name"
            }
            set_false_path -from [get_ports $sm_reset] -to $p
            puts $f "$name\t$a\t$c\treset_fanout\tnarrow_async_control_exception"
        }
    }
    sm_close $f
}
proc sm_limit {obj attribute global_limit} {
    set values {}
    foreach value [list [get_db $obj .$attribute] $global_limit] {if {[sm_finite $value]} {lappend values $value}}
    if {[string match pin:* $obj]} {
        foreach pin [get_db $obj .lib_pins] {
            set value [get_db $pin .$attribute]
            if {[sm_finite $value]} {lappend values $value}
        }
    }
    if {[llength $values] == 0} {return ""}
    return [lindex [lsort -real $values] 0]
}
proc sm_constant {obj} {
    if {[get_db $obj .timing_case_logic_value] ne "no_value"} {error "Unexpected case analysis"}
    set value [get_db $obj .constant]; set drivers [get_db $obj .drivers]
    # Actual ASAP7 low probe: tied RESETN has pin.constant=no_constant,
    # no switching slew and one typed constant:.../1 physical driver.
    # That native driver is hardware evidence, independently of case analysis.
    if {[llength $drivers] == 1 && [regexp {^constant:.*/([01])$} [lindex $drivers 0] unused driver_value]} {
        if {$value ni {no_constant 0 1} || ($value in {0 1} && $value ne $driver_value)} {error "Native constant property/driver contradiction"}
        return [list $driver_value [lindex $drivers 0]]
    }
    if {$value ni {0 1}} {
        set net [get_db $obj .net]
        if {$net eq "" || $net eq "no_value" || [get_db $net .is_constant] ne "true"} {return {}}
        set value [get_db $net .constant]; set drivers [get_db $net .drivers]
    }
    if {$value ni {0 1} || [llength $drivers] != 1} {return {}}
    set driver [lindex $drivers 0]
    if {![regexp {^constant:.*/([01])$} $driver unused driver_value] || $value ne $driver_value} {return {}}
    return [list $value $driver]
}
proc sm_batch {targets sources label stream} {
    if {[llength $targets] == 0} {return [dict create]}
    if {$sources eq "ALL"} {
        set paths [report_timing -to $targets -max_paths [llength $targets] -nworst 1 -collection]
    } elseif {[llength $sources]} {
        set paths [report_timing -from $sources -to $targets -max_paths [llength $targets] -nworst 1 -collection]
    } else {
        foreach name [get_db $targets .name] {puts $stream "$name\t$label\tno_paths\t\t\tNO_PATHS"}
        return [dict create]
    }
    set objects {}; if {$paths ne ""} {set objects [get_db $paths]}
    set result [dict create]
    foreach path $objects {
        set endpoint [get_db $path .capturing_point.name]
        set slack [get_db $path .slack]
        set begin [get_db $path .launching_point.name]
        if {[dict exists $result $endpoint] || ![sm_finite $slack] || $begin eq ""} {error "Invalid/duplicate timing path in complete endpoint query"}
        dict set result $endpoint $slack
        puts $stream "$endpoint\t$label\ttimed\t$slack\t$begin\t[expr {$slack < 0 ? "VIOLATED" : "MET"}]"
    }
    set names [get_db $targets .name]
    foreach name [dict keys $result] {if {[lsearch -exact $names $name] < 0} {error "Foreign timing endpoint $name"}}
    foreach name $names {if {![dict exists $result $name]} {puts $stream "$name\t$label\tno_paths\t\t\tNO_PATHS"}}
    return $result
}
proc sm_observe {} {
    global sm_period sm_load sm_top sm_clock sm_reset sm_inputs sm_outputs
    foreach attribute {ui_precision ui_precision_timing ui_precision_capacitance} {
        set_db $attribute 6
        if {[get_db $attribute] != 6} {error "Precision-six readback failed"}
    }
    set_db enable_ui_precision true
    set_db timing_analysis_check_type setup
    report_units > units.rpt
    report_clocks > clocks.rpt
    report_design_rules > design_rules.rpt
    check_design -all > check_design.rpt
    report_qor > qor.rpt
    report_area > area.rpt
    report_gates > gates.rpt
    set design [get_db current_design]
    sm_scalar top [get_db $design .name]
    sm_scalar native_time_unit ps
    sm_scalar native_capacitance_unit fF
    sm_scalar input_time_unit ns
    sm_scalar input_capacitance_unit pF
    sm_scalar tool_build [get_db program_version]
    sm_scalar ui_precision_timing [get_db ui_precision_timing]
    sm_scalar enable_ui_precision [get_db enable_ui_precision]
    sm_scalar clock_period [get_db [get_db clocks primary] .period]
    sm_scalar clock_setup_uncertainty [get_db [get_db clocks primary] .setup_uncertainty]
    sm_scalar clock_hold_uncertainty [get_db [get_db clocks primary] .hold_uncertainty]
    sm_scalar clock_transition [get_db [get_db clocks primary] .ideal_transition_max_rise]
    foreach attribute {network_latency_rise_max network_latency_fall_max network_latency_rise_min network_latency_fall_min source_latency_early_rise_max source_latency_early_fall_max source_latency_early_rise_min source_latency_early_fall_min source_latency_late_rise_max source_latency_late_fall_max source_latency_late_rise_min source_latency_late_fall_min} {
        sm_scalar clock_$attribute [get_db [get_db clocks primary] .$attribute]
    }
    sm_scalar project_max_transition [get_db $design .max_transition]
    sm_scalar change_cap_precision [get_db change_cap_precision]
    sm_scalar capacitance_quantum_F 1e-18
    sm_scalar nominal_output_load_F $sm_load
    sm_scalar cell_area_native [get_db $design .cell_area]
    sm_scalar ideal_seq_async_pins [get_db $design .ideal_seq_async_pins]
    sm_scalar unintended_latches [llength [sm_objects [all_registers -latches]]]
    sm_scalar unresolved_cells [llength [get_db hinsts -if {.unresolved == true}]]
    sm_scalar combinational_loops [check_design -combo_loops]
    set cells [sm_table leaf_cells.tsv {instance lib_cell native_area}]
    set unmapped 0
    foreach inst [get_db insts] {
        set cell [get_db $inst .lib_cell]
        if {$cell eq "" || $cell eq "no_value"} {incr unmapped; continue}
        puts $cells "[get_db $inst .name]\t$cell\t[get_db $cell .area]"
    }
    sm_close $cells
    sm_scalar unmapped_cells $unmapped
    set regs [sm_objects [all_registers -data_pins]]
    set clks [sm_objects [all_registers -clock_pins]]
    set asyncs [sm_objects [all_registers -async_pins]]
    set registers [sm_objects [all_registers]]
    set clockless 0
    foreach pin $clks {if {[llength [get_db $pin .clocks]] != 1 || [get_db [get_db $pin .clocks] .name] ne "primary"} {incr clockless}}
    sm_scalar clockless_register_pins $clockless
    sm_scalar clock_count [llength [get_db clocks]]
    sm_scalar generated_clock [get_db [get_db clocks primary] .is_generated]
    set ordinary [concat $regs $clks $asyncs]; set additional {}
    foreach pin [get_db pins -if {.endpoint == true}] {if {[lsearch -exact $ordinary $pin] < 0} {lappend additional $pin}}
    sm_scalar additional_endpoints [llength $additional]
    set inventory [sm_table endpoint_inventory.tsv {endpoint kind constant_value constant_driver}]
    set constant_names {}
    foreach obj [concat $regs $sm_outputs $additional] {
        set kind reg
        if {[lsearch -exact $sm_outputs $obj] >= 0} {set kind output}
        if {[lsearch -exact $additional $obj] >= 0} {set kind additional}
        set proof [sm_constant $obj]
        if {[llength $proof]} {lappend constant_names [get_db $obj .name]} else {set proof [list "" ""]}
        puts $inventory "[get_db $obj .name]\t$kind\t[lindex $proof 0]\t[lindex $proof 1]"
    }
    sm_close $inventory
    set paths [sm_table endpoint_setup.tsv {endpoint path_class status slack startpoint disposition}]
    set targets [concat $regs $sm_outputs $additional]
    set all [sm_batch $targets ALL all $paths]
    sm_batch $regs $registers reg_to_reg $paths
    sm_batch $regs $sm_inputs input_to_reg $paths
    sm_batch $sm_outputs $registers reg_to_output $paths
    sm_batch $sm_outputs $sm_inputs input_to_output $paths
    sm_close $paths
    set missing 0; set worst ""; set tns 0.0; set count 0
    foreach obj $targets {
        set name [get_db $obj .name]
        if {![dict exists $all $name]} {
            if {[lsearch -exact $constant_names $name] < 0} {incr missing}
            continue
        }
        set slack [dict get $all $name]
        if {$worst eq "" || $slack < $worst} {set worst $slack}
        if {$slack < 0} {set tns [expr {$tns+$slack}]; incr count}
    }
    if {$worst eq ""} {error "No functional setup paths"}
    sm_scalar worst_setup_slack $worst
    sm_scalar setup_tns $tns
    sm_scalar setup_violations $count
    sm_scalar unclassified_functional_endpoints $missing
    report_timing -max_paths 1 > setup_worst.rpt
    set ports [sm_table ports.tsv {port direction category input_transition output_load}]
    foreach p [get_db ports] {
        set category UNCLASSIFIED; set slew ""; set load ""
        if {[get_db $p .name] eq $sm_clock} {set category clock
        } elseif {[get_db $p .name] eq $sm_reset && [lsearch -exact $sm_inputs $p] < 0} {set category reset; set slew [get_db $p .input_slew_max_rise]
        } elseif {[lsearch -exact $sm_inputs $p] >= 0} {set category input; set slew [get_db $p .input_slew_max_rise]
        } elseif {[lsearch -exact $sm_outputs $p] >= 0} {set category output; set load [get_db $p .external_capacitance_max]}
        puts $ports "[get_db $p .name]\t[get_db $p .direction]\t$category\t$slew\t$load"
    }
    sm_close $ports
    set delays [sm_table delays.tsv {port external_delay input_delay clock clock_rise min_rise min_fall max_rise max_fall}]
    foreach p [concat $sm_inputs $sm_outputs] {
        foreach delay [get_db $p .external_delays] {
            set vector [get_db $delay .delay]
            if {[llength $vector] != 4} {error "Native external delay vector has unexpected shape"}
            puts $delays "[get_db $p .name]\t[get_db $delay .name]\t[get_db $delay .input_delay]\t[get_db [get_db $delay .clock] .name]\t[get_db $delay .clock_rise]\t[join $vector \t]"
        }
    }
    sm_close $delays
    set electrical [sm_table electrical.tsv {object rule applicable reason actual limit disposition constant_value constant_driver}]
    set exclusions [sm_table clock_exclusions.tsv {object clock_use data_use is_async excluded}]
    foreach object [concat [get_db pins] [get_db ports]] {
        set name [get_db $object .name]
        set cu [get_db $object .is_clock_used_as_clock]; set du [get_db $object .is_clock_used_as_data]
        set a false; if {[string match pin:* $object]} {set a [get_db $object .is_async]}
        if {$cu ni {true false} || $du ni {true false}} {error "Unresolved clock/data electrical scope: $name"}
        set exclude [expr {$cu eq "true" && $du eq "false" && $a eq "false"}]
        puts $exclusions "$name\t$cu\t$du\t$a\t$exclude"
        foreach rule {transition capacitance fanout} attribute {max_transition max_capacitance max_fanout} {
            if {$exclude} {puts $electrical "$name\t$rule\tfalse\tideal_pre_CTS_clock_only\t\t\t\t\t"; continue}
            set global_limit ""
            if {$rule eq "transition"} {set global_limit [get_db $design .max_transition]}
            set limit [sm_limit $object $attribute $global_limit]
            if {$limit eq ""} {puts $electrical "$name\t$rule\tfalse\tno_finite_applicable_limit\t\t\t\t\t"; continue}
            if {$rule eq "transition"} {
                set rise [get_db $object .slew_max_rise]; set fall [get_db $object .slew_max_fall]
                if {![sm_finite $rise] || ![sm_finite $fall]} {
                    set proof [sm_constant $object]
                    if {$rise ne "no_value" || $fall ne "no_value" || ![llength $proof]} {error "Applicable transition missing native value: $name"}
                    puts $electrical "$name\t$rule\tfalse\tunconditional_typed_constant_no_edge\t\t$limit\t\t[lindex $proof 0]\t[lindex $proof 1]"
                    continue
                }
                set actual [expr {max($rise,$fall)}]
            } elseif {$rule eq "capacitance"} {
                set rise [get_db $object .capacitance_max_rise]; set fall [get_db $object .capacitance_max_fall]
                if {![sm_finite $rise] || ![sm_finite $fall]} {error "Applicable capacitance missing native load: $name"}
                set actual [expr {max($rise,$fall)}]
            } else {
                set actual 0.0
                foreach load [get_db $object .loads] {
                    if {[string match pin:* $load]} {set weight [get_db $load .fanout_load]
                    } elseif {[string match port:* $load]} {set weight [get_db $load .external_fanout_load]
                    } else {error "Unsupported fanout load type"}
                    if {![sm_finite $weight]} {error "Missing applicable fanout weight"}
                    set actual [expr {$actual+$weight}]
                }
            }
            puts $electrical "$name\t$rule\ttrue\t\t$actual\t$limit\t[expr {$actual > $limit ? "VIOLATED" : "MET"}]\t\t"
        }
    }
    sm_close $electrical; sm_close $exclusions
    # Explicit hold attempt is retained. The parser must classify its native
    # path type; no setup report is relabelled as a hold result.
    set_db timing_analysis_check_type hold
    report_timing -max_paths 10 > hold_diagnostic.rpt
    set_db timing_analysis_check_type setup
}
foreach n {AV_ROOT AV_OUT AV_PERIOD_S AV_LOAD_F} {if {![info exists ::env($n)]} {puts stderr "Missing $n"; exit 2}}
set sm_root [file normalize $::env(AV_ROOT)]; set sm_out [file normalize $::env(AV_OUT)]
file mkdir $sm_out
if {[file exists [file join $sm_out scalars.tsv]]} {puts stderr "Refusing reused measurement output"; exit 2}
cd $sm_out
set sm_scalars [sm_table scalars.tsv {key value}]
set sm_code [catch {
    set sm_top [sm_env AV_TOP {}]; set sm_clock [sm_env AV_CLOCK {}]; set sm_reset [sm_env AV_RESET {}]
    if {$sm_top eq {} || $sm_clock eq {} || $sm_reset eq {}} {error "Explicit design contract required"}
    set sm_reset_kind [sm_env AV_RESET_KIND asynchronous_active_low]
    if {$sm_reset_kind ni {asynchronous_active_low synchronous}} {error "Unsupported explicit reset policy"}
    set sm_period $::env(AV_PERIOD_S); set sm_load $::env(AV_LOAD_F)
    if {![sm_finite $sm_period] || $sm_period <= 0 || ![sm_finite $sm_load] || $sm_load <= 0} {error "Invalid SI period/load"}
    set_db max_cpus_per_server 2
    if {[get_db max_cpus_per_server] != 2} {error "Two-core limit readback failed"}
    sm_scalar max_cpus_per_server [get_db max_cpus_per_server]
    set_db auto_ungroup both
    if {[get_db auto_ungroup] ne "both"} {error "Frozen auto_ungroup policy failed"}
    # Installed 21.16 help establishes this numerical representation control:
    # capacitance quantities use a 0.001 fF grid. Freeze nominal and actual
    # nearest-grid values separately; never relax slack or a physical failure.
    set_db change_cap_precision true
    if {[get_db change_cap_precision] ne "true"} {error "Fine native capacitance precision not enabled"}
    sm_load
    # Establish numeric display/serialization precision BEFORE set_load and
    # write_sdc, not only when reporting the already saved artifact.
    foreach attribute {ui_precision ui_precision_timing ui_precision_capacitance} {set_db $attribute 6}
    set_db enable_ui_precision true
    set_db lp_insert_clock_gating false
    set sources [sm_env AV_SOURCES {}]
    if {![llength $sources]} {error "Explicit ordered original/candidate RTL sources required"}
    sm_scalar ordered_sources $sources
    read_hdl -sv $sources
    elaborate $sm_top
    set_db [get_db current_design] .retime false
    set_db [get_db current_design] .ideal_seq_async_pins false
    if {[get_db [get_db current_design] .retime] ne "false" || [get_db lp_insert_clock_gating] ne "false"} {error "Fixed transformation readback failed"}
    set sm_outputs [get_db [all_outputs]]; set sm_inputs {}
    foreach p [get_db [all_inputs]] {
        set n [get_db $p .name]
        if {$n eq $sm_clock || ($n eq $sm_reset && $sm_reset_kind eq "asynchronous_active_low")} {continue}
        lappend sm_inputs $p
    }
    sm_constraints
    sm_dont_use
    sm_reset_exceptions reset_exceptions_elaborated.tsv
    set settings [sm_table settings.tsv {stage attribute requested actual elapsed_s}]
    set effective [sm_table effective_settings.tsv {stage scope attribute status value}]
    foreach stage {syn_generic syn_map syn_opt} variable {AV_GENERIC AV_MAP AV_OPT} {
        set requested [sm_env $variable medium]
        set attribute ${stage}_effort
        set_db $attribute $requested
        set actual [get_db $attribute]
        if {$actual ne $requested} {error "Requested setting differs from actual: $attribute"}
        sm_effective $stage $effective
        set started [clock milliseconds]
        $stage
        puts $settings "$stage\t$attribute\t$requested\t$actual\t[expr {([clock milliseconds]-$started)/1000.0}]"
        flush $settings
    }
    sm_close $settings
    sm_close $effective
    sm_reset_exceptions reset_exceptions_final.tsv
    write_hdl > final.v
    write_sdc > final.sdc
    write_db final.db
    write_do_lec -revised_design [file join $sm_out final.v] > rtl2final.lec.do
    sm_observe
    sm_scalar execution completed
    sm_close $sm_scalars
    set f [open native_complete.txt w]; puts $f SHA_NATIVE_MEASUREMENT_COMPLETE; close $f
} sm_error sm_options]
if {$sm_code} {
    puts stderr "AV_NATIVE_MEASUREMENT_FAILED $sm_error"
    if {[dict exists $sm_options -errorinfo]} {puts stderr [dict get $sm_options -errorinfo]}
    catch {sm_scalar execution tool_error}
    catch {close $sm_scalars}
    exit 3
}
puts SHA_NATIVE_MEASUREMENT_COMPLETE
exit 0
