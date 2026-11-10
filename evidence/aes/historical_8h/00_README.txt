AUTO_VLSI AES — completed eight-hour experiment delivery

Implementation: COMPLETE
Native qualification: QUALIFIED
Campaign: SEALED (one original-start 28,800-second main)
Main target: PASS_STRICTLY_ABOVE_3_PERCENT
Exact whole-top synthesis area gain: 7.012909829299699541057219269%
Fresh fixed 2x2: SUPPORTED
Physical confirmation: UNAVAILABLE
Optional multi-method comparison: NOT_RUN

Start with report/REPORT.txt or report/REPORT.md and HANDOFF.md.
RESULT_SUMMARY.json records the independent completion dimensions.
DELIVERABLES.md maps every required output role to actual supplied files.

Original MHH baseline: 2207.92230 library_area; setup WNS 16.9 ps.
Locked trial 0031: explorer_normal forward / NIST low-depth inverse; HHE;
2053.08270 library_area; setup WNS 0.1 ps; TNS 0; complete C1/C2 PASS_PROVEN.
Fresh diagonal replay reproduced both areas and retained strict >3% gain.
These are one cold optimization history and one fixed replay set. They do not
establish statistical confidence or comparative optimizer superiority.

Actual native resources: cadpc12, one serial two-CPU lane (10,11), helper pool
(10,11,12,13), one representative per selected distinct physical core; shared
host and SMT siblings. Main aggregate soft memory 12 GiB, MemAvailable reserve
3 GiB, helper bound 1 GiB. Native tools read back two CPUs, nice at least 10.
Main sampled peak stage RSS sum: 2874949632 bytes.
Actual resource/CPU/wall costs and failed attempts are reported separately.

Code revision: a7d31e6ec3fa2f4b3508f3fcd523caccbc1e6c42
The exact qualified native base, applied eight-hour runtime, queued follow-up
and physical repair packages remain separate in source_capsule/. Current
implementation source and tests are provided plainly under implementation/.

Raw evidence: 7051 regular files, 1448910712 logical bytes.
raw/native_evidence.tar.gz preserves task-owned raw inputs, state databases,
events, decisions, RTL, netlists, logs, settings, proof evidence and reports.
Run EXPAND_RAW.ps1 with Python to expand and verify every raw file. Raw
references retain original remote paths; raw/local_receipt.json gives the
source-to-local path mapping. Runtime caches, native binary databases and
protected technology contents are omitted with explicit reasons in the export
manifest. Licensed Cadence binaries and protected PDK/RC files remain external.

The original task pack is preserved under task_pack_original/. Its historical
five-hour wording is superseded by USER_AMENDMENT_20261104.md and the explicit
runtime amendment. The original main clock was never restarted. The physical
repairs also retained their original six-hour start and deadline.
