# Per-view SDC export only (same as innovus_signoff.tcl step 2b), for Tempus correlation.
source ../../input/project_setup.tcl
source ../../code/tcl/adam_flow_procs.tcl
set_asap7_units
read_db ../output/dbs/route.db
foreach v {min typ max} { write_sdc -view av_normal_$v ../output/aes.signoff_$v.sdc }
puts "AES_SIGNOFF sdc done"
exit
