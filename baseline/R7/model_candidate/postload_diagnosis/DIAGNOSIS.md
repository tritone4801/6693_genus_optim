# Failed first load: source-backed diagnosis

This is a read-only postmortem. The frozen first run remains failed; no retry, valid-for-repeat decision, revised qualification, or frozen-file edit was performed. The patch beside this note is a proposal for a separately declared next round and has not been tested with Genus.

## Cause and missed historical evidence

Current `runs/remote/r6_model_load_001/stdout.log:792–798` reports TUI-10, `Failed on find_unique_design`, and the probe's `Raw PLE report absent/empty` failure. Libraries and layer attributes loaded, but there was no elaborated design when `report_ple` ran. The getter validation performed before this run did not check the historical report command's failed return; that omission in probe preparation was avoidable.

The archived **load-only** probe was not a working precedent for PLE reporting. In R5 `repair/continue_20261025_r4/model/P3_001/history/R1/runs/remote/closure_c1_load_current_001/genus.log:693–698`, the same TUI-10 occurs, `CLOSURE_READBACK report_ple code=1`, and the script then exits0. Its `current_ple.rpt` is zero bytes. The old `cp_probe` caught errors and returned their code, but the caller ignored that code; it therefore produced a misleading load-complete marker.

The archived **tiny** probe is the working command-sequence precedent: `closure_c1_tiny_current_001/probe.tcl:34–35` calls `read_hdl .../fixture.v`, then `elaborate closure_ple_tiny`; its log706–708 records elaboration and log738 records `report_ple code=0`. Its report contains `Module: closure_ple_tiny`. The historical script also has a failing `get_units` call at log737, so it must not be copied wholesale or described as entirely validated. Its shifted historical mapping/RC is not an oracle for the new candidate.

## Installed primary documentation

All excerpts are saved in `installed_prerequisite_docs.json`, from a bounded six-page read with no native executable. They are installed under `/tools/cadence/GENUS/21.16/doc/`.

1. `genus_messages/TUI_Error_Messages.html`, **TUI-10**: “No designs are available. A design must first be read in and elaborated.” Its next action explicitly names `read_hdl` followed by `elaborate`. The message manual identifies its product documentation version as21.1; it is installed with21.16, and the actual21.16-s062_1 log emits the identical message.
2. `genus_physical/simple_ple_flow.html`, **Checking Physical Layout Estimation Information**: PLE reporting follows loading LEF, capacitance **and design information**. **Sample Script for Simple PLE Flow** orders `read_hdl`, `elaborate`, `report_ple`, then `read_sdc` and `read_def`. Thus design elaboration is required; mapping/optimization, SDC and DEF are not prerequisites for the basic report shown by this source.
3. The same PLE section explains that report-header **global** indicates PLE mode. It must not be mistaken for a fallback to wireload when the root attribute reads `ple`.
4. `genus_attref/physical.html#layer`, **used**: “Indicates whether this layer is used in PLE calculations.” This is a read-only layer attribute.
5. The same **utilization** entry is read-write, describing the percentage of available routing tracks that the router may use. It is not the boolean `used` attribute and is not measured routed occupancy. Do not reuse the separately documented design/gcell utilization meanings for layer utilization.

## What the raw first load does and does not establish

The actual `candidate_readbacks.tsv` shows M1–M9 each with the same-named `cap_table_name`. Pad has `cap_table_name=no_value`, `used=false`, `utilization=1.0`; M1 has `used=true`, `utilization=0.0`. M2–M9 have `used=true`, `utilization=1.0`. These are distinct dimensions, not contradictions. In particular:

- Pad's utilization1.0 does not override `used=false` or prove Pad participates in PLE.
- M1's utilization0.0 does not convert its `used=true` into an unused-layer declaration. It describes zero routing-track allowance/weight for that setting; record it separately.
- Requiring `used == (utilization > 0)` or requiring unused Pad's utilization to be zero is unsupported by the attribute definitions.

The failed load therefore provides useful evidence that the explicit map was consumed and the earlier positional M1→LISD offset was removed in the layer readbacks. It does not supply the missing native per-length RC report, post-elaboration participation/geometry, repeat stability, or a qualification result. Keep the complete inventory, including Pad; do not synthesize a nine-layer success table from this partial run.

## Exact next-round recommendation

`NEXT_ROUND_PATCH.diff` proposes only the missing design-context step: retain a pre-elaboration full snapshot, bind/read/elaborate a tiny HDL fixture, check the current design, and retain the existing full per-layer readback and PLE capture **after** elaboration. It adds no synthesis optimization or numerical RC override. `proposed_fixture.v` is the unchanged four-line historical tiny fixture, supplied as an unexecuted next-round input candidate.

The new round must independently bind the actual deployed fixture path/bytes and exact top `closure_ple_tiny` in the runtime declaration and request input manifest. Extend the renderer's explicitly permitted first-round schema with that reference, have the wrapper verify it before/after like other inputs, and include this step in the predeclared resource/operation purpose. The two new Tcl dictionary fields in the diff are `tiny_source` and `tiny_top`; no actual future deployment path is invented here. The current renderer deliberately does not support these fields, so this diff is not a drop-in runnable patch on the frozen package.

Keep getter/report failure propagation and fresh-output rules. Add a local control test in the next source round that rejects `report_ple` before a successful design elaboration; the earlier mocks only checked Tcl/load order and did not model this native prerequisite. Separately revise the next-round semantic evaluator to compare `used`, mapping, utilization and report drop/participation state as their own fields. Do not change the closed first evaluation or learn expected RC from its output.

This recommendation changes the first probe's declared work from pure technology load to technology load plus bounded design elaboration for reporting. Freeze that change and its fixture before any next-round native admission. It is not an authorization or reason to bypass this round's one-candidate failure stop.
