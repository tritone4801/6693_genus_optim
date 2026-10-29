"""Explicit independent physical paths and runtime; no implicit main owner."""
from pathlib import Path, PurePosixPath
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
OWNER = ROOT / 'control/owner'
PROTOCOL = 'SHA256_ASAP7_R9_2_PHYSICAL_20261029'
NATIVE_ROOT = '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_2_20261029'
PARENT = str(PurePosixPath(NATIVE_ROOT).parent)
SHARED_LOCK = '/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock'
REMOTE_PYTHON = '/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python'
BUDGET_FILE = ROOT / 'config/budget.json'
POLICY_FILE = BUDGET_FILE
RESOURCE_POLICY = ROOT / 'config/resource_policy.json'
MAIN_EXEC_HANDLES = ROOT / 'config/main_exec_handles.json'
MANAGED_ROOTS = ROOT / 'control/managed_roots.json'
PRESTART_FACTS = ROOT / 'control/prestart_facts.json'
RESULTS = ROOT / 'results'
TRIAL_CONTROL = ROOT / 'control/trials'

# Both versions intentionally use the established package name. They must run
# in separate interpreters; never evict or monkey-patch an already loaded copy.
loaded = sys.modules.get('genus_random')
if loaded and not Path(loaded.__file__).resolve().is_relative_to(ROOT / 'runtime'):
    raise RuntimeError('Physical control requires a separate process with its own versioned runtime')
sys.path.insert(0, str(ROOT / 'runtime/src'))


def envelope_bytes():
    raw = BUDGET_FILE.read_bytes()
    from genus_random.native_admission import FIXED_OWNER_POLICIES
    if hashlib.sha256(raw).hexdigest() != FIXED_OWNER_POLICIES[PROTOCOL]:
        raise ValueError('Physical budget differs from its exact registered bytes')
    return raw
