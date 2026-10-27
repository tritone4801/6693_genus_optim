"""Continue the finite authorized campaign only after the existing HME returns."""
import hashlib,json,time
from pathlib import Path
from r8_protocol import ROOT,OWNER
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
import r8_campaign

def main():
    budget=ClosureBudget(OWNER)
    phase=budget.active('R8_HME')
    path=ROOT/'results/trials/r8_fixed_HME.json'
    while time.time()<phase['original_deadline_utc']:
        ends=[x for x in budget.events() if x.get('event')=='native_terminal' and x.get('operation_id')=='r8_fixed_HME']
        if ends and ends[-1].get('terminal') is True and path.exists():break
        time.sleep(2)
    else:raise ValueError('Original HME deadline reached without a terminal result; do not continue')
    result=json.loads(path.read_bytes())
    passed=result.get('terminal') is True and result.get('evidence_status')=='valid' and result.get('preservation_status')=='pass'
    end=budget.finish('R8_HME','complete' if passed else 'incomplete',
                      {'result':str(path),'ppa_feasible':result.get('ppa_feasible'),'valid_and_LEC_pass':passed})
    print(json.dumps({'HME':result.get('execution_status'),'area_library_area':result.get('area_library_area'),
                      'phase_charged_s':end['charged_s'],'continuing':passed}),flush=True)
    if not passed:raise ValueError('HME did not establish valid complete evidence; inspect retained result')
    snapshot={}
    for relative in ('tools/r8_campaign.py','src/genus_random/r8_bo.py','config/r8_campaign.json'):
        raw=(ROOT/relative).read_bytes()
        snapshot[relative]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    atomic_json(ROOT/'control/campaign_source_snapshot.json',{'created_utc':time.time(),'sources':snapshot})
    output=r8_campaign.run(ROOT/'config/r8_campaign.json',OWNER,OWNER/'deploy_context.json',
                            ROOT/'control/trial_preparation/preparation.json')
    print(json.dumps({'campaign_status':output['status'],'summary':str(ROOT/'results/r8_campaign/summary.json')}),flush=True)
    return 0 if output['status']=='complete' else 2

if __name__=='__main__':raise SystemExit(main())
