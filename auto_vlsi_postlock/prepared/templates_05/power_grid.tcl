# Private course integration; numeric stripe choices trace to the ASAP7 course
# reference. Standard command syntax is in installed_physical_reference.json.
# Original technology rules apply. No enclosure exception, DRC exclusion or
# alternate technology LEF is permitted. Baseline pilot must prove legality.
av_set generate_special_via_ignore_rule_enclosure false
av_set add_rings_stacked_via_bottom_layer M1
av_set add_rings_stacked_via_top_layer M7
add_rings -nets {DVDD DVSS} -type core_rings -follow core \
    -layer {top M4 bottom M4 left M5 right M5} \
    -width 0.864 -spacing 0.864 -offset 1.728 -center 0
av_set add_stripes_stacked_via_bottom_layer M1
av_set add_stripes_stacked_via_top_layer M5
add_stripes -nets {DVDD DVSS} -layer M3 -direction vertical \
    -width 0.936 -spacing 1.512 -set_to_set_distance 31.68 \
    -start_from left -start_offset 1.908
add_stripes -nets {DVDD DVSS} -layer M4 -direction horizontal \
    -width 0.864 -spacing 2.016 -set_to_set_distance 61.44 \
    -start_from bottom -start_offset 2.46
# Let the original LEF pin geometry and via rules control followpin connections.
# The direct M1/M2 overlays requiring the course enclosure exception are omitted.
proc av_connect_power {} {
route_special -nets {DVDD DVSS} -connect {core_pin floating_stripe} \
    -allow_jogging 1 -allow_layer_change 1 \
    -core_pin_target {ring stripe} -floating_stripe_target {ring stripe followpin} \
    -crossover_via_layer_range {M1 M7} -target_via_layer_range {M1 M7}
}
av_connect_power
write_def [file join $av(out) power_grid.def] -routing
check_drc -check_only special -out_file [file join $av(out) power_grid_geometry.rpt]
