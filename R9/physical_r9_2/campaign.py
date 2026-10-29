"""Serial independent physical campaign. Run only after explicit quiescent handoff.

The keeper is separate and non-restartable. This controller preserves every
attempt, stops on failures, and cannot create a fourth attempt or reset clocks.
"""
from pathlib import Path
import argparse
import json
import sys
import time
from identity import canonical,file_ref

ROOT=Path(__file__).resolve().parent

def load(p):return json.loads(Path(p).read_bytes())

def unresolved_budget(budget):
    events=budget.events()
    admitted={e['operation_id'] for e in events if e.get('event') in ('native_admitted','mutation_admitted')}
    terminal={e['operation_id'] for e in events if e.get('event') in ('native_terminal','mutation_terminal') and e.get('terminal') is True}
    return sorted(admitted-terminal)

def reporting_projection(status,receipts,keeper,*,final=False,disposition=None):
    """Read-only derivation of independent physical costs and actual measurements."""
    destination=ROOT.parent/'results/r9_2_epoch1/physical';destination.mkdir(parents=True,exist_ok=True)
    now=time.time();ended=keeper.get('ended_utc',now)
    binding=load(ROOT/'control/owner/binding.json')
    contract_path=(ROOT.parent/binding['contract']['path']).resolve()
    cost={'schema':'r9_physical_cost_projection_v1','status':status,'cost_final':final,'synthetic':False,
      'complete_wall_s':ended-keeper['started_utc'] if final else None,
      'observed_partial_wall_s':max(0,ended-keeper['started_utc']),'budget_scope':'independent physical21600s; not main owner',
      'source_refs':{'keeper_return':file_ref(ROOT/'control/owner/keeper_return.json') if final else None,
                     'physical_contract':file_ref(contract_path),
                     'final_disposition':file_ref(disposition) if disposition else None,
                     'attempts':[file_ref(p) for p in sorted((ROOT/'results/trials').glob('*.json'))]},
      'attempts':len(receipts),'attempt_wall_s':[r.get('complete_wall_s') for r in receipts],
      'native_wall_s':[r.get('native_wall_s') for r in receipts],
      'native_cpu_s':[r.get('native_cpu_s') for r in receipts]}
    (destination/'cost.json').write_bytes(canonical(cost))
    actual={'schema':'r9_physical_result_projection_v1','status':status,'cost_final':final,'synthetic':False,
      'source_refs':cost['source_refs'],'attempts':[{
       'run_id':r['run_id'],'role':r['role'],'qualified':r.get('qualified') is True,
       'main':r.get('main'),'synthetic':r.get('synthetic',False),'raw_replay_validated':r.get('raw_replay_validated') is True,
       'execution_status':r.get('execution_status'),'diagnostics':r.get('admission',{}).get('diagnostics',r.get('error')),
       'measurement':r.get('admission',{}).get('measurement'),'final_proof':r.get('admission',{}).get('final_proof'),
       'raw_evidence':r.get('admission',{}).get('native_evidence')} for r in receipts],
       'uses_synthesis_area_as_postroute':False,'signoff_claim':False}
    (destination/'postroute.json').write_bytes(canonical(actual))
    return cost,actual

def next_intent(contract,receipts,remaining,pending=False):
    if pending:return {'action':'reconcile','reason':'existing exact operation unresolved'}
    if len(receipts)>3:raise ValueError('Physical attempt count exceeded')
    expected=[r['role'] for r in contract['attempts']]
    if expected not in (['baseline_pilot'],['baseline_pilot','confirmed_winner','baseline_repeat']):raise ValueError('Physical schedule changed')
    for index,receipt in enumerate(receipts):
        if index>=len(expected) or receipt['role']!=expected[index]:raise ValueError('Physical attempt order changed')
        if receipt.get('terminal') is not True or receipt.get('cost_final') is not True:return {'action':'reconcile','reason':'terminal cost not settled'}
        if receipt.get('qualified') is not True:return {'action':'close','status':'physical_unqualified','reason':'retained failure stops comparison; no retry'}
    if len(receipts)==len(expected):return {'action':'close','status':'comparison_complete' if len(expected)==3 else 'baseline_qualified_only','reason':'all predeclared attempts terminal'}
    if remaining<=1860:return {'action':'close','status':'physical_incomplete_budget','reason':'execution,cleanup and600s owner reserve unavailable'}
    return {'action':'run','index':len(receipts),'role':expected[len(receipts)],'trial_cap_s':min(7200,remaining-600)}

def verify_sources(contract):
    for ref in contract['producer_sources']:
        p=(ROOT.parent/ref['path']).resolve()
        if not p.is_relative_to(ROOT):raise ValueError('Producer reference escapes physical root')
        actual=file_ref(p)
        if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Frozen physical producer changed: '+ref['path'])
    for row in contract['attempts']:
        from payload import verify_bundle
        verify_bundle(row['bundle_directory'],row)
        for name in ('plan','environment','request','main_replay_inputs','layout_basis'):
            ref=row[name];actual=file_ref(ref['path'])
            if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Frozen physical input changed')

def run(contract_path):
    if sys.platform!='linux':raise ValueError('Existing WSL control plane required')
    sys.path.insert(0,str(ROOT/'runtime/src'))
    from genus_random.closure_budget import ClosureBudget
    from genus_random.ledger import atomic_json,FileLock
    from control_runtime.config import OWNER
    from control_runtime.owner import owner_window,verify_binding
    from control_runtime.mutation import setup
    import execute
    contract=load(contract_path);verify_sources(contract);budget=ClosureBudget(OWNER);binding=verify_binding(budget)
    if binding['contract']['sha256']!=file_ref(contract_path)['sha256']:raise ValueError('Owner contract mismatch')
    with FileLock(ROOT/'control/.campaign.lock'):
        if (OWNER/'keeper_return.json').exists():
            receipts=[load(p) for p in sorted((ROOT/'results/trials').glob('*.json'))]
            intent=next_intent(contract,receipts,0,bool(unresolved_budget(budget)) or (ROOT/'control/pending_operation.json').exists())
            if intent['action']=='reconcile':return intent
            atomic_json(ROOT/'control/closure_pending.json',intent)
            return finalize()
        phases=budget.phases()
        if phases.get('setup',{}).get('status')=='active':
            outcome=setup()
            if outcome['status']!='complete':
                atomic_json(ROOT/'control/closure_pending.json',{'action':'close','status':'physical_setup_blocked','reason':'Actual bounded setup did not qualify'})
                atomic_json(OWNER/'close_keeper.json',{'reason':'physical_setup_blocked','at':time.time()})
                return outcome
        if 'P' not in budget.phases():budget.start('P')
        while True:
            verify_sources(contract);window=owner_window(budget)
            receipts=[load(p) for p in sorted((ROOT/'results/trials').glob('*.json'))]
            reporting_projection('active',receipts,window['identity'])
            intent=next_intent(contract,receipts,window['remaining_s'],bool(unresolved_budget(budget)) or (ROOT/'control/pending_operation.json').exists())
            atomic_json(ROOT/'control/next_intent.json',intent)
            if intent['action']=='reconcile':return intent
            if intent['action']=='close':
                if budget.phases()['P']['status']=='active':budget.finish('P','complete' if intent['status'] in ('comparison_complete','baseline_qualified_only') else 'partial',{'physical_status':intent['status']})
                atomic_json(OWNER/'close_keeper.json',{'reason':intent['status'],'at':time.time()})
                # Final disposition is created only after keeper proves closure.
                atomic_json(ROOT/'control/closure_pending.json',intent)
                return intent
            row=contract['attempts'][intent['index']]
            run_id='physical_r9_2_%02d_%s'%(intent['index']+1,intent['role'])
            try:
                execute.run(row['bundle_directory'],row['environment']['path'],contract_path,OWNER/'deploy_context.json',run_id)
            except Exception as error:
                atomic_json(ROOT/'control/controller_error.json',{'run_id':run_id,'error':str(error),'at':time.time()})
                if (ROOT/'control/pending_operation.json').exists():
                    return {'action':'reconcile','run_id':run_id,'reason':'exact native handle pending; no new attempt'}
                if not (ROOT/'results/trials'/(run_id+'.json')).exists():
                    raise

def finalize():
    """Offline closure after keeper return; never claim a pending process closed."""
    from control_runtime.config import OWNER
    from genus_random.closure_budget import ClosureBudget
    result=load(OWNER/'keeper_return.json');intent=load(ROOT/'control/closure_pending.json')
    budget=ClosureBudget(OWNER)
    events=budget.events()
    admitted={e['operation_id'] for e in events if e.get('event') in ('native_admitted','mutation_admitted')}
    terminal={e['operation_id'] for e in events if e.get('event') in ('native_terminal','mutation_terminal') and e.get('terminal') is True}
    if admitted-terminal:raise ValueError('Physical owner ledger retains unresolved operations')
    if (ROOT/'control/pending_operation.json').exists():raise ValueError('Physical operation still unresolved')
    receipts=[load(p) for p in sorted((ROOT/'results/trials').glob('*.json'))]
    if any(r.get('terminal') is not True or r.get('cost_final') is not True for r in receipts):raise ValueError('Physical costs pending')
    if result.get('status') not in ('closed','complete','partial','budget_exhausted'):raise ValueError('Owner closure not observed')
    value={'terminal':True,'unresolved_operations':[],'status':intent['status'],
      'basis':{'keeper_return':file_ref(OWNER/'keeper_return.json'),'attempts':[file_ref(p) for p in sorted((ROOT/'results/trials').glob('*.json'))],
               'reason':intent['reason']},'postroute_comparison_qualified':intent['status']=='comparison_complete',
      'signoff_claim':False}
    value['complete_owner_wall_s']=result['ended_utc']-result['started_utc']
    if intent['status']=='comparison_complete':
        baseline=min(r['admission']['measurement']['area_library_area'] for r in receipts if r['role'].startswith('baseline'))
        winner=next(r['admission']['measurement']['area_library_area'] for r in receipts if r['role']=='confirmed_winner')
        value['comparison']={'baseline_min_library_area':baseline,'winner_library_area':winner,
           'observed_gain_fraction':(baseline-winner)/baseline,
           'scope':'one winner observation; fixed die/core geometry; TT predictive ASAP7 only'}
    path=ROOT/'final_disposition.json'
    with path.open('xb') as f:f.write(canonical(value))
    reporting_projection(value['status'],receipts,result,final=True,disposition=path)
    return value

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path);p.add_argument('--finalize',action='store_true')
    a=p.parse_args();print(json.dumps(finalize() if a.finalize else run(a.contract)))
