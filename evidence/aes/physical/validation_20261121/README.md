# EECS 6693 AES physical validation

The selected `JOINT_GUIDED/trial_0016` MHE implementation reached **ROUTED**. The independent final verdict is **FAILED_CONSTRAINTS**. Under the frozen 1 ns clock the routed setup WNS is **-29.996 ps** and hold WNS is **-0.725 ps**. The direct original-to-final C2 verdict is **PASS_PROVEN**. [Final report](FINAL_REPORT.md) · [Sealed machine result](FINAL_PHYSICAL_RESULT.json)

| Material | Entry point |
| --- | --- |
| Original seven-file RTL, accepted netlist, parent C1/C2 and native Genus settings | [Input lock](WINNER_INPUT_LOCK.json) · [Synthesis evidence](https://github.com/tritone4801/6693_genus_optim/tree/166bf1a5400641f361ca48cc50cddedf0b8c2de2/evidence/aes/synthesis) |
| Frozen geometry, constraints, extraction and final gate results | [Protocol](PHYSICAL_PROTOCOL.json) · [Semantic parity](CONSTRAINT_PARITY.json) · [RC evidence](FINAL_RC_EVIDENCE.json) |
| Physical output identity, netlist, DEF and SPEF | [State fingerprint](final/winner/output/final_state.tcllist) · [Netlist](final/winner/output/postroute.v) · [DEF](final/winner/output/postroute.def) · [SPEF](final/winner/output/final_rc/route.spef) |
| Full-top formal proof | [Final certificate](final/final_proof/consumed_certificate.json) · [Proof script](final/final_proof/proof.do) · [Native log](final/stages/winner_final_c2/stdout.log) |
| Earlier attempts and current checker interpretation | [Diagnosis](DIAGNOSIS.md) · [Attempt index](attempts/ATTEMPT_INDEX.json) · [Detailed DRC categories](FINAL_GEOMETRY_CATEGORIES.json) |
| Source, regressions, native ownership and cost | [Change manifest](implementation/CHANGE_MANIFEST.json) · [Tests](tests/) · [Resource summary](EXECUTION_SUMMARY.json) · [Native stage receipts](final/stages/) |
| Export and licensed inputs | [Relocation map](RELOCATION.json) · [Protected references](EXTERNAL_REFERENCES.sha256) · [Checkpoint export inventory](final/EXPORT_SCOPE.json) |

## Read the delivered result

From the extracted directory, use Python 3 to verify the exported files and their input, final, RC, proof and acceptance bindings.

```bash
python VERIFY_DELIVERY.py
```

On an authorized Linux host with the project dependencies installed, the original readback interface is also available.

```bash
PYTHONPATH=implementation/source python -m auto_vlsi_postlock.validate_winner readback --root "$PWD/final"
```

In a Git checkout the equivalent command from the repository root is `python -m auto_vlsi_postlock.validate_winner readback --root evidence/aes/physical/validation_20261121/final`. The repository stores the parent data in `evidence/aes/synthesis/` and the preceding qualification and route in `evidence/aes/physical/`.

The expanded inventory is in `MANIFEST.sha256`. In the size-limited export, `COMPACT_OMISSIONS.json`, when present, identifies earlier verbose pre-route listings by exact size, SHA-256 and Git location. `FULL_DELIVERY_MANIFEST.sha256` then identifies the full expanded tree. Native JSON and raw reports retain the path strings and bytes emitted on the EDA host.

## Recorded native invocation and resumption

The human-facing project entry was MobaXterm over Columbia VPN. Innovus and Conformal ran headlessly on `cadpc12.ee.columbia.edu` using host-local XFS and the shared EDA reservation. The final source is revision `e67c37e278fef5e0b41b880c6c0068daa1ece2d8`. The qualification driver ran the PDN and CTS probes. Its queued final was superseded before context creation to include every DVDD/DVSS finding in the final verdict. The final driver consumed the qualified native contract under a fresh clock. [Qualification driver](implementation/run_live_validation.sh) · [Final driver](implementation/run_final_validation.sh) · [Frozen protocol](PHYSICAL_PROTOCOL.json)

The recorded final driver arguments were `e67c37e278fef5e0b41b880c6c0068daa1ece2d8 qualify_live_map_20261121_01`. The driver carries the licensed host paths, one-lane confinement, exact create call and expected qualification identity.

```bash
ROOT='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1'
RELEASE='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1/releases/e67c37e278fef5e0b41b880c6c0068daa1ece2d8'
PY='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_06/native_environment/venv/bin/python'
cd "$RELEASE/source"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
taskset -c 10-13 nice -n 10 "$PY" -B -m auto_vlsi_postlock.validate_winner readback --root "$ROOT/contexts/route_live_map_20261121_02"
```

The owner resumes an interrupted native context using its original database, boot anchor, deadlines, stage registrations and attempt identities. On the admitted host the recorded interface is

```bash
taskset -c 10-13 nice -n 10 "$PY" -B -m auto_vlsi_postlock.validate_winner resume --root "$ROOT/contexts/route_live_map_20261121_02"
```

The final phase reserved 180 s for capability, 13200 s for Innovus, 1800 s for C2, 480 s for independent consumption and 30 s for cleanup within a 16200 s context. The receipt records the durable acceptance clock and every owned stage's cleanup. [Acceptance clock](final/acceptance/post_commit_observation.json)

Licensed reproduction requires the bound ASAP7 LVT TT Liberty, the original LEFs, layer map and loader, the scaled QRC, Innovus 21.18-s099_1 and Conformal 21.20-s200. The native design checkpoint and external technology paths are recorded under `final/EXPORT_SCOPE.json` and `FINAL_PHYSICAL_RESULT.json`. [Source repository](https://github.com/tritone4801/6693_genus_optim) · [Parent synthesis archive](https://drive.google.com/file/d/1N_tLkVkpwI1ezbgoQm4vHU3FYoymmAgV/view)
