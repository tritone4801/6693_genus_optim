#!/usr/bin/env python3
"""Derive an editable course deck from one explicitly bound R9.2 snapshot.

Saved reporting only. No EDA, latest-result selection, or completion decision.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORT = ROOT / 'docs/r9_2_report_package/build_report.py'
spec = importlib.util.spec_from_file_location('r9_2_report', REPORT)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def short_run(value):
    return re.sub(r'^r9_[0-9a-f]+_', '', value)


def mapped_comparison(model, catalog):
    """Select observations by measured evidence, never by mapping-row position.

    Scientific qualification comes from the existing strict report model. Cell
    names remain descriptive diagnostics, without topology/state inference.
    """
    current = [r for r in model['trials'] if report.current(r, model['epoch_id'])
               and report.ppa(r) and r.get('variant_id') in report.CANDIDATES]
    def qualified(row):
        area = report.number(row.get('area_library_area'))
        return report.feasible(row) and row.get('proof_status') == 'pass' and area is not None and area > 0
    def chronological(row):
        start = report.number(row.get('started_at'))
        return (start if start is not None else float('inf'), row['run_id'])
    def strongest(row):
        return (float(row['area_library_area']), *chronological(row))
    originals = [r for r in current if r['variant_id'] == 'original' and qualified(r)]
    baseline = min(originals, key=strongest) if originals else None
    screen = sorted((r for r in current if r['variant_id'] != 'original'
                     and r.get('phase') in {'candidate', 'screen_and_refine'}), key=chronological)
    selected = [('baseline', baseline)] if baseline else []
    confirmation = model['confirmation']
    if confirmation['winner_confirmed']:
        cohort = [r for r in current if r['run_id'] in confirmation['winner_runs']
                  and r['variant_id'] == confirmation['winner_variant']
                  and r['recipe_id'] == confirmation['winner_recipe'] and qualified(r)]
        if not cohort:
            raise ValueError('Confirmed winner has no qualified comparable mapping observation')
        selected.append(('confirmed_worst', max(cohort, key=strongest)))
    else:
        feasible = [r for r in screen if qualified(r)]
        if feasible:
            selected.append(('screening_minimum_unconfirmed', min(feasible, key=strongest)))
    if baseline:
        # Failed/pending pilots consume their chronological slot. Filtering
        # first could incorrectly move a later extension into the pilot set.
        pilots = screen[:len(catalog['screen_order'])]
        adverse = [r for r in pilots if qualified(r) and r['recipe_id'] == baseline['recipe_id']
                   and float(r['area_library_area']) > float(baseline['area_library_area'])
                   and r['run_id'] not in {item['run_id'] for _, item in selected}]
        if adverse:
            selected.append(('adverse_same_recipe_pilot', max(adverse, key=strongest)))

    samples = []
    for role, trial in selected:
        matches = [r for r in model['mapping_classes'] if r.get('run_id') == trial['run_id']
                   and report.current(r, model['epoch_id'])]
        if len(matches) > 1:
            raise ValueError('Ambiguous mapping rows for selected observation: '+trial['run_id'])
        mapping = matches[0] if matches else None
        facts = {'area_library_area': None, 'leaves': None, 'DFF_named': None, 'FAx_named': None}
        if mapping:
            if any(mapping.get(k) != trial.get(k) for k in ('variant_id', 'recipe_id', 'classification')):
                raise ValueError('Selected mapping identity differs from trial: '+trial['run_id'])
            if mapping.get('cell_histogram_json') and mapping.get('cell_area_json'):
                def decoded(value):
                    return json.loads(value) if isinstance(value, str) else value
                histogram = decoded(mapping['cell_histogram_json'])
                areas = decoded(mapping['cell_area_json'])
                if (not isinstance(histogram, dict) or not isinstance(areas, dict)
                    or not histogram or set(histogram) != set(areas)
                    or any(type(n) is not int or n < 0 for n in histogram.values())
                    or any(report.number(n) is None or float(n) < 0 for n in areas.values())):
                    raise ValueError('Invalid selected mapping histogram/area JSON')
                area = math.fsum(float(n) for n in areas.values())
                leaves = sum(histogram.values())
                if (report.number(mapping.get('leaf_count')) != leaves
                    or not math.isclose(area, float(trial['area_library_area']), rel_tol=1e-10, abs_tol=1e-8)):
                    raise ValueError('Selected mapping totals differ from qualified trial')
                facts.update(area_library_area=area, leaves=leaves,
                             DFF_named=sum(n for cell, n in histogram.items() if cell.startswith('DFF')),
                             FAx_named=sum(n for cell, n in histogram.items() if cell.startswith('FAx')))
        samples.append(dict(role=role, trial=trial, mapping=mapping, **facts))
    reference = next((r['area_library_area'] for r in samples if r['role'] == 'baseline'), None)
    for sample in samples:
        sample['delta_baseline_area'] = (sample['area_library_area']-reference
            if sample['area_library_area'] is not None and reference is not None else None)
    joint = bool(baseline and any(r['trial']['recipe_id'] != baseline['recipe_id'] for r in samples))
    return dict(samples=samples, joint_RTL_recipe_observation=joint,
                selection='Minimum qualified original; strict confirmed worst comparable winner, otherwise minimum qualified nonoriginal E; optional maximum adverse same-recipe first-pilot observation.',
                named_count_scope='DFF/FAx name prefixes only; these counts do not prove CSA topology, state deletion or equivalence.',
                all_mapping_rows=model['mapping_classes'])


def require_final_snapshot(data, model):
    owners = [r for r in model['costs'] if r.get('category') == 'owner'
              and not report.truth(r.get('historical'))]
    current = [r for r in model['trials'] if not report.truth(r.get('historical'))]
    index = data['index']
    if (not model['confirmation']['published'] or model['pending_attempts']
        or len(owners) != 1 or not report.truth(owners[0].get('cost_final'))
        or owners[0].get('status') not in {'closed', 'complete', 'partial', 'budget_exhausted'}
        or index.get('owner_ledger_valid') is not True
        or report.number(index.get('owner_ended_at')) is None
        or any(not report.truth(r.get('terminal')) or not report.truth(r.get('cost_final')) for r in current)):
        raise ValueError('A final deck requires a published, closed and settled main snapshot')
    physical = data.get('physical')
    if physical:
        disposition = physical.get('final_disposition') or {}
        if (physical.get('source_bindings_valid') is not True
            or (physical.get('projection') or {}).get('cost_final') is not True
            or disposition.get('terminal') is not True
            or disposition.get('unresolved_operations') != []):
            raise ValueError('A started/bound physical projection must be terminal and settled before a final deck')


def derive(snapshot, contract, *, final=False):
    data = report.read_snapshot(snapshot, contract, root=ROOT)
    model = report.make_model(data)
    c = model['confirmation']
    if final:
        require_final_snapshot(data, model)
    rows = model['trials']
    labels = dict(zip(report.CANDIDATES, report.LABELS))
    sources = [str(Path(snapshot) / 'evidence_index.json'), str(contract)]
    slides = []

    def add(kind, title, **kwargs):
        slides.append(dict(kind=kind, title=title, sources=sources,
                           notes=kwargs.pop('notes', ''), **kwargs))

    date = datetime.fromtimestamp(model['snapshot_at'], timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    result = (f"Confirmed library-area reduction: {100*c['confirmed_gain_fraction']:.6f}%"
              if c['winner_confirmed'] else 'Confirmation: ' + model['status'].replace('_', ' '))
    add('cover', 'RTL and synthesis optimization\nfor SHA224/SHA256',
        subtitle='R9.2 arithmetic compression and wrapper representations',
        detail='Shangqi Han\nEECS 6693  |  ' + date,
        closing=result)
    add('text', 'Research question', lead='Can equivalent RTL representations reduce mapped area under the same 1 ns constraint?',
        items=['Target: 1% library_area reduction, with 3% as a stretch goal.',
               'Keep the full wrapper, SHA224/SHA256 modes, all 33 public output bits, reset and busy-preload behavior.',
               'Preserve every W register and externally visible latency and throughput.'],
        closing='ASAP7 LVT TT and the course Cadence flow remain fixed.')
    add('table', 'Arithmetic candidates',
        table=[['Candidate', 'Representation'],
               ['Original', 'Unmodified four-file production source'],
               ['R9.1 incumbent', 'Retained exact RTL; fresh epoch measurement required'],
               ['T1 CSA', 'Compress five operands while retaining the shared sum/carry pair'],
               ['Fused round', 'Carry the shared compressed T1 into the a/e output cones']],
        widths=[340, 812], closing='All new arithmetic is combinational. No pipeline stage or state is removed.',
        notes='These mechanisms are hypotheses for mapped-area improvement. Genus may normalize equivalent arithmetic into the same implementation.')
    add('table', 'Wrapper candidates',
        table=[['Candidate', 'Representation'],
               ['Flat wrapper', 'Flat address cases and fixed digest slices'],
               ['Banked wrapper', 'Shared bank decoding and grouped readback'],
               ['Onehot wrapper', 'Explicit readback select and shared block-write decoding'],
               ['Fused + wrapper', 'Two preregistered fused-round interactions']],
        widths=[340, 812], closing='Busy writes, digest snapshots and mode changes retain the original semantics.')
    counts = {}
    for key in ('cycles', 'KAT', 'directed wrapper checks', 'arithmetic samples'):
        match = re.search(re.escape(key)+r' \[([^\]]+)\]', model['local_evidence_text'])
        counts[key] = match.group(1) if match else 'unknown'
    add('text', 'Verification', lead=f"Local regression: {counts['cycles']} cycles, {counts['KAT']} KAT, {counts['directed wrapper checks']} wrapper checks. CSA: {counts['arithmetic samples']} arithmetic samples.",
        items=['Native qualification requires a positive EQ control and deliberate public-output-error NON-EQ detection.',
               'Each nonoriginal candidate needs original-to-candidate RTL precheck.',
               'Each mapped result needs a fresh original-to-final-netlist proof covering all 33 public bits.'],
        closing='Rotate16 and queue remain local diagnostics outside the production search.',
        notes='Finite local simulation, native equivalence and mapped PPA are separate evidence. The deliberate negative fixture is expected to fail equivalence and is accepted only as diagnostic detection.')
    base = [r for r in rows if report.current(r, model['epoch_id']) and r['phase'] == 'baseline']
    add('table', 'Fresh original baseline',
        table=[['Run', 'Recipe', 'Area', 'WNS (ps)', 'Status']]+[
            [short_run(r['run_id']), r['recipe_id'], report.fmt(r['area_library_area'], 5),
             report.fmt(report.number(r['setup_wns_s'])*1e12 if report.number(r['setup_wns_s']) is not None else None, 3), r['classification'].replace('_', ' ')] for r in base],
        widths=[140, 135, 235, 190, 452],
        closing='Measure MMM/MME/HHE once, then repeat the strongest qualified recipe twice.')
    matrix = [['Candidate', 'MMM', 'MME', 'HHE']]
    for v in report.CANDIDATES:
        cells = []
        for recipe in report.RECIPES:
            value = model['coverage'][v][recipe]
            counts = value['counts']
            status = 'unmeasured' if not sum(counts.values()) else '/'.join(str(counts[x]) for x in 'FIXP')
            cells.append((report.fmt(value['minimum'], 3) + '\n' if value['minimum'] is not None else '') + status)
        matrix.append([labels[v], *cells])
    for page, start in enumerate((1, 6), 1):
        part = [matrix[0], *matrix[start:start+5]]
        add('table', f'Measured action coverage ({page}/2)', table=part,
            widths=[390, 254, 254, 254], size=22, height=68*len(part),
            closing='Area; F/I/X/P = feasible / infeasible / failed or unknown / pending. 27 nominal actions across both pages.',
            notes='Nine variants times three recipes give 27 nominal actions, not 27 distinct circuits. Both pages preserve the full nine-row domain. Repeated confirmations remain repeated observations. Unmeasured coverage never means no gain.\n'+json.dumps(matrix))
    add('text', 'Bounded search',
        items=['Ordered pilots: incumbent, T1 CSA, flat wrapper, fused round, banked wrapper, onehot wrapper, then both fused interactions.',
               'After eight pilots, extend only candidates with valid feasible positive area signals.',
               'Rank observed gain per complete trial wall time. Replay the chronological decision prefix.',
               'Failures consume attempts. No retry resets the clock or replaces a failed observation.'],
        closing='Independent main owner: 8 hours, with B/E/C limits of 5/18/4 attempts.')
    ordered = sorted(rows, key=lambda r: (report.number(r.get('started_at')) or float('inf'), r['run_id']))
    for begin in range(0, len(ordered), 7):
        part = ordered[begin:begin+7]
        values = [['Run', 'Candidate / recipe', 'Result', 'Area', 'Wall (s)']]
        for r in part:
            cls = r['classification'].replace('_', ' ')
            if r['classification'] == 'diagnostic_expected_result':
                cls = ('negative NON-EQ' if r['variant_id'] == 'qualification_negative' and r.get('proof_status') == 'fail'
                       else 'positive EQ control' if r['variant_id'] == 'original' and r.get('proof_status') == 'pass'
                       else 'expected diagnostic')
            values.append([short_run(r['run_id']), labels.get(r['variant_id'], r['variant_id'])+' / '+r['recipe_id'],
                           cls, report.fmt(r['area_library_area'], 3), report.fmt(r['complete_wall_s'], 1)])
        add('table', f'All attempts {begin+1}-{begin+len(part)}', table=values,
            widths=[180, 340, 282, 175, 175], size=22,
            closing='Unknown area or final cost remains unknown. Every attempted result stays in the record.',
            notes='Qualification controls are diagnostic fixtures. Accepted negative NON-EQ detection is not a candidate equivalence pass or PPA observation.\n'+'\n'.join(json.dumps(r, sort_keys=True) for r in part))
    points = sorted((r for r in rows if report.current(r, model['epoch_id']) and report.ppa(r)
                     and report.feasible(r) and report.number(r.get('owner_elapsed_end_s')) is not None),
                    key=lambda r: float(r['owner_elapsed_end_s']))
    if points:
        xs = []; ys = []; best = None
        for r in points:
            # Presentation literals use millisecond x / source-area precision.
            # Full raw values stay in notes and the exact saved CSV sources.
            x = round(float(r['owner_elapsed_end_s']), 3); y = round(float(r['area_library_area']), 5)
            if best is not None: xs.append(x); ys.append(best)
            best = y if best is None else min(best, y)
            xs.append(x); ys.append(best)
        add('chart', 'Area and actual elapsed time', x_values=xs, y_values=ys,
            closing='Observed sampled coverage only. The curve includes elapsed time spent on failed attempts.',
            notes='Native editable XY scatter with straight step segments. X is actual owner elapsed seconds at each accepted feasible observation, rounded to 0.001 s for portable Excel literals. Area retains five decimals. Full raw values follow. No extrapolation or theoretical optimum.\n'+json.dumps(points))
    add('text', 'Confirmation', lead=result,
        items=['Freeze the selected winner, then run three fresh winner trials and one fresh selected baseline.',
               'Gain = (minimum comparable baseline area - maximum comparable winner area) / minimum comparable baseline area.',
               'Any comparable nonpassing repeat blocks confirmation under the frozen strict policy.'],
        closing=('Baseline minimum '+report.fmt(c['baseline_minimum'], 5)+', winner maximum '+report.fmt(c['winner_maximum'], 5)
                 if c['winner_confirmed'] else 'A screening minimum cannot establish a confirmed gain.'),
        notes=json.dumps(c, sort_keys=True))
    diagnostics = mapped_comparison(model, data['catalog'])
    if diagnostics['samples']:
        sample_labels = {'baseline':'Baseline', 'confirmed_worst':'Worst confirmed',
                         'screening_minimum_unconfirmed':'Screening only',
                         'adverse_same_recipe_pilot':'Adverse pilot'}
        values = [['Selected sample / recipe', 'Area', '\u0394 baseline', 'Leaves', 'DFF-named', 'FAx-named']]
        for sample in diagnostics['samples']:
            trial = sample['trial']
            delta = sample['delta_baseline_area']
            values.append([sample_labels[sample['role']]+' '+short_run(trial['run_id'])+' / '+trial['recipe_id']+'\n'+labels[trial['variant_id']],
                           report.fmt(sample['area_library_area'], 5),
                           f'{delta:+.5f}' if delta is not None else 'unknown',
                           *[str(sample[k]) if sample[k] is not None else 'unknown' for k in ('leaves', 'DFF_named', 'FAx_named')]])
        add('table', 'Mapped circuit diagnostics',
            table=values, widths=[392, 170, 170, 110, 170, 140], size=22, height=78*len(values),
            closing=('Joint RTL/recipe observation. ' if diagnostics['joint_RTL_recipe_observation'] else 'Same-recipe comparison. ')
                    +'Named counts do not prove CSA topology or state removal.',
            notes='Screening only is unconfirmed. Area and counts derive from each selected full histogram/area JSON. Delta = sample area minus strongest baseline area. Different recipes preclude attribution to RTL alone. Missing exact mapping stays unknown; another run never substitutes for it. Full selection and all mapping rows follow.\n'+json.dumps(diagnostics, sort_keys=True))
    costs = []
    for row in model['costs']:
        if report.truth(row.get('historical')): continue
        costs.append([row['category'].capitalize(), report.fmt(row['complete_wall_s'], 1),
                      report.fmt(row['known_native_wall_subtotal_s'], 1), row['status'].replace('_', ' ')])
    add('table', 'Actual costs', table=[['Scope', 'Final wall (s)', 'Known native (s)', 'Status']]+costs,
        widths=[250, 245, 245, 412], size=22,
        closing='Owner wall counts once. Phase/native rows are nested. Physical work uses a separate owner.',
        notes=json.dumps(model['costs'], sort_keys=True))
    physical = model['physical_evidence']
    if physical and physical.get('source_bindings_valid') is True:
        projection = physical.get('projection') or {}
        attempts = projection.get('attempts') or []
        disposition = physical.get('final_disposition') or {}
        measured = any(r.get('measurement') for r in attempts)
        if measured:
            values = [['Role', 'Cell area', 'Setup (ps)', 'Hold (ps)', 'Qualified']]
            for r in attempts:
                measurement = r.get('measurement') or {}
                route = (measurement.get('stages') or {}).get('route') or {}
                values.append([r.get('role', 'unknown').replace('_', ' '),
                    report.fmt(measurement.get('area_library_area'), 5),
                    report.fmt((route.get('setup') or {}).get('worst_reported_slack_ps'), 3),
                    report.fmt((route.get('hold') or {}).get('worst_reported_slack_ps'), 3),
                    'yes' if r.get('qualified') is True else 'no' if r.get('qualified') is False else 'unknown'])
            comparison = disposition.get('comparison') or {}
            gain = report.number(comparison.get('observed_gain_fraction'))
            closing = (f'Observed routed area reduction: {100*gain:+.6f}% (one winner observation).'
                       if model['physical_comparison_qualified'] and gain is not None
                       else 'No qualified postroute comparison is asserted. Geometry remains fixed.')
            add('table', 'Physical implementation outcome', table=values,
                widths=[320, 250, 190, 190, 202], size=22,
                closing=closing,
                notes='Actual bound physical measurements where present; unknown entries are never replaced by synthesis values. Cell area includes CTS and repair cells. Fixed core/die area is not die shrink.\n'+json.dumps(physical, sort_keys=True))
        else:
            failures = physical.get('native_failures') or []
            failure = failures[0] if failures else {}
            diagnostics = next((r.get('diagnostics') for r in attempts if r.get('diagnostics')), None)
            detail = (' / '.join(str(failure.get(k)) for k in ('stage', 'diagnostic_code', 'command') if failure.get(k))
                      if failure else str(diagnostics or 'No qualified routed measurement is present.')[:140])
            values = [['Observed item', 'Bound outcome'],
                ['Status', model['physical_status'].replace('_', ' ')],
                ['Actual attempts', str(len(attempts))], ['Failure / limitation', detail],
                ['Final implementation proof', 'not started' if failure.get('final_proof_started') is False else 'not qualified / unknown'],
                ['Physical owner wall (s)', report.fmt(disposition.get('complete_owner_wall_s'), 3)]]
            add('table', 'Physical implementation outcome', table=values,
                widths=[370, 782], size=23, height=390,
                closing='No qualified routed area, timing or retention result. The synthesis outcome remains separate.',
                notes=json.dumps(physical, sort_keys=True))
    else:
        add('text', 'Physical implementation', lead='Current bound status: '+model['physical_status'].replace('_', ' '),
            items=['No qualified physical outcome is bound by this saved snapshot.',
                   'The matched flow and SDC interface still require a counted baseline qualification.',
                   'Only a qualified baseline permits a winner comparison; synthesis area cannot replace postroute area.'],
            closing='No qualified physical improvement is asserted by this snapshot.',
            notes=json.dumps(physical, sort_keys=True))
    add('text', 'Interpretation and limits',
        items=['Results cover one design, fixed tools, one declared technology context and the measured action subset.',
               'The technology remains qualified_revised with independent RC calibration unresolved.',
               'Unmeasured actions stay unmeasured. No global optimum or statistical confidence interval is claimed.',
               'No instructor approval or course submission is implied.'],
        closing='Source, raw logs, failed attempts and the frozen rules accompany the private delivery.')
    add('text', 'R9.2 result', lead=result,
        items=[f"{model['current_PPA_attempts']} PPA attempts, {model['qualified_feasible_PPA_observations']} qualified feasible observations.",
               f"{model['pending_attempts']} pending attempts in this saved snapshot.",
               'Physical status: '+model['physical_status'].replace('_', ' ')],
        closing=('The 1% target is met.' if c['target_met'] else 'The 1% target has not been established.'),
        notes='Status and totals derive from the exact saved snapshot. '+json.dumps(c))
    return dict(schema='r9_2_course_deck_content_v1', epoch_id=model['epoch_id'],
                status=model['status'], final_requested=final, snapshot=str(Path(snapshot).resolve()),
                contract=str(Path(contract).resolve()), snapshot_at=model['snapshot_at'],
                mapped_diagnostics=diagnostics,
                inputs=data['inputs']+[report.ref(REPORT), report.ref(Path(__file__)), report.ref(HERE/'build_deck.mjs')],
                slides=slides, native_launches=0, report_is_completion_authority=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, required=True)
    p.add_argument('--contract', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--final', action='store_true')
    a = p.parse_args()
    result = derive(a.snapshot, a.contract, final=a.final)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x', encoding='utf-8') as f: json.dump(result, f, indent=2)
    print(json.dumps({'output':str(a.output), 'slides':len(result['slides']), 'status':result['status'], 'native_launches':0}))


if __name__ == '__main__': main()
