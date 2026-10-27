# Installed mapping documentation: research disposition

Observed 2026-10-26 through the established cadpc12 read-only SSH transport. This folder is separate from closed implementation phase A. No EDA executable was launched, no remote file was written, and no PDK was copied. Local JSON files retain the source paths, queries, search bounds, and excerpts. This is documentation research, not native model qualification.

## Conclusion

There is enough primary installed documentation to construct a **testable CCL map hypothesis** for the matched ASAP7 files. Genus 21.16 documents its map parser and the required load order; Innovus 21.16 documents CCL syntax for the identically named attribute; Quantus 21.22 defines the mapping direction and `none`. The sources do **not** establish that the Genus PLE parser accepts every Quantus CCL option or that its treatment of `none` is identical. A future admitted native probe must establish this. No candidate is qualified by this research.

## Genus 21.16: parser and load order

Source: `/tools/cadence/GENUS/21.16/doc/genus_messages/PHYS_Error_Messages.html`, entries PHYS-602 through PHYS-605. Captured in `genus_backend_matches.json`.

| Message | Exact installed text | Exact What's Next text |
|---|---|---|
| PHYS-602 | Incorrect file or syntax while mapping lef layer and tech layer. | Syntax error in layer mapping file. |
| PHYS-603 | Incorrect QRC tech layer found in layer mapping file. | Unknown QRC layer found. |
| PHYS-604 | No LEF files specified. | Read LEF files before setting the 'extract_rc_lef_tech_file_map' attribute. |
| PHYS-605 | QRC tech files are already read. | Read QRC tech files after setting the 'extract_rc_lef_tech_file_map' attribute. |

The supported sequence is **read LEF → set map attribute → read QRC**. This is stronger than a generic shared-attribute inference, but does not itself expose the file grammar. PHYS-6189 in the same source reports errors generating resistance and capacitance tables; absence of a map syntax error would therefore not alone prove successful RC generation.

Genus PHYS-120 (`genus_messages/PHYS_Warning_Messages.html`) also requires technology layers to be defined in process order from bottom to top. An explicit map does not authorize reordering or changing the frozen LEF.

## Innovus 21.16: exact attribute grammar

Source: `/tools/cadence/INNOVUS/21.16/doc/TCRcom/extract_rc_Category_Attributes.html#extract_rcCategoryAttributes-extract_rc_lef_tech_file_map`, Product Version 21.16. Captured in `backend_matches.json`.

The `extract_rc_lef_tech_file_map` attribute is an optional map for IQuantus and Standalone Quantus. IQuantus normally maps automatically; the manual suggests copying and editing an existing `extLogDir/IQRC_*/<design>.layermap.log` if automatic mapping fails. Standalone Quantus requires a map, and TSV designs require one for both engines. The manual explicitly requires Common Command Language (CCL) format and shows the following pair order:

```text
extraction_setup \
 -technology_layer_map \
 M1 METAL_1 \
 VIA1 VIA_1 \
 M2 METAL_2
```

First column: LEF/DEF design layer. Second column: technology-file layer. The original example also includes a column-label comment and a trailing continuation; the block above transcribes its three pairs as a complete illustrative statement. For cell-level IQuantus, design layer names are case sensitive and ICT names case insensitive. TQuantus always maps automatically and is not affected by this attribute.

This documents Innovus 21.16, not direct Genus 21.16 acceptance.

## Quantus 21.22: mapping and extra layers

Sources:

- `/tools/cadence/QUANTUS/21.22/doc/quantusUser/Command_Files.html#CommandFiles-extraction_setup`, `technology_layer_map` and `technology_auto_layer_map` options.
- `/tools/cadence/QUANTUS/21.22/doc/quantusUser/Running_Quantus.html#RunningQuantus-layermappinggdsandlefdeflayers`, layer mapping section.
- `/tools/cadence/QUANTUS/21.22/doc/quantusUser/Example_Command_Files.html`, DEF/DSPF example.

All are captured in `quantus_matches.json`; the manual identifies Product Version 21.22, October 2022.

The explicit syntax is:

```text
-technology_layer_map <design_layer_name1> <technology_layer_name1>|none
 [<design_layer_name2> <technology_layer_name2>|none ...]
```

The command-reference input restriction is DEF/OA. The first name is from the LEF/DEF or OA design; the second is from the Quantus technology/ICT file. The option description says a design layer referenced or used but absent in the technology must be mapped to `none`. Cell-level extraction does not use layers below metal1; layers marked `gate_forming_layer true` in the ICT are ignored at cell level even if explicitly mapped. This does not prove that an arbitrary named technology layer has that ICT flag.

The running manual distinguishes these cases:

- A ROUTING, CUT, or MASTERSLICE layer defined in LEF, unused in DEF, and absent in technology produces a warning and extraction continues.
- A layer referenced or used directly in DEF but absent in technology produces a fatal error unless addressed by the documented setup.
- A MASTERSLICE layer used as bump logical termination/passivation in LEF macro OBS/PORT, but not DEF, should map to reserved `none`.
- A POLY MASTERSLICE layer used by a via that is used in DEF must map to the correct ICT poly layer.

The generic command reference's `none` provision and the more specific MASTERSLICE example are not interchangeable with a claim that any absent routing layer is safe to discard. A geometrically participating layer cannot be treated as irrelevant merely to silence a warning.

Automatic mapping and explicit `technology_layer_map` are mutually exclusive. Automatic mapping requires a gate-forming ICT layer and does not occur when the technology has a MIMCAP layer. No supported `unused_layers` keyword was found in these queries; none should be invented.

## Candidate evaluation disposition for ASAP7

The local candidate should be labeled **research-only, unexecuted, unqualified**. Root owns construction of its actual map/script. Its supported hypothesis is identity mapping for M1–M9 and V1–V8, using the CCL design-to-technology direction above, provided the exact matched technology exposes these names. Public ASAP7 Voltus evidence supports that stack/participation hypothesis but uses a different parser; see sibling `Public_mapping/FINDINGS.md`.

**LISD:** as a technology-only local interconnect below M1, with no corresponding design LEF layer in the matched set, it needs no invented design-side mapping row. Do not shift M1 onto LISD, or infer that LISD is a routing-layer substitute. Quantus's documented cell-level exclusion below metal1 supports the rationale, but the Genus report must still demonstrate the actual resulting association.

**Pad and V9:** `Pad none` (and any `V9 none`) can be a conditional hypothesis only after confirming that these layers do not participate in the admitted macro pin/OBS/via/DEF geometry or intended routing. Pad is a ROUTING layer in the matched public LEF; the MASTERSLICE-specific bump example is therefore not a direct Pad rule. Inspect actual usage rather than relying on layer declarations alone. Never map Pad to M9 solely to satisfy a layer count. Omitting Pad does not independently prove Genus will ignore it.

A native probe, when separately admitted, must try to falsify all of the following:

1. Genus accepts the CCL statement through the exact attribute after LEF and before QRC, without PHYS-602/603/604/605 errors. No silent default or fallback map is accepted as proof.
2. `none` is recognized by this Genus path and actually excludes only the independently established irrelevant layers. It must not truncate M9, shift associations, or mask real geometry.
3. Native reported M1–M9 correspond to the intended QRC M1–M9, in the correct order and with the intended LEF widths and full pitch vectors. Public M2 PITCH is two-axis `0.180 0.144`; M8/M9/Pad use `0.32 0.32`. Do not flatten these into an unjustified scalar expectation.
4. Layer-count, width and RC-table diagnostics have a reasoned disposition. Silence alone is not an independent numerical oracle.
5. Reported R/C units and coordinate basis are established, including the distinction between 4x geometry and resistance per unit length. Positive, finite R/C and repeatable load/tiny results do not independently establish correct layer association or scale.

## Independent numerical expectations and Techgen inspection options

Source: `/tools/cadence/QUANTUS/21.22/doc/quantusTechgen/Techgen_Commands.html`, Product Version 21.22, sections Help and Debug and technology-file processing options. Captured in `tech_info_matches.json`, `inspection_options.json`, and `inspection_options_followup.json`.

| Documented option | Stated effect | Current disposition |
|---|---|---|
| `Techgen -tech_version techgen_techfile` | Displays technology-file version | Metadata candidate only; not executed, no promised layer/RC dump |
| `Techgen -h[elp] -v[ersion]` | Command help/tool version/build information | Not executed; not an RC oracle |
| `Techgen -process_out techfile` | Writes ICT, process_file, p2lvsfile into CWD; requires techfile compiled with `-openprocess` | Not a read-only metadata operation; not executed |
| `Techgen -split techfile output_dir` | Writes RCGEN/capgen files into output directory, including cap_coeff.dat, caps2d, p2lvsfile, paxfile_coeff, process_file and rcxfs.dat | Copies model content; outside this read-only research; not executed |
| `-update_process` / `-update_em` | Modifies or creates technology files; may preserve original or create `.new` | Not appropriate for this task; not executed |

An existing auto-generated CCL log can be read without extraction if its exact path is already known and readable. The manual's example path is a discovery lead, not evidence that such a file exists for this project. No such project-generated log was found or claimed here.

Exact predeclared floating-point RC equality may be too restrictive for a future calibrated model policy, but changing that policy is separate implementation work. It must not be replaced by self-comparison: the first native output cannot become its own independent expected table. Units, positivity, externally justified bounds and load/tiny consistency can support partial semantic/load acceptance. They cannot alone qualify numerical accuracy or distinguish a consistent mapping/4x-scale error. Independently sourced RC or an appropriately validated independent extractor comparison is still required for numerical qualification.

## Search bounds and saved evidence

- `discovery.json`: actual course set_paths and installed product/documentation directories.
- `backend_matches.json`: 1,500 of 5,652 available HTML files in the requested Innovus/Quantus subtree union. Sorted traversal stopped in Innovus TCRcom. This was not an exhaustive search of that union.
- `quantus_matches.json`: all 91 available HTML files in Quantus User, Techgen, RcxMigration, and the selected Genus legacy attribute/physical subtrees.
- `genus_backend_matches.json`: 1,500 of 1,965 available Genus documentation HTML files; not exhaustive. The searched pages did not provide an explicit Genus-CCL/shared-parser statement. That is a bounded absence finding, not proof that no such statement exists.
- `tech_info_matches.json`: all 18 HTML files in Quantus Techgen; targeted inspection of the command page followed.
- Search used read-only Python fallback because remote `rg` was unavailable, with a 75-second per-query cap, up to 80 matched files, and up to 20 excerpts per matched file. These limits mean a captured page may contain more matches than displayed in its excerpts. Each JSON records its actual file list.

No web or broad document crawl was needed for these installed sources. No native validation, revised model qualification, B execution, full-ready integration, or sign-off follows from this report.
