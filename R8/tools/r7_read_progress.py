"""Bounded read-only status and log tail for declared R7 fixed children."""
import argparse
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('operation')
a=p.parse_args()
if not re.fullmatch(r'r7_(?:repair_)?fixed_(?:MMM_[123]|HHH|HME)_(?:syn|lec)',a.operation):
    raise ValueError('Declared fixed child only')
source='''import json,sys
from pathlib import Path
p=Path(sys.argv[1]); result={"operation":p.name,"read_only":True}
if (p/'state.json').is_file():
 state=json.loads((p/'state.json').read_bytes())
 result['state']={k:state.get(k) for k in ('status','started_utc','ended_utc','elapsed_seconds','returncode')}
for name in ('stdout.log','stderr.log'):
 f=p/name
 if f.is_file():
  with f.open('rb') as stream:
   stream.seek(max(0,f.stat().st_size-2500))
   result[name]=stream.read(2500).decode('utf-8',errors='replace')
print(json.dumps(result))
'''
print(SSHTransport()._python(source,'/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R7/operations/'+a.operation,timeout=20).decode())
