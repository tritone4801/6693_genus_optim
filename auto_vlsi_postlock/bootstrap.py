"""Deploy and launch the fixed confirmation phase under the existing lease."""
import hashlib
import io
import json
import os
from pathlib import Path,PurePosixPath
import re
import signal
import subprocess
import sys
import tarfile
import time
sys.dont_write_bytecode=True
parent=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
checkout=(parent/sys.argv[1]).resolve()
if checkout.parent!=parent or not checkout.name.startswith('AUTO_VLSI_NATIVE_') or not re.fullmatch(r'AUTO_VLSI_POSTLOCK_[A-Za-z0-9_]+',sys.argv[2]):
    raise RuntimeError('Unexpected frozen checkout or unique post-lock root')
sys.path.insert(0,str(checkout))
from auto_vlsi.common import ContractError,file_ref,read_json,write_json
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity
from auto_vlsi.report import read_sealed
protocol_path=checkout/'frozen_protocol/protocol.json'
protocol=read_json(protocol_path)
os.sched_setaffinity(0,protocol['resource_profile']['cpu_pool'])
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
lease=LegacyHostLease(protocol['resource_profile']['shared_lock']).acquire()
signal.alarm(120)
try:
    main=Path(read_json(checkout/'main_resident_dispatch.json')['campaign_root']).resolve()
    if not main.is_relative_to(checkout): raise ContractError('Post-lock parent escaped its frozen checkout')
    metadata,_,locked=read_sealed(main)
    if metadata['context_kind']!='MAIN' or not locked['winner_trial_id']:
        raise ContractError('No sealed main with an eligible locked winner is available for confirmation')
    raw=sys.stdin.buffer.read(16*1024**2+1)
    if len(raw)>16*1024**2 or hashlib.sha256(raw).hexdigest()!=sys.argv[3]:
        raise ContractError('Post-lock source bundle size or digest differs')
    root=parent/sys.argv[2]
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
        members=archive.getmembers()
        if sum(m.size for m in members)>64*1024**2: raise ContractError('Post-lock source bound exceeded')
        for m in members:
            name=PurePosixPath(m.name)
            if (name.is_absolute() or '..' in name.parts or '\\' in m.name or not m.isfile() or
                    not (m.name.startswith('auto_vlsi_postlock/') or m.name in ('R9/physical/admission.py','R9/physical/settings_readback.py','postlock_manifest.json'))):
                raise ContractError('Unsupported post-lock package member')
        root.mkdir(exist_ok=False)
        for m in members:
            target=root/m.name;target.parent.mkdir(parents=True,exist_ok=True)
            with archive.extractfile(m) as source,target.open('xb') as destination: destination.write(source.read())
            target.chmod(0o444)
    manifest=read_json(root/'postlock_manifest.json')
    files=[]
    for ref in manifest['files']:
        target=root/ref['path'];observed=file_ref(target)
        if observed['sha256']!=ref['sha256'] or observed['bytes']!=ref['bytes']:
            raise ContractError('Deployed post-lock source changed')
        files.append(observed)
    for name in ('runtime_home','runtime_tmp'): (root/name).mkdir()
    job={'schema_version':'auto_vlsi.postlock_invocation.v1','phase':'confirmation','main_root':str(main),
         'frozen_checkout':str(checkout),'protocol':file_ref(protocol_path),'package_files':files,
         'source_bundle_sha256':sys.argv[3],'observed_utc':time.time(),'main_clock_renewed':False}
    job_path=root/'confirmation_invocation.json';write_json(job_path,job)
    environment=dict(os.environ,PYTHONPATH=str(root)+':'+str(checkout),PYTHONDONTWRITEBYTECODE='1',HOME=str(root/'runtime_home'),TMPDIR=str(root/'runtime_tmp'),
                     OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with (root/'confirmation_controller.log').open('xb') as output:
        child=subprocess.Popen([protocol['python']['file']['path'],'-m','auto_vlsi_postlock.resident',str(job_path),str(lease.fd)],
            cwd=root,env=environment,stdout=output,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fd,))
    dispatch={'schema_version':'auto_vlsi.postlock_dispatch.v1','phase':'confirmation','root':str(root),
              'controller':process_identity(child.pid),'invocation':file_ref(job_path),'main_root':str(main),'observed_utc':time.time()}
    write_json(root/'confirmation_dispatch.json',dispatch)
    print(json.dumps(dispatch,sort_keys=True),flush=True)
finally:
    signal.alarm(0)
    lease.close()
