# Private R9 physical preparation. Course reference commit recorded in README.
# One explicit TT view; no glob, alternate VT/corner, or constraint substitution.
create_library_set -name R9_LVT_TT -timing $r9(libs)
create_opcond -name R9_TT_0p7_25 -process 1 -voltage 0.70 -temperature 25
create_timing_condition -name R9_TIMING -library_sets R9_LVT_TT -opcond R9_TT_0p7_25
create_rc_corner -name R9_RC_TYP_4X -qrc_tech $r9(QRC)
create_delay_corner -name R9_DELAY -timing_condition R9_TIMING -rc_corner R9_RC_TYP_4X
create_constraint_mode -name R9_FUNCTIONAL -sdc_files $r9(emitted_sdc)
create_analysis_view -name R9_TT -constraint_mode R9_FUNCTIONAL -delay_corner R9_DELAY
set_analysis_view -setup R9_TT -hold R9_TT
