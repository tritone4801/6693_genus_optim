> Integration update: the worker, raw-report gate, fresh final proof, independent owner/runtime and serial controller now exist under `physical/`. Read `../README.md` for the current execution sequence. No native physical result is implied.

# Private physical adapter preparation

This directory contains an **offline input builder and unqualified standalone Innovus Tcl implementation**. It has not launched Innovus, checked out a license, created an owner, or produced physical results. A prepared bundle always says `execution_admitted: false`; synthetic files can test preparation but cannot become native evidence. Main producer directories and contracts are unchanged.

Local validation: 9 tests passed with the existing Python/Tcl 8.6.15 interpreter. `local_validation.json` retains the scope and preceding development failures; `request.template.json` is an unresolved input template. None is a native qualification receipt. The local `.gitignore` excludes only temporary test files. The confirmed private delivery includes actual implementation; vendored course checkouts remain excluded.

Private course use only. The implementation is informed by the restricted course flow at commit `0f246fb1a391e1b4be8bd802c1d1b4ed377b3bc3`, with acknowledgements to Columbia EECS E6693, Rui (Ray) Xu and the CISL/Kinget Group as retained in that source. Keep this adapter and the vendored references out of public redistribution until course permission is resolved. It does not load or depend on the reference checkout at runtime.

## Local preparation

```
python physical/adapter/build_plan.py --template --output physical_request.json
python physical/adapter/build_plan.py --request physical_request.json --output new_private_bundle
python -m unittest discover -s physical/adapter -p test_prepare.py
```

Fill the request only with the fresh main selected-original baseline's exact mapped netlist, emitted SDC, full candidate/recipe identity, frozen main contract, selection sidecar and receipt. File references contain `path`, `sha256`, and `bytes`; relative paths resolve from the request directory. The builder preserves bytes and rejects mismatches. It retains main evidence for independent replay, **does not decide whether main receipts qualify**, and cannot replace the campaign completion gate.

Specify the exact expected Innovus runtime build, site, nested die/IO/core rectangles, all 77 fixed public port locations/layers, and the fixed generated original-rule power grid, or a separately frozen power-grid DEF. Coordinates use the source 4x LEF coordinate space and 0.004 manufacturing grid. The power DEF may contain only DVDD/DVSS special-net routing, with 4000 DBU/micron, without changing die, rows, pins, components or signal nets. Its real topology, original-rule legality and connectivity still require qualification. The source course power-grid code ignored via enclosure rules; this adapter does not copy that setting. The generated ring/stripes/core-pin routing is implemented in `power_grid.tcl`; its original-rule legality remains a real baseline-pilot obligation.

Winner and repeat requests must bind the prepared baseline physical plan. The builder requires identical geometry, pins, technology, power grid, settings, version and adapter sources. A baseline repeat also preserves the original candidate/recipe identity. The physical owner must additionally establish baseline qualification and main winner confirmation before allowing later attempts.

The builder draws exactly five LVT/TT Liberty paths and identities, original technology LEF, matching cell LEFs and QRC from `config/native_inputs/selected_inputs.json`. R/SL geometry LEFs remain bound as in the original model; no R/SL Liberty is loaded. An independent result checker must reject functional cells outside the allowed LVT Liberty set. There is one TT setup/hold view, unchanged emitted SDC, and no synthesis invocation, alternate corner, relaxed technology file, scan insertion, OA export or automatic rerun.

## Tcl behavior and source support

| Implementation | Actual source |
|---|---|
| Units, explicit MMMC import, 8 threads, place, CTS and route/repair command families | Private course `code/tcl/adam_flow_procs.tcl`, `tech/mmmc.tcl`, `pnr/scripts/1_import.tcl`, `3_place.tcl`, `4_cts.tcl`, `5_route.tcl` |
| `create_floorplan -box_size`, fixed `edit_pin -assign -fixed_pin -snap mgrid`, narrow `read_def -special_nets`, DEF/SDC exports | Installed `/tools/cadence/INNOVUS/21.16/doc/TCRcom/{create_floorplan,edit_pin,read_def,write_def,write_sdc}.html` |
| Actual runtime version, geometry, instance and pin readbacks | Installed `DBcom/{root,design,inst,base_cell,port,clock}.html` |
| Setup/hold/DRV/coverage/ports and clock propagation reports | Installed `TCRcom/{report_timing,report_constraint,check_timing,report_ports,report_clocks,get_propagated_clock,set_propagated_clock}.html` |
| Clock route type binding | Installed `TCRcom/create_route_type.html`, `cts_Category_Attributes.html` |
| Connectivity, geometry, clock-tree and summary reports; functional netlist/database export | Course `4_cts.tcl`, `6_checks.tcl`, `7_export.tcl`, `adam_flow_procs.tcl` |

Read-only source excerpts are in `installed_*_reference.json`. Supported syntax is not current runtime qualification. Any absent native command or attribute causes a hard error; it is not silently skipped. Version equality and input identities are checked before import. Geometry and every pin are read back after floorplan and each implementation stage; movement is rejected. Effective settings are logged at each `set_db`. CTS explicitly propagates clocks, but actual endpoint propagation/coverage must still pass the raw report gate.

Differences from course defaults are explicit: fixed geometry/pins, five LVT/TT libraries, one physical view, original technology rules, no scan reordering or moving IOs, no ignored hold path group, no tolerated setup-TNS degradation during hold repair, no useful skew, no incremental/Tempus optimization loop, no rule exclusions, no automatic antenna repair/fill. Clock M2-M7 routing preferences are **soft** according to installed documentation, so actual layer usage remains a gate requirement. Numeric random seed is unknown; no unsupported setting is invented.

The raw instance table labels its `get_db` area `coordinate_area`; this is not source-Liberty `library_area`. A later parser must join each functional cell name to the bound Liberty area and retain physical-only/clock/repair changes separately. Reports are retained for all stages, including timing coverage and unconstrained paths; a report capped at 10000 paths does not by itself prove complete endpoint coverage. All applicable DRC checks are requested without course exclusions, while antenna and metal-fill closure remain unclaimed.

## Runtime integration and remaining native qualification

The independent owner/controller, process timeout and cleanup, raw-report parser and fresh original-to-final Conformal runner are implemented under `physical/`. The admitted worker supplies `R9_PHYSICAL_RUNTIME_READY`, `R9_PHYSICAL_OWNER_ID`, `R9_PHYSICAL_PLAN_SHA256`, and `R9_PHYSICAL_EXECUTION_DEADLINE`; manually setting them is not admission. The external supervisor can terminate a long native command by its owned process identity.

A fresh selected-original baseline and the closed main-owner handoff must still be bound before starting. The first physical pilot establishes actual Innovus version/import, original-rule power-grid legality, extraction/layer use, endpoint/electrical/geometry coverage and final proof. It consumes one of three attempts even when it fails. Unknown evidence is retained as inconclusive. Tcl's final marker remains only `TOOL_STAGES_FINISHED ... FINAL_LEC_PENDING RESULT_GATE_PENDING`; success requires both worker and independent local raw replay.
