# R6 candidate: explicit layer identity with conditional unused-layer exclusion

This directory contains an unexecuted, falsifiable candidate. It does not qualify a model, run EDA, reopen implementation phase A, or certify numerical/hardware accuracy.

`asap7_identity_none.ccl` maps M1–M9 and V1–V8 by name. V0→V0 is tentative because it is present in both source stacks and unused in the selected macros. LISD has no invented LEF-side row. Pad/V9→none uses the documented Quantus syntax conditionally: the exact course scaled L/R/SL LEFs each contain 212 macros and only M1/M2/V1 layer references, with zero Pad/V9/V0 references, zero VIA statements and no unparsed LAYER statements. The first load has no DEF. That evidence does not authorize discarding Pad or V9 if a later design actually uses them. Current course Pad WIDTH is 0.16, not the historical report's 8.

The CCL direction is design/LEF name then technology name. Installed Innovus 21.16 documents this grammar for the exact attribute; Genus 21.16 PHYS-602–605 proves its map parser exists and requires LEF→map→QRC. Quantus 21.22 documents `none`. Genus acceptance of this candidate, especially `none` and V0, remains to be tested. Hammer's independent ASAP7 map supports the M1–M9/V1–V8 identity hypothesis but is a different Voltus format and inspected v27 context.

## Files and admission boundary

- `loader.tcl`: shared loading script compatible with `flow/synthesize.tcl`'s existing source hook. Caller supplies the exact ordered `libs`, `lefs`, `qrc` variables and `SHA_MODEL_LAYER_MAP`. It refuses an existing QRC load, enforces LEF→map→QRC, reads back the selected inputs/map, and refuses non-PLE or compensating scale settings. It never rewrites PDK data.
- `probe_load_raw.tcl`: first-load/raw repeat entry. Requires `SHA_MODEL_CANDIDATE_BINDING` naming a separately rendered actual binding. It uses an already selected fresh worker CWD, 8 CPUs, and exact build 21.16-s062_1. It saves `candidate_readbacks.tsv`, full native stdout/log layer attributes, `current_ple.rpt`, and a raw-only completion marker. No numerical RC expectation or v4 layer export is fabricated.
- `render_binding.py`: local renderer of explicit selected-input declarations. It has no SSH, discovery, native execution, or path fallback. It rejects missing/duplicate/reordered roles, unbound dependencies, unexpected settings/build, malformed references, and invalid repeat admission. Its declarations are not proof that remote bytes match: the admitted worker/controller must check them.
- `context.json`: purpose fixed before any first load, source references, complete raw source pitch vectors, expected unchanged scaling, and explicit non-claims.
- `check_candidate.py`: local software checks using Python's Tcl interpreter and mocked Genus commands. Passing these checks establishes Tcl/control behavior only.
- `candidate_native_wrapper.py`: verifies actual input/setup/dependency bytes before and after exactly one already admitted native command, using the deployed identity modules. It records the real child identity separately from the outer wrapper. The outer owner remains responsible for descendant cleanup. `check_native_wrapper.py` exercises this with harmless software subprocesses.

The actual source projection and first runtime declaration are now prepared under `input_binding/`, with all deployment destinations explicitly prospective until the admitted B1 step completes. Installed Genus21.16 supports `.lib.gz` through the library attribute, so the selected runtime inputs use the original read-only course compressed libraries and their compressed byte identities. Decoded Liberty identities and units remain provenance facts. The exact technology identity was recomputed by the existing helper against actual remote files; the setup identity was derived from actual local map/loader bytes. The wrapper rechecks actual deployed bytes before and after native execution. Raw declared IDs do not replace those checks. See `input_binding/README.md`; do not use the original prospective decoded paths as the selected direct-load projection.

The selected JSON schema is `asap7_candidate_selected_inputs_v1`. It requires `stage`, `tool_build`, `settings`, `technology_input_sha256`, `model_setup_sha256`, ten `inputs`, and references `loading_script`, `layer_map`, `native_script`, `context`. Each reference is exactly `{path, sha256, bytes}` with an explicit absolute remote path. Each input adds `technology_role`; order is AO, INVBUF, OA, SEQ, SIMPLE Liberty; technology LEF; L/R/SL cell LEFs; QRC. `render_binding.py` contains the exact names. No path is inferred from a course root, vendor layout, or filename.

Invoke the renderer with the selected manifest filename and a new output filename. Output creation is exclusive. Root controls the actual deployment and job admission. The generated Tcl declaration is another input to bind, not a runnable submission command.

## First load and repeat purpose

The first load exists to falsify parser, association, geometry and units. Its `RAW_OBSERVATION_COMPLETE_NOT_QUALIFICATION` marker means only that the requested raw capture completed. First evidence must be independently checked against the source facts and the table below. Any invalid or unresolved required first check stops the sequence; do not rerun merely to obtain a second copy of the same invalid model.

The second load's purpose is fixed now as **repeat stability only**, using a distinct fresh process and unchanged input/setup identities. It is never automatic. A repeat manifest must include `first_validation` containing `status: valid_for_repeat`, `purpose: repeat_stability_only`, first operation ID, the same two derived identities, and a bound validation `reference`. The worker/controller must independently verify that decision's actual raw evidence before rendering/admission. The renderer checks its shape and identity consistency; the native script only checks the supplied decision file exists. Neither constitutes independent validation of the first run.

## Falsification table

| Question | Required source comparison | Fail/stop condition |
|---|---|---|
| Does current Genus accept the CCL? | Exact loaded map and PHYS-602/603/604/605 diagnostics | Syntax/unknown layer/order error, ignored map or fallback; stop before repeat |
| Is the layer association correct? | Raw `.name` and `.cap_table_name`; M1→M1 through M9→M9 | LISD positional offset, missing/duplicate/moved metal, or unexplained extra participating layer |
| Is `none` doing what is intended? | Raw complete layer inventory, mapping, used/utilization, PLE inclusion/drop state, exact non-use source | Pad/V9 substituted onto M9, truncation of M9, unknown `none` handling or discarded relevant geometry |
| Is source geometry preserved? | `.width`, `.direction`, `.pitch`, `.pitch_x`, `.pitch_y` against exact selected source LEF | Wrong width, axis loss, unexplained scaling; M2 must preserve x=.180/y=.144, top layers x=y=.32 |
| Are extra layers visible? | Full `get_db layers`, full `.*`, all per-object rows and complete PLE report | Silently dropping Pad/LISD or synthesizing a nine-row view to hide incompatibility |
| Are units and scaling explicit? | PLE raw headers ohm/micron and pF/micron, root shrink/scales and coordinate basis | Sheet-R reinterpretation, unexplained physical-coordinate conversion, scale compensation, ambiguous or absent headers |
| Does readback truly complete? | Every mandatory getter code=0, nonempty PLE, terminal process success, actual script/input identity | Getter failure, partial report, unknown process end or substituted input |
| May a repeat run start? | Independently checked first evidence for the identical candidate, bound first decision | Raw-complete marker alone, invalid/unresolved first run, changed setup or bytes |
| What does repeat agreement prove? | Compare actual canonical RC and geometry across distinct native processes | Instability fails; agreement establishes repeatability only, not independent numerical calibration |

TSV raw rows have columns `name`, `code`, `value`; all native values are preserved with escapes `\\`, `\t`, `\n`, `\r`. Per-layer row names are `layer/<native-object>/<attribute>`; `END_RAW_TABLE` terminates successful capture. Root-level readbacks and complete object inventory are retained. Unknown values and extra layers must be interpreted from actual evidence, not filled from `context.json`.

Scalar `pitch_um` alone cannot validate the source's two-axis pitch. The raw axis witness is mandatory for source-expectations qualification. Unknown numerical expected R/C are intentionally absent. Source-supported geometry/units/semantics and repeatability can support a limited revised model acceptance mode; they do not establish an independent numerical RC calibration or measured hardware accuracy.
