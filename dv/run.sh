#!/bin/bash
# UVM runs for the AES top on Xcelium (default) or VCS (SIM=vcs).
#   ./run.sh compile [original|winner]                 compile + elaborate once per design
#   ./run.sh sim <test> <seed> [original|winner] [+plusargs...]
#   ./run.sh regress [original|winner]                 all tests x seeds, then merged coverage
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
TB_SRC=("$HERE/model/aes_ref.c" "$HERE/tb/aes_if.sv" "$HERE/tb/aes_pkg.sv" "$HERE/tb/aes_sva.sv" "$HERE/tb/tb_top.sv")
COV_METRICS="line+cond+fsm+tgl+branch+assert"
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
  # Known RTL bug AES-1 (see README): init/next written while busy corrupt results.
  # Run for coverage and tracking; a failure here is expected until the RTL is fixed.
  if sim aes_busy_test 1 "$design" > /dev/null; then echo "NOTE aes_busy_test now PASSES on $design: bug AES-1 fixed?"
  else echo "KNOWN-FAIL $design aes_busy_test (bug AES-1)"; fi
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

case "$mode" in
  compile) compile "${1:-original}" ;;
  sim)     sim "$@" ;;
  regress) regress "${1:-original}" ;;
  *) echo "unknown mode $mode"; exit 2 ;;
esac
