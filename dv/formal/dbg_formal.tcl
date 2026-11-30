# JasperGold FPV for the AXI4-Lite wrapper with the debug monitor (aes_axi4l_dbg).
# The AES core (aes.v) is a black box; the AXI master and the APB master are
# constrained by the bound assumptions (AXI_FORMAL, DBG_FORMAL), the AXI-Stream
# TREADY is free.  Usage (from a run directory):
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> jg -batch -tcl dbg_formal.tcl
clear -all
set ext $::env(RTL_EXT)
set dv  $::env(DV_DIR)
analyze -sv12 $ext/aes_axi4l.v $ext/aes_dbg_mon.v $ext/aes_axi4l_dbg.v
analyze -sv12 +define+AXI_FORMAL $dv/tb/aes_axi4l_sva.sv
analyze -sv12 +define+DBG_FORMAL $dv/tb/aes_dbg_mon_sva.sv
analyze -sv12 $dv/formal/dbg_bind.sv
elaborate -top aes_axi4l_dbg -bbox_m aes
clock aclk
reset -expression {!aresetn}
set_prove_time_limit 30m
prove -all
report -summary -force -results -file formal_summary.txt
exit -force
