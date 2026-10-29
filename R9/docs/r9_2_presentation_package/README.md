# R9.2 course presentation

This separate local PPTX package reads an explicit saved R9.2 snapshot and its
exact frozen contract through the strict report consumer. Historical R9.1
decks remain unchanged. Content derivation and rendering launch no EDA and
make no completion decision.

From `R9`, after the actual experiment and conditional physical disposition:

```powershell
& $Node docs/r9_2_presentation_package/source/build_deck.mjs --snapshot EXPLICIT_SNAPSHOT --contract EXPLICIT_CONTRACT --revision NEW_NAME --final
```

Run the presentation skill's artifact-operation marker immediately before
the first actual PPTX authoring command. Use the bundled Node/Python runtime.
The source script is `source/build_deck.mjs`; run it by that full package path
from R9, or change into this package and use `source/build_deck.mjs`.

The source records, native tables and XY elapsed-area chart remain editable.
All attempts appear in paginated tables, including diagnostics, failures and
unknown costs. Full source rows remain in speaker notes. The negative Q fixture
must produce NON-EQ and receives diagnostic credit only. A final deck requires
a published, closed main result, final owner and attempt costs, a valid owner
ledger and zero pending attempts. A bound physical projection must also be
terminal and settled. A final deck can report a partial or blocked scientific
outcome. The final tag never implies a confirmed gain, physical success,
instructor approval or course submission.

Use a fresh revision for every build. New version directories preserve exact
copies of `build_deck.mjs` and `derive_content.py`, with their byte identities in
`authoring_sources.json` and `build.json`. The build checks those identities
against derived content and refuses source changes during construction.
Finalizer receipts and individual-slide PNG renders stay under `.build/`;
inspect every slide before delivery.

An actual 17-slide `interim_baseline_r4` PPTX was generated from the explicit
2026-10-29 17:30:19 UTC snapshot. It is a baseline draft with a live owner and a
pending candidate, and does **not** qualify as the final delivery. Its retained
visual review found an overlapping coverage table and small chart axis text.
The next source revision splits coverage over two pages and sets explicit
chart fonts and ticks. It still needs a new build and full visual review.

The earlier r1 export lacked an output directory, r2 exposed Excel's literal
number precision limit, and r3 hit a sandbox atomic-replacement ACL restriction.
The r4 export succeeded with the approved filesystem permission. These are
document preparation attempts, not native experiment failures. Their existing
outputs remain intact. The r4 chart uses elapsed seconds rounded to 0.001 s and
area rounded to five decimals for editable Excel literals; raw values remain
in the notes and saved CSV sources. Older r1-r4 versions predate authoring-source
copy capture and are not retroactively given those bindings.
