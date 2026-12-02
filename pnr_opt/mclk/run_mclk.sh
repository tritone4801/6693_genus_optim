#!/bin/bash
# Synthesis + LEC + STA of the extension tops outside the course flow, on a cadpc host:
#   [TOP=aes_axi4l_jtag|aes_dma_sys] run_mclk.sh [design]   core RTL under rtl/ (default original)
# 1. Genus synthesis, SS corner, with <TOP>.sdc (syn_mclk.tcl)
# 2. Conformal LEC, RTL vs synthesized netlist (dofile written by Genus)
# 3. Tempus STA of the netlist with <TOP>.sdc; for aes_axi4l_jtag (aclk + tck) also
#    with the clock-groups-only comparison SDC (sta_mclk.tcl)
# Results: $RESULTS/{syn,sta_design[,sta_groups]}
set -euo pipefail
D="${1:-original}"
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(cd "$HERE/.." && pwd)"
TOP="${TOP:-aes_axi4l_jtag}"
case $TOP in
  aes_axi4l_jtag) EXT="aes_axi4l.v aes_dbg_mon.v aes_jtag_dap.v aes_apb_arb.v aes_cti.v aes_axi4l_jtag.v"; VARIANTS="design groups" ;;
  aes_dma_sys)    EXT="aes_axi4l.v aes_axil_xbar.v aes_dma.v aes_dma_sys.v"; VARIANTS="design" ;;
  *) echo "unknown TOP $TOP"; exit 2 ;;
esac
ROOT="${ROOT:-/workdir/$USER/aes_mclk/${TOP}_$D}"
RESULTS="${RESULTS:-$CODE/results/mclk/${TOP}_$D}"
export PDK_DIGITAL="${PDK_DIGITAL:-/courses/ee6693/tech/asap7/asap7sc7p5t_28}"
CAD=/tools/cadence
mkdir -p "$ROOT" "$RESULTS"; cd "$ROOT"

[ "${SKIP_SYN:-0}" = 1 ] || CODE="$CODE" DESIGN="$D" TOP=$TOP SDC="$HERE/$TOP.sdc" OUT="$ROOT/syn" \
EXT_FILES="$EXT" \
  $CAD/GENUS/21.16/bin/genus -no_gui -batch -files "$HERE/syn_mclk.tcl" -log "$ROOT/genus" > /dev/null
grep -q "^MCLK_SYN done" "$ROOT"/genus.log* || { echo "Genus failed (see $ROOT/genus.log)"; exit 1; }

# the dofile Genus wrote refers to files relative to the Genus run directory
$CAD/CONFRML/21.20/bin/lec -XL -nogui -dofile syn/rtl2syn.do < /dev/null > syn/lec_run.log 2>&1 || true
grep -E "Equivalent|Non-equivalent|Abort|Not-compared" syn/lec.log | tail -8 || true

for v in $VARIANTS; do
  sdc="$HERE/$TOP.sdc"; [ $v = groups ] && sdc="$HERE/${TOP}_groups.sdc"
  NETLIST="$ROOT/syn/$TOP.syn.v" TOP=$TOP SDC="$sdc" OUT="$ROOT/sta_$v" \
    $CAD/SSV/21.16/bin/tempus -stylus -no_gui -files "$HERE/sta_mclk.tcl" -log "$ROOT/tempus_$v" < /dev/null > /dev/null || true
  grep -q "^MCLK_STA done" "$ROOT"/tempus_$v.log* || { echo "Tempus ($v) failed (see $ROOT/tempus_$v.log)"; exit 1; }
done

rm -rf "$RESULTS"/{syn,sta_design,sta_groups}
cp -r syn $(printf 'sta_%s ' $VARIANTS) "$RESULTS"/
rm -f "$RESULTS"/syn/*.syn.v "$RESULTS"/syn/*.sdf
gzip -c syn/$TOP.syn.v > "$RESULTS/syn/$TOP.syn.v.gz"
cp genus.log tempus_*.log "$RESULTS"/ 2>/dev/null || true
echo "MCLK done $TOP $D"
