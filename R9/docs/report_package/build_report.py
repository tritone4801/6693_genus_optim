"""Prepare an evidence-driven report; render a final <=6-page PDF only on request.

This document tool reads an existing immutable analysis snapshot. It never starts
EDA, changes producer files, creates receipts, or decides campaign completion.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import html
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
CSV_FILES = ('trial_results.csv', 'baseline_and_confirmations.csv',
             'mapping_classes.csv', 'cost_breakdown.csv')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def truth(value):
    return value is True or str(value).lower() == 'true'


def number(value):
    if value is None or value == '' or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError):
        return None
    return result if math.isfinite(result) else None


def fmt(value, decimals=3):
    value = number(value)
    return 'unknown' if value is None else f'{value:,.{decimals}f}'


def utc(value):
    value = number(value)
    return 'unknown time' if value is None else datetime.fromtimestamp(value, timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def mapped_mechanism_note(row, label):
    """Describe actual saved leaf/path evidence without inferring topology."""
    histogram = json.loads(row.get('cell_histogram_json') or '{}')
    areas = json.loads(row.get('cell_area_json') or '{}')
    if not histogram or not areas:
        return ''
    if set(histogram) != set(areas):
        raise ValueError('Cell counts and areas have different keys for ' + row['run_id'])
    if any(number(v) is None or number(v) < 0 for v in areas.values()):
        raise ValueError('Invalid saved cell-area evidence for ' + row['run_id'])
    total = sum(float(v) for v in areas.values())
    dff_names = [name for name in histogram if name.startswith('DFF')]
    dff_count = sum(int(histogram[name]) for name in dff_names)
    dff_area = sum(float(areas.get(name, 0)) for name in dff_names)
    full_adders = sum(int(count) for name, count in histogram.items() if name.startswith('FAx'))
    note = (f'{label} (`{row["run_id"]}`) contains {row.get("leaf_count", "unknown")} mapped leaves, '
            f'including {dff_count} DFF-named cells'
            + (f' ({100*dff_area/total:.2f}% of its leaf-cell area)' if total > 0 else '')
            + f' and {full_adders} FAx full-adder cells.')
    path = row.get('critical_path_excerpt', '')
    start = re.search(r'^\s*Startpoint:\s*(?:\([^)]*\)\s*)?([^\r\n]+)', path, re.M)
    end = re.search(r'^\s*Endpoint:\s*(?:\([^)]*\)\s*)?([^\r\n]+)', path, re.M)
    if start and end:
        note += f' Its reported worst setup path runs from `{start.group(1).strip()}` to `{end.group(1).strip()}`.'
    return note


def digest(path):
    path = Path(path)
    return {'path': str(path.resolve()), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}


def table(headers, rows):
    def cell(value):
        return str(value).replace('|', '/').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(map(cell, headers)) + ' |',
                      '| ' + ' | '.join('---' for _ in headers) + ' |'] +
                     ['| ' + ' | '.join(map(cell, row)) + ' |' for row in rows])


def is_qualified(row):
    return truth(row.get('accepted_receipt')) and row.get('classification') in ('valid_feasible', 'valid_infeasible')


def is_feasible(row):
    return is_qualified(row) and row.get('classification') == 'valid_feasible'


def summarize_group(rows):
    counts = Counter('F' if is_feasible(r) else 'I' if is_qualified(r) else
                     'P' if truth(r.get('pending')) or not truth(r.get('terminal')) else 'X' for r in rows)
    areas = [number(r.get('area_library_area')) for r in rows if is_feasible(r)]
    areas = [a for a in areas if a is not None]
    wns = [number(r.get('setup_wns_s')) for r in rows if is_feasible(r)]
    wns = [w*1e12 for w in wns if w is not None]
    area_text = ('not measured' if not areas else fmt(areas[0], 4) if min(areas) == max(areas)
                 else f'{fmt(min(areas),4)} to {fmt(max(areas),4)}')
    return '/'.join(str(counts[k]) for k in ('F','I','X','P')), area_text, fmt(min(wns), 2) if wns else 'unknown'


def historical_text(root, inputs):
    path = root.parent/'R8/results/r8_campaign/summary.json'
    if not path.is_file():
        return 'R8 is historical context only; its result source is unavailable to this report build and supplies no R9.1 observation.'
    data = read_json(path)
    inputs.append(digest(path))
    # Values here are disclosed only after reading the named archived result.
    methods = data.get('methods', {})
    summaries = []
    for name in ('random','bo','cost_aware'):
        value = methods.get(name, {}).get('confirmation_attempt', {})
        area = number(value.get('area_library_area'))
        if area is None:
            area = number(value.get('area'))
        if area is not None:
            summaries.append(f'{name}: {fmt(area,4)}')
    if not summaries:
        return ('The archived R8 campaign is retained as separate historical context. Its fixed-RTL search results '
                'are not reused as fresh R9.1 controls, and the archive does not establish multiseed algorithm superiority.')
    return ('The archived R8 fixed-RTL campaign reported confirmation areas ('+'; '.join(summaries)+
            ') in library_area. It did not establish multiseed statistical superiority. Those observations '
            'are historical context, with no free baseline or candidate measurements carried into R9.1.')


def local_validation_text(root, inputs):
    path = root/'validation/rotate16_production_20261028/production_report.json'
    if path.is_file():
        inputs.append(digest(path))
        data = read_json(path)
        relation = data.get('relation_regression', {})
        raw = relation.get('simulation', {}).get('output', '')
        regression = re.search(r'REGRESSION_PASS cycles=(\d+) known_answers=(\d+) reads=(\d+) writes=(\d+)', raw)
        checks = re.search(r'RELATION_CHECKS rotation=(\d+) aligned=(\d+) boundary16=(\d+)', raw)
        if data.get('status') == 'pass' and relation.get('status') == 'pass' and regression and checks:
            cycles, answers, reads, writes = map(int,regression.groups())
            rotating, aligned, boundary = map(int,checks.groups())
            negative = ('A deliberately wrong t=16 boundary is detected. '
                        if data.get('boundary_negative_detected') is True else '')
            return (f'The preserved rotate16 production test records {cycles:,} cycles and {answers} known answers, '
                    f'including {rotating:,} rotating-state checks, {aligned:,} aligned-state checks, '
                    f'and {boundary} boundary checks. '+negative+
                    'The local relation monitor supports the transformation rationale but does not replace native sequential equivalence.')
    return 'The saved local qualification records are separate from native proof; no local pass is promoted into a native result.'


def make_figures(rows, output):
    measured = [r for r in rows if is_qualified(r) and number(r.get('area_library_area')) is not None
                and number(r.get('setup_wns_s')) is not None]
    if not measured:
        return '', []
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    fig_dir = output/'figures'
    fig_dir.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':9, 'axes.spines.top':False,
                         'axes.spines.right':False, 'savefig.dpi':220})
    fig, ax = plt.subplots(figsize=(3.45,2.55), layout='constrained')
    for title, predicate, color, marker in (
        ('Original', lambda r:r.get('variant_id')=='original', '#32566F','o'),
        ('Candidate', lambda r:r.get('variant_id')!='original' and is_feasible(r), '#A45724','s'),
        ('Infeasible candidate', lambda r:r.get('variant_id')!='original' and not is_feasible(r), '#9D3342','x')):
        subset = [r for r in measured if predicate(r)]
        if subset:
            ax.scatter([number(r['area_library_area']) for r in subset],
                       [number(r['setup_wns_s'])*1e12 for r in subset],
                       label=title, color=color, marker=marker, s=26, alpha=.85)
    ax.axhline(0, color='#777777', lw=.7, ls='--')
    ax.set_xlabel('Source-Liberty leaf area (library_area)')
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.set_ylabel('Setup WNS (ps)')
    ax.legend(fontsize=7, loc='best', frameon=False)
    ax.grid(alpha=.15)
    path = fig_dir/'area_setup.png'
    fig.savefig(path)
    plt.close(fig)
    # Keep the area/setup scatter as a supplementary asset. The main report's
    # four requested figures begin with actual elapsed owner wall below.
    text = ''
    files = [path]
    timed = sorted([r for r in rows if number(r.get('owner_elapsed_end_s')) is not None],
                   key=lambda r:number(r['owner_elapsed_end_s']))
    feasible = [r for r in timed if is_feasible(r) and number(r.get('area_library_area')) is not None]
    if len(feasible) > 1:
        fig, ax = plt.subplots(figsize=(3.45,2.55), layout='constrained')
        for title, predicate, color in (
            ('Original measured minimum', lambda r:r.get('variant_id')=='original', '#32566F'),
            ('Candidate measured minimum', lambda r:r.get('variant_id')!='original', '#A45724')):
            group = [r for r in feasible if predicate(r)]
            if group:
                best, values = math.inf, []
                for row in group:
                    best = min(best, number(row['area_library_area']))
                    values.append(best)
                ax.step([number(r['owner_elapsed_end_s'])/3600 for r in group], values,
                        where='post', marker='.', color=color, label=title)
        rejected = [r for r in timed if not is_qualified(r)]
        if rejected:
            ax.plot([number(r['owner_elapsed_end_s'])/3600 for r in rejected], [.015]*len(rejected),
                    '|', transform=ax.get_xaxis_transform(), color='#9D3342', label='Nonqualified attempt')
        ax.set_xlabel('Elapsed inherited owner wall (h)')
        ax.set_xlim(left=0)
        ax.set_ylabel('Minimum feasible area\n(library_area)')
        ax.legend(fontsize=7, loc='best', frameon=False)
        ax.grid(alpha=.15)
        path = fig_dir/'area_elapsed.png'
        fig.savefig(path)
        plt.close(fig)
        files.append(path)
        text += ('\n\n![Figure 1. Discovery trajectory from actual end times, including the inherited '
                 'qualification and repair interval. A sampled minimum is provisional, not the conservative '
                 'min-baseline/max-winner confirmation statistic. Red ticks retain nonqualified attempts.](figures/area_elapsed.png)')
    return text, files


def prepare(snapshot, contract_path, source, output, plots=True):
    index_path = snapshot/'evidence_index.json'
    index = read_json(index_path)
    contract = read_json(contract_path)
    if index.get('schema') != 'r9_1_analysis_evidence_index_v1':
        raise ValueError('Unsupported analysis snapshot schema')
    if contract.get('synthetic') is not False or contract.get('epoch_id') != index.get('current_epoch_id'):
        raise ValueError('Report requires a nonsynthetic contract matching the snapshot epoch')
    bound_contracts = [i.get('sha256') for i in index.get('inputs',[]) if i.get('kind')=='frozen_contract']
    if digest(contract_path)['sha256'] not in bound_contracts:
        raise ValueError('Contract bytes do not match the frozen contract recorded by the snapshot')
    epoch = contract['epoch_id']
    inputs = [digest(index_path), digest(contract_path), digest(source)]
    datasets = {}
    for name in CSV_FILES:
        path = snapshot/name
        with path.open(encoding='utf-8-sig', newline='') as handle:
            datasets[name] = list(csv.DictReader(handle))
        inputs.append(digest(path))
    all_rows = datasets['trial_results.csv']
    current = [r for r in all_rows if truth(r.get('eligible_current_epoch')) and
               not truth(r.get('historical')) and r.get('epoch_id')==epoch]
    old = [r for r in all_rows if truth(r.get('historical'))]
    scientific = [r for r in current if r.get('phase') != 'qualification']
    pending = [r for r in current if truth(r.get('pending')) or not truth(r.get('terminal'))]
    qualified = [r for r in scientific if is_qualified(r)]
    feasible = [r for r in qualified if is_feasible(r)]
    q = [r for r in current if r.get('phase')=='qualification']
    q_pass = [r for r in q if truth(r.get('accepted_receipt')) and truth(r.get('proof_normal_completion'))]
    completion = index.get('published_completion') or {}
    closed = number(index.get('owner_ended_at')) is not None
    completed = completion.get('status') in ('complete_target_met','complete_below_target','complete_no_gain')
    if completed and (pending or not closed or not completion.get('all_costs_final') or not completion.get('checked_artifact_bytes')):
        raise ValueError('Completion claim conflicts with pending work, owner state, or completion evidence')
    confirmed = completion.get('winner_confirmed') is True and completed
    status = completion.get('status') or ('closed_without_published_completion' if closed else 'in_progress')
    warning_text = (' Analysis warnings: '+ '; '.join(str(x) for x in index.get('warnings', []))+'.') if index.get('warnings') else ''
    current_status = (f'The snapshot at {utc(index.get("snapshot_at"))} records {len(current)} current-epoch attempts '
                      f'and {len(old)} preserved historical qualification attempts. The current cohort contains '
                      f'{len(q_pass)}/{len(q)} accepted proof-only controls, {len(scientific)} complete-trial records '
                      f'({sum(truth(r.get("admitted")) for r in scientific)} admitted), '
                      f'{len(qualified)} qualified PPA observations ({len(feasible)} feasible), and {len(pending)} pending operations. '
                      f'The recorded campaign status is `{status}`.'+warning_text)
    if not completed:
        current_status += ' This status does not establish a completed no-gain study or a confirmed improvement.'
    baseline_rows = []
    for recipe in ('MMM','MME','HHE'):
        group = [r for r in scientific if r.get('variant_id')=='original' and r.get('recipe_id')==recipe]
        counts, area, wns = summarize_group(group)
        baseline_rows.append((recipe, counts, area, wns))
    baseline_table = ('**Table 1. Fresh original-RTL controls and any confirmation repeats.** F/I/X/P denotes '
                      'feasible/infeasible/nonqualified-terminal/pending counts. Areas and minimum WNS below '
                      'use feasible accepted receipts only.\n\n'+table(['Recipe','F/I/X/P','Area range','Min WNS (ps)'], baseline_rows))
    groups = defaultdict(list)
    for row in scientific:
        if row.get('variant_id') != 'original':
            groups[(row.get('variant_id'), row.get('recipe_id'))].append(row)
    trial_table = 'No candidate PPA attempt is present in this snapshot.'
    if groups:
        trial_table = ('**Table 2. Candidate coverage, including unsuccessful attempts.** The full per-attempt '
                       'table remains in the accompanying CSV. F/I/X/P has the same meaning as Table 1.\n\n'+
                       table(['Variant / recipe','F/I/X/P','Area range','Min WNS (ps)'],
                             [(v+' / '+r,)+summarize_group(rows) for (v,r),rows in sorted(groups.items())]))
    failures = Counter(r.get('classification') or r.get('execution_status') or 'unclassified'
                       for r in scientific if truth(r.get('terminal')) and not is_qualified(r))
    if failures:
        trial_table += '\n\nRetained nonqualified terminal attempts: '+', '.join(f'{name} ({count})' for name,count in sorted(failures.items()))+'.'
    accepted_ids = {r['run_id'] for r in qualified}
    mapped = [r for r in datasets['mapping_classes.csv'] if r.get('run_id') in accepted_ids and not r.get('evidence_error')]
    classes = lambda key: len({r[key] for r in mapped if r.get(key)})
    h1 = (f'H1 has {len(mapped)} accepted mapped artifacts, with {classes("raw_netlist_sha256")} raw-byte identities, '
          f'{classes("text_class")} comment-stripped text classes, and {classes("histogram_class")} cell-histogram classes. '
          'These are mapping diagnostics; causal topology claims require the bound cell/path reports.') if mapped else 'H1 is unassessed: no accepted mapped artifact is available in this snapshot.'
    from mechanism_notes import build_mechanism_notes
    mechanisms=build_mechanism_notes(index,scientific,ROOT)
    inputs.append(digest(HERE/'mechanism_notes.py'))
    inputs.extend(mechanisms['input_files'])
    if mechanisms['markdown']:
        h1+='\n\n'+mechanisms['markdown']
    if mapped:
        by_id = {row['run_id']: row for row in mapped}
        first_mmm = next((row for row in qualified if row.get('variant_id') == 'original'
                          and row.get('recipe_id') == 'MMM' and row['run_id'] in by_id), None)
        candidates = [row for row in feasible if row.get('variant_id') != 'original'
                      and row['run_id'] in by_id and number(row.get('area_library_area')) is not None]
        notes = []
        if first_mmm and first_mmm['run_id'] not in mechanisms['covered_run_ids']:
            notes.append(mapped_mechanism_note(by_id[first_mmm['run_id']], 'The first fresh original/MMM control'))
        if candidates:
            best = min(candidates, key=lambda row: number(row['area_library_area']))
            if best['run_id'] not in mechanisms['covered_run_ids']:
                notes.append(mapped_mechanism_note(by_id[best['run_id']],
                    f'The lowest-area feasible candidate observation, {best["variant_id"]}/{best["recipe_id"]}'))
        if any(notes):
            h1 += '\n\n' + ' '.join(note for note in notes if note)
            h1 += (' These counts and path endpoints describe the cited runs. They do not reconstruct adder topology '
                   'or prove that an RTL rewrite caused the difference; final improvement remains subject to H2 confirmation.')
    crossed = defaultdict(set)
    for row in qualified:
        crossed[row['variant_id']].add(row['recipe_id'])
    actual_crosses = {v: sorted(r) for v,r in crossed.items() if v!='original' and len(r)>1}
    h3 = ('H3 has actual candidate recipe crossings for '+ '; '.join(v+' ('+', '.join(r)+')' for v,r in sorted(actual_crosses.items()))+
          '. The reported ranges are descriptive; interaction direction must be judged alongside matched original controls.') if actual_crosses else 'H3 is unassessed: no candidate has qualified measurements under more than one recipe.'
    confirmation = 'No final 3+1 confirmation claim is available in this snapshot.'
    if confirmed:
        gain = number(completion.get('confirmed_gain_fraction'))
        if gain is None:
            raise ValueError('Confirmed completion is missing its gain')
        baseline = completion['baseline']; winner = completion['winner']; candidate = winner['candidate']
        confirmation = (f'The published completion gate confirms `{candidate["variant_id"]}` / `{candidate["recipe_id"]}` '
                        f'against original / `{baseline["recipe_id"]}`. Across every comparable new-epoch attempt, '
                        f'min(B) = {fmt(baseline["minimum_area"],4)} and max(W) = {fmt(winner["maximum_area"],4)} '
                        f'library_area; conservative gain = {100*gain:.4f}%. '
                        f'The 1% target is {"met" if completion.get("target_met") else "not met"}; '
                        f'the 3% stretch is {"met" if completion.get("stretch_met") else "not met"}. '
                        'The gate includes fresh final 3+1 trials and earlier comparable repeats. This is not a confidence interval.')
    elif status == 'complete_no_gain':
        confirmation = ('The published gate records `complete_no_gain`: the predeclared bounded study closed with full '
                        'failure/cost accounting and no confirmed winner gain. This does not establish global optimality '
                        'or prove that all catalog actions are equivalent or unprofitable.')
    if completion.get('reasons'):
        confirmation += ' Recorded gate reasons: '+ '; '.join(map(str, completion['reasons']))+'.'
    h2 = ('H2: '+confirmation) if completed else 'H2 remains unconfirmed while the required controls, winner lock, or final repeated evidence are incomplete.'
    costs = datasets['cost_breakdown.csv']
    cost_rows = []
    for row in costs:
        value = number(row.get('complete_wall_s'))
        partial = number(row.get('observed_partial_wall_s'))
        elapsed = (fmt(value,1)+' s') if value is not None else (fmt(partial,1)+' s observed') if partial is not None else 'unknown / unrun'
        label = row['category']+(' (old, nested)' if row.get('aggregation_role')=='nested_prior_epoch' else '')
        cost_rows.append((label, row.get('status','unknown').replace('_',' '), elapsed))
    cost_text = '**Table 3. Observed wall costs; rows must not be summed.**\n\n'+table(['Scope','Status','Wall'],cost_rows)
    totals = [r for r in costs if r.get('aggregation_role')=='total']
    if totals:
        total = totals[0]
        cost_text += (f'\n\nOwner-level native and CPU totals are {fmt(total.get("native_wall_s"),1)} s and '
                      f'{fmt(total.get("measured_cpu_s"),1)} CPU-s. Known nested subtotals are '
                      f'{fmt(total.get("known_native_wall_subtotal_s"),1)} s and {fmt(total.get("known_cpu_subtotal_s"),1)} CPU-s; '
                      'a known subtotal is not a final total when any attempt remains unknown.')
    physical_rows = [r for r in costs if r.get('category')=='physical']
    physical_status = physical_rows[0].get('status','not_observed') if physical_rows else 'not_observed'
    physical = (f'H4 status in the snapshot is `{physical_status}`. No qualified routed improvement is inferred '
                'from synthesis measurements. A physical receipt and matched baseline/winner evidence are required '
                'before this section can claim physical retention.')
    recovery = contract.get('recovery_lineage') or {}
    recovery_text = ('The original positive fixture passed all public outputs. Its deliberately wrong public error '
                     'fixture produced exactly one NON-EQ point (/error), 1,844 equivalent points, zero aborted or '
                     'uncompared points, and the complete-proof marker, but returned exit 16. The original runner '
                     'treated every nonzero exit as an execution error, so qualification blocked. The installed '
                     'Conformal 21.20 manual [6] defines exit 16 as the NON-EQ bit alone. The corrected parser accepts '
                     'that code only for the predeclared negative fixture after full scope, completion, timeout, '
                     'cleanup, and diagnostic checks; it never turns a mismatch into equivalence. Original failed '
                     'receipts and the frozen producer remain unchanged. A separately authorized epoch starts its '
                     'comparable PPA cohort at zero, with two replacement Q attempts in addition to the two retained '
                     'attempts. The main deadline remains '+utc(recovery.get('owner_deadline'))+', and the Q deadline '
                     'remains '+utc(recovery.get('qualification_deadline'))+'. The 5/18/4 PPA caps remain unchanged. '
                     f'This snapshot records {len(q_pass)} accepted replacement fixtures.')
    if not recovery:
        raise ValueError('This revised report requires its explicit recovery lineage')
    abstract = (f'The published result is {status}, with {len(qualified)} qualified PPA observations. '+
                (f'Conservative confirmed gain is {100*number(completion["confirmed_gain_fraction"]):.4f}%.' if confirmed else
                 'No confirmed area improvement is claimed.'))
    conclusion = (confirmation+' The outcome is limited to this full peripheral, sampled action set, fixed tools, and selected TT model.') if completed else (
        f'At this snapshot, the experiment is {status}. The observed qualification repair establishes a stricter '
        'expected-negative execution interpretation, while preserving the original failure and elapsed budget. '
        f'{len(qualified)} qualified PPA observations are available; the required research closure is not yet established. '
        'Neither a 1% gain nor a completed no-gain outcome is claimed.')
    figure_text, figures = make_figures(scientific, output) if plots else ('', [])
    from research_figures import build_research_figures, attribution_table
    from physical_results import build_physical_report
    inputs.extend(digest(HERE/name) for name in ('research_figures.py','physical_results.py'))
    if plots:
        research=build_research_figures(snapshot,output/'figures/research')
        for figure in research['figures']:
            path=Path(figure['png'])
            caption=figure['caption'].replace('**','')
            figure_text+='\n\n!['+caption+']('+path.relative_to(output).as_posix()+')'
            figures.extend(Path(figure[key]) for key in ('png','svg') if figure.get(key))
        attribution=research['attribution']
    else:
        attribution=attribution_table(scientific,index)
    h3+='\n\n'+attribution['markdown']
    physical_report=build_physical_report(snapshot,output,main_contract_sha256=digest(contract_path)['sha256'],plot=plots)
    physical=physical_report['markdown']
    if confirmed:
        candidate=completion['winner']['candidate']
        target_note=('The 1% target and 3% stretch are not met. ' if not completion.get('target_met') and not completion.get('stretch_met') else
                     f'The 1% target is {"met" if completion.get("target_met") else "not met"}; '
                     f'the 3% stretch is {"met" if completion.get("stretch_met") else "not met"}. ')
        conclusion=(f'The bounded study confirms {100*number(completion["confirmed_gain_fraction"]):.4f}% '
                    f'conservative area reduction for `{candidate["variant_id"]}` / `{candidate["recipe_id"]}` '
                    'against the strongest fresh original-RTL baseline. '+target_note+
                    'Mapped-cell and recipe observations remain descriptive, limited to this peripheral, sampled domain, fixed tools and selected TT model.')
    if physical_report['status']=='physical_unqualified':
        abstract+=' Conditional physical qualification failed; no postroute retention result is established.'
        conclusion+=' The physical baseline did not qualify, so retention remains unassessed.'
    if index.get('physical_results'):
        inputs.append(digest(snapshot/index['physical_results']['path']))
    for figure in physical_report['figures']:
        path=Path(figure['png'])
        old='![Figure '+str(figure['number'])+'](figures/'+path.name+')\n\n'+figure['caption']
        physical=physical.replace(old,'!['+figure['caption'].replace('**','')+']('+path.relative_to(output).as_posix()+')')
        figures.extend(Path(figure[key]) for key in ('png','svg') if figure.get(key))
    tokens = {'ABSTRACT_OBSERVATION':abstract, 'HISTORY':historical_text(ROOT,inputs),
              'LOCAL_VALIDATION':local_validation_text(ROOT,inputs), 'QUALIFICATION_RECOVERY':recovery_text,
              'CURRENT_STATUS':current_status, 'BASELINE_TABLE':baseline_table, 'TRIAL_TABLE':trial_table,
              'HYPOTHESIS_RESULTS':h1+'\n\n'+h2+'\n\n'+h3, 'FIGURES':figure_text,
              'CONFIRMATION':confirmation, 'COSTS':cost_text, 'PHYSICAL':physical,
              'CONCLUSION':conclusion, 'EVIDENCE_NOTE':f'Epoch `{epoch}`; snapshot `{snapshot.name}`; source data and input bindings accompany this report.'}
    text = source.read_text(encoding='utf-8-sig')
    for key,value in tokens.items():
        text = text.replace('{{'+key+'}}', value)
    if re.search(r'\{\{[^}]+\}\}', text):
        raise ValueError('Unresolved report template token')
    text = text.replace('## Abstract', '## Abstract\n\n**Evidence snapshot: '+utc(index['snapshot_at'])+'. '+
                        ('Main owner closed.' if closed else 'Interim manuscript; native work remains active.')+'**',1)
    (output/'report.md').write_text(text,encoding='utf-8')
    model = {'schema':'r9_1_report_build_v1','epoch_id':epoch,'snapshot':str(snapshot.resolve()),
             'snapshot_at':index['snapshot_at'],'owner_closed':closed,'status':status,
             'pending_attempts':len(pending),'current_attempts':len(current),'historical_attempts':len(old),
             'qualified_ppa':len(qualified),'feasible_ppa':len(feasible),'winner_confirmed':confirmed,
             'physical_status':physical_report['status'],'physical_comparison_qualified':physical_report['comparison_qualified'],
             'mechanism_evidence':mechanisms,
             'report_is_completion_authority':False,'published_completion':completion or None,
             'input_files':inputs,'figures':[digest(p) for p in figures],
             'generator':digest(__file__),'source_template':str(source.resolve()),
             'final_render_allowed':closed and not pending and bool(completion)}
    (output/'report_build.json').write_text(json.dumps(model,indent=2)+'\n',encoding='utf-8')
    return model


def inline(value):
    value = str(value).replace('\u2013','-').replace('\u2014','-').replace('\u2011','-').replace('\u2212','-')
    value = value.replace('\u2265','>=').replace('\u2264','<=')
    value = html.escape(value,quote=False)
    value = re.sub(r'\[([^\]]+)\]\((https://[^)]+)\)',r'<a href="\2" color="#32566F">\1</a>',value)
    value = re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',value)
    return re.sub(r'`([^`]+)`',r'<i>\1</i>',value)


def blocks(text):
    lines = text.splitlines(); result=[]; pending=[]; i=0
    def flush():
        if pending:
            result.append(('paragraph',' '.join(pending))); pending.clear()
    while i<len(lines):
        line=lines[i].strip()
        if not line: flush()
        elif line.startswith('# '): flush(); result.append(('title',line[2:]))
        elif line.startswith('## '): flush(); result.append(('heading',line[3:]))
        elif line.startswith('!['):
            flush(); match=re.fullmatch(r'!\[(.+)\]\((.+)\)',line)
            if not match: raise ValueError('Unsupported figure syntax')
            result.append(('image',match.groups()))
        elif line.startswith('- '): flush(); result.append(('bullet',line[2:]))
        elif line.startswith('|'):
            flush(); rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[: -]+',c) for c in cells): rows.append(cells)
                i+=1
            result.append(('table',rows)); continue
        else: pending.append(line)
        i+=1
    flush(); return result


def render(source, output, model, font_dir):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import BaseDocTemplate, Frame, Image, KeepTogether, PageTemplate, Paragraph, Spacer, Table, TableStyle
    from pypdf import PdfReader
    normal,bold,italic='Times-Roman','Times-Bold','Times-Italic'
    if (font_dir/'times.ttf').is_file():
        for name,file in [('Paper','times.ttf'),('Paper-Bold','timesbd.ttf'),('Paper-Italic','timesi.ttf'),('Paper-BoldItalic','timesbi.ttf')]:
            pdfmetrics.registerFont(TTFont(name,str(font_dir/file)))
        pdfmetrics.registerFontFamily('Paper',normal='Paper',bold='Paper-Bold',italic='Paper-Italic',boldItalic='Paper-BoldItalic')
        normal,bold,italic='Paper','Paper-Bold','Paper-Italic'
    w,h=letter; margin=42; gutter=18; width=w-2*margin; column=(width-gutter)/2
    ink=colors.HexColor('#122536'); accent=colors.HexColor('#32566F'); rule=colors.HexColor('#AEBCC5')
    styles={
        'body':ParagraphStyle('Body',fontName=normal,fontSize=10,leading=12,alignment=TA_JUSTIFY,textColor=ink,spaceAfter=4,allowWidows=0,allowOrphans=0),
        'heading':ParagraphStyle('Heading',fontName=bold,fontSize=10.5,leading=12.6,textColor=accent,spaceBefore=7,spaceAfter=4,keepWithNext=True),
        'title':ParagraphStyle('Title',fontName=bold,fontSize=17,leading=19,alignment=TA_CENTER,textColor=ink),
        'byline':ParagraphStyle('Byline',fontName=normal,fontSize=10,leading=12,alignment=TA_CENTER,textColor=ink),
        'table':ParagraphStyle('Table',fontName=normal,fontSize=8.7,leading=10.2,textColor=ink),
        'table_head':ParagraphStyle('TableHead',fontName=bold,fontSize=8.7,leading=10.2,textColor=ink),
        'caption':ParagraphStyle('Caption',fontName=italic,fontSize=9,leading=10.5,textColor=ink,spaceAfter=5),
        'reference':ParagraphStyle('Reference',fontName=normal,fontSize=9,leading=10.6,textColor=ink,spaceAfter=4),
    }
    parsed=blocks(source.read_text(encoding='utf-8-sig'))
    title=next(v for k,v in parsed if k=='title'); parsed.remove(('title',title))
    byline=next(v for k,v in parsed if k=='paragraph'); parsed.remove(('paragraph',byline))
    def draw(canvas,doc):
        canvas.saveState(); canvas.setTitle(title); canvas.setAuthor('Shangqi Han')
        canvas.setSubject('R9.1 observed research report; synthesis and physical claims separated')
        canvas.setFont(normal,8); canvas.setFillColor(accent)
        canvas.drawString(margin,h-25,'EECS E6693 | SHA224/SHA256 RTL AND SYNTHESIS STUDY')
        canvas.drawRightString(w-margin,h-25,model['epoch_id'])
        canvas.setStrokeColor(rule); canvas.setLineWidth(.4); canvas.line(margin,34,w-margin,34)
        canvas.setFillColor(ink); canvas.drawString(margin,23,'Private course project | Evidence-based research report')
        canvas.drawRightString(w-margin,23,str(doc.page))
        if doc.page==1:
            p=Paragraph(inline(title),styles['title']); _,ph=p.wrap(width,80); p.drawOn(canvas,margin,h-47-ph)
            p=Paragraph(inline(byline),styles['byline']); _,bh=p.wrap(width,30); p.drawOn(canvas,margin,h-54-ph-bh)
        canvas.restoreState()
    def frames(top):
        return [Frame(x,48,column,top-48,id=str(i),leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
                for i,x in enumerate((margin,margin+column+gutter))]
    doc=BaseDocTemplate(str(output),pagesize=letter,pageCompression=1)
    doc.addPageTemplates([PageTemplate(id='First',frames=frames(665),onPage=draw,autoNextPageTemplate='Later'),
                          PageTemplate(id='Later',frames=frames(746),onPage=draw)])
    story=[]; references=False
    for kind,value in parsed:
        if kind=='heading':
            references=value=='References'; story.append(Paragraph(inline(value),styles['heading']))
        elif kind in ('paragraph','bullet'):
            story.append(Paragraph(('- '+inline(value)) if kind=='bullet' else inline(value),styles['reference' if references else 'body']))
        elif kind=='image':
            caption,path=value; path=(source.parent/path).resolve()
            if not path.is_relative_to(source.parent.resolve()): raise ValueError('Figure escaped report output directory')
            from PIL import Image as PillowImage
            with PillowImage.open(path) as source_image:
                width_px,height_px=source_image.size
            image=Image(str(path),width=column,height=column*height_px/width_px)
            story.append(KeepTogether([image,Paragraph(inline(caption),styles['caption'])]))
        elif kind=='table':
            n=len(value[0]); fractions={3:[.30,.32,.38],4:[.30,.15,.32,.23]}.get(n,[1/n]*n)
            rows=[[Paragraph(inline(c),styles['table_head' if i==0 else 'table']) for c in row] for i,row in enumerate(value)]
            t=Table(rows,colWidths=[column*f for f in fractions],repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8EEF2')),
                ('LINEABOVE',(0,0),(-1,0),.5,accent),('LINEBELOW',(0,0),(-1,0),.3,rule),
                ('LINEBELOW',(0,-1),(-1,-1),.5,accent),('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3),
                ('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
            story.extend([t,Spacer(1,5)])
    doc.build(story)
    reader=PdfReader(output); pages=len(reader.pages)
    if pages>6: raise ValueError(f'Report has {pages} pages; edit content/layout before publishing (maximum 6)')
    extracted=' '.join(('\n'.join(p.extract_text() for p in reader.pages)).split())
    for required in ('qualified_revised','33 public output','instructor approval','not a confidence interval'):
        if required not in extracted: raise ValueError('Missing required extracted text: '+required)
    return pages


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,required=True,help='Existing immutable analysis snapshot directory')
    parser.add_argument('--contract',type=Path,required=True,help='Matching actual frozen contract')
    parser.add_argument('--source',type=Path,default=HERE/'report_source.md')
    parser.add_argument('--output-dir',type=Path,default=HERE/'prepared')
    parser.add_argument('--no-plots',action='store_true',help='Prepare text without scientific plots')
    parser.add_argument('--render-final',action='store_true',help='Create PDF only after actual owner closure and published completion; PDF skill marker must precede first authoring call')
    parser.add_argument('--font-dir',type=Path,default=Path('C:/Windows/Fonts'))
    args=parser.parse_args(); output=args.output_dir.resolve()
    if not output.is_relative_to(HERE): raise ValueError('All outputs must remain under docs/report_package')
    output.mkdir(parents=True,exist_ok=True)
    model=prepare(args.snapshot.resolve(),args.contract.resolve(),args.source.resolve(),output,not args.no_plots)
    result={'prepared':str(output/'report.md'),'status':model['status'],'qualified_ppa':model['qualified_ppa'],'pdf_created':False}
    if args.render_final:
        if not model['final_render_allowed']: raise ValueError('Final PDF deferred: owner is active, attempts are pending, or no published completion exists')
        pdf=output/'R9_1_Research_Report.pdf'
        result.update(pdf_created=True,pdf=str(pdf),pages=render(output/'report.md',pdf,model,args.font_dir))
    print(json.dumps(result))


if __name__=='__main__':
    main()
