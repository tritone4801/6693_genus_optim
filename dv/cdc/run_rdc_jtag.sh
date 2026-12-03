#!/bin/bash
# Questa RDC (resetcheck) on aes_axi4l_jtag (aclk + tck), RTL only. Clock and port domains
# follow pnr_opt/mclk/aes_axi4l_jtag.sdc. Needs Questa 2022.3+ (qverify) and
# MGLS_LICENSE_FILE.   Usage: dv/cdc/run_cdc_jtag.sh [design]  (default original)
set -euo pipefail
D="${1:-original}"
CODE="$(cd "$(dirname "$0")/../../pnr_opt" && pwd)"
QV_BIN="$(dirname "$(readlink -f "$(command -v qverify)")")"
MT="$QV_BIN/../share/modeltech/linux_x86_64"   # vlog matching qverify
OUT="${OUT:-${TMPDIR:-/tmp}/aes_rdc/jtag_$D}"
rm -rf "$OUT"; mkdir -p "$OUT"; cd "$OUT"

files=()
while read -r f; do [ -n "$f" ] && files+=("$CODE/rtl/$D/$f"); done < "$CODE/rtl/$D/filelist.txt"
for f in aes_axi4l.v aes_dbg_mon.v aes_jtag_dap.v aes_apb_arb.v aes_cti.v aes_axi4l_jtag.v; do
    files+=("$CODE/rtl_ext/$f")
done
"$MT"/vlib work > /dev/null
"$MT"/vlog -sv "${files[@]}" > vlog.log

cat > cdc.do <<'DO'
netlist clock aclk -group ACLK
netlist clock tck  -group TCK
netlist reset aresetn    -active_low -async
netlist reset core_rst_n -active_low -async
netlist reset trst_n     -active_low -async
netlist port domain s_axi_awaddr s_axi_awprot s_axi_awvalid s_axi_wdata s_axi_wstrb s_axi_wvalid s_axi_bready s_axi_araddr s_axi_arprot s_axi_arvalid s_axi_rready -clock aclk
netlist port domain s_axi_awready s_axi_wready s_axi_bresp s_axi_bvalid s_axi_arready s_axi_rdata s_axi_rresp s_axi_rvalid -clock aclk
netlist port domain dbg_psel dbg_penable dbg_pwrite dbg_paddr dbg_pwdata dbg_prdata dbg_pready dbg_pslverr -clock aclk
netlist port domain m_axis_trace_tdata m_axis_trace_tvalid m_axis_trace_tready m_axis_trace_tlast -clock aclk
netlist port domain tms tdi tdo tdo_en -clock tck
netlist port domain cti_trig_in -async
__ORDER__
resetcheck run -d aes_axi4l_jtag
resetcheck generate report resetcheck_detail.rpt
exit
DO
# The AES core reset is (u_axi.rst_sync[1] & core_rst_n): it asserts whenever
# aresetn does. ORDER="" reproduces the raw run (9 violations).
ORDER="${ORDER-resetcheck order assert -from u_axi.u_aes.reset_n -to aresetn}"
sed -i "s|__ORDER__|${ORDER}|" cdc.do
qverify -c -od qv_out -do cdc.do > qverify.log 2>&1 || true
grep -E "^# (Fatal|Error)" qverify.log | head -5 || true
echo "== aes_axi4l_jtag ($D) =="
sed -n '/^Total number of checks/,/^Filtered (/p' qv_out/resetcheck.rpt | grep -v '^-*$'
