"""Stage one source-bound finite workflow without touching the active main."""
import base64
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
checkout=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
main=checkout/'AUTO_VLSI_MAIN_20261104_01'
parent=checkout.parent
sys.path.insert(0,str(checkout))
from auto_vlsi.common import durable_bytes,file_ref,read_json,write_json
from auto_vlsi.runtime import process_identity
from auto_vlsi.state import BoundedExecutionClock
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
root=checkout/'scoped_workflow_resident_20261104_01'
post=parent/'AUTO_VLSI_POSTLOCK_20261104_01'
if root.exists() or post.exists():
    raise RuntimeError('This fixed workflow already has a destination; inspect its original dispatch instead')
raw=sys.stdin.buffer.read(2*1024**2+1)
if len(raw)>2*1024**2 or hashlib.sha256(raw).hexdigest()!=sys.argv[1]:
    raise RuntimeError('Source-only post-lock bundle changed')
worker=base64.b64decode(sys.argv[2])
if hashlib.sha256(worker).hexdigest()!=sys.argv[3]:
    raise RuntimeError('Scoped workflow worker changed')
protocol=read_json(main/'protocol.json')
db=sqlite3.connect((main/'campaign.sqlite3').as_uri()+'?mode=ro',uri=True)
metadata={key:json.loads(value) for key,value in db.execute('SELECT key,value FROM metadata')};db.close()
if (metadata['campaign_id']!='auto_vlsi_main_20261104_01' or metadata['clock']['budget_s']!=28800
        or metadata['clock']['started_utc']!=1793846042.588757
        or metadata['clock']['deadline_utc']!=1793874842.588757):
    raise RuntimeError('The original explicitly amended campaign is not the intended parent')
root.mkdir()
durable_bytes(root/'postlock_source.tar.gz',raw)
durable_bytes(root/'worker.py',worker)
selected={'bootstrap':'auto_vlsi_postlock/bootstrap.py',
    'physical_launcher':'auto_vlsi_postlock/launch_physical.py','policy_replay':'auto_vlsi_postlock/replay_policy.py'}
references={}
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
    manifest=json.load(archive.extractfile('postlock_manifest.json'))
    for role,name in selected.items():
        member=archive.getmember(name)
        if not member.isfile() or member.size>512*1024:
            raise RuntimeError('Unexpected source-only workflow component')
        data=archive.extractfile(member).read()
        expected=next(ref for ref in manifest['files'] if ref['path']==name)
        if hashlib.sha256(data).hexdigest()!=expected['sha256'] or len(data)!=expected['bytes']:
            raise RuntimeError('Workflow source component identity changed')
        path=root/(role+'.py');durable_bytes(path,data);path.chmod(0o444);references[role]=file_ref(path)
deadline=metadata['clock']['deadline_utc']+2*protocol['confirmation_budget_s']+900
clock=BoundedExecutionClock.start_bounded(deadline-time.time())
job={'schema_version':'auto_vlsi.scoped_workflow_invocation.v1','checkout':str(checkout),'post_root':str(post),
    'main_root':str(main),'campaign_id':metadata['campaign_id'],'original_started_utc':metadata['clock']['started_utc'],
    'main_deadline_utc':metadata['clock']['deadline_utc'],'overall_deadline_utc':deadline,'workflow_clock':clock.checkpoint(),
    'bundle':file_ref(root/'postlock_source.tar.gz'),'worker':file_ref(root/'worker.py'),'python':protocol['python']['file']['path'],
    'confirmation_budget_s':protocol['confirmation_budget_s'],'physical_budget_s':21600,'main_clock_restarted':False,**references}
write_json(root/'invocation.json',job)
environment=dict(os.environ,PYTHONPATH=str(checkout),HOME=str(checkout/'runtime_home'),TMPDIR=str(checkout/'runtime_tmp'),
    OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
with (root/'controller.log').open('xb') as output:
    child=subprocess.Popen([job['python'],str(root/'worker.py'),str(root/'invocation.json')],cwd=checkout,env=environment,
        stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
dispatch={'schema_version':'auto_vlsi.scoped_workflow_dispatch.v1','controller':process_identity(child.pid),
    'invocation':file_ref(root/'invocation.json'),'log':str(root/'controller.log'),'workflow_root':str(root),
    'post_root':str(post),'main_root':str(main),'main_clock_restarted':False,'observed_utc':time.time()}
write_json(root/'dispatch.json',dispatch)
write_json(checkout/'scoped_workflow_dispatch.json',dispatch)
print(json.dumps(dispatch,sort_keys=True))
