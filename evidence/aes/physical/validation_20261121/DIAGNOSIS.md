# Physical integration diagnosis

All design-dependent runs in this sequence used the exact selected 2,157,503-byte MHE mapped netlist. The parent evidence revision is `65a4b910595572334725c06cada47132678eca3e`. Several historical prose records label this trial HHE. Its settings readback and bound winner select generic medium, map high, opt extreme. [Winner lock](WINNER_INPUT_LOCK.json) · [Parent settings](https://github.com/tritone4801/6693_genus_optim/blob/166bf1a5400641f361ca48cc50cddedf0b8c2de2/evidence/aes/synthesis/raw_study_mirror/study/JOINT_GUIDED/jobs/trial_0016/genus/native/settings.tsv)

## Routing index, tracks and PDN

The loaded routing index 10 resolves directly to the LEF layer Pad. The width of 0.160 and spacing of 8.000 yield a minimum pitch of 8.160 LEF coordinate µm. The loaded 4,000 DBU per coordinate µm gives 32,640 DBU. Correcting generated tracks alone left the engine nominal value at 1,280 DBU. The installed legacy setter accepted an integer DBU argument under Innovus 21.18-s099_1. The track table preserves the source M2 nonuniform rules and the other loaded layers. [Earlier platform diagnosis](attempts/PRIOR_DIAGNOSIS.md) · [Track policy](implementation/TRACK_POLICY.json)

New context `pdn_live_map_20261121_01` recorded floorplan and power-grid geometry findings [0, 0]. The source-derived M3/M4 tracks carried all 76 public signal pins. Earlier placement and CTS checks located native PG discontinuities at M1 followpin rail ends. The frozen implementation trims the actual M1 rail ends and then checks PG geometry, connectivity and typed supply-pin assignments again. The historical 628 special-wire findings observed twice are one earlier inventory. The current routed check has its own scope and count. [New PDN result](attempts/pdn_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json) · [Original qualification attempts](https://github.com/tritone4801/6693_genus_optim/tree/166bf1a5400641f361ca48cc50cddedf0b8c2de2/evidence/aes/physical/attempts)

## Constraint import and CTS

The source mapped SDC, translated compatibility SDC and import/place/CTS/route native readbacks preserve the 1 ns clock, input transitions, 0/200 ps I/O delays, setup/hold uncertainty and source reset exceptions. The output load comparison uses the SDC serialization precision of 0.0005 fF. The stage-specific clock changes from ideal to propagated. The native and Python CTS consumers check the typed units, all three requested top/trunk/leaf branches when a map is returned, and selected LVT cells. The standalone CTS qualification verdict was `CTS_QUALIFIED`, and its sink coverage gate was `PASS`. [Effective constraints](CONSTRAINT_PARITY.json) · [CTS receipt](attempts/qualify_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json)

## Checkpoint and live readback

The saved route_frozen_2118_03 had completed C2 and final extraction. Native timing failed and three readback gaps remained. Independent parsing of its exact source and output recovered all 64 settings and resolved all 10 via definitions. It retained 68,352 geometry findings and 2,988 connectivity notifications. [Earlier routed report](attempts/PRIOR_ROUTED_REPORT.md) · [Independent parser result](attempts/PRIOR_ROUTED_READBACK.json)

| Attempt | Disposition |
| --- | --- |
| [route_observe_20261121_01](attempts/route_observe_20261121_01/dispatch/controller.log) | Stopped before native launch when the NFS device changed across reboot. Recovery authenticated the same host, canonical export, original reservation inode, owner and pre-campaign timestamps. |
| [route_observe_20261121_02](attempts/route_observe_20261121_02/FINAL_PHYSICAL_RESULT.json) | Import reached 2,158,116,864 sampled RSS bytes against the capability-stage 2 GiB guard. The owned tree drained. The next attempt reserved the full import allowance. |
| [route_observe_20261121_03](attempts/route_observe_20261121_03/FINAL_PHYSICAL_RESULT.json) | Checkpoint restore raised IMPTR-2101 while reading the floorplan before reloading the saved routing map. The native exit was zero and the context sealed OBSERVATION_INCOMPLETE. |
| [pdn_live_map_20261121_01](attempts/pdn_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json) | Passed the new track, pin, special-geometry and import parity qualification. |
| [qualify_live_map_20261121_01](attempts/qualify_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json) | Native CTS qualification produced CTS_QUALIFIED. |
| [route_live_map_20261121_01](attempts/route_live_map_20261121_01/SUPERSEDED_BEFORE_LAUNCH.json) | Planned final superseded before native context creation to bind the complete DVDD/DVSS findings to the power verdict. Zero EDA launches. |
| [route_live_map_20261121_02](FINAL_PHYSICAL_RESULT.json) | Fresh final run from the accepted input, followed by direct C2 and durable independent consumption. Outcome FAILED_CONSTRAINTS. |

The corrected template captures the `all_registers -clock ... -clock_pins` inventory and early/late clock-tree reports while the primary clock and live CTS state exist. It dumps every NanoRoute GCell before saving the final DB, with qualified Pad-pitch readback. The consumer reconciles every rectangle with the exported DEF grid. The older IMPSP-9105 report and the original unindexed getter remain available as historical native evidence. [Source changes](implementation/CHANGE_MANIFEST.json) · [All attempts and original causes](attempts/ATTEMPT_INDEX.json)

## Final measurements

The typed PG check is `PASS`. The full power connectivity gate is `FAILED`. The whole-design geometry report has 68,352 findings (60,145 EndOfLine, 5,220 VIAENCLOSURE, 2,987 MAR). The general connectivity checker records 2,988 notifications. The extracted timing gate produced setup WNS -29.996 ps and hold WNS -0.725 ps. [Geometry inventory](FINAL_GEOMETRY_CATEGORIES.json) · [Raw final reports](final/winner/output/reports/route/)

Tagged via and access diagnostics in the final run include NRAG-44 (11), NRDB-2040 (1), NRDB-778 (3). The native rule text and affected layers are indexed by first log line. A missing multicut option concerns the named layer's default via rules. A line-to-via pitch diagnostic concerns access. The exported DEF establishes the layers of actual vias, and the whole-design geometry checker measures actual enclosure findings. The latter recorded 5,220 VIAENCLOSURE findings. [Via diagnostics and checker evidence](FINAL_VIA_DIAGNOSTICS.json)

The final RC gate is `PASS` under `AV_TT`. The final congestion receipt recorded 26082 native map cells and 0 overflow tracks. Its native binary map, readable map and final DEF are bound to the same final state marker. [RC evidence](FINAL_RC_EVIDENCE.json) · [Final state inventory](final/winner/output/final_state.tcllist)

At final route the global-router congestion command returned IMPSP-9105. The routed congestion measurement uses the independently consumed live NanoRoute map and final DEF GCell boundaries. [Reporter warning](final/winner/output/reports/route/congestion.rpt) · [Detailed-router map](final/winner/output/reports/route/nanoroute_gcells.rpt)

### Routed clock observations

The primary-clock collection query returned 2,987 pins immediately after CTS and 0 after final extraction. The final native typed inventory contained 2,987 register clock pins. The early and late timed primary-tree reports individually matched 2,987 and 2,987 named pins and their LVT masters before the acceptance transaction. The routed timing view reported propagated = True. The sealed conjunctive clock gate recorded FAILED. [Both native observations](FINAL_CLOCK_OBSERVATIONS.json) · [Final timing clock](final/winner/output/reports/route/clocks.rpt)

### Final checker detail

| Geometry rule | Recorded layers and counts | Object scope | Pin pairs on the same instance |
| --- | --- | --- | ---: |
| EndOfLine | M1 60,144, M4 1 | Blockage of Cell 2,987, Blockage of Cell and Pin of Cell 10,054, Pin of Cell and Blockage of Cell 10,296, Pin of Cell and Pin of Cell 29,707, Regular Wire and Blockage of Cell 826, Regular Wire and Pin of Cell 2,888, Regular Wire and Regular Wire 1, Regular Wire and Special Wire 197, Special Wire and Blockage of Cell 986, Special Wire and Pin of Cell 2,203 | 27,794 |
| MAR | M1 2,987 | Blockage of Cell 2,987 | 0 |
| VIAENCLOSURE | V3 3,822, V5 1,398 | Regular Wire 5,220 | 0 |

The final checker recorded 0 explicit off-grid or wrong-way records. The geometry inventory retains their source lines and bounds. [Geometry inventory](FINAL_GEOMETRY_CATEGORIES.json)

| Supply | Native finding | Count |
| --- | --- | ---: |
| DVDD | disconnected special route | 1 |
| DVDD | unconnected RESETN terminal (INPUT, SIGNAL) | 2,983 |
| DVDD | unconnected SETN terminal (INPUT, SIGNAL) | 4 |
| DVSS | No findings in the all-net report | 0 |

The all-net check includes functional signal terminals attached to supplies and special wiring. The typed PG-terminal receipt covers the supply terminals defined on the cell masters. [Supply findings](FINAL_VIA_DIAGNOSTICS.json) · [All-net connectivity](final/winner/output/reports/route/connectivity.rpt)

### Native extraction-model diagnostics

During RC model generation the engine printed the following technology and ICT parameter comparisons. The table preserves its layer indices and numeric spelling. The final annotation result applies to the frozen scaled QRC and analysis view. [Native log](final/stages/winner_innovus/stdout.log) · [Bound extraction](FINAL_RC_EVIDENCE.json)

| Native parameter comparison | Occurrences | First native log line |
| --- | ---: | ---: |
| `#layer[1] tech width 288 != ict width 400.0` | 6 | 36440 |
| `#layer[1] tech spc 288 != ict spc 464.0` | 6 | 36442 |
| `#layer[4] tech width 384 != ict width 288.0` | 6 | 36444 |
| `#layer[4] tech spc 384 != ict spc 288.0` | 6 | 36446 |
| `#layer[6] tech width 512 != ict width 384.0` | 6 | 36448 |
| `#layer[6] tech spc 512 != ict spc 384.0` | 6 | 36450 |
| `#layer[8] tech width 640 != ict width 512.0` | 6 | 36452 |
| `#layer[8] tech spc 640 != ict spc 512.0` | 6 | 36454 |
| `#layer[10] tech spc 32000 != ict spc 640.0` | 6 | 36456 |
