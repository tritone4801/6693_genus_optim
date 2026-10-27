"""Strict consumer for a frozen P3 model plan and actual native observations.

The native producer must export scalar/layer TSVs from the installed tool.
This module never creates native data or treats a qualified label as proof.
"""
import csv
import io
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import hashlib
from datetime import datetime

from .advance_evidence import EvidenceResolver, finite
from .technology_identity import validate_model_input_association, verified_content

SCHEMA = "sha256_model_qualification_v3"
PLAN = "sha256_model_qualification_plan_v3"
SCHEMA_V4 = 'sha256_model_qualification_v4'
PLAN_V4 = 'sha256_model_qualification_plan_v4'
LAYER_COLUMNS = ("lef_layer", "qrc_layer", "role", "direction", "width_um", "pitch_um",
                 "scale", "resistance_ohm_per_square", "capacitance_F_per_um", "participates", "exclusion_reason")
SCALARS = ("tool_build", "model_id", "time_unit_s", "capacitance_unit_F", "length_unit_um", "rc_model")
LAYER_COLUMNS_V4 = ('lef_layer', 'qrc_layer', 'role', 'direction', 'width_um', 'pitch_um',
    'scale', 'resistance_ohm_per_um', 'capacitance_F_per_um', 'resistance_raw_value',
    'resistance_raw_unit', 'resistance_source', 'capacitance_raw_value', 'capacitance_raw_unit',
    'capacitance_source', 'coordinate_basis', 'participates', 'exclusion_reason')
SOURCE_EXPECTATION_MODE = 'source_semantics_native_rc_v1'
RC_NUMERIC_COLUMNS_V4 = frozenset(('resistance_ohm_per_um', 'capacitance_F_per_um',
    'resistance_raw_value', 'capacitance_raw_value'))
SOURCE_LAYER_COLUMNS_V1 = tuple(key for key in LAYER_COLUMNS_V4 if key not in RC_NUMERIC_COLUMNS_V4)

RAW_MODEL_SCHEMA = 'sha256_raw_model_qualification_v1'


def validate_source_native_layers(layers, native_rc, expected):
    """R7 source semantics: retain excluded geometry without invented numeric RC.

    Genus .used and .utilization have distinct meanings. In particular an
    unused Pad can retain utilization=1 and an enabled M1 can have utilization=0.
    The legacy exact-numeric v3/v4 validation path is deliberately unchanged.
    """
    if expected.get('expectation_mode') != 'source_semantics_native_rc_v2':
        raise ValueError('Unsupported raw source expectation mode')
    wanted = {row['lef_layer']: row for row in expected['routing_layers']}
    metals = {'M'+str(index) for index in range(1, 10)}
    if set(wanted) != metals | {'Pad'} or set(layers) != set(wanted):
        raise ValueError('Complete source/native routing inventory differs')
    if not metals <= set(native_rc) or not set(native_rc) <= metals | {'LISD'}:
        raise ValueError('Native RC inventory missing, extra or aliases an excluded layer')
    for name, want in wanted.items():
        row = layers[name]
        if row['type'] != 'routing' or row['direction'] != want['direction']:
            raise ValueError('Source routing type/direction differs: '+name)
        for raw, source in (('width','width_um'),('pitch_x','pitch_x_um'),('pitch_y','pitch_y_um')):
            if _number(row[raw], positive=True) != _number(want[source], positive=True):
                raise ValueError('Source geometry differs: '+name+'/'+raw)
        _number(row['pitch'], positive=True)
        _number(row['utilization'])
        if row['used'] not in {'true','false'}:
            raise ValueError('Unknown native used state: '+name)
        if name == 'Pad':
            if row['used'] != 'false' or row['cap_table_name'] not in {'','none','no_value'}:
                raise ValueError('Pad exclusion is not established by actual assignment/used state')
            continue
        observed = native_rc[name]
        if row['cap_table_name'] != name or row['used'] != 'true' or observed['native_dropped']:
            raise ValueError('Incorrect association or dropped required conductor: '+name)
        if observed['native_direction'] != {'horizontal':'H','vertical':'V'}[row['direction']]:
            raise ValueError('Native PLE direction differs: '+name)
        if _number(observed['native_utilization']) != _number(row['utilization']):
            raise ValueError('Native getter/PLE utilization differs: '+name)
        _number(observed['resistance_ohm_per_um'], positive=True)
        _number(observed['capacitance_F_per_um'], positive=True)
        if observed['resistance_raw_unit'] != 'ohm/micron' or observed['capacitance_raw_unit'] != 'pF/micron':
            raise ValueError('Unexpected native RC units: '+name)
    if 'LISD' in native_rc and native_rc['LISD']['native_dropped'] is not True:
        raise ValueError('Technology-only LISD is not explicitly dropped; zero utilization is insufficient')
    return {'routing_geometry': layers, 'numeric_rc': native_rc,
            'excluded_geometry': ['Pad'], 'technology_only_rows': ['LISD'] if 'LISD' in native_rc else [],
            'participation_basis':'actual cap_table_name, used and native dropped marker; utilization retained independently'}


def validate_source_native_site(raw, expected_site):
    objects = raw.get('sites', '').split()
    attrs = ('name','class','width','height','size','symmetry')
    if len(objects) != 1 or not objects[0].startswith('site:'):
        raise ValueError('Missing, extra or unsupported native site inventory')
    obj = objects[0]
    keys = {f'site/{obj}/{attr}' for attr in attrs}
    if {key for key in raw if key.startswith('site/')} != keys:
        raise ValueError('Incomplete/extra native site getters')
    site = {attr:raw[f'site/{obj}/{attr}'] for attr in attrs}
    if site['name'] != expected_site['name'] or site['class'].upper() != expected_site['class']:
        raise ValueError('Native site name/class differs from selected source')
    if {x.upper() for x in site['symmetry'].strip('{}').split()} != set(expected_site['symmetry']):
        raise ValueError('Native site symmetry differs')
    dims = [_number(site[name], positive=True) for name in ('width','height')]
    if dims != [_number(expected_site[name], positive=True) for name in ('width_um','height_um')]:
        raise ValueError('Native site dimensions differ from selected source')
    if [_number(x, positive=True) for x in site['size'].strip('{}').split()] != dims:
        raise ValueError('Native site size differs from independent width/height getters')
    return site


def parse_raw_ple_metadata(text, layers, *, tool_build, top):
    """Preserve PLE report quantities without conflating them with site objects."""
    for label, value in (('Generated by', 'Genus(TM) Synthesis Solution '+tool_build),
                         ('Module',top), ('Interconnect mode','global'),('Area mode','physical library')):
        rows=re.findall(r'(?m)^\s*'+re.escape(label)+r'\s*:\s*(.*?)\s*$',text)
        if rows != [value]: raise ValueError('Unexpected native PLE report header: '+label)
    result={}
    for label in ('Aspect ratio','Shrink factor','Scale of res/length','Scale of cap/length','Net derating factor','Thermal factor'):
        values=re.findall(r'(?m)^\s*'+re.escape(label)+r'\s*:\s*(\S+)\s*$',text)
        if len(values)!=1 or _number(values[0],positive=True)!=1:
            raise ValueError('Unexpected PLE report effective scalar: '+label)
        result[label]=values[0]
    site=re.findall(r'(?m)^Site size\s*:\s*(\S+)\s+um\s+\(from lef \[tech\+cell\]\)\s*$',text)
    via=re.findall(r'(?m)^Via Resistance\s*:\s*(\S+)\s+ohm\s+\(from qrc_tech_file\)\s*$',text)
    if len(site)!=1 or len(via)!=1: raise ValueError('Missing/ambiguous PLE site-size or QRC via-resistance source/units')
    _number(site[0],positive=True); _number(via[0],positive=True)
    result.update(ple_site_size_um=site[0],ple_site_size_source='lef [tech+cell]',via_resistance_ohm=via[0],
                  site_size_semantics='Native PLE quantity retained separately; not equated to SITE object height or used as physical calibration')
    sections=re.findall(r'(?ms)^\s*Area\s*\n(.*?)^-{20,}\s*\n(.*?)(?=\n\s*\n|\Z)',text)
    if len(sections)!=1 or '(micron)' not in sections[0][0] or 'lef_library' not in sections[0][0]:
        raise ValueError('Missing native LEF area/length table')
    area={}
    for line in sections[0][1].splitlines():
        match=re.fullmatch(r'\s*(\S+)\s+([VH])\s+(\S+)\s+(\S+)\s*',line)
        if not match or match[1] in area: raise ValueError('Malformed/duplicate native area/length row')
        area[match[1]]={'direction':match[2],'utilization':match[3],'width_um':match[4]}
    if set(area)!={'M'+str(i) for i in range(1,10)}: raise ValueError('Native area/length inventory differs')
    for name,row in area.items():
        if (_number(row['width_um'],positive=True)!=_number(layers[name]['width'],positive=True)
                or _number(row['utilization'])!=_number(layers[name]['utilization'])
                or row['direction']!={'horizontal':'H','vertical':'V'}[layers[name]['direction']]):
            raise ValueError('Native area/length source geometry differs: '+name)
    result['native_LEF_area_per_length']=area
    return result


def disposition_source_warnings(text, facts, layers, native_rc):
    """Each known warning must match its exact selected source context.

    Complete R/C and site checks are separate mandatory prerequisites in the
    evaluator. Unknown diagnostics and message suppression fail closed here.
    """
    sources = facts['sources']
    tech = next(x for x in sources if x['reference']['technology_role'] == 'technology_LEF')
    lefs = [x for x in sources if x['reference']['technology_role'].startswith('cell_LEF')]
    libs = {cell for x in sources for cell in x.get('cells', [])}
    macros = {cell for x in lefs for cell in x['macros']}
    if not libs or not libs <= macros:
        raise ValueError('Selected Liberty cells lack source LEF coverage')
    sites = [site for x in lefs for site in x['sites']]
    if len(sites) != 3 or len({(s['name'], re.sub(r'\s+', ' ', s['declaration'])) for s in sites}) != 1:
        raise ValueError('Duplicate source SITE declarations are not identical')
    param = tech['routing_parameters']
    supplement=facts.get('semantic_interpretation')
    pad_spacing=None; pad_software_offset=False
    if supplement:
        source=supplement['technology_source']
        if any(source[key]!=tech['reference'][key] for key in ('path','sha256','bytes')):
            raise ValueError('Supplemental Pad semantics use different technology bytes')
        block=source['Pad_block']
        if (supplement['offset_rule'] != 'The software is allowed to determine its own offset values for preferred and non-preferred routing tracks.'
                or supplement['spacing_rule'] != 'The first spacing value is the minimum spacing for a given width, even if the PRL value is not met.'):
            raise ValueError('Unsupported or missing installed LEF semantic rule')
        table=re.search(r'(?ms)\bSPACINGTABLE\s+PARALLELRUNLENGTH\s+([^\n]+)\n(.*?);',block)
        if not table: raise ValueError('Source Pad SPACINGTABLE missing')
        columns=table[1].split(); values=[]
        for row in table[2].strip().splitlines():
            fields=row.split()
            if fields[0]!='WIDTH' or len(fields)!=2+len(columns): raise ValueError('Malformed source Pad spacing table')
            values.extend(_number(value,positive=True) for value in fields[2:])
        pad_spacing=min(values)
        pad_software_offset=not re.search(r'\bOFFSET\b',block) and not param['Pad']['OFFSET']
    def source_value(layer, field, value):
        if layer=='Pad' and field=='OFFSET' and pad_software_offset:
            # The warning carries the actual software-selected value; the LEF
            # grammar permits that selection. Do not invent a pitch/2 rule.
            return _number(value,positive=True)>0
        if layer=='Pad' and field=='SPACING' and pad_spacing is not None:
            return _number(value,positive=True)==pad_spacing
        return any(re.match(r'^'+re.escape(value)+r'(?:\s|$)', token.strip()) for token in param[layer][field])
    matches = list(re.finditer(r'(?im)^\s*(Warning|Error|Fatal)\s*:\s*(.*)', text))
    accepted = []; missing_cells=set(); missing_wire=set()
    for match in matches:
        lines = text[match.end():].splitlines()
        context = []
        for line in lines:
            if not line.strip():
                if context: break
                continue
            if not re.match(r'^\s*:', line): break
            context.append(line)
        block = match[0]+'\n'+'\n'.join(context)
        codes = re.findall(r'\[([A-Z][A-Z0-9_]+-\d+)\]', match[2])
        if match[1].lower() != 'warning' or len(codes) != 1:
            raise ValueError('Unresolved native error/diagnostic: '+block[:400])
        code = codes[0]; ok = False
        if code == 'PHYS-106':
            m = re.search(r"Site '([^']+)' read already, this site in file '([^']+)' is ignored", block)
            ok = bool(m and m[1] == sites[0]['name'] and m[2] in {x['reference']['path'] for x in lefs[1:]})
        elif code == 'PHYS-15':
            m = re.search(r"'(EDGECAPACITANCE|CPERSQDIST|RPERSQ)' parameter is missing for layer '([^']+)'", block)
            ok = bool(m and m[2] in param and not param[m[2]][m[1]] and tech['reference']['path'] in block
                      and set(native_rc) >= {'M'+str(i) for i in range(1,10)})
            if ok: missing_wire.add((m[2],m[1]))
        elif code == 'PHYS-279':
            m = re.search(r'physical \(LEF\) cell (\S+) cannot be found in library', block)
            ok = bool(m and m[1] in macros-libs)
            if ok: missing_cells.add(m[1])
        elif code == 'PHYS-24':
            ok = ("Lef 'asap7_tech_4x_201209.lef' has '10' routing layers" in block and
                  "technology file 'qrcTechFile_typ03_scaled4xV06' has '9' layers" in block and
                  set(layers) == {'M'+str(i) for i in range(1,10)}|{'Pad'} and
                  set(native_rc) == {'M'+str(i) for i in range(1,10)} and layers['Pad']['used']=='false')
        elif code == 'PHYS-12':
            for field, a, b, low, high in [('OFFSET','M4','Pad','0.012','0.16'),('MINSPACING','M1','Pad','0.072','8')]:
                if f"range ({low}, {high}) of '{field}' for layers '{a}' and '{b}'" in block:
                    source_field = 'SPACING' if field == 'MINSPACING' else field
                    ok = source_value(a,source_field,low) and source_value(b,source_field,high)
        elif code in {'PHYS-13','PHYS-14'}:
            field, name, value, source_field = ('MINSPACING','Pad','8','SPACING') if code=='PHYS-13' else ('OFFSET','M4','0.012','OFFSET')
            ok = f"'{field}: {value}' of layer '{name}'" in block and source_value(name,source_field,value)
        elif code == 'CPI-506':
            context=facts.get('tiny_power_intent_context',{})
            ok=(context.get('stage')=='tiny_qualification'
                and context.get('power_intent_inputs')==[]
                and context.get('explicit_power_intent_commands') is False
                and context.get('mapped_output_present') is True
                and context.get('installed_message_confirmed') is True
                and context.get('installed_command_confirmed') is True
                and "Command 'commit_power_intent' cannot proceed as there is no power intent loaded." in block
                and "Command 'commit_power_intent' requires a valid power_intent to be loaded." in block)
        if not ok:
            raise ValueError('Unknown or source-inconsistent native warning: '+block[:600])
        accepted.append({'code':code, 'native_message':block, 'disposition':'exact_selected_source_condition_satisfied'})
    return {'warnings':accepted, 'selected_liberty_cells':len(libs), 'source_LEF_macros':len(macros),
            'observed_missing_Liberty_cells':sorted(missing_cells),
            'observed_missing_wire_parameters':[list(row) for row in sorted(missing_wire)],
            'selected_liberty_missing_LEF':[], 'unknown_warnings_allowed':False}


def validate_raw_model_qualification(root, receipt, *, deadline_utc=None):
    """Replay R7 native raw evidence before a fixed slot; never trust a label.

    Actual protected inputs stay on cadpc. Their verification is performed by
    the bound executed wrapper, joined to the admitted process and original
    request, with identical before/after verified inventories. Local evidence
    and both evaluator implementations must still match their receipt bytes.
    """
    import importlib.util
    import time
    from types import SimpleNamespace
    from .closure_budget import ClosureBudget, validate_budget_records
    from .ledger import digest

    root = Path(root).resolve()
    deadline = min(time.time()+60, deadline_utc) if deadline_utc else time.time()+60
    def path(name):
        candidate = (root / name).resolve()
        if not candidate.is_relative_to(root):
            raise ValueError('Raw qualification reference escapes package')
        return candidate
    def bound(ref):
        if time.time() >= deadline: raise ValueError('Raw qualification replay deadline exceeded')
        candidate = path(ref['path']); before = candidate.stat()
        if before.st_size > 64*1024*1024: raise ValueError('Oversized local raw evidence')
        raw = candidate.read_bytes()
        if before.st_mtime_ns != candidate.stat().st_mtime_ns or len(raw) != ref['bytes'] or hashlib.sha256(raw).hexdigest() != ref['sha256']:
            raise ValueError('Raw qualification bytes changed: '+ref['path'])
        return raw
    if isinstance(receipt, (str, Path)):
        receipt = json.loads(path(receipt).read_bytes())
    if not isinstance(receipt,dict) or receipt.get('schema') != RAW_MODEL_SCHEMA:
        raise ValueError('Unsupported raw qualification receipt schema')
    plan = json.loads(bound(receipt['plan']))
    if plan.get('schema') != 'r7_model_native_plan_v1' or plan.get('expectation_mode') != 'source_semantics_native_rc_v2':
        raise ValueError('Raw qualification needs its explicit frozen R7 source plan')
    if receipt['evaluator']['path'] != 'model_candidate/predeclared_plan/evaluate_first_raw.py' or receipt['validator']['path'] != 'src/genus_random/model_validation.py':
        raise ValueError('Unsupported raw evaluator implementation paths')
    bound(receipt['evaluator']); bound(receipt['validator'])
    selected = json.loads(bound(receipt['selected_manifest']))
    if receipt['selected_manifest'] != plan['selected_manifest']:
        raise ValueError('Selected manifest differs from pre-native plan')
    expected = json.loads(bound(plan['source_expectations']))
    budget = ClosureBudget(path(receipt['owner_root']))
    bound(receipt['owner_envelope'])
    if path(receipt['owner_envelope']['path']) != budget.envelope_path or receipt['owner_envelope']['sha256'] != budget.envelope_sha256:
        raise ValueError('Actual owner envelope differs')
    events = budget.events()
    validate_budget_records(budget.envelope, events, envelope_sha256=budget.envelope_sha256)
    admissions = [e for e in events if e.get('phase_id')=='B2_model' and e.get('event')=='native_admitted']
    terminals = [e for e in events if e.get('phase_id')=='B2_model' and e.get('event')=='native_terminal']
    attempts = receipt['attempts']
    ids = [a['operation_id'] for a in attempts]
    if not (2 <= len(attempts) <= 3) or len(set(ids)) != len(ids) or ids != [a['operation_id'] for a in admissions]:
        raise ValueError('Every actual admitted model attempt must be represented once in admission order')
    planned = {p['operation_id']:p for p in plan['probes']}
    if not set(ids) <= planned.keys() or ids[-1] != 'r7_model_tiny_001' or not ids[0].startswith('r7_model_load_'):
        raise ValueError('Actual load/tiny sequence differs from frozen plan')
    spec = importlib.util.spec_from_file_location('_r7_raw_model_replay', path(receipt['evaluator']['path']))
    evaluator = importlib.util.module_from_spec(spec); spec.loader.exec_module(evaluator)
    if evaluator.ROOT != root: raise ValueError('Raw evaluator root differs')
    valid = []; failures = []; native_births = set(); summaries = []
    for attempt, admission in zip(attempts, admissions):
        operation = attempt['operation_id']; probe = planned[operation]
        if admission['kind'] != probe['kind'] or admission['stage_cap_s'] != probe['stage_cap_s']:
            raise ValueError('Actual admission role/cap differs from frozen plan')
        binding = admission['bindings']
        if binding['candidate_plan'] != receipt['plan']:
            raise ValueError('Actual native admission does not bind this frozen plan')
        for key in ('technology_input_sha256','model_setup_sha256'):
            if binding[key] != selected[key] or receipt[key] != selected[key]:
                raise ValueError('Qualification/source/admission identity differs: '+key)
        for reference in attempt['evidence']: bound(reference)
        execution = json.loads(bound(attempt['execution']))
        wrapper = json.loads(bound(attempt['wrapper_receipt']))
        bound(attempt['manifest'])
        admitted_spec=json.loads(bound(binding['spec']))
        if (admitted_spec['operation_id']!=operation or admitted_spec['candidate_plan']!=receipt['plan']
                or admitted_spec['worker_argv']!=execution['argv']):
            raise ValueError('Actual execution differs from owner-admitted command/specification')
        if not any(all(ref[k]==attempt['manifest'][k] for k in ('sha256','bytes')) for ref in admitted_spec['input_files'].values()):
            raise ValueError('Actual wrapper manifest was not an admitted input')
        admitted_context=execution['native_state']['resource_admission']['context']
        if (admitted_context['owner_envelope_sha256']!=budget.envelope_sha256
                or admitted_context['owner_phase_id']!='B2_model'
                or admitted_context['owner_protocol_id']!=budget.envelope['protocol_id']):
            raise ValueError('Actual native process belongs to another owner/phase')
        terminal = [e for e in terminals if e['operation_id']==operation]
        if len(terminal)!=1 or terminal[0].get('terminal') is not True or terminal[0]['execution_status'] != execution['execution_status']:
            raise ValueError('Actual terminal owner record absent or contradictory')
        if execution.get('terminal') is not True or execution.get('remaining_owned') != []:
            raise ValueError('Unresolved actual native ownership')
        native = wrapper['native_process']; birth=(wrapper['boot_id'],native['pid'],str(native['birth']))
        if birth in native_births: raise ValueError('Repeated evidence reuses a native process')
        native_births.add(birth)
        args=SimpleNamespace(mirror=path(attempt['mirror']), execution=path(attempt['execution']['path']),
            wrapper_receipt=path(attempt['wrapper_receipt']['path']),manifest=path(attempt['manifest']['path']),
            plan=path(receipt['plan']['path']),expectations=path(plan['source_expectations']['path']),deadline_utc=deadline)
        result=evaluator.evaluate(args)
        actual_refs={ref['path']:(ref['sha256'],ref['bytes']) for ref in result['read_evidence']}
        frozen_refs={ref['path']:(ref['sha256'],ref['bytes']) for ref in attempt['evidence']}
        if actual_refs != frozen_refs: raise ValueError('Raw replay read set differs from original qualified observation')
        if execution['execution_status']=='completed':
            if result['findings'] or result['status'] not in {'valid_for_repeat','valid_for_tiny','valid_tiny'}:
                raise ValueError('Actual model probe no longer validates: '+json.dumps(result['findings']))
            valid.append(result)
        else:
            if operation != 'r7_model_load_001' or 'invocation_repair' not in receipt:
                raise ValueError('Failed attempt lacks permitted documented invocation repair')
            repair=json.loads(bound(receipt['invocation_repair']))
            if (repair.get('status')!='documented_invocation_repair' or repair.get('previous_operation_id')!=operation
                    or repair.get('previous_execution')!=attempt['execution'] or repair.get('model_semantics_changed') is not False
                    or not repair.get('source_supported_fix') or not repair.get('root_cause')):
                raise ValueError('Invocation repair does not bind the actual failed attempt')
            failures.append(operation)
        summaries.append({'operation_id':operation,'status':result['status'],'execution':attempt['execution'],
            'wrapper_receipt':attempt['wrapper_receipt']})
    if not any(r['operation_id'].startswith('r7_model_load_') for r in valid) or valid[-1]['operation_id']!='r7_model_tiny_001':
        raise ValueError('At least one actual valid load and actual mapped tiny are required')
    def observation(result):
        observed=result['observations']
        return {'model':observed['source_native_model'],'site':observed['site'],'PLE_metadata':observed['PLE_metadata']}
    canonical=observation(valid[0])
    if any(observation(result)!=canonical for result in valid[1:]):
        raise ValueError('Independent successful loads/tiny changed RC, geometry, association or site')
    if receipt['tool_build'] != plan['tool_build'] or receipt['model_id'] != plan['candidate_id']:
        raise ValueError('Model/build identity differs from source plan')
    return {'schema':RAW_MODEL_SCHEMA,'qualified':True,'status':'qualified_revised','physical_status':'qualified_revised',
        'model_id':plan['candidate_id'],'technology_input_sha256':selected['technology_input_sha256'],
        'model_setup_sha256':selected['model_setup_sha256'],'tool_build':plan['tool_build'],
        'selected_manifest':receipt['selected_manifest'],'input_references':expected['input_references'],
        'before_after_receipts':[x['wrapper_receipt'] for x in attempts], 'source_expectations':plan['source_expectations'],
        'actual_observation_sha256':digest(canonical),'successful_native_probes':len(valid),
        'retained_failed_attempts':failures,'probes':summaries,'independent_numeric_RC_calibration':False,
        'qualified_equivalent':False,'representation':'complete routing geometry plus actual native numeric RC rows only'}


def _expectation_mode(plan):
    if 'expectation_mode' not in plan:
        return None  # Preserve the existing exact-numeric v3/v4 contract.
    if plan['expectation_mode'] != SOURCE_EXPECTATION_MODE or plan.get('schema') != PLAN_V4:
        raise ValueError('Unknown or unsupported versioned model expectation mode')
    return SOURCE_EXPECTATION_MODE


def canonical_source_expectation(row):
    """Frozen source constraints only; native RC numbers cannot become expectations."""
    if set(row) != set(SOURCE_LAYER_COLUMNS_V1):
        raise ValueError('Source expectation requires exact structural/unit/source fields and no numeric RC fields')
    if row['coordinate_basis'] not in {'genus_tool_coordinates', 'physical_coordinates'}:
        raise ValueError('Explicit supported RC coordinate basis required')
    if row['resistance_raw_unit'] not in {'ohm/micron', 'Ohm/um'} or row['capacitance_raw_unit'] not in {'pF/micron', 'pF/um', 'F/um'}:
        raise ValueError('Source expectation requires supported per-length RC units')
    if not row['resistance_source'] or not row['capacitance_source']:
        raise ValueError('Native RC report/getter source required')
    if row['participates'] not in {'true', 'false'} or (row['participates'] == 'false' and not row['exclusion_reason']):
        raise ValueError('Native layer participation has no supported disposition')
    return tuple((key, str(_number(row[key], positive=True).normalize())
        if key in {'width_um', 'pitch_um', 'scale'} else row[key]) for key in SOURCE_LAYER_COLUMNS_V1)


def source_geometry_axes(plan):
    """Require source-bound x/y pitches before native observations are available."""
    rows = plan.get('routing_geometry_axes')
    required = {row['lef_layer'] for row in plan['layers'] if row['role'] == 'routing'}
    if not isinstance(rows, list) or not rows or len(rows) != len(required):
        raise ValueError('Complete source-bound routing geometry axes required')
    result = {}
    for row in rows:
        if (set(row) != {'lef_layer', 'pitch_x_um', 'pitch_y_um', 'coordinate_basis', 'source'}
                or row['lef_layer'] in result or row['coordinate_basis'] != 'genus_tool_coordinates'
                or row['source'] not in plan.get('supported_sources', []) + plan.get('inputs', [])):
            raise ValueError('Routing geometry axes lack exact source/coordinate association')
        result[row['lef_layer']] = tuple(_number(row[key], positive=True) for key in ('pitch_x_um', 'pitch_y_um'))
    if set(result) != required:
        raise ValueError('Source routing geometry axis inventory differs')
    return result


def parse_native_geometry_axes(text):
    """Parse actual get_db .name/.type/.pitch_x/.pitch_y raw readbacks, not exported geometry."""
    lines = text.splitlines()
    if not lines or lines[0] != 'name\tcode\tvalue' or lines[-1] != 'END_RAW_TABLE':
        raise ValueError('Complete raw native geometry readback table required')
    seen = set(); objects = {}
    for line in lines[1:-1]:
        fields = line.split('\t')
        if len(fields) != 3 or fields[0] in seen or fields[1] != '0':
            raise ValueError('Missing/duplicate/failed raw native geometry getter')
        seen.add(fields[0])
        match = re.fullmatch(r'layer/(.+)/(name|type|pitch_x|pitch_y)', fields[0])
        if match:
            # Names and numeric getters may not contain escaped control characters.
            if '\\' in fields[2]:
                raise ValueError('Unsupported escaped native geometry name/value')
            objects.setdefault(match[1], {})[match[2]] = fields[2]
    result = {}; names = set()
    for values in objects.values():
        name = values.get('name')
        if not name or name in names or not values.get('type'):
            raise ValueError('Missing/duplicate native geometry layer identity/type')
        names.add(name)
        if values['type'] != 'routing':
            continue
        if not {'pitch_x', 'pitch_y'} <= set(values):
            raise ValueError('Native routing geometry requires both pitch getters')
        result[name] = tuple(_number(values[key], positive=True) for key in ('pitch_x', 'pitch_y'))
    if not result:
        raise ValueError('Native routing geometry inventory is empty')
    return result


class _DeadlineResolver(EvidenceResolver):
    def __init__(self,*args,deadline=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.deadline=deadline

    def bound(self,reference):
        verified_content(reference,resolve=lambda r:self.path(r['path']),deadline=self.deadline)
        return self.path(reference['path'])


def canonical_rc_layer(row):
    """Versioned dimensional check: never reinterpret a sheet-R legacy field."""
    if set(row) != set(LAYER_COLUMNS_V4):
        raise ValueError('Explicit v4 per-length RC fields/raw units/source/basis required')
    if row['coordinate_basis'] not in {'genus_tool_coordinates', 'physical_coordinates'}:
        raise ValueError('Explicit supported RC coordinate basis required')
    if row['resistance_raw_unit'] not in {'ohm/micron', 'Ohm/um'}:
        raise ValueError('Native resistance must be Ohm per length, not sheet resistance')
    cap_units = {'pF/micron': Decimal('1e-12'), 'pF/um': Decimal('1e-12'), 'F/um': Decimal(1)}
    if row['capacitance_raw_unit'] not in cap_units:
        raise ValueError('Unsupported native capacitance per-length unit')
    if not row['resistance_source'] or not row['capacitance_source']:
        raise ValueError('Native RC report/getter source required')
    resistance = _number(row['resistance_raw_value'])
    capacitance = _number(row['capacitance_raw_value']) * cap_units[row['capacitance_raw_unit']]
    if _number(row['resistance_ohm_per_um']) != resistance or _number(row['capacitance_F_per_um']) != capacitance:
        raise ValueError('Canonical RC is not the explicit raw per-length unit conversion')
    if row['participates'] not in {'true', 'false'} or (row['participates'] == 'false' and not row['exclusion_reason']):
        raise ValueError('Native layer participation has no supported disposition')
    numeric = {'width_um', 'pitch_um', 'scale', 'resistance_ohm_per_um', 'capacitance_F_per_um',
               'resistance_raw_value', 'capacitance_raw_value'}
    return tuple((key, str(_number(row[key], positive=key in {'width_um','pitch_um','scale'}).normalize())
                  if key in numeric else row[key]) for key in LAYER_COLUMNS_V4)


def parse_native_ple_rc(text):
    """Read observed report_ple R/length and C/length in Genus coordinates.

    This supplies observations only. It does not infer layer association,
    physical-coordinate conversion, or supported expected values.
    """
    tables = {}
    number = r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
    for quantity, unit in (('Capacitance', 'pF/micron'), ('Resistance', 'ohm/micron')):
        sections = re.findall(r'(?ms)^\s*'+quantity+r'\s*\n(.*?)^-{20,}\s*\n(.*?)(?=\n\s*\n|\Z)', text)
        if len(sections) != 1 or '('+unit+')' not in sections[0][0] or 'qrc_tech_file' not in sections[0][0]:
            raise ValueError('Missing/ambiguous native PLE per-length header: '+quantity)
        entries = {}
        for line in sections[0][1].splitlines():
            match = re.fullmatch(r'\s*(\S+)\s+([VH])\s+('+number+r')\s+('+number+r')\s*(\*\*)?\s*', line)
            if not match or match[1] in entries:
                raise ValueError('Malformed/duplicate native PLE layer row')
            entries[match[1]] = {'raw_value': match[4], 'raw_unit': unit,
                'direction': match[2], 'utilization': match[3], 'dropped': bool(match[5]),
                'source': 'report_ple:'+quantity.lower()+'_per_length',
                'coordinate_basis': 'genus_tool_coordinates'}
        if not entries:
            raise ValueError('Empty native PLE RC inventory')
        tables[quantity] = entries
    if set(tables['Capacitance']) != set(tables['Resistance']):
        raise ValueError('Native R/C layer inventories differ')
    result = {}
    for name, cap in tables['Capacitance'].items():
        res = tables['Resistance'][name]
        if any(cap[key] != res[key] for key in ('direction','utilization','dropped')):
            raise ValueError('Native R/C direction/utilization/inclusion differs')
        result[name] = {'resistance_raw_value': res['raw_value'], 'resistance_raw_unit': res['raw_unit'],
            'resistance_ohm_per_um': str(_number(res['raw_value'])), 'resistance_source': res['source'],
            'capacitance_raw_value': cap['raw_value'], 'capacitance_raw_unit': cap['raw_unit'],
            'capacitance_F_per_um': str(_number(cap['raw_value'])*Decimal('1e-12')),
            'capacitance_source': cap['source'], 'coordinate_basis': 'genus_tool_coordinates',
            'native_direction': cap['direction'], 'native_utilization': cap['utilization'],
            'native_dropped': cap['dropped']}
    return result


def _validate_v4_layers(layers, expected, native_rc, *, expectation_mode=None):
    if expectation_mode not in (None, SOURCE_EXPECTATION_MODE):
        raise ValueError('Unknown or unsupported versioned model expectation mode')
    if (len(layers) != len(expected) or len({row.get('lef_layer') for row in layers}) != len(layers)
            or len({row.get('qrc_layer') for row in layers}) != len(layers)
            or set(native_rc) != {row.get('qrc_layer') for row in layers}):
        raise ValueError('Native PLE and exported layer inventories differ')
    for row, want in zip(layers, expected):
        actual = canonical_rc_layer(row)
        if expectation_mode == SOURCE_EXPECTATION_MODE:
            matches = tuple((key, value) for key, value in actual if key in SOURCE_LAYER_COLUMNS_V1) == canonical_source_expectation(want)
            if row['participates'] == 'true':
                for key in ('resistance_ohm_per_um', 'capacitance_F_per_um'):
                    _number(row[key], positive=True)
        else:
            matches = actual == canonical_rc_layer(want)
        if not matches:
            raise ValueError('Native per-layer role/geometry/per-length RC differs from supported expectations')
        observed = native_rc[row['qrc_layer']]
        for key in ('resistance_raw_value','resistance_raw_unit','resistance_source',
                    'capacitance_raw_value','capacitance_raw_unit','capacitance_source','coordinate_basis'):
            if row[key] != observed[key]:
                raise ValueError('Exported RC does not match independently parsed actual native PLE: '+key)
        if row['direction'] != {'H':'horizontal','V':'vertical'}[observed['native_direction']]:
            raise ValueError('Exported RC direction differs from native PLE')
        participates = not observed['native_dropped'] and _number(observed['native_utilization']) > 0
        if (row['participates'] == 'true') != participates:
            raise ValueError('Exported RC participation differs from actual native PLE')
    return tuple(canonical_rc_layer(row) for row in layers)


def validate_effective_model_equivalence(root,witness,*,current_plan=None,current_probes=None,path_mappings=None,external_roots=(),deadline=None):
    """Recompute effective RC equivalence; identical PDK files alone are insufficient."""
    resolver=_DeadlineResolver(root,path_mappings,external_roots=external_roots,deadline=deadline)
    value=resolver.load(witness)
    if value.get('software_fixture_only') is True or value.get('actual_historical_technology_status')=='unresolved':
        raise ValueError('Explicit software/unresolved premises cannot establish production effective-model equivalence')
    if value.get('schema') not in {'sha256_effective_model_equivalence_v1','sha256_effective_model_equivalence_v2'} or value.get('current_plan')!=current_plan or value.get('current_exports')!=current_probes:
        raise ValueError('Effective-model witness does not bind exact current plan/probes')
    plan=resolver.load(current_plan)
    if _expectation_mode(plan) == SOURCE_EXPECTATION_MODE:
        raise ValueError('Source semantics/native RC observations cannot establish qualified_equivalent')
    version4 = plan.get('schema') == PLAN_V4
    if version4 != (value['schema'] == 'sha256_effective_model_equivalence_v2'):
        raise ValueError('Effective-model witness must preserve its exact RC schema; no v3/v4 reinterpretation')
    identity = validate_model_input_association(plan, resolve=lambda r:resolver.path(r['path']),deadline=deadline) if version4 else None
    profiles={(x.get('target',x['path']),x['sha256']) for x in plan['inputs'] if str(x.get('target',x['path'])).startswith('vendor/tutorial_genus/') and '/sources/' not in str(x.get('target',x['path']))}
    if not version4 and len(profiles)!=10:raise ValueError('Equivalent model needs exact ten collateral inputs')
    def canonical(probe):
        execution=resolver.load(probe['execution']);state=resolver.load(probe['state']);request=resolver.load(probe['request'])
        op=state.get('operation_id')
        if (not op or op!=execution.get('operation_id') or op!=request.get('operation_id')
                or execution.get('terminal') is not True or execution.get('remaining_owned')!=[]
                or execution.get('execution_status')!='completed' or execution.get('exit_code')!=0
                or state.get('status')!='complete' or state.get('returncode')!=0
                or state.get('remaining_owned_after_termination')!=[] or not state.get('native_process')
                or execution.get('started') is not True or execution.get('accepted_before_deadline') is not True
                or not state.get('boot_id') or not state.get('manager_pid') or not state.get('manager_birth')
                or not state['native_process'].get('pid') or not state['native_process'].get('birth')):
            raise ValueError('Effective-model export lacks actual terminal native identity')
        start=datetime.fromisoformat(state['started_utc'].replace('Z','+00:00')).timestamp()
        end=datetime.fromisoformat(state['ended_utc'].replace('Z','+00:00')).timestamp()
        if not all(finite(x) for x in (start,end,request.get('deadline_utc'))) or not start<=end<=request['deadline_utc']:
            raise ValueError('Effective-model export is outside its actual native deadline')
        expected_argv=request.get('argv')
        if expected_argv!=state.get('argv'):
            # Historical remote requests retain a literal run_dir placeholder.
            run_dir=execution.get('native_output_dir')
            if not run_dir or not isinstance(expected_argv,list):raise ValueError('Effective-model native argv differs')
            expected_argv=[part.replace('{run_dir}',run_dir) for part in expected_argv]
        if execution.get('argv')!=state.get('argv') or expected_argv!=state.get('argv'):
            raise ValueError('Effective-model native argv differs')
        refs=request.get('input_refs')
        if refs is None:
            raw_job=request.get('input_text_files',{}).get('job.json')
            if not isinstance(raw_job,str):raise ValueError('Historical export has no actual frozen input manifest')
            refs=json.loads(raw_job).get('input_bindings',[])
        if version4:
            validate_model_input_association(plan, request, resolve=lambda r:resolver.path(r['path']),deadline=deadline)
        else:
            loaded={(str(resolver.bound(x)),x.get('sha256')) for x in refs}
            required={(str(resolver.bound(x)),x['sha256']) for x in plan['inputs'] if (x.get('target',x['path']),x['sha256']) in profiles}
            if not required<=loaded:raise ValueError('Historical export was not bound to the same actual loaded collateral')
        for item in refs:resolver.bound(item)
        text=resolver.bound(probe['native_log']).read_text(encoding='utf-8')
        if plan['tool_build'] not in text or text.count('MODEL_EXPORT_COMPLETE')!=1:
            raise ValueError('Effective-model export is not complete on the qualified build')
        rows=_rows(resolver.bound(probe['scalars']));scalars={r['name']:r['value'] for r in rows}
        if len(scalars)!=len(rows) or not set(SCALARS)<=set(scalars):raise ValueError('Effective model scalar/units coverage missing')
        scalar_values=tuple((k,str(_number(scalars[k],True).normalize()) if k in ('time_unit_s','capacitance_unit_F','length_unit_um') else scalars[k]) for k in SCALARS if k!='model_id')
        layers=_rows(resolver.bound(probe['layers']))
        if not layers or len({r.get('lef_layer') for r in layers})!=len(layers):raise ValueError('Effective model layer inventory incomplete')
        if version4:
            native_rc = parse_native_ple_rc(resolver.bound(probe['native_ple']).read_text(encoding='utf-8'))
            layer_values = _validate_v4_layers(layers, plan['layers'], native_rc)
            return (scalar_values,layer_values,identity['technology_input_sha256'],identity['model_setup_sha256']),op,(state['boot_id'],state.get('manager_pid'),state['manager_birth'])
        numeric={'width_um','pitch_um','scale','resistance_ohm_per_square','capacitance_F_per_um'}
        layer_values=[]
        for row in layers:
            if set(row)!=set(LAYER_COLUMNS):raise ValueError('Effective layer geometry/role/RC coverage missing')
            layer_values.append(tuple((k,str(_number(row[k]).normalize()) if k in numeric else row[k]) for k in LAYER_COLUMNS))
        return (scalar_values,tuple(layer_values)),op,(state['boot_id'],state.get('manager_pid'),state['manager_birth'])
    current=[canonical(p) for p in current_probes or []]
    historical=[canonical(p) for p in value.get('historical_exports',[])]
    if not current or len(historical)!=5 or len({x[1] for x in historical})!=5:
        raise ValueError('Exactly five distinct historical synthesis exports required')
    baseline=current[0][0]
    if any(x[0]!=baseline for x in current+historical):raise ValueError('Native effective layer/RC/units changed; old PPA cannot be reused')
    if {x[1] for x in current}&{x[1] for x in historical} or {x[2] for x in current}&{x[2] for x in historical}:
        raise ValueError('Current export relabeled as historical evidence')
    fingerprint=hashlib.sha256(json.dumps(baseline,sort_keys=True).encode()).hexdigest()
    return {'equivalent':True,'current_plan_sha256':current_plan['sha256'],'historical_operation_ids':[x[1] for x in historical],
            'historical_input_set_sha256':hashlib.sha256(json.dumps(sorted(profiles)).encode()).hexdigest(),
            'tool_build':plan['tool_build'],'effective_model_fingerprint':fingerprint,**(identity or {})}


def _rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def _number(value, positive=False):
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("Unknown native numeric model value") from error
    if not result.is_finite() or result < 0 or (positive and result <= 0):
        raise ValueError("Invalid native model value")
    return result


def validate_model_qualification(root, receipt, *, path_mappings=None, external_roots=(), deadline=None):
    """Return recomputed status. Unresolved needs bound reasons; success needs all raw obligations.

    receipt may be a boundref or an already loaded object whose own producer
    file is bound by the enclosing manifest. Native probes use RemoteRunner's
    execution receipt and exact downloaded state/request/stdout plus TSVs.
    """
    resolver = _DeadlineResolver(root, path_mappings, external_roots=external_roots,deadline=deadline)
    value = resolver.load(receipt) if isinstance(receipt, dict) and "path" in receipt and "sha256" in receipt else receipt
    if not isinstance(value, dict) or value.get("schema") not in {SCHEMA, SCHEMA_V4}:
        raise ValueError("Explicit versioned v3/v4 model qualification receipt required")
    version4 = value['schema'] == SCHEMA_V4
    if value.get("status") in {"unresolved", "blocked", "not_attempted"}:
        if not value.get("reason") or not value.get("evidence"):
            raise ValueError("Blocked model claim needs a reason and exact underlying evidence")
        for reference in value["evidence"]:
            resolver.bound(reference)
        return {"status": value["status"], "qualified": False, "model_id": value.get("model_id"),
                "reason": value["reason"], "raw_obligations_checked": False}
    if value.get("status") not in {"qualified_equivalent", "qualified_revised"}:
        raise ValueError("Unknown model qualification status")
    if value.get('software_fixture_only') is True or value.get('actual_historical_technology_status')=='unresolved':
        raise ValueError('Explicit software/unresolved historical premises cannot qualify a production physical model')
    if value.get('physical_status')!=value['status']:
        raise ValueError('Common physical qualification branch differs')
    plan = resolver.load(value["plan"])
    if plan.get("schema") != (PLAN_V4 if version4 else PLAN) or plan.get("route") not in {
            "documented_current_build_explicit_layer_map", "documented_matched_collateral"}:
        raise ValueError("A supported frozen model plan is required")
    expectation_mode = _expectation_mode(plan)
    if expectation_mode == SOURCE_EXPECTATION_MODE:
        if value['status'] == 'qualified_equivalent':
            raise ValueError('Source semantics/native RC observations cannot establish qualified_equivalent')
        for expected_layer in plan.get('layers', []):
            canonical_source_expectation(expected_layer)
        expected_axes = source_geometry_axes(plan)
    if not plan.get("supported_sources") or not plan.get("layers") or not plan.get("inputs"):
        raise ValueError("Model grammar/collateral source, input and complete layer obligations missing")
    for reference in plan["supported_sources"] + plan["inputs"]:
        if version4:
            verified_content(reference, resolve=lambda r: resolver.path(r['path']), deadline=deadline)
        else:
            resolver.bound(reference)
    identity = (validate_model_input_association(plan, resolve=lambda r: resolver.path(r['path']), deadline=deadline)
                if version4 else None)
    if version4 and plan.get('scalars',{}).get('rc_model')!=plan['model_setup']['interconnect_mode']:
        raise ValueError('Expected native interconnect mode differs from bound model setup')
    for key in ("mapping_grammar", "unmatched_LISD", "unmatched_Pad", "layer_order", "geometry_scale", "rc_units") + (
            ('rc_coordinate_basis',) if version4 else ()):
        disposition = plan.get("supported_semantics", {}).get(key, {})
        if not disposition.get("meaning") or disposition.get("source") not in plan["supported_sources"]:
            raise ValueError("Missing source-bound supported model semantics: " + key)
    probes = value.get("probes", [])
    if not 2 <= len(probes) <= 3 or sum(p.get("kind") == "model_load_probe" for p in probes) not in {1, 2} or sum(p.get("kind") == "model_tiny_probe" for p in probes) != 1:
        raise ValueError("One/two load probes and exactly one tiny probe required")
    model_id = value.get("model_id")
    if not model_id or plan.get("model_id") != model_id:
        raise ValueError("Frozen/current model identity differs")
    owner=value.get('owner',{})
    envelope=resolver.load(owner['envelope'])
    prefix=owner['ledger_prefix'];ledger_path=resolver.path(prefix['path']);prefix_raw=ledger_path.read_bytes()[:prefix['bytes']]
    if len(prefix_raw)!=prefix['bytes'] or not prefix_raw.endswith(b'\n') or hashlib.sha256(prefix_raw).hexdigest()!=prefix['sha256']:
        raise ValueError('Actual model admission ledger prefix changed')
    events=[json.loads(line) for line in prefix_raw.splitlines()]
    from .closure_budget import validate_budget_records, phase_spec
    phases=validate_budget_records(envelope,events,envelope_sha256=owner['envelope']['sha256'])
    phase_id=owner['phase_id']
    if phase_spec(envelope,phase_id)['role']!='model_qualification' or phase_id not in phases:
        raise ValueError('Actual model probes need the explicit qualification owner')
    admissions={e['operation_id']:e for e in events if e.get('event')=='native_admitted' and e.get('phase_id')==phase_id}
    terminals={e['operation_id']:e for e in events if e.get('event')=='native_terminal' and e.get('phase_id')==phase_id}
    ids = set(); process_ids=set(); checked = []; observed_layers = None
    for probe in probes:
        execution = resolver.load(probe["execution"])
        state = resolver.load(probe["state"])
        request = resolver.load(probe["request"])
        operation = execution.get("operation_id")
        if not operation or operation in ids:
            raise ValueError("Reused native model operation")
        ids.add(operation)
        if (execution.get("execution_status") != "completed" or execution.get("exit_code") != 0
                or execution.get("terminal") is not True or execution.get("started") is not True
                or execution.get("accepted_before_deadline") is not True or execution.get("remaining_owned") != []
                or state.get("status") != "complete" or state.get("returncode") != 0
                or not state.get("native_process") or request.get("operation_id") != operation
                or execution.get("argv") != state.get("argv") or state.get("argv") != request.get("argv")):
            raise ValueError("Native model probe is incomplete, late, unbound or not actually started")
        if (state.get('operation_id')!=operation or state.get('remaining_owned_after_termination')!=[]
                or any(state.get(k) is None for k in ('boot_id','manager_pid','manager_birth','started_utc','ended_utc'))
                or not state['native_process'].get('pid') or not state['native_process'].get('birth')):
            raise ValueError('Actual model process birth/boot/terminal identity is missing')
        start=datetime.fromisoformat(state['started_utc'].replace('Z','+00:00')).timestamp()
        end=datetime.fromisoformat(state['ended_utc'].replace('Z','+00:00')).timestamp()
        if not start<=end<=request.get('deadline_utc',0):raise ValueError('Actual model operation exceeded its deadline')
        admitted=admissions.get(operation,{});terminal=terminals.get(operation,{})
        if (admitted.get('kind')!=probe['kind'] or admitted.get('bindings',{}).get('model_id')!=model_id
                or admitted.get('bindings',{}).get('plan_sha256')!=value['plan']['sha256']
                or terminal.get('terminal') is not True or terminal.get('native_executed') is not True):
            raise ValueError('Actual model probe not bound to the charged frozen plan/owner')
        if (request['deadline_utc']>admitted.get('effective_deadline_utc',0)
                or end>admitted.get('effective_deadline_utc',0)
                or end-start>admitted.get('stage_cap_s',0)):
            raise ValueError('Actual model request/runtime exceeds charged admission bounds')
        actual_process=(state['boot_id'],state['manager_pid'],state['manager_birth'],state['native_process']['pid'],state['native_process']['birth'])
        if actual_process in process_ids:raise ValueError('Same actual model startup reused as independent probe')
        process_ids.add(actual_process)
        # The request is the actual pre-launch input manifest, not a post-hoc label.
        frozen = request.get("input_refs", request.get("inputs", []))
        if version4:
            observed_identity = validate_model_input_association(plan, request,
                resolve=lambda r: resolver.path(r['path']), deadline=deadline)
        else:
            if not isinstance(frozen, list) or any(r not in frozen for r in plan["inputs"] + [plan["native_script"]]):
                raise ValueError("Actual native request does not bind frozen model inputs/script")
            resolver.bound(plan["native_script"])
        log = resolver.bound(probe["native_log"]).read_text(encoding="utf-8", errors="strict")
        if plan["tool_build"] not in log or log.count('MODEL_EXPORT_COMPLETE')!=1:
            raise ValueError("Actual installed build/completed model export is absent from native log")
        warnings = set(re.findall(r"\b(?:PHYS|LBR|RC|PLE)-\d+\b", log))
        if not warnings <= set(plan.get("warning_dispositions", {})):
            raise ValueError("Undisposed native physical-model warning")
        scalars = _rows(resolver.bound(probe["scalars"]))
        actual = {r["name"]: r["value"] for r in scalars}
        if len(actual) != len(scalars) or any(str(actual.get(k)) != str(plan.get("scalars", {}).get(k)) for k in SCALARS):
            raise ValueError("Native effective model units/settings differ from the supported frozen plan")
        for key in ("time_unit_s", "capacitance_unit_F", "length_unit_um"):
            _number(actual[key], positive=True)
        if actual["model_id"] != model_id:
            raise ValueError("Native model identity differs")
        layers = _rows(resolver.bound(probe["layers"]))
        expected = plan["layers"]
        if len(layers) != len(expected) or len({r.get("lef_layer") for r in layers}) != len(layers):
            raise ValueError("Native layer coverage/uniqueness differs")
        native_rc = parse_native_ple_rc(resolver.bound(probe['native_ple']).read_text(encoding='utf-8')) if version4 else None
        if version4:
            layer_values = _validate_v4_layers(layers, expected, native_rc, expectation_mode=expectation_mode)
            if expectation_mode == SOURCE_EXPECTATION_MODE:
                if not probe.get('native_geometry'):
                    raise ValueError('Source mode requires bound raw native geometry axes')
                actual_axes = parse_native_geometry_axes(resolver.bound(probe['native_geometry']).read_text(encoding='utf-8'))
                if actual_axes != expected_axes:
                    raise ValueError('Actual native routing geometry axes differ from frozen source expectations')
                if observed_layers is not None and layer_values != observed_layers:
                    raise ValueError('Canonical native RC observations disagree across load/tiny probes')
                observed_layers = layer_values
        for row, want in zip(layers, expected):
            if version4:
                continue
            if set(row) != set(LAYER_COLUMNS) or any(str(row[k]) != str(want[k]) for k in LAYER_COLUMNS):
                raise ValueError("Native per-layer role/direction/geometry/RC/inclusion differs")
            for key in ("width_um", "pitch_um", "scale", "resistance_ohm_per_square", "capacitance_F_per_um"):
                _number(row[key], positive=key in {"width_um", "pitch_um", "scale"})
            if row["participates"] not in {"true", "false"} or (row["participates"] == "false" and not row["exclusion_reason"]):
                raise ValueError("Native layer participation has no supported disposition")
        checked.append({"operation_id": operation, "kind": probe["kind"], "layer_count": len(layers),
            **({'technology_input_sha256': observed_identity['technology_input_sha256'],
                'model_setup_sha256': observed_identity['model_setup_sha256'],
                'rendered_native_script_sha256': observed_identity['rendered_native_script_sha256']} if version4 else {})})
    if set(admissions)!=ids or set(terminals)!=ids:
        raise ValueError('Model qualification omitted a charged failed/pending probe')
    if value["status"] == "qualified_equivalent" and not value.get("equivalence_obligations"):
        raise ValueError("Equivalent route requires independently validated same-effective-model obligations")
    equivalence=None
    if value['status']=='qualified_equivalent':
        equivalence=validate_effective_model_equivalence(root,value['equivalence_obligations'],current_plan=value['plan'],current_probes=probes,
            path_mappings=path_mappings,external_roots=external_roots,deadline=deadline)
    return {"status": value["status"], "qualified": True, "model_id": model_id,
            "plan": value["plan"], "native_probes": checked, "raw_obligations_checked": True,
            "equivalence_obligations": value.get("equivalence_obligations"),'effective_model_equivalence':equivalence,
            **({'expectation_mode': expectation_mode, 'native_rc_observations_consistent': True,
                'independent_numeric_rc_calibration': False,
                'native_rc_observation_fingerprint': hashlib.sha256(json.dumps(observed_layers).encode()).hexdigest()}
               if expectation_mode == SOURCE_EXPECTATION_MODE else {}),
            **(identity or {})}
