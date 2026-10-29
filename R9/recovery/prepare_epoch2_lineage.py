"""Bind the closed original owner and explicit human amendment without changing them."""
import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'tools'),str(root/'runtime/src')]
from native.identity import canonical,file_ref
from tools.r9_completion_inputs import normalized_owner

folder=root/'control/recovery_epoch2'
folder.mkdir(parents=True,exist_ok=True)
def put(name,value):
    p=folder/name
    with p.open('xb') as stream: stream.write(canonical(value))
    return p
def ref(path):
    result=file_ref(path); result['path']=Path(path).resolve().relative_to(root).as_posix()
    return result
contract_path=root/'control/frozen/r9_1_epoch1/contract.json'
contract=json.loads(contract_path.read_bytes())
owner,admitted,terminals=normalized_owner(contract,root/'control/owner_r9_1',require_closed=False)
if owner['status']!='closed' or set(admitted)!=set(terminals) or len(admitted)!=2:
    raise ValueError('Original two operations are not completely closed')
rows=[json.loads(p.read_bytes()) for p in sorted((root/'results/trials').glob('*.json'))]
if len(rows)!=2 or any(r['native']['phase']!='qualification' for r in rows):
    raise ValueError('Recovery is only authorized before any full PPA trial')
old_owner=put('original_owner.json',owner)
receipts=folder/'original_receipts.jsonl'
with receipts.open('xb') as stream:
    for row in rows:stream.write(canonical(row))
life=folder/'original_lifecycle.jsonl'
with life.open('xb') as stream:stream.write((root/'results/lifecycle.jsonl').read_bytes())
disposition=put('original_disposition.json',{'status':'blocked_qualification',
    'owner_id':contract['owner_id'],'epoch_id':contract['epoch_id'],
    'contract_sha256':file_ref(contract_path)['sha256'],
    'reason':'Frozen normal-completion handling rejected the expected exit16 NON-EQ control',
    'native_operations_terminal':True,'full_trials_started':0})
auth=put('authorization.json',{'schema':'r9_1_recovery_authorization_v1',
    'authorized':True,'authorization_source':'direct_user_message',
    'authorization_text':'允许按上述限定继续（推荐）','authorization_record':ref(root/'AUTHORIZATION_R9_EPOCH2.md'),
    'original_epoch_id':'r9_1_epoch1','new_epoch_id':'r9_1_epoch2','extra_qualification_attempts':2,
    'original_deadline_utc':1793244461.6265488,'original_qualification_deadline_utc':1793219261.6265488,
    'full_trial_caps':{'baseline':5,'screen_and_refine':18,'confirmation':4}})
keeper_path=root/'control/owner_r9_1/keeper_identity.json'
keeper=json.loads(keeper_path.read_bytes())
lineage={'schema':'r9_1_recovery_lineage_v1','original_contract':ref(contract_path),
    'original_owner':ref(old_owner),'original_keeper':ref(keeper_path),
    'original_receipts':ref(receipts),'original_lifecycle':ref(life),
    'original_disposition':ref(disposition),'authorization':ref(auth),
    'original_started_at':keeper['started_utc'],'owner_deadline':keeper['deadline_utc'],
    'qualification_deadline':keeper['started_utc']+3600,
    'original_started_monotonic':keeper['started_monotonic'],
    'owner_deadline_monotonic':keeper['deadline_monotonic'],
    'qualification_deadline_monotonic':keeper['started_monotonic']+3600,
    'boot_id':keeper['boot_id'],'prior_qualification_attempts':2,
    'replacement_qualification_attempt_cap':2,'total_qualification_attempt_cap':4,
    'original_epoch_id':'r9_1_epoch1','new_epoch_id':'r9_1_epoch2',
    'full_trial_caps':{'baseline':5,'screen_and_refine':18,'confirmation':4}}
path=put('recovery_lineage.json',lineage)
print(json.dumps({'lineage':str(path),'original_owner_closed':True,'old_Q_attempts':len(rows),
                  'inherited_owner_deadline':lineage['owner_deadline'],
                  'inherited_Q_deadline':lineage['qualification_deadline']}))
