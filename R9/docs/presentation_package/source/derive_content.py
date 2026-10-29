"""Build presentation content from an explicitly selected saved analysis snapshot.

This is a reporting projection, never a completion authority or native launcher.
Current numbers come from snapshot CSVs. The optional fixed B01/B02 mechanism
record is admitted only when its source bindings match this snapshot's inputs.
"""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import json
import math
from result_slides import build_result_slides
from mechanism_notes import build_mechanism_notes
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ref(path):
    p=Path(path);raw=p.read_bytes()
    return {'path':str(p.resolve()),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def rows(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def yes(value):return value is True or value=='true'
def number(value):
    if value in (None,'') or isinstance(value,bool):return None
    result=float(value)
    return result if math.isfinite(result) else None
def fmt(value,digits=3):
    value=number(value)
    return 'unknown' if value is None else f'{value:.{digits}f}'
def usable(row):
    return yes(row.get('accepted_receipt')) and yes(row.get('eligible_current_epoch')) and row.get('classification')=='valid_feasible'
def short(run):return run.rsplit('_',2)[-2] + run.rsplit('_',1)[-1] if any('_'+phase+'_' in run for phase in ('B','E','C')) else run

def derive(snapshot,root=ROOT,*,final=False):
    snapshot=Path(snapshot).resolve();root=Path(root).resolve()
    index=load(snapshot/'evidence_index.json')
    if index.get('schema')!='r9_1_analysis_evidence_index_v1':raise ValueError('Unsupported analysis snapshot')
    if index.get('current_epoch_id')!='r9_1_epoch2':raise ValueError('This deck requires the explicit epoch2 analysis snapshot')
    trials=rows(snapshot/'trial_results.csv');mappings={r['run_id']:r for r in rows(snapshot/'mapping_classes.csv')}
    costs=rows(snapshot/'cost_breakdown.csv')
    if len(trials)!=index['attempt_count']:raise ValueError('Snapshot trial count differs from evidence index')
    content=copy.deepcopy(load(HERE/'deck_template.json'))
    snapshot_ref='R9/'+snapshot.relative_to(root).as_posix()
    refs=[ref(snapshot/name) for name in ('evidence_index.json','trial_results.csv','mapping_classes.csv','cost_breakdown.csv')]
    epoch=[r for r in trials if r.get('epoch_id')==index['current_epoch_id'] and not yes(r.get('historical'))]
    baselines=[r for r in epoch if r['phase']=='baseline'];accepted=[r for r in baselines if usable(r)]
    pending=[r for r in baselines if yes(r.get('pending'))]
    locks=[v['value'] for v in index.get('selection_records',{}).values() if v.get('kind')=='baseline_lock']
    selected=locks[0].get('recipe_id') if len(locks)==1 else None
    q=[r for r in epoch if r['phase']=='qualification' and yes(r.get('accepted_receipt'))]
    old=[r for r in trials if yes(r.get('historical'))]
    candidate=[r for r in epoch if r['phase']=='screen_and_refine'];confirmation=[r for r in epoch if r['phase']=='confirmation']
    completion=index.get('published_completion') or {}
    finished=completion.get('status') in ('complete_target_met','complete_below_target','complete_no_gain')
    closed=number(index.get('owner_ended_at')) is not None
    unresolved=any(yes(r.get('pending')) or not yes(r.get('terminal')) for r in epoch)
    if (finished or final) and (not closed or unresolved or not completion.get('status') or completion.get('all_costs_final') is not True or completion.get('checked_artifact_bytes') is not True):
        raise ValueError('Final presentation requires closed owner, settled attempts and the published byte-checked cost-final decision')
    confirmed=finished and completion.get('winner_confirmed') is True
    gain=number(completion.get('confirmed_gain_fraction')) if confirmed else None
    if confirmed and gain is None:raise ValueError('Published confirmed result has no gain')
    baseline_status=f'{len(accepted)}/5 accepted baselines'+(f", {', '.join(short(r['run_id']) for r in pending)} pending" if pending else '')
    content.update(schema='r9_1_course_presentation_source_v2',snapshot_date=datetime.fromtimestamp(index['snapshot_at'],timezone.utc).strftime('%d %B %Y, %H:%M UTC'),
        status_label='INTERIM RESEARCH PRESENTATION',status_text=f"{len(accepted)}/5 baselines; {len(candidate)}/18 screen attempts; {sum(usable(r) for r in confirmation)}/4 confirmations. Recipe: {selected or 'unselected'}.",
        snapshot={'directory':str(snapshot),'evidence_index':refs[0],'snapshot_at':index['snapshot_at'],'epoch_id':index['current_epoch_id']},
        input_files=refs,
        current_results={'selected_recipe':selected,'baseline_status':baseline_status,'baseline_observations':accepted,
            'candidate_attempts':len(candidate),'accepted_candidates':sum(usable(r) for r in candidate),
            'confirmation_attempts':len(confirmation),'accepted_confirmations':sum(usable(r) for r in confirmation),
            'qualification_accepted':len(q),'historical_qualification_attempts':len(old),
            'qualified_baseline_area':min((number(r['area_library_area']) for r in accepted if r['recipe_id']==selected),default=None),
            'confirmed_winner_area':completion.get('winner',{}).get('maximum_area') if confirmed else None,
            'confirmed_gain_fraction':gain,'completion_status':completion.get('status'),
            'physical_results':index.get('physical_results'),'published_completion':index.get('published_completion')})
    # The saved completion object is retained for final editorial review. The
    # presentation never independently upgrades it into a scientific claim.
    slides=content['slides']
    slides[0]['notes']=f"Immutable snapshot: {snapshot_ref}. {content['status_text']} {len(q)} new Q diagnostic fixtures are accepted. {len(old)} historical Q attempts and their original classifications remain in the inherited owner accounting. Candidate attempts: {len(candidate)}. Confirmation attempts: {len(confirmation)}. This is an interim report, not a final improvement claim. The 1% and 3% figures are predeclared targets."
    slides[1]['closing']='Area target: 1% reduction. Stretch target: 3%. Confirmation remains separate.'
    slides[2]['right_items']=[f'{len(accepted)} accepted fresh original-RTL observations establish the reference.',
        f"The saved selection lock chooses {selected or 'an as-yet unselected recipe'}.",
        'Every measured trial has a fresh original-to-final-netlist proof.']
    slides[2]['notes']+=' Epoch1 Q history remains separate from epoch2 qualification and never counts as a new baseline. The original negative result remains tool_error in historical records, while the corrected epoch2 negative has the expected non-equivalence with normal completion.'
    slides[3]['closing']='Six-point pilot: four single factors, rotate16 and all same-state factors.'
    slides[3]['notes']+=' The six-point pilot consumes the first six of at most eighteen screen attempts. Actual mapping/proof results choose factor-table completion, structural follow-up or bounded closure. Candidate evidence in this snapshot: '+str(sum(usable(r) for r in candidate))+' accepted measured trials.'
    rotate=[r for r in candidate if r['variant_id']=='rotate16']
    if len(rotate)==1 and yes(rotate[0].get('terminal')):
        row=rotate[0]
        slides[4]['closing']='Native RTL precheck: '+row['classification'].replace('_',' ')+'. No qualified PPA follows from this attempt.'
        slides[4]['notes']+=' The actual saved rotate16 attempt is '+row['run_id']+', classified '+row['classification']+'. Complete wall cost: '+fmt(row['complete_wall_s'])+' s. The state relation shown here is the intended relation, not a native proof success. Equivalent public output comparison points cannot override failed internal obligations, and an internal mismatch alone does not establish an external behavioral counterexample. No retry or weakened proof policy follows.'
        slides[4]['sources'].append(snapshot_ref+'/trial_results.csv')
        mechanisms=build_mechanism_notes(index,trials,root)
        failures=[p for p in mechanisms['paragraphs'] if p.startswith('The rotate16 candidate failed')]
        if len(failures)==1 and row['run_id'] in mechanisms['covered_run_ids']:
            slides[4]['closing']='RTL precheck: 576 non-equivalent DFF points. No synthesis result.'
            slides[4]['notes']+=' '+failures[0]
            refs.extend(mechanisms['input_files'])
            slides[4]['sources'].append('R9/validation/rotate16_native_precheck_failure_20261028.md')
    slides[5]['closing']=f'Qualification: {len(q)} accepted new diagnostics. {len(old)} historical Q attempts retained.'
    table=[['Run / recipe','library_area','Leaves','WNS (ps)','Full trial (s)']]
    for row in baselines:
        good=usable(row);mapping=mappings.get(row['run_id'],{})
        table.append([short(row['run_id'])+' / '+row['recipe_id'],fmt(row['area_library_area'],5) if good else 'pending' if yes(row.get('pending')) else 'unknown',
            (mapping.get('leaf_count') or 'unknown') if good else 'unknown',fmt(number(row['setup_wns_s'])*1e12 if good and number(row['setup_wns_s']) is not None else None,1),fmt(row['complete_wall_s'])])
    slides[6].update(kind='baseline_results',title='Fresh original-RTL baseline observations',table=table,
        lead=f"Selected recipe: {selected or 'unselected'}. {baseline_status}.",
        steps=['MMM = medium / medium / medium. MME changes final optimization to extreme.',
               'HHE = high / high / extreme. All retain the same sources and constraints.'],
        closing='Each accepted row passed final LEC and applicable electrical checks. Fanout is N/A.',
        notes='The table is generated directly from the named snapshot trial_results.csv and mapping_classes.csv. Missing values remain unknown. Full trial wall includes transport, parsing and proof and is not Genus-only runtime. A zero setup WNS is feasible without positive measured margin. The selection lock uses B01/B02/B03 and then two fresh MME repeats. The fresh baseline phase has '+str(len(accepted))+' accepted trials at this snapshot. No candidate gain follows from control selection.',
        sources=[snapshot_ref+'/trial_results.csv',snapshot_ref+'/mapping_classes.csv','R9/config/recipes.json'])
    mechanism_path=root/'docs/mechanism_data/B01_B02_observations.json';mechanism=load(mechanism_path)
    byrun={r['run_id']:r for r in accepted};input_map={r['path']:r for r in index['inputs']}
    admitted_mechanism=all(run['run_id'] in byrun and all(input_map.get(s['path'],{}).get('sha256')==s['sha256'] and input_map[s['path']].get('binding_verified') is True for s in run['sources']) for run in mechanism['runs'].values())
    if admitted_mechanism:
        a,b=mechanism['runs']['01'],mechanism['runs']['02']
        if any(abs(float(byrun[r['run_id']]['area_library_area'])-r['area'])>1e-7 for r in (a,b)):raise ValueError('Mechanism area differs from snapshot control')
        delta=b['area']-a['area'];k_delta=b['buckets']['constants']['area']-a['buckets']['constants']['area']
        slides[7]={'kind':'mechanism','title':'MME changes a small part of the mapped logic',
            'lead':f'MME minus MMM: {delta:.5f} library_area ({100*delta/a["area"]:.5f}%).',
            'table':[['Observed scope','MMM','MME'],['DFF cells',str(a['dff_count']),str(b['dff_count'])],
                ['Constants cells',str(a['buckets']['constants']['cells']),str(b['buckets']['constants']['cells'])],
                ['Constants area',fmt(a['buckets']['constants']['area'],5),fmt(b['buckets']['constants']['area'],5)]],
            'left_heading':'K[5] connectivity', 'left_text':f'AND2 + NAND4 becomes NAND5\nArea reduction: {-k_delta:.5f}\n{mechanism["constant_module_connections"]["shared_instances"]} shared instances remain identical',
            'right_heading':'Saved limiting path', 'right_text':'Launch: W-memory bit / counter cone\nEndpoint: e_reg[31] in both runs\nSetup slack: 0 ps in both runs',
            'closing':'Local gate combination explains the constants delta. The other core changes remain descriptive.',
            'notes':f"Sources bind exactly to accepted B01/B02 in this snapshot. Generic/map effort stays medium; only final optimization changes. The fixed mechanism memo and its observation record show exactly two removed cells (AND2x2 and NAND4xp25) and one added NAND5xp2, with all 397 shared instances preserving type and named ports. Removed area 0.08748 + 0.08748 and added area 0.10206 explain the {(-k_delta):.5f} constants reduction. The remaining {-(delta-k_delta):.5f} core reduction is not individually traced. DFF count is unchanged. Both worst paths end at core/e_reg_reg[31]/D and report 935 ps required/data path with zero slack. MMM launches at W-memory bit [14][19]; MME launches at mapped counter [3] through constant selection. This is a changed limiting launch cone, not a causal timing improvement or a proven one-to-one resize trace. Synthesis state sharing means mapped counter names do not imply an original RTL cross-wire. This single control comparison does not establish candidate gain or repeat variation.",
            'sources':['R9/docs/OBSERVED_MECHANISMS_R9_1.md','R9/docs/mechanism_data/B01_B02_observations.json']+[ 'R9/'+s['path'] for r in (a,b) for s in r['sources']]}
        refs.extend([ref(mechanism_path),ref(root/'docs/OBSERVED_MECHANISMS_R9_1.md')])
    else:
        slides[7]['closing']='The pilot plan has no qualified mechanism comparison in this selected snapshot.'
    slides[8]['lead']=f"Accepted candidate trials: {sum(usable(r) for r in candidate)}, pending: {sum(yes(r.get('pending')) for r in candidate)}. Final confirmations: {sum(usable(r) for r in confirmation)}."
    slides[8]['closing']='Confirmed gain remains unknown until the saved completion decision qualifies it.'
    current_costs=[r for r in costs if not yes(r.get('historical'))]
    def cost(category):return next((r for r in current_costs if r['category']==category),{})
    cost_table=[['Scope','Observed wall (s)','State / attempts']]
    for category,label in [('qualification','Q, inherited window'),('baseline','Baseline'),('candidate','Screen and refine'),('confirmation','Confirmation'),('owner','Owner, total interval')]:
        row=cost(category);cost_final=yes(row.get('cost_final'));v=row.get('complete_wall_s') if cost_final else row.get('observed_partial_wall_s')
        cost_table.append([label,fmt(v)+( '' if cost_final or number(v) is None else ' elapsed'),(row.get('status') or 'unknown').replace('_',' ')+' / '+str(row.get('attempts') or '0')])
    cost_table[1][2]+=' new + '+str(len(old))+' old'
    physical=cost('physical');physical_status=physical.get('status') or 'unknown'
    slides[9].update(title='Observed cost and remaining scope',table=cost_table,
        limits='Caps: owner 8 h. B/E/C 5 / 18 / 4 attempts. Each full trial ≤ 3000 s.',
        closing=f'Physical: {physical_status.replace("_"," ")}. Confirmed gain remains unknown.\nHistorical Q and recovery wait already lie within the owner interval.',
        notes='All displayed costs come from this snapshot cost_breakdown.csv. Running intervals are labelled elapsed, and missing values remain unknown. Complete-trial, native and CPU costs are nested; they must not be added to owner wall. The prior Q epoch is a nested disclosure within the inherited original start, not an added owner interval. Limits: Q 1 h, B 1.5 h, E 4 h, C 1.5 h; B/E/C 5/18/4 attempts. Two old plus two replacement Q attempts are preserved. Genus cap1800 s, combined proof900 s, complete trial3000 s including cleanup60 s, owner reserve600 s. Physical work has its separate bounded owner; synthesis measurements do not establish routed area, timing or sign-off. Development cost remains unknown if no elapsed record exists. Technology remains LVT/TT with no independent numerical RC calibration.',
        sources=[snapshot_ref+'/cost_breakdown.csv',snapshot_ref+'/evidence_index.json','R9/config/r9_budget_epoch2.json','R9/control/recovery_epoch2/recovery_lineage.json'])
    if confirmed:
        baseline=completion['baseline'];winner=completion['winner']
        slides[8]['large']=f"min baseline {baseline['minimum_area']:.5f}    max winner {winner['maximum_area']:.5f}"
        slides[8]['closing']=f"Published conservative gain: {100*gain:.4f}%. Target {'met' if completion.get('target_met') else 'not met'}."
        slides[8]['notes']+=' Published completion binds '+json.dumps(winner['candidate'],sort_keys=True)+'. The min/max statistic includes all comparable repeats and is not a confidence interval.'
        slides[9]['closing']=f"Physical: {physical_status.replace('_',' ')}. Published gain: {100*gain:.4f}%.\nHistorical Q costs remain inside the inherited owner interval."
        slides[6]['closing']='All five B trials qualified. C adds one fresh original/MME repeat. Fanout: N/A.'
    elif finished:
        slides[8]['closing']='The published gate closed the bounded study with no confirmed gain.'
        slides[9]['closing']=f"Physical: {physical_status.replace('_',' ')}. Published outcome: complete_no_gain.\nHistorical Q costs remain inside the inherited owner interval."
    slides[9]['limits']+='\nDevelopment total: unknown; only the pre-native subtotal was timed.'
    if final:
        content['status_label']='CLOSED RESEARCH SNAPSHOT'
        content['status_text']='Published main outcome: '+str(completion.get('status'))+'. Physical: '+physical_status.replace('_',' ')+'.'
        slides[0]['notes']='This presentation records the named closed research snapshot. '+content['status_text']+' A closed presentation does not upgrade a partial or failed scientific outcome. '+slides[0]['notes'].replace('This is an interim report, not a final improvement claim.','The saved decision governs the scientific claim.')
    extra_slides,extra_refs=build_result_slides(snapshot,index,trials,selected)
    content['slides']=slides[:7]+[extra_slides[0],slides[7],extra_slides[1],slides[8],extra_slides[2],slides[9]]
    refs.extend(extra_refs)
    slides=content['slides']
    for slide in slides:
        slide['sources']=[s for s in slide.get('sources',[]) if '/analysis/' not in s or snapshot_ref in s]
        if snapshot_ref+'/evidence_index.json' not in slide['sources']:slide['sources'].append(snapshot_ref+'/evidence_index.json')
        slide['notes']+='\nSnapshot UTC: '+content['snapshot_date']+'. Values and pending states freeze at this instant.'
    return content

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--snapshot',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);parser.add_argument('--final',action='store_true')
    args=parser.parse_args();value=derive(args.snapshot,final=args.final)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2,ensure_ascii=False,allow_nan=False);stream.write('\n')
    print(json.dumps({'output':str(args.output),'snapshot':value['snapshot']['directory'],'status':value['status_text']}))
if __name__=='__main__':main()
