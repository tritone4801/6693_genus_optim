create_clock -name clk -period 1000 [get_ports clk]
set_input_delay 200 -clock clk [get_ports cs]
set_output_delay 200 -clock clk [get_ports error]
