"""Explicit profile selection; default remains the closed R9.1 experiment."""
import os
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
PROFILE=os.environ.get('R9_EXECUTION_PROFILE','r9_1')
if PROFILE not in {'r9_1','r9_2'}:
    raise ValueError('Unknown R9_EXECUTION_PROFILE; use r9_1 or explicitly r9_2')
STATE_FILE=ROOT/'PROJECT_STATE.json'
CATALOG_FILE=ROOT/'config/action_catalog_r9_1.json'
QUALIFICATION_FILE=ROOT/'config/candidate_qualifications_r9_1.json'
SEARCH_POLICY_FILE=POLICY_FILE
if PROFILE=='r9_2':
    OWNER=ROOT/'control/owner_r9_2_epoch1'
    PROTOCOL='SHA256_ASAP7_R9_2_EPOCH1_20261029'
    NATIVE_ROOT='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_2_EPOCH1_20261029'
    POLICY_FILE=ROOT/'config/r9_2_policy_epoch1.json'
    BUDGET_FILE=ROOT/'config/r9_2_budget.json'
    AUTHORIZATION_FILE=ROOT/'AUTHORIZATION_R9_2.md'
    RECOVERY_LINEAGE=ROOT/'control/r9_2_development/no_recovery_lineage.json'
    MANAGED_ROOTS=ROOT/'control/r9_2_development/managed_roots.json'
    PRESTART_FACTS=ROOT/'control/r9_2_development/prestart.json'
    RESULTS=ROOT/'results/r9_2_epoch1'
    TRIAL_CONTROL=ROOT/'control/r9_2_epoch1/trials'
    SELECTIONS=ROOT/'control/r9_2_epoch1/selections'
    CAMPAIGN=ROOT/'control/r9_2_epoch1/campaign'
    STATE_FILE=ROOT/'PROJECT_STATE_R9_2.json'
    CATALOG_FILE=ROOT/'config/action_catalog_r9_2.json'
    QUALIFICATION_FILE=ROOT/'config/candidate_qualifications_r9_2.json'
    SEARCH_POLICY_FILE=ROOT/'config/r9_2_search_policy.json'
HISTORICAL_R8=ROOT.parent/'R8'
HISTORICAL_R7=ROOT.parent/'baseline/R7'

def envelope_bytes():
    return BUDGET_FILE.read_bytes()
