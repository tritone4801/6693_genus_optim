#!/bin/bash
# UVM runs for the AES top on Xcelium (default) or VCS (SIM=vcs).
#   ./run.sh compile [original|winner]                 compile + elaborate once per design
#   ./run.sh sim <test> <seed> [original|winner] [+plusargs...]
#   ./run.sh regress [original|winner]                 all tests x seeds, then merged coverage
#   ./run.sh gls [original|winner] [zero|min|typ|max]  routed netlist at 1 GHz; zero delay or SDF corner
#   ./run.sh saif [original|winner] [zero|typ]         switching activity (aes.saif) of one random run
# AXI=1: DUT is the AXI4-Lite wrapper (pnr_opt/rtl_ext/aes_axi4l.v) around the same core; the
# agent drives AXI, the AXI protocol SVA is bound, regress adds aes_axi_strobe_test.
# LP=1: DUT is aes_lp_top (AXI wrapper + power sequencer, core in a switchable domain), compiled
# power-aware with dv/upf/aes_lp_top.upf (VCS native low power); regress adds aes_lp_test.
# DBG=1: DUT is aes_axi4l_dbg (AXI wrapper + debug monitor: counters, trace FIFO, APB debug port,
# AXI-Stream trace port); regress runs the RAL tests and the debug-monitor tests (dv/tb/aes_dbg_pkg.sv).
# JTAG=1: DUT is aes_axi4l_jtag (the DBG=1 design plus a JTAG TAP / access port on its own clock,
# an APB arbiter and a cross-trigger interface); regress adds the JTAG and cross-trigger tests
# (dv/tb/aes_jtag_pkg.sv) to the DBG=1 set.
# DMA=1: DUT is aes_dma_sys (CPU AXI4-Lite port -> 2x2 crossbar -> AES registers / DMA registers;
# DMA AXI4 memory master); testbench dv/tb_dma (CPU BFM, AXI4 memory model, C-model scoreboard).
# PIPE=1: DUT is the fully unrolled AES-128 encryptor (pnr_opt/rtl_ext/aes128_pipe.v) with the
# design tree's S-box; testbench dv/tb_pipe (streaming agent, latency/ordering scoreboard).
#
# Gate-level inputs: $GLS_ROOT/<design>/aes.funct.v[.gz] and aes.funct.sdf[.gz], written by
# pnr_opt/run_trial.py with the `export` knob (min/typ/max = FF 0.77 V 0 C / TT / SS 0.63 V 100 C).
#
# Xcelium 21.09 xmsim crashes (INTERR at time 0, even on a one-line module) on every
# cadpc/micro host after the kernel update to 4.18.0-553.189.1 (SELinux enforcing); until that
# is fixed, run with SIM=vcs on `logic` (VCS U-2023.03). The base testbench also runs on
# Xcelium 25.03 through EDA Playground: see dv/edaplayground/README.md.
# Work and coverage databases go to /workdir (local disk), not the NFS home.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
RTL_ROOT="${RTL_ROOT:-$HERE/../pnr_opt/rtl}"
SIM="${SIM:-xcelium}"
WORK="${WORK:-/workdir/$USER/aes_dv_$SIM}"
RTL_EXT="${RTL_EXT:-$HERE/../pnr_opt/rtl_ext}"
TB_SRC=("$HERE/model/aes_ref.c" "$HERE/tb/aes_if.sv" "$HERE/tb/axi4l_if.sv" "$HERE/tb/aes_lp_if.sv" "$HERE/tb/dbg_if.sv"
        "$HERE/tb/aes_tb_pkg.sv" "$HERE/tb/aes_ral_pkg.sv" "$HERE/tb/aes_dbg_pkg.sv" "$HERE/tb/aes_jtag_pkg.sv"
        "$HERE/tb/aes_sva.sv" "$HERE/tb/aes_axi4l_sva.sv" "$HERE/tb/aes_dbg_mon_sva.sv" "$HERE/tb/aes_jtag_sva.sv" "$HERE/upf/aes_pmu_sva.sv" "$HERE/tb/tb_top.sv")
AXI_DEF=(); SFX=""; TOP=tb_top; COVDUT=aes
GLS_TB=("$HERE/tb/aes_if.sv" "$HERE/tb/axi4l_if.sv" "$HERE/tb/aes_lp_if.sv" "$HERE/tb/aes_tb_pkg.sv" "$HERE/tb/tb_top.sv")
# Power workload: one random run (200 ops, new key 1/3 of ops, enc/dec, 128/256).
SAIF_TEST="aes_rand_test 7 +N_OPS=200"
if [ "${AXI:-0}" = 1 ]; then AXI_DEF=(+define+AES_AXI); SFX="_axi"; fi
if [ "${DBG:-0}" = 1 ]; then AXI_DEF=(+define+AES_DBG); SFX="_dbg"; fi
if [ "${JTAG:-0}" = 1 ]; then
  AXI_DEF=(+define+AES_JTAG); SFX="_jtag"
  GLS_TB=("$HERE/tb/aes_if.sv" "$HERE/tb/axi4l_if.sv" "$HERE/tb/aes_lp_if.sv" "$HERE/tb/dbg_if.sv" "$HERE/tb/aes_tb_pkg.sv"
          "$HERE/tb/aes_dbg_pkg.sv" "$HERE/tb/aes_jtag_pkg.sv" "$HERE/tb/tb_top.sv")
fi
if [ "${LP:-0}" = 1 ]; then AXI_DEF=(+define+AES_LP -upf "${UPF_FILE:-$HERE/upf/aes_lp_top.upf}"); SFX="_lp"; fi
if [ "${PIPE:-0}" = 1 ]; then
  SFX="_pipe"; TOP=tb_pipe_top; COVDUT=aes128_pipe
  TB_SRC=("$HERE/model/aes_ref.c" "$HERE/tb_pipe/aes_pipe_if.sv" "$HERE/tb_pipe/aes_pipe_tb_pkg.sv"
          "$HERE/tb_pipe/aes_pipe_sva.sv" "$HERE/tb_pipe/tb_pipe_top.sv")
  GLS_TB=("$HERE/tb_pipe/aes_pipe_if.sv" "$HERE/tb_pipe/aes_pipe_tb_pkg.sv" "$HERE/tb_pipe/aes_pipe_sva.sv"
          "$HERE/tb_pipe/tb_pipe_top.sv")
  # Power workload: pipeline full (1000 blocks back to back, new key on half of them).
  SAIF_TEST="pipe_rand_test 7 +N_OPS=1000 +B2B"
fi
if [ "${DMA:-0}" = 1 ]; then
  SFX="_dma"; TOP=tb_dma_top; COVDUT=aes_dma_sys
  TB_SRC=("$HERE/model/aes_ref.c" "$HERE/tb_dma/dma_if.sv" "$HERE/tb/aes_sva.sv" "$HERE/tb/aes_axi4l_sva.sv"
          "$HERE/tb/aes_dma_sva.sv" "$HERE/tb_dma/dma_tb_pkg.sv" "$HERE/tb_dma/tb_dma_top.sv")
fi
COV_METRICS="line+cond+fsm+tgl+branch+assert"
GLS_ROOT="${GLS_ROOT:-$HERE/../pnr_opt/gls}"
ASAP7_VERILOG="${ASAP7_VERILOG:-/courses/ee6693/tech/asap7/asap7sc7p5t_28/Verilog}"
GLS_TESTS=("aes_fips_test 1" "aes_reg_test 1" "aes_rand_test 1 +N_OPS=60" "aes_rand_test 2 +N_OPS=60"
           "aes_rand_test 3 +N_OPS=60" "aes_busy_test 1")
[ "${JTAG:-0}" = 1 ] && GLS_TESTS=("aes_jtag_tap_test 1" "aes_jtag_gls_test 1" "aes_jtag_gls_test 2 +RTI_IDLE=0"
                                   "aes_cti_test 1" "aes_fips_test 1" "aes_rand_test 1 +N_OPS=60")
[ "${PIPE:-0}" = 1 ] && GLS_TESTS=("pipe_fips_test 1" "pipe_rand_test 1 +N_OPS=300" "pipe_rand_test 2 +N_OPS=300 +B2B"
                                   "pipe_rand_test 3 +N_OPS=300 +NEWKEY=0" "pipe_reset_test 1")
mode="${1:?mode}"; shift

compile() {
  local design="$1" dir="$WORK/$1$SFX"
  mkdir -p "$dir"; cd "$dir"
  if [ "${PIPE:-0}" = 1 ]; then   # forward S-box sources of the tree + the pipeline
    grep -E '^(aes_sbox\.v|av_(explorer|forward).*\.v)$' "$RTL_ROOT/$design/filelist.txt" | sed "s|^|$RTL_ROOT/$design/|" > rtl.f
    echo "$RTL_EXT/aes128_pipe.v" >> rtl.f
  else
    sed "s|^|$RTL_ROOT/$design/|" "$RTL_ROOT/$design/filelist.txt" > rtl.f
    [ -n "$SFX" ] && echo "$RTL_EXT/aes_axi4l.v" >> rtl.f
    [ "$SFX" = _lp ] && echo "$RTL_EXT/aes_lp_top.v" >> rtl.f
    [ "$SFX" = _dbg ] && printf '%s\n' "$RTL_EXT/aes_dbg_mon.v" "$RTL_EXT/aes_axi4l_dbg.v" >> rtl.f
    [ "$SFX" = _dma ] && printf '%s\n' "$RTL_EXT/aes_axil_xbar.v" "$RTL_EXT/aes_dma.v" "$RTL_EXT/aes_dma_sys.v" >> rtl.f
    [ "$SFX" = _jtag ] && printf '%s\n' "$RTL_EXT/aes_dbg_mon.v" "$RTL_EXT/aes_jtag_dap.v" "$RTL_EXT/aes_apb_arb.v" \
                                          "$RTL_EXT/aes_cti.v" "$RTL_EXT/aes_axi4l_jtag.v" >> rtl.f
  fi
  if [ "$SIM" = vcs ]; then
    vcs -full64 -sverilog -ntb_opts uvm-1.2 -timescale=1ns/1ps -debug_access+all "${AXI_DEF[@]}" \
        -cm "$COV_METRICS" -cm_dir cov.vdb \
        -f rtl.f "${TB_SRC[@]}" -top $TOP -o simv -l compile.log
  else
    xrun -64bit -sv -uvm -uvmhome CDNS-1.2 -timescale 1ns/1ps -access +rwc -elaborate "${AXI_DEF[@]}" \
         -coverage all -covdut $COVDUT -f rtl.f "${TB_SRC[@]}" -top $TOP -l compile.log
  fi
}

sim() {
  local test="$1" seed="$2" design="${3:-original}"
  shift 3 || shift $#
  local dir="$WORK/$design$SFX" log="logs/${test}_${seed}.log"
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
    echo "PASS $design$SFX $test seed=$seed $(grep -oE '(ops predicted|blocks in).*' "$log" | head -1 | cut -c1-200)"
  else
    echo "FAIL $design$SFX $test seed=$seed  (see $dir/$log)"
    grep -E 'UVM_(ERROR|FATAL) |\*E,|\*F,|Error-|Offending|failed' "$log" | head -6 || true
    return 1
  fi
}

regress() {
  local design="${1:-original}" fails=0
  compile "$design" > /dev/null
  if [ "${PIPE:-0}" = 1 ]; then pipe_regress "$design"; return $?; fi
  if [ "${DMA:-0}" = 1 ]; then dma_regress "$design"; return $?; fi
  for t in aes_fips_test aes_reg_test; do sim "$t" 1 "$design" || fails=$((fails+1)); done
  for s in 1 2 3 4 5 6 7 8; do sim aes_rand_test "$s" "$design" +N_OPS=60 || fails=$((fails+1)); done
  for s in 11 12 13 14; do sim aes_reset_test "$s" "$design" || fails=$((fails+1)); done
  sim aes_fsm_reset_test 1 "$design" || fails=$((fails+1))
  # Commands written while busy (bug AES-1, fixed in pnr_opt/make_rtl.py; fails on --unfixed RTL).
  sim aes_busy_test 1 "$design" || fails=$((fails+1))
  [ -n "$SFX" ] && { sim aes_axi_strobe_test 1 "$design" || fails=$((fails+1)); }
  if [ "$SFX" = _lp ]; then for s in 1 2 3; do sim aes_lp_test "$s" "$design" || fails=$((fails+1)); done; fi
  # Register model: reset values + RAL-driven operations; AXI: SLVERR writes through RAL.
  for s in 1 2; do sim aes_ral_test "$s" "$design" || fails=$((fails+1)); done
  [ -n "$SFX" ] && { sim aes_ral_slverr_test 1 "$design" || fails=$((fails+1)); }
  if [ "$SFX" = _dbg ] || [ "$SFX" = _jtag ]; then
    for s in 1 2 3 4; do sim aes_dbg_apb_test "$s" "$design" || fails=$((fails+1)); done
    for s in 1 2 3 4; do sim aes_dbg_stream_test "$s" "$design" || fails=$((fails+1)); done
    for s in 1 2; do sim aes_dbg_trig_test "$s" "$design" || fails=$((fails+1)); done
  fi
  if [ "$SFX" = _jtag ]; then
    for s in 1 2; do sim aes_jtag_tap_test "$s" "$design" || fails=$((fails+1)); done
    for s in 1 2; do sim aes_jtag_dbg_test "$s" "$design" || fails=$((fails+1)); done
    # no Run-Test/Idle cycles: most polls find the port busy, some requests overrun
    for s in 3 4; do sim aes_jtag_dbg_test "$s" "$design" +RTI_IDLE=0 || fails=$((fails+1)); done
    for s in 1 2 3; do sim aes_cti_test "$s" "$design" || fails=$((fails+1)); done
    # the gate-level test (top-level ports only) on RTL too
    sim aes_jtag_gls_test 1 "$design" || fails=$((fails+1))
    sim aes_jtag_gls_test 2 "$design" +RTI_IDLE=0 || fails=$((fails+1))
  fi
  coverage "$design"
  echo "regression: $fails failing runs; coverage in $WORK/$design$SFX/coverage_summary.txt"
  return $fails
}

# Pipeline: FIPS, mixed-gap random, back-to-back, same-key, resets during traffic.
pipe_regress() {
  local design="$1" fails=0
  sim pipe_fips_test 1 "$design" || fails=$((fails+1))
  for s in 1 2 3 4; do sim pipe_rand_test "$s" "$design" +N_OPS=500 || fails=$((fails+1)); done
  for s in 5 6; do sim pipe_rand_test "$s" "$design" +N_OPS=1000 +B2B || fails=$((fails+1)); done
  sim pipe_rand_test 7 "$design" +N_OPS=300 +NEWKEY=0 || fails=$((fails+1))
  for s in 11 12 13; do sim pipe_reset_test "$s" "$design" || fails=$((fails+1)); done
  coverage "$design"
  echo "regression: $fails failing runs; coverage in $WORK/$design$SFX/coverage_summary.txt"
  return $fails
}

# DMA subsystem: register corner cases + transfers on ideal and slow memory, long transfers with
# CPU traffic (incl. DECERR), memory error injection. +DMA_K picks the beat the data-order
# assertions follow.
dma_regress() {
  local design="$1" fails=0
  for s in 1 2 3 4; do sim dma_basic_test "$s" "$design" +DMA_K=$((s * 7)) || fails=$((fails+1)); done
  for s in 5 6 7; do sim dma_stress_test "$s" "$design" +DMA_K=$((s * 11)) || fails=$((fails+1)); done
  for s in 8 9; do sim dma_err_test "$s" "$design" +DMA_K=$s || fails=$((fails+1)); done
  coverage "$design"
  echo "regression: $fails failing runs; coverage in $WORK/$design$SFX/coverage_summary.txt"
  return $fails
}

coverage() {
  local design="$1"
  cd "$WORK/$design$SFX"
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
  local dir="$WORK/gls_${design}${SFX}_${corner}" fails=0
  mkdir -p "$dir"; cd "$dir"
  # <top>.funct.v / .funct.sdf (run_trial export: top cell name; run_signoff: aes.*), gzipped or not
  for e in funct.v funct.sdf; do
    local f; f=$(ls "$src"/*."$e".gz "$src"/*."$e" 2>/dev/null | head -1 || true)
    case "$f" in *.gz) gunzip -c "$f" > "aes.$e" ;; ?*) cp "$f" "aes.$e" ;; esac
  done
  [ -f aes.funct.v ] || { echo "no netlist in $src"; return 2; }
  local cells=() timing=(+nospecify +notimingcheck +delay_mode_zero)
  # Plain sources, not -v: the files share UDPs behind `ifdef guards, which -v lookup misses.
  for f in "$ASAP7_VERILOG"/*_{RVT,LVT,SLVT}_*.v; do cells+=("$f"); done
  if [ "$corner" != zero ]; then
    [ -f aes.funct.sdf ] || { echo "no SDF in $src"; return 2; }
    timing=(-sdf "$corner:$TOP.dut:aes.funct.sdf" +neg_tchk -negdelay +sdfverbose)
    # JTAG top: the first stage of each data synchronizer samples a signal from the other
    # clock domain (or a pin), so its setup/hold checks fail by design and its notifier would
    # make it X. Their SDF TIMINGCHECK entries are dropped (the model's own limits are 0);
    # every other flop, the reset synchronizers included, keeps its checks.
    if [ "$SFX" = _jtag ]; then
      python3 - aes.funct.sdf "${GLS_ASYNC_FF:-u_dap_req_sync_reg[0] u_dap_ack_sync_reg[0] u_cti_async_sync_reg[0]}" <<'PY'
import re, sys
path, names = sys.argv[1], sys.argv[2].split()
txt = open(path).read()
out, hit, pos = [], [], 0
# walk the CELL blocks by parenthesis depth; SDF escapes [ ] in names, compared unescaped
cells = [m.start() for m in re.finditer(r"\(CELL\b", txt)]
for k, s in enumerate(cells):
    d, j = 0, s
    while True:
        c = txt[j]
        if c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: break
        j += 1
    block = txt[s:j + 1]
    inst = re.search(r"\(INSTANCE\s+([^)]*)\)", block)
    inst = inst.group(1).strip().replace("\\", "") if inst else ""
    out.append(txt[pos:s])
    if inst in names:
        tc = block.find("(TIMINGCHECK")
        if tc >= 0:
            d2, e = 0, tc
            while True:
                c = block[e]
                if c == "(": d2 += 1
                elif c == ")":
                    d2 -= 1
                    if d2 == 0: break
                e += 1
            block = block[:tc] + block[e + 1:]
            hit.append(inst)
    out.append(block)
    pos = j + 1
out.append(txt[pos:])
open(path, "w").write("".join(out))
print("SDF: timing checks removed on %d first-stage synchronizer flops: %s" % (len(hit), " ".join(hit)))
missing = [x for x in names if x not in hit]
if missing: sys.exit("SDF: synchronizer instances not found: " + " ".join(missing))
PY
    fi
  fi
  local extra=()
  [ "$SFX" = _jtag ] && extra=(-pvalue+$TOP.TCK_PERIOD_NS=${GLS_TCK_NS:-20.0})
  vcs -full64 -sverilog -ntb_opts uvm-1.2 -timescale=1ns/1ps -override_timescale=1ns/1ps \
      +define+GATE_LEVEL +define+AES_DRV_SKEW=${GLS_SKEW:-0.3} -pvalue+$TOP.CLK_PERIOD_NS=1.0 ${GLS_DEFINES:-} \
      "${AXI_DEF[@]}" "${extra[@]}" "${timing[@]}" aes.funct.v "${cells[@]}" "$HERE/model/aes_ref.c" "${GLS_TB[@]}" \
      -top $TOP -o simv -l compile.log > /dev/null 2>&1 \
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
      echo "PASS gls $design$SFX $corner $test seed=$seed $(grep -oE '(ops predicted|blocks in).*' "$log" | head -1)"
    else
      echo "FAIL gls $design$SFX $corner $test seed=$seed  timing violations=$viol  (see $dir/$log)"
      grep -E 'UVM_(ERROR|FATAL) |Timing violation|Error-' "$log" | head -4 || true
      fails=$((fails+1))
    fi
  done
  echo "gls $design$SFX $corner: $fails failing runs"
  return $fails
}

case "$mode" in
  compile) compile "${1:-original}" ;;
  sim)     sim "$@" ;;
  regress) regress "${1:-original}" ;;
  gls)     gls "${1:-original}" "${2:-max}" ;;
  saif)    WORK="$WORK/saif" GLS_DEFINES=+define+DUMP_SAIF GLS_ONLY="$SAIF_TEST" \
             gls "${1:-original}" "${2:-typ}" && ls -la "$WORK/saif/gls_${1:-original}${SFX}_${2:-typ}/aes.saif" ;;
  *) echo "unknown mode $mode"; exit 2 ;;
esac
