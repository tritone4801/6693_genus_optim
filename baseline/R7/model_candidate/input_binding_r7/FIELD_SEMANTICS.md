# R7 native field semantics and limits

These notes supplement interpretation of the first actual load, `r7_model_load_001`. They do not modify the frozen source expectations, selected files, loader, layer map, or any native result. The supporting remote requests only read the selected source and installed documentation; they launched no EDA process and wrote no remote file.

| Field | Source-backed interpretation | Actual first-load observation and limit |
|---|---|---|
| Physical `SITE` dimensions | Genus `site.width` and `site.height` are in microns. The selected cell LEFs define `asap7sc7p5t`, class `CORE`, size `0.216 BY 1.08`, symmetry `Y`. | `candidate_readbacks.tsv` reports width `0.21600`, height `1.08000`, size `{0.216 1.08}`, class `CORE`, symmetry `Y`. These dimensions can be compared directly with the source SITE block. |
| PLE `Site size` | The installed `report_ple` reference describes a design-level PLE report, including a site-size scalar and its data source. The inspected documentation does not establish an equation between that scalar and `site.height`, `site.width`, or their product. | `current_ple.rpt` reports `1.224 um (from lef [tech+cell])`. Preserve it as an **uninterpreted PLE scalar** with its stated unit and source. Do not label it a SITE-height mismatch, substitute `1.08`, claim a derived formula, or imply an independent physical calibration. Repeat/tiny consistency is a separate check. |
| Pad `OFFSET` | The selected technology LEF has no explicit `OFFSET` in `LAYER Pad`. The installed LEF reference permits the software to determine offsets when the field is omitted. Its discussion of commonly used half-pitch cell-pin alignment is not a requirement that the default equal half the pitch. | The native `PHYS-12` diagnostic reports the Pad offset as `0.16` (against M4 `0.012`). Treat `0.16` as the tool's observed choice under an omitted source field. Its equality to `PITCH/2` here does not establish a universal default. |
| Pad minimum spacing | The exact Pad source has `SPACINGTABLE PARALLELRUNLENGTH 0 47.999`, with rows `WIDTH 0 8 8` and `WIDTH 47.999 8 12`. The LEF reference states that the first spacing entry is the minimum for that width, including when the PRL threshold is not met; these values use microns. | The native diagnostics report Pad `MINSPACING: 8`, consistent with that table. The earlier compact extraction omitted `SPACINGTABLE`; absence of a simple `SPACING` statement was not absence of a spacing definition. `PHYS-12/13` warnings remain preserved and need source-specific disposition, not blanket suppression. |

Evidence files in this directory:

- `ple_pad_docs.json`: exact selected Pad block and source identity (`asap7_tech_4x_201209.lef`, SHA-256 `b4827d6695a02d1110a269ccb6818e3f4330925ca01c7fcdf4069d25f479855e`); installed PLE/LEF source locations.
- `offset_definition.json`: installed `/tools/cadence/GENUS/21.16/doc/lefdefref/Layer_Routing.html`, OFFSET definition and software-choice default. The same section is present in `lefdef6man/Layer_Routing.html`.
- `ple_pad_sections.json`: installed `lefdefref/Layer_Routing.html`, SPACINGTABLE definition; `genus_comref/analysis.html`, `report_ple` definition; `genus_physical/simple_ple_flow.html`, example scalar and stated provenance.
- `site_message_sections.json`: installed `genus_attref/physical.html`, site dimension definitions.

Native evidence remains at `runs/remote/r7_model_load_001/candidate_readbacks.tsv`, `current_ple.rpt`, and `genus.log`, relative to the R7 project root. This note does not itself make a repeat/tiny admission or a model-qualification decision.
