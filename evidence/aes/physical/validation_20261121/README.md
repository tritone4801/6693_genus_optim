# AES single-winner validation

Final context `route_live_map_20261121_02` started from implementation revision `e67c37e278fef5e0b41b880c6c0068daa1ece2d8`. It consumes the accepted JOINT_GUIDED `trial_0016` MHE netlist, SHA-256 `8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81`. The parent synthesis evidence revision is `65a4b910595572334725c06cada47132678eca3e`. [Winner input lock](WINNER_INPUT_LOCK.json) · [Source changes](implementation/CHANGE_MANIFEST.json) · [Final invocation](implementation/run_final_validation.sh)

The winner's floorplan, power grid and clock tree passed qualification on Innovus 21.18-s099_1. Both floorplan geometry reports have zero findings and all 76 signal pins passed. All 2,987 typed clock pins traced to the primary clock. The measured CTS insertion ranges were 132.5–214.7 ps early and 155.8–255.6 ps late. Across those sinks the maximum reported slew was 22.7 ps early and 28.0 ps late. [PDN qualification](attempts/pdn_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json) · [CTS qualification](attempts/qualify_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json) · [Final-release readback of the qualified native data](tests/FINAL_PREFLIGHT_READBACK.json)

| Retained evidence | Finding |
| --- | --- |
| [Independent readback of the earlier final](attempts/PRIOR_ROUTED_READBACK.json) | 64/64 applied settings matched. All 14,329 routed signal/clock nets used permitted wire layers. The whole-design checker reported 68,352 geometry findings and 2,988 connectivity notifications. |
| [Checkpoint attempt 01](attempts/route_observe_20261121_01/dispatch/controller.log) | The original exclusion identity changed after the host reboot. The controller stopped before launching Innovus. |
| [Checkpoint attempt 02](attempts/route_observe_20261121_02/FINAL_PHYSICAL_RESULT.json) | Import reached the 2 GiB sampled stage guard. The owned process tree drained. |
| [Checkpoint attempt 03](attempts/route_observe_20261121_03/FINAL_PHYSICAL_RESULT.json) | Restoring the source database raised IMPTR-2101 while reading the floorplan. Innovus later returned zero. The context retained the native error and the incomplete verdict. |
| [Final power gate correction](attempts/route_live_map_20261121_01/SUPERSEDED_BEFORE_LAUNCH.json) | All 2,988 connectivity notifications on the earlier routed state belonged to DVDD. The final gate checks every all-net DVDD/DVSS finding along with the typed supply inventory. The superseded queued ID launched zero EDA processes. |
| [Focused software and ownership tests](tests/) | 38 live-report regressions, three native guard tests, and five real input-selection tests passed on their qualified platforms. |

The revised template reads the detailed router's congestion map while the qualified Pad pitch is active. It records primary-clock pins and timed tree reports at CTS and final route. The preceding routed experiment and its extracted setup, hold and C2 measurements retain their original seal. [Earlier final report](../FINAL_REPORT.md)
