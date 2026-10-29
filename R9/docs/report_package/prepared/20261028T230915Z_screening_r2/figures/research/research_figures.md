![Figure 2](figure_2_coverage.png)

**Figure 2. Measured RTL/recipe coverage.** Shaded cells report the median area of accepted feasible runs (when any), then F/I/X/P counts including every current-epoch non-diagnostic attempt. A dash is unmeasured, not zero. Pending/nonqualified/infeasible status takes visual precedence over feasible observations in a mixed cell. The 19 × 3 catalog is nominal coverage, not 57 completed circuits.

**Descriptive RTL × recipe attribution.** Each cell is median library_area [min, max]; F/I/X/P counts all feasible/infeasible/nonqualified-terminal/pending attempts. Use every non-diagnostic current-epoch attempt at the exact RTL/recipe identity, across B/E/C; a missing cell, mixed identity, or any nonfeasible attempt makes its numerical summary N/A. These adaptive, unequal repeats are not a confidence interval or a causal factorial experiment.

| RTL | Reference: MME | Selected: MME |
|---|---|---|
| Original | 1304.25390 [1304.25390, 1304.25390]; 3/0/0/0 | 1304.25390 [1304.25390, 1304.25390]; 3/0/0/0 |
| combo_t1_w0_b1_d1 | 1303.56864 [1303.56864, 1303.56864]; 1/0/0/0 | 1303.56864 [1303.56864, 1303.56864]; 1/0/0/0 |

Interaction I: N/A. It requires distinct reference and selected recipes, all four cells valid, and matching source/recipe identities across the corresponding rows/columns.
