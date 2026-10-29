"""Explicit local and remote authorities for this R9.1 experiment."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OWNER=ROOT/'control/owner_r9_1'
PROTOCOL='SHA256_ASAP7_R9_1_20261028'
NATIVE_ROOT='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_20261028'
HISTORICAL_R8=ROOT.parent/'R8'
HISTORICAL_R7=ROOT.parent/'baseline/R7'

def envelope_bytes():
    return (ROOT/'config/r9_budget.json').read_bytes()
