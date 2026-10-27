"""Bounded read-only source binding of exactly ten selected scientific inputs.

Liberty payloads are decompressed into the hashing stream, never written.
No native executable, remote staging, owner creation, or broad inventory runs.
"""
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
sys.path.insert(0, '/mnt/d/Cadence_projects/SHA256_ASAP7_UNBLOCK_20261026_R5/src')
from genus_random.remote import SSHTransport

SOURCE = r'''
import gzip,hashlib,json,os,signal,socket,getpass,time,re
from decimal import Decimal
from pathlib import Path
start=time.time()
def timed_out(*args): raise TimeoutError('Exact ten-input read exceeded 55 seconds')
signal.signal(signal.SIGALRM,timed_out);signal.alarm(55)
os.sched_setaffinity(0,{0,1})
base=Path('/courses/ee6693/tech/asap7/asap7sc7p5t_28')
stage=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R6/inputs/lib')
names=[('AO','211120'),('INVBUF','220122'),('OA','211120'),('SEQ','220123'),('SIMPLE','211120')]
selected=[]
for group,date in names:
 name='asap7sc7p5t_'+group+'_LVT_TT_nldm_'+date+'.lib'
 selected.append(('liberty_'+group,base/'LIB/NLDM'/(name+'.gz'),'vendor/tutorial_genus/lib/'+name,True,stage/name))
selected.append(('technology_LEF',base/'techlef_misc/asap7_tech_4x_201209.lef','vendor/tutorial_genus/techlef/asap7_tech_4x_201209.lef',False,None))
for group in ['L','R','SL']:
 name='asap7sc7p5t_28_'+group+'_4x_220121a.lef'
 selected.append(('cell_LEF_'+group,base/'LEF/scaled'/name,'vendor/tutorial_genus/lef/scaled/'+name,False,None))
selected.append(('QRC',base/'qrc/qrcTechFile_typ03_scaled4xV06','vendor/tutorial_genus/qrc/qrcTechFile_typ03_scaled4xV06',False,None))

def statrow(p):
 s=p.stat();return {'device':s.st_dev,'inode':s.st_ino,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns}

class HashReader:
 def __init__(self,f): self.f=f;self.hash=hashlib.sha256();self.bytes=0
 def read(self,n=-1):
  b=self.f.read(n);self.hash.update(b);self.bytes+=len(b);return b

def units(raw):
 text=raw.decode('utf-8','strict')
 text=re.sub(r'/\*.*?\*/','',text,flags=re.S)
 text=re.sub(r'//[^\n]*','',text)
 stop=re.search(r'\bcell\s*\(',text)
 header=text[:stop.start()] if stop else text
 facts={'capture_bytes':len(raw),'scope':'before first cell declaration in captured prefix','first_cell_boundary_found':bool(stop),'declarations':{}}
 for name in ['time_unit','voltage_unit','current_unit','pulling_resistance_unit','leakage_power_unit','capacitive_load_unit','nom_voltage','nom_temperature','nom_process']:
  values=re.findall(r'(?m)^\s*'+name+r'\s*(?::\s*([^;]+)|(\([^;]*\)))\s*;',header)
  facts['declarations'][name]=[(a or b).strip() for a,b in values]
 return facts

out={'schema':'asap7_exact_course_source_binding_v1','host':socket.getfqdn(),'user':getpass.getuser(),'uid':os.getuid(),
 'observed_utc':start,'scope':'Exactly ten requested scientific inputs, not a directory audit',
 'remote_writes':0,'native_EDA_launches':0,'owner_starts':0,'payloads_copied':False,
 'prospective_library_directory':str(stage),'prospective_directory_created':False,'entries':[],
 'source_complete':False,'deployment_complete':False}
try:
 for role,path,target,compressed,destination in selected:
  before=statrow(path);canonical=path.resolve(strict=True)
  h=hashlib.sha256();size=0;prefix=bytearray()
  with path.open('rb') as f:
   reader=HashReader(f)
   stream=gzip.GzipFile(fileobj=reader,mode='rb') if compressed else reader
   while True:
    chunk=stream.read(1024*1024)
    if not chunk:break
    h.update(chunk);size+=len(chunk)
    if len(prefix)<262144:prefix.extend(chunk[:262144-len(prefix)])
   if compressed:stream.close()
   # Bind all original source bytes, including any trailing gzip padding.
   while reader.read(1024*1024): pass
  after=statrow(path)
  if before!=after or reader.bytes!=after['bytes']:raise ValueError('Source changed while reading: '+str(path))
  if not compressed and (size!=after['bytes'] or h.hexdigest()!=reader.hash.hexdigest()):raise ValueError('Plain-input stream mismatch')
  runtime=str(destination) if compressed else str(canonical)
  row={'technology_role':role,'target':target,
   'source':{'path':str(path),'canonical':str(canonical),'sha256':reader.hash.hexdigest(),'bytes':reader.bytes,'stat_before':before,'stat_after':after},
   'content':{'sha256':h.hexdigest(),'bytes':size,'transform':'gzip_decompress' if compressed else 'identity'},
   'runtime':{'path':runtime,'status':'prospective_not_created_or_verified' if compressed else 'existing_readonly_course_source'},
   'technology_reference':{'path':runtime,'sha256':h.hexdigest(),'bytes':size,'technology_role':role,'target':target},
   'read_ended_utc':time.time()}
  if compressed:row['liberty_header_units']=units(bytes(prefix))
  elif role=='technology_LEF':
   header=bytes(prefix).decode('utf-8','strict')
   row['LEF_database_units']=[x.strip() for x in re.findall(r'(?m)^\s*DATABASE\s+MICRONS\s+([^;]+);',header)]
  out['entries'].append(row)
 out['source_complete']=len(out['entries'])==10
 out['technology_load_order']=[x['technology_role'] for x in out['entries']]
except Exception as e:
 out['error']={'type':type(e).__name__,'message':str(e)}
finally:
 signal.alarm(0);out['ended_utc']=time.time();out['elapsed_seconds']=out['ended_utc']-start
 print(json.dumps(out,sort_keys=True))
'''


if __name__ == '__main__':
    raw = SSHTransport()._python(SOURCE, timeout=62)
    value = json.loads(raw)
    output = OUT / 'source_manifest.json'
    with output.open('xb') as stream:
        stream.write(raw)
    print(json.dumps({'path': str(output), 'source_complete': value['source_complete'],
                      'count': len(value['entries']), 'elapsed_seconds': value['elapsed_seconds'],
                      'error': value.get('error')}))
