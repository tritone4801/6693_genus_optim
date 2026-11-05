"""Compact read-only entry/integration observation outside frozen runtime code."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected frozen checkout observation root')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
def read(path): return json.loads(path.read_bytes())
def reference(path):
    raw=path.read_bytes()
    return {'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
result={'root':str(root),'qualification_result':None,'frozen_protocol':None,'contexts':[]}
for name,key in (('qualification_result.json','qualification_result'),('frozen_protocol/protocol.json','frozen_protocol')):
    path=root/name
    if path.is_file():
        result[key]={'reference':reference(path),'status':read(path).get('status',read(path).get('configuration_state'))}
contexts=[root/'qualification_checks',root/'qualification']
if (root/'main_resident_dispatch.json').is_file():
    selected=Path(read(root/'main_resident_dispatch.json')['campaign_root']).resolve()
    if not selected.is_relative_to(root): raise RuntimeError('Main observation escaped its checkout')
    contexts.append(selected)
for context in contexts:
    database=context/'campaign.sqlite3'
    if not database.is_file(): continue
    db=sqlite3.connect(database.as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        metadata={r['key']:json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
        trials=[]
        for row in db.execute('SELECT * FROM trials ORDER BY trial_id'):
            accepted=json.loads(row['acceptance']) if row['acceptance'] else {}
            item={'trial_id':row['trial_id'],'state':row['state'],'disposition':accepted.get('disposition')}
            if accepted.get('validation'):
                path=(context/accepted['validation']['path']).resolve()
                if not path.is_relative_to(context): raise RuntimeError('Validation escaped its context')
                validation=read(path)
                record=validation['record']
                item.update(reasons=validation.get('reasons',record.get('validation_reasons')),
                    area_decimal=record.get('measurement',{}).get('area_decimal'),
                    setup_wns_ps=record.get('measurement',{}).get('setup_wns_ps'),
                    c1_status=record.get('proofs',{}).get('c1',{}).get('status'),
                    c2_status=record.get('proofs',{}).get('c2',{}).get('status'))
            trials.append(item)
        status=read(context/'status.json') if (context/'status.json').is_file() else {}
        stage_id=status.get('stage_id') if status.get('state')=='STAGE_RUNNING' else None
        tail=None
        if stage_id:
            stage=(context/'stages'/stage_id).resolve()
            if not stage.is_relative_to(context/'stages'): raise RuntimeError('Observed stage escaped its context')
            if (stage/'stdout.log').is_file(): tail=(stage/'stdout.log').read_text(errors='replace')[-1800:]
        result['contexts'].append({'root':str(context),'context_kind':metadata['context_kind'],
            'sealed':metadata['sealed'],'campaign_id':metadata['campaign_id'],'trials':trials,
            'status':{k:status.get(k) for k in ('state','current_state','elapsed_s','remaining_s','stage_id','pending_stage')},
            'active_stdout_tail':tail,
            'latest_event':dict(db.execute('SELECT sequence,kind,elapsed_s FROM events ORDER BY sequence DESC LIMIT 1').fetchone())})
    finally:
        db.close()
print(json.dumps(result,sort_keys=True))
