"""Bounded read-only installed PLE/LEF documentation and exact Pad source block."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.remote import SSHTransport

SOURCE = r'''
import json,re,html,time,signal,os,hashlib
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('25s source/docs')))
signal.alarm(25);os.sched_setaffinity(0,{0,1})
base=Path('/tools/cadence/GENUS/21.16/doc')
tech=Path('/courses/ee6693/tech/asap7/asap7sc7p5t_28/techlef_misc/asap7_tech_4x_201209.lef')
raw=tech.read_bytes();txt=raw.decode()
pad=re.search(r'^LAYER\s+Pad\b.*?^END\s+Pad\b',txt,re.M|re.S)
out={'observed_utc':time.time(),'remote_writes':0,'native_EDA_launches':0,
 'technology_source':{'path':str(tech),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'Pad_block':pad.group(0) if pad else None},
 'documentation_folders':[p.name for p in base.iterdir() if p.is_dir() and any(s in p.name.lower() for s in ['lef','def','phys','ple'])], 'docs':[]}
paths=[base/'genus_comref/physical.html',base/'genus_attref/physical.html']
for folder in out['documentation_folders']:
 paths += list((base/folder).glob('*.html'))[:20]
for p in paths:
 if not p.is_file():continue
 r=p.read_bytes();plain=html.unescape(re.sub('<[^>]+>',' ',r.decode(errors='replace')));plain=re.sub(r'\s+',' ',plain)
 row={'path':str(p),'sha256':hashlib.sha256(r).hexdigest(),'bytes':len(r),'matches':{}}
 for term in ['report_ple','site size','site_size','OFFSET','SPACINGTABLE']:
  matches=list(re.finditer(re.escape(term),plain,re.I))
  if matches:row['matches'][term]={'count':len(matches),'excerpts':[plain[max(0,m.start()-250):m.end()+2000] for m in matches[-8:]]}
 if row['matches']:out['docs'].append(row)
print(json.dumps(out))
'''
raw = SSHTransport()._python(SOURCE, timeout=30)
output = Path(__file__).with_name('ple_pad_docs.json')
with output.open('xb') as stream:
    stream.write(raw)
data = json.loads(raw)
print(json.dumps({'output':str(output),'Pad_block':data['technology_source']['Pad_block'],
 'folders':data['documentation_folders'],'docs':[{'path':r['path'],'terms':list(r['matches'])} for r in data['docs']]}))
