"""Independent replay of the five fresh main baselines before physical input use."""
from pathlib import Path
import json
import os
import sys

ROOT=Path(__file__).resolve().parent.parent
from control_runtime import config as physical_config
sys.path.insert(0,str(ROOT))
from native.identity import file_ref
from native.adapter import consume_trial
from protocol import completion
from tools.r9_campaign import validate_history,_baseline_lock

def load(path):return json.loads(Path(path).read_bytes())


def require_current_main(contract_path,lock_path,receipts_path,ledger_path,trial_control):
    if os.environ.get('R9_EXECUTION_PROFILE')!='r9_2':raise ValueError('Explicit r9_2 main profile required')
    expected={'contract':ROOT/'control/frozen/r9_2_epoch1/contract.json',
              'lock':ROOT/'control/r9_2_epoch1/selections/baseline_lock.json',
              'receipts':ROOT/'results/r9_2_epoch1/trials','control':ROOT/'control/r9_2_epoch1/trials'}
    for name,value in [('contract',contract_path),('lock',lock_path),('receipts',receipts_path),('control',trial_control)]:
        if Path(value).resolve()!=expected[name].resolve():raise ValueError('Wrong R9.2 main source: '+name)
    if Path(ledger_path).read_bytes()!=(ROOT/'results/r9_2_epoch1/lifecycle.jsonl').read_bytes():
        raise ValueError('R9.2 lifecycle snapshot differs from actual main history')
    contract=load(contract_path)
    if (contract.get('execution_profile')!='r9_2' or contract.get('owner_id')!='R9_2_EPOCH1'
        or contract.get('epoch_id')!='r9_2_epoch1' or contract.get('synthetic') is not False):
        raise ValueError('Current nonsynthetic R9.2 contract required')
    return contract

def selected_baseline(contract_path,lock_path,receipts_path,ledger_path,trial_control):
    contract=require_current_main(contract_path,lock_path,receipts_path,ledger_path,trial_control);lock=load(lock_path)
    if (lock.get('schema')!='r9_1_selection_sidecar_v1' or lock.get('kind')!='baseline_lock'
        or lock['contract_sha256']!=file_ref(contract_path)['sha256'] or lock['owner_id']!=contract['owner_id']):
        raise ValueError('Baseline lock is not bound to this actual main contract')
    receipts=[load(p) for p in Path(receipts_path).glob('*.json')]
    receipts=[r for r in receipts if r['native']['phase'] in ('qualification','baseline')]
    receipts.sort(key=lambda r:(r['native']['started_at'],r['run_id']))
    ops={r['native']['operation_id'] for r in receipts}
    events=[json.loads(s) for s in Path(ledger_path).read_text().splitlines() if s.strip()]
    events=[r for r in events if r['operation_id'] in ops]
    rows=validate_history(contract,receipts,events,ROOT)
    if rows is None:raise ValueError('Main baseline operation still unresolved')
    q=[r for r in rows if r['phase']=='qualification']
    if len(q)!=len(contract['qualification_fixtures']) or any(r['status']!='diagnostic_expected_result' for r in q):
        raise ValueError('Main qualification is incomplete')
    b=[r for r in rows if r['phase']=='baseline']
    if len(b)!=5 or [r['candidate']['recipe_id'] for r in b[:3]]!=['MMM','MME','HHE']:
        raise ValueError('Exactly five fresh MMM/MME/HHE plus selected two repeats required')
    if any(r['candidate']['variant_id']!='original' for r in b):raise ValueError('Original RTL baseline required')
    if any(r['status'] not in ('valid_feasible','valid_infeasible') for r in b[:3]):
        raise ValueError('All three original controls require qualified completed measurements')
    expected=_baseline_lock(rows,lock['value']['locked_at'])
    if lock['value']!=expected:raise ValueError('Selected baseline is not strongest qualified control')
    chosen=[r for r in b if r['candidate']['recipe_id']==expected['recipe_id']]
    if len(chosen)!=3 or any(r['status']!='valid_feasible' for r in chosen):raise ValueError('Selected three baselines must all pass')
    if max(r['native']['ended_at'] for r in b[:3])>expected['locked_at'] or any(r['native']['started_at']<expected['locked_at'] for r in b[3:]):
        raise ValueError('Baseline lock timing differs')
    # Replay actual raw proof, tables and process receipts, not a stored Boolean.
    for receipt in receipts:
        control=Path(trial_control)/receipt['run_id']
        consume_trial(load(control/'execution.json'),load(control/'job.json'),ROOT/'runs/remote_control'/receipt['native']['operation_id'])
    best=min(chosen,key=lambda r:(r['area_library_area'],r['run_id']))
    receipt=next(r for r in receipts if r['run_id']==best['run_id'])
    files=completion.artifact_files(receipt['native']['artifacts'],ROOT)
    return {'receipt':receipt,'row':best,'files':files,'contract':contract,'baseline_lock':expected,
            'source_receipt_path':Path(receipts_path)/(receipt['run_id']+'.json')}

def confirmed_winner(contract_path,selections_path,receipts_path,ledger_path,owner_path,trial_control):
    contract=require_current_main(contract_path,Path(selections_path)/'baseline_lock.json',receipts_path,ledger_path,trial_control);ref=file_ref(contract_path)
    if Path(owner_path).resolve()!=ROOT/'results/r9_2_epoch1/completion_owner.json':
        raise ValueError('Actual R9.2 completion owner required for physical winner')
    published=load(ROOT/'results/r9_2_epoch1/completion.json')
    if published.get('winner_confirmed') is not True or published.get('status') not in {'complete_target_met','complete_below_target'}:
        raise ValueError('Published R9.2 winner confirmation is missing')
    for name in ('baseline_lock','branch_decision','winner_lock'):
        path=Path(selections_path)/(name+'.json')
        if not path.exists():continue
        sidecar=load(path)
        if (sidecar.get('schema')!='r9_1_selection_sidecar_v1' or sidecar.get('kind')!=name
            or sidecar.get('contract_sha256')!=ref['sha256'] or sidecar.get('owner_id')!=contract['owner_id']
            or contract.get(name) is not None):raise ValueError('Main winner selection identity differs')
        contract[name]=sidecar['value']
    receipts=[load(p) for p in Path(receipts_path).glob('*.json')]
    events=[json.loads(s) for s in Path(ledger_path).read_text().splitlines() if s.strip()]
    result=completion.evaluate_campaign(contract,receipts,events,load(owner_path),ROOT)
    if result.get('winner_confirmed') is not True or not result.get('status','').startswith('complete_'):
        raise ValueError('Main winner is not fully confirmed')
    candidate=contract['winner_lock']['candidate']
    choices=[r for r in receipts if r['native']['phase']=='confirmation' and r['candidate']==candidate]
    if len(choices)!=3:raise ValueError('Three fresh winner confirmations required')
    for receipt in choices:
        control=Path(trial_control)/receipt['run_id']
        consume_trial(load(control/'execution.json'),load(control/'job.json'),ROOT/'runs/remote_control'/receipt['native']['operation_id'])
    receipt=min(choices,key=lambda r:(r['measurement']['area_library_area'],r['run_id']))
    return {'receipt':receipt,'files':completion.artifact_files(receipt['native']['artifacts'],ROOT),
            'source_receipt_path':Path(receipts_path)/(receipt['run_id']+'.json')}
