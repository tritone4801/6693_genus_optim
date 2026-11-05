"""Read selected installed physical command references; never starts EDA."""
import html
import json
import os
from pathlib import Path
import re
import sys

os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
base=Path('/tools/cadence/INNOVUS/21.16/doc')
results=[]
commands=sys.argv[1:] or ['write_sdc','set_multi_cpu_usage','get_multi_cpu_usage']
if len(commands)>5 or any(not re.fullmatch(r'[a-z_]+',command) for command in commands):
    raise RuntimeError('Unexpected installed command reference request')
for command in commands:
    candidates=[]
    for directory in ('TCRcom','innovusTCR','DBcom','innovusDBAref'):
        path=base/directory/(command+'.html')
        if path.is_file():
            raw=path.read_text(errors='replace')
            text=re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',raw)))
            candidates.append({'path':str(path),'bytes':path.stat().st_size,'excerpt':text[:35000]})
    results.append({'command':command,'references':candidates})
print(json.dumps({'scope':'read-only installed documentation, no EDA or capability claim','commands':results},sort_keys=True))
