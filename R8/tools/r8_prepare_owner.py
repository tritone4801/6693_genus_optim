"""Prepare R8 immutable inputs and owner files; no clock or remote operation starts."""
from pathlib import Path
import hashlib,json,shutil,sys,time
from r8_protocol import ROOT,OWNER,R7,PROTOCOL,NATIVE_ROOT,envelope_bytes
sys.path.insert(0,str(ROOT/'src'))
from genus_random.cadpc_protocol import SOURCE_CONTRACTS,repair_cost_binding
from genus_random.closure_budget import phase_specs

def ref(path,base):
    raw=path.read_bytes()
    return {'path':path.relative_to(base).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}

def main():
    if OWNER.exists():raise ValueError('R8 owner already prepared; do not reset')
    prior=R7/'repair/native_20261026_r7'
    raw=envelope_bytes();phase_specs(json.loads(raw))
    (OWNER/'taskpack/config').mkdir(parents=True)
    for target in (OWNER/'envelope.json',OWNER/'taskpack/config/recovery_budget.json'):
        target.write_bytes(raw)
    for name in ('parent_A_return.json','parent_R6_costs.json','parent_R6_return.json'):
        shutil.copyfile(prior/name,OWNER/name)
    for name in ('owner_costs.json','keeper_return.json','checkpoint_return.json'):
        shutil.copyfile(prior/name,OWNER/('parent_R7_'+name))
    for name in ('resource_policy.json','baseline_contract.json','random_proposals.lock.json'):
        shutil.copyfile(prior/'taskpack/config'/name,OWNER/'taskpack/config'/name)
    binding={'schema':'execution_binding_v3','protocol_id':PROTOCOL,'round_id':ROOT.name,
      'created_utc':time.time(),'repair_owner_return':ref(OWNER/'parent_A_return.json',OWNER),
      'historical_R7_costs':ref(OWNER/'parent_R7_owner_costs.json',OWNER),
      'historical_R7_return':ref(OWNER/'parent_R7_keeper_return.json',OWNER),
      'historical_R7_checkpoint':ref(OWNER/'parent_R7_checkpoint_return.json',OWNER),
      'historical_R6_costs':ref(OWNER/'parent_R6_costs.json',OWNER),
      'user_authorization':ref(ROOT/'AUTHORIZATION_R8.md',ROOT),
      'source_contract_bindings':SOURCE_CONTRACTS,
      'task_contract':ref(OWNER/'taskpack/config/baseline_contract.json',OWNER),
      'proposal_precommit':ref(OWNER/'taskpack/config/random_proposals.lock.json',OWNER),
      'resource_profile':'cadpc12_fixed_user','old_owners_reopened':False,'old_costs_refunded':False,
      'qualified_model_dependency':{'root_sibling':R7.name,'qualification':ref(R7/'model_candidate/qualification_r7.json',R7)}}
    binding['parent_repair_charged_s']=repair_cost_binding(OWNER,binding)['charged_s']
    (OWNER/'binding.json').write_text(json.dumps(binding,indent=2,sort_keys=True)+'\n')
    roots=json.loads((prior/'managed_roots.json').read_bytes())+[NATIVE_ROOT]
    (OWNER/'managed_roots.json').write_text(json.dumps(roots,indent=2)+'\n')
    print(json.dumps({'owner':str(OWNER),'prepared':True,'owner_started':False,'native_EDA_launches':0}))

if __name__=='__main__':main()
