# AES single-winner physical validation R2

The verdict remains `BLOCKED_TECHNOLOGY_CONTRACT`. Innovus reproduced Pad/M10 `IMPTR-2101` in two independently exercised 21.18 integration paths. The latest design-dependent context, `pdn_replay_2118_02`, reproduced the error during the native top-level pin check after reading back a geometrically clean same-winner supply DEF. [Final report](FINAL_REPORT.md) · [Native diagnosis](DIAGNOSIS.md) · [Machine-readable result](FINAL_PHYSICAL_RESULT.json)

The only design is the accepted MHE winner `AUTO_VLSI_COMPARISON_V1_SEED20261108_JOINT_GUIDED/trial_0016`, using `forward:explorer_normal` and `inverse:nist_low_depth`. The exact mapped input is `locked_inputs/mapped_netlist.v` with SHA-256 `8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81`. The original evidence revision is `65a4b910595572334725c06cada47132678eca3e`. The latest design-dependent attempt used `dc556ac1ae9ee86d666899da2485f4698d8d4b01`. The delivered source is `9329664c07df11313d8918bb2dd7b13cfe506868`, which also contains the recorded legacy startup compatibility work.

## Evidence

- `WINNER_INPUT_LOCK.json` and `PHYSICAL_PROTOCOL.json` are exact copies of the native records from `pdn_replay_2118_02`. The input, parent acceptance, original RTL and input C1/C2 records are in `locked_inputs/` and `parent_bindings/`. `LOCAL_RELOCATION_MAP.json` binds the archive and packaged copies.
- `attempts/ATTEMPT_LEDGER.json` retains all six R1 attempts and five follow-up attempts, including native evidence and the prelaunch report-parser refusal. `PRIOR_DELIVERY_BINDING.json` references the unchanged sealed R1 delivery.
- `EXTERNAL_PROTECTED_INPUTS.json` binds the licensed Liberty/LEF/Quantus/proof inputs and the actual Innovus executables by digest. The native archives retain external symbolic links rather than copies of those models.
- `implementation/WINNER_PHYSICAL_SOURCE.tar` and `implementation/WINNER_PHYSICAL.patch` bind the current revision. `tests/FOCUSED_1910_02.xml` records the latest 37 passing focused checks. Executed releases retain native lifetime-guard test XML.
- Rebuilding the lock requires the original evidence ZIP and its complete expanded directory. [Original evidence package](https://drive.google.com/file/d/1N_tLkVkpwI1ezbgoQm4vHU3FYoymmAgV/view)

## Actual entry and readback

The project uses the configured MobaXterm SSH entry with Columbia VPN. The native flow used headless Innovus on `cadpc12`. The `cadpc15` checks were read-only compatibility observations. Virtuoso/CIW, the bridge daemon, and Spectre were outside this execution path.

```powershell
& 'D:\PICO\scripts\Open-CadenceMobaXterm.ps1'
```

The supplied WSL transport reads the sealed context and can reopen it with the original specifications and clock.

```bash
bash implementation/native_winner_transport.sh status dc556ac1ae9ee86d666899da2485f4698d8d4b01 pdn_replay_2118_02
bash implementation/native_winner_transport.sh resume dc556ac1ae9ee86d666899da2485f4698d8d4b01 pdn_replay_2118_02
bash implementation/native_winner_transport.sh status 9329664c07df11313d8918bb2dd7b13cfe506868 pdn_1910_02
```

The module entry point is `python -m auto_vlsi_postlock.validate_winner`. It supports `lock --evidence DIR --archive ZIP --output FILE`, `create --root ROOT --staged RELEASE --phase geometry|pdn|qualify|final --innovus-release RELEASE_ID`, `resume --root ROOT`, and `readback --root ROOT`. The corrected probe consumes `--track-policy FILE`. The reimport probe also consumes `--power-grid-from SOURCE_CONTEXT`. Its actual source context was `pdn_2118_01`. The CTS and final phases require `--qualification RESULT` for a sealed compatible preceding gate. A new native attempt needs a new context and an actionable integration change.

Executed PDN profiles cap the full context at 1700 seconds, capability at 180 seconds and one design-dependent Innovus invocation at 1000 seconds. The delivered final profile resolves the full context to 9000 seconds, Innovus to 5400 seconds, Conformal to 1800 seconds, independent consumption to 480 seconds and cleanup to 30 seconds. The final profile remains gated. [Execution profiles](implementation/REVISION_AND_LIMITS.json)
