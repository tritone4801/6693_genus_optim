#!/bin/bash
# Signoff on a kept export run (run_trial.py knob `export`), on the cadpc host that has it:
#   run_signoff.sh <rundir> <saif_dir> <out_dir>      (SKIP_INNOVUS=1: Tempus only; ECO=1: signoff ECO first; HOLD_ECO=1: targeted hold ECO)
# Innovus: QRC signoff extraction + SI timing + power (default and SAIF activity);
# Tempus: standalone STA of the same netlist/SPEF.  Reports are copied to <out_dir>.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
RUN="$1"; SAIF="$(cd "$2" && pwd)"; OUT="$3"
cd "$RUN" && set +u && . ./set_paths.sh > /dev/null && set -u
cd pnr/work
if [ "${ECO:-0}" = 1 ]; then
  innovus -stylus -no_gui -files "$HERE/innovus_eco.tcl" -log eco_innovus.log
  grep -q "^AES_ECO done" "$(ls -t eco_innovus.log* | grep -v logv | head -1)" || { echo "ECO failed"; exit 1; }
  export AES_DB=${AES_ECO_OUT:-route_eco.db}
fi
if [ "${HOLD_ECO:-0}" = 1 ]; then
  innovus -stylus -no_gui -files "$HERE/innovus_hold_eco.tcl" -log hold_eco_innovus.log
  grep -q "^AES_HOLD done" "$(ls -t hold_eco_innovus.log* | grep -v logv | head -1)" || { echo "hold ECO failed"; exit 1; }
  export AES_DB=$AES_ECO_OUT
fi
if [ "${SKIP_INNOVUS:-0}" = 1 ]; then
  [ -f ../output/aes.signoff_max.sdc ] || innovus -stylus -no_gui -files "$HERE/innovus_sdc.tcl" -log signoff_sdc.log
else
  AES_SAIF_DIR="$SAIF" innovus -stylus -no_gui -files "$HERE/innovus_signoff.tcl" -log signoff_innovus.log
  grep -q "^AES_SIGNOFF innovus done" "$(ls -t signoff_innovus.log* | grep -v logv | head -1)" || { echo "Innovus signoff failed"; exit 1; }
fi
tempus -stylus -no_gui -files "$HERE/tempus_sta.tcl" -log signoff_tempus.log
mkdir -p "$OUT"
cp ../report/aes_power_*.rpt ../report/tempus_*.rpt "$OUT"/
cp ../report/signoff*.summary* "$OUT"/ 2>/dev/null || true
cp ../report/signoff_synchronizers.rpt "$OUT"/ 2>/dev/null || true
[ "${ECO:-0}" = 1 ] && cp -r ../report/eco.rpt ../report/eco.verifyGeometry.rpt ../report/eco.connectivity.rpt "$OUT"/ 2>/dev/null || true
gzip -c ../output/aes.signoff.v > "$OUT"/aes.funct.v.gz; gzip -c ../output/aes.signoff.sdf > "$OUT"/aes.funct.sdf.gz
grep -h -E 'AES_(SIGNOFF|ECO|HOLD)' hold_eco_innovus.log* eco_innovus.log* signoff_innovus.log* signoff_tempus.log* 2>/dev/null | sort -u || true
