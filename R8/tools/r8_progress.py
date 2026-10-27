"""Bounded progress view from actual declared R8 requests; no workload mutation."""
from pathlib import Path
import argparse,json,sys
from r8_protocol import ROOT,OWNER,NATIVE_ROOT
sys.path.insert(0,str(ROOT/'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.remote import SSHTransport

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--remote',action='store_true');parser.add_argument('--compact',action='store_true');args=parser.parse_args()
    budget=ClosureBudget(OWNER)
    phases=budget.phases()
    result={'phases':{k:{f:v.get(f) for f in ('status','charged_s','native_pending_count')} for k,v in phases.items()}}
    pending=[]
    for request in sorted((ROOT/'runs/remote_control').glob('*/native_request.json')):
        execution=request.parent/'execution.json'
        value=json.loads(execution.read_bytes()) if execution.exists() else {}
        if value.get('terminal') is not True:
            native=json.loads(request.read_bytes())
            if native['operation_id']!=request.parent.name or not request.parent.name.startswith('r8_'):
                raise ValueError('Request identity differs')
            pending.append(request.parent.name)
    result['pending_native_operations']=pending
    if args.remote and pending:
        source='''import json,sys
from pathlib import Path
out=[]
for name in json.loads(sys.argv[2]):
 p=Path(sys.argv[1])/'operations'/name;r={'operation':name}
 if (p/'state.json').is_file():
  s=json.loads((p/'state.json').read_bytes())
  r['state']={k:s.get(k) for k in ('status','started_utc','ended_utc','elapsed_seconds','returncode')}
 for name in ('stdout.log','stderr.log'):
  f=p/name
  if f.is_file():
   with f.open('rb') as stream:
    stream.seek(max(0,f.stat().st_size-1200));r[name]=stream.read(1200).decode('utf-8',errors='replace')
 out.append(r)
print(json.dumps(out))
'''
        result['live']=json.loads(SSHTransport()._python(source,NATIVE_ROOT,json.dumps(pending),timeout=20))
    summary=ROOT/'results/r8_campaign/summary.json'
    if summary.exists():
        s=json.loads(summary.read_bytes());result['campaign_status']=s['status']
        result['methods']={k:{f:v.get(f) for f in ('status','random_attempts','stop_reason','confirmed_selection')} for k,v in s['methods'].items()}
    if args.compact:
        result['phases']={k:v['status'] for k,v in result['phases'].items()}
        for row in result.get('live',[]):
            if 'stdout.log' in row:row['stdout_tail']=row.pop('stdout.log')[-500:]
            if 'stderr.log' in row:row['stderr_tail']=row.pop('stderr.log')[-200:]
        if summary.exists():
            result['methods']={}
            for k,v in s['methods'].items():
                rows=v.get('controls',[])+v.get('random_trials',[])
                if v.get('confirmation_attempt'):rows=rows+[v['confirmation_attempt']]
                areas=[r['area_library_area'] for r in rows if r.get('eligible')]
                result['methods'][k]={'status':v['status'],'completed_records':len(rows),
                    'proposals':len(v.get('random_trials',[])),
                    'best_observed_area':min(areas) if areas else None,
                    'confirmed_area':(v.get('confirmed_selection') or {}).get('area_library_area'),
                    'last_result':{f:rows[-1].get(f) for f in ('run_id','area_library_area','eligible','classification','complete_wall_s','cumulative_search_elapsed_s')} if rows else None}
    print(json.dumps(result))

if __name__=='__main__':main()
