"""Derive the generic two-core producer from the repository's precise exporter.

This is a development operation; the emitted Tcl is frozen before qualification.
Historical scripts and owners remain unchanged.
"""
from pathlib import Path
from auto_vlsi.common import durable_bytes, file_ref, write_json

root = Path(__file__).parents[2]
source = root/"R8/flow/synthesize.tcl"
raw = source.read_text()
changes = [
    ("set_db max_cpus_per_server 8", "set_db max_cpus_per_server 2\n    if {[get_db max_cpus_per_server] != 2} {error \"Two-core limit readback failed\"}\n    sm_scalar max_cpus_per_server [get_db max_cpus_per_server]\n    set_db auto_ungroup both\n    if {[get_db auto_ungroup] ne \"both\"} {error \"Frozen auto_ungroup policy failed\"}"),
    ("read_hdl $sources", "read_hdl -sv $sources"),
    ("if {![llength $sources]} {foreach n {sha256_k_constants.v sha256_w_mem.v sha256_core.v sha256.v} {lappend sources [file join $sm_root vendor tutorial_genus sources $n]}}",
     "if {![llength $sources]} {error \"Explicit ordered original/candidate RTL sources required\"}"),
    ("set sm_top [sm_env SHA_TOP sha256]; set sm_clock [sm_env SHA_CLOCK clk]; set sm_reset [sm_env SHA_RESET reset_n]",
     "set sm_top [sm_env SHA_TOP {}]; set sm_clock [sm_env SHA_CLOCK {}]; set sm_reset [sm_env SHA_RESET {}]\n    if {$sm_top eq {} || $sm_clock eq {} || $sm_reset eq {}} {error \"Explicit design contract required\"}"),
]
for before, after in changes:
    if raw.count(before) != 1:
        raise ValueError("Historical exporter no longer matches the reviewed derivation")
    raw = raw.replace(before, after)
# Keep the historical completion marker solely for the unchanged precision
# parser's wire format; actual top/source identities are checked independently.
raw = raw.replace("SHA_", "AV_").replace("AV_NATIVE_MEASUREMENT_COMPLETE", "SHA_NATIVE_MEASUREMENT_COMPLETE")
raw = raw.replace("# AV_GENERIC/MAP/OPT; default DUT and source order are the locked SHA256.",
                  "# AV_GENERIC/MAP/OPT; explicit top and ordered source set are mandatory.")
raw = "# AUTO_VLSI generic fresh-RTL producer, derived from R8's precise exporter.\n" + raw
destination = root/"auto_vlsi/native/synthesize.tcl"
durable_bytes(destination, raw.encode())
write_json(destination.with_suffix(".derivation.json"), {"schema_version": "auto_vlsi.native_derivation.v1",
    "source": file_ref(source, logical_path="R8/flow/synthesize.tcl"),
    "output": file_ref(destination, logical_path="auto_vlsi/native/synthesize.tcl"),
    "changes": ["explicit_design_and_ordered_sources", "two_core_native_readback", "explicit_auto_ungroup_both",
                "systemverilog_input", "AV_environment_namespace"],
    "legacy_wire_marker": "SHA_NATIVE_MEASUREMENT_COMPLETE", "native_qualified": False})
