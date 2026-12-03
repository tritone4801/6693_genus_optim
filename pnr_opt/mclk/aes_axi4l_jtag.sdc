#####################################################################
# aes_axi4l_jtag: two asynchronous clocks.
#   aclk  1 GHz   AXI4-Lite slave, AES core, debug monitor, cross-trigger,
#                 APB side of the JTAG access port
#   tck   50 MHz  JTAG TAP and the TCK side of the access port
# Units: ps / fF (the tool script sets them before reading this file).
# Same per-clock budget as the AES signoff SDC (pnr_opt/design/aes.sdc) on aclk.
#
# Clock domain crossings (all in aes_jtag_dap.v and aes_cti.v):
#   tck  -> aclk : req_tgl into req_sync[0] (2-flop synchronizer);
#                  req_wnr/req_addr/req_wdata (41 bits) into the APB registers,
#                  read only after the synchronized toggle
#   aclk -> tck  : ack_tgl into ack_sync[0] (2-flop synchronizer);
#                  rsp_rdata/rsp_err (33 bits) into the DBGACC capture register,
#                  read only while the synchronized ack says not busy
#   port -> aclk : cti_trig_in into the CTI's 2-flop synchronizer
# A toggle is seen by the destination at least two destination edges after it
# reaches the synchronizer; the bus launched with it must settle before that.
# So every crossing gets a max delay of one aclk period (the faster clock),
# measured on the data path only (clock latency ignored), and no hold check
# (the two clocks have no phase relationship).
#
# Why not only set_clock_groups -asynchronous: clock groups make every path
# between the groups a false path, so nothing would bound the skew between a
# toggle and the bus it qualifies; those paths would be unconstrained (see
# aes_axi4l_jtag_groups.sdc and the comparison in pnr_opt/README.md).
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
set_max_delay $ACLK_PER -from [get_clocks tck]  -to [get_clocks aclk] -ignore_clock_latency
set_max_delay $ACLK_PER -from [get_clocks aclk] -to [get_clocks tck]  -ignore_clock_latency
set_false_path -hold -from [get_clocks tck]  -to [get_clocks aclk]
set_false_path -hold -from [get_clocks aclk] -to [get_clocks tck]

# ---------------------------------------------------------------- synchronizers
# The first stage of a synchronizer may go metastable; the time it gets to resolve is
# the clock period minus the delay to the second stage. Bound that delay so placement
# keeps the two stages together (without this, the first P&R put the CTI input
# synchronizer's stages 178 um apart: 568 ps left of 1000, vs ~790 ps for the others).
# 250 ps: an adjacent pair needs ~210 ps at the slow corner (clock-to-Q + setup of the
# async-reset flop); 100 ps was tried first and is infeasible (Genus -23 / -174 ps).
# The clock uncertainty still applies to a max-delay path, so the tck-domain pair (the
# JTAG acknowledge synchronizer, 200 ps tck setup uncertainty) gets 250 + 200 ps.
set s0 [get_cells -hierarchical -filter {is_sequential == true} *sync_reg?0?]
set s1 [get_cells -hierarchical -filter {is_sequential == true} *sync_reg?1?]
set t0 [get_cells -hierarchical -filter {is_sequential == true} *ack_sync_reg?0?]
set t1 [get_cells -hierarchical -filter {is_sequential == true} *ack_sync_reg?1?]
set_max_delay 250 -ignore_clock_latency -from [remove_from_collection $s0 $t0] -to [remove_from_collection $s1 $t1]
set_max_delay 450 -ignore_clock_latency -from $t0 -to $t1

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
