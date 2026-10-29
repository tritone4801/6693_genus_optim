# Proposed no-filename SDC export helper: local test scope

`../sdc_export.tcl` exposes `r9_2_export_sdc OWNED_OUTPUT_ROOT DECLARED_TARGET VIEW`.
The caller must own the real output root, have created the target parent, and
pass a new target within that root. The helper reserves a unique per-call
attempt, invokes only the documented `write_sdc -view VIEW` with no filename
inside its fresh empty `files/` directory, and discovers the actual output name.
It neither guesses a basename nor assumes stdout/Tcl return contains SDC.

The retained installed 21.16 `write_sdc` reference documents optional filename
and default generation in the current directory. The retained `redirect`
reference does not establish a `-file` option or that redirecting write_sdc
captures SDC. These facts support this **proposed** interface, not native success.
Exact hotfix/mode/command behavior remains to be verified under separately
bounded physical admission after the main campaign is quiescent.

The helper requires exactly one regular, nonempty output with a primary
`create_clock` and another substantive SDC timing/constraint command. This is a
minimum file-format guard, not complete fixed-contract validation. Existing
native readback/admission must still verify all constraints and physical gates.
No exported SDC text is executed by this helper. It writes the destination with
exclusive creation, verifies byte readback, preserves the original discovered
file, and restores the caller cwd after success or errors. Every admitted
attempt retains `evidence.tcllist`, command/proc/alias provenance and raw outputs;
claim files and failed attempt directories are not automatically removed.

The current local run passed 20 tests with Tcl 8.6.12 embedded in the bundled
Python on Windows. `sdc_export_mock_validation.json` binds helper/test source and
records the exact log. Cases cover successful unknown basenames, nested targets,
proc/alias provenance, zero/multiple/hidden outputs, empty/log/comment-only files,
non-files and mocked symlinks, existing/appearing destinations, target escape,
command failure/nonlocal return, missing command, invalid view and cwd changes.
The symlink cases mock lstat type responses, so they do not claim real Unix or
Innovus runtime validation. The first two failed test-harness logs remain kept.

Run locally from the R9 directory with a Python providing tkinter/Tcl:

```powershell
python physical_r9_2/adapter/tests/test_sdc_export.py -v
```

No SSH, Innovus, Genus, Conformal, owner, or physical experiment was started by
these tests. No old `physical/` file or frozen main producer was changed.

## Actual Linux Tcl follow-up

The Linux Tcl dependency is now supplied by download and extraction only of the
Ubuntu noble/main `tcl8.6` and `libtcl8.6` packages, exact version
`8.6.14+dfsg-1build1`, from the official archive URI resolved by apt metadata.
No system package installation, sudo, Cadence/PDK change or remote operation was
performed. The runtime is in ignored `work/tooling/tcl8.6_8.6.14_20261029_r1/`.
`linux_01/runtime_provenance.json` and copied apt metadata/download/extraction
logs preserve the source/version; `runtime_ldd.log` confirms the local extracted
Tcl library was loaded. Environment overrides apply only to the test subprocess.

`linux_01/validation.json` records **26 passing actual Linux Tcl 8.6.14 cases**,
with no failures. The runner extracts the exact mock and SDC fixture from the
current Windows test source and requires every one of its 20 behavior names to
pass. The six additional Linux cases cover four real symbolic-link situations
(output, destination, parent and owned root), unique repeated export workspaces,
and exact CRLF-byte preservation. These are actual local POSIX filesystem cases;
only the write_sdc command itself remains mocked. The owned `/tmp` fixture root
is retained and identified in the validation receipt.

Run in WSL from the R9 root (fresh output directory required):

```sh
python3 -B physical_r9_2/adapter/tests/run_linux_sdc_export_mocks.py \
  --tclsh work/tooling/tcl8.6_8.6.14_20261029_r1/extracted/usr/bin/tclsh8.6 \
  --library work/tooling/tcl8.6_8.6.14_20261029_r1/extracted/usr/share/tcltk/tcl8.6 \
  --lib-dir work/tooling/tcl8.6_8.6.14_20261029_r1/extracted/usr/lib/x86_64-linux-gnu \
  --output-dir physical_r9_2/adapter/tests/NEW_LINUX_VERSION
```

This closes the helper's Linux Tcl/filesystem verification gap, independently
of Python tkinter availability in WSL. It does not turn the broader physical
suite's historical tkinter skips into passes, nor establish Innovus behavior,
complete SDC contract preservation, native baseline qualification or sign-off.
The production helper source is unchanged from its Windows mock-tested binding.
