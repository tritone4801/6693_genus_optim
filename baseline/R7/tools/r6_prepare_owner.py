"""Prepare, but never start, the new B owner from actual closed A and plan bytes."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'repair/native_20261026_r6'
PLAN = ROOT.parent / '6693_PROJECT/SHA256_ASAP7_UNBLOCK_PLAN_20261026_R1/SHA256_ASAP7_UNBLOCK_PLAN_20261026_R1'
PREVIOUS = ROOT.parent / 'SHA256_ASAP7_UNBLOCK_20261026_R5'
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.cadpc_protocol import NATIVE, SOURCE_CONTRACTS, repair_cost_binding, validate_envelope


def reference(path, relative_to=None):
    raw = path.read_bytes()
    return {'path': path.relative_to(relative_to).as_posix() if relative_to else str(path),
            'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def main():
    if OWNER.exists():
        raise ValueError('New owner only; refuse replacement')
    envelope = ROOT / 'config/cadpc_r5/recovery_budget.json'
    validate_envelope(json.loads(envelope.read_bytes()))
    # These raw bytes are the completed A observation, never a synthetic fixture.
    a_return = PREVIOUS / 'control/owner_A_return.json'
    OWNER.mkdir(parents=True)
    (OWNER / 'taskpack/config').mkdir(parents=True)
    shutil.copyfile(a_return, OWNER / 'parent_A_return.json')
    shutil.copyfile(envelope, OWNER / 'envelope.json')
    shutil.copyfile(envelope, OWNER / 'taskpack/config/recovery_budget.json')
    for source, target in [(PLAN / 'config/plan_budget.json', 'plan_budget.json'),
                           (PLAN / 'frozen/baseline_contract.json', 'baseline_contract.json'),
                           (PLAN / 'frozen/random_proposals.lock.json', 'random_proposals.lock.json'),
                           (ROOT / 'config/cadpc_r5/random_budget.json', 'random_budget.json')]:
        shutil.copyfile(source, OWNER / 'taskpack/config' / target)
    binding = {'schema': 'execution_binding_v3', 'protocol_id': NATIVE,
        'created_utc': time.time(), 'owner_started': False,
        'repair_owner_return': reference(OWNER / 'parent_A_return.json', OWNER),
        'source_contract_bindings': SOURCE_CONTRACTS,
        'planning_contract': reference(OWNER / 'taskpack/config/plan_budget.json', OWNER),
        'baseline_contract': reference(OWNER / 'taskpack/config/baseline_contract.json', OWNER),
        'proposal_precommit': reference(OWNER / 'taskpack/config/random_proposals.lock.json', OWNER),
        'child_budget_policy': reference(OWNER / 'taskpack/config/random_budget.json', OWNER),
        'research_addendum': reference(ROOT / 'RESEARCH_ADDENDUM_ZH.md'),
        'original_A_source': reference(PREVIOUS / 'control/clean_source_manifest_final.json'),
        'supplement_test_receipt': reference(ROOT / 'supplement_test_results/source_expectations_04.json'),
        'resource_profile': 'cadpc12_fixed_user',
        'source_followup': 'R6 changes are separate post-A work; A is never reopened or refunded'}
    a = repair_cost_binding(OWNER, binding)
    binding['parent_repair_charged_s'] = a['charged_s']
    # Source review and candidate freezing must finish before keeper starts B1.
    (OWNER / 'binding.json').write_text(json.dumps(binding, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'prepared_owner': str(OWNER), 'binding': reference(OWNER / 'binding.json'),
                      'A_charged_s': a['charged_s'], 'B_started': False}))


if __name__ == '__main__':
    main()
