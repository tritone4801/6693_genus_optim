# signoff_qrc timing conditions (pnr/scripts/signoff_timing_analysis.tcl), shared by the ECO scripts:
# QRC signoff extraction, 100 ps default input transition (also on clk), 0.1 pF default net load,
# SI-aware AAE in signoff mode.
set_db extract_rc_use_qrc_oa_interface true
set_db extract_rc_engine post_route
set_db extract_rc_effort_level signoff
set_db extract_rc_coupled true
set_db extract_rc_lef_tech_file_map "../../tech/qrc.map"
extract_rc
eval_legacy { setInputTransitionDelay 100.0ps }
eval_legacy { setDefaultLoadForAllNet 0.1pf }
eval_legacy { setDelayCalMode -engine aae }
set_db delaycal_enable_si true
set_db delaycal_equivalent_waveform_model propagation
set_db si_delay_separate_on_data true
set_db si_delay_delta_annotation_mode lumpedOnNet
set_db si_delay_delta_threshold 1e-12
eval_legacy { setSIMode -use_si_slew_for_delay true }
set_db si_enable_glitch_propagation true
set_db timing_enable_si_cppr true
set_db timing_cppr_transition_sense same_transition_expanded
set_db timing_case_analysis_for_icg_propagation always
set_db timing_analysis_type ocv
set_db timing_analysis_cppr both
set_db si_delay_enable_double_clocking_check true
set_db timing_cppr_threshold_ps 0
eval_legacy { setDelayCalMode -siAware true -engine aae -mode signoff }
