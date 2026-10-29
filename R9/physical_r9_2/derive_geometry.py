"""Derive one fixed site-aligned floorplan from selected-baseline leaf cells.

The LEF facts are bounded read-only source observations, not native model
qualification. Every later physical candidate reuses the exact resulting plan.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'runtime/src'))
from genus_random.remote import SSHTransport
from adapter.build_plan import PORTS

def observe_lef():
    selected=json.loads((ROOT.parent/'config/native_inputs/selected_inputs.json').read_bytes())
    row=next(r for r in selected['inputs'] if r['technology_role']=='cell_LEF_L')
    source='''import sys,json,hashlib,re
from pathlib import Path
r=json.loads(sys.argv[1]);raw=Path(r['path']).read_bytes()
if len(raw)!=r['bytes'] or hashlib.sha256(raw).hexdigest()!=r['sha256']:raise ValueError('Selected LVT LEF changed')
t=raw.decode();sites={}
for m in re.finditer(r'(?ms)^SITE\\s+(\\S+)\\s+(.*?)^END\\s+\\1\\s*$',t):
 z=re.search(r'\\bSIZE\\s+([0-9.]+)\\s+BY\\s+([0-9.]+)\\s*;',m[2])
 if z:sites[m[1]]=[float(z[1]),float(z[2])]
cells={}
for m in re.finditer(r'(?ms)^MACRO\\s+(\\S+)\\s+(.*?)^END\\s+\\1\\s*$',t):
 z=re.search(r'\\bSIZE\\s+([0-9.]+)\\s+BY\\s+([0-9.]+)\\s*;',m[2])
 if z:cells[m[1]]=[float(z[1]),float(z[2])]
print(json.dumps({'schema':'r9_physical_lef_geometry_v1','source':r,'sites':sites,'cells':cells,'native_qualification':False}))
'''
    return json.loads(SSHTransport()._python(source,json.dumps(row),timeout=20))

def derive(leaves,facts):
    if facts.get('schema')!='r9_physical_lef_geometry_v1' or facts.get('native_qualification') is not False:
        raise ValueError('Source LEF geometry facts required')
    site='asap7sc7p5t';width,height=facts['sites'][site]
    if [width,height]!=[.216,1.08]:raise ValueError('Original 4x site changed')
    area=0.;seen=set()
    for row in leaves:
        name=row['instance'];cell=row['cell_type']
        if name in seen or not cell.endswith('_ASAP7_75t_L'):raise ValueError('Duplicate/foreign baseline leaf')
        seen.add(name)
        x,y=facts['cells'][cell];area+=x*y
    if not seen or not math.isfinite(area) or area<=0:raise ValueError('No baseline physical cell area')
    # 0.30 baseline utilization, upward site rounding, fixed 8.64 margin.
    side=math.sqrt(area/.30)
    core_w=math.ceil(side/width)*width;core_h=math.ceil(side/height)*height
    margin=8.64;w=round(core_w+2*margin,6);h=round(core_h+2*margin,6)
    geometry={'site':site,'die_box':[0,0,w,h],'io_box':[0,0,w,h],
              'core_box':[margin,margin,round(margin+core_w,6),round(margin+core_h,6)]}
    pins=[]
    groups=[PORTS[i::4] for i in range(4)]
    for side,names in enumerate(groups):
        length=h if side in (0,2) else w
        for index,name in enumerate(names,1):
            position=round(round((margin+(length-2*margin)*index/(len(names)+1))/.144)*.144,6)
            x,y=[(0,position),(position,h),(w,position),(position,0)][side]
            pins.append({'name':name,'x':x,'y':y,'layer':'M2' if side in (0,2) else 'M3'})
    return {'geometry':geometry,'pins':pins,'basis':{
        'baseline_leaf_count':len(seen),'baseline_lef_area':area,'nominal_utilization':.30,
        'core_rule':'square area/0.30 rounded up independently to site columns/rows',
        'fixed_margin':margin,'source_lef':facts['source'],
        'pin_rule':'public ordered bits modulo four sides, evenly spaced and rounded to0.144 coordinate pitch'}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observe-lef',action='store_true');p.add_argument('--facts',type=Path)
    p.add_argument('--baseline-leaves',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.observe_lef:value=observe_lef()
    else:
        if not a.facts or not a.baseline_leaves:p.error('Need --facts and --baseline-leaves')
        value=derive(json.loads(a.baseline_leaves.read_bytes()),json.loads(a.facts.read_bytes()))
    with a.output.open('x') as f:json.dump(value,f,indent=2);f.write('\n')

if __name__=='__main__':main()
