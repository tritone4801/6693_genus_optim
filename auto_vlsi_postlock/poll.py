"""Observe one post-lock phase without changing its parent or clock."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
parent=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
root=(parent/sys.argv[1]).resolve()
phase=sys.argv[2]
if root.parent!=parent or not root.name.startswith('AUTO_VLSI_POSTLOCK_') or phase not in ('confirmation','physical'):
    raise RuntimeError('Unexpected post-lock observation target')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
invocation=json.loads((root/(phase+'_invocation.json')).read_bytes())
sys.path.insert(0,invocation['frozen_checkout'])
from auto_vlsi.runtime import same_process,group_members
dispatch=json.loads((root/(phase+'_dispatch.json')).read_bytes())
context=root/phase
result={'observed_utc':time.time(),'dispatch':dispatch,'controller_identity_live':same_process(dispatch['controller']),
        'status':None,'sealed':None,'stages':[],'completion':None,'failure':None}
for suffix in ('completion','failure'):
    p=root/(phase+'_'+suffix+'.json')
    if p.is_file(): result[suffix]=json.loads(p.read_bytes())
if (context/'status.json').is_file(): result['status']=json.loads((context/'status.json').read_bytes())
if (context/'campaign.sqlite3').is_file():
    db=sqlite3.connect((context/'campaign.sqlite3').as_uri()+'?mode=ro',uri=True)
    try:
        values={k:json.loads(v) for k,v in db.execute('SELECT key,value FROM metadata')}
        result.update(sealed=values['sealed'],clock=values['clock'],context_kind=values['context_kind'])
    finally: db.close()
for p in sorted((context/'stages').glob('*/specification.json')):
    stage=p.parent
    receipt=json.loads((stage/'receipt.json').read_bytes()) if (stage/'receipt.json').is_file() else None
    child=json.loads((stage/'child.json').read_bytes()) if (stage/'child.json').is_file() else None
    members=group_members(child['leader']['pgid']) if child else []
    result['stages'].append({'stage_id':stage.name,'state':receipt['state'] if receipt else 'PENDING_OR_RUNNING',
        'members':members,'wall_s':receipt['service_wall_s'] if receipt else None,
        'stdout_tail':(stage/'stdout.log').read_text(errors='replace')[-1500:] if not receipt and (stage/'stdout.log').is_file() else None})
result['controller_log_tail']=(root/(phase+'_controller.log')).read_text(errors='replace')[-2500:]
print(json.dumps(result,sort_keys=True))
