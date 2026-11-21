# AES single-winner validation

The native implementation revision is `579efd5c701ecd5d7b29de654d5c99eadb667fc5`. It consumes the accepted JOINT_GUIDED `trial_0016` MHE netlist, SHA-256 `8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81`. The parent synthesis evidence revision is `65a4b910595572334725c06cada47132678eca3e`. [Winner input lock](WINNER_INPUT_LOCK.json) · [Source changes](implementation/CHANGE_MANIFEST.json)

The winner's floorplan and power-grid qualification completed on Innovus 21.18-s099_1. Both geometry reports have zero findings, all 76 signal pins passed, the runtime Pad pitch matched the frozen 32,640 DBU request, and the imported constraint intent passed. The final routed verdict from this revision will come from its own context. [PDN qualification](attempts/pdn_live_map_20261121_01/FINAL_PHYSICAL_RESULT.json) · [Native run specification](implementation/run_live_validation.sh)

| Retained evidence | Finding |
| --- | --- |
| [Independent readback of the earlier final](attempts/PRIOR_ROUTED_READBACK.json) | 64/64 applied settings matched. All 14,329 routed signal/clock nets used permitted wire layers. The whole-design checker reported 68,352 geometry findings and 2,988 connectivity notifications. |
| [Checkpoint attempt 01](attempts/route_observe_20261121_01/dispatch/controller.log) | The original exclusion identity changed after the host reboot. The controller stopped before launching Innovus. |
| [Checkpoint attempt 02](attempts/route_observe_20261121_02/FINAL_PHYSICAL_RESULT.json) | Import reached the 2 GiB sampled stage guard. The owned process tree drained. |
| [Checkpoint attempt 03](attempts/route_observe_20261121_03/FINAL_PHYSICAL_RESULT.json) | Restoring the source database raised IMPTR-2101 while reading the floorplan. Innovus later returned zero. The context retained the native error and the incomplete verdict. |
| [Focused software and ownership tests](tests/) | 35 live-report regressions, three native guard tests, and five real input-selection tests passed. |

The revised template reads the detailed router's congestion map while the qualified Pad pitch is active. It records primary-clock pins and timed tree reports at CTS and final route. The preceding routed experiment and its extracted setup, hold and C2 measurements retain their original seal. [Earlier final report](../FINAL_REPORT.md)
