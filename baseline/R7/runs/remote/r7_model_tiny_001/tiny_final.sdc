# ####################################################################

#  Created by Genus(TM) Synthesis Solution 21.16-s062_1 on Mon Oct 26 14:13:12 EDT 2026

# ####################################################################

set sdc_version 2.0

set_units -capacitance 1fF
set_units -time 1ps

# Set the current design
current_design closure_ple_tiny

create_clock -name "clk" -period 1000.0 -waveform {0.0 500.0} [get_ports clk]
set_clock_transition 20.0 [get_clocks clk]
set_load -pin_load 2.6 [get_ports {q[3]}]
set_load -pin_load 2.6 [get_ports {q[2]}]
set_load -pin_load 2.6 [get_ports {q[1]}]
set_load -pin_load 2.6 [get_ports {q[0]}]
set_load -pin_load 2.6 [get_ports {comb[3]}]
set_load -pin_load 2.6 [get_ports {comb[2]}]
set_load -pin_load 2.6 [get_ports {comb[1]}]
set_load -pin_load 2.6 [get_ports {comb[0]}]
set_clock_gating_check -setup 0.0 
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {a[3]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {a[2]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {a[1]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {a[0]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {b[3]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {b[2]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {b[1]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {b[0]}]
set_input_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports en]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {a[3]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {a[2]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {a[1]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {a[0]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {b[3]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {b[2]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {b[1]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {b[0]}]
set_input_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports en]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {q[3]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {q[2]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {q[1]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {q[0]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {comb[3]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {comb[2]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {comb[1]}]
set_output_delay -clock [get_clocks clk] -add_delay -max 200.0 [get_ports {comb[0]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {q[3]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {q[2]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {q[1]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {q[0]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {comb[3]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {comb[2]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {comb[1]}]
set_output_delay -clock [get_clocks clk] -add_delay -min 0.0 [get_ports {comb[0]}]
set_max_transition 200.0 [current_design]
set_input_transition 50.0 [get_ports reset_n]
set_input_transition 50.0 [get_ports en]
set_input_transition 50.0 [get_ports {a[3]}]
set_input_transition 50.0 [get_ports {a[2]}]
set_input_transition 50.0 [get_ports {a[1]}]
set_input_transition 50.0 [get_ports {a[0]}]
set_input_transition 50.0 [get_ports {b[3]}]
set_input_transition 50.0 [get_ports {b[2]}]
set_input_transition 50.0 [get_ports {b[1]}]
set_input_transition 50.0 [get_ports {b[0]}]
