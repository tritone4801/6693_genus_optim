# JasperGold FPV for the AXI4-Lite wrapper (aes_axi4l).  The AES core (aes.v) is a
# black box: its read_data is a free input, so the proofs hold for any core behind
# the wrapper.  Usage (from a run directory):
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> jg -batch -tcl axi_formal.tcl
clear -all
set ext $::env(RTL_EXT)
set dv  $::env(DV_DIR)
analyze -sv12 $ext/aes_axi4l.v
analyze -sv12 +define+AXI_FORMAL $dv/tb/aes_axi4l_sva.sv
analyze -sv12 $dv/formal/axi_bind.sv
elaborate -top aes_axi4l -bbox_m aes
clock aclk
reset -expression {!aresetn}
set_prove_time_limit 20m
prove -all
report -summary -force -results -file formal_summary.txt
exit -force
