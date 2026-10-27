"""Exactly three authorized executable byte reads; no EDA or remote writes."""
import json
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
from genus_random.remote import SSHTransport

source='''import hashlib,json,time,socket,getpass
from pathlib import Path
paths=['/tools/cadence/GENUS/21.16/bin/genus','/tools/cadence/CONFRML/21.20/bin/lec','/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python']
rows=[]
for name in paths:
 p=Path(name);before=p.stat();raw=p.read_bytes();after=p.stat()
 assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
 rows.append({'path':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
print(json.dumps({'schema':'r7_fixed_tool_snapshot_v1','real_remote_observation':True,'host':socket.getfqdn(),'user':getpass.getuser(),'observed_utc':time.time(),'tools':rows,'remote_writes':0,'EDA_launches':0}))
'''
raw=SSHTransport()._python(source,timeout=30)
value=json.loads(raw)
path=Path(__file__).with_name('tool_snapshot.json')
with path.open('x') as stream:
 json.dump(value,stream,sort_keys=True,indent=2);stream.write('\n')
print(json.dumps(value))
