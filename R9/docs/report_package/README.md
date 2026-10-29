# R9.1 report source and renderer

**Reviewed final report:** `prepared/20261029T001143Z_final_r4/R9_1_Research_Report.pdf`, six pages including references, two columns, 10-point Times body. It uses only `results/epoch2/analysis/20261029T001143.079879Z`. All six pages were visually reviewed; the final float-layout change affects pages 4–6, with pages 1–3 pixel-identical to the prior reviewed export. The final narrative reports complete_below_target, 0.0525404% confirmed gain, 26 qualified PPA observations, and physical_unqualified after the native baseline import failure. It contains three actual-result figures; no postroute-pair figure is fabricated. Earlier prepared versions remain historical.

This package prepares the course report from a saved, read-only analysis snapshot.
The maximum final length is **six pages including references**, with two columns
and 10-point body text. It does not run EDA, decide scientific completion, change
the frozen producer, upload content, or submit coursework.

The current source is an editable research manuscript with status-aware sections.
No final PDF is issued while the native owner remains active. The proposal PDF
is separate in `../proposal_package/`.

## Files

- `report_source.md`: editable narrative, hypotheses, transformations, contract,
  qualification recovery, limits, and references. `{{TOKEN}}` fields receive actual
  observed values; they never represent invented or forecast results.
- `build_report.py`: CSV reader, evidence-linked manuscript generator, real-data
  plotting, and guarded ReportLab renderer. All outputs stay in this package.
- `prepared/<snapshot>/report.md`: readable manuscript for that exact snapshot.
- `prepared/<snapshot>/report_build.json`: input paths, source identities, cohort
  counts, actual completion status, and figure provenance.
- `prepared/<snapshot>/figures/`: generated only when qualified PPA measurements
  exist. No empty, simulated, or aspirational result figures are generated.

## Prepare a snapshot without producing a PDF

Run from the `R9` project directory with the bundled Python runtime:

```powershell
$reportPython = 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $reportPython -c 'import sys,runpy; sys.path.append(r"D:\PICO\.venv\Lib\site-packages"); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__")' docs/report_package/build_report.py --snapshot results/epoch2/analysis/20261028T195801.001649Z --contract control/frozen/r9_1_epoch2/contract.json --output-dir docs/report_package/prepared/NEW_VERSION
```

The bundled CPython 3.12 provides ReportLab 4.4.9 but currently lacks Matplotlib.
The command appends the existing `D:\PICO\.venv` CPython 3.12 packages for
Matplotlib 3.11.2; the combined import was checked with NumPy 2.3.5. It does not
install or overwrite packages. For a relocated package, supply a compatible
environment containing ReportLab, pypdf, Pillow, NumPy and Matplotlib, and run
`build_report.py` directly. `--no-plots` needs no Matplotlib.

Select an existing immutable snapshot explicitly. The generator does not choose
the newest directory, rebuild analysis, or read live operation receipts in place
of the snapshot. Additional sources are the pinned contract, editable manuscript,
saved R8 summary, local rotate16 validation, and compact mechanism records whose
native sources must already be bound by that selected snapshot.
Use `--help` for all options and `--no-plots` for text-only preparation.

The prepared 20261028T194835Z manuscript contains **two accepted replacement Q
fixtures, two historical original Q attempts, one pending baseline attempt, and
zero qualified PPA observations**. These counts describe that snapshot only.
They do not describe later campaign progress.

The subsequent prepared `20261028T195801Z_r2` snapshot contains the first accepted
MMM PPA result and a pending MME attempt. Its H1 prose uses actual leaf-cell
counts/areas and the saved worst-path endpoints, with one measured area/setup
plot. These diagnostics do not reconstruct topology, infer causality, or confirm
an improvement. The first preparation attempt lacked Matplotlib and produced no
report/PDF; its empty directory is retained.

The historical screening-phase manuscript is
`prepared/20261028T230915Z_screening_r2/report.md`, from the explicitly selected
`20261028T230915.835754Z` analysis snapshot. It contains five accepted baselines,
17 feasible screening PPA observations, one failed rotate16 precheck, the full
same-state domain and actual MMM/MME/HHE candidate crosses. The winner lock is
saved, but this snapshot has no C trial record and no native physical result.
It includes source-bound E13 path/area observations and the HHE hierarchy limit.
It is an interim manuscript and figures, without a final PDF or confirmed gain.
The r2 copy fixes crowded supplementary scatter-axis ticks; the previous copy
and all underlying measurements remain preserved.

## Final authoring

After the owner actually closes, refresh the analysis through its existing
read-only entrypoint, choose the resulting immutable snapshot, and review the
scientific interpretation against its cell/path evidence. Make final narrative
edits in `report_source.md`; regenerate the manuscript so they are reproducible.
The generator gives descriptive mapping and crossed-recipe coverage. It does
not infer topology or interaction causality from netlist hashes, fabricate
unmeasured actions, or fill in missing routed results.

Before the first actual PDF-authoring command, follow the installed PDF skill:
read its instructions, load bundled dependencies, and invoke its artifact-start
marker **once for this PDF operation**. Then repeat the preparation command for
the final snapshot with `--render-final`. This option refuses to render unless
the snapshot records a closed owner, no pending operations, and a published
completion result. A blocked or partial result can support a final report of
incomplete research, but is not promoted to `complete_no_gain` or success.

The output is `R9_1_Research_Report.pdf` beside that snapshot's manuscript.
The renderer refuses a result exceeding six pages. If content exceeds the limit,
edit the prose/table scope while retaining failures and qualifications; do not
reduce body font size. Render all pages with the bundled Poppler `pdftoppm`,
inspect every page for clipping, overlap, unreadable tables, misplaced captions,
and broken glyphs, and check extracted text. Retain only the reviewed final PDF
and useful editable sources/figures; temporary page renders are not deliverables.

## Interpretation rules

- `mechanism_notes.py` adds the K[5] control comparison, early Boolean/arithmetic
  pilots, E13's mapped W-expansion trace, actual recipe sensitivity, and the
  settled rotate16 failure only when the selected snapshot contains the relevant
  accepted feasible run IDs and matching native leaf/netlist/path bindings.
  Early snapshots omit later findings. The report build retains derived inputs
  and native source refs under `mechanism_evidence`; detailed examples remain in
  `../OBSERVED_MECHANISMS_R9_1.md` and `../mechanism_data/`. This does not confer
  completion authority or turn a pilot comparison into confirmed gain.
  Eight focused snapshot/binding checks passed; the saved log is
  `validation/report_mechanism_snapshot_tests_20261028.log`. HHE's flattened
  top-module bucket is not interpreted as the external wrapper alone.
- Only current-epoch, explicitly eligible rows enter PPA comparisons. Historical
  Q rows remain failure/lineage evidence and never establish new qualification.
- F/I/X/P means feasible, infeasible, nonqualified terminal, and pending attempt
  counts. Area and WNS ranges in the compact tables use accepted feasible rows;
  the accompanying CSV retains every attempt and all failed classifications.
- `winner_confirmed`, gain, and target attainment come only from the published
  completion result. A discovery minimum is provisional. The final conservative
  `min(B) - max(W)` statistic uses all comparable repetitions and is **not a
  confidence interval**.
- Cost rows are different scopes. `aggregation_role=total` is one inherited
  owner wall interval; `component` rows partition phases; `nested_prior_epoch`
  discloses the original failed epoch already inside that interval. Do not sum
  these rows. CPU/native subtotals stay unknown as totals when any member is
  unknown. Development and physical budgets remain separate.
- H4 requires actual qualified physical reports. Synthesis area and WNS do not
  establish post-CTS hold, routing closure, or multicorner sign-off. The
  `qualified_revised` model retains its independent RC-calibration limitation.
- The revised scope is user-authorized. Instructor approval is not established.
  Course repositories and technology files remain private.
