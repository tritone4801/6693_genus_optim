# R7 probe preparation

R7 uses the explicit course-source map and loader already observed in R6, with a corrected reporting prerequisite. R6 remains failed and immutable. Copied `input_binding/`, `postload_diagnosis/` and prior test files are historical context; current first-load bindings are only under `input_binding_r7/`.

The first load and repeat now verify a byte-bound `fixture.v`, call `read_hdl` then `elaborate closure_ple_tiny`, and capture the complete post-elaboration layer/site state and `report_ple`. Pre-elaboration full layer state is also retained. The selected/runtime/native manifest schemas are version 2 and bind the fixture separately from the ten technology roles. It does not alter the technology identity or imply full SHA functionality.

`probe_load_raw.tcl` also supports the separately admitted `tiny_qualification` stage: it captures pre-synthesis PLE, applies the historical tiny constraints, runs medium generic/map/opt, and saves final Verilog/SDC/area/timing and post-synthesis full PLE/readbacks. The script never emits a qualification token; an independent consumer judges the actual outputs.

Current installed Genus documentation defines `site.width`/`site.height` in microns and site class, symmetry and size. Raw collection uses `get_db sites`, full `.*`, and these per-site attributes. `unsuppress_msg PHYS-*` is the documented command to preserve repeated physical diagnostics; it changes message visibility only. Source excerpts are in `input_binding_r7/site_message_sections.json`. No unsupported `get_units` call is used.

`prepare_first_binding.py` reverified the ten actual resident course files through the existing public identity helper in remote memory, without a remote write. Current technology identity is `d237c84192a0bd45d084ba2b4248a3497d259442703db1bbee011ce509646d33`; setup identity is `24c7160431be78267d9988d41422ed372bfc4158b7b9ff131635cc2625b2fb3d`. Wrapper verification before/after still checks all deployed inputs and the fixture. The manifest's operation ID/deadline are intentionally null until the actual active owner fills them.

Nine local Tcl/renderer tests and five wrapper subprocess tests passed. New tests exercise design-before-PLE order, HDL/elaboration failure propagation, missing/tampered fixture rejection, native failure preservation and during-run input mutation. The initial Windows mock used a native Windows path in a remote-POSIX reference and was corrected in the mock only; its failure log remains. These tests did not run EDA.

Follow-up preparation uses `prepare_followup_binding.py` only after the controller validates an actual preceding decision. It creates fresh operation-local selected/runtime/decision files and an incomplete native manifest without changing the first-load deployed files. It requires the same technology/setup identities, exact prior operation and explicit prior evidence. It does not establish semantic validity itself.
