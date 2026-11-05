"""Bounded read-only discovery of installed physical command references."""
import json
import os
from pathlib import Path
import re
import time

os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
base=Path('/tools/cadence/INNOVUS/21.16/doc')
directories=[{'name':p.name,'directory':p.is_dir()} for p in base.iterdir()]
roots=[base/n for n in ('TCRcom','innovusTCR','DBcom','innovusDBAref') if (base/n).is_dir()]
files=[]
for root in roots:
    for p in root.iterdir():
        if p.is_file() and p.suffix.lower() in ('.html','.htm','.txt'):
            files.append(p)
results=[]
for p in files:
    if p.stat().st_size>30*1024**2:
        continue
    raw=p.read_text(errors='replace')
    m=re.search(r'(?i)(?:id|name)=["\'][^"\']*write_sdc[^"\']*["\']',raw)
    if m:
        excerpt=raw[max(0,m.start()-100):m.start()+18000]
        text=re.sub(r'<[^>]+>',' ',excerpt)
        text=re.sub(r'\s+',' ',text)
        results.append({'path':str(p),'bytes':p.stat().st_size,'write_sdc_excerpt':text[:4500]})
print(json.dumps({'schema_version':'auto_vlsi.physical_document_sources.v1','observed_utc':time.time(),
    'base':str(base),'directories':directories,'matched_references':results[:3],'eda_started':False},sort_keys=True))
