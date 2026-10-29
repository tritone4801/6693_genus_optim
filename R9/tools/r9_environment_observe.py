"""Read declared tool/technology identities; version probes may create tool temp files."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime/src'))
from genus_random.remote import SSHTransport
from r9_config import PRESTART_FACTS

REMOTE=r'''
import json,sys,hashlib,time,subprocess,re,getpass,socket,os
from pathlib import Path
request=json.loads(sys.stdin.buffer.read())
def ref(row):
 p=Path(row['path']);h=hashlib.sha256()
 with p.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
 value=dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
 if any(value[k]!=row[k] for k in ('bytes','sha256')):raise ValueError('Declared content changed: '+str(p))
 return value
tools=[]
for row in request['tools']:
 value=ref(row)
 if Path(row['path']).name in ('genus','lec'):
  result=subprocess.run([row['path'],'-version'],capture_output=True,text=True,timeout=20)
  value['version_output']=result.stdout+result.stderr
  value['version_exit_code']=result.returncode
  match=re.search(r'\b(21\.(?:16|20)[-\w.]*)',value['version_output'])
  value['version']=match.group(1) if match else None
 else:value['version']='python_runtime_content_bound'
 tools.append(value)
print(json.dumps(dict(schema='r9_1_environment_observation_v1',synthetic=False,
 host=socket.getfqdn(),user=getpass.getuser(),uid=os.getuid(),observed_at=time.time(),
 tools=tools,inputs=[ref(r) for r in request['inputs']],native_EDA_workloads_started=0,
 version_probe_invocations=2,remote_tool_temporary_writes='tool_version_probe_may_initialize_temp_directory')))
'''


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ValueError('Use a new observation path')
    preparation=json.loads((ROOT.parent/'R8/control/trial_preparation/preparation.json').read_bytes())
    selected=json.loads((ROOT.parent/'baseline/R7/model_candidate/input_binding_r7/selected_inputs.json').read_bytes())
    request={'tools':preparation['tools'],'inputs':selected['inputs']+[selected[k] for k in ('loading_script','layer_map')]}
    result=json.loads(SSHTransport()._python(REMOTE,data=json.dumps(request).encode(),timeout=55))
    facts=PRESTART_FACTS;raw=facts.read_bytes()
    result['prestart_facts']={'path':facts.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'path':str(a.output),'tools':result['tools'],'input_count':len(result['inputs'])}))


if __name__=='__main__':main()
