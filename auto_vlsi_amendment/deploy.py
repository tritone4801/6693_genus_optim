"""Qualify and resume one explicitly amended main after all old work drains."""
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import time

checkout = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
root = checkout/'AUTO_VLSI_MAIN_20261104_01'
sys.path.insert(0, str(checkout))
from auto_vlsi.common import canonical, file_ref, identity, read_json, write_json
from auto_vlsi.controller import prior_context_terminal
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity, same_process

os.sched_setaffinity(0, {10, 11, 12, 13})
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
protocol = read_json(root/'protocol.json')
lease = LegacyHostLease(protocol['resource_profile']['shared_lock'])
try:
    lease.acquire()
except ValueError as error:
    print(json.dumps({'state': 'WAIT_FOR_ORIGINAL_OWNED_STAGE', 'reason': str(error)}), flush=True)
    raise SystemExit(0)
controller_lock = (root/'controller.lock').open('a+b')
fcntl.flock(controller_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
try:
    registry = read_json(protocol['host_registry_path'])
    actor = registry['active_context']
    request_path = root/'budget_amendment_8h_request.json'
    request = read_json(request_path)
    if (actor['context_id'] != request['campaign_id'] or same_process(request['original_controller'])
            or not prior_context_terminal(actor)):
        raise RuntimeError('Original writer or owned native groups have not drained')
    package = checkout/'budget_amendment_8h_R1'
    if package.exists():
        raise RuntimeError('Budget deployment already exists; inspect its existing phase instead of overwriting it')
    raw = sys.stdin.buffer.read(2*1024*1024+1)
    if len(raw) > 2*1024*1024 or hashlib.sha256(raw).hexdigest() != sys.argv[1]:
        raise RuntimeError('Amendment source bundle is too large or has changed')
    package.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
        for member in archive.getmembers():
            if not member.isfile() or Path(member.name).name != member.name or member.size > 512*1024:
                raise RuntimeError('Unexpected source bundle member')
            data = archive.extractfile(member).read()
            target = package/member.name
            with target.open('xb') as output:
                output.write(data); output.flush(); os.fsync(output.fileno())
            target.chmod(0o444)
    sources = read_json(package/'source_manifest.json')
    for ref in sources['base_sources']:
        if file_ref(checkout/ref['path'], logical_path=ref['path']) != ref:
            raise RuntimeError('The base qualified runtime differs from the checked source bundle')
    for ref in sources['sources']:
        if file_ref(package/ref['path'], logical_path=ref['path']) != ref:
            raise RuntimeError('The amended runtime bundle changed')
    db = sqlite3.connect(root/'campaign.sqlite3', isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    meta = {r['key']: json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
    old = meta['clock']
    if (meta['sealed'] or meta['generation'] != request['writer_generation_after']
            or old['budget_s'] != 18000 or meta['campaign_id'] != request['campaign_id']
            or old['started_utc'] != request['original_clock']['started_utc']):
        raise RuntimeError('Original database differs from the recorded budget fence')
    now = time.time()
    elapsed = max(now-old['started_utc'], time.clock_gettime(time.CLOCK_BOOTTIME)-old['started_boottime'], old['last_elapsed_s'])
    effective = dict(old, budget_s=28800, deadline_utc=old['started_utc']+28800, last_elapsed_s=elapsed)
    record = dict(request, schema_version='auto_vlsi.user_budget_amendment.v1', request=file_ref(request_path),
        effective_clock=effective, protocol_identity=meta['protocol_sha256'],
        base_implementation_files=protocol['implementation_files'],
        native_pipeline_changed=False, target_history_imported=False,
        qualification_scope='Budget continuity and source-bound recovery only; full native entry replay retained',
        old_owner_drained_utc=now)
    write_json(package/'amendment.json', record)
    manifest = {'schema_version': 'auto_vlsi.budget_runtime.v1', 'record': file_ref(package/'amendment.json'),
        'base_files': [file_ref(checkout/r['path']) for r in sources['base_sources']],
        'supplemental_files': [file_ref(package/r['path']) for r in sources['sources']]}
    candidate = package/'candidate_manifest.json'
    write_json(candidate, manifest)
    environment = dict(os.environ, PYTHONPATH=str(package)+':'+str(checkout),
        AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST=str(candidate), AUTO_VLSI_BUDGET_AMENDMENT_SHA256=file_ref(candidate)['sha256'],
        HOME=str(checkout/'runtime_home'), TMPDIR=str(checkout/'runtime_tmp'),
        OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    python = protocol['python']['file']['path']
    with (package/'software_tests.log').open('xb') as output:
        tests = subprocess.run([python, '-m', 'pytest', str(package/'test_budget.py'), '-q',
            '--basetemp='+str(package/'test_tmp'), '--junitxml='+str(package/'software_tests.xml')],
            cwd=checkout, env=environment, stdout=output, stderr=subprocess.STDOUT, timeout=180, pass_fds=(lease.fd,))
    if tests.returncode:
        raise RuntimeError('Budget continuity software tests failed; see '+str(package/'software_tests.log'))
    recheck = package/'native_entry_recheck'
    code = "import sys;from auto_vlsi.entry import verify_qualification;verify_qualification(sys.argv[1],sys.argv[2])"
    entry_receipt = read_json(protocol['entry_receipt']['path'])
    with (package/'native_entry_recheck.log').open('xb') as output:
        replay = subprocess.run([python, '-c', code, entry_receipt['request']['path'], str(recheck)],
            cwd=checkout, env=environment, stdout=output, stderr=subprocess.STDOUT, timeout=300, pass_fds=(lease.fd,))
    if replay.returncode:
        raise RuntimeError('Unchanged native entry replay failed; see '+str(package/'native_entry_recheck.log'))
    qualification = {'schema_version': 'auto_vlsi.budget_qualification.v1', 'status': 'QUALIFIED_BUDGET_AMENDMENT_ONLY',
        'source_manifest_identity': identity('auto_vlsi.budget_runtime_source.v1', manifest),
        'software_tests': file_ref(package/'software_tests.xml'),
        'native_entry_recheck': file_ref(recheck/'entry_receipt.json'),
        'no_new_eda_started_during_budget_qualification': True, 'original_start_and_elapsed_preserved': True}
    write_json(package/'qualification_receipt.json', qualification)
    manifest['qualification_receipt'] = file_ref(package/'qualification_receipt.json')
    final_manifest = package/'runtime_manifest.json'
    write_json(final_manifest, manifest)
    environment.update(AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST=str(final_manifest),
        AUTO_VLSI_BUDGET_AMENDMENT_SHA256=file_ref(final_manifest)['sha256'])
    # The generation fence and old receipts are retained. Only this explicit
    # administrative transaction replaces the effective clock checkpoint.
    db.execute('PRAGMA synchronous=FULL')
    db.execute('BEGIN IMMEDIATE')
    current = {r['key']: json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
    if current != meta:
        raise RuntimeError('Fenced database changed during budget qualification')
    elapsed = max(time.time()-old['started_utc'], time.clock_gettime(time.CLOCK_BOOTTIME)-old['started_boottime'], effective['last_elapsed_s'])
    applied_clock = dict(effective, last_elapsed_s=elapsed)
    db.execute("UPDATE metadata SET value=? WHERE key='clock'", (canonical(applied_clock).decode(),))
    db.execute('INSERT INTO metadata(key,value) VALUES(?,?)', ('budget_amendment', canonical(file_ref(package/'amendment.json')).decode()))
    db.execute('INSERT INTO events(kind,elapsed_s,observed_utc,payload) VALUES(?,?,?,?)',
        ('USER_BUDGET_AMENDMENT_APPLIED', elapsed, time.time(), canonical({'amendment': file_ref(package/'amendment.json'),
            'runtime_manifest': file_ref(final_manifest), 'qualification': file_ref(package/'qualification_receipt.json'),
            'clock_restarted': False}).decode()))
    db.execute('COMMIT'); db.close()
    job = {'schema_version': 'auto_vlsi.amended_resident_invocation.v1', 'campaign_id': meta['campaign_id'],
        'campaign_root': str(root), 'worker': file_ref(package/'resident_worker.py'), 'manifest': file_ref(final_manifest),
        'amendment': file_ref(package/'amendment.json'), 'shared_lock_fd': lease.fd}
    write_json(package/'invocation.json', job)
    fcntl.flock(controller_lock, fcntl.LOCK_UN); controller_lock.close()
    with (package/'controller.log').open('xb') as output:
        child = subprocess.Popen([python, str(package/'resident_worker.py'), str(package/'invocation.json')],
            cwd=checkout, env=environment, stdout=output, stderr=subprocess.STDOUT, start_new_session=True, pass_fds=(lease.fd,))
    dispatch = {'schema_version': 'auto_vlsi.amended_resident_dispatch.v1', 'campaign_id': meta['campaign_id'],
        'campaign_root': str(root), 'controller': process_identity(child.pid), 'invocation': file_ref(package/'invocation.json'),
        'log': str(package/'controller.log'), 'protocol': file_ref(root/'protocol.json'),
        'amendment': file_ref(package/'amendment.json'), 'runtime_manifest': file_ref(final_manifest),
        'observed_utc': time.time(), 'main_clock_source': 'Original Session start, explicitly amended from 18000 to 28800 seconds'}
    write_json(package/'dispatch.json', dispatch)
    write_json(checkout/'main_resident_dispatch_8h.json', dispatch)
    print(json.dumps({'state': 'AMENDED_MAIN_RESUMED', 'dispatch': dispatch, 'effective_clock': applied_clock}, sort_keys=True), flush=True)
finally:
    controller_lock.close()
    lease.close()
