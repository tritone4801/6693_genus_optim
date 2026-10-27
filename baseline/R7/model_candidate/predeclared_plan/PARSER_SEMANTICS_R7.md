# R7 raw model interpretation

The first native R7 load completed successfully. `load001_validation_01.json`
preserves two consumer interpretation failures; neither was a failed native
execution. `load001_validation_02.json` replays the same bytes and reports
`valid_for_repeat`. Frozen plan and source expectations were not changed.

The corrected consumer keeps these quantities separate:

* Native `SITE asap7sc7p5t` is 0.216 × 1.08 µm, class CORE, symmetry Y. The
  selected LEF declarations and complete native site getters agree.
* Native `report_ple` reports `Site size : 1.224 um (from lef [tech+cell])`.
  Installed documentation describes this report field but does not establish
  its derivation. It is retained and compared across probes as an unexplained
  native PLE diagnostic quantity; it is not equated to SITE height, used as a
  conversion factor, or claimed to be calibrated.
* Pad has no explicit OFFSET in the selected LEF. The installed LEF reference
  permits software to select offsets when omitted. Its 0.16 value in the
  native PHYS-12 message is therefore a software observation. A pitch/2
  default is not asserted.
* Pad's selected SPACINGTABLE has first spacing entries 8 and 8. The installed
  reference defines the first spacing entry as the minimum for its width.
  PHYS-12/13's minimum spacing 8 is source-supported. The first compact source
  extractor only captured simple SPACING statements, so the supplement adds
  coverage of the existing source table rather than changing source data.

`sources/r7_pad_semantics.json` binds the exact selected technology bytes,
the small Pad source block, and installed documentation evidence. Every PHYS
warning must satisfy its specific source condition. Unknown warnings, errors,
clipped diagnostics, missing selected-library LEF cells, shifted layer maps,
extra participating conductors and absent mandatory raw fields still fail.

M1 has `used=true`, utilization 0 and positive native RC. Pad has `used=false`,
utilization 1 and no cap-table assignment or numeric RC row. Utilization does
not substitute for the native used/association state. Complete ten-layer
geometry is retained; numeric RC contains only actual native report rows.

One successful load is only repeat eligibility. The separate qualification
consumer requires the actual admitted load sequence and mapped tiny execution,
fresh process identities, unchanged input verification before/after each run,
and agreement of native RC, full geometry, SITE and retained PLE scalars.
This is a revised source-consistency model, not independent RC calibration or
an equivalence claim. Legacy numeric v3/v4 behavior remains unchanged.

The actual tiny synthesis emitted CPI-506 while Genus attempted to commit
power intent. The installed CPI message reference confirms the missing-intent
condition; the installed `commit_power_intent` command reference describes
inserting low-power cells according to a previously loaded power-intent file.
This fixture has no power-intent inputs or commands, and its completed mapped
netlist contains 27 selected-library cells, matching the area report count.
The disposition therefore applies only to this bound, successfully mapped,
no-power-intent tiny context. It does not allow CPI-506 in load probes or other
unexplained power-intent messages. `tiny001_validation_01.json` preserves the
initial unresolved finding; `_02` includes the source-backed explanation.

Both loads and tiny passed fresh replay. The published receipt is
`../qualification_r7.json`, schema `sha256_raw_model_qualification_v1`, with
`qualified_revised`, three successful native probes and no failed native
attempts. Each fixed slot must call the fresh replay API, not trust this text
or the saved qualified label. The receipt binds the final evaluator code and
all raw evidence; those implementation files remain unchanged after publication.
