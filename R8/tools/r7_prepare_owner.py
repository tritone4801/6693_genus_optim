"""Prepare the new user-authorized R7 owner; never reopen R5/R6 clocks."""
from pathlib import Path
import hashlib,json,shutil,sys,time
ROOT=Path(__file__).resolve().parents[1]
OWNER=ROOT/'repair/native_20261026_r7'
OLD=ROOT.parent/'SHA256_ASAP7_MODEL_UNBLOCK_20261026_R6'
R5=ROOT.parent/'SHA256_ASAP7_UNBLOCK_20261026_R5'
PLAN=ROOT.parent/'6693_PROJECT/SHA256_ASAP7_UNBLOCK_PLAN_20261026_R1/SHA256_ASAP7_UNBLOCK_PLAN_20261026_R1'
sys.path.insert(0,str(ROOT/'src'))
from genus_random.cadpc_protocol import NATIVE,SOURCE_CONTRACTS,repair_cost_binding,validate_envelope

def ref(path,base=OWNER):
    raw=path.read_bytes()
    return {'path':path.relative_to(base).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}

def main():
    if OWNER.exists():raise ValueError('New round owner only')
    envelope=ROOT/'config/cadpc_r5/recovery_budget.json'
    validate_envelope(json.loads(envelope.read_bytes()))
    (OWNER/'taskpack/config').mkdir(parents=True)
    for source,target in [(envelope,OWNER/'envelope.json'),(envelope,OWNER/'taskpack/config/recovery_budget.json'),
        (R5/'control/owner_A_return.json',OWNER/'parent_A_return.json'),
        (OLD/'repair/native_20261026_r6/owner_costs.json',OWNER/'parent_R6_costs.json'),
        (OLD/'repair/native_20261026_r6/keeper_return.json',OWNER/'parent_R6_return.json'),
        (OLD/'repair/native_20261026_r6/taskpack/config/resource_policy.json',OWNER/'taskpack/config/resource_policy.json'),
        (PLAN/'config/plan_budget.json',OWNER/'taskpack/config/plan_budget.json'),
        (PLAN/'frozen/baseline_contract.json',OWNER/'taskpack/config/baseline_contract.json'),
        (PLAN/'frozen/random_proposals.lock.json',OWNER/'taskpack/config/random_proposals.lock.json'),
        (ROOT/'config/cadpc_r5/random_budget.json',OWNER/'taskpack/config/random_budget.json')]:shutil.copyfile(source,target)
    binding={'schema':'execution_binding_v3','protocol_id':NATIVE,'round_id':'SHA256_ASAP7_UNBLOCK_20261026_R7',
        'created_utc':time.time(),'repair_owner_return':ref(OWNER/'parent_A_return.json'),
        'historical_R6_return':ref(OWNER/'parent_R6_return.json'),'historical_R6_costs':ref(OWNER/'parent_R6_costs.json'),
        'historical_R6_charged_s':json.loads((OWNER/'parent_R6_costs.json').read_bytes())['B_charged_s'],
        'user_authorization':ref(ROOT/'AUTHORIZATION_R7.md',ROOT),
        'source_contract_bindings':SOURCE_CONTRACTS,'task_contract':ref(OWNER/'taskpack/config/baseline_contract.json'),
        'proposal_precommit':ref(OWNER/'taskpack/config/random_proposals.lock.json'),
        'child_budget_policy':ref(OWNER/'taskpack/config/random_budget.json'),
        'resource_profile':'cadpc12_fixed_user','old_owners_reopened':False,'old_costs_refunded':False}
    binding['parent_repair_charged_s']=repair_cost_binding(OWNER,binding)['charged_s']
    (OWNER/'binding.json').write_text(json.dumps(binding,indent=2,sort_keys=True)+'\n')
    roots=['/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1',
        '/user/stud/fall25/sh4801/codex-runs/SHA256_ASAP7_CLOSURE_20261024_R1',
        '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R6',
        '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R7']
    (OWNER/'managed_roots.json').write_text(json.dumps(roots,indent=2)+'\n')
    print(json.dumps({'owner':str(OWNER),'prepared':True,'B_started':False,'historical_R6_cost':binding['historical_R6_charged_s']}))

if __name__=='__main__':main()
