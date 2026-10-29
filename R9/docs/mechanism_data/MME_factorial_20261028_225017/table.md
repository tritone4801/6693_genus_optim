# Measured MME binary RTL table

T/W: T1/W addition reassociation; B: Boolean factoring; D: decoded reading. 0=native, 1=transformed.
Each cell is median library_area; F/I/X/P counts feasible/infeasible/nonqualified/pending. Numerical summaries are N/A if any attempt in that cell is nonfeasible.

| T W / B D | 0 0 | 0 1 | 1 0 | 1 1 |
|---|---:|---:|---:|---:|
| 0 0 | 1304.25390; 3/0/0/0 | 1303.67070; 1/0/0/0 | 1305.02664; 1/0/0/0 | 1304.03520; 1/0/0/0 |
| 0 1 | 1304.66214; 1/0/0/0 | 1304.98290; 1/0/0/0 | 1303.83108; 1/0/0/0 | 1305.09954; 1/0/0/0 |
| 1 0 | 1304.44344; 1/0/0/0 | 1305.56610; 1/0/0/0 | 1316.92392; 1/0/0/0 | 1303.56864; 1/0/0/0 |
| 1 1 | 1305.28908; 1/0/0/0 | 1303.83108; 1/0/0/0 | 1304.99748; 1/0/0/0 | 1304.91000; 1/0/0/0 |

Descriptive unequal adaptive repeats in one fixed recipe/model; no statistical significance or global-optimality claim.
This table does not select or confirm a winner. The structural variants and other recipes remain in the full trial CSV.
