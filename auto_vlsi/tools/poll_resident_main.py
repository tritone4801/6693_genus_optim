"""Compact read-only observation of one resident main campaign."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

parent=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
checkout=(parent/sys.argv[1]).resolve()
if checkout.parent!=parent or not checkout.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected frozen checkout')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
sys.path.insert(0,str(checkout))
from auto_vlsi.common import read_json
from auto_vlsi.runtime import group_members,same_process
from auto_vlsi.state import CampaignClock
dispatch=read_json(checkout/'main_resident_dispatch.json')
root=Path(dispatch['campaign_root']).resolve()
if not root.is_relative_to(checkout):
    raise RuntimeError('Main observation escaped its frozen checkout')
result={'schema_version':'auto_vlsi.resident_main_observation.v1','observed_utc':time.time(),'dispatch':dispatch,
        'controller_identity_live':same_process(dispatch['controller']),'metadata':None,'status':None,'stages':[]}
if result['controller_identity_live']:
    try:
        state=(Path('/proc')/str(dispatch['controller']['pid'])/'stat').read_text().rsplit(')',1)[1].split()[0]
        result['controller_process_state']=state
        result['controller_identity_live']=state!='Z'
    except FileNotFoundError:
        result['controller_identity_live']=False
if (root/'campaign.sqlite3').is_file():
    db=sqlite3.connect((root/'campaign.sqlite3').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        metadata={r['key']:json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
        result['metadata']=metadata
        if metadata.get('clock'):
            result['utc_elapsed_s']=time.time()-metadata['clock']['started_utc']
            try: result['conservative_elapsed_s']=CampaignClock(metadata['clock']).elapsed()
            except ValueError as error: result['clock_continuity_error']=str(error)
        result['trials']=[{'trial_id':r['trial_id'],'state':r['state'],'acceptance':json.loads(r['acceptance']) if r['acceptance'] else None} for r in db.execute('SELECT * FROM trials ORDER BY trial_id')]
        result['latest_events']=[dict(r) for r in db.execute('SELECT sequence,kind,elapsed_s FROM events ORDER BY sequence DESC LIMIT 5')]
    finally:
        db.close()
if (root/'status.json').is_file(): result['status']=read_json(root/'status.json')
for p in sorted((root/'stages').glob('*/specification.json')):
    directory=p.parent
    receipt=read_json(directory/'receipt.json') if (directory/'receipt.json').is_file() else None
    child=read_json(directory/'child.json') if (directory/'child.json').is_file() else None
    members=group_members(child['leader']['pgid']) if child else []
    row={'stage_id':directory.name,'state':receipt['state'] if receipt else 'PENDING_OR_RUNNING','members':members}
    if receipt: row.update(service_wall_s=receipt['service_wall_s'],memory_peak_sampled_rss_sum_bytes=receipt['memory_peak_sampled_rss_sum_bytes'])
    if not receipt:
        row['stdout_tail']=(directory/'stdout.log').read_text(errors='replace')[-2000:] if (directory/'stdout.log').is_file() else None
        row['supervisor_tail']=(directory/'supervisor.log').read_text(errors='replace')[-1000:] if (directory/'supervisor.log').is_file() else None
    result['stages'].append(row)
if (root/'sealed_result.json').is_file():
    sealed=read_json(root/'sealed_result.json')
    result['sealed_result']={k:sealed[k] for k in ('campaign_status','main_target','baseline_trial_id','winner_trial_id','exact_gain_percent')}
result['controller_log_tail']=Path(dispatch['log']).read_text(errors='replace')[-2000:]
print(json.dumps(result,sort_keys=True))
