"""Detached invocation of an already frozen controller, without a new clock API.

Stream this launcher to the authorized host. It imports the frozen checkout's
lease and controller. Only Session creates the main clock, after entry replay.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

parent=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
checkout=(parent/sys.argv[1]).resolve()
campaign_name,campaign_id=sys.argv[2:4]
if (checkout.parent!=parent or not checkout.name.startswith('AUTO_VLSI_NATIVE_') or
        not re.fullmatch(r'AUTO_VLSI_MAIN_[A-Za-z0-9_]+',campaign_name) or not re.fullmatch(r'[A-Za-z0-9_]+',campaign_id)):
    raise RuntimeError('Unexpected frozen checkout/main campaign location')
sys.path.insert(0,str(checkout))
from auto_vlsi.common import ContractError,file_ref,read_json,write_json,durable_bytes
from auto_vlsi.resources import LegacyHostLease
from auto_vlsi.runtime import process_identity
protocol_path=checkout/'frozen_protocol/protocol.json'
protocol=read_json(protocol_path)
lease=LegacyHostLease(protocol['resource_profile']['shared_lock']).acquire()
try:
    # The host bootstrap Python need not contain the qualified analysis
    # packages. The worker uses the frozen venv and Session replays every
    # independent entry gate before creating a main clock or target context.
    if protocol.get('configuration_state')!='FROZEN_QUALIFIED' or file_ref(protocol['entry_receipt']['path'])!=protocol['entry_receipt']:
        raise ContractError('Resident launch requires a frozen entry artifact')
    campaign=checkout/campaign_name
    if campaign.exists():
        raise ContractError('Main run requires a new directory; resume the original root instead')
    os.sched_setaffinity(0,protocol['resource_profile']['cpu_pool'])
    os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
    launch_root=checkout/'resident_dispatches'/('main_'+str(time.time_ns()))
    launch_root.mkdir(parents=True,exist_ok=False)
    source='''import json,sys,traceback
from pathlib import Path
from auto_vlsi.common import file_ref,read_json,write_json
from auto_vlsi.controller import Session
from auto_vlsi.report import seal
job=read_json(sys.argv[1])
if file_ref(job['protocol']['path'])!=job['protocol'] or file_ref(__file__)!=job['worker']:
    raise RuntimeError('Resident invocation inputs changed')
session=None
try:
    session=Session(job['campaign_root'],job['protocol']['path'],create=True,campaign_id=job['campaign_id'],inherited_lock_fd=job['shared_lock_fd'])
    result=seal(session,session.run_search())
    print(json.dumps({'state':'SEALED','campaign_id':result['campaign_id'],'main_target':result['main_target']}),flush=True)
except BaseException as error:
    write_json(Path(sys.argv[1]).parent/'controller_failure.json',{'error':type(error).__name__+': '+str(error),'traceback':traceback.format_exc(),'clock_renewed':False})
    raise
finally:
    if session is not None: session.close()
'''
    worker=launch_root/'resident_worker.py'
    durable_bytes(worker,source.encode())
    job={'schema_version':'auto_vlsi.resident_main_invocation.v1','campaign_id':campaign_id,'campaign_root':str(campaign),
         'protocol':file_ref(protocol_path),'worker':file_ref(worker),'shared_lock_fd':lease.fd,'new_duration_parameter':None}
    write_json(launch_root/'invocation.json',job)
    environment=dict(os.environ,PYTHONPATH=str(checkout),HOME=str(checkout/'runtime_home'),TMPDIR=str(checkout/'runtime_tmp'),
                     OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with (launch_root/'controller.log').open('xb') as output:
        child=subprocess.Popen([protocol['python']['file']['path'],str(worker),str(launch_root/'invocation.json')],
            cwd=checkout,env=environment,stdout=output,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fd,))
    result={'schema_version':'auto_vlsi.resident_main_dispatch.v1','campaign_id':campaign_id,'campaign_root':str(campaign),
            'controller':process_identity(child.pid),'invocation':file_ref(launch_root/'invocation.json'),
            'log':str(launch_root/'controller.log'),'protocol':job['protocol'],'observed_utc':time.time(),
            'main_clock_source':'Session.CampaignClock.start; inspect campaign.sqlite3 metadata for its authoritative start/deadline'}
    write_json(checkout/'main_resident_dispatch.json',result)
    print(json.dumps(result,sort_keys=True),flush=True)
finally:
    lease.close()
