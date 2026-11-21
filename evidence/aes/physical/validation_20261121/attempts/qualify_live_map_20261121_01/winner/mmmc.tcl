# Private AV physical preparation. Course reference commit recorded in README.
# One explicit TT view; no glob, alternate VT/corner, or constraint substitution.
create_library_set -name AV_LVT_TT -timing $av(libs)
create_opcond -name AV_TT_0p7_25 -process 1 -voltage 0.70 -temperature 25
create_timing_condition -name AV_TIMING -library_sets AV_LVT_TT -opcond AV_TT_0p7_25
create_rc_corner -name AV_RC_TYP_4X -qrc_tech $av(QRC)
create_delay_corner -name AV_DELAY -timing_condition AV_TIMING -rc_corner AV_RC_TYP_4X
create_constraint_mode -name AV_FUNCTIONAL -sdc_files $av(emitted_sdc)
create_analysis_view -name AV_TT -constraint_mode AV_FUNCTIONAL -delay_corner AV_DELAY
set_analysis_view -setup AV_TT -hold AV_TT
