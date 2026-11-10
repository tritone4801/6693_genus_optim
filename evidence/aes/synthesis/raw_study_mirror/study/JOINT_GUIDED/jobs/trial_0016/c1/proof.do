tclmode
# Dedicated flat RTL-to-final-netlist proof. Values are literal-bound by prepare_proof.
set_dofile_abort exit
set_screen_display -noprogress
set_log_file {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/jobs/trial_0016/c1/conformal.log} -replace
puts "SHA_LEC_BEGIN"
set_x_conversion E -golden
set_x_conversion E -revised
# Preserve feedback DFF data/clock obligations instead of abstracting to DLAT.
set_flatten_model -nodff_to_dlat_feedback -nodff_to_dlat_zero
set_flatten_model -noseq_constant -seq_constant_x_to NONE
puts "SHA_LEC_REPORT_BEGIN environment"
report_environment
puts "SHA_LEC_REPORT_END environment"
puts "SHA_LEC_REPORT_BEGIN flatten_options"
set_flatten_model
puts "SHA_LEC_REPORT_END flatten_options"
read_library {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/technology_store/90f61ab826167d6a8bcdb4fa6c54a4e1cddbfd3e663d1107c752203267947e7f/00_asap7sc7p5t_AO_LVT_TT_nldm_211120.lib} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/technology_store/90f61ab826167d6a8bcdb4fa6c54a4e1cddbfd3e663d1107c752203267947e7f/01_asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/technology_store/90f61ab826167d6a8bcdb4fa6c54a4e1cddbfd3e663d1107c752203267947e7f/02_asap7sc7p5t_OA_LVT_TT_nldm_211120.lib} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/technology_store/90f61ab826167d6a8bcdb4fa6c54a4e1cddbfd3e663d1107c752203267947e7f/03_asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/technology_store/90f61ab826167d6a8bcdb4fa6c54a4e1cddbfd3e663d1107c752203267947e7f/04_asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib} -liberty -both
read_design {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes_sbox.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes_inv_sbox.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes_key_mem.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes_encipher_block.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes_decipher_block.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes_core.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/inputs/original/src/rtl/aes.v} -sv09 -noelaborate -Golden
elaborate_design -root {aes} -Golden
read_design {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/auto_vlsi_lib/implementations/forward_explorer_normal/circuit.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/auto_vlsi_lib/implementations/forward_explorer_normal/wrapper.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/auto_vlsi_lib/implementations/inverse_nist_low_depth/circuit.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes_sbox.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes_inv_sbox.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes_key_mem.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes_encipher_block.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes_decipher_block.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes_core.v} {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/candidates/forward_explorer_normal__inverse_nist_low_depth/src/rtl/aes.v} -sv09 -noelaborate -Revised
elaborate_design -root {aes} -Revised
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
write_design {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/jobs/trial_0016/c1/golden_native.v} -all -Golden -replace
write_design {/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1/study/JOINT_GUIDED/jobs/trial_0016/c1/revised_native.v} -all -Revised -replace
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

