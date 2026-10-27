"""Read exact installed documentation after the frozen failed first load."""
import json
from pathlib import Path
import sys
sys.path.insert(0, '/mnt/d/Cadence_projects/SHA256_ASAP7_UNBLOCK_20261026_R5/src')
from genus_random.remote import SSHTransport

SOURCE = r'''
import json,time,re,html,signal,os,socket,getpass
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('25s prerequisite lookup')))
signal.alarm(25);os.sched_setaffinity(0,{0,1})
base=Path('/tools/cadence/GENUS/21.16/doc')
paths=['genus_comref/physical.html','genus_attref/physical.html',
 'genus_physical/simple_ple_flow.html','genus_comref_legacy/physical.html',
 'genus_attref_legacy/physical.html','genus_messages/TUI_Error_Messages.html']
out={'host':socket.getfqdn(),'user':getpass.getuser(),'observed_utc':time.time(),
 'remote_writes':0,'native_EDA_launches':0,'files':[]}
for rel in paths:
 p=base/rel
 if not p.is_file():out['files'].append({'path':str(p),'absent':True});continue
 raw=p.read_text(errors='replace');text=html.unescape(re.sub('<[^>]+>',' ',raw));text=re.sub(r'\s+',' ',text)
 row={'path':str(p),'bytes':p.stat().st_size,'queries':{}}
 for term in ['report_ple','utilization','used','TUI-10']:
  matches=list(re.finditer(r'\b'+re.escape(term)+r'\b',text))
  row['queries'][term]={'matches':len(matches),'excerpts':[text[max(0,m.start()-350):m.end()+1500] for m in matches[:18]]}
 row['links']=sorted(set(re.findall(r'href=["\']([^"\']*(?:report_ple|utilization|layer|TUI-10)[^"\']*)',raw,re.I)))[:60]
 out['files'].append(row)
out['ended_utc']=time.time();print(json.dumps(out))
'''

if __name__ == '__main__':
    raw = SSHTransport()._python(SOURCE, timeout=32)
    output = Path(__file__).parent / 'installed_prerequisite_docs.json'
    with output.open('xb') as stream:
        stream.write(raw)
    for row in json.loads(raw)['files']:
        print(row['path'], {key: item['matches'] for key, item in row.get('queries', {}).items()})
