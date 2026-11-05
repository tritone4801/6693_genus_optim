"""Record the user's eight-hour amendment and fence only the existing writer.

Already launched native work retains its original immutable inputs and limits.
The generation fence prevents another admission or acceptance by that writer.
No process is signalled and no stage, protocol, registry, or source is changed.
"""
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

checkout = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
sys.path.insert(0, str(checkout))
from auto_vlsi.common import canonical, file_ref, read_json, write_json
from auto_vlsi.runtime import same_process

os.sched_setaffinity(0, {10, 11, 12, 13})
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
dispatch = read_json(checkout/'main_resident_dispatch.json')
root = checkout/'AUTO_VLSI_MAIN_20261104_01'
if (dispatch['campaign_root'] != str(root) or dispatch['campaign_id'] != 'auto_vlsi_main_20261104_01'
        or not same_process(dispatch['controller'])):
    raise RuntimeError('The exact original controller must still own the intended campaign')
target = root/'budget_amendment_8h_request.json'
if target.exists():
    raise RuntimeError('An amendment request already exists; inspect it instead of repeating the fence')
db = sqlite3.connect(root/'campaign.sqlite3', isolation_level=None, timeout=10)
db.row_factory = sqlite3.Row
db.execute('PRAGMA synchronous=FULL')
db.execute('BEGIN IMMEDIATE')
try:
    meta = {r['key']: json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
    clock = meta['clock']
    if (meta['campaign_id'] != dispatch['campaign_id'] or meta['context_kind'] != 'MAIN'
            or meta['sealed'] or meta['generation'] != 1 or clock['budget_s'] != 18000
            or clock['started_utc'] != 1793846042.588757
            or clock['started_boottime'] != 721577.790280441
            or clock['boot_id'] != '339a6482-7868-4e57-a006-95019d155dd4'):
        raise RuntimeError('Unexpected original campaign clock, state, or writer generation')
    now = time.time()
    elapsed = max(now-clock['started_utc'], time.clock_gettime(time.CLOCK_BOOTTIME)-clock['started_boottime'], clock['last_elapsed_s'])
    request = {'schema_version': 'auto_vlsi.user_budget_amendment_request.v1',
        'authorization': 'Active user goal: 将实验的timebudget改为8h',
        'campaign_id': meta['campaign_id'], 'campaign_root': str(root),
        'original_clock': clock, 'new_budget_s': 28800,
        'new_deadline_utc': clock['started_utc']+28800,
        'original_dispatch': file_ref(checkout/'main_resident_dispatch.json'),
        'original_controller': dispatch['controller'], 'original_protocol': file_ref(root/'protocol.json'),
        'original_context': file_ref(root/'context.json'), 'requested_utc': now, 'elapsed_s': elapsed,
        'writer_generation_before': meta['generation'], 'writer_generation_after': meta['generation']+1,
        'preexisting_stage_specifications': [file_ref(p) for p in sorted((root/'stages').glob('*/specification.json'))],
        'preexisting_acceptance_observations': [file_ref(p) for p in sorted((root/'acceptance').glob('*/*/commit_observation.json'))],
        'clock_restarted': False, 'native_processes_cancelled': False,
        'source_protocol_context_or_registry_modified': False}
    write_json(target, request)
    db.execute("UPDATE metadata SET value=? WHERE key='generation'", (canonical(meta['generation']+1).decode(),))
    cursor = db.execute('INSERT INTO events(kind,elapsed_s,observed_utc,payload) VALUES(?,?,?,?)',
        ('USER_BUDGET_AMENDMENT_REQUESTED', elapsed, now, canonical({'request': file_ref(target)}).decode()))
    db.execute('COMMIT')
    print(json.dumps({'request': file_ref(target), 'fence_event_sequence': cursor.lastrowid,
        'elapsed_s': elapsed, 'new_deadline_utc': request['new_deadline_utc'],
        'current_native_stages_allowed_to_finish': True}, sort_keys=True))
except BaseException:
    if db.in_transaction:
        db.execute('ROLLBACK')
    raise
finally:
    db.close()
