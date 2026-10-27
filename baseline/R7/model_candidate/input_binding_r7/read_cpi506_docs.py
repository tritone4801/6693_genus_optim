"""Bounded installed CPI-506 documentation read; no EDA or remote write."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
SOURCE=r'''
import json,re,html,time,signal,hashlib
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('12s CPI docs')));signal.alarm(12)
base=Path('/tools/cadence/GENUS/21.16/doc');out=[]
paths=[base/'genus_messages/CPI_Warning_Messages.html']
paths += list((base/'genus_comref').glob('*power*.html'))
for p in paths:
 if not p.is_file():out.append({'path':str(p),'missing':True});continue
 raw=p.read_bytes();text=html.unescape(re.sub('<[^>]+>',' ',raw.decode(errors='replace')));text=re.sub(r'\s+',' ',text)
 matches={}
 for term in ['CPI-506','commit_power_intent','no power intent']:
  found=list(re.finditer(re.escape(term),text,re.I))
  if found:matches[term]=[text[max(0,m.start()-200):m.end()+2400] for m in found[:5]]
 out.append({'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'matches':matches})
print(json.dumps({'observed_utc':time.time(),'docs':out,'remote_writes':0,'native_EDA_launches':0}))
'''
raw=SSHTransport()._python(SOURCE,timeout=18)
out=Path(__file__).with_name('cpi506_docs.json')
with out.open('xb') as stream:stream.write(raw)
print(raw.decode())
