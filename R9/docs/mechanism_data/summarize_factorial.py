"""Describe a fixed-recipe four-bit RTL table from an actual saved snapshot."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'docs/report_package'))
from research_figures import counts,feasible,frozen_catalog,truth


def summarize(snapshot,output,recipe='MME'):
    snapshot=Path(snapshot).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('Use a new output directory')
    if not output.is_relative_to(ROOT):raise ValueError('Derived output must stay under R9')
    index=json.loads((snapshot/'evidence_index.json').read_text(encoding='utf-8-sig'))
    catalog,catalog_ref=frozen_catalog(index)
    with (snapshot/'trial_results.csv').open(encoding='utf-8-sig',newline='') as stream:
        rows=[r for r in csv.DictReader(stream) if r.get('epoch_id')==index['current_epoch_id']
              and truth(r.get('eligible_current_epoch')) and not truth(r.get('historical'))
              and r.get('phase')!='qualification' and r['recipe_id']==recipe]
    domains=(('t1_add',('native','balanced')),('w_add',('native','balanced')),
             ('boolean',('native','factored')),('w_read',('indexed','decoded')))
    cells=[]
    for variant in catalog['variants']:
        if variant['proof_scope']!='same_state':continue
        transform=variant['transforms']
        if transform['w_schedule']!='original':raise ValueError('Unexpected same-state schedule')
        bits=tuple(values.index(transform[key]) for key,values in domains)
        group=[r for r in rows if r['variant_id']==variant['candidate_id']]
        if len({r['sources_sha256'] for r in group})>1 or len({r['recipe_sha256'] for r in group})>1:
            raise ValueError('Mixed source/recipe identities in one cell')
        values=[float(r['area_library_area']) for r in group if feasible(r)]
        valid=bool(group) and len(values)==len(group)
        cells.append(dict(zip(('T','W','B','D'),bits),variant_id=variant['candidate_id'],
                     counts=counts(group),all_attempts_feasible=valid,
                     area_median=statistics.median(values) if valid else None,
                     area_min=min(values) if valid else None,area_max=max(values) if valid else None,
                     run_ids=[r['run_id'] for r in group]))
    if len(cells)!=16 or len({(c['T'],c['W'],c['B'],c['D']) for c in cells})!=16:
        raise ValueError('Catalog does not describe the expected four-bit domain')
    cells.sort(key=lambda c:(c['T'],c['W'],c['B'],c['D']))
    original=next(c for c in cells if c['variant_id']=='original')
    denominator=original['area_min']
    for cell in cells:
        cell['delta_percent_from_min_original']=(100*(cell['area_median']-denominator)/denominator
            if denominator is not None and cell['area_median'] is not None else None)
    def ref(path):
        return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    measured=[c for c in cells if c['area_median'] is not None]
    result={'schema':'r9_descriptive_four_bit_table_v1','snapshot':str(snapshot),'recipe_id':recipe,
            'factors':dict(domains),'cells':cells,'minimum_original_area':denominator,
            'all_16_cells_feasible':all(c['all_attempts_feasible'] for c in cells),
            'observed_minimum':min(measured,key=lambda c:c['area_median']) if measured else None,
            'inputs':[ref(snapshot/'evidence_index.json'),ref(snapshot/'trial_results.csv'),catalog_ref,ref(Path(__file__))],
            'native_launches':0,'completion_claim':False,'confirmed_gain_claim':False,
            'limits':'Descriptive unequal adaptive repeats in one fixed recipe/model; no statistical significance or global-optimality claim.'}
    lines=[f'# Measured {recipe} binary RTL table','',
           'T/W: T1/W addition reassociation; B: Boolean factoring; D: decoded reading. 0=native, 1=transformed.',
           'Each cell is median library_area; F/I/X/P counts feasible/infeasible/nonqualified/pending. Numerical summaries are N/A if any attempt in that cell is nonfeasible.',
           '', '| T W / B D | 0 0 | 0 1 | 1 0 | 1 1 |','|---|---:|---:|---:|---:|']
    for t,w in ((0,0),(0,1),(1,0),(1,1)):
        labels=[]
        for b,d in ((0,0),(0,1),(1,0),(1,1)):
            c=next(c for c in cells if (c['T'],c['W'],c['B'],c['D'])==(t,w,b,d))
            count='/'.join(str(c['counts'][k]) for k in ('F','I','X','P'))
            labels.append((f"{c['area_median']:.5f}" if c['area_median'] is not None else 'N/A')+'; '+count)
        lines.append('| '+f'{t} {w}'+' | '+' | '.join(labels)+' |')
    lines+=['',result['limits'],'This table does not select or confirm a winner. The structural variants and other recipes remain in the full trial CSV.','']
    output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (output/'table.md').write_text('\n'.join(lines),encoding='utf-8')
    columns=['T','W','B','D','variant_id','area_median','area_min','area_max','delta_percent_from_min_original','all_attempts_feasible','counts','run_ids']
    with (output/'table.csv').open('x',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
        for cell in cells:writer.writerow({k:json.dumps(cell[k]) if isinstance(cell[k],(list,dict)) else cell[k] for k in columns})
    return {'output':str(output),'all_16_cells_feasible':result['all_16_cells_feasible'],
            'observed_minimum':result['observed_minimum']['variant_id'] if measured else None,'native_launches':0,'completion_claim':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',required=True,type=Path);parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--recipe',default='MME')
    args=parser.parse_args();print(json.dumps(summarize(args.snapshot,args.output,args.recipe)))
