#!/usr/bin/env python3
"""Prepare an English course report; render only with the explicit render command.

Preparation does not create a PDF or a publication marker. The later PDF
authoring operation and visual inspection belong to the invoking root agent.
The separate draft builder remains the authority for saved-snapshot checks.
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
import html
import importlib.util
import json
import math
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('r9_2_saved_report', HERE/'build_report.py')
saved = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(saved)
LAYOUT = {'page_size': (612, 792), 'columns': 2, 'margin': 42,
          'gutter': 18, 'body_font_size': 10, 'body_leading': 12,
          'table_font_size': 10, 'caption_font_size': 10, 'max_pages': 6}
LABELS = dict(zip(saved.CANDIDATES, ('V'+str(i) for i in range(9))))


def dump(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def scope_output(path):
    path = Path(path).resolve()
    if path == HERE or not path.is_relative_to(HERE):
        raise ValueError('Course outputs must stay below docs/r9_2_report_package')
    return path


def display(value, decimals=3):
    return saved.fmt(value, decimals)


def compact_cell(value):
    area = '-' if value['minimum'] is None else display(value['minimum'], 3)
    return area+'; '+'/'.join(str(value['counts'][k]) for k in 'FIXP')


def snapshot_readiness(data, model):
    completion = data['completion'] or {}
    main_closed = bool(completion and completion.get('all_costs_final') is True
        and data['index'].get('owner_ledger_valid') is True
        and saved.number(data['index'].get('owner_ended_at')) is not None
        and not any(saved.pending(r) for r in model['trials'] if saved.current(r, model['epoch_id'])))
    physical = data['physical']
    physical_closed = not physical or bool(physical.get('source_bindings_valid') is True
        and (physical.get('projection') or {}).get('cost_final') is True)
    return {'closed_main_snapshot': main_closed, 'physical_terminal_or_absent': physical_closed,
            'final_render_ready': main_closed and physical_closed,
            'report_is_completion_authority': False}


def mapping_notes(model):
    """Keep mapped diagnostics distinct from the strict published statistic."""
    trials = {r['run_id']: r for r in model['trials']
              if saved.current(r, model['epoch_id']) and saved.ppa(r) and saved.feasible(r)
              and r.get('proof_status') == 'pass' and saved.number(r.get('area_library_area')) is not None
              and saved.number(r['area_library_area']) > 0}
    mapped = {}
    for row in model['mapping_classes']:
        trial = trials.get(row.get('run_id'))
        if not trial or row.get('evidence_error') or not row.get('raw_netlist_sha256'):
            continue
        if row.get('variant_id') != trial.get('variant_id') or row.get('recipe_id') != trial.get('recipe_id'):
            raise ValueError('Mapped diagnostic identities differ from their measured trial')
        if not saved.current(row, model['epoch_id']):
            raise ValueError('Mapped diagnostic has a foreign epoch')
        if row['run_id'] in mapped:
            raise ValueError('Duplicate mapped diagnostic for the measured trial')
        mapped[row['run_id']] = row
    count = lambda key: len({r[key] for r in mapped.values() if r.get(key)})
    text = (f'The snapshot reports {len(mapped)} feasible mapped artifacts: '
            f'{count("raw_netlist_sha256")} raw-byte, {count("text_class")} comment-stripped text, '
            f'and {count("histogram_class")} histogram classes. These identities do not establish topology equivalence. '
            f'All {len(model["mapping_classes"])} mapped-diagnostic rows remain in the companion CSV/model.')
    if not mapped:
        text += ' Mapped-cell analysis is unassessed: no accepted feasible mapped artifact is present in this snapshot.'
    selected = []
    c = model['confirmation'];baseline = candidate = None
    area = lambda r: saved.number(r['area_library_area'])
    if c.get('winner_confirmed') is True:
        if c.get('published') is not True:
            raise ValueError('Confirmed mapping comparison requires the strict published model')
        def cohort(ids, variant, recipe):
            rows = [trials[run] for run in ids if run in trials
                    and trials[run]['variant_id'] == variant and trials[run]['recipe_id'] == recipe]
            if not rows or len(rows) != len(ids):
                raise ValueError('Published mapping cohort differs from its qualified trials')
            return rows
        baseline = min(cohort(c['baseline_runs'], 'original', c['baseline_recipe']), key=area)
        candidate = max(cohort(c['winner_runs'], c['winner_variant'], c['winner_recipe']), key=area)
        selected = [(baseline, 'Published cohort minimum baseline'),
                    (candidate, 'Published cohort maximum comparable winner')]
        text += ' Selected diagnostics use the strict published min-B/max-W cohort, chosen before checking mapping availability.'
    else:
        text += (' The published decision has no confirmed winner mechanism cohort; E examples remain screening-only.'
                 if c.get('published') else ' Selected examples are screening-only; no published confirmed winner cohort is available.')
        originals = [r for r in trials.values() if r['variant_id'] == 'original']
        if originals:
            baseline = min(originals, key=area)
            selected.append((baseline, 'Screening-only strongest fresh original reference'))
        examples = [r for r in trials.values() if r['variant_id'] not in {'original', 'combo_t1_w0_b1_d1'}
                    and r.get('phase') in {'candidate', 'screen_and_refine'}]
        if examples:
            candidate = min(examples, key=area)
            selected.append((candidate, 'Screening-only minimum new-mechanism E observation'))
    if baseline and candidate:
        if baseline['recipe_id'] != candidate['recipe_id']:
            text += (f' Recipes differ ({baseline["recipe_id"]} versus {candidate["recipe_id"]}); '
                     'this supports only a joint RTL/recipe observation.')
        else:
            text += f' Both selected observations use recipe {baseline["recipe_id"]}.'
    incumbent = [r for r in trials.values() if r['variant_id'] == 'combo_t1_w0_b1_d1'
                 and r.get('phase') in {'candidate', 'screen_and_refine'}]
    if incumbent and (candidate is None or candidate['variant_id'] != 'combo_t1_w0_b1_d1'):
        selected.append((min(incumbent, key=area), 'Fresh incumbent reference only'))
    for trial, label in selected:
        identity = f'{LABELS[trial["variant_id"]]}/{trial["variant_id"]}/{trial["recipe_id"]} (`{trial["run_id"]}`)'
        row = mapped.get(trial['run_id'])
        if row is None:
            text += f' {label}, {identity}: mapped-cell analysis is unassessed; the exact selected mapping is unavailable. No alternative run substitutes for it.'
            continue
        counts = json.loads(row.get('cell_histogram_json') or '{}')
        areas = json.loads(row.get('cell_area_json') or '{}')
        if not counts or not areas:
            text += f' {label}, {identity}: mapped-cell analysis is unassessed; its complete cell inventory is unavailable. No alternative run substitutes for it.'
            continue
        if not isinstance(counts, dict) or not isinstance(areas, dict) or set(counts) != set(areas) or any(saved.number(v) is None or float(v) < 0
                or not float(v).is_integer() for v in counts.values()) or any(
                saved.number(v) is None or float(v) < 0 for v in areas.values()):
            raise ValueError('Invalid mapped cell-count/area diagnostics')
        leaves = sum(int(v) for v in counts.values())
        if saved.number(row.get('leaf_count')) != leaves or not math.isclose(
                sum(float(v) for v in areas.values()), float(trial['area_library_area']), abs_tol=0.0005):
            raise ValueError('Mapped leaf counts/areas differ from the saved measured area')
        dff = sum(int(v) for k, v in counts.items() if k.startswith('DFF'))
        fa = sum(int(v) for k, v in counts.items() if k.startswith('FAx'))
        text += (f' {label}, {identity}, area {display(trial["area_library_area"], 5)}, '
                 f'reports {leaves} leaves, {dff} DFF-named and {fa} FAx-named cells.')
        path = row.get('critical_path_excerpt', '')
        start = re.search(r'^\s*Startpoint:\s*([^\r\n]+)', path, re.M)
        end = re.search(r'^\s*Endpoint:\s*([^\r\n]+)', path, re.M)
        if start and end:
            text += f' Its reported worst setup path is `{start.group(1).strip()}` to `{end.group(1).strip()}`.'
    return text+' Cell names and endpoint changes do not reconstruct CSA connectivity or prove causal area savings.'


def pilot_baseline(model):
    rows = [r for r in model['trials'] if saved.current(r, model['epoch_id']) and saved.feasible(r)
            and r.get('phase') == 'baseline' and r.get('variant_id') == 'original'
            and saved.number(r.get('area_library_area')) is not None]
    return min(rows, key=lambda r: saved.number(r['area_library_area'])) if rows else None


def pilot_cell_composition(model):
    """Current saved baseline and first qualified E observations; never confirmation."""
    current = [r for r in model['trials'] if saved.current(r, model['epoch_id']) and saved.feasible(r)]
    baseline = pilot_baseline(model)
    if baseline is None:
        return 'Pilot cell composition is unassessed: no qualified feasible current baseline area is available.'
    recipe = baseline['recipe_id']; base_area = saved.number(baseline['area_library_area'])
    pilots = {}
    for trial in current:
        if (trial.get('phase') in {'candidate', 'screen_and_refine'} and trial.get('recipe_id') == recipe
                and trial.get('variant_id') != 'original'):
            if trial.get('variant_id') not in LABELS:
                raise ValueError('Pilot is outside the frozen variant domain')
            pilots.setdefault(trial['variant_id'], trial)

    def counts(trial):
        rows = [r for r in model['mapping_classes'] if r.get('run_id') == trial['run_id']]
        if len(rows) > 1:
            raise ValueError('Duplicate pilot mapped diagnostics')
        if not rows or rows[0].get('evidence_error') or not rows[0].get('raw_netlist_sha256'):
            return ['unknown'] * 3
        row = rows[0]
        if (not saved.current(row, model['epoch_id']) or row.get('variant_id') != trial.get('variant_id')
                or row.get('recipe_id') != trial.get('recipe_id')):
            raise ValueError('Pilot mapped identities differ from the measured trial')
        leaves = saved.number(row.get('leaf_count'))
        if leaves is not None and (leaves < 0 or not leaves.is_integer()):
            raise ValueError('Invalid pilot leaf count')
        shown_leaves = int(leaves) if leaves is not None else 'unknown'
        histogram = json.loads(row.get('cell_histogram_json') or '{}')
        areas = json.loads(row.get('cell_area_json') or '{}')
        if not histogram or not areas:
            return [shown_leaves, 'unknown', 'unknown']
        if (not isinstance(histogram, dict) or not isinstance(areas, dict) or set(histogram) != set(areas)
                or any(saved.number(v) is None or float(v) < 0 or not float(v).is_integer() for v in histogram.values())
                or any(saved.number(v) is None or float(v) < 0 for v in areas.values())):
            raise ValueError('Invalid complete pilot cell inventory')
        if leaves is not None and sum(int(v) for v in histogram.values()) != int(leaves):
            raise ValueError('Pilot histogram differs from recorded leaves')
        area = saved.number(trial.get('area_library_area'))
        if area is not None and not math.isclose(math.fsum(float(v) for v in areas.values()), area,
                                                rel_tol=1e-12, abs_tol=1e-8):
            raise ValueError('Pilot cell areas differ from measured area')
        return [shown_leaves, sum(int(v) for k,v in histogram.items() if k.startswith('DFF')),
                sum(int(v) for k,v in histogram.items() if k.startswith('FAx'))]

    rows = []
    for trial in [baseline] + [pilots[v] for v in saved.CANDIDATES if v in pilots]:
        area = saved.number(trial.get('area_library_area'))
        delta = 'unknown' if area is None else f'{area-base_area:+.5f}'
        rows.append([LABELS[trial['variant_id']], delta] + counts(trial))
    return (f'Same-recipe screening panel: **{recipe}**. Reference: `{baseline["run_id"]}`, original/{recipe}, area {base_area:.5f}; '
            'the smallest observed qualified baseline selects the recipe. Each other row is the first accepted '
            'feasible E/pilot for that variant under this recipe in saved trial order. Area delta is pilot minus '
            'this single reference (negative is smaller), a screening comparison, not min-B/max-W confirmation. '
            'It does not substitute the selected/confirmed candidate under another recipe into this panel.\n\n'+
            saved.markdown_table(['ID', 'Area delta', 'Leaves', 'DFF', 'FAx'], rows))


def cost_table(model):
    rows = []
    for row in model['costs']:
        full, partial = saved.number(row.get('complete_wall_s')), saved.number(row.get('observed_partial_wall_s'))
        wall = display(full) if full is not None else 'partial '+display(partial) if partial is not None else 'unknown'
        def total_or_known(total, known):
            if saved.number(row.get(total)) is not None:
                return display(row[total])
            return 'known '+display(row[known]) if saved.number(row.get(known)) is not None else 'unknown'
        rows.append([row.get('category', 'unknown')+' / '+row.get('status', 'unknown')+
                     '; '+row.get('aggregation_role', 'unknown'), wall,
                     total_or_known('native_wall_s', 'known_native_wall_subtotal_s')+' / '+
                     total_or_known('measured_cpu_s', 'known_cpu_subtotal_s')])
    return saved.markdown_table(['Scope / status; role', 'Wall / partial', 'Native / CPU'], rows)


def qualification_text(model):
    q = [r for r in model['trials'] if r.get('phase') == 'qualification'
         and saved.current(r, model['epoch_id'])]
    if not q:
        return 'Saved native Q fixture records: none.'
    positive = negative = 0
    other = Counter()
    for row in q:
        expected = (row.get('classification') == 'diagnostic_expected_result'
                    and saved.truth(row.get('accepted_receipt')) and saved.truth(row.get('terminal')))
        if expected and row.get('variant_id') == 'original' and row.get('proof_status') == 'pass':
            positive += 1
        elif expected and row.get('variant_id') == 'qualification_negative' and row.get('proof_status') == 'fail':
            negative += 1
        else:
            other[row.get('classification') or 'unknown'] += 1
    text = f'Saved native Q fixtures: positive EQ ({positive}); deliberate negative NON-EQ detection ({negative}).'
    if other:
        text += ' Other/unresolved fixture records: '+', '.join(f'{k} ({v})' for k,v in sorted(other.items()))+'.'
    return text


def physical_text(model):
    status = model['physical_status']
    if not model['physical_evidence']:
        return f'R9.2 physical status: **{status}**. No R9.2 routed observation is bound by this snapshot.'
    evidence = model['physical_evidence']
    qualified = model['physical_comparison_qualified']
    text = (f'R9.2 physical status: **{status}**. A complete physical comparison is '
            f'{"qualified" if qualified else "not qualified"} by the bound projection; '
            'its outcome is separate from synthesis confirmation.')
    if evidence.get('source_bindings_valid') is not True:
        return (text+' Unresolved physical source bindings prohibit reporting physical metrics. '+
                '; '.join(str(x) for x in evidence.get('diagnostics', [])))
    rows = []
    for row in (evidence.get('projection') or {}).get('attempts', []):
        measurement = row.get('measurement') or {}
        area = display(measurement.get('area_library_area')) if row.get('qualified') is True else 'not qualified'
        rows.append([row.get('role', 'unknown'), row.get('execution_status', 'unknown'), area])
    if rows:
        text += '\n\n'+saved.markdown_table(['Physical role', 'Execution', 'Route leaf area'], rows)
    failures = evidence.get('native_failures') or []
    if failures:
        text += ' Retained native failure observations: '+'; '.join(
            f'{r.get("role", "unknown")} / {r.get("run_id", "unknown")}: '
            f'{r.get("diagnostic_code", "unknown")} at {r.get("stage", "unknown")}, '
            f'command {r.get("command") or "unknown"}, exit {r.get("native_exit_code", "unknown")}'
            for r in failures)+'. Full raw messages and source identities remain in the companion model.'
    return text


def compose(data, model, template, figure_paths=()):
    c = model['confirmation']
    stamp = saved.number(model.get('snapshot_at'))
    snapshot_label = (datetime.fromtimestamp(stamp, timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
                      if stamp is not None else str(model.get('snapshot_at') or Path(model['snapshot']).name))
    if c['winner_confirmed']:
        outcome = (f'The published decision is **{c["status"]}**, with confirmed area reduction '
                   f'**{100*c["confirmed_gain_fraction"]:.6f}%**; target {c["target_met"]}, stretch {c["stretch_met"]}.')
        confirmation = (f'The published cohort uses original/{c["baseline_recipe"]}: '
            f'min B={display(c["baseline_minimum"], 5)} over {len(c["baseline_runs"])} comparable runs; '
            f'{c["winner_variant"]}/{c["winner_recipe"]}: max W={display(c["winner_maximum"], 5)} '
            f'over {len(c["winner_runs"])} comparable runs. All cohort run IDs remain in the companion model.')
    else:
        outcome = f'The saved published status is **{c["status"]}**. No confirmed winner or area gain is claimed.'
        confirmation = 'This snapshot does not authorize a confirmed min-B/max-W gain.'
    rows = model['trials']
    failures = Counter(r.get('classification') or 'unknown' for r in rows if not saved.truth(r.get('historical'))
                       and (saved.pending(r) or (saved.ppa(r) and not saved.qualified(r))))
    replacements = {
      'SNAPSHOT_LABEL': snapshot_label,
      'OUTCOME': outcome,
      'ATTEMPT_COUNTS': f'{model["attempt_count"]} retained attempts, {model["current_PPA_attempts"]} current PPA attempts, '
          f'{model["qualified_feasible_PPA_observations"]} qualified feasible PPA observations and {model["pending_attempts"]} pending attempts',
      'LOCAL_EVIDENCE': model['local_evidence_text'],
      'QUALIFICATION_COUNTS': qualification_text(model),
      'CONFIRMATION': confirmation,
      'COVERAGE': saved.markdown_table(['ID', 'MMM: area; F/I/X/P', 'MME: area; F/I/X/P', 'HHE: area; F/I/X/P'],
          [[LABELS[v]]+[compact_cell(model['coverage'][v][r]) for r in saved.RECIPES] for v in saved.CANDIDATES]),
      'MAPPING_EVIDENCE': mapping_notes(model),
      'PILOT_CELL_COMPOSITION': pilot_cell_composition(model),
      'PILOT_RECIPE': pilot_baseline(model)['recipe_id'] if pilot_baseline(model) else 'unassessed',
      'FIGURES': '\n\n'.join('!['+caption+']('+str(path)+')' for caption,path in figure_paths),
      'FAILURES': ', '.join(f'{k} ({v})' for k,v in sorted(failures.items()))+'. All rows remain in the companion ledger.' if failures
          else 'No current PPA nonqualified-terminal or pending record is present; infeasible observations remain in Table 1 and the companion ledger.',
      'COMPLETION_REASONS': 'Published completion reasons: '+('; '.join(map(str,c.get('reasons',[]))) or 'none recorded')+'.',
      'WARNINGS': 'Snapshot reporting warnings: '+('; '.join(map(str,model['warnings'])) or 'none recorded')+'.',
      'COSTS': cost_table(model),
      'COST_LIMITS': 'Unknown total native/CPU durations retain their known subtotals; all original cost rows, evidence paths and finality flags are preserved in the companion CSV.',
      'PHYSICAL': physical_text(model),
      'LIMITATION': 'The conclusion is limited to this closed sampled cohort.' if snapshot_readiness(data, model)['final_render_ready'] else
          'This saved draft remains incomplete; active, partial, blocked or unresolved scope cannot become scientific completion through rendering.',
      'PROVENANCE': f'Snapshot `{Path(model["snapshot"]).name}`; epoch `{model["epoch_id"]}`. '
          f'The exact frozen contract SHA-256 is `{saved.ref(data["contract_path"])["sha256"]}`.'
    }
    for key, value in replacements.items():
        template = template.replace('{{'+key+'}}', value)
    if re.search(r'\{\{[^}]+\}\}', template):
        raise ValueError('Unresolved course narrative placeholder')
    return template


def prepare(snapshot, contract, output, *, root=saved.ROOT, plots=False):
    output = scope_output(output)
    if output.exists():
        raise ValueError('Use a new course preparation directory')
    data = saved.read_snapshot(snapshot, contract, root=root)
    data['contract_path'] = Path(contract).resolve()
    model = saved.make_model(data)
    # Validate derived summaries before creating the output directory.
    source = HERE/'course_narrative_source.md'
    compose(data, model, source.read_text(encoding='utf-8-sig'))
    output.mkdir(parents=True)
    figure_files = saved.figures(model, output) if plots else []
    captions = {'area_setup': 'Observed qualified area and setup slack; feasible and infeasible points remain distinguished.',
                'area_elapsed': 'Observed area by owner elapsed time; unsuccessful attempts retain costs.',
                'recipe_coverage': 'Actual recipe coverage; Table 1 supplies complete F/I/X/P counts.'}
    # The heatmap duplicates Table 1. Keep only up to two compact observation plots in the course PDF.
    paths = [(captions.get(p.stem, 'Observed '+p.stem.replace('_',' ')+'; descriptive only.'), p.relative_to(output).as_posix())
             for p in figure_files if p.suffix == '.png' and p.stem != 'recipe_coverage'][:2]
    text = compose(data, model, source.read_text(encoding='utf-8-sig'), paths)
    (output/'course.md').write_text(text, encoding='utf-8')
    dump(output/'report_model.json', model)
    for name in saved.CSV_FILES+('evidence_index.json',):
        shutil.copyfile(Path(snapshot)/name, output/name)
    shutil.copyfile(contract, output/'frozen_contract.json')
    assets = [output/name for name in saved.CSV_FILES+('evidence_index.json','frozen_contract.json','report_model.json')]+figure_files
    receipt = {'schema':'r9_2_course_preparation_v1', 'built_at_utc':datetime.now(timezone.utc).isoformat(),
       'snapshot':str(Path(snapshot).resolve()), 'contract':str(Path(contract).resolve()),
       'root':str(Path(root).resolve()), 'layout':LAYOUT, 'readiness':snapshot_readiness(data,model),
       'inputs':data['inputs']+[
           dict(saved.ref(source),course_source_role='narrative'),
           dict(saved.ref(Path(__file__)),course_source_role='renderer'),
           dict(saved.ref(HERE/'build_report.py'),course_source_role='snapshot_reader')],
       'assets':[dict(saved.ref(p),path=p.relative_to(output).as_posix()) for p in assets],
       'initial_editable_source':saved.ref(output/'course.md'), 'native_launches':0,
       'pdf_generated':False, 'report_is_completion_authority':False,
       'authoring_note':'PDF marker, final rendering, visual review and publication remain separate root operations.'}
    dump(output/'course_build.json', receipt)
    return receipt


def validate_prepared(directory, *, allow_draft=False, root=None):
    directory = scope_output(directory)
    receipt = saved.load(directory/'course_build.json')
    if receipt.get('schema') != 'r9_2_course_preparation_v1':
        raise ValueError('Expected an isolated R9.2 course preparation')
    root = Path(root or saved.ROOT).resolve()
    def locate(value):
        return saved.resolve(root, value, aliases=(receipt['root'],))
    documentation_sources={'narrative':HERE/'course_narrative_source.md',
                           'renderer':Path(__file__), 'snapshot_reader':HERE/'build_report.py'}
    for reference in receipt['inputs']:
        role=reference.get('course_source_role')
        if role:
            if role not in documentation_sources or saved.portable(reference['path']).name != documentation_sources[role].name:
                raise ValueError('Unexpected course documentation source role/path')
            actual=saved.ref(documentation_sources[role])
        else:
            actual = saved.ref(locate(reference['path']))
        if any(actual[k] != reference[k] for k in ('sha256','bytes')):
            raise ValueError('Course source input changed: '+reference['path'])
    for reference in receipt['assets']:
        path = (directory/reference['path']).resolve()
        if not path.is_relative_to(directory) or any(saved.ref(path)[k] != reference[k] for k in ('sha256','bytes')):
            raise ValueError('Prepared companion asset changed: '+reference['path'])
    data = saved.read_snapshot(locate(receipt['snapshot']), locate(receipt['contract']), root=root)
    model = saved.make_model(data)
    if saved.load(directory/'report_model.json') != model:
        # Path-only fields may differ after explicit relocation; do not rewrite any bound source ref.
        previous = saved.load(directory/'report_model.json')
        previous['snapshot'] = model['snapshot']
        if previous != model:
            raise ValueError('Prepared model differs from the replayed explicit snapshot')
    readiness = snapshot_readiness(data, model)
    if not allow_draft and not readiness['final_render_ready']:
        raise ValueError('Final render requires a closed published main decision and terminal/absent physical scope; use --draft only for an explicitly labeled draft')
    return receipt, model, readiness


def inline(value):
    value = str(value).replace('\u2013','-').replace('\u2014','-').replace('\u2011','-').replace('\u2212','-')
    value = value.replace('\u2265','>=').replace('\u2264','<=')
    value = html.escape(value, quote=False)
    value = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', value)
    return re.sub(r'`([^`]+)`', r'<i>\1</i>', value)


def blocks(text):
    """Small explicit Markdown subset; reject malformed images/tables."""
    result=[]; pending=[]; lines=text.splitlines(); i=0
    def flush():
        if pending:
            result.append(('paragraph',' '.join(pending)));pending.clear()
    while i<len(lines):
        line=lines[i].strip()
        if not line:flush()
        elif line.startswith('# '):flush();result.append(('title',line[2:]))
        elif line.startswith('## '):flush();result.append(('heading',line[3:]))
        elif line.startswith('!['):
            flush();match=re.fullmatch(r'!\[([^\]]+)\]\(([^)]+)\)',line)
            if not match:raise ValueError('Malformed course figure')
            result.append(('image',match.groups()))
        elif line.startswith('|'):
            flush();rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[: -]+',x) for x in cells):rows.append(cells)
                i+=1
            if not rows or any(len(row)!=len(rows[0]) for row in rows):raise ValueError('Ragged course table')
            result.append(('table',rows));continue
        else:pending.append(line)
        i+=1
    flush();return result


def render(source, output, model, font_dir):
    """Same four-argument API as the old renderer, isolated R9.2 layout only.

    The guarded CLI calls validate_prepared first. This function deliberately
    performs no artifact marker/publication; the root must do those separately.
    """
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import BaseDocTemplate, Frame, Image, KeepTogether, PageTemplate, Paragraph, Spacer, Table, TableStyle
    from pypdf import PdfReader
    source=Path(source).resolve();output=scope_output(output);font_dir=Path(font_dir)
    if output.exists():raise ValueError('Refusing to overwrite a rendered report')
    normal,bold,italic='Times-Roman','Times-Bold','Times-Italic'
    font_files=('times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf')
    if all((font_dir/f).is_file() for f in font_files):
        for name,file in zip(('R92Paper','R92Paper-Bold','R92Paper-Italic','R92Paper-BoldItalic'),font_files):
            pdfmetrics.registerFont(TTFont(name,str(font_dir/file)))
        pdfmetrics.registerFontFamily('R92Paper',normal='R92Paper',bold='R92Paper-Bold',italic='R92Paper-Italic',boldItalic='R92Paper-BoldItalic')
        normal,bold,italic='R92Paper','R92Paper-Bold','R92Paper-Italic'
    w,h=LAYOUT['page_size'];margin=LAYOUT['margin'];gutter=LAYOUT['gutter']
    width=w-2*margin;column=(width-gutter)/2
    ink=colors.HexColor('#122536');accent=colors.HexColor('#32566F');rule=colors.HexColor('#AEBCC5')
    styles={
      'body':ParagraphStyle('Body',fontName=normal,fontSize=10,leading=12,alignment=TA_JUSTIFY,textColor=ink,spaceAfter=4,allowWidows=0,allowOrphans=0),
      'heading':ParagraphStyle('Heading',fontName=bold,fontSize=10.5,leading=12.6,textColor=accent,spaceBefore=6,spaceAfter=4,keepWithNext=True),
      'title':ParagraphStyle('Title',fontName=bold,fontSize=17,leading=19,alignment=TA_CENTER,textColor=ink),
      'byline':ParagraphStyle('Byline',fontName=normal,fontSize=10,leading=12,alignment=TA_CENTER,textColor=ink),
      'table':ParagraphStyle('Table',fontName=normal,fontSize=10,leading=11.5,textColor=ink),
      'table_head':ParagraphStyle('TableHead',fontName=bold,fontSize=10,leading=11.5,textColor=ink),
      'caption':ParagraphStyle('Caption',fontName=italic,fontSize=10,leading=12,textColor=ink,spaceAfter=5)}
    parsed=blocks(source.read_text(encoding='utf-8-sig'))
    title=next(v for k,v in parsed if k=='title');parsed.remove(('title',title))
    byline=next(v for k,v in parsed if k=='paragraph');parsed.remove(('paragraph',byline))
    titlep=Paragraph(inline(title),styles['title']);_,ph=titlep.wrap(width,85)
    bylinep=Paragraph(inline(byline),styles['byline']);_,bh=bylinep.wrap(width,45)
    first_top=h-62-ph-bh
    def draw(canvas,doc):
        canvas.saveState();canvas.setTitle(title);canvas.setAuthor('Shangqi Han')
        canvas.setSubject('R9.2 saved-snapshot course report; synthesis and physical qualification separated')
        canvas.setFont(normal,8);canvas.setFillColor(accent)
        canvas.drawString(margin,h-25,('DRAFT | ' if model.get('_course_draft') else '')+
                          'EECS E6693 | SHA224/SHA256 RTL AND SYNTHESIS STUDY')
        canvas.drawRightString(w-margin,h-25,model['epoch_id'])
        canvas.setStrokeColor(rule);canvas.setLineWidth(.4);canvas.line(margin,34,w-margin,34)
        canvas.setFillColor(ink);canvas.drawString(margin,23,'Private course project | Saved-snapshot evidence')
        canvas.drawRightString(w-margin,23,str(doc.page))
        if doc.page==1:
            titlep.drawOn(canvas,margin,h-43-ph);bylinep.drawOn(canvas,margin,h-49-ph-bh)
        canvas.restoreState()
    def frames(top):
        return [Frame(x,48,column,top-48,id=str(i),leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
                for i,x in enumerate((margin,margin+column+gutter))]
    document=BaseDocTemplate(str(output),pagesize=(w,h),pageCompression=1)
    document.addPageTemplates([PageTemplate(id='First',frames=frames(first_top),onPage=draw,autoNextPageTemplate='Later'),
                               PageTemplate(id='Later',frames=frames(746),onPage=draw)])
    story=[]
    for kind,value in parsed:
        if kind=='heading':story.append(Paragraph(inline(value),styles['heading']))
        elif kind=='paragraph':story.append(Paragraph(inline(value),styles['body']))
        elif kind=='image':
            caption,path=value;path=(source.parent/path).resolve()
            if not path.is_relative_to(source.parent):raise ValueError('Figure escaped the prepared course directory')
            from PIL import Image as PillowImage
            with PillowImage.open(path) as picture:pw,px=picture.size
            image=Image(str(path),width=column,height=column*px/pw)
            story.append(KeepTogether([image,Paragraph(inline(caption),styles['caption'])]))
        elif kind=='table':
            n=len(value[0]);fractions={3:[.36,.27,.37],4:[.13,.29,.29,.29],
                                     5:[.10,.28,.20,.21,.21]}.get(n,[1/n]*n)
            rows=[[Paragraph(inline(c),styles['table_head' if i==0 else 'table']) for c in row] for i,row in enumerate(value)]
            table=Table(rows,colWidths=[column*f for f in fractions],repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8EEF2')),
                ('LINEABOVE',(0,0),(-1,0),.5,accent),('LINEBELOW',(0,0),(-1,0),.3,rule),
                ('LINEBELOW',(0,-1),(-1,-1),.5,accent),('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),2),('RIGHTPADDING',(0,0),(-1,-1),2),
                ('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
            story.extend([table,Spacer(1,5)])
    document.build(story)
    reader=PdfReader(output);pages=len(reader.pages)
    if pages>LAYOUT['max_pages']:raise ValueError(f'Course report has {pages} pages; edit narrative/figure selection before publishing (maximum 6)')
    extracted=' '.join(('\n'.join(p.extract_text() or '' for p in reader.pages)).split())
    for phrase in ('qualified_revised','33 public output bits','instructor approval','not a confidence interval','F/I/X/P','min B - max W'):
        if phrase not in extracted:raise ValueError('Missing required extracted text: '+phrase)
    return pages


def render_prepared(directory, output, font_dir, *, allow_draft=False):
    directory=scope_output(directory);output=scope_output(output)
    receipt_path=output.with_suffix(output.suffix+'.render.json')
    if receipt_path.exists():raise ValueError('Render receipt already exists')
    receipt,model,readiness=validate_prepared(directory,allow_draft=allow_draft)
    source=directory/'course.md'
    if not readiness['final_render_ready'] and 'saved draft remains incomplete' not in source.read_text(encoding='utf-8-sig'):
        raise ValueError('A draft render must retain its explicit incomplete-scope statement')
    model=dict(model,_course_draft=not readiness['final_render_ready'])
    pages=render(source,output,model,font_dir)
    result={'schema':'r9_2_course_render_v1','rendered_at_utc':datetime.now(timezone.utc).isoformat(),
       'preparation':saved.ref(directory/'course_build.json'),'source':saved.ref(source),'pdf':saved.ref(output),
       'pages':pages,'readiness':readiness,'draft':not readiness['final_render_ready'],
       'visual_reviewed':False,'published':False,'native_launches':0,'report_is_completion_authority':False}
    dump(receipt_path,result);return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('prepare');p.add_argument('--snapshot',type=Path,required=True)
    p.add_argument('--contract',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--plots',action='store_true')
    p=commands.add_parser('render');p.add_argument('--prepared',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--font-dir',type=Path,default=Path('C:/Windows/Fonts'))
    p.add_argument('--draft',action='store_true')
    args=parser.parse_args()
    result=prepare(args.snapshot,args.contract,args.output_dir,plots=args.plots) if args.command=='prepare' else \
        render_prepared(args.prepared,args.output,args.font_dir,allow_draft=args.draft)
    print(json.dumps({'command':args.command,'native_launches':0,'pdf_generated':args.command=='render',
                      'readiness':result['readiness']},sort_keys=True))


if __name__=='__main__':main()
