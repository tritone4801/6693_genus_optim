# AES single-winner physical implementation

The terminal context is `route_frozen_2118_03`. It uses the accepted MHE mapped netlist for `JOINT_GUIDED/trial_0016` and source revision `0eda8295a6e9e3752d9f52d4781a5441103bdfea`. The result was durably recorded under the original execution limit with flow status `ROUTED` and validation status `INCOMPLETE_EVIDENCE`. [Final report](FINAL_REPORT.md) · [Native result](final/FINAL_PHYSICAL_RESULT.json)

| Record | Location |
| --- | --- |
| Source and technology binding | [Winner input lock](WINNER_INPUT_LOCK.json) · [Protected input references](EXTERNAL_PROTECTED_INPUTS.json) |
| Native context and timing intent | [Physical protocol](final/PHYSICAL_PROTOCOL.json) · [Constraint parity](final/CONSTRAINT_PARITY.json) |
| Final design and extraction | [State inventory](final/winner/output/final_state.tcllist) · [Netlist](final/winner/output/postroute.v) · [DEF](final/winner/output/postroute.def) · [SPEF](final/winner/output/final_rc/route.spef) · [RC evidence](final/FINAL_RC_EVIDENCE.json) |
| Final formal obligation | [Consumed C2](final/final_proof/consumed_certificate.json) · [Proof binding](final/final_proof/binding.json) · [Native proof log](final/stages/winner_final_c2/stdout.log) |
| Attempts and execution | [Diagnosis](DIAGNOSIS.md) · [Earlier attempts](attempts/) · [Stage receipts](final/stages/) · [Acceptance](final/acceptance/) |

## Commands and licensed dependencies

From the repository root, the module can read the copied terminal record without Cadence.

```bash
python -m auto_vlsi_postlock.validate_winner readback --root evidence/aes/physical/final
```

The terminal result comes from the following recorded invocation on the staged source and qualified technology. The project uses MobaXterm as the interactive SSH entry and the staged script for the bounded headless transport.

```bash
bash evidence/aes/physical/implementation/native_winner_transport_pg.sh create \
  0eda8295a6e9e3752d9f52d4781a5441103bdfea route_frozen_2118_03 final \
  qualify_frozen_2118_01_readback 21.18 '' nominal_pad_pitch trim_m1 route_frozen_2118_01
bash evidence/aes/physical/implementation/native_winner_transport_pg.sh status \
  0eda8295a6e9e3752d9f52d4781a5441103bdfea route_frozen_2118_03
```

The module's `resume --root <existing-native-context>` command is for an interrupted context and retains its original identity and clock. Here the status command reads the sealed context. The protocol freezes 180 s for capability, 13200 s for Innovus, 1800 s for C2, 480 s for independent consumption, 30 s for cleanup and 16200 s for the context. The native lane uses CPUs 10 and 11 and the task pool covers CPUs 10–13. Stage receipts record actual execution and ownership. [Protocol](final/PHYSICAL_PROTOCOL.json)

Licensed reproduction requires Innovus 21.18-s099_1, Conformal 21.20-s200, the bound ASAP7 LVT TT Liberty and LEFs, the original loader and layer map, and the scaled QRC referenced by the protocol. The native DB inventory and external-link bindings remain in the terminal record. The original native archive and checkpoints are retained in the project delivery directory. [Technology references](EXTERNAL_PROTECTED_INPUTS.json)

## Recorded path layout

The native prefix ending in `contexts/route_frozen_2118_03/` maps to this directory's `final/` tree for included files. The native input lock comes from the corresponding source release. Its `locked_guided_winner/` and `raw_study_mirror/` paths map to the sibling [synthesis evidence](../synthesis/). The full historical manifests describe the original deliveries and their extra raw files. The Git paths preserve the bytes of the selected evidence.
