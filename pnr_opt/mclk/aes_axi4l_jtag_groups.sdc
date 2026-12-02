#####################################################################
# Comparison only, NOT the design's constraints: aes_axi4l_jtag.sdc with the
# crossing constraints replaced by set_clock_groups -asynchronous. Every
# tck <-> aclk path becomes a false path, so the request/response buses of the
# JTAG access port are not timed at all (pnr_opt/README.md, multi-clock section).
#####################################################################
set sdc_version 2.1
current_design aes_axi4l_jtag

set ACLK_PER 1000
set TCK_PER  20000

create_clock -name aclk -period $ACLK_PER [get_ports aclk]
create_clock -name tck  -period $TCK_PER  [get_ports tck]
set_clock_transition 20 [get_clocks aclk]
set_clock_transition 50 [get_clocks tck]
set_clock_uncertainty -setup 50  [get_clocks aclk]
set_clock_uncertainty -hold  20  [get_clocks aclk]
set_clock_uncertainty -setup 200 [get_clocks tck]
set_clock_uncertainty -hold  20  [get_clocks tck]

set_max_transition 200 [current_design]

# ---------------------------------------------------------------- crossings
set_clock_groups -asynchronous -group [get_clocks aclk] -group [get_clocks tck]

# ---------------------------------------------------------------- aclk ports
set jtag_in  [get_ports {tms tdi}]
set async_in [get_ports {aresetn core_rst_n trst_n cti_trig_in}]
set aclk_in  [remove_from_collection [all_inputs] [add_to_collection [get_ports {aclk tck}] [add_to_collection $jtag_in $async_in]]]
set jtag_out [get_ports {tdo tdo_en}]
set lvl_out  [get_ports {cti_trig_out dbg_irq}]
set aclk_out [remove_from_collection [all_outputs] [add_to_collection $jtag_out $lvl_out]]

set_input_transition 50 [remove_from_collection [all_inputs] [get_ports {aclk tck}]]
set_input_delay  -max -clock aclk 200 $aclk_in
set_input_delay  -min -clock aclk   0 $aclk_in
set_output_delay -max -clock aclk 200 $aclk_out
set_output_delay -min -clock aclk   0 $aclk_out
set_load 2.573 [all_outputs]

# ---------------------------------------------------------------- JTAG ports
# The probe drives TMS/TDI on the falling edge of TCK and samples TDO on the
# rising edge; the TAP samples TMS/TDI on the rising edge and drives TDO on the
# falling edge. Both are half-cycle paths (10 ns at 50 MHz), budgeted here with
# 2 ns of board/probe delay each way.
set_input_delay  -max -clock tck -clock_fall 2000 $jtag_in
set_input_delay  -min -clock tck -clock_fall    0 $jtag_in
set_output_delay -max -clock tck 2000 $jtag_out
set_output_delay -min -clock tck    0 $jtag_out

# ---------------------------------------------------------------- asynchronous ports
# aresetn: asynchronous assert, released through the 2-flop reset synchronizers
#          (their outputs reach the reset pins as timed recovery/removal paths)
# trst_n:  JTAG reset, asserted and released while TCK is stopped (IEEE 1149.1 use)
# core_rst_n: AES core power-up sequencing, static during operation
# cti_trig_in: from another clock domain, only into the CTI synchronizer
set_false_path -from $async_in
# sticky levels for a receiver in any clock domain (held until INTACK)
set_false_path -to $lvl_out
