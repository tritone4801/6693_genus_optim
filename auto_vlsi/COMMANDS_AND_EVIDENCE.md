# AES commands and evidence

| Scope | Commands and records |
| --- | --- |
| Four-arm synthesis study | [Recorded replay commands](../evidence/aes/synthesis/REPRODUCTION.md) · [Sealed comparison](../evidence/aes/synthesis/raw_study_mirror/report/COMPARISON_REPORT.json) |
| Single-winner physical validation | [Native commands and licensed inputs](../evidence/aes/physical/README.md) · [Final report](../evidence/aes/physical/FINAL_REPORT.md) |
| Design inputs, final artifacts and proofs | [Evidence index](../evidence/aes/README.md) |

From the repository root, read the saved physical result with the following command.

```bash
python -m auto_vlsi_postlock.validate_winner readback --root evidence/aes/physical/final
```

The original synthesis delivery contains the complete raw mirror used by the recorded offline replay commands. [Source archive](https://drive.google.com/file/d/1N_tLkVkpwI1ezbgoQm4vHU3FYoymmAgV/view)
