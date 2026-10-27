"""One bounded read of exact selected LEF/Liberty fields and installed messages."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.remote import SSHTransport
SOURCE = r'''
import gzip,hashlib,json,os,signal,time,re,html,sys
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('35s source lookup')))
signal.alarm(35);os.sched_setaffinity(0,{0,1})
refs=json.loads(sys.argv[1]);out={'schema':'r7_source_warning_facts_v1','host':socket.getfqdn(),'user':getpass.getuser(),'uid':os.getuid(),'observed_utc':time.time(),'sources':[],'remote_writes':0,'native_EDA_launches':0}
for ref in refs:
 p=Path(ref['path']);raw=p.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=ref['sha256'] or len(raw)!=ref['bytes']:raise ValueError('Selected source changed')
 role=ref['technology_role'];row={'reference':ref}
 if role.startswith('cell_LEF') or role=='technology_LEF':
  text=raw.decode();clean=re.sub(r'#.*','',text)
  row['sites']=[{'name':m[1],'declaration':m[2].strip()} for m in re.finditer(r'(?ms)^\s*SITE\s+(\S+)\s*\n(.*?)^\s*END\s+\1\s*$',clean)]
  row['macros']=re.findall(r'(?m)^\s*MACRO\s+(\S+)\s*$',clean)
  if role=='technology_LEF':
   row['routing_parameters']={}
   for m in re.finditer(r'(?ms)^\s*LAYER\s+(\S+)\s*\n(.*?)^\s*END\s+\1\s*$',clean):
    if not re.search(r'\bTYPE\s+ROUTING\s*;',m[2]):continue
    fields={key:re.findall(r'\b'+key+r'\s+([^;]+);',m[2]) for key in ('WIDTH','PITCH','OFFSET','SPACING','EDGECAPACITANCE','CPERSQDIST','RPERSQ')}
    row['routing_parameters'][m[1]]=fields
 elif role.startswith('liberty_'):
  text=gzip.decompress(raw).decode();text=re.sub(r'/\*.*?\*/','',text,flags=re.S);text=re.sub(r'//[^\n]*','',text)
  row['cells']=re.findall(r'\bcell\s*\(\s*"?([^\s"()]+)"?\s*\)',text)
 out['sources'].append(row)
base=Path('/tools/cadence/GENUS/21.16/doc')
out['docs']=[]
for rel,terms in [('genus_messages/PHYS_Error_Messages.html',['PHYS-12','PHYS-13','PHYS-14','PHYS-15','PHYS-24','PHYS-106','PHYS-279']),('genus_attref/messages.html',['max_print_count','message_max_print_count','message','print_count']),('genus_physical/simple_ple_flow.html',['Site size','site','qrc_tech_file'])]:
 p=base/rel
 if not p.is_file():out['docs'].append({'path':str(p),'absent':True});continue
 raw=p.read_bytes();text=html.unescape(re.sub('<[^>]+>',' ',raw.decode(errors='replace')));text=re.sub(r'\s+',' ',text)
 out['docs'].append({'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'excerpts':{term:[text[max(0,m.start()-100):m.end()+1600] for m in list(re.finditer(re.escape(term),text))[:4]] for term in terms}})
out['ended_utc']=time.time();print(json.dumps(out))
'''
refs=json.loads((ROOT/'model_candidate/input_binding/direct_source_references.json').read_bytes())['inputs']
refs=[r for r in refs if r['technology_role']!='QRC']
raw=SSHTransport()._python(SOURCE,json.dumps(refs),timeout=42)
out=Path(__file__).with_name('sources')/'r7_warning_source_facts.json'
out.write_bytes(raw)
data=json.loads(raw)
print(json.dumps({'elapsed_s':data['ended_utc']-data['observed_utc'],'sources':len(data['sources']),'docs':len(data['docs']),
 'sites':{r['reference']['technology_role']:r.get('sites') for r in data['sources'] if r.get('sites')},
 'cell_counts':{r['reference']['technology_role']:len(r.get('cells',r.get('macros',[]))) for r in data['sources']}}))
