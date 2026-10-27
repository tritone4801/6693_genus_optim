"""Read only the installed quota manual/version; no permission or quota changes."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
from genus_random.ledger import atomic_json
SOURCE=r'''import os,gzip,hashlib,json,subprocess,time
from pathlib import Path
os.sched_setaffinity(0,{0,1})
result={'observed_utc':time.time(),'documents':[],'remote_writes':0}
q=subprocess.run(['quota','--version'],capture_output=True,text=True,timeout=10,env=dict(os.environ,LC_ALL='C'))
result['version']={'returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr}
for name in ['/usr/share/man/man1/quota.1.gz','/usr/share/man/man1/quota.1']:
 p=Path(name)
 if p.is_file():
  raw=p.read_bytes(); data=gzip.decompress(raw) if name.endswith('.gz') else raw
  result['documents'].append({'path':name,'sha256':hashlib.sha256(raw).hexdigest(),'text':data.decode('utf-8','replace')})
print(json.dumps(result))
'''
result=json.loads(SSHTransport()._python(SOURCE,timeout=25))
atomic_json(ROOT/'repair/storage_mapping_20261024_r2/assessments/installed_quota_documentation.json',result)
print(json.dumps({'status':'received','documents':len(result['documents']),'version':result['version']}))
