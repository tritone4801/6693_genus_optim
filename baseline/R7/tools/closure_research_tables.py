"""Derived historical tables; no receipt edits or post-hoc anytime backfill."""
from pathlib import Path
from collections import Counter
import argparse,csv,hashlib,json,re,sys,time

ROOT=Path(__file__).resolve().parents[1]
REPAIR=ROOT/'repair/closure_20261024_r1'

def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(data):return hashlib.sha256(data).hexdigest()
def write_json(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        if rows:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def leaf_inventory(run):
    path=ROOT/'runs/remote'/(run+'_syn')/'native/leaf_cells.tsv'
    if not path.is_file():return None,None
    rows=[r for r in csv.DictReader(path.open(),delimiter='\t') if r['instance']!='END_NATIVE_TABLE']
    counts=Counter(r['lib_cell'].split('/')[-1] for r in rows)
    areas={r['lib_cell'].split('/')[-1]:float(r['native_area']) for r in rows}
    return counts,areas

def build(out,plot=False):
    out.mkdir(parents=True,exist_ok=True)
    trials=[load(p) for p in sorted((ROOT/'results/trials').glob('seed_*.json'))]
    seeds={s:load(ROOT/'results/seeds'/f'{s}.json') for s in [11,29,47]}
    table=[];leaf_hashes={};normalized={};configs=set();validconfigs=set();areas=set()
    for t in trials:
        m=t.get('measurement') or {};configuration=t['configuration']
        row={'run_id':t['run_id'],'seed':t['seed'],'role':t['role'],**configuration,
             'execution_status':t['execution_status'],'historical_evidence_status':t['evidence_status'],
             'historical_eligible':t['eligible'],'historical_ppa_feasible':t.get('ppa_feasible'),
             'preservation_status':t['preservation_status'],
             'area_library_area':m.get('mapped_standard_cell_area'),'worst_setup_slack_s':m.get('worst_setup_slack_s'),
             'transition_violations_checked_objects':m.get('max_transition_violations'),
             'capacitance_violations_checked_objects':m.get('max_capacitance_violations'),
             'fanout_violations_checked_objects':m.get('fanout_violations'),
             'coverage_complete':m.get('coverage_complete'),'complete_trial_wall_s':t['elapsed_seconds'],
             'charged_search_s_at_end':t['ended_utc']-seeds[t['seed']]['search_started_utc'] if t['phase'].startswith('search') else None,
             'technology_qualification_status':'unresolved','posthoc_recovery_backfilled':False}
        table.append(row)
        if t['role']=='clean_confirmation':continue
        key=json.dumps(configuration,sort_keys=True);configs.add(key)
        counts,_=leaf_inventory(t['run_id'])
        if counts is not None:leaf_hashes[t['run_id']]=sha(json.dumps(sorted(counts.items())).encode())
        net=ROOT/'runs/remote'/(t['run_id']+'_syn')/'native/final.v'
        if net.is_file():
            txt=re.sub(r'/\*.*?\*/|//[^\n]*','',net.read_text(),flags=re.S)
            normalized[t['run_id']]=sha(re.sub(r'\s+','',txt).encode())
        if t['eligible']:validconfigs.add(key);areas.add(m['mapped_standard_cell_area'])
    write_csv(out/'historical_v1_trials.csv',table)
    search=[t for t in trials if t['role']!='clean_confirmation']
    eligible_ids={t['run_id'] for t in search if t['eligible']}
    diversity={'legal_configurations':36,'distinct_attempted_configurations':len(configs),
               'distinct_historically_eligible_configurations':len(validconfigs),
               'unique_leaf_cell_type_count_inventories_all_attempts':len(set(leaf_hashes.values())),
               'unique_leaf_cell_type_count_inventories_eligible':len({v for k,v in leaf_hashes.items() if k in eligible_ids}),
               'distinct_historically_eligible_area_values':len(areas),
               'unique_normalized_netlists_all_attempts':len(set(normalized.values())),
               'unique_normalized_netlists_eligible':len({v for k,v in normalized.items() if k in eligible_ids}),
               'normalization':'remove Verilog comments and whitespace only; preserves signal/instance names; not graph isomorphism or a logic-equivalence test',
               'leaf_inventory_definition':'sorted cell-type/count pairs, independent of instance names',
               'search_attempts':len(search),'historical_eligible_attempts':len(eligible_ids),
               'historical_invalid_attempts':sum(t['evidence_status']=='invalid' for t in search),
               'per_run_normalized_netlists':normalized,'per_run_leaf_inventory_identity':leaf_hashes}
    write_json(out/'diversity.json',diversity)
    stats=[]
    for seed,s in seeds.items():
        ts=[t for t in search if t['seed']==seed];best=next(t for t in trials if t['run_id']==s['selected_run_id'])
        mmm=next(t for t in ts if t['role']=='reference_medium')['measurement']['mapped_standard_cell_area']
        hhh=next(t for t in ts if t['role']=='strong_high')['measurement']['mapped_standard_cell_area']
        area=best['measurement']['mapped_standard_cell_area']
        stats.append({'seed':seed,'attempts':len(ts),'historical_eligible':sum(t['eligible'] for t in ts),
           'historical_invalid':sum(t['evidence_status']=='invalid' for t in ts),'MMM_area':mmm,'HHH_area':hhh,
           'selected_run_id':s['selected_run_id'],'selected_area':area,'gain_vs_MMM_percent':(mmm-area)/mmm*100,
           'gain_vs_HHH_percent':(hhh-area)/hhh*100,'seed_winner_confirmed':s['confirmed'],
           'stop_reason':s['stop_reason'],'technology_qualification_status':'unresolved'})
    write_csv(out/'seed_results.csv',stats)
    base,basearea=leaf_inventory('seed_11_reference_medium');winner,winarea=leaf_inventory('seed_11_random_07')
    delta=[]
    for cell in sorted(set(base)|set(winner)):
        change=winner[cell]-base[cell]
        if change:
            nativearea=winarea.get(cell,basearea.get(cell))
            delta.append({'cell':cell,'MMM_count':base[cell],'winner_count':winner[cell],
                          'count_delta':change,'native_LEF_area_per_cell':nativearea,'native_area_delta':nativearea*change})
    write_csv(out/'winner_minus_MMM_cell_inventory.csv',delta)
    costs=load(REPAIR/'assessments/historical_costs.json')
    write_json(out/'research_summary.json',{'status':'historical_results_model_unqualified','generated_utc':time.time(),
        'parent_study':'GENUS_ASAP7_SHA256_RANDOM_V1','per_seed':stats,'diversity':diversity,
        'MMM_cell_count':sum(base.values()),'winner_cell_count':sum(winner.values()),
        'native_cell_area_delta':sum(x['native_area_delta'] for x in delta),
        'historical_final_charged_s':costs['terminal_total_charged_s'],
        'new_model_campaign':'not_enabled','meanings':'Recovery assessments are separate and never alter historical eligibility/curves.'})
    if plot:make_plot(out,table,seeds)
    return {'historical_rows':len(table),'search_attempts':len(search),'seed_count':len(stats),'out':str(out)}

def make_plot(out,table,seeds):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,gridspec_kw={'height_ratios':[1.2,1]})
    colors={11:'#2563eb',29:'#d97706',47:'#0f766e'}
    for seed in seeds:
        rows=sorted([r for r in table if r['seed']==seed and r['charged_search_s_at_end'] is not None],key=lambda r:r['charged_search_s_at_end'])
        valid=[r for r in rows if r['historical_eligible']]
        x=[r['charged_search_s_at_end']/3600 for r in valid];y=[r['area_library_area'] for r in valid]
        axes[0].scatter(x,y,s=25,alpha=.7,color=colors[seed],label=f'Seed {seed}')
        xx=[];yy=[];best=float('inf')
        for r in valid:
            best=min(best,r['area_library_area']);xx.append(r['charged_search_s_at_end']/3600);yy.append(best)
        xx.append((seeds[seed]['search_closed_utc']-seeds[seed]['search_started_utc'])/3600);yy.append(best)
        axes[1].step(xx,yy,where='post',color=colors[seed],label=f'Seed {seed}',linewidth=1.5,
                     linestyle={11:'-',29:'--',47:':'}[seed])
    axes[0].set_ylabel('Eligible historical area\n(library_area)')
    axes[1].set_ylabel('Historical incumbent\n(library_area)');axes[1].set_xlabel('Charged search wall time (hours)')
    axes[1].ticklabel_format(axis='y',style='plain',useOffset=False)
    for ax in axes:
        ax.grid(alpha=.18);ax.spines[['top','right']].set_visible(False);ax.legend(frameon=False,ncol=3,loc='upper right')
    axes[1].axhline(1302.88338,color='#64748b',linewidth=.8,alpha=.8)
    fig.suptitle('Historical V1 results — physical model remains unqualified',fontsize=14,fontweight='bold')
    fig.text(.08,.016,'39 search attempts; 35 historically eligible. Four invalid measurements remain outside the original curves.\nRecovered electrical failures are reported separately. No new model or random campaign was launched.',fontsize=9,color='#475569')
    fig.tight_layout(rect=[0,.065,1,.95])
    for ext in ['svg','png','pdf']:fig.savefig(out/f'historical_search_model_unqualified.{ext}',dpi=220)
    plt.close(fig)
    write_json(out/'plot_runtime.json',{'python':sys.version.split()[0],'matplotlib':matplotlib.__version__,
        'backend':'Agg','source':'tools/closure_research_tables.py','model_qualified':False})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=REPAIR/'results');p.add_argument('--plot',action='store_true')
    a=p.parse_args();print(json.dumps(build(a.out,a.plot)))
