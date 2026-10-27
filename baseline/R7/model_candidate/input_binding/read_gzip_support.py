"""Targeted installed Genus 21.16 library gzip support lookup; read-only."""
import json
from pathlib import Path
import sys
sys.path.insert(0, '/mnt/d/Cadence_projects/SHA256_ASAP7_UNBLOCK_20261026_R5/src')
from genus_random.remote import SSHTransport

SOURCE = r'''
import json,time,re,html,signal,os,socket,getpass
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('20s targeted gzip docs')))
signal.alarm(20);os.sched_setaffinity(0,{0,1})
base=Path('/tools/cadence/GENUS/21.16/doc')
paths=['genus_attref/library.html','genus_attref/inout.html','genus_comref/inout.html',
       'genus_attref_legacy/library.html','genus_attref_legacy/inout.html','genus_comref_legacy/inout.html']
out={'host':socket.getfqdn(),'user':getpass.getuser(),'observed_utc':time.time(),
     'remote_writes':0,'native_EDA_launches':0,'files':[]}
for rel in paths:
 p=base/rel;raw=p.read_text(errors='replace')
 text=html.unescape(re.sub('<[^>]+>',' ',raw));text=re.sub(r'\s+',' ',text)
 matches=list(re.finditer(r'gzip|\.gz\b|compressed',text,re.I))
 out['files'].append({'path':str(p),'bytes':p.stat().st_size,'matches':len(matches),
 'excerpts':[text[max(0,m.start()-550):m.end()+1000] for m in matches[:20]],
 'links':sorted(set(re.findall(r'href=["\']([^"\']*(?:read_lib|library)[^"\']*)',raw,re.I)))[:40]})
out['ended_utc']=time.time();print(json.dumps(out))
'''

if __name__ == '__main__':
    raw = SSHTransport()._python(SOURCE, timeout=28)
    output = Path(__file__).parent / 'genus_gzip_support.json'
    with output.open('xb') as stream:
        stream.write(raw)
    for row in json.loads(raw)['files']:
        print(row['path'], row['matches'])
        for excerpt in row['excerpts']:
            print(excerpt)
