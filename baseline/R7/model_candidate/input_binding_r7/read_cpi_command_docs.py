"""Bounded command-definition read for commit_power_intent."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
SOURCE=r'''
import json,re,html,time,signal,hashlib
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('12s command docs')));signal.alarm(12)
out=[]
for p in Path('/tools/cadence/GENUS/21.16/doc/genus_comref').glob('*.html'):
 raw=p.read_bytes()
 if b'commit_power_intent' not in raw:continue
 text=html.unescape(re.sub('<[^>]+>',' ',raw.decode(errors='replace')));text=re.sub(r'\s+',' ',text)
 found=list(re.finditer('commit_power_intent',text))
 out.append({'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'sections':[text[max(0,m.start()-100):m.end()+3000] for m in found[:5]]})
print(json.dumps({'observed_utc':time.time(),'docs':out,'remote_writes':0,'native_EDA_launches':0}))
'''
raw=SSHTransport()._python(SOURCE,timeout=18)
out=Path(__file__).with_name('cpi_command_docs.json')
with out.open('xb') as stream:stream.write(raw)
print(json.dumps({'file':str(out),'docs':[r['path'] for r in json.loads(raw)['docs']]}))
