"""Read bounded installed modeling documentation and exact failed key points."""
import html
import json
import os
from pathlib import Path
import re
import sys

os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
path=Path('/tools/cadence/CONFRML/21.20/doc/Conformal_Ref/LEC_Ref_commands.html')
text=re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',path.read_text(errors='replace'))))
refs={}
for term in ('SEQ_CONSTANT_X_TO','SEQ_CONSTANT','HIER_SEQ_MERGE','INVERTED_MAPPING'):
    matches=list(re.finditer(r'(?i)'+term.replace('_',r'[_ ]+'),text))
    refs[term]=[text[max(0,m.start()-160):m.start()+1700] for m in matches[:8]]
root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected completed mapped proof root')
log=(root/'qualification_checks/stages/c2_original/stdout.log').read_text()
windows=[]
for m in re.finditer(r'(?m)^Unmapped points:',log): windows.append(log[m.start():m.start()+1500])
sys.path.insert(0,str(root))
from R9.native.scientific import preservation_merge as flat
comparison=flat._section(log,'comparison')
points,merges=flat._comparison_points(comparison)
failed=[p for p in points if p['status'].lower().startswith('non-equivalent')]
print(json.dumps({'documentation':str(path),'modeling_references':refs,'unmapped_windows':windows[:2],
    'failed_examples':failed[:12],'failed_golden_groups':sorted({p['golden'][4].split('/')[1] if '/' in p['golden'][4] else p['golden'][4] for p in failed})},sort_keys=True))
