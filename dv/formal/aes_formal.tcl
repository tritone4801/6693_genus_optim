# JasperGold FPV for the AES top.  Usage (from a run directory):
#   RTL_DIR=<rtl dir> DV_DIR=<dv dir> jg -batch -tcl aes_formal.tcl
clear -all
set rtl $::env(RTL_DIR)
set dv  $::env(DV_DIR)
set files {}
foreach f [split [string trim [exec cat $rtl/filelist.txt]] "\n"] { lappend files $rtl/$f }
analyze -sv12 {*}$files
analyze -sv12 $dv/formal/aes_formal.sv
elaborate -top aes
clock clk
reset -expression {!reset_n}
set_prove_time_limit 20m
prove -all
report -summary -force -results -file formal_summary.txt
exit -force
