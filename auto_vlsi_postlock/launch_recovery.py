"""Deploy a unique physical repair package, keeping all sealed records intact."""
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
root=(parent/sys.argv[1]).resolve()
tag=sys.argv[2]
if root.parent!=parent or not re.fullmatch(r'AUTO_VLSI_POSTLOCK_[A-Za-z0-9_]+',root.name) or not re.fullmatch(r'physical_recovery_[0-9]+',tag):
    raise RuntimeError('Unexpected owned physical recovery destination')
invocation=json.loads((root/'confirmation_invocation.json').read_bytes())
checkout=Path(invocation['frozen_checkout']).resolve()
sys.path.insert(0,str(checkout))
from auto_vlsi.common import ContractError,file_ref,read_json,write_json
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity,same_process
from auto_vlsi.report import read_sealed
from auto_vlsi.state import BoundedExecutionClock
protocol=read_json(invocation['protocol']['path'])
os.sched_setaffinity(0,protocol['resource_profile']['cpu_pool'])
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
lease=LegacyHostLease(protocol['resource_profile']['shared_lock']).acquire()
signal.alarm(120)
try:
    for dispatch in [root/'confirmation_dispatch.json',root/'physical_dispatch.json']+list(root.glob('physical_recovery_*/dispatch.json')):
        if same_process(read_json(dispatch)['controller']):
            raise ContractError('An existing native owner is still live')
    read_sealed(invocation['main_root']);read_sealed(root/'confirmation');read_sealed(root/'physical')
    number=int(tag.rsplit('_',1)[1])
    if not 1<=number<=20 or tag!=f'physical_recovery_{number:02d}':
        raise ContractError('Physical recovery requires an ordered unique two-digit tag')
    previous=root/'physical/physical_result.json' if number==1 else root/f'physical_recovery_{number-1:02d}_run/physical_result.json'
    prior=read_json(previous)
    if prior['status']!='UNAVAILABLE':
        raise ContractError('Physical recovery cannot replace a completed matched result')
    if number==1:
        if prior['cause']!='ContractError: Actual physical version or two-CPU getter is unsupported':
            raise ContractError('First recovery is restricted to the observed program-marker parsing defect')
        repair='Correct Tcl braced multiword program-name parsing'
    else:
        stdout=prior['native_failure']['stdout']
        if file_ref(stdout['path'])!=stdout or 'AV_PHYSICAL_ERROR {Fixed geometry changed:' not in Path(stdout['path']).read_text():
            raise ContractError('Next recovery is restricted to the observed native floorplan-snapping defect')
        repair='Use documented no_snap_to_grid to preserve the fixed input geometry'
    if BoundedExecutionClock(prior['clock']).remaining()<7500:
        raise ContractError('The original physical deadline no longer admits the declared baseline path')
    for ref in invocation['package_files']+[invocation['protocol']]:
        if file_ref(ref['path'])!=ref:
            raise ContractError('Original frozen source changed')
    raw=sys.stdin.buffer.read(16*1024**2+1)
    if len(raw)>16*1024**2 or hashlib.sha256(raw).hexdigest()!=sys.argv[3]:
        raise ContractError('Physical recovery source archive differs')
    source=root/tag
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
        members=archive.getmembers()
        if len({m.name for m in members})!=len(members) or sum(m.size for m in members)>64*1024**2:
            raise ContractError('Physical recovery source inventory bound exceeded')
        for member in members:
            path=PurePosixPath(member.name)
            if (path.is_absolute() or '..' in path.parts or '\\' in member.name or not member.isfile()
                    or not (member.name.startswith('auto_vlsi_postlock/') or member.name in
                        ('R9/physical/admission.py','R9/physical/settings_readback.py','postlock_manifest.json'))):
                raise ContractError('Unsupported physical recovery source member')
        source.mkdir(exist_ok=False)
        for member in members:
            target=source/member.name;target.parent.mkdir(parents=True,exist_ok=True)
            with archive.extractfile(member) as incoming,target.open('xb') as outgoing:
                outgoing.write(incoming.read())
            target.chmod(0o444)
    files=[]
    for ref in read_json(source/'postlock_manifest.json')['files']:
        actual=file_ref(source/ref['path'])
        if (actual['sha256'],actual['bytes'])!=(ref['sha256'],ref['bytes']):
            raise ContractError('Physical recovery deployed source differs')
        files.append(actual)
    recovery={'prior_result':file_ref(previous),'reason':repair,
        'main_clock_renewed':False,'physical_clock_renewed':False,'historical_sealed_attempt_unchanged':True}
    job={'schema_version':'auto_vlsi.physical_recovery_invocation.v1','main_root':invocation['main_root'],
        'confirmation_root':str(root/'confirmation'),'output_root':str(root/(tag+'_run')),
        'protocol':invocation['protocol'],'package_files':files,'source_bundle_sha256':sys.argv[3],
        'original_physical_clock':prior['clock'],'recovery':recovery,'observed_utc':time.time()}
    job_path=source/'invocation.json';write_json(job_path,job)
    environment=dict(os.environ,PYTHONPATH=str(source)+':'+str(checkout),PYTHONDONTWRITEBYTECODE='1',
        HOME=str(root/'runtime_home'),TMPDIR=str(root/'runtime_tmp'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with (source/'controller.log').open('xb') as output:
        child=subprocess.Popen([protocol['python']['file']['path'],'-m','auto_vlsi_postlock.recovery_resident',str(job_path),str(lease.fd)],
            cwd=source,env=environment,stdout=output,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fd,))
    dispatch={'schema_version':'auto_vlsi.physical_recovery_dispatch.v1','controller':process_identity(child.pid),
        'invocation':file_ref(job_path),'output_root':job['output_root'],'observed_utc':time.time(),
        'original_physical_clock_preserved':True}
    write_json(source/'dispatch.json',dispatch)
    print(json.dumps(dispatch,sort_keys=True),flush=True)
finally:
    signal.alarm(0)
    lease.close()
