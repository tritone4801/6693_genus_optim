# E10 cross-recipe selection check

Pure JSON derivation used the explicit snapshot
`results/r9_2_epoch1/analysis/20261029T190337.516702Z` and exact contract
`control/frozen/r9_2_epoch1/contract.json` (SHA256
`905d1ec92a843fadb375f0f7f3e39ac68f346eb5da8206523a107a2cd0cf9322`).
New content, exact authoring copies and their manifest are retained under
`source/versions/content_review_20261029_04_E10/`. The 19-slide JSON remains
`not_published`; no PPTX/PDF, marker, SSH, EDA or real owner operation ran.
No source code or older version changed.

The existing selection logic correctly displays:

| Sample | Recipe | Area | Delta baseline | Leaves | DFF-named | FAx-named |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Strongest original B02 | MME | 1304.25390 | +0.00000 | 8296 | 1806 | 178 |
| Screening only T1 E10 | MMM | 1302.63552 | -1.61838 | 8268 | 1806 | 184 |
| Adverse pilot fused+onehot E08 | MME | 1311.82092 | +7.56702 | 8357 | 1806 | 239 |

E10's selected mapping is exactly its MMM mapping row from the same saved
model, rather than E02's MME mapping. Their netlist identities differ:
E10 `249fab674e5b18de3441deeec73acbfce60ee26c54ae2d02452cc366770e886c`,
E02 `8b3b82f9bbd3d37393c4214e6f27ff9d8eb0bb3e5e6928cca23f6d1f65634cc5`.
All 18 mapping rows remain in notes/model.

The actual closing reads “Joint RTL/recipe observation. Named counts do not
prove CSA topology or state removal.” The candidate remains explicitly
unconfirmed screening, while the adverse example remains in the strongest
baseline's MME recipe. The saved model records E10 accepted, proof-pass,
normal completion, with scope `original_rtl_to_final_netlist`.

Two initial supplemental assertions assumed a different proof-scope enum and
a populated projected native-exit field; both assumptions were corrected to
the actual saved schema before checks passed. The projected native-exit
field is blank and was not imputed zero. This check consumes saved model
qualification and does not independently rerun or reinterpret native proof.
