"""Derive descriptive mapped differences from accepted saved observations only.

This parser reads Genus's retained named-port netlist, not general Verilog. It
does not prove functional equivalence or infer that a reused instance name is a
particular optimization edit. Native proof/acceptance remains upstream.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def native_modules(path, leaf_count):
    text=path.read_text(encoding='utf-8');modules={}
    for m in re.finditer(r'(?ms)^module\s+(\w+)\s*\((.*?)\);(.*?)^endmodule',text):
        name,ports,body=m.groups();instances={}
        for i in re.finditer(r'(?ms)^\s*(\w+)\s+([^\s(]+)\s*\((.*?)\);',body):
            cell,instance,raw=i.groups()
            connections=re.findall(r'\.(\w+)\s*\(\s*([^()]+?)\s*\)',raw)
            if not connections:
                raise ValueError('Restricted reader requires named instance ports')
            remainder=re.sub(r'\.(\w+)\s*\(\s*([^()]+?)\s*\)','',raw)
            if remainder.strip(' \t\r\n,'):
                raise ValueError('Restricted reader did not cover every named instance port')
            if instance in instances or len(connections)!=len(dict(connections)):
                raise ValueError('Duplicate instance/port in retained netlist')
            instances[instance]={'cell':cell,'ports':{k:' '.join(v.split()) for k,v in connections}}
        modules[name]={'instances':instances,'module_ports':' '.join(ports.split()),
                       'assignments':[' '.join(x.split()) for x in re.findall(r'\bassign\s+([^;]+);',body)]}
    native_count=sum(i['cell'].endswith('_ASAP7_75t_L') for m in modules.values() for i in m['instances'].values())
    if native_count!=leaf_count:
        raise ValueError('Restricted netlist reader did not cover all saved leaf cells')
    return modules


def compare(snapshot, baseline_id, candidate_id, output):
    snapshot=Path(snapshot);index=read_json(snapshot/'evidence_index.json')
    with (snapshot/'trial_results.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    refs={r['path'].replace('\\','/'):r for r in index['inputs']}
    runs={};modules={};hist={};area={}
    for label,run in [('baseline',baseline_id),('candidate',candidate_id)]:
        selected=[r for r in rows if r['run_id']==run]
        if len(selected)!=1:raise ValueError('Exact trial absent or duplicated: '+run)
        r=selected[0]
        if not (r['epoch_id']==index['current_epoch_id'] and r['historical']=='false'
                and r['eligible_current_epoch']=='true' and r['accepted_receipt']=='true'
                and r['terminal']=='true' and r['pending']=='false' and r['classification']=='valid_feasible'
                and r['proof_status']=='pass' and r['proof_normal_completion']=='true'
                and r['proof_scope']=='original_rtl_to_final_netlist'):
            raise ValueError('Cannot produce a feasible mapped comparison from nonaccepted/nonfeasible evidence: '+run)
        directory=ROOT/'runs/remote'/r['operation_id'];sources=[]
        for file in ('leaf_areas.json','native/final.v','native/setup_worst.rpt'):
            p=directory/file;logical=p.relative_to(ROOT).as_posix();ref=refs.get(logical)
            if not ref or ref.get('binding_verified') is not True:
                raise ValueError('Snapshot lacks accepted binding: '+logical)
            if hashlib.sha256(p.read_bytes()).hexdigest()!=ref['sha256']:
                raise ValueError('Retained source differs from accepted snapshot: '+logical)
            sources.append(ref)
        leaves=read_json(directory/'leaf_areas.json');hist[label]=Counter(x['cell_type'] for x in leaves)
        area[label]={c:math.fsum(x['area_library_area'] for x in leaves if x['cell_type']==c) for c in hist[label]}
        if not math.isclose(math.fsum(area[label].values()),float(r['area_library_area']),abs_tol=1e-5):
            raise ValueError('Saved leaf area and accepted measurement differ')
        buckets={}
        for name,predicate in [('wrapper',lambda s:not s.startswith('core/')),
                              ('core_excluding_constants',lambda s:s.startswith('core/') and not s.startswith('core/k_constants_inst/')),
                              ('constants',lambda s:s.startswith('core/k_constants_inst/'))]:
            group=[x for x in leaves if predicate(x['instance'])]
            buckets[name]={'cells':len(group),'area':math.fsum(x['area_library_area'] for x in group)}
        path=(directory/'native/setup_worst.rpt').read_text()
        summary={key:(re.search(regex,path).group(1).strip() if re.search(regex,path) else None) for key,regex in {
            'startpoint':r'(?m)^\s*Startpoint:\s*(.+)$','endpoint':r'(?m)^\s*Endpoint:\s*(.+)$',
            'data_path_ps':r'Data Path:-\s+([\d.]+)','slack_ps':r'Slack:=\s+([-\d.]+)',
            'required_time_ps':r'Required Time:=\s+([\d.]+)'}.items()}
        runs[label]={'run_id':run,'recipe_id':r['recipe_id'],'variant_id':r['variant_id'],
                     'area':float(r['area_library_area']),'leaf_count':len(leaves),'buckets':buckets,
                     'dff_count':sum(n for c,n in hist[label].items() if c.startswith('DFF')),
                     'dff_area':math.fsum(a for c,a in area[label].items() if c.startswith('DFF')),
                     'complete_wall_s':float(r['complete_wall_s']),'measured_cpu_s':r['measured_cpu_s'],
                     'path_summary':summary,'sources':sources}
        modules[label]=native_modules(directory/'native/final.v',len(leaves))
    changes={}
    for module in sorted(modules['baseline'].keys()|modules['candidate'].keys()):
        ma=modules['baseline'].get(module,{});mb=modules['candidate'].get(module,{})
        a,b=ma.get('instances',{}),mb.get('instances',{})
        changed={name:{'baseline':a[name],'candidate':b[name]} for name in sorted(a.keys()&b.keys()) if a[name]!=b[name]}
        changes[module]={'baseline_instances':len(a),'candidate_instances':len(b),
                         'same_named_instance_equal_cell_and_ports':len(a.keys()&b.keys())-len(changed),
                         'removed_names':{n:a[n] for n in sorted(a.keys()-b.keys())},
                         'added_names':{n:b[n] for n in sorted(b.keys()-a.keys())},
                         'changed_shared_names':changed,'same_module_ports':ma.get('module_ports')==mb.get('module_ports'),
                         'same_assignments':ma.get('assignments')==mb.get('assignments')}
    output=Path(output)
    if (output/'observations.json').exists():
        previous=read_json(output/'observations.json')
        if (previous['runs']['baseline']['run_id'],previous['runs']['candidate']['run_id'])!=(baseline_id,candidate_id):
            raise ValueError('Output already describes different observations')
    output.mkdir(parents=True,exist_ok=True)
    with (output/'cell_area_delta.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['cell_type','baseline_count','candidate_count','count_delta','baseline_area','candidate_area','area_delta'])
        for cell in sorted(area['baseline'].keys()|area['candidate'].keys()):
            w.writerow([cell,hist['baseline'][cell],hist['candidate'][cell],hist['candidate'][cell]-hist['baseline'][cell],
                        area['baseline'].get(cell,0),area['candidate'].get(cell,0),round(area['candidate'].get(cell,0)-area['baseline'].get(cell,0),8)])
    result={'schema':'r9_descriptive_mapped_comparison_v1','snapshot':str(snapshot),'runs':runs,
            'candidate_minus_baseline_area':runs['candidate']['area']-runs['baseline']['area'],
            'module_connectivity_comparison':changes,'native_launches':0,'confirmed_gain_claim':False,
            'limits':'Shared names are identifiers, not proof of a causal optimization edit. Exact cell/port matches describe retained connectivity only; full-top proof is separately required. Name-prefix area buckets are not a semantic partition.'}
    (output/'observations.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'output':str(output),'area_delta':result['candidate_minus_baseline_area'],
                      'modules':{m:{k:v for k,v in c.items() if k not in ('added_names','removed_names','changed_shared_names')} for m,c in changes.items()}}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--snapshot',required=True,type=Path)
    p.add_argument('--baseline',required=True);p.add_argument('--candidate',required=True)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    compare(a.snapshot,a.baseline,a.candidate,a.output)
