"""Read-only observation of the original or explicitly amended controller."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

checkout = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
root = checkout/'AUTO_VLSI_MAIN_20261104_01'
package = checkout/'budget_amendment_8h_R1'
sys.path.insert(0, str(checkout))
from auto_vlsi.common import read_json
from auto_vlsi.runtime import group_members, same_process
from auto_vlsi.state import BoundedExecutionClock
os.sched_setaffinity(0, {10, 11, 12, 13})
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
dispatch_path = checkout/'main_resident_dispatch_8h.json'
if not dispatch_path.exists():
    dispatch_path = checkout/'main_resident_dispatch.json'
dispatch = read_json(dispatch_path)
live = same_process(dispatch['controller'])
if live:
    try:
        live = (Path('/proc')/str(dispatch['controller']['pid'])/'stat').read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    except FileNotFoundError:
        live = False
db = sqlite3.connect((root/'campaign.sqlite3').as_uri()+'?mode=ro', uri=True)
db.row_factory = sqlite3.Row
try:
    meta = {r['key']: json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
    trials = []
    for row in db.execute('SELECT * FROM trials ORDER BY trial_id'):
        request = json.loads(row['specification'])
        item = {'trial_id': row['trial_id'], 'state': row['state'],
            'forward_id': request['forward_id'], 'inverse_id': request['inverse_id'], 'recipe': request['recipe']}
        if row['acceptance']:
            accepted = json.loads(row['acceptance'])
            item.update(disposition=accepted['disposition'], accepted_elapsed_s=accepted.get('accepted_elapsed_s'))
            record = read_json(root/accepted['validation']['path'])['record']
            item.update(area_decimal=record['measurement'].get('area_decimal'),
                setup_wns_ps=record['measurement'].get('setup_wns_ps'),
                c1_status=record['proofs']['c1']['status'], c2_status=record['proofs']['c2']['status'])
            item['validation_reasons']=record.get('validation_reasons',[])
            for kind in ('c1','c2'):
                proof=record['proofs'][kind]
                if proof['status'] not in ('PASS_PROVEN','PASS_IDENTITY'):
                    for reference in proof.get('certificate_refs',[]):
                        path=(root/reference).resolve()
                        if path.is_relative_to(root) and path.is_file():
                            certificate=read_json(path)
                            item[kind+'_reasons']=certificate.get('reasons',[])
        trials.append(item)
    events = [dict(r) for r in db.execute('SELECT sequence,kind,elapsed_s FROM events ORDER BY sequence DESC LIMIT 5')]
finally:
    db.close()
stages = []
for path in sorted((root/'stages').glob('*/specification.json')):
    directory = path.parent
    if (directory/'receipt.json').exists():
        continue
    child = read_json(directory/'child.json') if (directory/'child.json').exists() else None
    stages.append({'stage_id': directory.name, 'owned_members': group_members(child['leader']['pgid']) if child else [],
        'stdout_tail': (directory/'stdout.log').read_text(errors='replace')[-1200:] if (directory/'stdout.log').exists() else None,
        'supervisor_tail': (directory/'supervisor.log').read_text(errors='replace')[-1200:] if (directory/'supervisor.log').exists() else None})
result = {'observed_utc': time.time(), 'controller_live': live, 'dispatch': dispatch,
    'metadata': meta, 'elapsed_s': BoundedExecutionClock(meta['clock']).elapsed(), 'trials': trials,
    'latest_events': events, 'active_stages': stages,
    'status': read_json(root/'status.json') if (root/'status.json').exists() else None,
    'controller_log_tail': Path(dispatch['log']).read_text(errors='replace')[-3000:]}
if '--failures' in sys.argv:
    failures=[]
    for path in sorted((root/'stages').glob('*/receipt.json')):
        receipt=read_json(path)
        if receipt['state']!='SUCCEEDED':
            details={key:receipt.get(key) for key in ('stage_id','state','exit_code','diagnostics','service_wall_s','native_process_wall_s')}
            reference=receipt.get('stdout')
            if reference and Path(reference['path']).resolve().is_relative_to(root):
                details.update(stdout=reference,stdout_tail=Path(reference['path']).read_text(errors='replace')[-6000:])
            failures.append(details)
    result['failed_stage_details']=failures[-5:]
if package.exists():
    result['amendment_files'] = sorted(p.name for p in package.iterdir())
    for name in ('software_tests.log', 'native_entry_recheck.log', 'controller_failure.json'):
        if (package/name).exists():
            result[name] = (package/name).read_text(errors='replace')[-2000:]
if (root/'sealed_result.json').exists():
    sealed = read_json(root/'sealed_result.json')
    result['sealed_result'] = {k: sealed[k] for k in ('campaign_status', 'main_target', 'baseline_trial_id', 'winner_trial_id', 'exact_gain_percent')}
workflow_dispatch=checkout/'scoped_workflow_dispatch.json'
if workflow_dispatch.exists():
    workflow=read_json(workflow_dispatch)
    workflow_root=Path(workflow['workflow_root'])
    result['scoped_workflow']={'dispatch':workflow,'controller_identity_live':same_process(workflow['controller']),
        'status':read_json(workflow_root/'status.json') if (workflow_root/'status.json').exists() else None,
        'log_tail':Path(workflow['log']).read_text(errors='replace')[-1500:]}
print(json.dumps(result, sort_keys=True))
