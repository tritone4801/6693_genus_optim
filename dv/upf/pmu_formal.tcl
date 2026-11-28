# JasperGold FPV of the power sequencer aes_pmu against dv/upf/aes_pmu_sva.sv.
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> jg -batch -tcl pmu_formal.tcl
clear -all
analyze -sv12 $::env(RTL_EXT)/aes_lp_top.v
analyze -sv12 $::env(DV_DIR)/upf/aes_pmu_sva.sv
analyze -sv12 $::env(DV_DIR)/upf/pmu_bind.sv
elaborate -top aes_pmu
clock clk
reset -expression {!reset_n}
prove -all
report -summary -force -results -file formal_summary.txt
exit -force
