# ####################################################################

#  Created by Genus(TM) Synthesis Solution 21.16-s062_1 on Mon Oct 26 19:13:52 EDT 2026

# ####################################################################

set sdc_version 2.0

set_units -capacitance 1fF
set_units -time 1ps

# Set the current design
current_design sha256

create_clock -name "primary" -period 1000.0 -waveform {0.0 500.0} [get_ports clk]
set_clock_transition 20.0 [get_clocks primary]
set_load -pin_load 2.573 [get_ports {read_data[31]}]
set_load -pin_load 2.573 [get_ports {read_data[30]}]
set_load -pin_load 2.573 [get_ports {read_data[29]}]
set_load -pin_load 2.573 [get_ports {read_data[28]}]
set_load -pin_load 2.573 [get_ports {read_data[27]}]
set_load -pin_load 2.573 [get_ports {read_data[26]}]
set_load -pin_load 2.573 [get_ports {read_data[25]}]
set_load -pin_load 2.573 [get_ports {read_data[24]}]
set_load -pin_load 2.573 [get_ports {read_data[23]}]
set_load -pin_load 2.573 [get_ports {read_data[22]}]
set_load -pin_load 2.573 [get_ports {read_data[21]}]
set_load -pin_load 2.573 [get_ports {read_data[20]}]
set_load -pin_load 2.573 [get_ports {read_data[19]}]
set_load -pin_load 2.573 [get_ports {read_data[18]}]
set_load -pin_load 2.573 [get_ports {read_data[17]}]
set_load -pin_load 2.573 [get_ports {read_data[16]}]
set_load -pin_load 2.573 [get_ports {read_data[15]}]
set_load -pin_load 2.573 [get_ports {read_data[14]}]
set_load -pin_load 2.573 [get_ports {read_data[13]}]
set_load -pin_load 2.573 [get_ports {read_data[12]}]
set_load -pin_load 2.573 [get_ports {read_data[11]}]
set_load -pin_load 2.573 [get_ports {read_data[10]}]
set_load -pin_load 2.573 [get_ports {read_data[9]}]
set_load -pin_load 2.573 [get_ports {read_data[8]}]
set_load -pin_load 2.573 [get_ports {read_data[7]}]
set_load -pin_load 2.573 [get_ports {read_data[6]}]
set_load -pin_load 2.573 [get_ports {read_data[5]}]
set_load -pin_load 2.573 [get_ports {read_data[4]}]
set_load -pin_load 2.573 [get_ports {read_data[3]}]
set_load -pin_load 2.573 [get_ports {read_data[2]}]
set_load -pin_load 2.573 [get_ports {read_data[1]}]
set_load -pin_load 2.573 [get_ports {read_data[0]}]
set_load -pin_load 2.573 [get_ports error]
set_false_path -from [get_ports reset_n] -to [list \
  [get_pins {core/H0_reg_reg[0]/SETN}]  \
  [get_pins {core/H0_reg_reg[1]/SETN}]  \
  [get_pins {core/H0_reg_reg[2]/SETN}]  \
  [get_pins {core/H0_reg_reg[3]/SETN}]  \
  [get_pins {core/H0_reg_reg[4]/SETN}]  \
  [get_pins {core/H0_reg_reg[5]/SETN}]  \
  [get_pins {core/H0_reg_reg[6]/SETN}]  \
  [get_pins {core/H0_reg_reg[7]/SETN}]  \
  [get_pins {core/H0_reg_reg[8]/SETN}]  \
  [get_pins {core/H0_reg_reg[9]/SETN}]  \
  [get_pins {core/H0_reg_reg[10]/SETN}]  \
  [get_pins {core/H0_reg_reg[11]/SETN}]  \
  [get_pins {core/H0_reg_reg[12]/SETN}]  \
  [get_pins {core/H0_reg_reg[13]/SETN}]  \
  [get_pins {core/H0_reg_reg[14]/SETN}]  \
  [get_pins {core/H0_reg_reg[15]/SETN}]  \
  [get_pins {core/H0_reg_reg[16]/SETN}]  \
  [get_pins {core/H0_reg_reg[17]/SETN}]  \
  [get_pins {core/H0_reg_reg[18]/SETN}]  \
  [get_pins {core/H0_reg_reg[19]/SETN}]  \
  [get_pins {core/H0_reg_reg[20]/SETN}]  \
  [get_pins {core/H0_reg_reg[21]/SETN}]  \
  [get_pins {core/H0_reg_reg[22]/SETN}]  \
  [get_pins {core/H0_reg_reg[23]/SETN}]  \
  [get_pins {core/H0_reg_reg[24]/SETN}]  \
  [get_pins {core/H0_reg_reg[25]/SETN}]  \
  [get_pins {core/H0_reg_reg[26]/SETN}]  \
  [get_pins {core/H0_reg_reg[27]/SETN}]  \
  [get_pins {core/H0_reg_reg[28]/SETN}]  \
  [get_pins {core/H0_reg_reg[29]/SETN}]  \
  [get_pins {core/H0_reg_reg[30]/SETN}]  \
  [get_pins {core/H0_reg_reg[31]/SETN}]  \
  [get_pins {core/H1_reg_reg[0]/SETN}]  \
  [get_pins {core/H1_reg_reg[1]/SETN}]  \
  [get_pins {core/H1_reg_reg[2]/SETN}]  \
  [get_pins {core/H1_reg_reg[3]/SETN}]  \
  [get_pins {core/H1_reg_reg[4]/SETN}]  \
  [get_pins {core/H1_reg_reg[5]/SETN}]  \
  [get_pins {core/H1_reg_reg[6]/SETN}]  \
  [get_pins {core/H1_reg_reg[7]/SETN}]  \
  [get_pins {core/H1_reg_reg[8]/SETN}]  \
  [get_pins {core/H1_reg_reg[9]/SETN}]  \
  [get_pins {core/H1_reg_reg[10]/SETN}]  \
  [get_pins {core/H1_reg_reg[11]/SETN}]  \
  [get_pins {core/H1_reg_reg[12]/SETN}]  \
  [get_pins {core/H1_reg_reg[13]/SETN}]  \
  [get_pins {core/H1_reg_reg[14]/SETN}]  \
  [get_pins {core/H1_reg_reg[15]/SETN}]  \
  [get_pins {core/H1_reg_reg[16]/SETN}]  \
  [get_pins {core/H1_reg_reg[17]/SETN}]  \
  [get_pins {core/H1_reg_reg[18]/SETN}]  \
  [get_pins {core/H1_reg_reg[19]/SETN}]  \
  [get_pins {core/H1_reg_reg[20]/SETN}]  \
  [get_pins {core/H1_reg_reg[21]/SETN}]  \
  [get_pins {core/H1_reg_reg[22]/SETN}]  \
  [get_pins {core/H1_reg_reg[23]/SETN}]  \
  [get_pins {core/H1_reg_reg[24]/SETN}]  \
  [get_pins {core/H1_reg_reg[25]/SETN}]  \
  [get_pins {core/H1_reg_reg[26]/SETN}]  \
  [get_pins {core/H1_reg_reg[27]/SETN}]  \
  [get_pins {core/H1_reg_reg[28]/SETN}]  \
  [get_pins {core/H1_reg_reg[29]/SETN}]  \
  [get_pins {core/H1_reg_reg[30]/SETN}]  \
  [get_pins {core/H1_reg_reg[31]/SETN}]  \
  [get_pins {core/H2_reg_reg[0]/SETN}]  \
  [get_pins {core/H2_reg_reg[1]/SETN}]  \
  [get_pins {core/H2_reg_reg[2]/SETN}]  \
  [get_pins {core/H2_reg_reg[3]/SETN}]  \
  [get_pins {core/H2_reg_reg[4]/SETN}]  \
  [get_pins {core/H2_reg_reg[5]/SETN}]  \
  [get_pins {core/H2_reg_reg[6]/SETN}]  \
  [get_pins {core/H2_reg_reg[7]/SETN}]  \
  [get_pins {core/H2_reg_reg[8]/SETN}]  \
  [get_pins {core/H2_reg_reg[9]/SETN}]  \
  [get_pins {core/H2_reg_reg[10]/SETN}]  \
  [get_pins {core/H2_reg_reg[11]/SETN}]  \
  [get_pins {core/H2_reg_reg[12]/SETN}]  \
  [get_pins {core/H2_reg_reg[13]/SETN}]  \
  [get_pins {core/H2_reg_reg[14]/SETN}]  \
  [get_pins {core/H2_reg_reg[15]/SETN}]  \
  [get_pins {core/H2_reg_reg[16]/SETN}]  \
  [get_pins {core/H2_reg_reg[17]/SETN}]  \
  [get_pins {core/H2_reg_reg[18]/SETN}]  \
  [get_pins {core/H2_reg_reg[19]/SETN}]  \
  [get_pins {core/H2_reg_reg[20]/SETN}]  \
  [get_pins {core/H2_reg_reg[21]/SETN}]  \
  [get_pins {core/H2_reg_reg[22]/SETN}]  \
  [get_pins {core/H2_reg_reg[23]/SETN}]  \
  [get_pins {core/H2_reg_reg[24]/SETN}]  \
  [get_pins {core/H2_reg_reg[25]/SETN}]  \
  [get_pins {core/H2_reg_reg[26]/SETN}]  \
  [get_pins {core/H2_reg_reg[27]/SETN}]  \
  [get_pins {core/H2_reg_reg[28]/SETN}]  \
  [get_pins {core/H2_reg_reg[29]/SETN}]  \
  [get_pins {core/H2_reg_reg[30]/SETN}]  \
  [get_pins {core/H2_reg_reg[31]/SETN}]  \
  [get_pins {core/H3_reg_reg[0]/SETN}]  \
  [get_pins {core/H3_reg_reg[1]/SETN}]  \
  [get_pins {core/H3_reg_reg[2]/SETN}]  \
  [get_pins {core/H3_reg_reg[3]/SETN}]  \
  [get_pins {core/H3_reg_reg[4]/SETN}]  \
  [get_pins {core/H3_reg_reg[5]/SETN}]  \
  [get_pins {core/H3_reg_reg[6]/SETN}]  \
  [get_pins {core/H3_reg_reg[7]/SETN}]  \
  [get_pins {core/H3_reg_reg[8]/SETN}]  \
  [get_pins {core/H3_reg_reg[9]/SETN}]  \
  [get_pins {core/H3_reg_reg[10]/SETN}]  \
  [get_pins {core/H3_reg_reg[11]/SETN}]  \
  [get_pins {core/H3_reg_reg[12]/SETN}]  \
  [get_pins {core/H3_reg_reg[13]/SETN}]  \
  [get_pins {core/H3_reg_reg[14]/SETN}]  \
  [get_pins {core/H3_reg_reg[15]/SETN}]  \
  [get_pins {core/H3_reg_reg[16]/SETN}]  \
  [get_pins {core/H3_reg_reg[17]/SETN}]  \
  [get_pins {core/H3_reg_reg[18]/SETN}]  \
  [get_pins {core/H3_reg_reg[19]/SETN}]  \
  [get_pins {core/H3_reg_reg[20]/SETN}]  \
  [get_pins {core/H3_reg_reg[21]/SETN}]  \
  [get_pins {core/H3_reg_reg[22]/SETN}]  \
  [get_pins {core/H3_reg_reg[23]/SETN}]  \
  [get_pins {core/H3_reg_reg[24]/SETN}]  \
  [get_pins {core/H3_reg_reg[25]/SETN}]  \
  [get_pins {core/H3_reg_reg[26]/SETN}]  \
  [get_pins {core/H3_reg_reg[27]/SETN}]  \
  [get_pins {core/H3_reg_reg[28]/SETN}]  \
  [get_pins {core/H3_reg_reg[29]/SETN}]  \
  [get_pins {core/H3_reg_reg[30]/SETN}]  \
  [get_pins {core/H3_reg_reg[31]/SETN}]  \
  [get_pins {core/H4_reg_reg[0]/SETN}]  \
  [get_pins {core/H4_reg_reg[1]/SETN}]  \
  [get_pins {core/H4_reg_reg[2]/SETN}]  \
  [get_pins {core/H4_reg_reg[3]/SETN}]  \
  [get_pins {core/H4_reg_reg[4]/SETN}]  \
  [get_pins {core/H4_reg_reg[5]/SETN}]  \
  [get_pins {core/H4_reg_reg[6]/SETN}]  \
  [get_pins {core/H4_reg_reg[7]/SETN}]  \
  [get_pins {core/H4_reg_reg[8]/SETN}]  \
  [get_pins {core/H4_reg_reg[9]/SETN}]  \
  [get_pins {core/H4_reg_reg[10]/SETN}]  \
  [get_pins {core/H4_reg_reg[11]/SETN}]  \
  [get_pins {core/H4_reg_reg[12]/SETN}]  \
  [get_pins {core/H4_reg_reg[13]/SETN}]  \
  [get_pins {core/H4_reg_reg[14]/SETN}]  \
  [get_pins {core/H4_reg_reg[15]/SETN}]  \
  [get_pins {core/H4_reg_reg[16]/SETN}]  \
  [get_pins {core/H4_reg_reg[17]/SETN}]  \
  [get_pins {core/H4_reg_reg[18]/SETN}]  \
  [get_pins {core/H4_reg_reg[19]/SETN}]  \
  [get_pins {core/H4_reg_reg[20]/SETN}]  \
  [get_pins {core/H4_reg_reg[21]/SETN}]  \
  [get_pins {core/H4_reg_reg[22]/SETN}]  \
  [get_pins {core/H4_reg_reg[23]/SETN}]  \
  [get_pins {core/H4_reg_reg[24]/SETN}]  \
  [get_pins {core/H4_reg_reg[25]/SETN}]  \
  [get_pins {core/H4_reg_reg[26]/SETN}]  \
  [get_pins {core/H4_reg_reg[27]/SETN}]  \
  [get_pins {core/H4_reg_reg[28]/SETN}]  \
  [get_pins {core/H4_reg_reg[29]/SETN}]  \
  [get_pins {core/H4_reg_reg[30]/SETN}]  \
  [get_pins {core/H4_reg_reg[31]/SETN}]  \
  [get_pins {core/H5_reg_reg[0]/SETN}]  \
  [get_pins {core/H5_reg_reg[1]/SETN}]  \
  [get_pins {core/H5_reg_reg[2]/SETN}]  \
  [get_pins {core/H5_reg_reg[3]/SETN}]  \
  [get_pins {core/H5_reg_reg[4]/SETN}]  \
  [get_pins {core/H5_reg_reg[5]/SETN}]  \
  [get_pins {core/H5_reg_reg[6]/SETN}]  \
  [get_pins {core/H5_reg_reg[7]/SETN}]  \
  [get_pins {core/H5_reg_reg[8]/SETN}]  \
  [get_pins {core/H5_reg_reg[9]/SETN}]  \
  [get_pins {core/H5_reg_reg[10]/SETN}]  \
  [get_pins {core/H5_reg_reg[11]/SETN}]  \
  [get_pins {core/H5_reg_reg[12]/SETN}]  \
  [get_pins {core/H5_reg_reg[13]/SETN}]  \
  [get_pins {core/H5_reg_reg[14]/SETN}]  \
  [get_pins {core/H5_reg_reg[15]/SETN}]  \
  [get_pins {core/H5_reg_reg[16]/SETN}]  \
  [get_pins {core/H5_reg_reg[17]/SETN}]  \
  [get_pins {core/H5_reg_reg[18]/SETN}]  \
  [get_pins {core/H5_reg_reg[19]/SETN}]  \
  [get_pins {core/H5_reg_reg[20]/SETN}]  \
  [get_pins {core/H5_reg_reg[21]/SETN}]  \
  [get_pins {core/H5_reg_reg[22]/SETN}]  \
  [get_pins {core/H5_reg_reg[23]/SETN}]  \
  [get_pins {core/H5_reg_reg[24]/SETN}]  \
  [get_pins {core/H5_reg_reg[25]/SETN}]  \
  [get_pins {core/H5_reg_reg[26]/SETN}]  \
  [get_pins {core/H5_reg_reg[27]/SETN}]  \
  [get_pins {core/H5_reg_reg[28]/SETN}]  \
  [get_pins {core/H5_reg_reg[29]/SETN}]  \
  [get_pins {core/H5_reg_reg[30]/SETN}]  \
  [get_pins {core/H5_reg_reg[31]/SETN}]  \
  [get_pins {core/H6_reg_reg[0]/SETN}]  \
  [get_pins {core/H6_reg_reg[1]/SETN}]  \
  [get_pins {core/H6_reg_reg[2]/SETN}]  \
  [get_pins {core/H6_reg_reg[3]/SETN}]  \
  [get_pins {core/H6_reg_reg[4]/SETN}]  \
  [get_pins {core/H6_reg_reg[5]/SETN}]  \
  [get_pins {core/H6_reg_reg[6]/SETN}]  \
  [get_pins {core/H6_reg_reg[7]/SETN}]  \
  [get_pins {core/H6_reg_reg[8]/SETN}]  \
  [get_pins {core/H6_reg_reg[9]/SETN}]  \
  [get_pins {core/H6_reg_reg[10]/SETN}]  \
  [get_pins {core/H6_reg_reg[11]/SETN}]  \
  [get_pins {core/H6_reg_reg[12]/SETN}]  \
  [get_pins {core/H6_reg_reg[13]/SETN}]  \
  [get_pins {core/H6_reg_reg[14]/SETN}]  \
  [get_pins {core/H6_reg_reg[15]/SETN}]  \
  [get_pins {core/H6_reg_reg[16]/SETN}]  \
  [get_pins {core/H6_reg_reg[17]/SETN}]  \
  [get_pins {core/H6_reg_reg[18]/SETN}]  \
  [get_pins {core/H6_reg_reg[19]/SETN}]  \
  [get_pins {core/H6_reg_reg[20]/SETN}]  \
  [get_pins {core/H6_reg_reg[21]/SETN}]  \
  [get_pins {core/H6_reg_reg[22]/SETN}]  \
  [get_pins {core/H6_reg_reg[23]/SETN}]  \
  [get_pins {core/H6_reg_reg[24]/SETN}]  \
  [get_pins {core/H6_reg_reg[25]/SETN}]  \
  [get_pins {core/H6_reg_reg[26]/SETN}]  \
  [get_pins {core/H6_reg_reg[27]/SETN}]  \
  [get_pins {core/H6_reg_reg[28]/SETN}]  \
  [get_pins {core/H6_reg_reg[29]/SETN}]  \
  [get_pins {core/H6_reg_reg[30]/SETN}]  \
  [get_pins {core/H6_reg_reg[31]/SETN}]  \
  [get_pins {core/H7_reg_reg[0]/SETN}]  \
  [get_pins {core/H7_reg_reg[1]/SETN}]  \
  [get_pins {core/H7_reg_reg[2]/SETN}]  \
  [get_pins {core/H7_reg_reg[3]/SETN}]  \
  [get_pins {core/H7_reg_reg[4]/SETN}]  \
  [get_pins {core/H7_reg_reg[5]/SETN}]  \
  [get_pins {core/H7_reg_reg[6]/SETN}]  \
  [get_pins {core/H7_reg_reg[7]/SETN}]  \
  [get_pins {core/H7_reg_reg[8]/SETN}]  \
  [get_pins {core/H7_reg_reg[9]/SETN}]  \
  [get_pins {core/H7_reg_reg[10]/SETN}]  \
  [get_pins {core/H7_reg_reg[11]/SETN}]  \
  [get_pins {core/H7_reg_reg[12]/SETN}]  \
  [get_pins {core/H7_reg_reg[13]/SETN}]  \
  [get_pins {core/H7_reg_reg[14]/SETN}]  \
  [get_pins {core/H7_reg_reg[15]/SETN}]  \
  [get_pins {core/H7_reg_reg[16]/SETN}]  \
  [get_pins {core/H7_reg_reg[17]/SETN}]  \
  [get_pins {core/H7_reg_reg[18]/SETN}]  \
  [get_pins {core/H7_reg_reg[19]/SETN}]  \
  [get_pins {core/H7_reg_reg[20]/SETN}]  \
  [get_pins {core/H7_reg_reg[21]/SETN}]  \
  [get_pins {core/H7_reg_reg[22]/SETN}]  \
  [get_pins {core/H7_reg_reg[23]/SETN}]  \
  [get_pins {core/H7_reg_reg[24]/SETN}]  \
  [get_pins {core/H7_reg_reg[25]/SETN}]  \
  [get_pins {core/H7_reg_reg[26]/SETN}]  \
  [get_pins {core/H7_reg_reg[27]/SETN}]  \
  [get_pins {core/H7_reg_reg[28]/SETN}]  \
  [get_pins {core/H7_reg_reg[29]/SETN}]  \
  [get_pins {core/H7_reg_reg[30]/SETN}]  \
  [get_pins {core/H7_reg_reg[31]/SETN}]  \
  [get_pins {core/a_reg_reg[0]/SETN}]  \
  [get_pins {core/a_reg_reg[1]/SETN}]  \
  [get_pins {core/a_reg_reg[2]/SETN}]  \
  [get_pins {core/a_reg_reg[3]/SETN}]  \
  [get_pins {core/a_reg_reg[4]/SETN}]  \
  [get_pins {core/a_reg_reg[5]/SETN}]  \
  [get_pins {core/a_reg_reg[6]/SETN}]  \
  [get_pins {core/a_reg_reg[7]/SETN}]  \
  [get_pins {core/a_reg_reg[8]/SETN}]  \
  [get_pins {core/a_reg_reg[9]/SETN}]  \
  [get_pins {core/a_reg_reg[10]/SETN}]  \
  [get_pins {core/a_reg_reg[11]/SETN}]  \
  [get_pins {core/a_reg_reg[12]/SETN}]  \
  [get_pins {core/a_reg_reg[13]/SETN}]  \
  [get_pins {core/a_reg_reg[14]/SETN}]  \
  [get_pins {core/a_reg_reg[15]/SETN}]  \
  [get_pins {core/a_reg_reg[16]/SETN}]  \
  [get_pins {core/a_reg_reg[17]/SETN}]  \
  [get_pins {core/a_reg_reg[18]/SETN}]  \
  [get_pins {core/a_reg_reg[19]/SETN}]  \
  [get_pins {core/a_reg_reg[20]/SETN}]  \
  [get_pins {core/a_reg_reg[21]/SETN}]  \
  [get_pins {core/a_reg_reg[22]/SETN}]  \
  [get_pins {core/a_reg_reg[23]/SETN}]  \
  [get_pins {core/a_reg_reg[24]/SETN}]  \
  [get_pins {core/a_reg_reg[25]/SETN}]  \
  [get_pins {core/a_reg_reg[26]/SETN}]  \
  [get_pins {core/a_reg_reg[27]/SETN}]  \
  [get_pins {core/a_reg_reg[28]/SETN}]  \
  [get_pins {core/a_reg_reg[29]/SETN}]  \
  [get_pins {core/a_reg_reg[30]/SETN}]  \
  [get_pins {core/a_reg_reg[31]/SETN}]  \
  [get_pins {core/b_reg_reg[0]/SETN}]  \
  [get_pins {core/b_reg_reg[1]/SETN}]  \
  [get_pins {core/b_reg_reg[2]/SETN}]  \
  [get_pins {core/b_reg_reg[3]/SETN}]  \
  [get_pins {core/b_reg_reg[4]/SETN}]  \
  [get_pins {core/b_reg_reg[5]/SETN}]  \
  [get_pins {core/b_reg_reg[6]/SETN}]  \
  [get_pins {core/b_reg_reg[7]/SETN}]  \
  [get_pins {core/b_reg_reg[8]/SETN}]  \
  [get_pins {core/b_reg_reg[9]/SETN}]  \
  [get_pins {core/b_reg_reg[10]/SETN}]  \
  [get_pins {core/b_reg_reg[11]/SETN}]  \
  [get_pins {core/b_reg_reg[12]/SETN}]  \
  [get_pins {core/b_reg_reg[13]/SETN}]  \
  [get_pins {core/b_reg_reg[14]/SETN}]  \
  [get_pins {core/b_reg_reg[15]/SETN}]  \
  [get_pins {core/b_reg_reg[16]/SETN}]  \
  [get_pins {core/b_reg_reg[17]/SETN}]  \
  [get_pins {core/b_reg_reg[18]/SETN}]  \
  [get_pins {core/b_reg_reg[19]/SETN}]  \
  [get_pins {core/b_reg_reg[20]/SETN}]  \
  [get_pins {core/b_reg_reg[21]/SETN}]  \
  [get_pins {core/b_reg_reg[22]/SETN}]  \
  [get_pins {core/b_reg_reg[23]/SETN}]  \
  [get_pins {core/b_reg_reg[24]/SETN}]  \
  [get_pins {core/b_reg_reg[25]/SETN}]  \
  [get_pins {core/b_reg_reg[26]/SETN}]  \
  [get_pins {core/b_reg_reg[27]/SETN}]  \
  [get_pins {core/b_reg_reg[28]/SETN}]  \
  [get_pins {core/b_reg_reg[29]/SETN}]  \
  [get_pins {core/b_reg_reg[30]/SETN}]  \
  [get_pins {core/b_reg_reg[31]/SETN}]  \
  [get_pins {core/c_reg_reg[0]/SETN}]  \
  [get_pins {core/c_reg_reg[1]/SETN}]  \
  [get_pins {core/c_reg_reg[2]/SETN}]  \
  [get_pins {core/c_reg_reg[3]/SETN}]  \
  [get_pins {core/c_reg_reg[4]/SETN}]  \
  [get_pins {core/c_reg_reg[5]/SETN}]  \
  [get_pins {core/c_reg_reg[6]/SETN}]  \
  [get_pins {core/c_reg_reg[7]/SETN}]  \
  [get_pins {core/c_reg_reg[8]/SETN}]  \
  [get_pins {core/c_reg_reg[9]/SETN}]  \
  [get_pins {core/c_reg_reg[10]/SETN}]  \
  [get_pins {core/c_reg_reg[11]/SETN}]  \
  [get_pins {core/c_reg_reg[12]/SETN}]  \
  [get_pins {core/c_reg_reg[13]/SETN}]  \
  [get_pins {core/c_reg_reg[14]/SETN}]  \
  [get_pins {core/c_reg_reg[15]/SETN}]  \
  [get_pins {core/c_reg_reg[16]/SETN}]  \
  [get_pins {core/c_reg_reg[17]/SETN}]  \
  [get_pins {core/c_reg_reg[18]/SETN}]  \
  [get_pins {core/c_reg_reg[19]/SETN}]  \
  [get_pins {core/c_reg_reg[20]/SETN}]  \
  [get_pins {core/c_reg_reg[21]/SETN}]  \
  [get_pins {core/c_reg_reg[22]/SETN}]  \
  [get_pins {core/c_reg_reg[23]/SETN}]  \
  [get_pins {core/c_reg_reg[24]/SETN}]  \
  [get_pins {core/c_reg_reg[25]/SETN}]  \
  [get_pins {core/c_reg_reg[26]/SETN}]  \
  [get_pins {core/c_reg_reg[27]/SETN}]  \
  [get_pins {core/c_reg_reg[28]/SETN}]  \
  [get_pins {core/c_reg_reg[29]/SETN}]  \
  [get_pins {core/c_reg_reg[30]/SETN}]  \
  [get_pins {core/c_reg_reg[31]/SETN}]  \
  [get_pins {core/d_reg_reg[0]/SETN}]  \
  [get_pins {core/d_reg_reg[1]/SETN}]  \
  [get_pins {core/d_reg_reg[2]/SETN}]  \
  [get_pins {core/d_reg_reg[3]/SETN}]  \
  [get_pins {core/d_reg_reg[4]/SETN}]  \
  [get_pins {core/d_reg_reg[5]/SETN}]  \
  [get_pins {core/d_reg_reg[6]/SETN}]  \
  [get_pins {core/d_reg_reg[7]/SETN}]  \
  [get_pins {core/d_reg_reg[8]/SETN}]  \
  [get_pins {core/d_reg_reg[9]/SETN}]  \
  [get_pins {core/d_reg_reg[10]/SETN}]  \
  [get_pins {core/d_reg_reg[11]/SETN}]  \
  [get_pins {core/d_reg_reg[12]/SETN}]  \
  [get_pins {core/d_reg_reg[13]/SETN}]  \
  [get_pins {core/d_reg_reg[14]/SETN}]  \
  [get_pins {core/d_reg_reg[15]/SETN}]  \
  [get_pins {core/d_reg_reg[16]/SETN}]  \
  [get_pins {core/d_reg_reg[17]/SETN}]  \
  [get_pins {core/d_reg_reg[18]/SETN}]  \
  [get_pins {core/d_reg_reg[19]/SETN}]  \
  [get_pins {core/d_reg_reg[20]/SETN}]  \
  [get_pins {core/d_reg_reg[21]/SETN}]  \
  [get_pins {core/d_reg_reg[22]/SETN}]  \
  [get_pins {core/d_reg_reg[23]/SETN}]  \
  [get_pins {core/d_reg_reg[24]/SETN}]  \
  [get_pins {core/d_reg_reg[25]/SETN}]  \
  [get_pins {core/d_reg_reg[26]/SETN}]  \
  [get_pins {core/d_reg_reg[27]/SETN}]  \
  [get_pins {core/d_reg_reg[28]/SETN}]  \
  [get_pins {core/d_reg_reg[29]/SETN}]  \
  [get_pins {core/d_reg_reg[30]/SETN}]  \
  [get_pins {core/d_reg_reg[31]/SETN}]  \
  [get_pins core/digest_valid_reg_reg/SETN]  \
  [get_pins {core/e_reg_reg[0]/SETN}]  \
  [get_pins {core/e_reg_reg[1]/SETN}]  \
  [get_pins {core/e_reg_reg[2]/SETN}]  \
  [get_pins {core/e_reg_reg[3]/SETN}]  \
  [get_pins {core/e_reg_reg[4]/SETN}]  \
  [get_pins {core/e_reg_reg[5]/SETN}]  \
  [get_pins {core/e_reg_reg[6]/SETN}]  \
  [get_pins {core/e_reg_reg[7]/SETN}]  \
  [get_pins {core/e_reg_reg[8]/SETN}]  \
  [get_pins {core/e_reg_reg[9]/SETN}]  \
  [get_pins {core/e_reg_reg[10]/SETN}]  \
  [get_pins {core/e_reg_reg[11]/SETN}]  \
  [get_pins {core/e_reg_reg[12]/SETN}]  \
  [get_pins {core/e_reg_reg[13]/SETN}]  \
  [get_pins {core/e_reg_reg[14]/SETN}]  \
  [get_pins {core/e_reg_reg[15]/SETN}]  \
  [get_pins {core/e_reg_reg[16]/SETN}]  \
  [get_pins {core/e_reg_reg[17]/SETN}]  \
  [get_pins {core/e_reg_reg[18]/SETN}]  \
  [get_pins {core/e_reg_reg[19]/SETN}]  \
  [get_pins {core/e_reg_reg[20]/SETN}]  \
  [get_pins {core/e_reg_reg[21]/SETN}]  \
  [get_pins {core/e_reg_reg[22]/SETN}]  \
  [get_pins {core/e_reg_reg[23]/SETN}]  \
  [get_pins {core/e_reg_reg[24]/SETN}]  \
  [get_pins {core/e_reg_reg[25]/SETN}]  \
  [get_pins {core/e_reg_reg[26]/SETN}]  \
  [get_pins {core/e_reg_reg[27]/SETN}]  \
  [get_pins {core/e_reg_reg[28]/SETN}]  \
  [get_pins {core/e_reg_reg[29]/SETN}]  \
  [get_pins {core/e_reg_reg[30]/SETN}]  \
  [get_pins {core/e_reg_reg[31]/SETN}]  \
  [get_pins {core/f_reg_reg[0]/SETN}]  \
  [get_pins {core/f_reg_reg[1]/SETN}]  \
  [get_pins {core/f_reg_reg[2]/SETN}]  \
  [get_pins {core/f_reg_reg[3]/SETN}]  \
  [get_pins {core/f_reg_reg[4]/SETN}]  \
  [get_pins {core/f_reg_reg[5]/SETN}]  \
  [get_pins {core/f_reg_reg[6]/SETN}]  \
  [get_pins {core/f_reg_reg[7]/SETN}]  \
  [get_pins {core/f_reg_reg[8]/SETN}]  \
  [get_pins {core/f_reg_reg[9]/SETN}]  \
  [get_pins {core/f_reg_reg[10]/SETN}]  \
  [get_pins {core/f_reg_reg[11]/SETN}]  \
  [get_pins {core/f_reg_reg[12]/SETN}]  \
  [get_pins {core/f_reg_reg[13]/SETN}]  \
  [get_pins {core/f_reg_reg[14]/SETN}]  \
  [get_pins {core/f_reg_reg[15]/SETN}]  \
  [get_pins {core/f_reg_reg[16]/SETN}]  \
  [get_pins {core/f_reg_reg[17]/SETN}]  \
  [get_pins {core/f_reg_reg[18]/SETN}]  \
  [get_pins {core/f_reg_reg[19]/SETN}]  \
  [get_pins {core/f_reg_reg[20]/SETN}]  \
  [get_pins {core/f_reg_reg[21]/SETN}]  \
  [get_pins {core/f_reg_reg[22]/SETN}]  \
  [get_pins {core/f_reg_reg[23]/SETN}]  \
  [get_pins {core/f_reg_reg[24]/SETN}]  \
  [get_pins {core/f_reg_reg[25]/SETN}]  \
  [get_pins {core/f_reg_reg[26]/SETN}]  \
  [get_pins {core/f_reg_reg[27]/SETN}]  \
  [get_pins {core/f_reg_reg[28]/SETN}]  \
  [get_pins {core/f_reg_reg[29]/SETN}]  \
  [get_pins {core/f_reg_reg[30]/SETN}]  \
  [get_pins {core/f_reg_reg[31]/SETN}]  \
  [get_pins {core/g_reg_reg[0]/SETN}]  \
  [get_pins {core/g_reg_reg[1]/SETN}]  \
  [get_pins {core/g_reg_reg[2]/SETN}]  \
  [get_pins {core/g_reg_reg[3]/SETN}]  \
  [get_pins {core/g_reg_reg[4]/SETN}]  \
  [get_pins {core/g_reg_reg[5]/SETN}]  \
  [get_pins {core/g_reg_reg[6]/SETN}]  \
  [get_pins {core/g_reg_reg[7]/SETN}]  \
  [get_pins {core/g_reg_reg[8]/SETN}]  \
  [get_pins {core/g_reg_reg[9]/SETN}]  \
  [get_pins {core/g_reg_reg[10]/SETN}]  \
  [get_pins {core/g_reg_reg[11]/SETN}]  \
  [get_pins {core/g_reg_reg[12]/SETN}]  \
  [get_pins {core/g_reg_reg[13]/SETN}]  \
  [get_pins {core/g_reg_reg[14]/SETN}]  \
  [get_pins {core/g_reg_reg[15]/SETN}]  \
  [get_pins {core/g_reg_reg[16]/SETN}]  \
  [get_pins {core/g_reg_reg[17]/SETN}]  \
  [get_pins {core/g_reg_reg[18]/SETN}]  \
  [get_pins {core/g_reg_reg[19]/SETN}]  \
  [get_pins {core/g_reg_reg[20]/SETN}]  \
  [get_pins {core/g_reg_reg[21]/SETN}]  \
  [get_pins {core/g_reg_reg[22]/SETN}]  \
  [get_pins {core/g_reg_reg[23]/SETN}]  \
  [get_pins {core/g_reg_reg[24]/SETN}]  \
  [get_pins {core/g_reg_reg[25]/SETN}]  \
  [get_pins {core/g_reg_reg[26]/SETN}]  \
  [get_pins {core/g_reg_reg[27]/SETN}]  \
  [get_pins {core/g_reg_reg[28]/SETN}]  \
  [get_pins {core/g_reg_reg[29]/SETN}]  \
  [get_pins {core/g_reg_reg[30]/SETN}]  \
  [get_pins {core/g_reg_reg[31]/SETN}]  \
  [get_pins {core/h_reg_reg[0]/SETN}]  \
  [get_pins {core/h_reg_reg[1]/SETN}]  \
  [get_pins {core/h_reg_reg[2]/SETN}]  \
  [get_pins {core/h_reg_reg[3]/SETN}]  \
  [get_pins {core/h_reg_reg[4]/SETN}]  \
  [get_pins {core/h_reg_reg[5]/SETN}]  \
  [get_pins {core/h_reg_reg[6]/SETN}]  \
  [get_pins {core/h_reg_reg[7]/SETN}]  \
  [get_pins {core/h_reg_reg[8]/SETN}]  \
  [get_pins {core/h_reg_reg[9]/SETN}]  \
  [get_pins {core/h_reg_reg[10]/SETN}]  \
  [get_pins {core/h_reg_reg[11]/SETN}]  \
  [get_pins {core/h_reg_reg[12]/SETN}]  \
  [get_pins {core/h_reg_reg[13]/SETN}]  \
  [get_pins {core/h_reg_reg[14]/SETN}]  \
  [get_pins {core/h_reg_reg[15]/SETN}]  \
  [get_pins {core/h_reg_reg[16]/SETN}]  \
  [get_pins {core/h_reg_reg[17]/SETN}]  \
  [get_pins {core/h_reg_reg[18]/SETN}]  \
  [get_pins {core/h_reg_reg[19]/SETN}]  \
  [get_pins {core/h_reg_reg[20]/SETN}]  \
  [get_pins {core/h_reg_reg[21]/SETN}]  \
  [get_pins {core/h_reg_reg[22]/SETN}]  \
  [get_pins {core/h_reg_reg[23]/SETN}]  \
  [get_pins {core/h_reg_reg[24]/SETN}]  \
  [get_pins {core/h_reg_reg[25]/SETN}]  \
  [get_pins {core/h_reg_reg[26]/SETN}]  \
  [get_pins {core/h_reg_reg[27]/SETN}]  \
  [get_pins {core/h_reg_reg[28]/SETN}]  \
  [get_pins {core/h_reg_reg[29]/SETN}]  \
  [get_pins {core/h_reg_reg[30]/SETN}]  \
  [get_pins {core/h_reg_reg[31]/SETN}]  \
  [get_pins {core/sha256_ctrl_reg_reg[0]/SETN}]  \
  [get_pins {core/sha256_ctrl_reg_reg[1]/SETN}]  \
  [get_pins {core/t_ctr_reg_reg[0]/SETN}]  \
  [get_pins {core/t_ctr_reg_reg[1]/SETN}]  \
  [get_pins {core/t_ctr_reg_reg[2]/SETN}]  \
  [get_pins {core/t_ctr_reg_reg[3]/SETN}]  \
  [get_pins {core/t_ctr_reg_reg[4]/SETN}]  \
  [get_pins {core/t_ctr_reg_reg[5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_ctr_reg_reg[0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_ctr_reg_reg[1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_ctr_reg_reg[2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_ctr_reg_reg[3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_ctr_reg_reg[4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_ctr_reg_reg[5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[0][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[1][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[2][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[3][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[4][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[5][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[6][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[7][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[8][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[9][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[10][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[11][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[12][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[13][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[14][31]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][0]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][1]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][2]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][3]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][4]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][5]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][6]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][7]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][8]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][9]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][10]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][11]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][12]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][13]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][14]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][15]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][16]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][17]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][18]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][19]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][20]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][21]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][22]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][23]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][24]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][25]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][26]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][27]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][28]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][29]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][30]/SETN}]  \
  [get_pins {core/w_mem_inst_w_mem_reg[15][31]/SETN}]  \
  [get_pins {block_reg_reg[0][0]/SETN}]  \
  [get_pins {block_reg_reg[0][1]/SETN}]  \
  [get_pins {block_reg_reg[0][2]/SETN}]  \
  [get_pins {block_reg_reg[0][3]/SETN}]  \
  [get_pins {block_reg_reg[0][4]/SETN}]  \
  [get_pins {block_reg_reg[0][5]/SETN}]  \
  [get_pins {block_reg_reg[0][6]/SETN}]  \
  [get_pins {block_reg_reg[0][7]/SETN}]  \
  [get_pins {block_reg_reg[0][8]/SETN}]  \
  [get_pins {block_reg_reg[0][9]/SETN}]  \
  [get_pins {block_reg_reg[0][10]/SETN}]  \
  [get_pins {block_reg_reg[0][11]/SETN}]  \
  [get_pins {block_reg_reg[0][12]/SETN}]  \
  [get_pins {block_reg_reg[0][13]/SETN}]  \
  [get_pins {block_reg_reg[0][14]/SETN}]  \
  [get_pins {block_reg_reg[0][15]/SETN}]  \
  [get_pins {block_reg_reg[0][16]/SETN}]  \
  [get_pins {block_reg_reg[0][17]/SETN}]  \
  [get_pins {block_reg_reg[0][18]/SETN}]  \
  [get_pins {block_reg_reg[0][19]/SETN}]  \
  [get_pins {block_reg_reg[0][20]/SETN}]  \
  [get_pins {block_reg_reg[0][21]/SETN}]  \
  [get_pins {block_reg_reg[0][22]/SETN}]  \
  [get_pins {block_reg_reg[0][23]/SETN}]  \
  [get_pins {block_reg_reg[0][24]/SETN}]  \
  [get_pins {block_reg_reg[0][25]/SETN}]  \
  [get_pins {block_reg_reg[0][26]/SETN}]  \
  [get_pins {block_reg_reg[0][27]/SETN}]  \
  [get_pins {block_reg_reg[0][28]/SETN}]  \
  [get_pins {block_reg_reg[0][29]/SETN}]  \
  [get_pins {block_reg_reg[0][30]/SETN}]  \
  [get_pins {block_reg_reg[0][31]/SETN}]  \
  [get_pins {block_reg_reg[1][0]/SETN}]  \
  [get_pins {block_reg_reg[1][1]/SETN}]  \
  [get_pins {block_reg_reg[1][2]/SETN}]  \
  [get_pins {block_reg_reg[1][3]/SETN}]  \
  [get_pins {block_reg_reg[1][4]/SETN}]  \
  [get_pins {block_reg_reg[1][5]/SETN}]  \
  [get_pins {block_reg_reg[1][6]/SETN}]  \
  [get_pins {block_reg_reg[1][7]/SETN}]  \
  [get_pins {block_reg_reg[1][8]/SETN}]  \
  [get_pins {block_reg_reg[1][9]/SETN}]  \
  [get_pins {block_reg_reg[1][10]/SETN}]  \
  [get_pins {block_reg_reg[1][11]/SETN}]  \
  [get_pins {block_reg_reg[1][12]/SETN}]  \
  [get_pins {block_reg_reg[1][13]/SETN}]  \
  [get_pins {block_reg_reg[1][14]/SETN}]  \
  [get_pins {block_reg_reg[1][15]/SETN}]  \
  [get_pins {block_reg_reg[1][16]/SETN}]  \
  [get_pins {block_reg_reg[1][17]/SETN}]  \
  [get_pins {block_reg_reg[1][18]/SETN}]  \
  [get_pins {block_reg_reg[1][19]/SETN}]  \
  [get_pins {block_reg_reg[1][20]/SETN}]  \
  [get_pins {block_reg_reg[1][21]/SETN}]  \
  [get_pins {block_reg_reg[1][22]/SETN}]  \
  [get_pins {block_reg_reg[1][23]/SETN}]  \
  [get_pins {block_reg_reg[1][24]/SETN}]  \
  [get_pins {block_reg_reg[1][25]/SETN}]  \
  [get_pins {block_reg_reg[1][26]/SETN}]  \
  [get_pins {block_reg_reg[1][27]/SETN}]  \
  [get_pins {block_reg_reg[1][28]/SETN}]  \
  [get_pins {block_reg_reg[1][29]/SETN}]  \
  [get_pins {block_reg_reg[1][30]/SETN}]  \
  [get_pins {block_reg_reg[1][31]/SETN}]  \
  [get_pins {block_reg_reg[2][0]/SETN}]  \
  [get_pins {block_reg_reg[2][1]/SETN}]  \
  [get_pins {block_reg_reg[2][2]/SETN}]  \
  [get_pins {block_reg_reg[2][3]/SETN}]  \
  [get_pins {block_reg_reg[2][4]/SETN}]  \
  [get_pins {block_reg_reg[2][5]/SETN}]  \
  [get_pins {block_reg_reg[2][6]/SETN}]  \
  [get_pins {block_reg_reg[2][7]/SETN}]  \
  [get_pins {block_reg_reg[2][8]/SETN}]  \
  [get_pins {block_reg_reg[2][9]/SETN}]  \
  [get_pins {block_reg_reg[2][10]/SETN}]  \
  [get_pins {block_reg_reg[2][11]/SETN}]  \
  [get_pins {block_reg_reg[2][12]/SETN}]  \
  [get_pins {block_reg_reg[2][13]/SETN}]  \
  [get_pins {block_reg_reg[2][14]/SETN}]  \
  [get_pins {block_reg_reg[2][15]/SETN}]  \
  [get_pins {block_reg_reg[2][16]/SETN}]  \
  [get_pins {block_reg_reg[2][17]/SETN}]  \
  [get_pins {block_reg_reg[2][18]/SETN}]  \
  [get_pins {block_reg_reg[2][19]/SETN}]  \
  [get_pins {block_reg_reg[2][20]/SETN}]  \
  [get_pins {block_reg_reg[2][21]/SETN}]  \
  [get_pins {block_reg_reg[2][22]/SETN}]  \
  [get_pins {block_reg_reg[2][23]/SETN}]  \
  [get_pins {block_reg_reg[2][24]/SETN}]  \
  [get_pins {block_reg_reg[2][25]/SETN}]  \
  [get_pins {block_reg_reg[2][26]/SETN}]  \
  [get_pins {block_reg_reg[2][27]/SETN}]  \
  [get_pins {block_reg_reg[2][28]/SETN}]  \
  [get_pins {block_reg_reg[2][29]/SETN}]  \
  [get_pins {block_reg_reg[2][30]/SETN}]  \
  [get_pins {block_reg_reg[2][31]/SETN}]  \
  [get_pins {block_reg_reg[3][0]/SETN}]  \
  [get_pins {block_reg_reg[3][1]/SETN}]  \
  [get_pins {block_reg_reg[3][2]/SETN}]  \
  [get_pins {block_reg_reg[3][3]/SETN}]  \
  [get_pins {block_reg_reg[3][4]/SETN}]  \
  [get_pins {block_reg_reg[3][5]/SETN}]  \
  [get_pins {block_reg_reg[3][6]/SETN}]  \
  [get_pins {block_reg_reg[3][7]/SETN}]  \
  [get_pins {block_reg_reg[3][8]/SETN}]  \
  [get_pins {block_reg_reg[3][9]/SETN}]  \
  [get_pins {block_reg_reg[3][10]/SETN}]  \
  [get_pins {block_reg_reg[3][11]/SETN}]  \
  [get_pins {block_reg_reg[3][12]/SETN}]  \
  [get_pins {block_reg_reg[3][13]/SETN}]  \
  [get_pins {block_reg_reg[3][14]/SETN}]  \
  [get_pins {block_reg_reg[3][15]/SETN}]  \
  [get_pins {block_reg_reg[3][16]/SETN}]  \
  [get_pins {block_reg_reg[3][17]/SETN}]  \
  [get_pins {block_reg_reg[3][18]/SETN}]  \
  [get_pins {block_reg_reg[3][19]/SETN}]  \
  [get_pins {block_reg_reg[3][20]/SETN}]  \
  [get_pins {block_reg_reg[3][21]/SETN}]  \
  [get_pins {block_reg_reg[3][22]/SETN}]  \
  [get_pins {block_reg_reg[3][23]/SETN}]  \
  [get_pins {block_reg_reg[3][24]/SETN}]  \
  [get_pins {block_reg_reg[3][25]/SETN}]  \
  [get_pins {block_reg_reg[3][26]/SETN}]  \
  [get_pins {block_reg_reg[3][27]/SETN}]  \
  [get_pins {block_reg_reg[3][28]/SETN}]  \
  [get_pins {block_reg_reg[3][29]/SETN}]  \
  [get_pins {block_reg_reg[3][30]/SETN}]  \
  [get_pins {block_reg_reg[3][31]/SETN}]  \
  [get_pins {block_reg_reg[4][0]/SETN}]  \
  [get_pins {block_reg_reg[4][1]/SETN}]  \
  [get_pins {block_reg_reg[4][2]/SETN}]  \
  [get_pins {block_reg_reg[4][3]/SETN}]  \
  [get_pins {block_reg_reg[4][4]/SETN}]  \
  [get_pins {block_reg_reg[4][5]/SETN}]  \
  [get_pins {block_reg_reg[4][6]/SETN}]  \
  [get_pins {block_reg_reg[4][7]/SETN}]  \
  [get_pins {block_reg_reg[4][8]/SETN}]  \
  [get_pins {block_reg_reg[4][9]/SETN}]  \
  [get_pins {block_reg_reg[4][10]/SETN}]  \
  [get_pins {block_reg_reg[4][11]/SETN}]  \
  [get_pins {block_reg_reg[4][12]/SETN}]  \
  [get_pins {block_reg_reg[4][13]/SETN}]  \
  [get_pins {block_reg_reg[4][14]/SETN}]  \
  [get_pins {block_reg_reg[4][15]/SETN}]  \
  [get_pins {block_reg_reg[4][16]/SETN}]  \
  [get_pins {block_reg_reg[4][17]/SETN}]  \
  [get_pins {block_reg_reg[4][18]/SETN}]  \
  [get_pins {block_reg_reg[4][19]/SETN}]  \
  [get_pins {block_reg_reg[4][20]/SETN}]  \
  [get_pins {block_reg_reg[4][21]/SETN}]  \
  [get_pins {block_reg_reg[4][22]/SETN}]  \
  [get_pins {block_reg_reg[4][23]/SETN}]  \
  [get_pins {block_reg_reg[4][24]/SETN}]  \
  [get_pins {block_reg_reg[4][25]/SETN}]  \
  [get_pins {block_reg_reg[4][26]/SETN}]  \
  [get_pins {block_reg_reg[4][27]/SETN}]  \
  [get_pins {block_reg_reg[4][28]/SETN}]  \
  [get_pins {block_reg_reg[4][29]/SETN}]  \
  [get_pins {block_reg_reg[4][30]/SETN}]  \
  [get_pins {block_reg_reg[4][31]/SETN}]  \
  [get_pins {block_reg_reg[5][0]/SETN}]  \
  [get_pins {block_reg_reg[5][1]/SETN}]  \
  [get_pins {block_reg_reg[5][2]/SETN}]  \
  [get_pins {block_reg_reg[5][3]/SETN}]  \
  [get_pins {block_reg_reg[5][4]/SETN}]  \
  [get_pins {block_reg_reg[5][5]/SETN}]  \
  [get_pins {block_reg_reg[5][6]/SETN}]  \
  [get_pins {block_reg_reg[5][7]/SETN}]  \
  [get_pins {block_reg_reg[5][8]/SETN}]  \
  [get_pins {block_reg_reg[5][9]/SETN}]  \
  [get_pins {block_reg_reg[5][10]/SETN}]  \
  [get_pins {block_reg_reg[5][11]/SETN}]  \
  [get_pins {block_reg_reg[5][12]/SETN}]  \
  [get_pins {block_reg_reg[5][13]/SETN}]  \
  [get_pins {block_reg_reg[5][14]/SETN}]  \
  [get_pins {block_reg_reg[5][15]/SETN}]  \
  [get_pins {block_reg_reg[5][16]/SETN}]  \
  [get_pins {block_reg_reg[5][17]/SETN}]  \
  [get_pins {block_reg_reg[5][18]/SETN}]  \
  [get_pins {block_reg_reg[5][19]/SETN}]  \
  [get_pins {block_reg_reg[5][20]/SETN}]  \
  [get_pins {block_reg_reg[5][21]/SETN}]  \
  [get_pins {block_reg_reg[5][22]/SETN}]  \
  [get_pins {block_reg_reg[5][23]/SETN}]  \
  [get_pins {block_reg_reg[5][24]/SETN}]  \
  [get_pins {block_reg_reg[5][25]/SETN}]  \
  [get_pins {block_reg_reg[5][26]/SETN}]  \
  [get_pins {block_reg_reg[5][27]/SETN}]  \
  [get_pins {block_reg_reg[5][28]/SETN}]  \
  [get_pins {block_reg_reg[5][29]/SETN}]  \
  [get_pins {block_reg_reg[5][30]/SETN}]  \
  [get_pins {block_reg_reg[5][31]/SETN}]  \
  [get_pins {block_reg_reg[6][0]/SETN}]  \
  [get_pins {block_reg_reg[6][1]/SETN}]  \
  [get_pins {block_reg_reg[6][2]/SETN}]  \
  [get_pins {block_reg_reg[6][3]/SETN}]  \
  [get_pins {block_reg_reg[6][4]/SETN}]  \
  [get_pins {block_reg_reg[6][5]/SETN}]  \
  [get_pins {block_reg_reg[6][6]/SETN}]  \
  [get_pins {block_reg_reg[6][7]/SETN}]  \
  [get_pins {block_reg_reg[6][8]/SETN}]  \
  [get_pins {block_reg_reg[6][9]/SETN}]  \
  [get_pins {block_reg_reg[6][10]/SETN}]  \
  [get_pins {block_reg_reg[6][11]/SETN}]  \
  [get_pins {block_reg_reg[6][12]/SETN}]  \
  [get_pins {block_reg_reg[6][13]/SETN}]  \
  [get_pins {block_reg_reg[6][14]/SETN}]  \
  [get_pins {block_reg_reg[6][15]/SETN}]  \
  [get_pins {block_reg_reg[6][16]/SETN}]  \
  [get_pins {block_reg_reg[6][17]/SETN}]  \
  [get_pins {block_reg_reg[6][18]/SETN}]  \
  [get_pins {block_reg_reg[6][19]/SETN}]  \
  [get_pins {block_reg_reg[6][20]/SETN}]  \
  [get_pins {block_reg_reg[6][21]/SETN}]  \
  [get_pins {block_reg_reg[6][22]/SETN}]  \
  [get_pins {block_reg_reg[6][23]/SETN}]  \
  [get_pins {block_reg_reg[6][24]/SETN}]  \
  [get_pins {block_reg_reg[6][25]/SETN}]  \
  [get_pins {block_reg_reg[6][26]/SETN}]  \
  [get_pins {block_reg_reg[6][27]/SETN}]  \
  [get_pins {block_reg_reg[6][28]/SETN}]  \
  [get_pins {block_reg_reg[6][29]/SETN}]  \
  [get_pins {block_reg_reg[6][30]/SETN}]  \
  [get_pins {block_reg_reg[6][31]/SETN}]  \
  [get_pins {block_reg_reg[7][0]/SETN}]  \
  [get_pins {block_reg_reg[7][1]/SETN}]  \
  [get_pins {block_reg_reg[7][2]/SETN}]  \
  [get_pins {block_reg_reg[7][3]/SETN}]  \
  [get_pins {block_reg_reg[7][4]/SETN}]  \
  [get_pins {block_reg_reg[7][5]/SETN}]  \
  [get_pins {block_reg_reg[7][6]/SETN}]  \
  [get_pins {block_reg_reg[7][7]/SETN}]  \
  [get_pins {block_reg_reg[7][8]/SETN}]  \
  [get_pins {block_reg_reg[7][9]/SETN}]  \
  [get_pins {block_reg_reg[7][10]/SETN}]  \
  [get_pins {block_reg_reg[7][11]/SETN}]  \
  [get_pins {block_reg_reg[7][12]/SETN}]  \
  [get_pins {block_reg_reg[7][13]/SETN}]  \
  [get_pins {block_reg_reg[7][14]/SETN}]  \
  [get_pins {block_reg_reg[7][15]/SETN}]  \
  [get_pins {block_reg_reg[7][16]/SETN}]  \
  [get_pins {block_reg_reg[7][17]/SETN}]  \
  [get_pins {block_reg_reg[7][18]/SETN}]  \
  [get_pins {block_reg_reg[7][19]/SETN}]  \
  [get_pins {block_reg_reg[7][20]/SETN}]  \
  [get_pins {block_reg_reg[7][21]/SETN}]  \
  [get_pins {block_reg_reg[7][22]/SETN}]  \
  [get_pins {block_reg_reg[7][23]/SETN}]  \
  [get_pins {block_reg_reg[7][24]/SETN}]  \
  [get_pins {block_reg_reg[7][25]/SETN}]  \
  [get_pins {block_reg_reg[7][26]/SETN}]  \
  [get_pins {block_reg_reg[7][27]/SETN}]  \
  [get_pins {block_reg_reg[7][28]/SETN}]  \
  [get_pins {block_reg_reg[7][29]/SETN}]  \
  [get_pins {block_reg_reg[7][30]/SETN}]  \
  [get_pins {block_reg_reg[7][31]/SETN}]  \
  [get_pins {block_reg_reg[8][0]/SETN}]  \
  [get_pins {block_reg_reg[8][1]/SETN}]  \
  [get_pins {block_reg_reg[8][2]/SETN}]  \
  [get_pins {block_reg_reg[8][3]/SETN}]  \
  [get_pins {block_reg_reg[8][4]/SETN}]  \
  [get_pins {block_reg_reg[8][5]/SETN}]  \
  [get_pins {block_reg_reg[8][6]/SETN}]  \
  [get_pins {block_reg_reg[8][7]/SETN}]  \
  [get_pins {block_reg_reg[8][8]/SETN}]  \
  [get_pins {block_reg_reg[8][9]/SETN}]  \
  [get_pins {block_reg_reg[8][10]/SETN}]  \
  [get_pins {block_reg_reg[8][11]/SETN}]  \
  [get_pins {block_reg_reg[8][12]/SETN}]  \
  [get_pins {block_reg_reg[8][13]/SETN}]  \
  [get_pins {block_reg_reg[8][14]/SETN}]  \
  [get_pins {block_reg_reg[8][15]/SETN}]  \
  [get_pins {block_reg_reg[8][16]/SETN}]  \
  [get_pins {block_reg_reg[8][17]/SETN}]  \
  [get_pins {block_reg_reg[8][18]/SETN}]  \
  [get_pins {block_reg_reg[8][19]/SETN}]  \
  [get_pins {block_reg_reg[8][20]/SETN}]  \
  [get_pins {block_reg_reg[8][21]/SETN}]  \
  [get_pins {block_reg_reg[8][22]/SETN}]  \
  [get_pins {block_reg_reg[8][23]/SETN}]  \
  [get_pins {block_reg_reg[8][24]/SETN}]  \
  [get_pins {block_reg_reg[8][25]/SETN}]  \
  [get_pins {block_reg_reg[8][26]/SETN}]  \
  [get_pins {block_reg_reg[8][27]/SETN}]  \
  [get_pins {block_reg_reg[8][28]/SETN}]  \
  [get_pins {block_reg_reg[8][29]/SETN}]  \
  [get_pins {block_reg_reg[8][30]/SETN}]  \
  [get_pins {block_reg_reg[8][31]/SETN}]  \
  [get_pins {block_reg_reg[9][0]/SETN}]  \
  [get_pins {block_reg_reg[9][1]/SETN}]  \
  [get_pins {block_reg_reg[9][2]/SETN}]  \
  [get_pins {block_reg_reg[9][3]/SETN}]  \
  [get_pins {block_reg_reg[9][4]/SETN}]  \
  [get_pins {block_reg_reg[9][5]/SETN}]  \
  [get_pins {block_reg_reg[9][6]/SETN}]  \
  [get_pins {block_reg_reg[9][7]/SETN}]  \
  [get_pins {block_reg_reg[9][8]/SETN}]  \
  [get_pins {block_reg_reg[9][9]/SETN}]  \
  [get_pins {block_reg_reg[9][10]/SETN}]  \
  [get_pins {block_reg_reg[9][11]/SETN}]  \
  [get_pins {block_reg_reg[9][12]/SETN}]  \
  [get_pins {block_reg_reg[9][13]/SETN}]  \
  [get_pins {block_reg_reg[9][14]/SETN}]  \
  [get_pins {block_reg_reg[9][15]/SETN}]  \
  [get_pins {block_reg_reg[9][16]/SETN}]  \
  [get_pins {block_reg_reg[9][17]/SETN}]  \
  [get_pins {block_reg_reg[9][18]/SETN}]  \
  [get_pins {block_reg_reg[9][19]/SETN}]  \
  [get_pins {block_reg_reg[9][20]/SETN}]  \
  [get_pins {block_reg_reg[9][21]/SETN}]  \
  [get_pins {block_reg_reg[9][22]/SETN}]  \
  [get_pins {block_reg_reg[9][23]/SETN}]  \
  [get_pins {block_reg_reg[9][24]/SETN}]  \
  [get_pins {block_reg_reg[9][25]/SETN}]  \
  [get_pins {block_reg_reg[9][26]/SETN}]  \
  [get_pins {block_reg_reg[9][27]/SETN}]  \
  [get_pins {block_reg_reg[9][28]/SETN}]  \
  [get_pins {block_reg_reg[9][29]/SETN}]  \
  [get_pins {block_reg_reg[9][30]/SETN}]  \
  [get_pins {block_reg_reg[9][31]/SETN}]  \
  [get_pins {block_reg_reg[10][0]/SETN}]  \
  [get_pins {block_reg_reg[10][1]/SETN}]  \
  [get_pins {block_reg_reg[10][2]/SETN}]  \
  [get_pins {block_reg_reg[10][3]/SETN}]  \
  [get_pins {block_reg_reg[10][4]/SETN}]  \
  [get_pins {block_reg_reg[10][5]/SETN}]  \
  [get_pins {block_reg_reg[10][6]/SETN}]  \
  [get_pins {block_reg_reg[10][7]/SETN}]  \
  [get_pins {block_reg_reg[10][8]/SETN}]  \
  [get_pins {block_reg_reg[10][9]/SETN}]  \
  [get_pins {block_reg_reg[10][10]/SETN}]  \
  [get_pins {block_reg_reg[10][11]/SETN}]  \
  [get_pins {block_reg_reg[10][12]/SETN}]  \
  [get_pins {block_reg_reg[10][13]/SETN}]  \
  [get_pins {block_reg_reg[10][14]/SETN}]  \
  [get_pins {block_reg_reg[10][15]/SETN}]  \
  [get_pins {block_reg_reg[10][16]/SETN}]  \
  [get_pins {block_reg_reg[10][17]/SETN}]  \
  [get_pins {block_reg_reg[10][18]/SETN}]  \
  [get_pins {block_reg_reg[10][19]/SETN}]  \
  [get_pins {block_reg_reg[10][20]/SETN}]  \
  [get_pins {block_reg_reg[10][21]/SETN}]  \
  [get_pins {block_reg_reg[10][22]/SETN}]  \
  [get_pins {block_reg_reg[10][23]/SETN}]  \
  [get_pins {block_reg_reg[10][24]/SETN}]  \
  [get_pins {block_reg_reg[10][25]/SETN}]  \
  [get_pins {block_reg_reg[10][26]/SETN}]  \
  [get_pins {block_reg_reg[10][27]/SETN}]  \
  [get_pins {block_reg_reg[10][28]/SETN}]  \
  [get_pins {block_reg_reg[10][29]/SETN}]  \
  [get_pins {block_reg_reg[10][30]/SETN}]  \
  [get_pins {block_reg_reg[10][31]/SETN}]  \
  [get_pins {block_reg_reg[11][0]/SETN}]  \
  [get_pins {block_reg_reg[11][1]/SETN}]  \
  [get_pins {block_reg_reg[11][2]/SETN}]  \
  [get_pins {block_reg_reg[11][3]/SETN}]  \
  [get_pins {block_reg_reg[11][4]/SETN}]  \
  [get_pins {block_reg_reg[11][5]/SETN}]  \
  [get_pins {block_reg_reg[11][6]/SETN}]  \
  [get_pins {block_reg_reg[11][7]/SETN}]  \
  [get_pins {block_reg_reg[11][8]/SETN}]  \
  [get_pins {block_reg_reg[11][9]/SETN}]  \
  [get_pins {block_reg_reg[11][10]/SETN}]  \
  [get_pins {block_reg_reg[11][11]/SETN}]  \
  [get_pins {block_reg_reg[11][12]/SETN}]  \
  [get_pins {block_reg_reg[11][13]/SETN}]  \
  [get_pins {block_reg_reg[11][14]/SETN}]  \
  [get_pins {block_reg_reg[11][15]/SETN}]  \
  [get_pins {block_reg_reg[11][16]/SETN}]  \
  [get_pins {block_reg_reg[11][17]/SETN}]  \
  [get_pins {block_reg_reg[11][18]/SETN}]  \
  [get_pins {block_reg_reg[11][19]/SETN}]  \
  [get_pins {block_reg_reg[11][20]/SETN}]  \
  [get_pins {block_reg_reg[11][21]/SETN}]  \
  [get_pins {block_reg_reg[11][22]/SETN}]  \
  [get_pins {block_reg_reg[11][23]/SETN}]  \
  [get_pins {block_reg_reg[11][24]/SETN}]  \
  [get_pins {block_reg_reg[11][25]/SETN}]  \
  [get_pins {block_reg_reg[11][26]/SETN}]  \
  [get_pins {block_reg_reg[11][27]/SETN}]  \
  [get_pins {block_reg_reg[11][28]/SETN}]  \
  [get_pins {block_reg_reg[11][29]/SETN}]  \
  [get_pins {block_reg_reg[11][30]/SETN}]  \
  [get_pins {block_reg_reg[11][31]/SETN}]  \
  [get_pins {block_reg_reg[12][0]/SETN}]  \
  [get_pins {block_reg_reg[12][1]/SETN}]  \
  [get_pins {block_reg_reg[12][2]/SETN}]  \
  [get_pins {block_reg_reg[12][3]/SETN}]  \
  [get_pins {block_reg_reg[12][4]/SETN}]  \
  [get_pins {block_reg_reg[12][5]/SETN}]  \
  [get_pins {block_reg_reg[12][6]/SETN}]  \
  [get_pins {block_reg_reg[12][7]/SETN}]  \
  [get_pins {block_reg_reg[12][8]/SETN}]  \
  [get_pins {block_reg_reg[12][9]/SETN}]  \
  [get_pins {block_reg_reg[12][10]/SETN}]  \
  [get_pins {block_reg_reg[12][11]/SETN}]  \
  [get_pins {block_reg_reg[12][12]/SETN}]  \
  [get_pins {block_reg_reg[12][13]/SETN}]  \
  [get_pins {block_reg_reg[12][14]/SETN}]  \
  [get_pins {block_reg_reg[12][15]/SETN}]  \
  [get_pins {block_reg_reg[12][16]/SETN}]  \
  [get_pins {block_reg_reg[12][17]/SETN}]  \
  [get_pins {block_reg_reg[12][18]/SETN}]  \
  [get_pins {block_reg_reg[12][19]/SETN}]  \
  [get_pins {block_reg_reg[12][20]/SETN}]  \
  [get_pins {block_reg_reg[12][21]/SETN}]  \
  [get_pins {block_reg_reg[12][22]/SETN}]  \
  [get_pins {block_reg_reg[12][23]/SETN}]  \
  [get_pins {block_reg_reg[12][24]/SETN}]  \
  [get_pins {block_reg_reg[12][25]/SETN}]  \
  [get_pins {block_reg_reg[12][26]/SETN}]  \
  [get_pins {block_reg_reg[12][27]/SETN}]  \
  [get_pins {block_reg_reg[12][28]/SETN}]  \
  [get_pins {block_reg_reg[12][29]/SETN}]  \
  [get_pins {block_reg_reg[12][30]/SETN}]  \
  [get_pins {block_reg_reg[12][31]/SETN}]  \
  [get_pins {block_reg_reg[13][0]/SETN}]  \
  [get_pins {block_reg_reg[13][1]/SETN}]  \
  [get_pins {block_reg_reg[13][2]/SETN}]  \
  [get_pins {block_reg_reg[13][3]/SETN}]  \
  [get_pins {block_reg_reg[13][4]/SETN}]  \
  [get_pins {block_reg_reg[13][5]/SETN}]  \
  [get_pins {block_reg_reg[13][6]/SETN}]  \
  [get_pins {block_reg_reg[13][7]/SETN}]  \
  [get_pins {block_reg_reg[13][8]/SETN}]  \
  [get_pins {block_reg_reg[13][9]/SETN}]  \
  [get_pins {block_reg_reg[13][10]/SETN}]  \
  [get_pins {block_reg_reg[13][11]/SETN}]  \
  [get_pins {block_reg_reg[13][12]/SETN}]  \
  [get_pins {block_reg_reg[13][13]/SETN}]  \
  [get_pins {block_reg_reg[13][14]/SETN}]  \
  [get_pins {block_reg_reg[13][15]/SETN}]  \
  [get_pins {block_reg_reg[13][16]/SETN}]  \
  [get_pins {block_reg_reg[13][17]/SETN}]  \
  [get_pins {block_reg_reg[13][18]/SETN}]  \
  [get_pins {block_reg_reg[13][19]/SETN}]  \
  [get_pins {block_reg_reg[13][20]/SETN}]  \
  [get_pins {block_reg_reg[13][21]/SETN}]  \
  [get_pins {block_reg_reg[13][22]/SETN}]  \
  [get_pins {block_reg_reg[13][23]/SETN}]  \
  [get_pins {block_reg_reg[13][24]/SETN}]  \
  [get_pins {block_reg_reg[13][25]/SETN}]  \
  [get_pins {block_reg_reg[13][26]/SETN}]  \
  [get_pins {block_reg_reg[13][27]/SETN}]  \
  [get_pins {block_reg_reg[13][28]/SETN}]  \
  [get_pins {block_reg_reg[13][29]/SETN}]  \
  [get_pins {block_reg_reg[13][30]/SETN}]  \
  [get_pins {block_reg_reg[13][31]/SETN}]  \
  [get_pins {block_reg_reg[14][0]/SETN}]  \
  [get_pins {block_reg_reg[14][1]/SETN}]  \
  [get_pins {block_reg_reg[14][2]/SETN}]  \
  [get_pins {block_reg_reg[14][3]/SETN}]  \
  [get_pins {block_reg_reg[14][4]/SETN}]  \
  [get_pins {block_reg_reg[14][5]/SETN}]  \
  [get_pins {block_reg_reg[14][6]/SETN}]  \
  [get_pins {block_reg_reg[14][7]/SETN}]  \
  [get_pins {block_reg_reg[14][8]/SETN}]  \
  [get_pins {block_reg_reg[14][9]/SETN}]  \
  [get_pins {block_reg_reg[14][10]/SETN}]  \
  [get_pins {block_reg_reg[14][11]/SETN}]  \
  [get_pins {block_reg_reg[14][12]/SETN}]  \
  [get_pins {block_reg_reg[14][13]/SETN}]  \
  [get_pins {block_reg_reg[14][14]/SETN}]  \
  [get_pins {block_reg_reg[14][15]/SETN}]  \
  [get_pins {block_reg_reg[14][16]/SETN}]  \
  [get_pins {block_reg_reg[14][17]/SETN}]  \
  [get_pins {block_reg_reg[14][18]/SETN}]  \
  [get_pins {block_reg_reg[14][19]/SETN}]  \
  [get_pins {block_reg_reg[14][20]/SETN}]  \
  [get_pins {block_reg_reg[14][21]/SETN}]  \
  [get_pins {block_reg_reg[14][22]/SETN}]  \
  [get_pins {block_reg_reg[14][23]/SETN}]  \
  [get_pins {block_reg_reg[14][24]/SETN}]  \
  [get_pins {block_reg_reg[14][25]/SETN}]  \
  [get_pins {block_reg_reg[14][26]/SETN}]  \
  [get_pins {block_reg_reg[14][27]/SETN}]  \
  [get_pins {block_reg_reg[14][28]/SETN}]  \
  [get_pins {block_reg_reg[14][29]/SETN}]  \
  [get_pins {block_reg_reg[14][30]/SETN}]  \
  [get_pins {block_reg_reg[14][31]/SETN}]  \
  [get_pins {block_reg_reg[15][0]/SETN}]  \
  [get_pins {block_reg_reg[15][1]/SETN}]  \
  [get_pins {block_reg_reg[15][2]/SETN}]  \
  [get_pins {block_reg_reg[15][3]/SETN}]  \
  [get_pins {block_reg_reg[15][4]/SETN}]  \
  [get_pins {block_reg_reg[15][5]/SETN}]  \
  [get_pins {block_reg_reg[15][6]/SETN}]  \
  [get_pins {block_reg_reg[15][7]/SETN}]  \
  [get_pins {block_reg_reg[15][8]/SETN}]  \
  [get_pins {block_reg_reg[15][9]/SETN}]  \
  [get_pins {block_reg_reg[15][10]/SETN}]  \
  [get_pins {block_reg_reg[15][11]/SETN}]  \
  [get_pins {block_reg_reg[15][12]/SETN}]  \
  [get_pins {block_reg_reg[15][13]/SETN}]  \
  [get_pins {block_reg_reg[15][14]/SETN}]  \
  [get_pins {block_reg_reg[15][15]/SETN}]  \
  [get_pins {block_reg_reg[15][16]/SETN}]  \
  [get_pins {block_reg_reg[15][17]/SETN}]  \
  [get_pins {block_reg_reg[15][18]/SETN}]  \
  [get_pins {block_reg_reg[15][19]/SETN}]  \
  [get_pins {block_reg_reg[15][20]/SETN}]  \
  [get_pins {block_reg_reg[15][21]/SETN}]  \
  [get_pins {block_reg_reg[15][22]/SETN}]  \
  [get_pins {block_reg_reg[15][23]/SETN}]  \
  [get_pins {block_reg_reg[15][24]/SETN}]  \
  [get_pins {block_reg_reg[15][25]/SETN}]  \
  [get_pins {block_reg_reg[15][26]/SETN}]  \
  [get_pins {block_reg_reg[15][27]/SETN}]  \
  [get_pins {block_reg_reg[15][28]/SETN}]  \
  [get_pins {block_reg_reg[15][29]/SETN}]  \
  [get_pins {block_reg_reg[15][30]/SETN}]  \
  [get_pins {block_reg_reg[15][31]/SETN}]  \
  [get_pins {digest_reg_reg[0]/SETN}]  \
  [get_pins {digest_reg_reg[1]/SETN}]  \
  [get_pins {digest_reg_reg[2]/SETN}]  \
  [get_pins {digest_reg_reg[3]/SETN}]  \
  [get_pins {digest_reg_reg[4]/SETN}]  \
  [get_pins {digest_reg_reg[5]/SETN}]  \
  [get_pins {digest_reg_reg[6]/SETN}]  \
  [get_pins {digest_reg_reg[7]/SETN}]  \
  [get_pins {digest_reg_reg[8]/SETN}]  \
  [get_pins {digest_reg_reg[9]/SETN}]  \
  [get_pins {digest_reg_reg[10]/SETN}]  \
  [get_pins {digest_reg_reg[11]/SETN}]  \
  [get_pins {digest_reg_reg[12]/SETN}]  \
  [get_pins {digest_reg_reg[13]/SETN}]  \
  [get_pins {digest_reg_reg[14]/SETN}]  \
  [get_pins {digest_reg_reg[15]/SETN}]  \
  [get_pins {digest_reg_reg[16]/SETN}]  \
  [get_pins {digest_reg_reg[17]/SETN}]  \
  [get_pins {digest_reg_reg[18]/SETN}]  \
  [get_pins {digest_reg_reg[19]/SETN}]  \
  [get_pins {digest_reg_reg[20]/SETN}]  \
  [get_pins {digest_reg_reg[21]/SETN}]  \
  [get_pins {digest_reg_reg[22]/SETN}]  \
  [get_pins {digest_reg_reg[23]/SETN}]  \
  [get_pins {digest_reg_reg[24]/SETN}]  \
  [get_pins {digest_reg_reg[25]/SETN}]  \
  [get_pins {digest_reg_reg[26]/SETN}]  \
  [get_pins {digest_reg_reg[27]/SETN}]  \
  [get_pins {digest_reg_reg[28]/SETN}]  \
  [get_pins {digest_reg_reg[29]/SETN}]  \
  [get_pins {digest_reg_reg[30]/SETN}]  \
  [get_pins {digest_reg_reg[31]/SETN}]  \
  [get_pins {digest_reg_reg[32]/SETN}]  \
  [get_pins {digest_reg_reg[33]/SETN}]  \
  [get_pins {digest_reg_reg[34]/SETN}]  \
  [get_pins {digest_reg_reg[35]/SETN}]  \
  [get_pins {digest_reg_reg[36]/SETN}]  \
  [get_pins {digest_reg_reg[37]/SETN}]  \
  [get_pins {digest_reg_reg[38]/SETN}]  \
  [get_pins {digest_reg_reg[39]/SETN}]  \
  [get_pins {digest_reg_reg[40]/SETN}]  \
  [get_pins {digest_reg_reg[41]/SETN}]  \
  [get_pins {digest_reg_reg[42]/SETN}]  \
  [get_pins {digest_reg_reg[43]/SETN}]  \
  [get_pins {digest_reg_reg[44]/SETN}]  \
  [get_pins {digest_reg_reg[45]/SETN}]  \
  [get_pins {digest_reg_reg[46]/SETN}]  \
  [get_pins {digest_reg_reg[47]/SETN}]  \
  [get_pins {digest_reg_reg[48]/SETN}]  \
  [get_pins {digest_reg_reg[49]/SETN}]  \
  [get_pins {digest_reg_reg[50]/SETN}]  \
  [get_pins {digest_reg_reg[51]/SETN}]  \
  [get_pins {digest_reg_reg[52]/SETN}]  \
  [get_pins {digest_reg_reg[53]/SETN}]  \
  [get_pins {digest_reg_reg[54]/SETN}]  \
  [get_pins {digest_reg_reg[55]/SETN}]  \
  [get_pins {digest_reg_reg[56]/SETN}]  \
  [get_pins {digest_reg_reg[57]/SETN}]  \
  [get_pins {digest_reg_reg[58]/SETN}]  \
  [get_pins {digest_reg_reg[59]/SETN}]  \
  [get_pins {digest_reg_reg[60]/SETN}]  \
  [get_pins {digest_reg_reg[61]/SETN}]  \
  [get_pins {digest_reg_reg[62]/SETN}]  \
  [get_pins {digest_reg_reg[63]/SETN}]  \
  [get_pins {digest_reg_reg[64]/SETN}]  \
  [get_pins {digest_reg_reg[65]/SETN}]  \
  [get_pins {digest_reg_reg[66]/SETN}]  \
  [get_pins {digest_reg_reg[67]/SETN}]  \
  [get_pins {digest_reg_reg[68]/SETN}]  \
  [get_pins {digest_reg_reg[69]/SETN}]  \
  [get_pins {digest_reg_reg[70]/SETN}]  \
  [get_pins {digest_reg_reg[71]/SETN}]  \
  [get_pins {digest_reg_reg[72]/SETN}]  \
  [get_pins {digest_reg_reg[73]/SETN}]  \
  [get_pins {digest_reg_reg[74]/SETN}]  \
  [get_pins {digest_reg_reg[75]/SETN}]  \
  [get_pins {digest_reg_reg[76]/SETN}]  \
  [get_pins {digest_reg_reg[77]/SETN}]  \
  [get_pins {digest_reg_reg[78]/SETN}]  \
  [get_pins {digest_reg_reg[79]/SETN}]  \
  [get_pins {digest_reg_reg[80]/SETN}]  \
  [get_pins {digest_reg_reg[81]/SETN}]  \
  [get_pins {digest_reg_reg[82]/SETN}]  \
  [get_pins {digest_reg_reg[83]/SETN}]  \
  [get_pins {digest_reg_reg[84]/SETN}]  \
  [get_pins {digest_reg_reg[85]/SETN}]  \
  [get_pins {digest_reg_reg[86]/SETN}]  \
  [get_pins {digest_reg_reg[87]/SETN}]  \
  [get_pins {digest_reg_reg[88]/SETN}]  \
  [get_pins {digest_reg_reg[89]/SETN}]  \
  [get_pins {digest_reg_reg[90]/SETN}]  \
  [get_pins {digest_reg_reg[91]/SETN}]  \
  [get_pins {digest_reg_reg[92]/SETN}]  \
  [get_pins {digest_reg_reg[93]/SETN}]  \
  [get_pins {digest_reg_reg[94]/SETN}]  \
  [get_pins {digest_reg_reg[95]/SETN}]  \
  [get_pins {digest_reg_reg[96]/SETN}]  \
  [get_pins {digest_reg_reg[97]/SETN}]  \
  [get_pins {digest_reg_reg[98]/SETN}]  \
  [get_pins {digest_reg_reg[99]/SETN}]  \
  [get_pins {digest_reg_reg[100]/SETN}]  \
  [get_pins {digest_reg_reg[101]/SETN}]  \
  [get_pins {digest_reg_reg[102]/SETN}]  \
  [get_pins {digest_reg_reg[103]/SETN}]  \
  [get_pins {digest_reg_reg[104]/SETN}]  \
  [get_pins {digest_reg_reg[105]/SETN}]  \
  [get_pins {digest_reg_reg[106]/SETN}]  \
  [get_pins {digest_reg_reg[107]/SETN}]  \
  [get_pins {digest_reg_reg[108]/SETN}]  \
  [get_pins {digest_reg_reg[109]/SETN}]  \
  [get_pins {digest_reg_reg[110]/SETN}]  \
  [get_pins {digest_reg_reg[111]/SETN}]  \
  [get_pins {digest_reg_reg[112]/SETN}]  \
  [get_pins {digest_reg_reg[113]/SETN}]  \
  [get_pins {digest_reg_reg[114]/SETN}]  \
  [get_pins {digest_reg_reg[115]/SETN}]  \
  [get_pins {digest_reg_reg[116]/SETN}]  \
  [get_pins {digest_reg_reg[117]/SETN}]  \
  [get_pins {digest_reg_reg[118]/SETN}]  \
  [get_pins {digest_reg_reg[119]/SETN}]  \
  [get_pins {digest_reg_reg[120]/SETN}]  \
  [get_pins {digest_reg_reg[121]/SETN}]  \
  [get_pins {digest_reg_reg[122]/SETN}]  \
  [get_pins {digest_reg_reg[123]/SETN}]  \
  [get_pins {digest_reg_reg[124]/SETN}]  \
  [get_pins {digest_reg_reg[125]/SETN}]  \
  [get_pins {digest_reg_reg[126]/SETN}]  \
  [get_pins {digest_reg_reg[127]/SETN}]  \
  [get_pins {digest_reg_reg[128]/SETN}]  \
  [get_pins {digest_reg_reg[129]/SETN}]  \
  [get_pins {digest_reg_reg[130]/SETN}]  \
  [get_pins {digest_reg_reg[131]/SETN}]  \
  [get_pins {digest_reg_reg[132]/SETN}]  \
  [get_pins {digest_reg_reg[133]/SETN}]  \
  [get_pins {digest_reg_reg[134]/SETN}]  \
  [get_pins {digest_reg_reg[135]/SETN}]  \
  [get_pins {digest_reg_reg[136]/SETN}]  \
  [get_pins {digest_reg_reg[137]/SETN}]  \
  [get_pins {digest_reg_reg[138]/SETN}]  \
  [get_pins {digest_reg_reg[139]/SETN}]  \
  [get_pins {digest_reg_reg[140]/SETN}]  \
  [get_pins {digest_reg_reg[141]/SETN}]  \
  [get_pins {digest_reg_reg[142]/SETN}]  \
  [get_pins {digest_reg_reg[143]/SETN}]  \
  [get_pins {digest_reg_reg[144]/SETN}]  \
  [get_pins {digest_reg_reg[145]/SETN}]  \
  [get_pins {digest_reg_reg[146]/SETN}]  \
  [get_pins {digest_reg_reg[147]/SETN}]  \
  [get_pins {digest_reg_reg[148]/SETN}]  \
  [get_pins {digest_reg_reg[149]/SETN}]  \
  [get_pins {digest_reg_reg[150]/SETN}]  \
  [get_pins {digest_reg_reg[151]/SETN}]  \
  [get_pins {digest_reg_reg[152]/SETN}]  \
  [get_pins {digest_reg_reg[153]/SETN}]  \
  [get_pins {digest_reg_reg[154]/SETN}]  \
  [get_pins {digest_reg_reg[155]/SETN}]  \
  [get_pins {digest_reg_reg[156]/SETN}]  \
  [get_pins {digest_reg_reg[157]/SETN}]  \
  [get_pins {digest_reg_reg[158]/SETN}]  \
  [get_pins {digest_reg_reg[159]/SETN}]  \
  [get_pins {digest_reg_reg[160]/SETN}]  \
  [get_pins {digest_reg_reg[161]/SETN}]  \
  [get_pins {digest_reg_reg[162]/SETN}]  \
  [get_pins {digest_reg_reg[163]/SETN}]  \
  [get_pins {digest_reg_reg[164]/SETN}]  \
  [get_pins {digest_reg_reg[165]/SETN}]  \
  [get_pins {digest_reg_reg[166]/SETN}]  \
  [get_pins {digest_reg_reg[167]/SETN}]  \
  [get_pins {digest_reg_reg[168]/SETN}]  \
  [get_pins {digest_reg_reg[169]/SETN}]  \
  [get_pins {digest_reg_reg[170]/SETN}]  \
  [get_pins {digest_reg_reg[171]/SETN}]  \
  [get_pins {digest_reg_reg[172]/SETN}]  \
  [get_pins {digest_reg_reg[173]/SETN}]  \
  [get_pins {digest_reg_reg[174]/SETN}]  \
  [get_pins {digest_reg_reg[175]/SETN}]  \
  [get_pins {digest_reg_reg[176]/SETN}]  \
  [get_pins {digest_reg_reg[177]/SETN}]  \
  [get_pins {digest_reg_reg[178]/SETN}]  \
  [get_pins {digest_reg_reg[179]/SETN}]  \
  [get_pins {digest_reg_reg[180]/SETN}]  \
  [get_pins {digest_reg_reg[181]/SETN}]  \
  [get_pins {digest_reg_reg[182]/SETN}]  \
  [get_pins {digest_reg_reg[183]/SETN}]  \
  [get_pins {digest_reg_reg[184]/SETN}]  \
  [get_pins {digest_reg_reg[185]/SETN}]  \
  [get_pins {digest_reg_reg[186]/SETN}]  \
  [get_pins {digest_reg_reg[187]/SETN}]  \
  [get_pins {digest_reg_reg[188]/SETN}]  \
  [get_pins {digest_reg_reg[189]/SETN}]  \
  [get_pins {digest_reg_reg[190]/SETN}]  \
  [get_pins {digest_reg_reg[191]/SETN}]  \
  [get_pins {digest_reg_reg[192]/SETN}]  \
  [get_pins {digest_reg_reg[193]/SETN}]  \
  [get_pins {digest_reg_reg[194]/SETN}]  \
  [get_pins {digest_reg_reg[195]/SETN}]  \
  [get_pins {digest_reg_reg[196]/SETN}]  \
  [get_pins {digest_reg_reg[197]/SETN}]  \
  [get_pins {digest_reg_reg[198]/SETN}]  \
  [get_pins {digest_reg_reg[199]/SETN}]  \
  [get_pins {digest_reg_reg[200]/SETN}]  \
  [get_pins {digest_reg_reg[201]/SETN}]  \
  [get_pins {digest_reg_reg[202]/SETN}]  \
  [get_pins {digest_reg_reg[203]/SETN}]  \
  [get_pins {digest_reg_reg[204]/SETN}]  \
  [get_pins {digest_reg_reg[205]/SETN}]  \
  [get_pins {digest_reg_reg[206]/SETN}]  \
  [get_pins {digest_reg_reg[207]/SETN}]  \
  [get_pins {digest_reg_reg[208]/SETN}]  \
  [get_pins {digest_reg_reg[209]/SETN}]  \
  [get_pins {digest_reg_reg[210]/SETN}]  \
  [get_pins {digest_reg_reg[211]/SETN}]  \
  [get_pins {digest_reg_reg[212]/SETN}]  \
  [get_pins {digest_reg_reg[213]/SETN}]  \
  [get_pins {digest_reg_reg[214]/SETN}]  \
  [get_pins {digest_reg_reg[215]/SETN}]  \
  [get_pins {digest_reg_reg[216]/SETN}]  \
  [get_pins {digest_reg_reg[217]/SETN}]  \
  [get_pins {digest_reg_reg[218]/SETN}]  \
  [get_pins {digest_reg_reg[219]/SETN}]  \
  [get_pins {digest_reg_reg[220]/SETN}]  \
  [get_pins {digest_reg_reg[221]/SETN}]  \
  [get_pins {digest_reg_reg[222]/SETN}]  \
  [get_pins {digest_reg_reg[223]/SETN}]  \
  [get_pins {digest_reg_reg[224]/SETN}]  \
  [get_pins {digest_reg_reg[225]/SETN}]  \
  [get_pins {digest_reg_reg[226]/SETN}]  \
  [get_pins {digest_reg_reg[227]/SETN}]  \
  [get_pins {digest_reg_reg[228]/SETN}]  \
  [get_pins {digest_reg_reg[229]/SETN}]  \
  [get_pins {digest_reg_reg[230]/SETN}]  \
  [get_pins {digest_reg_reg[231]/SETN}]  \
  [get_pins {digest_reg_reg[232]/SETN}]  \
  [get_pins {digest_reg_reg[233]/SETN}]  \
  [get_pins {digest_reg_reg[234]/SETN}]  \
  [get_pins {digest_reg_reg[235]/SETN}]  \
  [get_pins {digest_reg_reg[236]/SETN}]  \
  [get_pins {digest_reg_reg[237]/SETN}]  \
  [get_pins {digest_reg_reg[238]/SETN}]  \
  [get_pins {digest_reg_reg[239]/SETN}]  \
  [get_pins {digest_reg_reg[240]/SETN}]  \
  [get_pins {digest_reg_reg[241]/SETN}]  \
  [get_pins {digest_reg_reg[242]/SETN}]  \
  [get_pins {digest_reg_reg[243]/SETN}]  \
  [get_pins {digest_reg_reg[244]/SETN}]  \
  [get_pins {digest_reg_reg[245]/SETN}]  \
  [get_pins {digest_reg_reg[246]/SETN}]  \
  [get_pins {digest_reg_reg[247]/SETN}]  \
  [get_pins {digest_reg_reg[248]/SETN}]  \
  [get_pins {digest_reg_reg[249]/SETN}]  \
  [get_pins {digest_reg_reg[250]/SETN}]  \
  [get_pins {digest_reg_reg[251]/SETN}]  \
  [get_pins {digest_reg_reg[252]/SETN}]  \
  [get_pins {digest_reg_reg[253]/SETN}]  \
  [get_pins {digest_reg_reg[254]/SETN}]  \
  [get_pins {digest_reg_reg[255]/SETN}]  \
  [get_pins digest_valid_reg_reg/SETN]  \
  [get_pins init_reg_reg/SETN]  \
  [get_pins mode_reg_reg/RESETN]  \
  [get_pins next_reg_reg/SETN]  \
  [get_pins ready_reg_reg/SETN] ]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[120]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[46]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[72]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[58]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[48]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[55]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[252]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[207]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[162]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[218]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[220]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[192]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[210]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[98]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[86]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[228]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[204]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[208]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[149]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[180]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[126]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[45]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[144]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[108]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[128]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[163]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[150]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[87]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[186]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[88]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[142]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[152]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[64]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[131]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[111]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[161]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[113]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[156]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[63]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[109]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[67]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[231]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[103]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[174]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[121]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[47]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[44]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[166]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[117]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[39]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[127]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[37]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[217]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[223]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[215]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[125]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[154]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[226]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[141]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[151]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[100]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[221]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[216]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[136]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[77]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[237]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[74]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[194]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[94]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[200]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[92]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[178]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[91]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[76]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[232]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[193]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[155]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[68]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins next_reg_reg/SETN]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[132]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[245]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[78]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[244]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[182]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[84]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[240]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[157]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[106]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[133]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[181]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[173]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[201]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[43]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[50]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[122]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[171]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[118]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[41]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[203]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[57]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[107]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[65]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[179]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[66]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[61]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[114]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[32]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[185]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[140]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[83]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[139]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[102]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[246]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[247]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[211]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins digest_valid_reg_reg/SETN]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[230]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[75]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[239]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[104]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[191]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[235]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[73]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[254]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[255]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[164]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[236]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[85]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[168]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[242]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[172]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[95]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[176]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[190]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[238]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[135]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins mode_reg_reg/RESETN]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[233]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[234]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[243]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[241]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins ready_reg_reg/SETN]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[137]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[79]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[138]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[183]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[148]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[224]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[97]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[80]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[250]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[159]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[165]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[115]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[35]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[129]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[177]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[175]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[42]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[119]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[34]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[62]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[40]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[59]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[82]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[253]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[99]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[81]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[251]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[160]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[153]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[33]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[205]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[134]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[219]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[38]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[60]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[198]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[167]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[199]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[116]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[36]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[188]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[96]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[212]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[89]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[202]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[170]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[184]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[206]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[227]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[225]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[0][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[229]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[146]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[52]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[56]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[49]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[51]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[123]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[53]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[54]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[10][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[124]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[196]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[187]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[209]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[147]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[93]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[14][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[143]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[90]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[145]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[189]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[69]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[249]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[248]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[15][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[101]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[13][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[222]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[213]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[169]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[11][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[1][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[158]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[195]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[105]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins init_reg_reg/SETN]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[112]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[110]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[214]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[197]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[4][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[130]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[5][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[6][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[9][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[70]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[3][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {digest_reg_reg[71]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[7][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[12][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[2][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {block_reg_reg[8][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins core/digest_valid_reg_reg/SETN]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_ctr_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_ctr_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_ctr_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/sha256_ctrl_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_ctr_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_ctr_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/t_ctr_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/t_ctr_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/t_ctr_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/sha256_ctrl_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/t_ctr_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/t_ctr_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[7][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[0][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[5]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[11][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[26]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/a_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H0_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H1_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[19]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[10][17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_ctr_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][2]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[6][1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][18]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H5_reg_reg[31]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[17]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/t_ctr_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[22]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[12][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H6_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/e_reg_reg[10]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/d_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][14]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H2_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[15][9]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/c_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[2][16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[1][4]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[3]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[27]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][13]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/g_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[20]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[21]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/f_reg_reg[30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[4][29]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][11]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[13][12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[15]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][6]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[8][30]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[5][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][0]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][24]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[9][23]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][8]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H7_reg_reg[16]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H4_reg_reg[1]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/h_reg_reg[12]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][28]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[3][7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/b_reg_reg[7]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/H3_reg_reg[25]/SETN}]
set_false_path -from [get_ports reset_n] -to [get_pins {core/w_mem_inst_w_mem_reg[14][10]/SETN}]
set_clock_gating_check -setup 0.0 
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports cs]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports we]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[7]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[6]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[5]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[4]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[3]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[2]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[1]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {address[0]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[31]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[30]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[29]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[28]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[27]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[26]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[25]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[24]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[23]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[22]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[21]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[20]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[19]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[18]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[17]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[16]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[15]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[14]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[13]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[12]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[11]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[10]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[9]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[8]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[7]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[6]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[5]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[4]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[3]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[2]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[1]}]
set_input_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {write_data[0]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports cs]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports we]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[7]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[6]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[5]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[4]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[3]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[2]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[1]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {address[0]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[31]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[30]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[29]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[28]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[27]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[26]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[25]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[24]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[23]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[22]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[21]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[20]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[19]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[18]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[17]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[16]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[15]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[14]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[13]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[12]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[11]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[10]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[9]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[8]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[7]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[6]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[5]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[4]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[3]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[2]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[1]}]
set_input_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {write_data[0]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[31]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[30]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[29]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[28]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[27]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[26]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[25]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[24]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[23]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[22]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[21]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[20]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[19]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[18]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[17]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[16]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[15]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[14]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[13]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[12]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[11]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[10]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[9]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[8]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[7]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[6]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[5]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[4]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[3]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[2]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[1]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports {read_data[0]}]
set_output_delay -clock [get_clocks primary] -add_delay -max 200.0 [get_ports error]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[31]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[30]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[29]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[28]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[27]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[26]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[25]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[24]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[23]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[22]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[21]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[20]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[19]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[18]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[17]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[16]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[15]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[14]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[13]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[12]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[11]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[10]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[9]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[8]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[7]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[6]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[5]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[4]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[3]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[2]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[1]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports {read_data[0]}]
set_output_delay -clock [get_clocks primary] -add_delay -min 0.0 [get_ports error]
set_max_transition 200.0 [current_design]
set_input_transition 50.0 [get_ports reset_n]
set_input_transition 50.0 [get_ports cs]
set_input_transition 50.0 [get_ports we]
set_input_transition 50.0 [get_ports {address[7]}]
set_input_transition 50.0 [get_ports {address[6]}]
set_input_transition 50.0 [get_ports {address[5]}]
set_input_transition 50.0 [get_ports {address[4]}]
set_input_transition 50.0 [get_ports {address[3]}]
set_input_transition 50.0 [get_ports {address[2]}]
set_input_transition 50.0 [get_ports {address[1]}]
set_input_transition 50.0 [get_ports {address[0]}]
set_input_transition 50.0 [get_ports {write_data[31]}]
set_input_transition 50.0 [get_ports {write_data[30]}]
set_input_transition 50.0 [get_ports {write_data[29]}]
set_input_transition 50.0 [get_ports {write_data[28]}]
set_input_transition 50.0 [get_ports {write_data[27]}]
set_input_transition 50.0 [get_ports {write_data[26]}]
set_input_transition 50.0 [get_ports {write_data[25]}]
set_input_transition 50.0 [get_ports {write_data[24]}]
set_input_transition 50.0 [get_ports {write_data[23]}]
set_input_transition 50.0 [get_ports {write_data[22]}]
set_input_transition 50.0 [get_ports {write_data[21]}]
set_input_transition 50.0 [get_ports {write_data[20]}]
set_input_transition 50.0 [get_ports {write_data[19]}]
set_input_transition 50.0 [get_ports {write_data[18]}]
set_input_transition 50.0 [get_ports {write_data[17]}]
set_input_transition 50.0 [get_ports {write_data[16]}]
set_input_transition 50.0 [get_ports {write_data[15]}]
set_input_transition 50.0 [get_ports {write_data[14]}]
set_input_transition 50.0 [get_ports {write_data[13]}]
set_input_transition 50.0 [get_ports {write_data[12]}]
set_input_transition 50.0 [get_ports {write_data[11]}]
set_input_transition 50.0 [get_ports {write_data[10]}]
set_input_transition 50.0 [get_ports {write_data[9]}]
set_input_transition 50.0 [get_ports {write_data[8]}]
set_input_transition 50.0 [get_ports {write_data[7]}]
set_input_transition 50.0 [get_ports {write_data[6]}]
set_input_transition 50.0 [get_ports {write_data[5]}]
set_input_transition 50.0 [get_ports {write_data[4]}]
set_input_transition 50.0 [get_ports {write_data[3]}]
set_input_transition 50.0 [get_ports {write_data[2]}]
set_input_transition 50.0 [get_ports {write_data[1]}]
set_input_transition 50.0 [get_ports {write_data[0]}]
set_clock_uncertainty -setup 50.0 [get_clocks primary]
set_clock_uncertainty -hold 20.0 [get_clocks primary]
