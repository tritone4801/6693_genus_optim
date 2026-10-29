# R9.2 physical baseline failure: saved-data note

Explicit terminal snapshot: post_physical_20261029_r1. Actual disposition is physical_unqualified, terminal, with no unresolved operations. One baseline pilot ran; confirmed-winner and baseline-repeat roles did not execute. No code, raw evidence, owner or admission status is changed by this note.

## Directly observed interface behavior

- Actual tool: Innovus 21.16-s078_1, matched by the native program header.
- Only the actual import-stage BEGIN marker occurs; no import-stage END occurs. Reading MMMC, the mapped netlist and constraints does not establish a qualified completed import.
- At the imported.sdc checkpoint, the frozen helper invoked ::write_sdc -view R9_TT. Helper evidence records Tcl return code 0, options -code 0 -level 0, and 76593 characters / 279 lines of returned constraint-like text.
- The retained return begins with current_design and includes create_clock, I/O delays, load, uncertainty and exceptions. It was parsed only as data here. Completeness and equivalence to the frozen constraints were not established.
- discovered_outputs is empty; the helper records: Expected exactly one new write_sdc output, found 0. It restores the cwd, raises its export error, and the native execution/Innovus stage exit with code 1.
- This differs from the historical R9.1 positional-filename TCLCMD-981 rejection. R9.2 did not fail because the no-filename command returned a Tcl error; its file-output discovery contract failed after a code-0 return.

The raw stdout shows the command header and helper failure; this note does not claim stdout contains a complete SDC. The retained Tcl evidence confirms a constraint-text return, not a qualified exported artifact.

## Exact source locations

- Native stdout: physical_r9_2/runs/remote/physical_r9_2_01_baseline_pilot_physical/innovus.stdout.log (failure at line 847).
- Tcl helper evidence: physical_r9_2/runs/remote/physical_r9_2_01_baseline_pilot_physical/bundle/output/.r9_2_sdc_export_990576_1793307361989017_1/evidence.tcllist.
- Worker: physical_r9_2/runs/remote/physical_r9_2_01_baseline_pilot_physical/worker_result.json.
- Terminal pilot receipt: physical_r9_2/results/trials/physical_r9_2_01_baseline_pilot.json (2054021 bytes; selected fields only are copied into this memo).
- Final disposition and independent costs: physical_r9_2/final_disposition.json; results/r9_2_epoch1/physical/cost.json.

Existing snapshot/receipt source identities are reused in JSON. No extra checksum audit, native replay, Tcl-content evaluation, test or renderer was run.

## Costs and exit-status boundaries

| Scope | Wall seconds | CPU seconds | Relationship |
| --- | --- | --- | --- |
| Independent physical owner | 508.468645572662 | not a controller CPU profile | Includes setup, trial, gaps and closure |
| Complete baseline pilot | 280.882708297000 | nested native CPU only | Inside physical owner |
| Native worker operation | 198.887658347987 | 64.254405 | Inside complete pilot |
| Innovus subprocess | 147.880192198005 | 40.715552 | Inside native worker |

The actual physical keeper session 13589 and controller session 12918 both returned exit code 0. The native operation and Innovus subprocess returned exit code 1. Successful control-plane closure is not physical qualification. Do not sum nested wall scopes or add physical wall to the main eight-hour owner.

## Unexecuted scope

- floorplan qualification.
- placement.
- CTS.
- routing.
- postroute STA/setup/hold qualification.
- postroute DRC/connectivity/antenna/fill qualification.
- final original-to-physical-netlist LEC.
- confirmed-winner physical trial.
- baseline-repeat physical trial.
- baseline-winner routed comparison.

No qualified physical area, postroute timing, repair overhead or retained-area comparison is available; missing metrics stay unknown. The failure does not show that physical repair erased the synthesis gain.

## Main result and report-ready wording

The separate main study is complete_below_target, with min B=1304.25390 (original/MME) and max W=1302.63552 (T1/MMM): 0.1240847353% confirmed conservative synthesis reduction, below 1%. This is a joint RTL-plus-recipe result; physical failure does not invalidate it.

The original-baseline physical pilot remained physical_unqualified: in Innovus 21.16-s078_1, write_sdc returned constraint text (Tcl code 0), but the frozen import-stage helper discovered no new SDC file and aborted (native exit 1), before placement, CTS, routing, postroute STA, final physical LEC or baseline-winner comparison.

The independent physical owner used 508.469 s, including a 280.883 s complete pilot, 198.888 s native-worker wall and 64.254 CPU-s; these are nested scopes separate from the main owner, and controller/keeper exit 0 does not qualify the failed native flow.

## Future interface questions, not a repair or retry

The observed Tcl-return output is a concrete compatibility direction for a future separately registered experiment. Any return-value capture must first validate complete clock, I/O, load, electrical and exception semantics and safe exclusive artifact writing in the matched tool/mode; it has not been implemented or verified here. A working export alone would still not qualify the remaining physical flow.

The existing owner remains closed. Do not reopen it, alter frozen Tcl/runtime, relax checks, or reuse the two unexecuted planned roles as repair retries. The truthful unqualified physical outcome can remain in the final report, presentation and private package; artifact delivery should proceed without inventing physical success or creating an extra audit/repair gate.
