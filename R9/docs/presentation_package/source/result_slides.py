"""Editable result tables from one saved snapshot; no native execution."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'docs/report_package'))
from research_figures import aggregate,feasible,frozen_catalog,truth
from physical_results import build_physical_report


def _ref(path):
    path=Path(path);raw=path.read_bytes()
    return {'path':str(path.resolve()),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def _cell(group):
    value=aggregate(group)
    count=' '.join(str(value['counts'][key])+key for key in ('F','I','X','P'))
    return (f"{value['median']:.5f}" if value['valid'] else 'N/A')+'\n'+count,value


def _locks(index,kind):
    return [item['value'] for item in index.get('selection_records',{}).values() if item.get('kind')==kind]


def build_result_slides(snapshot,index,trials,selected):
    snapshot=Path(snapshot).resolve()
    snapshot_ref='R9/'+snapshot.relative_to(ROOT).as_posix()
    catalog,catalog_ref=frozen_catalog(index)
    rows=[row for row in trials if row.get('epoch_id')==index['current_epoch_id']
          and truth(row.get('eligible_current_epoch')) and not truth(row.get('historical'))
          and row.get('phase')!='qualification']
    domains=(('t1_add',('native','balanced')),('w_add',('native','balanced')),
             ('boolean',('native','factored')),('w_read',('indexed','decoded')))
    cells={}
    for variant in catalog['variants']:
        if variant['proof_scope']!='same_state':continue
        transform=variant['transforms']
        if transform['w_schedule']!='original':raise ValueError('Unexpected same-state schedule')
        bits=tuple(values.index(transform[key]) for key,values in domains)
        if bits in cells:raise ValueError('Repeated four-bit catalog cell')
        group=[r for r in rows if r['variant_id']==variant['candidate_id'] and r['recipe_id']==selected]
        cells[bits]=_cell(group)
    if len(cells)!=16:raise ValueError('Expected sixteen catalog combinations')
    table=[['T W / B D','0 0','0 1','1 0','1 1']]
    for t,w in ((0,0),(0,1),(1,0),(1,1)):
        table.append([f'{t} {w}']+[cells[t,w,b,d][0] for b,d in ((0,0),(0,1),(1,0),(1,1))])
    valid=sum(value['valid'] for _,value in cells.values())
    matrix={'kind':'factorial_results','title':f'Same-state RTL combinations under {selected or "the unlocked recipe"}',
        'lead':f'{valid}/16 cells have only qualified feasible observations in this snapshot.',
        'table':table,
        'definitions':'T/W: addition reassociation. B: Boolean factoring. D: decoded W read.\n0 = original form. 1 = transformed form.',
        'closing':'Median library_area; F/I/X/P = feasible / infeasible / nonqualified / pending.',
        'notes':'Every cell includes all attempted current-epoch observations at its exact RTL and recipe identity, across B/E/C. A pending or nonfeasible attempt makes the numeric cell N/A. The adaptive repeats are unequal and do not establish statistical significance. This table covers the sixteen same-state combinations only. Rotate16 remains separate, and queue variants may remain unmeasured. A smaller screening area is not an independently confirmed result.',
        'sources':[snapshot_ref+'/trial_results.csv','R9/'+Path(catalog_ref['path']).relative_to(ROOT).as_posix()]}

    winner_locks=_locks(index,'winner_lock')
    if len(winner_locks)>1:raise ValueError('Multiple winner locks')
    candidate=(winner_locks[0].get('candidate') or {}) if winner_locks else {}
    eligible=[r for r in rows if r['phase']=='screen_and_refine' and feasible(r)]
    if not candidate and eligible:
        best=min(eligible,key=lambda r:(float(r['area_library_area']),r['run_id']))
        candidate={key:best[key] for key in ('variant_id','sources_sha256')}
    variant=candidate.get('variant_id');source=candidate.get('sources_sha256')
    crossed=[['Recipe','Original area','Candidate area','Candidate − original','F/I/X/P (orig.; cand.)']]
    for recipe in ('MMM','MME','HHE'):
        original=aggregate([r for r in rows if r['variant_id']=='original' and r['recipe_id']==recipe])
        other=aggregate([r for r in rows if r['variant_id']==variant and r['sources_sha256']==source and r['recipe_id']==recipe])
        def area(value):return f"{value['median']:.5f}" if value['valid'] else 'N/A'
        def count(value):return '/'.join(str(value['counts'][key]) for key in ('F','I','X','P'))
        delta=other['median']-original['median'] if original['valid'] and other['valid'] else None
        crossed.append([recipe,area(original),area(other),f'{delta:+.5f}' if delta is not None else 'N/A',count(original)+'; '+count(other)])
    recipe_slide={'kind':'recipe_results','title':'Observed RTL and recipe sensitivity',
        'lead':'Candidate: '+(variant or 'unselected')+('. Winner lock saved before C.' if winner_locks else '. Screening observation only.'),
        'table':crossed,
        'details':'Each row compares the same recipe. The headline uses the selected original baseline.\nAll attempted repeats enter each cell; missing or nonfeasible cells remain N/A.',
        'closing':'Recipe changes alter mapping. These unequal adaptive samples support descriptive comparisons.',
        'notes':'Areas are median source-Liberty leaf-cell sums. Counts include every comparable B/E/C attempt. The strongest selected fresh original recipe remains the headline denominator, rather than a weaker recipe chosen after seeing results. A candidate recipe cross is a screening observation, and final confirmation is a separate gate. A pending confirmation temporarily makes that exact cell N/A. Four-cell interaction is N/A when the locked reference and selected recipes coincide. Mapped hierarchy may differ between recipes, so module-name area buckets do not automatically correspond.',
        'sources':[snapshot_ref+'/trial_results.csv',snapshot_ref+'/evidence_index.json']}

    contract_refs=[r for r in index['inputs'] if r.get('kind')=='frozen_contract']
    if len(contract_refs)!=1:raise ValueError('Expected one main contract')
    physical=build_physical_report(snapshot,snapshot,main_contract_sha256=contract_refs[0]['sha256'],plot=False)
    physical_table=[['Role','library_area','Route setup / hold (ps)','Final LEC','State']]
    bound=[]
    if physical.get('source_ref'):
        value=json.loads((snapshot/physical['source_ref']['path']).read_bytes())
        bound=value.get('projection',{}).get('attempts') or []
    labels={'baseline_pilot':'Baseline pilot','confirmed_winner':'Winner','baseline_repeat':'Baseline repeat'}
    for row in sorted(bound,key=lambda r:(list(labels).index(r['role']) if r.get('role') in labels else 99,r['run_id'])):
        qualified=row.get('qualified') is True
        measurement=row.get('measurement') or {};route=(measurement.get('stages') or {}).get('route') or {}
        def show(value):return 'unknown' if value is None else f'{float(value):.2f}'
        slack=' / '.join(show((route.get(key) or {}).get('worst_reported_slack_ps')) for key in ('setup','hold')) if qualified else 'unknown'
        proof=row.get('final_proof') or {}
        proof_pass=proof.get('qualified') is True and proof.get('normal_completion') is True and proof.get('public_output_bits')==33
        area=measurement.get('area_library_area') if qualified else None
        physical_table.append([labels.get(row['role'],row['role']),f'{area:.5f}' if area is not None else 'unknown',slack,'pass / 33' if proof_pass else str(proof.get('status') or 'unknown'),'qualified' if qualified else str(row.get('execution_status') or 'unknown')])
    if not bound:physical_table.append(['No native observation','unknown','unknown','unknown',physical['status']])
    physical_slide={'kind':'physical_results','title':'Conditional postroute results',
        'lead':'Saved physical state: '+physical['status'].replace('_',' ')+'. Comparison '+('qualified.' if physical['comparison_qualified'] else 'unqualified.'),
        'table':physical_table,
        'details':'Fixed core/die and pins. Coordinate areas use 4× LEF units.\nLVT / TT; independent numerical RC calibration remains unresolved.',
        'closing':'Source-Liberty cell area and routed checks remain separate. No production sign-off claim.',
        'notes':physical['markdown']+' All displayed physical rows come from the exact bound physical snapshot. Unknown, failed or synthetic observations never become zero. The saved physical comparison gate, terminal disposition, costs and exact synthesis-input references govern retention; synthesis screening alone does not qualify it. Fixed die geometry supports no die-shrink claim.',
        'sources':[snapshot_ref+'/evidence_index.json']+([snapshot_ref+'/'+physical['source_ref']['path']] if physical.get('source_ref') else [])}
    failures=value.get('native_failures',[]) if physical.get('source_ref') else []
    failure=next((f for f in failures if f.get('role')=='baseline_pilot' and f.get('stage')=='import'
                  and f.get('diagnostic_code')=='TCLCMD-981' and f.get('command')=='write_sdc'
                  and f.get('native_exit_code')==1 and f.get('final_proof_started') is False),None)
    if failure and not physical['comparison_qualified']:
        disposition=value.get('final_disposition') or {};wall=disposition.get('complete_owner_wall_s')
        physical_slide.update(kind='physical_failure',title='Physical baseline qualification stopped at import',
            lead='One baseline pilot ran. The frozen failure-stop rule closed the comparison.',
            table=[['Observed item','Native result'],['Stage','Import; placement, CTS and route not reached'],
                   ['Fatal diagnostic','TCLCMD-981 on write_sdc'],['Later planned runs','Winner and baseline repeat not started'],
                   ['Physical owner wall',f'{float(wall):.3f} s; costs final' if wall is not None else 'unknown']],
            details='No qualified routed area, timing, DRC, connectivity or final LEC result.\nThe synthesis improvement remains separately confirmed.',
            closing='H4 remains unassessed. LVT / TT; independent RC calibration is unresolved.')
    return [matrix,recipe_slide,physical_slide],[_ref(Path(__file__)),_ref(ROOT/'docs/report_package/physical_results.py'),catalog_ref]
