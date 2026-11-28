# Routing-only DRC repair on an ECO database: detail-route repair of the remaining
# violations, no cell changes. Run in <rundir>/pnr/work.
# Env: AES_ECO_IN, AES_ECO_OUT (in ../output/dbs).
source ../../input/project_setup.tcl
source ../../code/tcl/adam_flow_procs.tcl
set_asap7_units
read_db ../output/dbs/$env(AES_ECO_IN)
set_multi_cpu_usage -local_cpu 8
set_db check_drc_disable_rules out_of_die
check_drc -out_file ../report/drcfix_pre.rpt
puts "AES_DRCFIX pre=[llength [get_db markers -if {.subtype != Antenna*}]]"
set_db route_design_with_timing_driven true
set_db route_design_with_si_driven true
route_eco -fix_drc
check_drc -out_file ../report/drcfix_post.rpt
set n [llength [get_db markers]]
puts "AES_DRCFIX post=$n"
check_connectivity -out_file ../report/drcfix.connectivity.rpt
write_db ../output/dbs/$env(AES_ECO_OUT)
puts "AES_DRCFIX done"
exit
