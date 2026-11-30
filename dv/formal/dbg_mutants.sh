#!/bin/bash
# Mutation check for the debug monitor proofs: each mutant re-introduces one bug
# class into a copy of aes_dbg_mon.v and must make JasperGold find a counterexample.
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> ./dbg_mutants.sh [workdir]
set -euo pipefail
RTL_EXT="${RTL_EXT:?}"; DV_DIR="${DV_DIR:?}"
WORK="${1:-/workdir/$USER/aes_fv_dbg_mut}"
JG="${JG:-jg}"
mkdir -p "$WORK"
python3 - "$RTL_EXT/aes_dbg_mon.v" "$WORK" <<'EOF'
import os, sys
src, work = sys.argv[1], sys.argv[2]
t = open(src).read()
M = {
  # trace_clr in the cycle a stream beat leaves: write pointer behind the read pointer
  "clr_pop": ("wptr <= rptr + {{AW{1'b0}}, (m_axis_tvalid && !m_axis_tready) || pop};",
              "wptr <= rptr + {{AW{1'b0}}, (m_axis_tvalid && !m_axis_tready)};"),
  # one-entry pairing: B/R take the newest request instead of the oldest
  "no_shift_w": ("2'b01: begin wq[0] <= wq[1]; wq_n <= wq_n - 2'd1; end",
                 "2'b01: begin wq_n <= wq_n - 2'd1; end"),
  "no_shift_r": ("2'b01: begin rq[0] <= rq[1]; rq_n <= rq_n - 2'd1; end",
                 "2'b01: begin rq_n <= rq_n - 2'd1; end"),
  # AXI-Stream: TVALID withdrawn when stream_en is cleared
  "tvalid_drop": ("assign m_axis_tvalid = !empty && (stream_en || tv_hold);",
                  "assign m_axis_tvalid = !empty && stream_en;"),
  # APB pop of an entry that is pending on the stream
  "apb_pop_pending": ("&& !stream_en && !tv_hold && !empty;", "&& !stream_en && !empty;"),
  # push without checking room
  "no_room": ("? n_cap : room[1:0];", "? n_cap : n_cap;"),
  # simultaneous B and R: only one entry recorded
  "one_push": ("if (n_push == 2'd2) mem[wptr[AW-1:0] + 1'b1] <= e_rd;", ""),
}
for name, (a, b) in M.items():
    assert t.count(a) == 1, name
    d = os.path.join(work, name); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "aes_dbg_mon.v"), "w").write(t.replace(a, b))
EOF
for d in "$WORK"/*/; do
  m=$(basename "$d"); mkdir -p "$d/ext"
  cp "$RTL_EXT/aes_axi4l.v" "$RTL_EXT/aes_axi4l_dbg.v" "$d/ext/"; cp "$d/aes_dbg_mon.v" "$d/ext/"
  (cd "$d" && RTL_EXT="$d/ext" DV_DIR="$DV_DIR" "$JG" -batch -tcl "$DV_DIR/formal/dbg_formal.tcl" > jg.log 2>&1 || true)
  cex=$(grep -E '^\[[0-9]+\]' "$d/formal_summary.txt" 2>/dev/null | awk '$3 == "cex" {print $2}' | sed 's/.*\.//' | sort -u | tr '\n' ' ')
  echo "$m: ${cex:-NOT CAUGHT}"
done
