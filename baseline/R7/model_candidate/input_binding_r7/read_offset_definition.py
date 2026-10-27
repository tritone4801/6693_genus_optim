"""Exact installed LEF routing OFFSET excerpts, bounded read-only SSH."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
SOURCE=r'''
import json,re,html,time,hashlib,signal
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('12s OFFSET')));signal.alarm(12)
out=[]
for rel in ['lefdefref/Layer_Routing.html','lefdef6man/Layer_Routing.html','genus_attref/physical.html']:
 p=Path('/tools/cadence/GENUS/21.16/doc')/rel;r=p.read_bytes();txt=html.unescape(re.sub('<[^>]+>',' ',r.decode(errors='replace')));txt=re.sub(r'\s+',' ',txt)
 terms=[r'\bOFFSET\b',r'half.{0,90}pitch',r'offset.{0,100}default',r'default.{0,100}offset']
 out.append({'path':str(p),'bytes':len(r),'sha256':hashlib.sha256(r).hexdigest(),'sections':{term:[txt[max(0,m.start()-150):m.end()+1100] for m in list(re.finditer(term,txt,re.I))[:15]] for term in terms}})
print(json.dumps({'observed_utc':time.time(),'docs':out,'remote_writes':0,'native_EDA_launches':0}))
'''
raw=SSHTransport()._python(SOURCE,timeout=18)
out=Path(__file__).with_name('offset_definition.json')
with out.open('xb') as stream:stream.write(raw)
data=json.loads(raw)
print(json.dumps(data['docs'][:2]))
