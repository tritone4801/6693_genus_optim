import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
source=r'''
import json,re,html,time,signal
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('15s sections')));signal.alarm(15)
out=[]
for rel,terms in [('genus_attref/physical.html',['site Attributes class','height height double','width width double']),('genus_comref/general.html',['unsuppress_msg','suppress_messages suppress_messages']),('genus_attref/general.html',['message Attributes count count'])]:
 p=Path('/tools/cadence/GENUS/21.16/doc')/rel
 txt=html.unescape(re.sub('<[^>]+>',' ',p.read_text(errors='replace')));txt=re.sub(r'\s+',' ',txt)
 for term in terms:
  matches=list(re.finditer(re.escape(term),txt))
  out.append({'path':str(p),'term':term,'count':len(matches),'excerpts':[txt[max(0,m.start()-150):m.end()+2700] for m in matches[-3:]]})
print(json.dumps({'observed_utc':time.time(),'sections':out,'remote_writes':0,'native_EDA_launches':0}))
'''
raw=SSHTransport()._python(source,timeout=20)
Path(__file__).with_name('site_message_sections.json').write_bytes(raw)
print(raw.decode())
