#!/bin/bash
# Mutation check for the JTAG / arbiter / cross-trigger proofs: each mutant puts
# one bug into a copy of the RTL and must make JasperGold find a counterexample
# (run at the equal clock ratio; jtag_formal.tcl, RATIOS="equal 2 2").
#   RTL_EXT=<pnr_opt/rtl_ext> DV_DIR=<dv dir> ./jtag_mutants.sh [workdir]
set -euo pipefail
RTL_EXT="${RTL_EXT:?}"; DV_DIR="${DV_DIR:?}"
WORK="${1:-/workdir/$USER/aes_fv_jtag_mut}"
JG="${JG:-jg}"
FILES="aes_axi4l.v aes_dbg_mon.v aes_jtag_dap.v aes_apb_arb.v aes_cti.v aes_axi4l_jtag.v"
mkdir -p "$WORK"
python3 - "$RTL_EXT" "$WORK" $FILES <<'EOF'
import os, shutil, sys
ext, work, files = sys.argv[1], sys.argv[2], sys.argv[3:]
M = {
  # TAP: Exit2-DR with TMS = 0 goes to Pause-DR instead of Shift-DR
  "tap_exit2": ("aes_jtag_dap.v", "EX2_DR:  nstate = tms ? UP_DR  : SH_DR;", "EX2_DR:  nstate = tms ? UP_DR  : PA_DR;"),
  # TAP: Test-Logic-Reset does not reselect IDCODE
  "tap_no_idcode": ("aes_jtag_dap.v", "TLR:    ir <= I_IDCODE;", "TLR:    ;"),
  # access port: a new request is accepted while the previous one is in flight
  "dap_no_busy": ("aes_jtag_dap.v", "if (busy) ovr <= 1'b1;", "if (1'b0) ovr <= 1'b1;"),
  # access port: a poll (op 00) starts a bus access
  "dap_poll_issues": ("aes_jtag_dap.v", "wire        dbg_req = dbg_sr[1:0] == 2'b01 || dbg_sr[1:0] == 2'b10;", "wire        dbg_req = dbg_sr[1:0] != 2'b11;"),
  # access port: the capture reads the response registers while they may change
  "dap_cap_unsafe": ("aes_jtag_dap.v", "dbg_sr    <= {busy ? 32'h0 : rsp_rdata,", "dbg_sr    <= {rsp_rdata,"),
  # access port: status in the op bits of the capture (an unshifted scan re-issues it)
  "dap_cap_op": ("aes_jtag_dap.v", "ovr, busy ? 1'b0 : rsp_err, busy, 2'b00};", "ovr, 1'b0, 1'b0, busy ? 1'b0 : rsp_err, busy};"),
  # access port: acknowledge in the setup phase, before the slave answers
  "dap_early_ack": ("aes_jtag_dap.v", "        penable <= 1'b1;\n", "        penable <= 1'b1; ack_tgl <= !ack_tgl; req_seen <= !req_seen;\n"),
  # arbiter: a master that waited gets an access phase with no setup phase
  "arb_no_setup": ("aes_apb_arb.v", "assign s_penable = setup_done &&", "assign s_penable = 1'b1 &&"),
  # arbiter: fixed priority (the JTAG port can starve)
  "arb_fixed_prio": ("aes_apb_arb.v", "owner <= 2'd0; setup_done <= 1'b0; last_m1 <= g1;", "owner <= 2'd0; setup_done <= 1'b0; last_m1 <= 1'b1;"),
  # cross-trigger: INTACK wins over a new event in the same cycle
  "cti_ack_wins": ("aes_cti.v", "trig_out  <= (trig_out & ~ack) | out_set;", "trig_out  <= (trig_out | out_set) & ~ack;"),
  # cross-trigger: glben ignored
  "cti_no_glben": ("aes_cti.v", "ch[c] = ch[c] & glben;", "ch[c] = ch[c];"),
  # monitor: the trace freeze is ignored for reads
  "mon_freeze_rd": ("aes_dbg_mon.v", "wire  c_rd = trace_en && !freeze_trace && r_fire", "wire  c_rd = trace_en && r_fire"),
}
for name, (f, a, b) in M.items():
    d = os.path.join(work, name, "ext"); os.makedirs(d, exist_ok=True)
    for g in files: shutil.copy(os.path.join(ext, g), d)
    t = open(os.path.join(ext, f)).read()
    assert t.count(a) == 1, name
    open(os.path.join(d, f), "w").write(t.replace(a, b))
EOF
for d in "$WORK"/*/; do
  m=$(basename "$d")
  (cd "$d" && SKIP_LIVENESS=1 RATIOS="equal 2 2" PROVE_LIMIT=10m RTL_EXT="$d/ext" DV_DIR="$DV_DIR" \
     "$JG" -batch -tcl "$DV_DIR/formal/jtag_formal.tcl" > jg.log 2>&1 || true)
  cex=$(grep '^JTAG_RESULT' "$d/jg.log" | awk '$4 == "cex" {print $3}' | grep -v ':precondition' | sed 's/.*\.//' | sort -u | tr '\n' ' ' || true)
  echo "$m: ${cex:-NOT CAUGHT}"
done
