# Physical raw-result admission

`admission.py` is a pure reader. It starts no native process or owner. The entry
point is `parse_physical(operation, plan, source_facts)`; CLI usage is available
with `python physical/admission.py --help`. It returns `qualified`, `status`,
`diagnostics`, actual measurements when sufficiently established, retained
partial stage observations, and hashes of each consumed raw file.

The controller owns main-campaign admission replay, physical owner/attempt
allowances, fresh resource admission, remote process identity, complete wall
accounting, and immutable request/artifact transport. It must independently
replay the selected original-to-mapped proof before launching baseline attempt
one. The baseline pilot consumes **one of the three** physical slots; a failed
pilot stops comparison. A winner requires main independent confirmation. No
gate result here authorizes a native launch, replaces the owner, or extends time.

## Native interface

The operation directory retains:

- `job.json`, `source_facts.json`, and the full `bundle/plan.json` plus input and
  adapter files;
- `innovus.stdout.log` and `innovus.execution.json`, with actual PID/start ticks/
  boot identity, original deadline, exit status, terminal cleanup, and log hash;
- `bundle/output/reports/{place,cts,route}/` native reports, instance TSV,
  geometry/pin Tcl-list data, and emitted SDC;
- exact original RTL under `golden/`, the final exported postroute netlist, and
  `final_proof/{binding.json,...}`, `final_proof.stdout.log`, and
  `final_proof.execution.json`.

The parser checks all ten original selected technology identities, including
the **five explicit LVT TT Liberty files and unmodified technology LEF**. It
joins each actual instance to source Liberty/LEF area. Unknown functional cells,
foreign Vt cells, duplicate instances, or inconsistent coordinate areas block
acceptance. Inserted clock/buffer/repair cells remain in the final area. Physical
only, coordinate cell, core, die, and source-Liberty areas have separate fields.
Stage deltas record added/removed/replaced instances without inventing a reason
for each change.

The final proof is reparsed from its full raw Conformal log with the separately
versioned physical proof module. It requires production role, all 33 exact
public output bits, the four original golden sources, the exact final netlist,
five original decoded-library identities, normal completion, and no failed or
aborted points. A proof verdict Boolean alone cannot qualify the physical run.

## Installed format evidence and conservative limits

The source references are the installed Innovus **21.16** manuals retained in
`adapter/installed_*_reference.json`. Additional raw HTML and the three coverage
sample images are retained in `observations/installed_report_format_sources_20261028.json`
and `observations/coverage_manual_images_20261028.json`. They were read through
the existing SSH transport; no EDA executable was launched. They are private
course/reference material, not native R9 results.

- The actual coverage sample uses **No. of Checks**, split
  **ExternalDelay (Early)/(Late)**, and names such as **PulseWidth**. The gate
  requires setup, hold, and both external-delay directions with positive scope;
  checks count arithmetic and all untested details. Only individually listed
  constant `error` external checks are permitted, tied to full-top final proof.
  No `-exclude_untested` filtering is admitted.
- `report_constraint` without `-all_violators` documents the most critical DRV
  entry, not a count of all applicable pins. The gate parses this actual block
  or tabular shape and retains the independent all-violators report. Empty
  reports or `No paths found` never establish electrical applicability.
- `get_time_unit` documents fixed-decimal unit strings. The capacitance command
  reports picofarad units; `0.001000pf` is correctly recognized as one ff.
- Clock propagation uses the actual Tcl return captured as
  `R9_PROPAGATED_RETURN propagated`, plus the original command report and an
  independently parsed single-clock row. The parser does not require an invented
  named-row format. Period/waveform, 50/20 ps uncertainties, public IO delays,
  output loads, TT P/V/T, and tracked effective SDC commands remain checked.
  Intentional `set_propagated_clock` does not count as an SDC relaxation.
- The documented route summary supplies per-layer wire length and via counts;
  totals are recomputed. Actual exported DEF segments and resolved source/local
  via layer maps establish layer use, rather than soft routing preferences.
- No useful check-summary lines existed in the historical course Innovus log.
  The installed zero-result text format of connectivity, DRC, placement, and
  `check_timing` has therefore **not** been native-qualified here. The parser
  requires explicit recognized counts/normal summaries and rejects contradictory
  details, exclusions, empty files, and truncation. An unknown actual format is
  `inconclusive`, never an invented zero. The first counted baseline pilot is
  where actual runtime compatibility is observed.

The gate retains post-CTS and route timing, propagation, electrical checks,
geometry/connectivity, placement, wire length, and congestion. It checks fixed
77-bit public pin locations and core/die geometry throughout. It does not claim
antenna closure, metal-fill closure, foundry sign-off, multicorner sign-off,
independent RC calibration, die shrink, or statistical seed reproducibility.

Every `R9_SETTING` request/readback is replayed against the exact frozen `run.tcl`
and, when enabled, `power_grid.tcl`. Missing, extra, duplicated, changed, or
unknown-valued settings make admission inconclusive. Only the documented
boolean, scalar time/capacitance, and literal list/enum equivalences are accepted;
the Tcl adapter also rejects a mismatching actual readback before continuing.
Geometric coordinate readback remains at `measurement.stages.<stage>.geometry`.
The route check results are separate `connectivity_check`, `geometry_check`, and
`placement_check` fields, so a zero-count DRC report cannot overwrite core/die
coordinates or utilization inputs.

## Local verification

Run `python -m unittest discover -s physical/tests -p test_admission.py -v`.
The tests use explicitly labelled **synthetic parser inputs**, including shapes
verified against the retained manual images. They test consequential failures:
missing coverage/directions, hidden untested checks, incorrect clock/uncertainty,
empty electrical scope, contradictory slack, missing outputs/loads, changed
technology/area/budget, missing pins, forbidden/unresolved via layers, new SDC
exceptions, timeout, unknown cleanup, changed logs, and missing native artifacts.
Passing software tests are not a physical qualification receipt.
