# Source clarification after the first native attempt

This note supplements the frozen plan and `first_native_evaluation.json`. Those files and the first attempt's raw evidence remain unchanged. No new evaluation, candidate, owner, repeat, tiny, or native execution follows from this clarification.

The installed Genus 21.16 attribute reference distinguishes two layer attributes:

- `used` is read-only and “Indicates whether this layer is used in PLE calculations.”
- `utilization` is a read-write routing setting: it specifies the proportion of a layer's tracks available to the router. It is not the PLE participation Boolean.

Primary source: `/tools/cadence/GENUS/21.16/doc/genus_attref/physical.html`, layer `used` and layer `utilization` entries, captured in [installed_prerequisite_docs.json](../postload_diagnosis/installed_prerequisite_docs.json). This is the layer attribute definition, not the separate design or gcell utilization definitions in the same manual.

Consequently, the actual Pad readback `cap_table_name=no_value`, `used=false`, `utilization=1.0` is not contradictory. It establishes no assigned cap-table conductor and a false PLE-used flag; the routing-track setting is a separate observation. The frozen first-load condition requiring Pad `utilization==0` was stronger than the documented semantics support. The `Pad_utilization` item in the original diagnostic must therefore be read as an unmet historical precondition, not evidence that Pad was participating in PLE or that the candidate mapping was wrong.

The actual M1 readback likewise has `cap_table_name=M1`, `used=true`, `utilization=0.0`. Zero routing-track utilization must not be reinterpreted as a false PLE-used flag. Future schema or evaluator work should preserve the two attributes separately and source the participation rule from `used`; this note does not retroactively change the frozen acceptance code or establish the semantics of an unavailable PLE report.

The first attempt still failed with native exit code 2: `report_ple` returned `TUI-10` because no design had been read and elaborated. The attempt produced no complete per-length R/C report, no successful raw completion marker, and no model qualification. Actual M1–M9 mapping and the ten routing layers' source geometry remain useful established facts. The candidate remains stopped; this clarification does not authorize or justify a repeat under the consumed first-load plan.
