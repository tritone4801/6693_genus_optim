"""Perform only the two declared bounded setup mutations under the active R8 owner."""
import json
from pathlib import Path
from r8_protocol import ROOT,OWNER
from r8_prepare_context import observe,build
from r8_mutation import mutate
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json

def main():
    budget=ClosureBudget(OWNER);budget.active('R8_resources')
    for bootstrap in (True,False):
        tag='bootstrap' if bootstrap else 'deploy'
        kind='workspace_bootstrap' if bootstrap else 'bounded_deployment'
        facts=OWNER/(tag+'_facts.json');context=OWNER/(tag+'_context.json')
        if facts.exists() or context.exists():raise ValueError('Setup identity already consumed; inspect before any continuation')
        atomic_json(facts,observe(OWNER/'managed_roots.json'))
        atomic_json(context,build(facts,OWNER/'allocation.json',OWNER,'R8_resources',kind))
        receipt=mutate(context,OWNER/('bootstrap_manifest.json' if bootstrap else 'deployment_manifest.json'),OWNER,bootstrap=bootstrap)
        print(json.dumps({'step':tag,'status':receipt.get('status'),'terminal':receipt.get('terminal'),
                          'remote_writes':receipt.get('remote_writes')}),flush=True)
        if receipt.get('terminal') is not True or receipt.get('status') not in ('complete','completed','pass'):
            raise ValueError('Setup did not complete; actual receipt retained')
    finished=budget.finish('R8_resources','complete',{'bounded_setup_completed':True,'native_EDA_launches':0})
    print(json.dumps({'setup_phase_terminal':True,'charged_s':finished['charged_s']}),flush=True)

if __name__=='__main__':main()
