#!/bin/bash
# Glitch-aware power estimate of one design at synthesis, on a cadpc host:
#   run_glitch.sh <design> [efforts]   design = original|winner|en_cr|nd_nd|nd_cr, optionally _pipe;
#                                      efforts = Genus generic/map/opt as M/H/E letters (default: best area recipe)
# 1. course-flow synthesis (run_trial.py --stop syn, the design's Genus efforts)
# 2. VCS gate-level simulation of the synthesized netlist, same workload as the
#    post-route SAIF runs (dv/run.sh saif): zero delay, and with the synthesis SDF
# 3. Genus power at TT: default activity, zero-delay SAIF, SDF SAIF (syn_power.tcl)
# Results: $RESULTS/<design>/{power_*.rpt,area.rpt,syn_metrics.txt}
set -euo pipefail
D="${1:?design}"; EFF="${2:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(cd "$HERE/.." && pwd)"
DV="${DV:-$HOME/ee6693/aes_dv}"
ROOT="${ROOT:-/workdir/$USER/aes_pwr}"
RESULTS="${RESULTS:-$CODE/results/pwr}"
base="${D%_pipe}"; pipe=0; top=aes; scope=tb_top/dut
if [ "$base" != "$D" ]; then pipe=1; top=aes128_pipe; scope=tb_pipe_top/dut; fi
export PDK_DIGITAL="${PDK_DIGITAL:-/courses/ee6693/tech/asap7/asap7sc7p5t_28}"

cd "$CODE"
source /courses/ee6693/code/python/miniconda3/bin/activate adam_env
TAG="$D${EFF:+__e$EFF}"
python run_trial.py --design "$D" --stop syn ${EFF:+--efforts $EFF} --trial_root "$ROOT" --result_root "$RESULTS/syn"
R="$ROOT/${D}__base__d0.30__p1000${EFF:+__e$EFF}"
[ -f "$R/syn/output/$top.syn.v" ] || { echo "no netlist in $R"; exit 1; }

# dv/run.sh gls reads $GLS_ROOT/<design>/aes.funct.{v,sdf}
G="$ROOT/gls_$TAG"; mkdir -p "$G/$base"
cp "$R/syn/output/$top.syn.v" "$G/$base/aes.funct.v"
cp "$R/syn/output/$top.syn.sdf" "$G/$base/aes.funct.sdf"
export SIM=vcs GLS_ROOT="$G" WORK="$ROOT/dv_$TAG" PIPE=$pipe
[ $pipe = 1 ] || unset PIPE
for c in zero max; do bash "$DV/run.sh" saif "$base" "$c" || echo "saif $c: run reported failures (SAIF kept)"; done
sfx=""; [ $pipe = 1 ] && sfx=_pipe
S0="$WORK/saif/gls_${base}${sfx}_zero/aes.saif"; S1="$WORK/saif/gls_${base}${sfx}_max/aes.saif"
[ -f "$S0" ] && [ -f "$S1" ] || { echo "SAIF missing"; exit 1; }

OUT="$RESULTS/$TAG"; mkdir -p "$OUT"
cd "$R"
AES_NETLIST="$R/syn/output/$top.syn.v" AES_SDC="$R/syn/output/$top.syn.sdc" AES_TOP=$top AES_SCOPE=$scope \
AES_SAIF_ZERO="$S0" AES_SAIF_SDF="$S1" AES_OUT="$OUT" \
  /tools/cadence/GENUS/21.16/bin/genus -no_gui -batch -files "$HERE/syn_power.tcl" -log "$OUT/genus_power" > /dev/null
grep -q "AES_POWER done" "$OUT"/genus_power*.log* || { echo "Genus power failed"; exit 1; }
cp "$R/metrics/metrics.txt" "$OUT/syn_metrics.txt" 2>/dev/null || true
grep -h "gls .*: .* failing runs" "$WORK"/saif/gls_*/*.log 2>/dev/null | head -2 || true
echo "AES_GLITCH done $TAG"
