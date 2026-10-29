# Selected mapped-observation comparison

Only new presentation source and pure JSON preparation changed. No PPTX/PDF,
marker, native tool, owner, frozen producer or old r1-r5 output changed.

The arbitrary first-seven mapping groups were replaced by explicit evidence
selection. Every selected trial must be current, accepted, feasible, PPA,
positive-area and proof-pass. Selection uses unrounded source areas:

- Minimum qualified original area is the baseline comparator.
- A strict published confirmed winner uses the largest area among its exact
  comparable winner run cohort, candidate and recipe. The existing strict
  reader remains the source of confirmation authority.
- Without confirmation, the minimum qualified nonoriginal E observation is
  labelled `Screening only`.
- The optional adverse example is the largest area increase in the baseline
  recipe within the chronological first-pilot window. Failed and pending
  trials consume that window before qualification filtering.

The native editable six-column table displays sample/recipe, summed mapped
cell area, signed area difference from the baseline, leaves, DFF-named and
FAx-named counts. Exact run identity joins the complete histogram/area JSON;
leaf and area totals must agree with the selected trial. A missing exact
mapping stays unknown instead of substituting another run. Full selection,
trial and mapping rows remain in speaker notes and `mapped_diagnostics`.
Different recipes are labelled a joint RTL/recipe observation. Name prefixes
do not prove CSA topology, state removal or equivalence.

Pure JSON preparation uses the explicit saved
`results/r9_2_epoch1/analysis/20261029T180707.200925Z` snapshot and the same
frozen R9.2 contract. It is saved as
`source/versions/content_review_20261029_03/deck_content.json` and preserves
exact authoring copies plus `authoring_sources.json`. The 18-slide content
remains `not_published` and is not a final deck.

Its observed comparison is:

| Selected observation | Area | Delta area | Leaves | DFF-named | FAx-named |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original/MME strongest baseline | 1304.25390 | +0.00000 | 8296 | 1806 | 178 |
| T1 CSA/MME screening only | 1302.98544 | -1.26846 | 8273 | 1806 | 180 |
| Fused/MME adverse pilot | 1311.82092 | +7.56702 | 8357 | 1806 | 239 |

All 12 mapping rows remain preserved. The table is 312 high at font size 22,
within the existing native table area. Gain displays retain six percentage
decimal places; decision calculations remain unrounded. The live snapshot
still fails the unchanged final closed/settled gate.

Four focused synthetic source checks passed: a late confirmed candidate is
shown at its worst comparable area; failed pilots do not promote later
extensions into the adverse window; missing exact mappings never substitute
another run; inconsistent histogram totals fail closed. Those fixtures test
selection logic only and are not campaign evidence. No chart or slide was
rendered. A future actual build still requires the parent's visual review.

Authoring source identities:

| File | Bytes | SHA256 |
| --- | ---: | --- |
| build_deck.mjs | 10163 | 38e799bd53f2ad2ba366d61f6a8aa5fa6b884a2fbf4921dd1251de3a3b87d804 |
| derive_content.py | 25701 | ceaafd0232aa73ee13833f74f33210d6937d105bc2073547ca2a191d1204dca6 |
