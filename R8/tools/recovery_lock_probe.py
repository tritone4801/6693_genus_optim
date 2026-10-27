"""P2 read-only lock competition using the exact production helper."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.native_admission import existing_project_locks, AdmissionDenied


def probe(context, *, timeout_s=10):
    """Local primitive also sent through frozen stdin; zero file/content writes."""
    source=Path(sys.modules[existing_project_locks.__module__].__file__).read_bytes().decode('utf-8')
    return probe_with_source(context,source,timeout_s=timeout_s)


def probe_with_source(context, source, *, timeout_s=10):
    deadline=time.monotonic()+min(timeout_s,max(0,context['owner_deadline_utc']-time.time()))
    def identity(path):
        s=os.lstat(path);return {k:getattr(s,'st_'+k) for k in ('dev','ino','uid','size','mtime_ns','ctime_ns','nlink')}
    bindings=[context['shared_lock']]+context.get('additional_locks',[])
    if context.get('workspace_lock'):bindings.append(context['workspace_lock'])
    before={b['path']:identity(b['path']) for b in bindings}
    child="""import sys,json,types
p=json.load(sys.stdin);m=types.ModuleType('production_admission');exec(p['source'],m.__dict__)
try:
 with m.existing_project_locks(p['context']):result={'acquired':True}
except m.AdmissionDenied as error:result={'acquired':False,'reason':str(error)}
print(json.dumps(result))
"""
    def contender():
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('lock probe original deadline')
        p=subprocess.run([sys.executable,'-B','-c',child],input=json.dumps({'source':source,'context':context}),
            text=True,capture_output=True,timeout=min(5,remaining))
        if p.returncode:raise ValueError('Independent contender failed: '+p.stderr)
        return json.loads(p.stdout)
    with existing_project_locks(context):held=contender()
    released=contender();after={b['path']:identity(b['path']) for b in bindings}
    if held['acquired'] or not released['acquired'] or before!=after:raise ValueError('Production lock exclusion/identity check failed')
    return {'schema':'production_shared_lock_probe_v3','result':'passed','before':before,'after':after,
        'while_held':held,'after_release':released,'production_source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'new_inodes':0,'content_writes':0,'native_EDA_launches':0}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--context',type=Path,required=True)
    parser.add_argument('--repair',type=Path,default=ROOT/'repair/advance_20261025_r3');parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    from genus_random.closure_budget import ClosureBudget
    from genus_random.remote import SSHTransport
    from genus_random.ledger import atomic_json
    budget=ClosureBudget(args.repair);phase=budget.active('P2_resources');context=json.loads(args.context.read_bytes())
    if context['owner_phase_start']!=phase['started_utc'] or context['owner_envelope_sha256']!=budget.envelope_sha256:raise ValueError('Probe owner differs')
    context['owner_deadline_utc']=min(phase['original_deadline_utc'],time.time()+budget.remaining('P2_resources'))
    helper=(ROOT/'src/genus_random/native_admission.py').read_bytes().decode()
    # Only this checked production-source helper is executed; no arbitrary CLI stdin.
    program=Path(__file__).read_bytes().decode();start=time.time()
    remote="""import json,sys,types,os,socket,pwd
p=json.load(sys.stdin);c=p['context'];assert socket.getfqdn()==c['host'] and os.getuid()==c['uid']
assert {0,1}.issubset(os.sched_getaffinity(0));os.sched_setaffinity(0,{0,1})
m=types.ModuleType('production_admission');exec(p['helper'],m.__dict__)
n={'existing_project_locks':m.existing_project_locks,'AdmissionDenied':m.AdmissionDenied}
exec(p['primitive'],n);print(json.dumps(n['probe_with_source'](c,p['helper'])))
"""
    primitive='import os,sys,time,subprocess,json,hashlib\n'+program[program.index('def probe_with_source'):program.index('\ndef main():')]
    receipt=json.loads(SSHTransport()._python(remote,data=json.dumps({'context':context,'helper':helper,'primitive':primitive}).encode(),timeout=min(25,budget.remaining('P2_resources'))))
    receipt['controller_elapsed_s']=time.time()-start;atomic_json(args.out,receipt)
    print(json.dumps({'result':receipt['result'],'native_EDA_launches':0}))
if __name__=='__main__':main()
