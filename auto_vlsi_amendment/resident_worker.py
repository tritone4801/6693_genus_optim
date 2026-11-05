"""Resume the same database, cold start, action history, and eight-hour clock."""
import json
from pathlib import Path
import sys
import traceback
import runtime_patch
if not runtime_patch.APPLIED:
    raise RuntimeError('The content-bound budget runtime was not installed at startup')
from auto_vlsi.common import file_ref, read_json, write_json
from auto_vlsi.controller import Session
from auto_vlsi.report import seal

job = read_json(sys.argv[1])
for name in ('worker', 'manifest', 'amendment'):
    if file_ref(job[name]['path']) != job[name]:
        raise RuntimeError('Resident amended invocation changed: '+name)
runtime_patch.qualify_manifest()
session = None
try:
    session = Session(job['campaign_root'], create=False, inherited_lock_fd=job['shared_lock_fd'])
    session.store.append_event('USER_BUDGET_AMENDMENT_CONTROLLER_RESUMED', {
        'amendment': job['amendment'], 'runtime_manifest': job['manifest'],
        'derived_methods': runtime_patch.DERIVATIONS, 'clock_restarted': False})
    result = seal(session, session.run_search())
    print(json.dumps({'state': 'SEALED', 'campaign_id': result['campaign_id'],
        'main_target': result['main_target'], 'budget_s': result['clock']['budget_s']}), flush=True)
except BaseException as error:
    write_json(Path(sys.argv[1]).parent/'controller_failure.json', {
        'error': type(error).__name__+': '+str(error), 'traceback': traceback.format_exc(), 'clock_renewed': False})
    raise
finally:
    if session is not None:
        session.close()
