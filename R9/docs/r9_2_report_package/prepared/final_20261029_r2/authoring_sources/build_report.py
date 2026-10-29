#!/usr/bin/env python3
"""Read one explicit R9.2 snapshot and prepare a draft Markdown/figure package.

This tool never runs EDA, performs campaign admission, publishes completion,
renders a PDF, selects a latest snapshot, or changes historical evidence.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path,PurePosixPath
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CANDIDATES=('original','combo_t1_w0_b1_d1','round_csa_t1','round_csa_fused',
 'wrapper_flat','wrapper_banked','wrapper_onehot','round_fused_wrapper_banked',
 'round_fused_wrapper_onehot')
RECIPES=('MMM','MME','HHE')
CSV_FILES=('trial_results.csv','baseline_and_confirmations.csv','mapping_classes.csv','cost_breakdown.csv')
LABELS=('Original','R9.1 incumbent','T1 CSA','Fused round','Flat wrapper','Banked wrapper',
        'Onehot wrapper','Fused + banked','Fused + onehot')


def truth(v):return v is True or str(v).lower()=='true'
def number(v):
    if v in (None,'') or isinstance(v,bool):return None
    try:n=float(v)
    except (ValueError,TypeError):return None
    return n if math.isfinite(n) else None
def fmt(v,d=3):
    n=number(v);return 'unknown' if n is None else f'{n:.{d}f}'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def ref(p):
    p=Path(p).resolve();b=p.read_bytes()
    return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def portable(v):
    s=str(v).replace('\\','/')
    if re.match(r'^[A-Za-z]:/',s):s='/mnt/'+s[0].lower()+s[2:]
    return PurePosixPath(s)
def resolve(root,value,aliases=()):
    root=Path(root).resolve();p=portable(value)
    if p.is_absolute():
        for origin in (root,*aliases):
            try:tail=p.relative_to(portable(origin))
            except ValueError:continue
            target=(root/Path(*tail.parts)).resolve();break
        else:raise ValueError('Reference is outside this project and its bound original root')
    else:
        parts=p.parts[1:] if p.parts and p.parts[0]=='R9' else p.parts
        target=(root/Path(*parts)).resolve()
    if not target.is_relative_to(root):raise ValueError('Reference escapes the project')
    return target
def bound(root,reference,inputs,aliases=()):
    p=resolve(root,reference['path'],aliases);actual=ref(p)
    if any(actual[k]!=reference.get(k) for k in ('bytes','sha256')):
        raise ValueError('Bound input changed: '+str(reference.get('path')))
    inputs.append(actual);return load(p)
def markdown_table(headers,rows):
    clean=lambda v:str(v).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(map(clean,headers))+' |','| '+' | '.join('---' for _ in headers)+' |']+
                     ['| '+' | '.join(map(clean,r))+' |' for r in rows])
def current(row,epoch):
    return row.get('epoch_id')==epoch and not truth(row.get('historical'))
def ppa(row):return row.get('phase') in {'baseline','candidate','screen_and_refine','confirmation'}
def qualified(row):return truth(row.get('eligible_current_epoch')) and truth(row.get('accepted_receipt')) and row.get('classification') in {'valid_feasible','valid_infeasible'}
def feasible(row):return qualified(row) and row.get('classification')=='valid_feasible'
def pending(row):return truth(row.get('pending')) or not truth(row.get('terminal'))
def classification(row):return 'F' if feasible(row) else 'I' if qualified(row) else 'P' if pending(row) else 'X'
def cell(rows):
    counts=Counter(classification(r) for r in rows)
    areas=[number(r.get('area_library_area')) for r in rows if feasible(r)]
    areas=[a for a in areas if a is not None]
    return {'counts':{k:counts[k] for k in 'FIXP'},'minimum':min(areas) if areas else None,
            'maximum':max(areas) if areas else None,'observed_feasible':len(areas)}
def cell_text(value):
    counts='/'.join(str(value['counts'][k]) for k in 'FIXP')
    area=('not measured' if value['minimum'] is None else fmt(value['minimum'],5)
          if value['minimum']==value['maximum'] else fmt(value['minimum'],5)+'–'+fmt(value['maximum'],5))
    return area+'; '+counts


def read_snapshot(snapshot,contract_path,*,root=ROOT):
    root=Path(root).resolve();snapshot=Path(snapshot).resolve();contract_path=Path(contract_path).resolve()
    if not snapshot.is_relative_to(root) or not contract_path.is_relative_to(root):
        raise ValueError('Snapshot and contract must remain in the current R9 workspace')
    index=load(snapshot/'evidence_index.json');contract=load(contract_path)
    epoch=contract.get('epoch_id')
    if not isinstance(epoch,str) or not epoch.startswith('r9_2_') or index.get('current_epoch_id')!=epoch:
        raise ValueError('An explicit matching R9.2 epoch is required; historical R9.1 is not a new measurement')
    if contract.get('synthetic') is not False:raise ValueError('Synthetic contracts cannot make a research draft')
    inputs=[ref(snapshot/'evidence_index.json'),ref(contract_path)]
    contracts=[r for r in index.get('inputs',[]) if r.get('kind')=='frozen_contract']
    if len(contracts)!=1 or any(contracts[0].get(k)!=inputs[-1][k] for k in ('bytes','sha256')):
        raise ValueError('Snapshot does not bind this exact frozen contract')
    source=(contract.get('golden_manifest') or {}).get('provenance_directory','')
    p=portable(source);aliases=[str(p.parent)] if p.is_absolute() and p.name=='golden' and p.parent.name=='R9' else []
    catalog=bound(root,contract['inputs']['catalog'],inputs,aliases)
    if (catalog.get('schema')!='r9_2_action_catalog_v1' or catalog.get('native_authorization') is not False
        or len(catalog.get('variants',[]))!=9 or {v['candidate_id'] for v in catalog['variants']}!=set(CANDIDATES)
        or len(catalog.get('actions',[]))!=27):raise ValueError('Expected the nine-variant / 27-action R9.2 domain')
    actions={(a['variant_id'],a['recipe_id']) for a in catalog['actions']}
    if actions!={(v,r) for v in CANDIDATES for r in RECIPES}:raise ValueError('Missing or foreign recipe action')
    body={k:v for k,v in catalog.items() if k!='catalog_sha256'}
    if hashlib.sha256(canonical(body)).hexdigest()!=catalog['catalog_sha256'] or contract['content']['catalog_sha256']!=catalog['catalog_sha256']:
        raise ValueError('Catalog content identity differs from the frozen contract')
    tables={}
    for name in CSV_FILES:
        path=snapshot/name;inputs.append(ref(path))
        with path.open(encoding='utf-8-sig',newline='') as f:tables[name]=list(csv.DictReader(f))
    rows=tables['trial_results.csv']
    if index.get('attempt_count')!=len(rows):raise ValueError('Snapshot attempt count differs from its trial table')
    local=None
    qualification_ref=contract.get('inputs',{}).get('local_qualification')
    if qualification_ref:
        qualification=bound(root,qualification_ref,inputs,aliases)
        reports=qualification.get('reports',[])
        if len(reports)!=1:raise ValueError('Expected the bound complete local regression')
        local=bound(root,reports[0],inputs,aliases)
        if local.get('status')!='pass' or local.get('native_proof_qualified') is not False:
            raise ValueError('Local evidence cannot be substituted for native proof')
    completion=index.get('published_completion')
    if completion:
        refs=[r for r in index.get('inputs',[]) if r.get('kind')=='published_completion']
        if len(refs)!=1 or bound(root,refs[0],inputs,aliases)!=completion:
            raise ValueError('Published completion differs from its snapshot-bound source')
    physical=None
    if index.get('physical_results'):
        physical_ref=dict(index['physical_results'],path=str(snapshot/index['physical_results']['path']))
        physical=bound(root,physical_ref,inputs)
    return {'root':root,'snapshot':snapshot,'contract':contract,'index':index,'catalog':catalog,
            'tables':tables,'rows':rows,'inputs':inputs,'completion':completion,'local':local,'physical':physical}


def confirmation(data):
    """Display a confirmed gain only when the published decision and tables agree."""
    c=data['completion'];result={'published':bool(c),'status':c.get('status') if c else 'not_published',
      'winner_confirmed':False,'confirmed_gain_fraction':None,'target_met':False,'stretch_met':False,
      'baseline_minimum':None,'winner_maximum':None,'reasons':c.get('reasons',[]) if c else []}
    if not c:return result
    index=data['index'];epoch=data['contract']['epoch_id'];rows=data['rows']
    if str(c.get('status','')).startswith('complete_') and (c.get('all_costs_final') is not True
        or c.get('checked_artifact_bytes') is not True or index.get('owner_ledger_valid') is not True
        or number(index.get('owner_ended_at')) is None or any(pending(r) for r in rows if not truth(r.get('historical')))):
        raise ValueError('A complete decision lacks closed, reconciled, final-cost snapshot evidence')
    if c.get('winner_confirmed') is not True:
        if c.get('target_met') is True or c.get('stretch_met') is True:
            raise ValueError('Target attainment requires a published confirmed winner')
        if c.get('status') in {'complete_below_target','complete_target_met'}:
            raise ValueError('Published gain status requires a confirmed winner')
        return result
    if (c.get('status') not in {'complete_below_target','complete_target_met'} or c.get('all_costs_final') is not True
        or c.get('checked_artifact_bytes') is not True or index.get('owner_ledger_valid') is not True
        or number(index.get('owner_ended_at')) is None or any(pending(r) for r in rows if not truth(r.get('historical')))):
        raise ValueError('A published gain lacks closed, reconciled, final-cost snapshot evidence')
    baseline=c['baseline'];winner=c['winner'];candidate=winner['candidate'];recipe=baseline['recipe_id']
    if candidate['variant_id'] not in CANDIDATES or candidate['variant_id']=='original' or recipe not in RECIPES:
        raise ValueError('Published candidate or original-baseline recipe is outside the frozen domain')
    baselines=[r for r in rows if current(r,epoch) and r.get('phase')=='baseline']
    if (len(baselines)!=5 or any(r.get('variant_id')!='original' or not qualified(r) for r in baselines)
        or {r.get('recipe_id') for r in baselines}!=set(RECIPES)
        or sum(r.get('recipe_id')==recipe for r in baselines)<3):
        raise ValueError('Strong fresh original baseline lacks all three recipes and selected repeats')
    originals=[r for r in rows if current(r,epoch) and ppa(r) and r.get('variant_id')=='original' and r.get('recipe_id')==recipe]
    candidates=[r for r in rows if current(r,epoch) and ppa(r) and r.get('variant_id')==candidate['variant_id'] and r.get('recipe_id')==candidate['recipe_id']]
    if (not originals or not candidates or any(not feasible(r) or r.get('proof_status')!='pass' for r in originals+candidates)
        or len({r['run_id'] for r in originals+candidates})!=len(originals+candidates)
        or len(set(baseline['run_ids']))!=len(baseline['run_ids']) or len(set(winner['run_ids']))!=len(winner['run_ids'])
        or {r['run_id'] for r in originals}!=set(baseline['run_ids']) or {r['run_id'] for r in candidates}!=set(winner['run_ids'])):
        raise ValueError('Comparable source cohorts or retained failures contradict the published gain')
    if sum(r.get('phase')=='confirmation' for r in candidates)<3 or sum(r.get('phase')=='confirmation' for r in originals)<1:
        raise ValueError('Published winner lacks three fresh winner and one fresh baseline confirmation')
    areas_b=[number(r.get('area_library_area')) for r in originals];areas_w=[number(r.get('area_library_area')) for r in candidates]
    if any(a is None or a<=0 for a in areas_b+areas_w):raise ValueError('Unknown comparable area cannot confirm gain')
    b,w=min(areas_b),max(areas_w);gain=(b-w)/b
    all_original_areas=[number(r.get('area_library_area')) for r in rows
       if current(r,epoch) and ppa(r) and feasible(r) and r.get('variant_id')=='original']
    if any(a is None or a<=0 for a in all_original_areas) or not math.isclose(b,min(all_original_areas),rel_tol=1e-10,abs_tol=1e-10):
        raise ValueError('Published denominator is not the strongest qualified fresh original baseline')
    if any(not math.isclose(x,number(y) if number(y) is not None else math.nan,rel_tol=1e-10,abs_tol=1e-10)
           for x,y in ((b,baseline['minimum_area']),(w,winner['maximum_area']),(gain,c.get('confirmed_gain_fraction')))):
        raise ValueError('Published min-baseline/max-winner statistic differs from the complete comparable cohort')
    limits=data['contract'].get('evidence_contract') or {}
    target=number(limits.get('target_gain_min')) or .01;stretch=number(limits.get('target_gain_stretch')) or .03
    if (c.get('target_met') is True)!=(gain>=target) or (c.get('stretch_met') is True)!=(gain>=stretch):
        raise ValueError('Published target flags differ from the frozen min-baseline/max-winner statistic')
    result.update(winner_confirmed=True,confirmed_gain_fraction=number(c['confirmed_gain_fraction']),
      target_met=c.get('target_met') is True,stretch_met=c.get('stretch_met') is True,
      baseline_minimum=b,winner_maximum=w,winner_variant=candidate['variant_id'],
      winner_recipe=candidate['recipe_id'],baseline_recipe=recipe,
      baseline_runs=baseline['run_ids'],winner_runs=winner['run_ids'])
    return result


def make_model(data):
    epoch=data['contract']['epoch_id'];rows=data['rows'];selected=[r for r in rows if current(r,epoch) and ppa(r)]
    coverage={v:{r:cell([x for x in selected if x.get('variant_id')==v and x.get('recipe_id')==r]) for r in RECIPES} for v in CANDIDATES}
    local=data['local'];local_text='No local regression source is bound by this report input.'
    if local:
        positives=local.get('results',[])
        def values(k):return sorted({row['top']['coverage'].get(k) for row in positives if row.get('top',{}).get('coverage')})
        arith=sorted({row['arithmetic']['coverage']['samples'] for row in positives if row.get('arithmetic') and row['arithmetic'].get('coverage')})
        local_text=(f"The bound finite local regression contains {len(positives)} production candidates; actual per-candidate cycles {values('cycles')}, "
          f"KAT {values('known_answers')}, directed wrapper checks {values('directed_wrapper')}, and generated-RTL arithmetic samples {arith}. "
          'These are simulation observations, not Conformal equivalence, Genus PPA or admission. State-check invocations are not independent random samples.')
    confirm=confirmation(data);physical=data['physical']
    physical_status='not_run_or_not_bound'
    if physical:
        physical_status=((physical.get('projection') or {}).get('status') if physical.get('source_bindings_valid') is True
                         else 'unresolved_source_bindings')
    return {'schema':'r9_2_report_model_v1','epoch_id':epoch,'snapshot':str(data['snapshot']),
      'snapshot_at':data['index'].get('snapshot_at'),'status':confirm['status'],'confirmation':confirm,
      'attempt_count':len(rows),'current_PPA_attempts':len(selected),
      'eligible_PPA_attempts':sum(truth(r.get('eligible_current_epoch')) for r in selected),
      'qualified_feasible_PPA_observations':sum(feasible(r) for r in selected),
      'attempt_classifications':dict(Counter(r.get('classification') or 'unknown' for r in rows)),
      'pending_attempts':sum(pending(r) for r in rows),'coverage':coverage,'local_evidence_text':local_text,
      'physical_status':physical_status,'physical_comparison_qualified':bool(physical and physical.get('source_bindings_valid') is True and physical.get('comparison_qualified') is True),
      'physical_evidence':physical,
      'warnings':data['index'].get('warnings',[]),'trials':rows,'mapping_classes':data['tables']['mapping_classes.csv'],
      'costs':data['tables']['cost_breakdown.csv'],'report_is_completion_authority':False,'final_pdf_generated':False}


def render_markdown(model,template):
    c=model['confirmation']
    outcome=(f"Published decision: **{c['status']}**. Confirmed area reduction **{100*c['confirmed_gain_fraction']:.6f}%** "
      f"from min baseline {fmt(c['baseline_minimum'],5)} to max winner {fmt(c['winner_maximum'],5)}. "
      f"Target attained: {c['target_met']}; stretch attained: {c['stretch_met']}." if c['winner_confirmed'] else
      f"Published decision: **{c['status']}**. No confirmed winner/gain is claimed by this snapshot or draft builder.")
    coverage=markdown_table(['Variant','MMM area; F/I/X/P','MME area; F/I/X/P','HHE area; F/I/X/P'],
       [[v]+[cell_text(model['coverage'][v][r]) for r in RECIPES] for v in CANDIDATES])
    trials=markdown_table(['Run','Phase / role','Variant / recipe','Classification','Proof','Area','Setup WNS ps','Full wall s','Terminal / cost final'],
      [[r.get('run_id','unknown'),r.get('phase','unknown')+' / '+r.get('role','unknown'),r.get('variant_id','unknown')+' / '+r.get('recipe_id','unknown'),
        r.get('classification') or 'unknown',r.get('proof_status') or 'unknown',fmt(r.get('area_library_area'),5),
        fmt(number(r.get('setup_wns_s'))*1e12 if number(r.get('setup_wns_s')) is not None else None),fmt(r.get('complete_wall_s')),
        str(r.get('terminal','unknown'))+' / '+str(r.get('cost_final','unknown'))] for r in model['trials']])
    costs=markdown_table(['Category / scope','Role','Status / final','Attempts','Full wall s','Observed partial wall s','Native wall s','Known native subtotal s','CPU s','Known CPU subtotal s'],
      [[r.get('category','unknown')+' / '+r.get('scope','unknown'),r.get('aggregation_role','unknown'),r.get('status','unknown')+' / '+str(r.get('cost_final','unknown')),
        r.get('attempts','unknown'),fmt(r.get('complete_wall_s')),fmt(r.get('observed_partial_wall_s')),fmt(r.get('native_wall_s')),
        fmt(r.get('known_native_wall_subtotal_s')),fmt(r.get('measured_cpu_s')),fmt(r.get('known_cpu_subtotal_s'))] for r in model['costs']])
    replacements={'EPOCH':model['epoch_id'],'STATUS':outcome,'LOCAL_EVIDENCE':model['local_evidence_text'],
      'COVERAGE':coverage,'ATTEMPTS':trials,'COSTS':costs,'PHYSICAL_STATUS':model['physical_status'],
      'WARNINGS':'None recorded in this analysis snapshot.' if not model['warnings'] else '\n'.join('- '+str(w) for w in model['warnings']),
      'COMPLETION_REASONS':'None published.' if not c['reasons'] else '\n'.join('- '+str(r) for r in c['reasons'])}
    for k,v in replacements.items():template=template.replace('{{'+k+'}}',str(v))
    return template


def figures(model,output):
    measured=[r for r in model['trials'] if current(r,model['epoch_id']) and ppa(r) and qualified(r)
              and number(r.get('area_library_area')) is not None and number(r.get('setup_wns_s')) is not None]
    if not measured:return []
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    directory=output/'figures';directory.mkdir()
    files=[]
    values=[[model['coverage'][v][r]['minimum'] for r in RECIPES] for v in CANDIDATES]
    if any(a is not None for row in values for a in row):
        fig,ax=plt.subplots(figsize=(7.2,4.7),layout='constrained')
        image=ax.imshow([[math.nan if a is None else a for a in row] for row in values],aspect='auto',cmap='viridis_r')
        ax.set_xticks(range(3),RECIPES);ax.set_yticks(range(9),LABELS)
        for i,v in enumerate(CANDIDATES):
            for j,r in enumerate(RECIPES):
                value=model['coverage'][v][r];counts='/'.join(str(value['counts'][k]) for k in 'FIXP')
                ax.text(j,i,('unmeasured' if value['minimum'] is None else fmt(value['minimum'],4))+'\n'+counts,
                        ha='center',va='center',fontsize=7,bbox={'facecolor':'white','alpha':.8,'edgecolor':'none'})
        ax.set_title('R9.2 observed recipe coverage; F/I/X/P counts\nColor: minimum accepted feasible area, never a confirmation statistic')
        fig.colorbar(image,ax=ax,label='library_area')
        for suffix in ('png','svg'):
            p=directory/('recipe_coverage.'+suffix);fig.savefig(p,dpi=200);files.append(p)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.2,3.8),layout='constrained')
    for label,predicate,marker in [('Original',lambda r:r.get('variant_id')=='original','o'),
      ('Remeasured incumbent',lambda r:r.get('variant_id')=='combo_t1_w0_b1_d1','s'),
      ('New mechanisms',lambda r:r.get('variant_id') not in {'original','combo_t1_w0_b1_d1'},'^')]:
        group=[r for r in measured if predicate(r) and feasible(r)]
        if group:ax.scatter([number(r['area_library_area']) for r in group],[number(r['setup_wns_s'])*1e12 for r in group],marker=marker,label=label)
    group=[r for r in measured if not feasible(r)]
    if group:ax.scatter([number(r['area_library_area']) for r in group],[number(r['setup_wns_s'])*1e12 for r in group],marker='x',color='red',label='Accepted infeasible observation')
    ax.axhline(0,color='gray',linestyle='--',linewidth=.8);ax.set(xlabel='Source-Liberty area (library_area)',ylabel='Setup WNS (ps)')
    ax.legend(fontsize=8);ax.grid(alpha=.2)
    for suffix in ('png','svg'):
        p=directory/('area_setup.'+suffix);fig.savefig(p,dpi=200);files.append(p)
    plt.close(fig)
    timed=[r for r in model['trials'] if current(r,model['epoch_id']) and ppa(r) and number(r.get('owner_elapsed_end_s')) is not None]
    feasible_timed=sorted([r for r in timed if ppa(r) and feasible(r) and number(r.get('area_library_area')) is not None],key=lambda r:number(r['owner_elapsed_end_s']))
    if feasible_timed:
        fig,ax=plt.subplots(figsize=(6.2,3.8),layout='constrained')
        for label,is_original in [('Fresh original minimum',True),('Candidate discovery minimum',False)]:
            group=[r for r in feasible_timed if (r.get('variant_id')=='original')==is_original]
            if group:
                best=math.inf;area=[]
                for r in group:best=min(best,number(r['area_library_area']));area.append(best)
                ax.step([number(r['owner_elapsed_end_s'])/3600 for r in group],area,where='post',marker='.',label=label)
        failed=[r for r in timed if not qualified(r)]
        if failed:ax.plot([number(r['owner_elapsed_end_s'])/3600 for r in failed],[.015]*len(failed),'|',transform=ax.get_xaxis_transform(),color='red',label='Nonqualified attempt')
        ax.set(xlabel='Actual elapsed fresh R9.2 owner wall (h)',ylabel='Observed minimum feasible library_area');ax.set_xlim(left=0)
        ax.legend(fontsize=8);ax.grid(alpha=.2)
        for suffix in ('png','svg'):
            p=directory/('area_elapsed.'+suffix);fig.savefig(p,dpi=200);files.append(p)
        plt.close(fig)
    return files


def build(snapshot,contract,output,*,root=ROOT,plots=True):
    output=Path(output).resolve()
    if not output.is_relative_to(HERE) or output==HERE:raise ValueError('All generated outputs must stay below this report package')
    if output.exists():raise ValueError('Use a new output directory; earlier drafts are immutable')
    data=read_snapshot(snapshot,contract,root=root);model=make_model(data)
    source=HERE/'narrative_source.md';text=render_markdown(model,source.read_text(encoding='utf-8-sig'))
    output.mkdir(parents=True)
    plots_out=figures(model,output) if plots else []
    if plots_out:
        text+='\n\n## Actual-observation figures\n\n'
        for p in plots_out:
            if p.suffix=='.png':text+='!['+p.stem.replace('_',' ')+']('+p.relative_to(output).as_posix()+')\n\n'
    (output/'report.md').write_text(text,encoding='utf-8')
    (output/'report_model.json').write_text(json.dumps(model,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    receipt={'schema':'r9_2_report_build_v1','built_at_utc':datetime.now(timezone.utc).isoformat(),
      'snapshot':str(data['snapshot']),'epoch_id':model['epoch_id'],'status':model['status'],
      'confirmation':model['confirmation'],'inputs':data['inputs']+[ref(source),ref(Path(__file__))],
      'figures':[ref(p) for p in plots_out],'native_launches':0,'report_is_completion_authority':False,
      'final_pdf_generated':False,'claim_boundary':'Explicit saved-snapshot draft and actual-observation figures only.'}
    (output/'report_build.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--snapshot',type=Path,required=True)
    p.add_argument('--contract',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--no-plots',action='store_true');a=p.parse_args()
    r=build(a.snapshot,a.contract,a.output_dir,plots=not a.no_plots)
    print(json.dumps({'output':str(a.output_dir.resolve()),'status':r['status'],'native_launches':0,'final_pdf_generated':False}))


if __name__=='__main__':main()
