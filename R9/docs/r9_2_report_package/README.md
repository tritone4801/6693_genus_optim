# R9.2 saved-snapshot report scaffolding

This package is separate from the historical `../report_package/`. It prepares
an editable Markdown narrative, all-attempt/cost tables, a nine-variant by
three-recipe coverage matrix and actual-observation figures. It does not render
PDFs, run native tools, create an owner, select a latest result, or publish a
scientific completion decision.

The current expanded local implementation report has 9,358 cycles, 23 KAT,
528 directed wrapper checks per candidate and 6,678 arithmetic samples per CSA
candidate. Those numbers describe finite local simulation only. The builder
reads actual counts from the local report bound by the selected frozen contract
instead of using those numbers as fallback native evidence.

From the R9 directory, after an actual immutable R9.2 analysis snapshot exists:

```sh
python3 docs/r9_2_report_package/build_report.py \
  --snapshot results/r9_2_epoch1/analysis/EXPLICIT_SNAPSHOT \
  --contract control/frozen/r9_2_epoch1/contract.json \
  --output-dir docs/r9_2_report_package/prepared/NEW_UNUSED_VERSION --no-plots
```

Omit `--no-plots` in a compatible Matplotlib environment to generate PNG and SVG
coverage, area/setup and elapsed-area figures from actual accepted PPA points.
No empty or simulated PPA plots are created. The output directory must be new
and stay inside this package. Existing snapshots, reports and native records
are never overwritten. Relocated source lookups use only the original R9 root
declared by the exact snapshot-bound contract; original references are retained.

Outputs are `report.md`, `report_model.json` and `report_build.json`, with input
identities and optional figures. The model keeps every trial and every cost
row, including failures, unknown, pending and partial results. A published
winner is displayed only after the bound completion source, closed owner,
complete comparable min-B/max-W cohort and fresh 3+1 confirmation agree with
the snapshot. This is a reporting consistency guard, not another admission or
completion engine. A discovery minimum never becomes a confirmed gain.

`narrative_source.md` is the editable template. The report's `physical_status`
comes only from its bound physical projection. `qualified_revised`, unresolved
independent RC calibration, historical physical failure, incomplete scope and
the absence of instructor approval remain explicit. No final PDF is produced
or claimed by this scaffolding; final rendering/review belongs to a later
deliberate artifact-authoring operation after the actual campaign closes.

Focused synthetic-fixture tests are contained here, outside the root software
suite currently in progress:

```sh
python3 -m unittest discover -s docs/r9_2_report_package/tests -p 'test_*.py' -v
```

Fixtures test reporting boundaries only; they supply no native result or
scientific qualification. Keep test temporary outputs and caches excluded.

## Saved preparation checks

`prepared/20261029T164751Z_qualification_draft_r1/` is a real draft from the
explicit `results/r9_2_epoch1/analysis/20261029T164751.873100Z` snapshot and its
matching frozen contract. That snapshot contains two accepted Q fixtures and
one pending original/MMM baseline: three attempts, zero qualified PPA, no
published completion and no physical observation. The draft creates no figure
directory and makes no final outcome or gain claim. Later native progress does
not change that saved draft's scope.

Sixteen focused report tests passed with zero failures/errors/skips; see
`validation/focused_tests_20261029_r2.{log,json}`. The earlier fourteen-test
iteration is retained. A separate Matplotlib smoke test
rendered three PNG/SVG figure pairs from a clearly synthetic fixture, removed
the temporary images and retained only the test receipt
`validation/figure_smoke_20261029.json`. These checks are separate from the
frozen 262-test software readiness record and supply no new native evidence.

## Isolated English course renderer

`course_report.py` and `course_narrative_source.md` prepare a shorter English
course narrative for the original Letter, two-column, 10pt, maximum-six-page
format. Body, tables and captions use 10pt; the renderer checks the actual PDF
page count and required qualification language after a later deliberate render.
The layout is adapted from the historical renderer without importing its R9.1
hardcoded trial IDs or sixteen-cell factorial. Actual PDF pagination and visual
legibility still require root's later rendering and page-image inspection.

Preparation creates no PDF or artifact marker:

```sh
python3 docs/r9_2_report_package/course_report.py prepare \
  --snapshot results/r9_2_epoch1/analysis/EXPLICIT_SNAPSHOT \
  --contract control/frozen/r9_2_epoch1/contract.json \
  --output-dir docs/r9_2_report_package/prepared/NEW_UNUSED_COURSE_VERSION
```

Optional `--plots` adds at most two actual-observation plots to the course
narrative; the complete coverage matrix remains a table. The output includes
editable `course.md`, the full model, byte-identical copies of all four source
CSVs, the evidence index, frozen contract and a preparation receipt. The short
PDF aggregates unsuccessful attempts by classification; its companion CSV/model
retain every individual row, area range, failure, timing, unknown/partial cost
and source identity. Mapped-cell summaries read current accepted CSV diagnostics
and report named-cell counts/path endpoints only; they cannot establish CSA
connectivity or causal improvement.

The later root authoring operation must run the PDF skill's artifact marker
once immediately before the first PDF-authoring command. After that operation
has been deliberately started, the guarded render command is:

```sh
python3 docs/r9_2_report_package/course_report.py render \
  --prepared docs/r9_2_report_package/prepared/EXPLICIT_COURSE_VERSION \
  --output docs/r9_2_report_package/prepared/EXPLICIT_COURSE_VERSION/course_report.pdf
```

Default rendering requires a closed published main decision with all costs
final, a reconciled owner ledger, no current pending attempt, and terminal or
absent physical scope. A published no-gain or blocked/partial outcome remains
eligible when its actual work and costs are closed. `--draft` explicitly permits
an incomplete saved snapshot, retains its incomplete-scope language and places
DRAFT in the page header. Neither route publishes completion. The renderer
rechecks input/companion bytes and replays the report model before authoring.
Editing `course.md` is supported; the render receipt binds its actual current
bytes and declares `visual_reviewed: false` and `published: false`. Changes to
the template, renderer or snapshot reader require a fresh preparation. No
existing preparation or PDF is overwritten.

The lower-level API remains `render(source, output, model, font_dir)` for root
integration with the historical call shape; prefer the guarded CLI above.
Use the bundled Python with ReportLab/PyPDF for the later render if system
Python lacks those packages. This source-only development has not generated
or visually validated a PDF. Fourteen focused course tests pass without
invoking `render` or creating a PDF; these are reporting tests, separate from
the frozen main software readiness record.

`prepared/20261029T164751Z_course_renderer_smoke_r2/` is a preparation-only
smoke example using the same explicit initial three-attempt snapshot. It has
zero qualified PPA observations and an incomplete main owner; no PDF/figure was
created. The earlier r1 preparation is retained as an earlier source revision.
The final course report must prepare again from root's actual final snapshot.
All 41 package tests (16 saved-report, 11 namespace and 14 course) pass in
`validation/course_source_tests_20261029_r2.{log,json}` with no PDF creation.

## Root baseline draft rendering

Root subsequently created the explicit `20261029T173019.321337Z` baseline
snapshot package `prepared/20261029T173019Z_course_baseline_draft_r1/` and its
two-page `course_report_draft_r1.pdf` after the PDF artifact marker. Both pages
were rendered with Poppler and inspected. This is an internal DRAFT with five
qualified baseline trials, one pending search trial and no published main
decision or physical observation. The source reader records zero warnings.

Visual feedback shortened the narrow coverage header to ID, clarified unknown
cost subtotals, and separated the positive EQ and deliberate negative NON-EQ
fixture counts. The four focused feedback checks pass in
`validation/course_visual_feedback_tests_20261029.json`. The saved r1 PDF is
unchanged; final output requires a new preparation from the actual terminal
snapshot and a fresh render/visual review. The mixed draft-artifact review is
`validation/artifact_draft_visual_review_20261029_r1.json`.
