"""Read-only H1/H3 figures from one saved analysis snapshot; no EDA or claims.

Figure 2 is measured coverage, Figure 3 exists only for a published confirmed
winner. The descriptive 2x2 uses all current comparable attempts and never
replaces the completion gate's minimum-baseline/maximum-winner calculation.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys


def truth(value):
    return value is True or str(value).lower() == 'true'


def number(value):
    if value is None or value == '' or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def feasible(row):
    return (truth(row.get('accepted_receipt')) and truth(row.get('terminal'))
            and not truth(row.get('pending')) and row.get('classification') == 'valid_feasible'
            and row.get('proof_scope') == 'original_rtl_to_final_netlist'
            and row.get('proof_status') == 'pass' and truth(row.get('proof_normal_completion'))
            and number(row.get('area_library_area')) is not None
            and number(row.get('area_library_area')) > 0)


def counts(rows):
    result = dict(F=0, I=0, X=0, P=0)
    for row in rows:
        key = ('P' if truth(row.get('pending')) or not truth(row.get('terminal')) else
               'F' if feasible(row) else
               'I' if truth(row.get('accepted_receipt')) and row.get('classification') == 'valid_infeasible' else 'X')
        result[key] += 1
    return result


def aggregate(rows):
    """Strict descriptive cell: every attempted observation must be feasible."""
    c = counts(rows)
    values = [number(r.get('area_library_area')) for r in rows if feasible(r)]
    qualified = bool(rows) and len(values) == len(rows)
    identities = {(r.get('sources_sha256'), r.get('recipe_sha256')) for r in rows}
    qualified = qualified and len(identities) == 1 and all(all(x) for x in identities)
    return dict(counts=c, attempt_count=len(rows), valid=qualified,
                median=statistics.median(values) if qualified else None,
                minimum=min(values) if qualified else None, maximum=max(values) if qualified else None,
                run_ids=[r['run_id'] for r in rows],
                source_identity=next(iter(identities))[0] if qualified else None,
                recipe_identity=next(iter(identities))[1] if qualified else None,
                basis='all current-epoch non-diagnostic attempts for this exact RTL/recipe cell; missing or any nonqualified/pending attempt gives N/A')


def lock_from(index, name):
    found = []
    for path, value in index.get('selection_records', {}).items():
        if not isinstance(value, dict):
            continue
        lock = value.get('value') if value.get('kind') == name else value.get(name)
        if isinstance(lock, dict) and lock:
            found.append(lock)
        elif Path(path).stem == name and value:
            found.append(value)
    if not found:
        return {}
    encoded = {json.dumps(x, sort_keys=True) for x in found}
    if len(encoded) != 1:
        raise ValueError('Conflicting saved '+name+' selections')
    return found[0]


def attribution_table(rows, index):
    completion = index.get('published_completion') or {}
    baseline = completion.get('baseline', {}).get('recipe_id') or lock_from(index, 'baseline_lock').get('recipe_id')
    winner = completion.get('winner', {}).get('candidate') or lock_from(index, 'winner_lock').get('candidate') or {}
    variant, recipe = winner.get('variant_id'), winner.get('recipe_id')
    cells = {}
    for label, rtl in [('original', 'original'), ('variant', variant)]:
        for col, rec in [('reference', baseline), ('selected', recipe)]:
            cell = [r for r in rows if rtl is not None and rec is not None and
                    r.get('variant_id') == rtl and r.get('recipe_id') == rec]
            cells[label+'_'+col] = aggregate(cell)
    possible = bool(baseline and recipe and variant and variant != 'original' and baseline != recipe)
    valid = possible and all(c['valid'] for c in cells.values())
    if valid:
        valid = (cells['original_reference']['source_identity']==cells['original_selected']['source_identity']
                 and cells['variant_reference']['source_identity']==cells['variant_selected']['source_identity']
                 and cells['original_reference']['recipe_identity']==cells['variant_reference']['recipe_identity']
                 and cells['original_selected']['recipe_identity']==cells['variant_selected']['recipe_identity'])
    # Guide section 11: rows original/variant, columns reference/selected.
    # I = A11 - A10 - A01 + A00; negative means a greater selected-recipe RTL reduction.
    interaction = (cells['variant_selected']['median'] - cells['variant_reference']['median'] -
                   cells['original_selected']['median'] + cells['original_reference']['median']) if valid else None
    def show(c):
        n = '/'.join(str(c['counts'][k]) for k in ('F', 'I', 'X', 'P'))
        return ((f"{c['median']:.5f} [{c['minimum']:.5f}, {c['maximum']:.5f}]" if c['valid'] else 'N/A') + f'; {n}')
    markdown = ('**Descriptive RTL × recipe attribution.** Cells show median library_area [min, max] and '
                'F/I/X/P counts (feasible/infeasible/nonqualified/pending), using all current-epoch B/E/C '
                'attempts at each exact RTL/recipe identity. Missing, mixed-identity or nonfeasible cells '
                'are N/A. These adaptive unequal repeats establish no statistical or causal result.\n\n'
                f'| RTL | Reference: {baseline or "N/A (unlocked)"} | Selected: {recipe or "N/A (unlocked)"} |\n'
                '|---|---|---|\n'
                f'| Original | {show(cells["original_reference"])} | {show(cells["original_selected"])} |\n'
                f'| {variant or "N/A (no locked variant)"} | {show(cells["variant_reference"])} | {show(cells["variant_selected"])} |\n\n')
    markdown += (f'Descriptive interaction I = A(variant, selected) − A(variant, reference) − '
                 f'A(original, selected) + A(original, reference) = {interaction:.5f} library_area. '
                 'Negative I means the measured median RTL reduction is larger under the selected recipe.' if valid else
                 'Interaction I: N/A. It requires distinct recipes and four valid, matching cells.')
    return dict(baseline_recipe=baseline, variant_id=variant, selected_recipe=recipe,
                cells=cells, interaction_library_area=interaction, markdown=markdown,
                causal_claim=False, confidence_interval=False)


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local_path(value):
    """Interpret a WSL evidence location on Windows; preserve original refs."""
    text = str(value)
    match = re.match(r'^/mnt/([A-Za-z])/(.*)$',text)
    if os.name == 'nt' and match:
        return Path(match[1].upper()+':/'+match[2])
    return Path(text)


def frozen_catalog(index):
    """Read only the catalog identified through the snapshot's frozen contract."""
    root = local_path(index['source_root'])
    refs = [r for r in index.get('inputs', []) if r.get('kind') == 'frozen_contract']
    if len(refs) != 1:
        raise ValueError('Snapshot must identify one frozen contract for nominal coverage')
    ref_path = local_path(refs[0]['path'])
    path = ref_path if ref_path.is_absolute() else root / ref_path
    if sha(path) != refs[0]['sha256']:
        raise ValueError('Frozen contract differs from saved snapshot')
    ref = read_json(path)['inputs']['catalog']
    logical = local_path(ref['path'])
    path = logical if logical.is_absolute() else (root.parent / logical if logical.parts[0] == root.name else root / logical)
    if sha(path) != ref['sha256']:
        raise ValueError('Frozen catalog changed')
    return read_json(path), dict(path=str(path), sha256=ref['sha256'])


def pyplot():
    try:
        import matplotlib
    except ImportError:
        # Bundled Python 3.12 and the existing same-ABI project plotting packages.
        local = Path(r'D:\PICO\.venv\Lib\site-packages')
        if not local.is_dir():
            raise
        sys.path.append(str(local))
        import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5,
                         'axes.spines.top': False, 'axes.spines.right': False})
    return plt


def coverage_plot(rows, catalog, out):
    plt = pyplot()
    from matplotlib.patches import Rectangle, Patch
    variants = [v['candidate_id'] for v in catalog['variants']]
    recipes = ['MMM', 'MME', 'HHE']
    extra = sorted({r.get('recipe_id') for r in rows} - set(recipes))
    recipes += [x for x in extra if x]
    groups = defaultdict(list)
    for row in rows:
        groups[(row.get('variant_id'), row.get('recipe_id'))].append(row)
    colors = ['#eef0f2', '#cde8de', '#f4d6bd', '#ead0d5', '#d5e2f2']
    fig, ax = plt.subplots(figsize=(3.35, 4.75))
    cells = []
    for y, variant in enumerate(variants):
        for x, recipe in enumerate(recipes):
            group = groups[(variant, recipe)]
            c = counts(group)
            category = 4 if c['P'] else 3 if c['X'] else 2 if c['I'] else 1 if c['F'] else 0
            ax.add_patch(Rectangle((x-.5, y-.5), 1, 1, facecolor=colors[category], edgecolor='white', linewidth=.8))
            areas = [number(r['area_library_area']) for r in group if feasible(r)]
            label = (f'{statistics.median(areas):.2f}\n' if areas else '') + '/'.join(str(c[k]) for k in ('F','I','X','P')) if group else '—'
            ax.text(x,y,label,ha='center',va='center',fontsize=6.3)
            cells.append(dict(variant_id=variant,recipe_id=recipe,counts=c,run_ids=[r['run_id'] for r in group],
                              feasible_median_area=statistics.median(areas) if areas else None))
    ax.set(xlim=(-.5,len(recipes)-.5), ylim=(len(variants)-.5,-.5),
           xticks=range(len(recipes)), xticklabels=recipes, yticks=range(len(variants)), yticklabels=variants)
    ax.xaxis.tick_top(); ax.tick_params(length=0)
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.set_title('Figure 2. Measured RTL / recipe coverage',fontsize=8,pad=20,loc='right')
    ax.legend(handles=[Patch(facecolor=c,label=l) for c,l in zip(colors,['Unmeasured','Feasible','Infeasible','Nonqualified','Pending'])],
              loc='upper right',bbox_to_anchor=(1,-.025),ncol=2,frameon=False,fontsize=6.1)
    fig.subplots_adjust(left=.43,right=.99,top=.90,bottom=.12)
    png, svg = out/'figure_2_coverage.png', out/'figure_2_coverage.svg'
    fig.savefig(png,dpi=300); fig.savefig(svg); plt.close(fig)
    caption = ('**Figure 2. Measured RTL/recipe coverage.** Shaded cells report the median area of accepted feasible runs '
               '(when any), then F/I/X/P counts including every current-epoch non-diagnostic attempt. '
               'A dash is unmeasured, not zero. Pending/nonqualified/infeasible status takes visual precedence over '
               'feasible observations in a mixed cell. The 19 × 3 catalog is nominal coverage, not 57 completed circuits.')
    return dict(number=2,png=str(png.resolve()),svg=str(svg.resolve()),caption=caption,cells=cells)


def confirmed_delta(rows, mappings, index, out):
    completion = index.get('published_completion') or {}
    if (completion.get('winner_confirmed') is not True or
        completion.get('status') not in ('complete_target_met','complete_below_target')):
        return None
    if not (number(index.get('owner_ended_at')) is not None and completion.get('all_costs_final') is True
            and completion.get('checked_artifact_bytes') is True and index.get('owner_ledger_valid') is True):
        raise ValueError('Confirmed figure conflicts with owner/cost/evidence status')
    if any(truth(r.get('pending')) or not truth(r.get('terminal')) for r in rows):
        raise ValueError('Confirmed figure conflicts with an unresolved current operation')
    by_id = {r['run_id']: r for r in rows}
    def comparable(name):
        ids = completion[name]['run_ids']
        selected = [by_id[x] for x in ids if x in by_id]
        if len(selected) != len(ids) or not selected or not all(feasible(r) for r in selected):
            raise ValueError('Confirmed '+name+' observations are absent/nonqualified in snapshot')
        return selected
    baselines, winners = comparable('baseline'), comparable('winner')
    baseline = min(baselines,key=lambda r:(number(r['area_library_area']),r['run_id']))
    winner = min(winners,key=lambda r:(-number(r['area_library_area']),r['run_id']))
    if not math.isclose(number(baseline['area_library_area']), completion['baseline']['minimum_area'],abs_tol=1e-6):
        raise ValueError('Published baseline area differs')
    if not math.isclose(number(winner['area_library_area']), completion['winner']['maximum_area'],abs_tol=1e-6):
        raise ValueError('Published winner area differs')
    mapped = {r['run_id']:r for r in mappings if not r.get('evidence_error') and not truth(r.get('historical'))
              and r.get('epoch_id')==index.get('current_epoch_id')}
    def areas(row):
        m = mapped.get(row['run_id'])
        if m is None or m.get('raw_netlist_sha256') != row.get('raw_netlist_sha256'):
            raise ValueError('Confirmed mapped cell evidence missing')
        a = json.loads(m['cell_area_json'])
        if not a or any(number(v) is None or number(v)<0 for v in a.values()):
            raise ValueError('Invalid cell areas')
        if not math.isclose(sum(a.values()),number(row['area_library_area']),abs_tol=1e-5):
            raise ValueError('Cell areas do not sum to total')
        return a
    ba, wa = areas(baseline), areas(winner)
    delta = {cell:wa.get(cell,0)-ba.get(cell,0) for cell in ba.keys()|wa.keys()}
    selected = sorted(delta,key=lambda c:(-abs(delta[c]),c))[:8]
    bars = [(c.removesuffix('_ASAP7_75t_L'),delta[c]) for c in selected]
    if len(delta)>len(selected): bars.append(('Other cell types',sum(v for c,v in delta.items() if c not in selected)))
    plt = pyplot(); fig, ax = plt.subplots(figsize=(3.35,2.35))
    ax.barh(range(len(bars)),[v for _,v in bars],color=['#287c69' if v<0 else '#ba6657' for _,v in bars])
    ax.set_yticks(range(len(bars)),[c for c,_ in bars]);ax.invert_yaxis();ax.axvline(0,color='#444',linewidth=.6)
    ax.set_xlabel('Winner − baseline cell area (library_area)')
    ax.set_title('Figure 3. Confirmed mapped-area change',fontsize=8,loc='left')
    fig.tight_layout(pad=.7)
    png,svg=out/'figure_3_cell_area_delta.png',out/'figure_3_cell_area_delta.svg'
    fig.savefig(png,dpi=300);fig.savefig(svg);plt.close(fig)
    caption=(f'**Figure 3. Confirmed mapped-cell area difference.** The saved minimum-area comparable baseline '
             f'({baseline["run_id"]}) and maximum-area comparable winner ({winner["run_id"]}) are used, with lexical '
             f'run-ID tie breaking. Eight largest absolute cell-type contributions plus the residual sum to '
             f'{sum(delta.values()):.5f} library_area. Bars describe mapped area by cell type; they do not prove topology or causation.')
    return dict(number=3,png=str(png.resolve()),svg=str(svg.resolve()),caption=caption,
                baseline_run_id=baseline['run_id'],winner_run_id=winner['run_id'],cell_area_deltas=delta)


def build_research_figures(snapshot_dir, output_dir):
    snapshot, out = Path(snapshot_dir).resolve(), Path(output_dir).resolve()
    out.mkdir(parents=True,exist_ok=True)
    index=read_json(snapshot/'evidence_index.json')
    def csv_rows(name):
        with (snapshot/name).open(encoding='utf-8-sig',newline='') as h:
            return list(csv.DictReader(h))
    all_rows=csv_rows('trial_results.csv')
    rows=[r for r in all_rows if truth(r.get('eligible_current_epoch')) and not truth(r.get('historical'))
          and r.get('epoch_id')==index['current_epoch_id'] and r.get('phase')!='qualification' and r.get('role')!='diagnostic']
    if len({r['run_id'] for r in rows})!=len(rows): raise ValueError('Duplicate current run IDs')
    catalog, catalog_ref=frozen_catalog(index)
    coverage=coverage_plot(rows,catalog,out)
    attribution=attribution_table(rows,index)
    delta=confirmed_delta(rows,csv_rows('mapping_classes.csv'),index,out)
    figures=[coverage]+([delta] if delta else [])
    markdown='\n\n'.join(f'![Figure {f["number"]}]({Path(f["png"]).name})\n\n{f["caption"]}' for f in figures)
    markdown+='\n\n'+attribution['markdown']
    result=dict(schema='r9_1_research_figures_v1',snapshot=str(snapshot),epoch_id=index['current_epoch_id'],
                snapshot_at=index['snapshot_at'],figures=figures,attribution=attribution,markdown=markdown,
                native_launches=0,report_is_completion_authority=False,catalog=catalog_ref,
                inputs=[dict(path=str(snapshot/n),sha256=sha(snapshot/n)) for n in
                        ['evidence_index.json','trial_results.csv','mapping_classes.csv']])
    (out/'research_figures.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    (out/'research_figures.md').write_text(markdown+'\n',encoding='utf-8')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args(); result=build_research_figures(args.snapshot,args.output)
    print(json.dumps({k:result[k] for k in ('snapshot','epoch_id','native_launches')}))
    print('Figures: '+', '.join(str(f['number']) for f in result['figures']))


if __name__=='__main__': main()
