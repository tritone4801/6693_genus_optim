#!/bin/bash
# UVM runs for the AES top on Xcelium (default) or VCS (SIM=vcs).
#   ./run.sh compile [original|winner]                 compile + elaborate once per design
#   ./run.sh sim <test> <seed> [original|winner] [+plusargs...]
#   ./run.sh regress [original|winner]                 all tests x seeds, then merged coverage
#   ./run.sh gls [original|winner] [zero|min|typ|max]  routed netlist at 1 GHz; zero delay or SDF corner
#   ./run.sh saif [original|winner] [zero|typ]         switching activity (aes.saif) of one random run
#
# Gate-level inputs: $GLS_ROOT/<design>/aes.funct.v[.gz] and aes.funct.sdf[.gz], written by
# pnr_opt/run_trial.py with the `export` knob (min/typ/max = FF 0.77 V 0 C / TT / SS 0.63 V 100 C).
#
# Xcelium 21.09 xmsim crashes (INTERR at time 0, even on a one-line module) on every
# cadpc/micro host after the kernel update to 4.18.0-553.189.1 (SELinux enforcing); until that
# is fixed, run with SIM=vcs on `logic` (VCS U-2023.03).
# Work and coverage databases go to /workdir (local disk), not the NFS home.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
RTL_ROOT="${RTL_ROOT:-$HERE/../pnr_opt/rtl}"
SIM="${SIM:-xcelium}"
WORK="${WORK:-/workdir/$USER/aes_dv_$SIM}"
TB_SRC=("$HERE/model/aes_ref.c" "$HERE/tb/aes_if.sv" "$HERE/tb/aes_tb_pkg.sv" "$HERE/tb/aes_sva.sv" "$HERE/tb/tb_top.sv")
COV_METRICS="line+cond+fsm+tgl+branch+assert"
GLS_ROOT="${GLS_ROOT:-$HERE/../pnr_opt/gls}"
ASAP7_VERILOG="${ASAP7_VERILOG:-/courses/ee6693/tech/asap7/asap7sc7p5t_28/Verilog}"
GLS_TESTS=("aes_fips_test 1" "aes_reg_test 1" "aes_rand_test 1 +N_OPS=60" "aes_rand_test 2 +N_OPS=60"
           "aes_rand_test 3 +N_OPS=60" "aes_busy_test 1")
mode="${1:?mode}"; shift

compile() {
  local design="$1" dir="$WORK/$1"
  mkdir -p "$dir"; cd "$dir"
  sed "s|^|$RTL_ROOT/$design/|" "$RTL_ROOT/$design/filelist.txt" > rtl.f
  if [ "$SIM" = vcs ]; then
    vcs -full64 -sverilog -ntb_opts uvm-1.2 -timescale=1ns/1ps -debug_access+all \
        -cm "$COV_METRICS" -cm_dir cov.vdb \
        -f rtl.f "${TB_SRC[@]}" -top tb_top -o simv -l compile.log
  else
    xrun -64bit -sv -uvm -uvmhome CDNS-1.2 -timescale 1ns/1ps -access +rwc -elaborate \
         -coverage all -covdut aes -f rtl.f "${TB_SRC[@]}" -top tb_top -l compile.log
  fi
}

sim() {
  local test="$1" seed="$2" design="${3:-original}"
  shift 3 || shift $#
  local dir="$WORK/$design" log="logs/${test}_${seed}.log"
  cd "$dir"; mkdir -p logs
  if [ "$SIM" = vcs ]; then
    ./simv +UVM_TESTNAME="$test" +ntb_random_seed="$seed" -cm "$COV_METRICS" \
           -cm_dir cov.vdb -cm_name "${test}_${seed}" -l "$log" "$@" > /dev/null 2>&1 || true
  else
    xrun -R -64bit -uvm -uvmhome CDNS-1.2 +UVM_TESTNAME="$test" -svseed "$seed" \
         -covworkdir cov_work -covscope "$design" -covtest "${test}_${seed}" -covoverwrite \
         -l "$log" "$@" > /dev/null 2>&1 || true
  fi
  if grep -q "UVM TEST PASSED" "$log" && ! grep -q -E '^(xmsim: \*E|\*E,|Error-)|Offending' "$log"; then
    echo "PASS $design $test seed=$seed $(grep -o 'ops predicted.*' "$log" | head -1)"
  else
    echo "FAIL $design $test seed=$seed  (see $dir/$log)"
    grep -E 'UVM_(ERROR|FATAL) |\*E,|\*F,|Error-|Offending|failed' "$log" | head -6 || true
    return 1
  fi
}

regress() {
  local design="${1:-original}" fails=0
  compile "$design" > /dev/null
  for t in aes_fips_test aes_reg_test; do sim "$t" 1 "$design" || fails=$((fails+1)); done
  for s in 1 2 3 4 5 6 7 8; do sim aes_rand_test "$s" "$design" +N_OPS=60 || fails=$((fails+1)); done
  for s in 11 12 13 14; do sim aes_reset_test "$s" "$design" || fails=$((fails+1)); done
  sim aes_fsm_reset_test 1 "$design" || fails=$((fails+1))
  # Commands written while busy (bug AES-1, fixed in pnr_opt/make_rtl.py; fails on --unfixed RTL).
  sim aes_busy_test 1 "$design" || fails=$((fails+1))
  cd "$WORK/$design"
  if [ "$SIM" = vcs ]; then
    urg -full64 -dir cov.vdb -format text -report urg_report > urg.log 2>&1 || true
    cp urg_report/dashboard.txt coverage_summary.txt 2>/dev/null || true
    cp urg_report/groups.txt covergroups.txt 2>/dev/null || true
  else
    printf '%s\n' "merge cov_work/$design/* -out merged -overwrite" "load cov_work/$design/merged" \
      "report -summary -inst -metrics all tb_top > coverage_summary.txt" \
      "report -detail -metrics covergroup -all > covergroups.txt" "exit" > imc_merge.tcl
    imc -exec imc_merge.tcl -nocopyright > imc_merge.log 2>&1 || true
  fi
  echo "regression: $fails failing runs; coverage in $WORK/$design/coverage_summary.txt"
  return $fails
}

# Gate-level simulation of the routed netlist, VCS only.  1 ns clock (the signoff period),
# driver skew GLS_SKEW (default 0.3 ns): CTS sets the input ports' clock source latency to
# minus the clock-tree insertion delay (update_io_latency, 126-224 ps here), so STA's input
# window [0, 200 ps] is relative to the clock at the flops, i.e. [~0.22, ~0.33] ns after the
# clk pin edge at every corner; 0.3 ns sits inside it for both designs.  SVA bind off (it uses RTL-internal nets).  zero: no specify/timing
# checks (functional equivalence of the netlist); min/typ/max: SDF back-annotation with
# timing checks on, and any timing violation fails the run.
gls() {
  local design="${1:-original}" corner="${2:-max}" src="$GLS_ROOT/${1:-original}"
  local dir="$WORK/gls_${design}_${corner}" fails=0
  mkdir -p "$dir"; cd "$dir"
  for f in aes.funct.v aes.funct.sdf; do
    if [ -f "$src/$f.gz" ]; then gunzip -c "$src/$f.gz" > "$f"; elif [ -f "$src/$f" ]; then cp "$src/$f" .; fi
  done
  [ -f aes.funct.v ] || { echo "no netlist in $src"; return 2; }
  local cells=() timing=(+nospecify +notimingcheck +delay_mode_zero)
  # Plain sources, not -v: the files share UDPs behind `ifdef guards, which -v lookup misses.
  for f in "$ASAP7_VERILOG"/*_{RVT,LVT,SLVT}_*.v; do cells+=("$f"); done
  if [ "$corner" != zero ]; then
    [ -f aes.funct.sdf ] || { echo "no SDF in $src"; return 2; }
    timing=(-sdf "$corner:tb_top.dut:aes.funct.sdf" +neg_tchk -negdelay +sdfverbose)
  fi
  vcs -full64 -sverilog -ntb_opts uvm-1.2 -timescale=1ns/1ps -override_timescale=1ns/1ps \
      +define+GATE_LEVEL +define+AES_DRV_SKEW=${GLS_SKEW:-0.3} -pvalue+tb_top.CLK_PERIOD_NS=1.0 ${GLS_DEFINES:-} \
      "${timing[@]}" aes.funct.v "${cells[@]}" "$HERE/model/aes_ref.c" "$HERE/tb/aes_if.sv" \
      "$HERE/tb/aes_tb_pkg.sv" "$HERE/tb/tb_top.sv" -top tb_top -o simv -l compile.log > /dev/null 2>&1 \
    || { echo "FAIL compile (see $dir/compile.log)"; grep -E '^Error-' compile.log | head -5; return 1; }
  [ "$corner" = zero ] || echo "SDF $corner: $(grep -cE '^Warning-\[SDF' compile.log) SDF warnings, \
$(grep -ciE 'sdf.*error|Error-\[SDF' compile.log) errors"
  mkdir -p logs
  [ -n "${GLS_ONLY:-}" ] && GLS_TESTS=("$GLS_ONLY")
  for spec in "${GLS_TESTS[@]}"; do
    set -- $spec
    local test="$1" seed="$2" log="logs/${1}_${2}.log"; shift 2
    ./simv +UVM_TESTNAME="$test" +ntb_random_seed="$seed" -l "$log" "$@" > /dev/null 2>&1 || true
    local viol; viol=$(grep -c 'Timing violation' "$log" || true)
    if grep -q "UVM TEST PASSED" "$log" && [ "$viol" -eq 0 ] && ! grep -q -E '^Error-|Offending' "$log"; then
      echo "PASS gls $design $corner $test seed=$seed $(grep -o 'ops predicted.*' "$log" | head -1)"
    else
      echo "FAIL gls $design $corner $test seed=$seed  timing violations=$viol  (see $dir/$log)"
      grep -E 'UVM_(ERROR|FATAL) |Timing violation|Error-' "$log" | head -4 || true
      fails=$((fails+1))
    fi
  done
  echo "gls $design $corner: $fails failing runs"
  return $fails
}

case "$mode" in
  compile) compile "${1:-original}" ;;
  sim)     sim "$@" ;;
  regress) regress "${1:-original}" ;;
  gls)     gls "${1:-original}" "${2:-max}" ;;
  # Power workload: one random run (200 ops, new key 1/3 of ops, enc/dec, 128/256).
  saif)    WORK="$WORK/saif" GLS_DEFINES=+define+DUMP_SAIF GLS_ONLY="aes_rand_test 7 +N_OPS=200" \
             gls "${1:-original}" "${2:-typ}" && ls -la "$WORK/saif/gls_${1:-original}_${2:-typ}/aes.saif" ;;
  *) echo "unknown mode $mode"; exit 2 ;;
esac
