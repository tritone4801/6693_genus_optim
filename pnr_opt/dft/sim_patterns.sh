#!/bin/bash
# Gate-level simulation of the committed Modus patterns (stuck-at + transition) on the
# scan-inserted netlist, with VCS (the Genus template uses Xcelium, which crashes here):
#   sim_patterns.sh <rundir> <out_dir> [serial|parallel]
# serial: every pattern is shifted through the 8 scan chains (checks the chains and the
# capture); parallel: scan state is forced directly (checks capture only, much faster).
# Zero delay, TT cell models. The Modus testbench compares every scan-out and primary
# output against the expected values and counts miscompares.
set -euo pipefail
RUN="$(cd "${1:?rundir}" && pwd)"; OUT="${2:?out_dir}"; FMT="${3:-serial}"
M="$RUN/syn/output/modus"
CELLS="${ASAP7_VERILOG:-/courses/ee6693/tech/asap7/asap7sc7p5t_28/Verilog}"
mkdir -p "$OUT"
cat > "$M/write_vec_$FMT.tcl" <<EOF
set_db workdir $M
write_vectors -testmode FULLSCAN -language verilog -scanformat $FMT -outputfilename VEC_$FMT
exit
EOF
(cd "$RUN/syn/work" && /tools/cadence/MODUS22.12/bin/modus -file "$M/write_vec_$FMT.tcl" > "$M/write_vec_$FMT.log" 2>&1) || true
V="$M/testresults/verilog"
MAIN=$(ls "$V"/VEC_${FMT}*mainsim.v 2>/dev/null | head -1)
[ -n "$MAIN" ] || { echo "no mainsim.v from write_vectors (see $M/write_vec_$FMT.log)"; exit 1; }
args=(); i=1
for f in $(ls "$V"/VEC_${FMT}.[0-9]*.verilog | sort -V); do args+=("+TESTFILE$i=$f"); i=$((i+1)); done
W="$RUN/syn/work/patsim_$FMT"; mkdir -p "$W"; cd "$W"
# Cadence waveform tasks ($shm_open/$shm_probe) are not VCS system tasks: drop them
sed -E 's/\$shm_[a-z_]+[[:space:]]*\([^;]*\);/;/' "$MAIN" > mainsim.v
cells=(); for f in "$CELLS"/*_{RVT,LVT,SLVT}_TT_*.v; do cells+=("$f"); done
vcs -full64 -timescale=1ns/1ps -override_timescale=1ns/1ps +delay_mode_zero +nospecify +notimingcheck \
    "$M/aes.test_netlist.v" "${cells[@]}" mainsim.v -o simv -l compile.log > /dev/null 2>&1 \
  || { echo "VCS compile failed (see $W/compile.log)"; grep -m5 '^Error' compile.log; exit 1; }
./simv "${args[@]}" +HEARTBEAT -l sim.log > /dev/null 2>&1 || true
cp compile.log sim.log "$OUT/" 2>/dev/null
{
  echo "format $FMT, $((i-1)) test files"
  grep -iE "miscompare|patterns? (simulated|applied)|TEST(S)? (PASSED|FAILED)|Total" sim.log | tail -12
} | tee "$OUT/patsim_${FMT}_summary.txt"
