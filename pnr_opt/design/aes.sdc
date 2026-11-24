#####################################################################
# AES top, course (cu-adam) SDC format. Values match the auto_vlsi study
# constraints (evidence/aes/synthesis/locked_guided_winner/final.sdc):
# 1 ns clock, 20 ps clock transition, 50/20 ps setup/hold uncertainty,
# 200 ps max transition, 50 ps input transition, 0/200 ps I/O delay,
# 2.573 fF output load, asynchronous reset_n excluded from timing.
# Units: ps / fF (set_asap7_units). $TOPCELL, $clk_name, $clk_period
# come from project_setup.tcl.
#####################################################################
set sdc_version 1.6
set_asap7_units

current_design $TOPCELL

create_clock -name $clk_name -period $clk_period [get_ports $clk_name]
set_clock_transition 20 [get_clocks $clk_name]
set_clock_uncertainty -setup 50 [get_clocks $clk_name]
set_clock_uncertainty -hold  20 [get_clocks $clk_name]

set_max_transition 200 [current_design]

set data_inputs [remove_from_collection [all_inputs] [get_ports $clk_name]]
set_input_transition 50 $data_inputs
set_input_delay  -max -clock [get_clocks $clk_name] 200 $data_inputs
set_input_delay  -min -clock [get_clocks $clk_name]   0 $data_inputs
set_output_delay -max -clock [get_clocks $clk_name] 200 [all_outputs]
set_output_delay -min -clock [get_clocks $clk_name]   0 [all_outputs]
set_load 2.573 [all_outputs]

# reset_n only drives asynchronous SETN/RESETN pins in secworks AES.
set_false_path -from [get_ports reset_n]
