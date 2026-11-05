"""Launch one physical phase from an unchanged completed post-lock package."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
sys.dont_write_bytecode=True
parent=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
root=(parent/sys.argv[1]).resolve()
if root.parent!=parent or not root.name.startswith('AUTO_VLSI_POSTLOCK_'):
    raise RuntimeError('Unexpected post-lock root')
invocation=json.loads((root/'confirmation_invocation.json').read_bytes())
checkout=Path(invocation['frozen_checkout']).resolve()
sys.path.insert(0,str(checkout))
from auto_vlsi.common import ContractError,file_ref,read_json,write_json
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity
from auto_vlsi.report import read_sealed
protocol=read_json(invocation['protocol']['path'])
os.sched_setaffinity(0,protocol['resource_profile']['cpu_pool'])
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
lease=LegacyHostLease(protocol['resource_profile']['shared_lock']).acquire()
try:
    if read_json(root/'confirmation_completion.json')['status'] not in ('SUPPORTED','DISCREPANT'):
        raise ContractError('The fixed fresh confirmation phase is not complete')
    read_sealed(root/'confirmation')
    for ref in invocation['package_files']+[invocation['protocol']]:
        if file_ref(ref['path'])!=ref: raise ContractError('Frozen post-lock source or protocol changed')
    job=dict(invocation,phase='physical',observed_utc=time.time())
    job_path=root/'physical_invocation.json';write_json(job_path,job)
    environment=dict(os.environ,PYTHONPATH=str(root)+':'+str(checkout),PYTHONDONTWRITEBYTECODE='1',HOME=str(root/'runtime_home'),TMPDIR=str(root/'runtime_tmp'),
                     OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with (root/'physical_controller.log').open('xb') as output:
        child=subprocess.Popen([protocol['python']['file']['path'],'-m','auto_vlsi_postlock.resident',str(job_path),str(lease.fd)],
            cwd=root,env=environment,stdout=output,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fd,))
    dispatch={'schema_version':'auto_vlsi.postlock_dispatch.v1','phase':'physical','root':str(root),
              'controller':process_identity(child.pid),'invocation':file_ref(job_path),'main_root':job['main_root'],'observed_utc':time.time()}
    write_json(root/'physical_dispatch.json',dispatch)
    print(json.dumps(dispatch,sort_keys=True),flush=True)
finally:
    lease.close()
