# Completed evidence collection

`qualification_summary.py` packages the retained local gate records into an
English text report, JSON summary, per-run test-name CSV and source-bound copies.
It records the WSL software environment separately from the native cadpc12
profile, preserves UNKNOWN versus complete NEQ, and does not rerun tests/EDA or
claim a sealed main or qualified physical result. The current prepared appendix
is `auto_vlsi/work/delivery_preparation_01/qualification_02/`.

```powershell
.\.venv-auto-vlsi\Scripts\python.exe -m auto_vlsi_delivery.qualification_summary --workspace . --bridge-runs D:/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/runs --out auto_vlsi/work/qualification_handoff_new
```

These clients collect results after the running eight-hour main and its finite
fresh/physical continuation finish. They do not launch EDA, renew any clock,
repair acceptance, change an incumbent or qualify a physical implementation.

`inspect_owned_tree.sh` reports file names, sizes and omitted runtime directories
from the explicitly owned current roots. A live inventory is only a storage
observation. It cannot establish that a campaign or native gate is complete.

`qualification_costs.sh` reads the existing terminal qualification-stage
receipts from owned deployments 01-15, including failed, cancelled and timed-out
attempts. It retains the raw receipt records, their identities and missing
counter counts. Those measured stage subtotals exclude software development,
installation and other unmeasured setup; they are not total project elapsed
time and never become formal-main quality observations.

`model_helpers.sh` collects only the two small task-owned model-loading inputs
referenced by the frozen protocol: `loader.tcl` and the identity layer map.
It checks their exact paths, ownership, byte counts and protocol SHA-256 values.
Their historical comments are preserved; the actual native qualification is
established by the current frozen entry evidence, not those comments. Complete
timing/extraction technology contents remain external.

After the finite workflow reports `NATIVE_PHASES_AND_REPORT_DATA_COMPLETE` and
its controllers have exited, run from PowerShell:

```powershell
wsl --exec bash /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi_delivery/export_remote.sh /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi/work/completed_evidence_01.tar.gz
.\.venv-auto-vlsi\Scripts\python.exe -m auto_vlsi_delivery.unpack_evidence --archive auto_vlsi/work/completed_evidence_01.tar.gz --out auto_vlsi/work/completed_evidence_01
```

Both output paths must be new. The remote collector requires sealed main,
confirmation and physical databases and refuses live execution owners or an
unreconciled SQLite WAL. Compression runs on one CPU from the qualified pool at
nice 10; its additional costs are recorded outside the scientific allowances.

The export includes the actual native qualification 13 and 15 trees and the
post-lock tree. It records regular-file SHA-256 identities, original absolute
paths, archive-relative paths, explicitly omitted artifacts and export costs.
Complete protected Liberty/LEF/QRC files and their interpretation store,
rebuildable runtime homes/caches, native binary databases, symlinks and a
duplicate received source archive are excluded. The exact deliberate empty
Liberty fixture for the missing-model negative case is retained as a test input.
Text RTL/netlists, scripts,
native logs, reports, proofs, receipts, database history and manifests remain.
The separately supplied source capsule contains public dependencies and the
exact original source archives. Protected technology and licensed tools remain
external prerequisites for native reproduction.

The local extractor uses the explicit manifest, accepts only regular files in
the three expected roots, rejects duplicate or escaping paths, and preserves
all raw bytes. It reports the remote-to-local parent mapping without rewriting
immutable absolute references. Offline report rendering uses the exported
report-data manifests; a full native evidence re-consumption still requires
the recorded remote source paths and licensed technology environment.
