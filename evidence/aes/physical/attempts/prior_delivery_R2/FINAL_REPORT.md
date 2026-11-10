# Physical validation of AES trial_0016

**BLOCKED_TECHNOLOGY_CONTRACT.** The 1 ns physical validation remains incomplete. The last design-dependent attempt used the exact MHE winner on Innovus 21.18-s099_1. Its top-level pin checker emitted `IMPTR-2101` after the power-grid DEF had been reimported and checked. The reimport did not call `route_special`. This independently reproduces the failure path outside special routing.

| Follow-up context | Measured disposition |
| --- | --- |
| `pdn_2118_01` | Innovus 21.18 imported the winner, read back 43 Pad tracks per axis at 32640 DBU spacing, and generated the split supply grid. The installed router retained the 1280 DBU nominal-pitch diagnostic and `IMPTR-2101`. |
| `pdn_replay_2118_01` | The input parser rejected the actual sentence used in a zero-violation report before native launch. The parser and regression were corrected and the refusal preserved. |
| `pdn_replay_2118_02` | Reimported the same winner's supply DEF, checked the Pad tracks and pre-placement DRC, and assigned all 76 legal fixed pins. The top-level pin check still emitted `IMPTR-2101`. |
| `pdn_1910_01`, `pdn_1910_02` | Innovus 19.10-p002_1 failed startup qualification. The first attempt reported missing OA libraries and an unresolved symbol. The process-local product library binding resolved those dependencies in linker readback. The subsequent native wrapper failed its bundled `sysname` OS check. Both confirmed hosts returned `unknown` on RHEL 8.10. |

The last physical probe's import matched 606 canonical numeric and scoped constraints, 76 public bits, the ideal 1000 ps clock with 0/500 ps waveform, and 2,987 reset exception endpoints. Its two pre-placement geometry reports recorded zero violations. The exported supply routes use M1–M5 and V1–V4. Actual placed supply-pin closure, clock-tree construction, final routing, extracted STA and direct original-to-final C2 remain unmeasured. Final setup/hold margins, area overhead, and physical gain remain null. [Constraint readback](CONSTRAINT_PARITY.json) · [Latest probe readback](attempts/09_2118_replay/NATIVE_READBACK_SUMMARY.json)

The accepted input's synthesis area was 2053.08270 library-area units, with +0.1 ps setup WNS and zero TNS. The 7.0129098293% area reduction belongs to synthesis. The original physical run is `NOT_REQUESTED`. This work is scoped to the predictive ASAP7 LVT TT platform, the designated scaled QRC model and the declared checkers. Antenna/fill, multicorner/PVT, EM/IR and foundry signoff are outside this result. Power savings and die shrink remain unmeasured. [Input lock](WINNER_INPUT_LOCK.json) · [Machine-readable verdict](FINAL_PHYSICAL_RESULT.json)

The four native follow-up contexts used one lane with two distinct physical cores per process inside the four-core project pool. Their receipts record 193.96 measured native CPU seconds and 581.69 reserved core-seconds. Peak sampled native RSS was 2.11 GiB and minimum sampled host-available memory was 54.34 GiB. The 12 GiB project and 3 GiB host bounds were sampled and used for admission. All retained follow-up stage guards reported drained ownership. [Attempt ledger](attempts/ATTEMPT_LEDGER.json)

The required next change is a supported Innovus runtime or integration control that handles the loaded Pad/M10 default pitch while preserving the original LEFs, width/spacing and lower-layer connectivity. The two checked hosts share the same available tool installations. A clean exact-winner technology result, placed PG and native CTS must precede the full routed attempt. [Diagnosis](DIAGNOSIS.md)
