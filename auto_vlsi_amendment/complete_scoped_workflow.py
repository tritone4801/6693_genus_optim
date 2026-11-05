"""One finite current-task workflow: sealed main, fixed replay, physical, data.

This is a one-shot execution driver, not a recurring task or notification.
Each native phase uses its own existing owner/lease/deadline implementation.
"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import traceback

job_path=Path(sys.argv[1]).resolve()
job=json.loads(job_path.read_bytes())
root=job_path.parent
checkout=Path(job['checkout']).resolve()
sys.path.insert(0,str(checkout))
from auto_vlsi.common import file_ref,read_json,write_json
from auto_vlsi.runtime import same_process
from auto_vlsi.state import BoundedExecutionClock
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
for key in ('bundle','bootstrap','physical_launcher','policy_replay','worker'):
    if file_ref(job[key]['path'])!=job[key]:
        raise RuntimeError('Scoped workflow input changed: '+key)
post=Path(job['post_root'])
main=Path(job['main_root'])
deadline=job['overall_deadline_utc']
workflow_clock=BoundedExecutionClock(job['workflow_clock'])
status={'schema_version':'auto_vlsi.scoped_workflow_status.v1','main_root':str(main),'post_root':str(post),
    'main_clock_restarted':False,'overall_deadline_utc':deadline}


def publish(phase,**fields):
    status.update(phase=phase,observed_utc=time.time(),**fields)
    write_json(root/'status.json',status,replace=(root/'status.json').exists())


def guard():
    if (root/'stop_requested.json').exists():
        raise RuntimeError('Explicit scoped workflow stop requested; no subsequent phase launched')
    if time.time()>deadline or workflow_clock.remaining()<=0:
        raise RuntimeError('The separately bounded workflow supervision envelope expired')


def live(process):
    if not same_process(process):
        return False
    try:
        return (Path('/proc')/str(process['pid'])/'stat').read_text().rsplit(')',1)[1].split()[0]!='Z'
    except FileNotFoundError:
        return False


def launch(script,args,log_name,*,input_bytes=None):
    """Retry only an exclusion denial that precedes any destination mutation."""
    attempt=0
    while True:
        guard();attempt+=1
        result=subprocess.run([job['python'],str(script),*args],input=input_bytes,
            cwd=checkout,capture_output=True,timeout=300,
            env=dict(os.environ,PYTHONPATH=str(checkout)))
        with (root/log_name).open('ab') as output:
            output.write(result.stdout);output.write(result.stderr)
        if result.returncode==0:
            return json.loads(result.stdout.decode().strip().splitlines()[-1])
        if b'Another native owner holds the existing project exclusion' not in result.stderr:
            raise RuntimeError(log_name+' failed; retained stdout/stderr explain the actual failure')
        publish('WAITING_FOR_EXISTING_EXCLUSION',launch_attempt=attempt)
        time.sleep(3)


def wait_phase(phase,dispatch):
    publish(phase.upper()+'_RUNNING',native_controller=dispatch['controller'])
    while True:
        guard()
        alive=live(dispatch['controller'])
        complete=post/(phase+'_completion.json')
        failure=post/(phase+'_failure.json')
        if not alive:
            if complete.exists():
                return read_json(complete)
            cause=read_json(failure) if failure.exists() else {'error':'Controller exited without a completed phase record; owned stages require reconciliation'}
            raise RuntimeError(phase+' requires attention: '+str(cause))
        time.sleep(2)


try:
    publish('WAITING_FOR_ORIGINAL_MAIN_SEAL')
    while True:
        guard()
        db=sqlite3.connect((main/'campaign.sqlite3').as_uri()+'?mode=ro',uri=True)
        metadata={key:json.loads(value) for key,value in db.execute('SELECT key,value FROM metadata')};db.close()
        if (metadata['campaign_id']!=job['campaign_id'] or metadata['clock']['budget_s']!=28800
                or metadata['clock']['started_utc']!=job['original_started_utc']
                or metadata['clock']['deadline_utc']!=job['main_deadline_utc']):
            raise RuntimeError('Original main identity or explicitly amended clock differs')
        dispatch=read_json(checkout/'main_resident_dispatch_8h.json')
        if metadata['sealed'] and not live(dispatch['controller']):
            break
        if not metadata['sealed'] and not live(dispatch['controller']):
            raise RuntimeError('Original main controller requires reconciliation before any post-lock work')
        time.sleep(2)
    publish('REPRODUCING_SEALED_POLICY')
    replay=subprocess.run([job['python'],job['policy_replay']['path'],'--campaign',str(main),
        '--out',str(root/'sealed_policy_replay.json')],cwd=checkout,
        env=dict(os.environ,PYTHONPATH=str(checkout)),capture_output=True,timeout=300)
    (root/'policy_replay.log').write_bytes(replay.stdout+replay.stderr)
    status['policy_replay_returncode']=replay.returncode
    publish('STARTING_FIXED_FRESH_CONFIRMATION')
    dispatch=launch(job['bootstrap']['path'],[checkout.name,post.name,job['bundle']['sha256']],
        'confirmation_launch.log',input_bytes=Path(job['bundle']['path']).read_bytes())
    status['confirmation']=wait_phase('confirmation',dispatch)
    publish('STARTING_MATCHED_PHYSICAL_PHASE')
    dispatch=launch(job['physical_launcher']['path'],[post.name],'physical_launch.log')
    status['physical']=wait_phase('physical',dispatch)
    environment=dict(os.environ,PYTHONPATH=str(post)+':'+str(checkout),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    publish('EXPORTING_SEALED_REPORT_DATA')
    for name,parent in (('main',main),('confirmation',post/'confirmation')):
        guard()
        result=subprocess.run([job['python'],'-m','auto_vlsi_postlock.make_report_data','--campaign',str(parent),
            '--out',str(post/(name+'_report_data'))],cwd=post,env=environment,capture_output=True,timeout=300)
        (root/(name+'_report_export.log')).write_bytes(result.stdout+result.stderr)
        if result.returncode:
            raise RuntimeError(name+' sealed report export failed; native results remain retained')
    publish('NATIVE_PHASES_AND_REPORT_DATA_COMPLETE',native_work_complete=True,local_render_and_delivery_pending=True)
    write_json(root/'completion.json',status)
except BaseException as error:
    publish('NEEDS_RECONCILIATION',error=type(error).__name__+': '+str(error))
    write_json(root/'failure.json',{'error':type(error).__name__+': '+str(error),'traceback':traceback.format_exc(),
        'main_clock_restarted':False,'new_phase_will_not_be_launched':True})
    raise
