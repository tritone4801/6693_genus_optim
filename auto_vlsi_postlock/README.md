# AUTO VLSI AES physical validation

[validate_winner.py](validate_winner.py) is the single-winner entry point. It locks the accepted synthesis input, runs the bounded native flow and consumes the physical result and final C2 proof. [Workflow and licensed inputs](../evidence/aes/physical/README.md)

Read the saved result from the repository root.

```bash
python -m auto_vlsi_postlock.validate_winner readback --root evidence/aes/physical/final
```

The sealed `route_frozen_2118_03` context records `ROUTED` and `INCOMPLETE_EVIDENCE`. The physical report gives the measured timing and the remaining checker obligations. [Final report](../evidence/aes/physical/FINAL_REPORT.md) · [Sealed result](../evidence/aes/physical/final/FINAL_PHYSICAL_RESULT.json)
