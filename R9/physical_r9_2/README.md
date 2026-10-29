# R9.2 isolated physical continuation

This directory contains local preparation for a new physical experiment. It has
not been frozen, admitted, started, or natively qualified. The previous
`physical/` experiment and the running R9.2 main producer are unchanged.

The proposed SDC export interface is the documented omitted-filename command
`write_sdc -view R9_TT`, executed in a fresh empty owned directory. The helper
discovers one substantive regular SDC, preserves the requested destination with
exclusive creation/readback, and retains command/output evidence. All three
export sites use it. Local Tcl mocks establish software behavior only; the first
real baseline attempt must establish whether this Innovus installation supports
the proposed interface. There is no unbudgeted help/probe or retry allowance.

| Boundary | Value |
| --- | --- |
| Protocol | `SHA256_ASAP7_R9_2_PHYSICAL_20261029` |
| Owner | `R9_2_PHYSICAL`, `physical_r9_2/control/owner` |
| Remote leaf | `/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029` |
| Frozen contract | `physical_r9_2/control/frozen_contract.json` |
| Returned raw operations | `physical_r9_2/runs/remote/<operation>` |
| Normalized trials | `physical_r9_2/results/trials` |
| Reporting projection | `results/r9_2_epoch1/physical` |
| Independent limits | 21600 s total, at most 3 attempts, at most 7200 s each, 600 s owner reserve, no automatic retry |
| Resources | One native job, CPU 0–7, eight threads, established shared expensive-job lock |

The LF budget has SHA256
`f6bf1a0ab4ed6bd8d71a47c3f41848b06b487e42b4e82a095ba55d4612b6134b`.
Only this directory's owned runtime registers that new protocol. Its exact
main-R9.2 registration is
`7f29bbcf1888e6434b295adfb4b7e16b73706981d52f359194f3224e050f6f26`.
The main runtime is not modified. Run physical control in a separate interpreter;
loading the main SDK first is rejected rather than silently replacing modules.

The tech views, pin-order method, nominal 0.30/site-grid geometry algorithm,
constraints, tools and seeds retain the prior fixed methodology. Geometry is
derived once from the newly selected ORIGINAL R9.2 baseline; winner and repeat
reuse its exact geometry and pins. `layout_basis.json` records a provenance-only
comparison to the old geometry, including any difference. Old coordinates are
never used as the new derivation input. No per-candidate resizing, die-shrink,
RC-calibration, antenna/fill or physical signoff claim is made.

`NAMESPACE_ORIGIN.json` records the initial implementation-only copy. Historical
owners, control state, attempts, results, prepared bundles and installed course
technology were not copied. New validation logs include both failed preparation
checks and later passes. See [EXECUTION.md](EXECUTION.md) for the required terminal
main handoff and subsequent root-controlled execution sequence.
