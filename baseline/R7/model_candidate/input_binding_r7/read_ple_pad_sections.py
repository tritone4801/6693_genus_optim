"""Read selected native documentation sections only; no EDA or remote writes."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
SOURCE=r'''
import json,re,html,time,signal,os,hashlib
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('25s docs sections')))
signal.alarm(25);os.sched_setaffinity(0,{0,1})
base=Path('/tools/cadence/GENUS/21.16/doc');out=[]
requests=[('lefdefref/Layer_Routing.html',[r'OFFSET distance',r'half.*?pitch',r'default.*?offset',r'SPACINGTABLE PARALLELRUNLENGTH',r'last row',r'minimum spacing']),('genus_physical/simple_ple_flow.html',[r'site size',r'site_size'])]
for p in list((base/'genus_attref').glob('*.html'))+list((base/'genus_comref').glob('*.html')):
 requests.append((str(p.relative_to(base)),[r'site_size',r'site size',r'cell height',r'row height']))
for name,terms in requests:
 p=base/name;r=p.read_bytes();txt=html.unescape(re.sub('<[^>]+>',' ',r.decode(errors='replace')));txt=re.sub(r'\s+',' ',txt)
 matches={}
 for term in terms:
  found=list(re.finditer(term,txt,re.I))
  if found:matches[term]={'count':len(found),'excerpts':[txt[max(0,m.start()-300):m.end()+2600] for m in found[:6]]}
 if matches:out.append({'path':str(p),'sha256':hashlib.sha256(r).hexdigest(),'bytes':len(r),'matches':matches})
print(json.dumps({'observed_utc':time.time(),'remote_writes':0,'native_EDA_launches':0,'docs':out}))
'''
raw=SSHTransport()._python(SOURCE,timeout=30)
out=Path(__file__).with_name('ple_pad_sections.json')
with out.open('xb') as stream:stream.write(raw)
print(json.dumps({'output':str(out),'docs':[{'path':d['path'],'terms':list(d['matches'])} for d in json.loads(raw)['docs']]}))
