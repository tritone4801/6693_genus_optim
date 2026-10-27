"""Bounded current installed documentation lookup; no native EDA or remote write."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.remote import SSHTransport
SOURCE = r'''
import json,re,html,time,signal,os
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('20s docs read')))
signal.alarm(20);os.sched_setaffinity(0,{0,1})
base=Path('/tools/cadence/GENUS/21.16/doc');files=[]
for folder in ['genus_attref','genus_comref']:
 d=base/folder
 candidates=[p for p in d.glob('*.html') if any(s in p.name.lower() for s in ['physical','message','general','database'])]
 for p in candidates[:12]:
  raw=p.read_text(errors='replace');txt=html.unescape(re.sub('<[^>]+>',' ',raw));txt=re.sub(r'\s+',' ',txt)
  row={'path':str(p),'bytes':p.stat().st_size,'matches':{}}
  for term in ['site_size','physical_site','sites','site','max_print_count','set_message','message_print','max_print']:
   matches=list(re.finditer(r'\b'+re.escape(term)+r'\b',txt,re.I))
   if matches:row['matches'][term]={'count':len(matches),'excerpts':[txt[max(0,m.start()-180):m.end()+1000] for m in matches[:10]]}
  if row['matches']:files.append(row)
print(json.dumps({'host':socket.getfqdn(),'user':getpass.getuser(),'observed_utc':time.time(),'files':files,'remote_writes':0,'native_EDA_launches':0}))
'''
raw = SSHTransport()._python(SOURCE, timeout=27)
out = Path(__file__).with_name('site_message_docs.json')
with out.open('xb') as stream: stream.write(raw)
print(json.dumps([{'path':r['path'],'terms':list(r['matches'])} for r in json.loads(raw)['files']]))
