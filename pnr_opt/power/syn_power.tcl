# Glitch-aware power of a synthesized netlist (Genus 21.16), at the TT corner like
# the post-route signoff power.  Three activity sources, one report each:
#   default : Genus default switching activity (no simulation)
#   zero    : SAIF of a zero-delay gate-level simulation (functional toggles only)
#   sdf     : SAIF of the same simulation with the synthesis SDF (glitches included)
# Env: AES_NETLIST AES_SDC AES_TOP AES_SCOPE (SAIF instance, e.g. tb_top/dut)
#      AES_SAIF_ZERO AES_SAIF_SDF AES_OUT PDK_DIGITAL
set e $::env(PDK_DIGITAL)
set_db library [glob $e/LIB/NLDM/*VT_TT*]
read_netlist -top $::env(AES_TOP) $::env(AES_NETLIST)
read_sdc $::env(AES_SDC)
file mkdir $::env(AES_OUT)
report_power > $::env(AES_OUT)/power_default.rpt
read_saif -instance $::env(AES_SCOPE) $::env(AES_SAIF_ZERO)
report_power > $::env(AES_OUT)/power_zero.rpt
read_saif -instance $::env(AES_SCOPE) $::env(AES_SAIF_SDF)
report_power > $::env(AES_OUT)/power_sdf.rpt
report_area > $::env(AES_OUT)/area.rpt
puts "AES_POWER done"
exit
