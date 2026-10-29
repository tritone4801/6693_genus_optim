"""Local-only versioned copy of the established resource/ownership runtime."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parent
MAIN=ROOT.parent
PROTOCOL='SHA256_ASAP7_R9_2_PHYSICAL_20261029'

def main():
    target=ROOT/'runtime'
    if target.exists(): raise ValueError('Versioned runtime already exists; never overwrite')
    modules=['__init__','remote','ledger','native_admission','resource_gate','resource_sampler',
             'bounded_workspace','closure_budget','cadpc_protocol','legacy_budget_records','technology_identity']
    refs=[]
    for relative in ['src/genus_random/'+name+'.py' for name in modules]+['tools/remote_operation.py']:
        source=MAIN/'runtime'/relative; dest=target/relative
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
        refs.append({'source':'../runtime/'+relative,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'bytes':source.stat().st_size})
    cfg=ROOT/'config';cfg.mkdir(exist_ok=True)
    envelope={'schema':'sha256_execution_budget_v3','protocol_id':PROTOCOL,
        'owner_id':'R9_2_PHYSICAL','total_wall_cap_s':21600,'owner_final_reserve_s':600,
        'resource_profile':'cadpc12_fixed_user','active_phase_concurrency':1,
        'closed_phase_reopen':False,'cross_phase_borrowing':False,'automatic_retry':False,
        'native_trial':{'child_cleanup_reserve_s':60,'minimum_child_execution_allowance_s':1200},
        'reserve_by_role_s':{},
        'groups':[{'group_id':'physical','phase_ids':['setup','P'],'wall_cap_s':21600}],
        'phases':[
          {'phase_id':'setup','role':'resource_deployment','budget_group':'physical','wall_cap_s':600,
           'max_open_instances':1,'depends_on':[],'reserve_keys':[],'native_operations':[],
           'remote_mutation_operations':['workspace_bootstrap','bounded_deployment']},
          {'phase_id':'P','role':'fixed_validation','budget_group':'physical','wall_cap_s':21600,
           'max_open_instances':1,'depends_on':['setup'],'reserve_keys':[],
           'native_operations':[{'operation_class':'physical_sha_trial','max_attempts':3,'wall_cap_s':7200}],
           'remote_mutation_operations':[]}],
        'attempt_roles':['baseline_pilot','confirmed_winner','baseline_repeat'],
        'single_native_job':True,'cpu_ids':list(range(8)),'tool_threads':8,
        'baseline_failure_stops_comparison':True,'physical_pilot_is_attempt_one':True}
    raw=(json.dumps(envelope,sort_keys=True,indent=2)+'\n').encode()
    (cfg/'budget.json').write_bytes(raw);sha=hashlib.sha256(raw).hexdigest()
    shutil.copyfile(MAIN.parent/'R8/control/owner_r8/taskpack/config/resource_policy.json',cfg/'resource_policy.json')
    base=target/'src/genus_random'
    for name in ('resource_gate','resource_sampler'):
        p=base/(name+'.py');s=p.read_text();s=s.replace('FIXED_PROTOCOLS = {', 'FIXED_PROTOCOLS = {'+repr(PROTOCOL)+', ',1);p.write_text(s)
    p=base/'native_admission.py';s=p.read_text()
    s=s.replace('FIXED_OWNER_POLICIES = {','FIXED_OWNER_POLICIES = {\n    '+repr(PROTOCOL)+': '+repr(sha)+',',1)
    s=s.replace("kind = context.get('operation_class')\n    if kind", "kind = context.get('operation_class')\n    if kind == 'physical_trial' and context['owner_protocol_id'] != "+repr(PROTOCOL)+":\n        raise AdmissionDenied('Physical trial requires exact independent physical envelope')\n    if kind",1)
    s=s.replace("{'synthesis','proof','r9_trial','input_deployment'}","{'synthesis','proof','r9_trial','physical_trial','input_deployment'}")
    s=s.replace("'r9_trial':3000,'r9_proof_fixture':900}","'r9_trial':3000,'r9_proof_fixture':900,'physical_trial':7200}")
    s=s.replace("expected_kind = 'trial' if kind == 'r9_trial'", "expected_kind = 'physical_trial' if kind == 'physical_trial' else 'trial' if kind == 'r9_trial'")
    s=s.replace("{'synthesis', 'proof', 'r9_trial'}","{'synthesis', 'proof', 'r9_trial', 'physical_trial'}")
    s=s.replace("'r9_trial','r9_proof_fixture','model_load_probe'","'r9_trial','physical_trial','r9_proof_fixture','model_load_probe'")
    p.write_text(s)
    p=base/'closure_budget.py';s=p.read_text().replace("NATIVE_ROLES = {","NATIVE_ROLES = {'physical_sha_trial':'fixed_validation', ",1).replace('TRIALS = {','TRIALS = {"physical_sha_trial", ',1);p.write_text(s)
    p=base/'remote.py';s=p.read_text().replace("'.hex','.mem'}","'.hex','.mem','.def','.sdf','.spef','.db','.tcllist','.json.gz'}")
    # Explicit physical artifact transfer bound, still inside the trial clock.
    s=s.replace('256*1024*1024','1024*1024*1024').replace('512*1024*1024','2048*1024*1024')
    s=s.replace('bounded 256-MiB','bounded 1-GiB');p.write_text(s)
    (target/'ORIGIN.json').write_text(json.dumps({'schema':'physical_versioned_runtime_origin_v1','sources':refs,
        'changes':['new exact physical envelope/protocol','physical trial class and7200-second cap',
                   'physical artifacts and explicit transfer bounds'],
        'unchanged_rules':'same CPU0-7, host, UID, resource policy, shared existing lock, fresh checks, terminal reconciliation'},indent=2)+'\n')
    proof=ROOT/'proof';proof.mkdir(exist_ok=True)
    for name in ('preservation_merge.py','technology.py'):
        shutil.copyfile(MAIN/'native/scientific'/name,proof/name)
    shutil.copyfile(MAIN.parent/'R8/flow/prove_sha_state_mapping.do',proof/'prove_template.do')
    (proof/'__init__.py').write_text('')
    print('Versioned local runtime and proof implementation created; no native operation.')

if __name__=='__main__':main()
