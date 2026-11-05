"""Recover only the existing amended campaign, without another budget grant."""
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

checkout = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
sys.path.insert(0, str(checkout))
from auto_vlsi.common import file_ref, read_json, write_json
from auto_vlsi.controller import prior_context_terminal
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity, same_process

dispatch_path = checkout/'main_resident_dispatch_8h.json'
dispatch = read_json(dispatch_path)
root = Path(dispatch['campaign_root']).resolve()
if root != checkout/'AUTO_VLSI_MAIN_20261104_01':
    raise RuntimeError('Resume cannot choose another campaign directory')
manifest_ref = dispatch['runtime_manifest']
if file_ref(manifest_ref['path']) != manifest_ref:
    raise RuntimeError('The qualified eight-hour runtime manifest changed')
manifest = read_json(manifest_ref['path'])
record = read_json(manifest['record']['path'])
protocol = read_json(root/'protocol.json')
os.sched_setaffinity(0, protocol['resource_profile']['cpu_pool'])
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
lease = LegacyHostLease(protocol['resource_profile']['shared_lock'])
try:
    lease.acquire()
except ValueError:
    print(json.dumps({'state': 'EXISTING_OWNER_OR_NATIVE_STAGE_STILL_ACTIVE',
        'controller_identity_live': same_process(dispatch['controller']), 'clock_restarted': False}), flush=True)
    raise SystemExit(0)
controller_lock = (root/'controller.lock').open('a+b')
try:
    fcntl.flock(controller_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    db = sqlite3.connect((root/'campaign.sqlite3').as_uri()+'?mode=ro', uri=True)
    meta = {key: json.loads(value) for key, value in db.execute('SELECT key,value FROM metadata')}
    db.close()
    if meta['sealed']:
        print(json.dumps({'state': 'ALREADY_SEALED', 'clock_restarted': False}), flush=True)
        raise SystemExit(0)
    keys = ('started_utc', 'started_boottime', 'boot_id', 'deadline_utc', 'budget_s')
    if (meta['campaign_id'] != record['campaign_id'] or meta['context_kind'] != 'MAIN'
            or any(meta['clock'][k] != record['effective_clock'][k] for k in keys)
            or meta['clock']['budget_s'] != 28800 or meta['budget_amendment'] != manifest['record']):
        raise RuntimeError('Resume must retain the original explicitly amended clock and identity')
    registry = read_json(protocol['host_registry_path'])
    actor = registry['active_context']
    if actor['context_id'] != meta['campaign_id'] or not prior_context_terminal(actor):
        raise RuntimeError('Previous controller or owned native work remains unresolved')
    for ref in manifest['base_files']+manifest['supplemental_files']+[manifest['record'], manifest['qualification_receipt']]:
        if file_ref(ref['path']) != ref:
            raise RuntimeError('A qualified resume input changed')
    package = Path(manifest_ref['path']).parent
    launch = package/('resume_'+str(time.time_ns()))
    launch.mkdir()
    job = {'schema_version': 'auto_vlsi.amended_resident_invocation.v1', 'campaign_id': meta['campaign_id'],
        'campaign_root': str(root), 'worker': file_ref(package/'resident_worker.py'),
        'manifest': manifest_ref, 'amendment': manifest['record'], 'shared_lock_fd': lease.fd}
    write_json(launch/'invocation.json', job)
    environment = dict(os.environ, PYTHONPATH=str(package)+':'+str(checkout),
        AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST=manifest_ref['path'], AUTO_VLSI_BUDGET_AMENDMENT_SHA256=manifest_ref['sha256'],
        HOME=str(checkout/'runtime_home'), TMPDIR=str(checkout/'runtime_tmp'),
        OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    fcntl.flock(controller_lock, fcntl.LOCK_UN)
    with (launch/'controller.log').open('xb') as output:
        child = subprocess.Popen([protocol['python']['file']['path'], job['worker']['path'], str(launch/'invocation.json')],
            cwd=checkout, env=environment, stdout=output, stderr=subprocess.STDOUT,
            start_new_session=True, pass_fds=(lease.fd,))
    new_dispatch = dict(dispatch, controller=process_identity(child.pid), invocation=file_ref(launch/'invocation.json'),
        log=str(launch/'controller.log'), observed_utc=time.time())
    write_json(launch/'dispatch.json', new_dispatch)
    write_json(dispatch_path, new_dispatch, replace=True)
    print(json.dumps({'state': 'SAME_CAMPAIGN_RESUMED', 'dispatch': new_dispatch,
        'preserved_clock': meta['clock'], 'clock_restarted': False}, sort_keys=True), flush=True)
finally:
    controller_lock.close()
    lease.close()
