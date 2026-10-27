# R8 English report and editable slides

These are local rendering helpers. They do not execute EDA or change campaign/model state. The English scientific wording lives in `tools/r8_build_report.py`; this document is build guidance, not a final deliverable.

The report consumes the real `r8_pilot_summary_v1` at `results/r8_campaign/summary.json`. The complete campaign must have no unresolved intents; all consumed rows must be terminal. A deliberately final partial campaign can use `--allow-partial`, which retains incomplete status and unavailable results. Do not use that switch while a campaign is still running.

Run from the R8 root with the bundled Python:

```powershell
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' tools/r8_build_report.py --prepare-only
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' tools/r8_build_report.py --phase-costs reports/costs_summary.json
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe' tools/r8_build_slides.mjs
```

Pass `--phase-costs reports/costs_summary.json` to consume the finalizer's actual `r8_delivery_costs_v1` object. Its `phases`, native coverage, failed/ineligible cost coverage, conservative tail/prestart components and separate R7/R6/A history remain in `report_data.json`. The PDF labels active/unstarted charges as unavailable and a nonfinal owner account as a closed-phase subtotal. It never converts null to zero or adds nested native/CPU time to owner wall. The original plain phase-list input remains supported.

The renderer also reads the actual `results/trials/r8_fixed_HME.json` by default. It describes this independent prelude separately and excludes it from every method curve, warm-start count and selector data. `--hme PATH` can select an explicit result file.

Outputs after real data arrive:

- `reports/output/PROJECT_REPORT_EN.pdf`: conference-style English report, enforced maximum six pages.
- `reports/output/PROJECT_PRESENTATION_EN.pptx`: eight editable slides, including native result chart and tables.
- `reports/build/report_data.json`: normalized actual data shared by both artifacts.
- `reports/build/report_page-*.png` and `reports/build/slides/slide_*.png`: review images.

Before delivery, inspect every rendered PDF page and slide and repair layout issues. The helpers never claim that a successful export proves visual quality. Preserve earlier versions: pass a new `--output` for PDF revisions and pass input JSON and a new PPTX path as the two slide-builder arguments.

## Actual completed-campaign preseal

Wait for the root's actual terminal-results signal and its finalizer report refresh. While the publication phase is active, use a private PDF name and private build directory, then create the final result-only PPTX:

```powershell
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' tools/r8_build_report.py --phase-costs reports/costs_summary.json --output reports/build/preseal/PROJECT_REPORT_EN_PRESEAL.pdf --build-dir reports/build/preseal
Copy-Item -LiteralPath reports/build/preseal/report_data.json -Destination reports/source/slides_report_data.json
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe' tools/r8_build_slides.mjs reports/source/slides_report_data.json reports/output/PROJECT_PRESENTATION_EN.pptx reports/build/slides
```

Inspect the actual preseal PDF pages and every rendered slide. Slide previews now come from reimporting the exported final PPTX, not the in-memory source. The slides contain immutable trial and confirmation measurements, and no changing final owner-charge subtotal. Retain that inspected PPTX unchanged during the tail.

## Final costs and PDF

After the root commits the actual final tail and refreshes its cost reports, create the still-unused final PDF path:

```powershell
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' tools/r8_build_report.py --phase-costs reports/costs_summary.json --build-dir reports/build/final
Copy-Item -LiteralPath reports/build/final/report_data.json -Destination reports/source/final_report_data.json
```

Review the final PDF preview before packaging. Do not rerun the deck builder against its existing output: both generators deliberately reject output collisions. A PDF exceeding six pages stays as a private candidate and does not occupy the final output path. The packaging workflow excludes `reports/build/` while preserving both source snapshots and final outputs.

The PDF pipeline contains one Matplotlib render, one ReportLab build and one Poppler conversion of at most six pages. The deck pipeline contains several serial validators/import checks with individual timeouts up to 90 seconds, plus eight slide renders. Code inspection therefore cannot guarantee a complete deck rebuild inside a 300-second tail. The preseal run prints measured step timings; use those measurements for the final tail. No rendering-time estimate here is a measured benchmark.

The PDF uses bundled ReportLab/PyPDF and Poppler. The installed system Python 3.12 supplies Matplotlib through a separate local plotting call; no package installation is needed. This does not alter the measurement data. The slides use the bundled `@oai/artifact-tool`, create native editable chart/table data, and run the skill's local finalizer.

The main chart uses actual owner `cumulative_search_elapsed_s`, including orchestration. Its dashed tail carries the last measured incumbent to the common work-budget endpoint, explicitly without claiming a new observation. Per-trial `complete_wall_s`, nested native wall/CPU and confirmation are separate. Runtime GP training excludes failed/censored observations; their actual costs remain in the results.

The result table also shows `first_best_search_elapsed_s`: the first completed eligible search observation at that method's minimum area in the current snapshot. It uses exact recorded area values before display rounding, includes fresh controls, and excludes confirmation, fixed HME and carry-forward. Repeated equal minima keep the earliest time. No eligible result yields null; no improvement beyond fresh MMM retains the control's real completion time and an explicit false improvement flag. The target can change while a method is incomplete, and different methods can have different final minima. This is a descriptive timing metric, not a causal or statistical speedup claim.

**Actual preseal rendering completed.** The complete campaign supplied the real data. The latest private preview is `reports/build/preseal_r5/PROJECT_REPORT_EN_PRESEAL_R5.pdf` (3 pages); every page was visually reviewed at its full rendered size. The final result-only deck is `reports/output/PROJECT_PRESENTATION_EN.pptx` (8 slides); every slide was reviewed after importing the exported PPTX. Its exact input snapshot is `reports/source/slides_report_data.json`, and private previews are under `reports/build/slides_final/`.

The final preseal PDF took 2.735 s (1.688 s preparation/chart, 0.375 s PDF build, 0.672 s preview conversion). The final deck took 5.145 s (3.864 s build/finalization and 1.281 s reimport/render). Earlier private revisions remain preserved. Pagination was repaired, experiment/model boundaries and relative 0.1% confirmation tolerance were made explicit, and the deck now visibly labels area units and separates trial totals from search overhead. No clipping, overlap or missing glyphs remained in the reviewed outputs.

Native chart workbook timestamps are rounded to one microsecond to fit Excel's numeric precision; the source snapshot keeps the exact actual timestamps, and the displayed result table rounds seconds to milliseconds. The local Windows finalizer required authorized filesystem elevation for its temporary hard-link publication operation. This changed no campaign data or scientific configuration.

The preview PDF still contains an active-publication cost snapshot. The root publication procedure must refresh the final cost PDF and preserve `reports/source/final_report_data.json` after the actual publication commit. Consult `reports/publication_commit.json`, the owner return and final output paths for final publication status; this build note does not assert that sealing has occurred.

