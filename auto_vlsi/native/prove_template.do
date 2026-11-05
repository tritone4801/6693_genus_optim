tclmode
# Dedicated flat RTL-to-final-netlist proof. Values are literal-bound by prepare_proof.
set_dofile_abort exit
set_screen_display -noprogress
set_log_file @NATIVE_LOG@ -replace
puts "SHA_LEC_BEGIN"
@X_MODELING@
# Preserve feedback DFF data/clock obligations instead of abstracting to DLAT.
set_flatten_model -nodff_to_dlat_feedback -nodff_to_dlat_zero
@SEQUENTIAL_MODELING@
puts "SHA_LEC_REPORT_BEGIN environment"
report_environment
puts "SHA_LEC_REPORT_END environment"
puts "SHA_LEC_REPORT_BEGIN flatten_options"
set_flatten_model
puts "SHA_LEC_REPORT_END flatten_options"
@READ_LIBRARIES@
@READ_GOLDEN@
elaborate_design -root @TOP@ -Golden
@READ_REVISED@
elaborate_design -root @TOP@ -Revised
# No input constraint, reset tie, sequential-state forcing or user cut is added.
puts "SHA_LEC_REPORT_BEGIN setup_design"
report_design_data -verbose -both
puts "SHA_LEC_REPORT_END setup_design"
puts "SHA_LEC_REPORT_BEGIN outputs_golden"
report_primary_outputs -class full -Golden
puts "SHA_LEC_REPORT_END outputs_golden"
puts "SHA_LEC_REPORT_BEGIN outputs_revised"
report_primary_outputs -class full -Revised
puts "SHA_LEC_REPORT_END outputs_revised"
puts "SHA_LEC_REPORT_BEGIN blackboxes_golden"
report_black_box -detail -class full -Golden
puts "SHA_LEC_REPORT_END blackboxes_golden"
puts "SHA_LEC_REPORT_BEGIN blackboxes_revised"
report_black_box -detail -class full -Revised
puts "SHA_LEC_REPORT_END blackboxes_revised"
puts "SHA_LEC_REPORT_BEGIN floating"
report_floating_signals -all -undriven -used -pin -direction -both
puts "SHA_LEC_REPORT_END floating"
write_design @GOLDEN_EXPORT@ -all -Golden -replace
write_design @REVISED_EXPORT@ -all -Revised -replace
set_system_mode lec
add_compared_points -all
compare -threads 1,2
puts "SHA_LEC_REPORT_BEGIN mapped_golden"
report_mapped_points -summary
puts "SHA_LEC_REPORT_END mapped_golden"
puts "SHA_LEC_REPORT_BEGIN mapped_revised"
report_mapped_points -summary
puts "SHA_LEC_REPORT_END mapped_revised"
puts "SHA_LEC_REPORT_BEGIN unmapped_golden"
report_unmapped_points -summary -Golden
puts "SHA_LEC_REPORT_END unmapped_golden"
puts "SHA_LEC_REPORT_BEGIN unmapped_revised"
report_unmapped_points -summary -Revised
puts "SHA_LEC_REPORT_END unmapped_revised"
puts "SHA_LEC_REPORT_BEGIN notmapped_golden"
report_unmapped_points -notmapped -Golden
puts "SHA_LEC_REPORT_END notmapped_golden"
puts "SHA_LEC_REPORT_BEGIN notmapped_revised"
report_unmapped_points -notmapped -Revised
puts "SHA_LEC_REPORT_END notmapped_revised"
puts "SHA_LEC_REPORT_BEGIN unreachable_golden"
report_unreachable_gates -unmapped -Golden
puts "SHA_LEC_REPORT_END unreachable_golden"
puts "SHA_LEC_REPORT_BEGIN unreachable_revised"
report_unreachable_gates -unmapped -Revised
puts "SHA_LEC_REPORT_END unreachable_revised"
puts "SHA_LEC_REPORT_BEGIN comparison"
report_compare_data -class full -verbose -long
puts "SHA_LEC_REPORT_END comparison"
puts "SHA_LEC_REPORT_BEGIN verification"
report_verification -verbose
puts "SHA_LEC_REPORT_END verification"
puts "SHA_LEC_PROOF_COMPLETE"
vpxmode
exit -f

