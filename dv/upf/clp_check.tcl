# Static low-power check of aes_lp_top.upf: Genus reads and applies the power intent,
# verify_power_structure runs Conformal Low Power (lec must be on PATH).
#   RTL_ROOT=<pnr_opt/rtl> RTL_EXT=<pnr_opt/rtl_ext> UPF=<dv/upf/aes_lp_top.upf> LIB_DIR=<ASAP7 NLDM dir> \
#     genus -no_gui -files clp_check.tcl
set rtl $::env(RTL_ROOT)/original
set_db library [glob $::env(LIB_DIR)/*RVT_TT*.lib.gz]
set files {}
foreach f [split [string trim [exec cat $rtl/filelist.txt]] "\n"] { lappend files $rtl/$f }
read_hdl [concat $files $::env(RTL_EXT)/aes_axi4l.v $::env(RTL_EXT)/aes_lp_top.v]
elaborate aes_lp_top
read_power_intent -1801 $::env(UPF) -module aes_lp_top
apply_power_intent
verify_power_structure -pre_synthesis -detail > clp_report.txt
exit
