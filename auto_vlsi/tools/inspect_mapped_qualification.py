"""Read-only bounded diagnostics of the completed original mapped proof."""
import json
import os
from pathlib import Path
import re
import sys

root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected mapped qualification root')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
def read(p): return json.loads(p.read_text())
context=root/'qualification_checks'
proof=context/'jobs/c2_original'
genus=context/'jobs/g0_original'
log=(context/'stages/c2_original/stdout.log').read_text(errors='strict')
sections={}
for name in ('environment','setup_design','unmapped_golden','unmapped_revised','verification'):
    start='\nSHA_LEC_REPORT_BEGIN '+name+'\n'; end='\nSHA_LEC_REPORT_END '+name+'\n'
    if start in log: sections[name]=log.split(start,1)[1].split(end,1)[0][:5000]
points=[]
for line in log.splitlines():
    if 'Non-equivalent' in line or 'Unmapped' in line or 'unmapped key' in line:
        points.append(line)
actual=(genus/'native/final.v').read_text()
cells={}
for name in re.findall(r'\b(\w+_ASAP7_75t_L)\s+\\?\S+\s*\(',actual): cells[name]=cells.get(name,0)+1
result={'binding':read(proof/'binding.json'),'proof_result':read(proof/'independent_proof.json') if (proof/'independent_proof.json').is_file() else None,
    'measurement':read(genus/'independent_measurement.json'),'sections':sections,'comparison_lines':points[:35],
    'genus_generated_lec':(genus/'native/rtl2final.lec.do').read_text()[:18000],
    'mapped_cell_types':cells,'netlist_header':actual[:2000]}
print(json.dumps(result,sort_keys=True))
