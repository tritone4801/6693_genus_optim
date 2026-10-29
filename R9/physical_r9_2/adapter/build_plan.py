"""Offline, private physical input preparation. Never starts a tool or owner.

This binds data; it is deliberately not a native admission or result gate.
Use --template to obtain the unresolved request, then --request to validate and
materialize a new bundle. Main-campaign evidence is retained for later replay.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PORTS = ['clk', 'reset_n', 'cs', 'we'] + [f'address[{i}]' for i in range(8)] + [f'write_data[{i}]' for i in range(32)] + [f'read_data[{i}]' for i in range(32)] + ['error']
LIB_ROLES = ['liberty_AO', 'liberty_INVBUF', 'liberty_OA', 'liberty_SEQ', 'liberty_SIMPLE']
VIEW_ROLES = LIB_ROLES + ['technology_LEF', 'cell_LEF_L', 'cell_LEF_R', 'cell_LEF_SL', 'QRC']
BLOCKERS = [
    'Native execution requires the separate live physical owner and quiescent main handoff.',
    'Original-tech physical import, power grid, layer usage and QRC extraction require baseline qualification.',
    'No postroute result is qualified until raw reports and fresh original-to-final LEC pass.',
]


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def word(value):
    """A braced Tcl word; reject characters that could escape this data form."""
    value = str(value)
    if any(c in value for c in '{}\\\r\n\x00'):
        raise ValueError('Unsafe Tcl data word')
    return '{' + value + '}'


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('Expected finite number')
    return value


def artifact(ref, base):
    if set(ref) != {'path', 'sha256', 'bytes'}:
        raise ValueError('Artifact requires exact path/sha256/bytes binding')
    path = (base / ref['path']).resolve()
    raw = path.read_bytes()
    if type(ref['bytes']) is not int or ref['bytes'] != len(raw) or ref['sha256'] != digest(raw):
        raise ValueError('Artifact changed: ' + str(path))
    return raw


def validate_geometry(geometry, pins):
    if set(geometry) != {'die_box', 'io_box', 'core_box', 'site'}:
        raise ValueError('Explicit die/io/core boxes and site required')
    boxes = []
    for key in ('die_box', 'io_box', 'core_box'):
        box = geometry[key]
        if len(box) != 4:
            raise ValueError('Rectangle needs four coordinates')
        box = [number(v) for v in box]
        if box[0] >= box[2] or box[1] >= box[3]:
            raise ValueError('Nonpositive rectangle')
        if any(abs(v / .004 - round(v / .004)) > 1e-7 for v in box):
            raise ValueError('Geometry must use original technology 0.004 grid')
        boxes.append(box)
    for outer, inner in zip(boxes, boxes[1:]):
        if not (outer[0] <= inner[0] < inner[2] <= outer[2] and outer[1] <= inner[1] < inner[3] <= outer[3]):
            raise ValueError('Nested die/io/core geometry required')
    if not re.fullmatch(r'[A-Za-z0-9_]+', geometry['site']):
        raise ValueError('Explicit site required')
    if len(pins) != len(PORTS) or {p['name'] for p in pins} != set(PORTS):
        raise ValueError('Pin plan must cover all 77 SHA256 public port bits exactly once')
    seen = set()
    x0, y0, x1, y1 = boxes[0]
    for pin in pins:
        if set(pin) != {'name', 'x', 'y', 'layer'} or pin['layer'] not in {'M2', 'M3', 'M4', 'M5', 'M6', 'M7'}:
            raise ValueError('Pin requires fixed location and explicit M2-M7 layer')
        x, y = number(pin['x']), number(pin['y'])
        if not (x0 <= x <= x1 and y0 <= y <= y1 and (x in (x0, x1) or y in (y0, y1))):
            raise ValueError('Pin must be on fixed die boundary')
        if any(abs(v / .004 - round(v / .004)) > 1e-7 for v in (x, y)):
            raise ValueError('Pin not on manufacturing grid')
        key = (pin['layer'], x, y)
        if key in seen:
            raise ValueError('Overlapping pin locations')
        seen.add(key)


def validate_power_def(raw):
    """Narrow interface: only predeclared power routing, never a hidden floorplan."""
    text = raw.decode('utf-8')
    text = re.sub(r'(?m)#.*$', '', text)
    forbidden = r'\b(DIEAREA|ROW|TRACKS|GCELLGRID|PINS|COMPONENTS|NETS|REGIONS|GROUPS|BLOCKAGES)\b'
    if re.search(forbidden, text, re.I):
        raise ValueError('Power DEF may not alter geometry, pins, instances or signal nets')
    if not re.search(r'\bDESIGN\s+sha256\s*;', text) or not re.search(r'\bUNITS DISTANCE MICRONS 4000\s*;', text):
        raise ValueError('Power DEF needs sha256 and original 4000 DBU units')
    section = re.search(r'\bSPECIALNETS\s+2\s*;(.*?)END\s+SPECIALNETS', text, re.S)
    net_names = re.findall(r'(?:^|;)\s*-\s+(\S+)', section.group(1)) if section else []
    if not section or len(net_names) != 2 or set(net_names) != {'DVDD', 'DVSS'}:
        raise ValueError('Power DEF needs exactly DVDD and DVSS special nets')
    if re.search(r'\b(M8|M9|Pad|V9)\b', text):
        raise ValueError('Power DEF uses layers outside the proposed M1-M7 scope')


def template():
    missing = {'path': None, 'sha256': None, 'bytes': None}
    return {
        'schema': 'r9_physical_input_request_v1', 'role': 'baseline_pilot',
        'main': {'run_id': None, 'candidate': None, 'contract': missing.copy(), 'receipt': missing.copy(), 'selection_lock': missing.copy()},
        'mapped_netlist': missing.copy(), 'emitted_sdc': missing.copy(), 'power_grid_def': None,
        'expected_innovus_version': None,
        'baseline_physical_plan': None,
        'geometry': {'die_box': None, 'io_box': None, 'core_box': None, 'site': None},
        'pins': [{'name': name, 'layer': None, 'x': None, 'y': None} for name in PORTS],
        'notes': 'Bind fresh selected-original baseline first. Numeric geometry/pins and power grid must be frozen before the separate physical owner starts.'}


def prepare(request, base, output):
    if request.get('schema') != 'r9_physical_input_request_v1':
        raise ValueError('Wrong input request schema')
    if request['role'] not in ('baseline_pilot', 'confirmed_winner', 'baseline_repeat'):
        raise ValueError('Role is outside the three-attempt physical plan')
    main = request['main']
    if not re.fullmatch(r'r9_[A-Za-z0-9_.-]+', main['run_id'] or ''):
        raise ValueError('Actual main run identity required')
    candidate = main['candidate']
    if not isinstance(candidate, dict) or set(candidate) != {'variant_id', 'sources_sha256', 'recipe_id', 'recipe_sha256'}:
        raise ValueError('Full main candidate identity required')
    if request['role'].startswith('baseline') and candidate['variant_id'] != 'original':
        raise ValueError('Physical baseline must be selected original RTL')
    if candidate['recipe_id'] not in ('MMM', 'MME', 'HHE'):
        raise ValueError('Recipe outside original main domain')
    if any(not re.fullmatch(r'[0-9a-f]{64}', candidate[k]) for k in ('sources_sha256', 'recipe_sha256')):
        raise ValueError('Full source and recipe identity required')
    version = request['expected_innovus_version']
    if not isinstance(version, str) or not re.fullmatch(r'v?21\.16-s[0-9]+(?:_[0-9]+)?', version):
        raise ValueError('Exact selected Innovus runtime build must be resolved before binding')
    validate_geometry(request['geometry'], request['pins'])
    files = {name: artifact(request[name], base) for name in ('mapped_netlist', 'emitted_sdc')}
    if request.get('power_grid_def') is not None:
        files['power_grid_def'] = artifact(request['power_grid_def'], base)
        validate_power_def(files['power_grid_def'])
    if not re.search(rb'\bmodule\s+sha256\b', files['mapped_netlist']):
        raise ValueError('Mapped input has no sha256 top')
    # No SDC rewriting or textual "equivalence" claim. Actual emitted bytes are retained.
    if not files['emitted_sdc'].strip():
        raise ValueError('Empty emitted SDC')
    for key in ('contract', 'receipt', 'selection_lock'):
        files['main_' + key] = artifact(main[key], base)
        json.loads(files['main_' + key])
    selected = load(ROOT / 'config/native_inputs/selected_inputs.json')
    views = {r['technology_role']: r for r in selected['inputs']}
    if set(views) != set(VIEW_ROLES):
        raise ValueError('Frozen selected-view roles changed')
    for role in LIB_ROLES:
        if '_LVT_TT_' not in views[role]['path']:
            raise ValueError('Five explicit LVT/TT libraries required')
    if not views['technology_LEF']['path'].endswith('/asap7_tech_4x_201209.lef'):
        raise ValueError('Original technology LEF required')
    policy = load(ROOT / 'config/native_inputs/preparation.json')['frozen_policy']
    if policy['dont_use_cells']:
        raise ValueError('Nonempty dont-use policy needs qualified Innovus mapping before preparation')
    cells = [r['cell'] for r in policy['cells'] if r.get('is_usable') and not r.get('dont_use')]
    buffers = [c for c in cells if c.startswith('BUF')]
    inverters = [c for c in cells if c.startswith('CKINV')]
    if not buffers or not inverters:
        raise ValueError('Bound CTS cell set missing')
    plan = {
        'schema': 'r9_physical_prepared_plan_v1', 'execution_admitted': False,
        'blockers': BLOCKERS, 'role': request['role'], 'main': main,
        'top': 'sha256', 'expected_innovus_version': version,
        'model_scope': 'LVT_TT_4x_qualified_revised_uncalibrated_RC',
        'power_grid_mode': 'bound_def' if 'power_grid_def' in files else 'original_rules_ring_stripe_core_pin_v1',
        'technology': [views[k] for k in VIEW_ROLES],
        'geometry': request['geometry'], 'pins': request['pins'],
        'constraints': {'period_ps': 1000, 'setup_uncertainty_ps': 50, 'hold_uncertainty_ps': 20,
                        'io_max_ps': 200, 'io_min_ps': 0, 'output_load_F': 2.5727120000000004e-15, 'policy': 'unchanged exact emitted SDC plus actual readback gate'},
        'settings': {'threads': 8, 'cpu_affinity': list(range(8)), 'clock_layers_preferred': ['M2','M7'],
                     'signal_layers': [2,7], 'cts_buffers': buffers, 'cts_inverters': inverters,
                     'cts_skew_ps': 100, 'cts_transition_ps': 100, 'cts_max_fanout': 32, 'cts_max_cap_ff': 10,
                     'repair_max_density': .90, 'dont_use_cells': policy['dont_use_cells'],
                     'numeric_random_seed': None, 'seed_status': 'unsupported control not invented',
                     'drc_rule_exclusions': [], 'antenna_closure_claimed': False, 'metal_fill_closure_claimed': False},
        'limits': {'owner_seconds': 21600, 'attempts': 3, 'trial_seconds': 7200, 'owner_reserve_seconds': 600, 'automatic_retries': 0},
        'final_lec': {'golden': 'fixed original four RTL files from main contract', 'revised': 'output/sha256.postroute.v',
                      'required_outputs': 33, 'constant_outputs': ['error'], 'proof_reuse': False, 'runner_integrated': True},
        'bundle_inputs': {name: {'sha256': digest(raw), 'bytes': len(raw)} for name, raw in files.items()},
        'adapter_sources': {name: {'sha256': digest((HERE/name).read_bytes()), 'bytes': (HERE/name).stat().st_size}
                            for name in ('build_plan.py', 'run.tcl', 'mmmc.tcl', 'power_grid.tcl', 'sdc_export.tcl')},
        'scope': 'Offline preparation only; no native qualification or success is represented.'}
    if request['role'] != 'baseline_pilot':
        reference = request.get('baseline_physical_plan')
        if not isinstance(reference, dict):
            raise ValueError('Winner/repeat must bind the prepared baseline physical plan')
        baseline_raw = artifact(reference, base)
        baseline = json.loads(baseline_raw)
        if baseline.get('schema') != plan['schema'] or baseline.get('role') != 'baseline_pilot':
            raise ValueError('Wrong baseline physical reference')
        for key in ('technology', 'geometry', 'pins', 'constraints', 'settings', 'expected_innovus_version', 'adapter_sources', 'power_grid_mode'):
            if baseline[key] != plan[key]:
                raise ValueError('Comparison settings differ from baseline: ' + key)
        if baseline['bundle_inputs'].get('power_grid_def') != plan['bundle_inputs'].get('power_grid_def'):
            raise ValueError('Power grid differs from baseline')
        if request['role'] == 'baseline_repeat' and baseline['main']['candidate'] != candidate:
            raise ValueError('Baseline repeat candidate differs')
        files['baseline_physical_plan'] = baseline_raw
        plan['baseline_physical_plan_sha256'] = digest(baseline_raw)
        plan['bundle_inputs']['baseline_physical_plan'] = {'sha256': digest(baseline_raw), 'bytes': len(baseline_raw)}
    elif request.get('baseline_physical_plan') is not None:
        raise ValueError('Initial baseline cannot inherit a previous physical epoch')
    # Construct every payload before creating an output directory; never overwrite.
    lines = ['# Generated data only. Private course-derived preparation.', 'set r9_bundle [file dirname [info script]]']
    scalars = {'top': 'sha256', 'expected_version': version, 'plan_sha256': digest(canonical(plan)), 'site': request['geometry']['site']}
    for key, value in scalars.items():
        lines.append('set r9(' + key + ') ' + word(value))
    lines.append('set r9(power_grid_mode) '+word(plan['power_grid_mode']))
    for role in VIEW_ROLES:
        lines.append('set r9(' + role + ') ' + word(views[role]['path']))
    for key, value in [('libs', [views[k]['path'] for k in LIB_ROLES]),
                       ('lefs', [views[k]['path'] for k in ('technology_LEF','cell_LEF_L','cell_LEF_R','cell_LEF_SL')]),
                       ('cts_buffers', buffers), ('cts_inverters', inverters), ('dont_use_cells', policy['dont_use_cells'])]:
        lines.append('set r9(' + key + ') [list ' + ' '.join(word(v) for v in value) + ']')
    for key in ('die_box', 'io_box', 'core_box'):
        lines.append('set r9(' + key + ') [list ' + ' '.join(str(v) for v in request['geometry'][key]) + ']')
    lines.append('set r9(pins) {}')
    for pin in request['pins']:
        lines.append('lappend r9(pins) [list ' + ' '.join(word(pin[k]) for k in ('name','layer','x','y')) + ']')
    lines.append('set r9(input_bindings) {}')
    for name, raw in files.items():
        lines.append('set r9(' + name + ') [file join $r9_bundle inputs ' + word(name) + ']')
        lines.append('lappend r9(input_bindings) [list $r9(' + name + ') ' + word(digest(raw)) + ' ' + str(len(raw)) + ']')
    for role in VIEW_ROLES:
        row = views[role]
        lines.append('lappend r9(input_bindings) [list ' + word(row['path']) + ' ' + word(row['sha256']) + ' ' + str(row['bytes']) + ']')
    output.mkdir(parents=True, exist_ok=False)
    (output/'inputs').mkdir()
    for name, raw in files.items():
        (output/'inputs'/name).write_bytes(raw)
    (output/'plan.json').write_bytes(canonical(plan))
    (output/'inputs.tcl').write_text('\n'.join(lines)+'\n', encoding='utf-8', newline='\n')
    for name in ('run.tcl', 'mmmc.tcl', 'power_grid.tcl', 'sdc_export.tcl'):
        shutil.copyfile(HERE/name, output/name)
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--template', action='store_true')
    mode.add_argument('--request', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.template:
        with args.output.open('x', encoding='utf-8') as handle:
            json.dump(template(), handle, indent=2); handle.write('\n')
    else:
        prepare(load(args.request), args.request.resolve().parent, args.output)
    print('Prepared locally. No native tool or owner started; execution is not admitted.')


if __name__ == '__main__':
    main()
