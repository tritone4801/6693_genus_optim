#!/bin/bash
# Modus ATPG on a scan-inserted synthesis run (run_trial.py knobs syncrst+scanN, --stop syn):
#   run_modus.sh <rundir> <out_dir>
# Uses the Genus-written template (syn/output/modus/runmodus.atpg.tcl) with the fault model
# extended to dynamic faults: stuck-at ATPG (create_logic_tests), then transition-fault ATPG
# (create_logic_delay_tests, launch-off-capture). Vector writing and the toggle report are
# dropped. Logs and a summary (coverage, pattern counts) go to <out_dir>.
set -euo pipefail
RUN="$(cd "${1:?rundir}" && pwd)"; OUT="${2:?out_dir}"
M="$RUN/syn/output/modus"
[ -f "$M/runmodus.atpg.tcl" ] || { echo "no Modus template in $M"; exit 1; }
python3 - "$M/runmodus.atpg.tcl" "$M/run_atpg.tcl" <<'EOF'
import re, sys
t = open(sys.argv[1]).read()
t = t.replace("-includedynamic\t no", "-includedynamic\t yes")
assert "-includedynamic\t yes" in t, "fault model option not found"
# keep everything up to and including stuck-at ATPG, then transition ATPG, commit, exit
cut = t.index("#-------------------------------------------------------------------------------\n# ATPG - Report")
t = t[:cut] + """
commit_tests -inexperiment aes_atpg -testmode FULLSCAN
check_log log_commit_tests_FULLSCAN_aes_atpg

#-------------------------------------------------------------------------------
# ATPG - TRANSITION FAULTS (launch-off-capture)
#-------------------------------------------------------------------------------
create_logic_delay_tests -experiment aes_tdf -testmode FULLSCAN
check_log log_create_logic_delay_tests_FULLSCAN_aes_tdf
commit_tests -inexperiment aes_tdf -testmode FULLSCAN
report_fault_statistics -testmode FULLSCAN -experiment aes_tdf
exit
"""
open(sys.argv[2], "w").write(t)
EOF
cd "$RUN/syn/work"
/tools/cadence/MODUS22.12/bin/modus -file "$M/run_atpg.tcl" > "$M/modus_console.log" 2>&1 || true
mkdir -p "$OUT"
cp -r "$M/testresults/logs" "$OUT/modus_logs" 2>/dev/null || true
cp "$M/modus_console.log" "$OUT/"
L="$M/testresults/logs"
{
  for s in "stuck-at:log_create_logic_tests_FULLSCAN_aes_atpg" "transition:log_create_logic_delay_tests_FULLSCAN_aes_tdf"; do
    f=$(ls "$L"/${s#*:}* 2>/dev/null | tail -1); [ -n "$f" ] || continue
    echo "== ${s%%:*}"
    grep -E "^Total (Static|Dynamic)" "$f" | tail -2
    sed -n '/Final Pattern Statistics/,/^ Total/p' "$f" | grep -E "^ (Scan|Logic|Total) "
  done
  echo "== verify_test_structures"
  grep -hE "TSV-06[8]|TSV-56[78]" "$L"/log_verify_test_structures_* 2>/dev/null | head -3 || true
} > "$OUT/atpg_summary.txt"
cat "$OUT/atpg_summary.txt"
