"""Explicit local and remote authorities for this R9.1 experiment."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OWNER=ROOT/'control/owner_r9_1_epoch2'
PROTOCOL='SHA256_ASAP7_R9_1_EPOCH2_20261028'
NATIVE_ROOT='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_EPOCH2_20261028'
POLICY_FILE=ROOT/'config/r9_1_policy_epoch2.json'
BUDGET_FILE=ROOT/'config/r9_budget_epoch2.json'
AUTHORIZATION_FILE=ROOT/'AUTHORIZATION_R9_EPOCH2.md'
RECOVERY_LINEAGE=ROOT/'control/recovery_epoch2/recovery_lineage.json'
MANAGED_ROOTS=ROOT/'control/development/managed_roots_epoch2.json'
PRESTART_FACTS=ROOT/'control/development/prestart_epoch2.json'
RESULTS=ROOT/'results/epoch2'
TRIAL_CONTROL=ROOT/'control/epoch2/trials'
SELECTIONS=ROOT/'control/epoch2/selections'
CAMPAIGN=ROOT/'control/epoch2/campaign'
HISTORICAL_R8=ROOT.parent/'R8'
HISTORICAL_R7=ROOT.parent/'baseline/R7'

def envelope_bytes():
    return BUDGET_FILE.read_bytes()
