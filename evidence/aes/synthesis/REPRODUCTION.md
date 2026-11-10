# Reproduce the sealed comparison

The replay reads the frozen source capsule and the mirrored results, verifies their original bindings, and writes a fresh output directory. It needs no Cadence process, network session, license checkout or permission to write to the native evidence. [English report](REPORT.md) · [Status](IMPLEMENTATION_STATUS.json)

## Evidence layout

| Input or output | Contents |
| --- | --- |
| [Frozen study manifest](FROZEN_STUDY_MANIFEST.json) and [common protocol](raw_study_mirror/common_protocol.json) | Seed, arm order, recipe space, exact source/technology, timing, proof and resource references |
| [Corrected source capsule](native_correction_inputs/SOURCE_CAPSULE.tar) and [revision receipt](native_correction_inputs/SOURCE_REVISION.json) | Qualified revision `65a4b910595572334725c06cada47132678eca3e` |
| [Raw study mirror](raw_study_mirror/study/) | Four independent campaign directories and `locked_2x2`, with SQLite databases, events, materialized RTL, netlists, native attempts, proofs and acceptance records |
| [Native comparison](raw_study_mirror/report/COMPARISON_REPORT.json) | Exact export from the original resident. Each method has its own trial, stage, resource and winner exports under `raw_study_mirror/report` |
| [Local exact summary](final_readback/REPRODUCED_SUMMARY.json) and [terminal readback](final_readback/TERMINAL_READBACK_RECEIPT.json) | Replayed selection, curve transitions, exact gain and timing, reconciled resources, fresh corner binding and physical status |
| [Guided winner bundle](locked_guided_winner/WINNER.json) | New guided RTL, recipe, mapped netlist, SDC and C1/C2 proof bindings |
| [Common correction](COMMON_QUALIFICATION_CORRECTION.md) and [physical diagnosis](PHYSICAL_DIAGNOSIS.md) | Qualification boundaries and pointers to the two common native archives and the physical native archive |
| [Historical preservation receipt](HISTORICAL_FINAL_READBACK.json) | Original archive and 16 pinned files rechecked separately |
| [Evidence checksums](FINAL_EVIDENCE.sha256) | SHA-256 of the durable files, including raw evidence and reports |

The study archive paths and records preserve native paths for provenance. Offline replay uses local bindings. Protected Cadence executables, licenses and decoded course technology models remain external. Their exact file identities and order are recorded in the protocol. Physical archives retain symbolic link targets as metadata during safe extraction. The extractor verifies the archive against the manifest, rejects unsafe member names and requires a fresh destination outside the delivery.

## Check and replay

The delivered verification used WSL with Python and the versions in the expanded source's `auto_vlsi/requirements.txt`. The original local environment was `/mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/.venv-auto-vlsi-linux/bin/python`. On a different machine, point `replay_python` to an environment with those pins installed. Change `delivery` to the copied directory as needed.

```bash
delivery='/mnt/d/Cadence_projects/6693_PROJECT/01_CURRENT/AUTO_VLSI_AES/AUTO_VLSI_CONTINUATION_20261108_R1'
replay_python='/mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/.venv-auto-vlsi-linux/bin/python'
review_root="$(mktemp -d)"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

"$replay_python" "$delivery/evidence_integrity.py" "$delivery" check
"$replay_python" "$delivery/evidence_integrity.py" "$delivery" extract \
  native_correction_inputs/SOURCE_CAPSULE.tar "$review_root/source"
"$replay_python" "$delivery/reproduce_continuation.py" \
  --source "$review_root/source" --evidence "$delivery/raw_study_mirror" \
  --out "$review_root/readback"
"$replay_python" "$delivery/verify_terminal_readback.py" \
  --source "$review_root/source" --delivery "$delivery" \
  --readback "$review_root/readback"
"$replay_python" "$delivery/evidence_integrity.py" "$delivery" extract \
  physical_qualification.tar.gz "$review_root/physical"
```

The replay reports four reproduced arms, 75 decisions and exact agreement with the native comparison. It writes `REPRODUCED_SUMMARY.json` and `reproduced_aligned_steps.csv`. The terminal verifier adds `TERMINAL_READBACK_RECEIPT.json` to the fresh readback folder. Its absolute local file references reflect the replay location.

## Render the two-panel figure

Use Matplotlib 3.11.0 in a Python environment with access to the delivery and replay folders. The delivered figure used Windows Python 3.12. Run with paths accessible to the chosen interpreter.

```bash
plot_python=python3
"$plot_python" "$delivery/render_final_figures.py" "$delivery" "$review_root/figures" \
  --readback "$review_root/readback"
```

With Windows Python, set `plot_python` to the Windows interpreter's WSL path and convert the three path arguments and the script path using `wslpath -w`. Omitting `--readback` renders from the included verified summary. The script creates `comparison_anytime.svg` and `comparison_anytime.png` in a new folder. [Delivered figure](final_readback/figures/comparison_anytime.svg)
