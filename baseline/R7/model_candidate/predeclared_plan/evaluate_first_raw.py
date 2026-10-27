"""Read-only first-load diagnostics; never creates native rows or qualification.

Run against the fetched operation mirror, outer execution, wrapper receipt and
actual wrapper manifest. --out creates a fresh local diagnostic JSON only.
"""
import argparse
from datetime import datetime
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.ledger import digest
from genus_random.model_validation import (parse_native_geometry_axes, parse_native_ple_rc,
    validate_source_native_layers, validate_source_native_site, disposition_source_warnings, parse_raw_ple_metadata)

ATTRS = ('name', 'cap_table_name', 'direction', 'width', 'pitch', 'pitch_x', 'pitch_y', 'type', 'used', 'utilization')
GLOBALS = ('tool_version', 'max_cpus', 'library', 'lef_library', 'qrc_tech_file',
           'extract_rc_lef_tech_file_map', 'interconnect_mode', 'shrink_factor',
           'scale_of_cap_per_unit_length', 'scale_of_res_per_unit_length', 'layers', 'layer_attributes', 'report_ple')


def number(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError('Unknown numeric observation: ' + str(value)) from error
    if not result.is_finite() or result < 0:
        raise ValueError('Nonfinite/negative observation: ' + str(value))
    return result


def unescape(value):
    values = {'\\': '\\', 't': '\t', 'r': '\r', 'n': '\n'}
    result = []; index = 0
    while index < len(value):
        if value[index] != '\\':
            result.append(value[index]); index += 1; continue
        if index + 1 == len(value) or value[index + 1] not in values:
            raise ValueError('Unknown raw TSV escape')
        result.append(values[value[index + 1]]); index += 2
    return ''.join(result)


def parse_readbacks(text):
    lines = text.splitlines()
    if not lines or lines[0] != 'name\tcode\tvalue' or lines[-1] != 'END_RAW_TABLE':
        raise ValueError('Missing raw readback header/end marker')
    rows = {}
    for line in lines[1:-1]:
        fields = line.split('\t')
        if len(fields) != 3 or fields[0] in rows or fields[1] != '0':
            raise ValueError('Malformed, duplicate or failed mandatory getter: ' + line[:150])
        rows[fields[0]] = unescape(fields[2])
    if not set(GLOBALS) <= rows.keys():
        raise ValueError('Missing global getters: ' + ','.join(sorted(set(GLOBALS) - rows.keys())))
    # Native ASAP7 object names are simple Tcl words. Reject unsupported quoting
    # rather than approximating a Tcl list or dropping an inconvenient object.
    objects = rows['layers'].split()
    if not objects or len(set(objects)) != len(objects) or any(not re.fullmatch(r'layer:[A-Za-z0-9_]+', x) for x in objects):
        raise ValueError('Unsupported/duplicate complete native layer object list')
    layers = {}
    expected_keys = {f'layer/{obj}/{attr}' for obj in objects for attr in ATTRS}
    actual_keys = {key for key in rows if key.startswith('layer/')}
    if expected_keys != actual_keys:
        raise ValueError('Per-object getters differ from complete native object inventory')
    for obj in objects:
        layer = {attr: rows[f'layer/{obj}/{attr}'] for attr in ATTRS}
        if layer['name'] in layers or layer['name'] != obj.split(':', 1)[1]:
            raise ValueError('Native object name mismatch/duplicate')
        layers[layer['name']] = layer
    return rows, layers


class Reader:
    def __init__(self, deadline):
        self.deadline = deadline
        self.references = []

    def raw(self, path):
        path = Path(path).resolve()
        before = path.stat()
        if before.st_size > 64 * 1024 * 1024:
            raise ValueError('Diagnostic input exceeds bounded 64 MiB: ' + str(path))
        chunks = []
        with path.open('rb') as stream:
            while True:
                if time.time() >= self.deadline:
                    raise TimeoutError('Original local evaluation deadline expired')
                chunk = stream.read(1024 * 1024)
                if not chunk: break
                chunks.append(chunk)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('Diagnostic input changed while reading')
        raw = b''.join(chunks)
        try: name = path.relative_to(ROOT).as_posix()
        except ValueError: name = path.as_posix()
        ref = {'path': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
        self.references.append(ref)
        return raw, ref

    def load(self, path):
        raw, ref = self.raw(path)
        return json.loads(raw), ref

    def bound(self, reference):
        path = ROOT / reference['path']
        raw, actual = self.raw(path)
        if any(actual[key] != reference[key] for key in ('sha256', 'bytes')):
            raise ValueError('Frozen dependency changed: ' + str(path))
        return raw


def evaluate(args):
    reader = Reader(args.deadline_utc or time.time() + 30)
    findings = []; observations = {'established_facts': []}; identities = {}
    def issue(kind, check, detail):
        findings.append({'kind': kind, 'check': check, 'detail': detail})
    def require(condition, detail):
        if not condition: raise ValueError(detail)
    def check(name, fn):
        try: fn()
        except (ValueError, KeyError, TypeError, OSError, InvalidOperation, TimeoutError) as error:
            issue('contradiction_or_missing', name, str(error))
    plan, planref = reader.load(args.plan)
    expected, expectedref = reader.load(args.expectations)
    execution, executionref = reader.load(args.execution)
    wrapper, wrapperref = reader.load(args.wrapper_receipt)
    manifest, manifestref = reader.load(args.manifest)
    operation = execution.get('operation_id')
    observations['execution'] = {key: execution.get(key) for key in
        ('operation_id', 'execution_status', 'exit_code', 'terminal', 'remaining_owned', 'elapsed_seconds')}
    observations['wrapper'] = {key: wrapper.get(key) for key in
        ('status', 'native_launches', 'native_returncode', 'wrapper_returncode', 'direct_child_terminal')}
    def frozen():
        require(plan['schema'] == 'r7_model_native_plan_v1', 'Unexpected candidate plan schema')
        require(expectedref['sha256'] == plan['source_expectations']['sha256'], 'Source expectations differ from frozen candidate')
        require(operation in [probe['operation_id'] for probe in plan['probes']], 'Operation is not predeclared')
        for name in ('proposal', 'task_contract', 'source_expectations', 'source_index', 'actual_inputs'):
            reader.bound(plan[name])
        for ref in plan['candidate_files'].values(): reader.bound(ref)
        index = json.loads(reader.bound(plan['source_index']))
        for source in index['sources'].values(): reader.bound(source['reference'])
        reader.bound(expected['source_warning_facts'])
        reader.bound(expected['site_attribute_documentation'])
        facts = json.loads(reader.bound(expected['source_warning_facts']))
        require([source['reference'] for source in facts['sources']] ==
                [ref for ref in expected['input_references'] if ref['technology_role'] != 'QRC'],
                'Source warning facts do not bind the exact selected source files')
    check('frozen_candidate', frozen)

    def process():
        state, _ = reader.load(args.mirror / 'state.json')
        request, _ = reader.load(args.mirror / 'request.json')
        require(execution.get('terminal') is True and execution.get('started') is True
            and execution.get('accepted_before_deadline') is True and execution.get('remaining_owned') == [],
            'Outer native execution is late, unstarted or unresolved')
        clean = {k: v for k, v in execution['native_state'].items()
                 if k not in {'manager_alive_now', 'native_leader_alive_now', 'owned_alive_now'}}
        require(clean == state, 'Fetched state differs from actual outer terminal state')
        require(state.get('status') in {'complete', 'tool_error'} and state.get('returncode') == execution.get('exit_code')
            and state.get('remaining_owned_after_termination') == [], 'Outer owned descendant cleanup is not complete')
        require(state['operation_id'] == request['operation_id'] == manifest['operation_id'] == wrapper['operation_id'] == operation,
                'Operation identities differ')
        require(state['argv'] == request['argv'] == execution['argv'], 'Actual wrapper argv differs')
        require(wrapper['schema'] == 'asap7_candidate_native_execution_v1'
            and wrapper['status'] in {'native_completed_bytes_unchanged', 'native_failed_bytes_unchanged'} and wrapper['native_launches'] == 1
            and wrapper['native_returncode'] == wrapper['wrapper_returncode'] == execution['exit_code']
            and wrapper['direct_child_terminal'] is True, 'Wrapper native termination/identity verification failed')
        require(wrapper['boot_id'] == state['boot_id'] and wrapper['wrapper_pid'] == state['native_process']['pid']
            and str(wrapper['wrapper_birth']) == str(state['native_process']['birth']), 'Wrapper birth/boot does not join outer native process')
        native = wrapper['native_process']
        require(native['pid'] and native['birth'] and native['argv'] == wrapper['argv'] == manifest['native_argv'],
                'Actual Genus child identity/argv missing or changed')
        require(manifest['native_argv'][0] == '/tools/cadence/GENUS/21.16/bin/genus', 'Wrong native executable')
        require(manifest['native_script']['path'] in native['argv'], 'Actual Genus argv omits bound raw probe')
        require(wrapper['started_utc'] <= native['started_utc'] <= native['ended_utc'] <= wrapper['ended_utc'] <= manifest['deadline_utc'] <= request['deadline_utc'],
                'Wrapper/native times exceed original admitted request')
        for key in ('sha256', 'bytes'):
            require(wrapper['manifest'][key] == manifestref[key], 'Actual wrapper manifest differs')
        manifest_name = Path(wrapper['manifest']['path']).name
        require(request['input_text_files'][manifest_name].encode() == Path(args.manifest).read_bytes(), 'Downloaded manifest differs from admitted request bytes')
        wrapper_name = Path(execution['argv'][2]).name
        require(request['input_text_files'][wrapper_name].encode() == (ROOT / 'model_candidate/candidate_native_wrapper.py').read_bytes(),
                'Actual wrapper implementation differs from the selected local implementation')
        observations['established_facts'].append('Actual operation, wrapper/Genus birth identities and terminal owned cleanup are bound')
        require(execution['execution_status'] == 'completed' and execution['exit_code'] == 0,
                'Actual native command failed: ' + str(execution['execution_status']) + ', exit=' + str(execution['exit_code']))
    check('native_execution_and_cleanup', process)

    def input_identity():
        frozen_inputs = expected['input_references']
        refs = manifest['input_refs']
        selected = [r for r in refs if 'technology_role' in r]
        require(selected == frozen_inputs, 'Actual ten technology refs/order differ from source-frozen selection')
        require(manifest['technology_load_order'] == expected['load_order'], 'Actual technology load order differs')
        require(wrapper['before'] == wrapper['after'] and wrapper['before'] is not None,
                'Actual before/after byte identity witnesses differ or are absent')
        verified = wrapper['before']['verified_inputs']
        require(verified == [{k: r[k] for k in ('path', 'sha256', 'bytes')} for r in refs],
                'Actual verified input inventory/bytes differ from native manifest')
        tech = digest({'schema': 'asap7_technology_identity_v1', 'ordered_inputs': [
            {'role': r['technology_role'], 'sha256': r['sha256'], 'bytes': r['bytes']} for r in frozen_inputs]})
        setup = manifest['model_setup']
        require(setup['tool_build'] == plan['tool_build'] and setup['interconnect_mode'] == 'ple'
            and setup['settings'] == expected['setup']['required_effective_settings'], 'Actual setup settings/build differ')
        for key in ('loading_script', 'layer_map'):
            require(setup[key] in refs, 'Setup input omitted from before/after verification')
            require(all(setup[key][k] == plan['candidate_files'][key][k] for k in ('sha256', 'bytes')), 'Frozen setup content differs')
        require(all(manifest['native_script'][k] == plan['candidate_files']['raw_probe'][k] for k in ('sha256', 'bytes')),
                'Actual raw native script differs')
        require(manifest['native_script'] in refs and manifest['runtime_binding'] in refs, 'Probe/runtime binding is not byte verified')
        require(manifest['schema'] == 'asap7_candidate_native_manifest_v2', 'Missing fixture-aware native manifest')
        fixture = manifest['fixture']
        require(fixture['source'] in refs and fixture['top'] == 'closure_ple_tiny'
            and fixture['role'] == 'bounded_model_probe_only', 'Actual tiny fixture missing or changed')
        require(all(fixture['source'][k] == plan['candidate_files']['tiny_source'][k] for k in ('sha256','bytes')),
                'Actual fixture bytes differ from frozen source')
        require(any(all(r.get(k) == plan['candidate_files']['context'][k] for k in ('sha256', 'bytes')) for r in refs), 'Frozen context omitted from native bytes')
        setup_id = digest({'schema': 'asap7_model_setup_identity_v1', 'technology_input_sha256': tech,
            'tool_build': setup['tool_build'], 'interconnect_mode': setup['interconnect_mode'], 'settings': setup['settings'],
            **{key: {k: setup[key][k] for k in ('sha256', 'bytes')} for key in ('loading_script', 'layer_map')}})
        for key, result in (('technology_input_sha256', tech), ('model_setup_sha256', setup_id)):
            require(manifest[key] == wrapper['before'][key] == result, 'Saved identity differs from actual bound projection: ' + key)
            identities[key] = result
        for ref in manifest['identity_modules']:
            local = ROOT / 'src/genus_random' / Path(ref['path']).name
            _, actual = reader.raw(local)
            require(all(actual[key] == ref[key] for key in ('sha256','bytes')),
                    'Executed identity helper differs from the independently loaded implementation')
        observations['established_facts'].append('Before/after verified input inventories are identical and technology/setup identity projections match frozen source bytes')
    check('before_after_input_and_setup_identity', input_identity)

    raw = None; globals_ = {}; layers = {}; ple = {}
    try:
        raw, _ = reader.raw(args.mirror / 'candidate_readbacks.tsv')
        try:
            globals_, layers = parse_readbacks(raw.decode())
        except ValueError as error:
            issue('contradiction_or_missing', 'raw_getter_coverage', str(error))
            # Diagnostic salvage only: failures remain in findings, so this path
            # cannot produce valid_for_repeat. Keep actual successful rows visible.
            recovered = {}; failed = []
            for line in raw.decode().splitlines()[1:]:
                fields = line.split('\t')
                if len(fields) != 3: continue
                if fields[0] in recovered:
                    failed.append({'name': fields[0], 'reason': 'duplicate row'}); continue
                value = unescape(fields[2])
                if fields[1] != '0':
                    failed.append({'name': fields[0], 'code': fields[1], 'value': value}); continue
                recovered[fields[0]] = value
            globals_ = {key: value for key, value in recovered.items() if not key.startswith('layer/')}
            for obj in globals_.get('layers', '').split():
                keys = [f'layer/{obj}/{attr}' for attr in ATTRS]
                if all(key in recovered for key in keys):
                    row = {attr: recovered[f'layer/{obj}/{attr}'] for attr in ATTRS}
                    layers[row['name']] = row
            observations['failed_raw_getters'] = failed
        observations['raw_layer_inventory'] = list(layers)
        observations['actual_layer_getters'] = layers
    except (ValueError, OSError) as error: issue('contradiction_or_missing', 'raw_getter_coverage', str(error))
    try:
        ple_raw, _ = reader.raw(args.mirror / 'current_ple.rpt')
        ple = parse_native_ple_rc(ple_raw.decode())
        observations['PLE_observations'] = ple
    except (ValueError, OSError) as error: issue('contradiction_or_missing', 'native_PLE', str(error))
    def settings():
        require(globals_['tool_version'] == plan['tool_build'] and number(globals_['max_cpus']) == 8, 'Native build/CPU setting differs')
        for key, value in expected['setup']['required_effective_settings'].items():
            require(number(globals_[key]) == number(value) if key.startswith('scale_of_') else globals_[key] == value,
                    'Native effective setting differs: ' + key)
        inputs = expected['input_references']
        # Selected course paths contain no Tcl-special characters; unsupported syntax fails closed.
        require(globals_['library'].split() == [x['path'] for x in inputs[:5]], 'Native library list/order differs')
        require(globals_['lef_library'].split() == [x['path'] for x in inputs[5:9]], 'Native LEF list/order differs')
        require(globals_['qrc_tech_file'] == inputs[9]['path'], 'Native QRC path differs')
        require(globals_['extract_rc_lef_tech_file_map'] == manifest['model_setup']['layer_map']['path'], 'Native map attribute differs')
        require(globals_['fixture_source'] == manifest['fixture']['source']['path'] and
                globals_['fixture_top'] == manifest['fixture']['top'] and
                globals_['current_design'].split(':')[-1] == manifest['fixture']['top'], 'Bound fixture is not actual current design')
    check('native_settings_and_selected_paths', settings)
    def geometry():
        require(set(layers) == set(expected['inventory']['expected_LEF_routing']), 'Complete native routing inventory differs, including Pad')
        for want in expected['routing_layers']:
            name = want['lef_layer']; row = layers[name]
            require(row['type'] == 'routing' and row['direction'] == want['direction'], 'Role/direction differs: ' + name)
            require(number(row['width']) == number(want['width_um']), 'Source width differs: ' + name)
            require((number(row['pitch_x']), number(row['pitch_y'])) == (number(want['pitch_x_um']), number(want['pitch_y_um'])), 'Source x/y pitch differs: ' + name)
            number(row['pitch'])  # Preserve raw scalar, do not let it replace either axis.
            require(row['used'] in {'true', 'false'}, 'Unknown native used flag: ' + name)
            number(row['utilization'])
        observations['established_facts'].append('All ten actual routing-layer widths/directions and both pitch axes match the frozen source geometry, including M2 anisotropy and Pad')
    check('source_geometry_and_full_axes', geometry)
    def associations():
        require(all(layers['M'+str(i)]['cap_table_name'] == 'M'+str(i) for i in range(1, 10)),
                'At least one actual M1-M9 cap_table_name is shifted or absent')
        observations['established_facts'].append('Actual M1-M9 cap_table_name getters are identity mapped; no M1-to-LISD shift is observed')
        pad = layers['Pad']
        observations['Pad_actual_association'] = {key: pad[key] for key in ('cap_table_name', 'used', 'utilization')}
        require(pad['cap_table_name'] in {'', 'no_value', 'none'} and pad['used'] == 'false',
                'Pad no-conductor/unused getter state is not established')
        observations['established_facts'].append('Pad has no actual cap-table assignment and used=false; its utilization getter is retained separately, not inferred to be participation')
    check('actual_mapping_getters_separate_from_PLE', associations)
    def mapping():
        observations['source_native_model'] = validate_source_native_layers(layers, ple, expected)
        observations['Pad_disposition'] = 'Full source geometry retained; actual cap_table_name absent and used=false; utilization preserved independently; no fabricated RC'
        observations['LISD_disposition'] = 'Explicitly dropped native row retained' if 'LISD' in ple else 'Absent from complete actual native PLE and design routing inventory'
        observations['qualification_representation'] = 'sha256_raw_model_qualification_v1: explicit source semantics, load and tiny required'
    check('metal_identity_Pad_none_LISD_disposition', mapping)
    def site():
        observations['site'] = validate_source_native_site(globals_, expected['site'])
        observations['PLE_metadata'] = parse_raw_ple_metadata(ple_raw.decode(), layers,
            tool_build=plan['tool_build'], top=manifest['fixture']['top'])
    check('actual_source_site', site)
    def diagnostics():
        logs = [args.mirror / 'stdout.log', args.mirror / 'stderr.log']
        logs += [p for p in sorted(args.mirror.glob('genus.log*')) if p.is_file()]
        require(len(logs) <= 12, 'Unexpected diagnostic log inventory')
        texts = []
        for path in logs:
            text, _ = reader.raw(path); texts.append(text.decode('utf-8', errors='strict'))
        combined = '\n'.join(texts)
        message_lines = [line for line in combined.splitlines()
            if re.match(r'^\s*(?:Info|INFO|Warning|WARNING|Error|ERROR|Fatal|FATAL)\s*:', line)]
        codes = sorted(set(re.findall(r'\b[A-Z][A-Z0-9_]{1,12}-\d+\b', '\n'.join(message_lines))))
        observations['diagnostic_codes'] = codes
        suspicious = [line[:500] for line in combined.splitlines() if re.match(r'^\s*(?:Warning|WARNING|Error|ERROR|Fatal|FATAL)\s*[:(]', line)]
        observations['warning_error_lines'] = suspicious
        observations['informational_message_lines'] = [line[:500] for line in message_lines if re.match(r'^\s*(?:Info|INFO)\s*:', line)]
        facts = json.loads(reader.bound(expected['source_warning_facts']))
        supplemental, supplemental_ref = reader.load(ROOT / 'model_candidate/predeclared_plan/sources/r7_pad_semantics.json')
        for reference in supplemental['evidence']: reader.bound(reference)
        facts['semantic_interpretation'] = supplemental
        if operation == 'r7_model_tiny_001':
            cpi_docs, cpi_ref = reader.load(ROOT/'model_candidate/input_binding_r7/cpi506_docs.json')
            command_docs, command_ref = reader.load(ROOT/'model_candidate/input_binding_r7/cpi_command_docs.json')
            command_text='\n'.join(reader.bound(plan['candidate_files'][name]).decode()
                for name in ('raw_probe','loading_script','tiny_source'))
            mapped, _ = reader.raw(args.mirror/'tiny_final.v')
            context={'stage':'tiny_qualification',
                'power_intent_inputs':[ref['path'] for ref in manifest['input_refs'] if Path(ref['path']).suffix.lower() in {'.upf','.cpf'}],
                'explicit_power_intent_commands':bool(re.search(r'\b(?:read_power_intent|commit_power_intent|read_upf|read_cpf|create_power_domain)\b',command_text)),
                'mapped_output_present':b'module closure_ple_tiny' in mapped and b'_ASAP7_75t_L' in mapped,
                'installed_message_confirmed':"Command 'commit_power_intent' cannot proceed as there is no power intent loaded." in json.dumps(cpi_docs),
                'installed_command_confirmed':'commit_power_intent' in json.dumps(command_docs) and 'advanced_lps.html' in json.dumps(command_docs),
                'evidence':[cpi_ref,command_ref]}
            facts['tiny_power_intent_context']=context
            observations['tiny_power_intent_context']=context
        observations['warning_dispositions'] = disposition_source_warnings(combined, facts, layers, ple)
        observations['source_semantic_interpretation'] = supplemental_ref
        libcells = {cell for source in facts['sources'] for cell in source.get('cells',[])}
        macros = {cell for source in facts['sources'] for cell in source.get('macros',[])}
        require(set(observations['warning_dispositions']['observed_missing_Liberty_cells']) == macros-libcells,
                'Physical-cell diagnostic coverage is incomplete')
        routing = next(source['routing_parameters'] for source in facts['sources'] if source['reference']['technology_role']=='technology_LEF')
        missing = {(name,field) for name,fields in routing.items() for field in ('EDGECAPACITANCE','CPERSQDIST','RPERSQ') if not fields[field]}
        require({tuple(row) for row in observations['warning_dispositions']['observed_missing_wire_parameters']} == missing,
                'Source missing-wire diagnostic coverage is incomplete')
        require(plan['tool_build'] in combined and combined.count('CANDIDATE_RAW_COMPLETE_NOT_QUALIFICATION') >= 1,
                'Native build/raw completion absent from actual logs')
        marker, _ = reader.raw(args.mirror / 'raw_complete.txt')
        require(marker.decode().strip() == 'RAW_OBSERVATION_COMPLETE_NOT_QUALIFICATION', 'Raw completion marker differs')
    check('all_native_diagnostics_and_raw_completion', diagnostics)
    def tiny():
        stdout, _ = reader.raw(args.mirror / 'stdout.log')
        stage = 'tiny_qualification' if operation == 'r7_model_tiny_001' else ('first_load' if operation == 'r7_model_load_001' else 'repeat_stability')
        require('CANDIDATE_STAGE '+stage in stdout.decode(), 'Native invocation stage differs from operation role')
        observations['native_stage'] = stage
        if stage != 'tiny_qualification': return
        before, _ = reader.raw(args.mirror / 'pre_synthesis_ple.rpt')
        require(parse_native_ple_rc(before.decode()) == ple, 'Tiny synthesis changed actual native RC')
        for name in ('tiny_area.rpt','tiny_timing.rpt','tiny_final.v','tiny_final.sdc'):
            content, _ = reader.raw(args.mirror / name)
            require(bool(content.strip()), 'Tiny synthesis artifact empty: '+name)
        netlist = (args.mirror / 'tiny_final.v').read_text()
        require(re.search(r'\bmodule\s+closure_ple_tiny\b', netlist) and '_ASAP7_75t_L' in netlist,
                'Actual tiny synthesis has no mapped selected-library implementation')
        facts=json.loads(reader.bound(expected['source_warning_facts']))
        allowed={cell for source in facts['sources'] for cell in source.get('cells',[])}
        instances=re.findall(r'(?m)^\s*([A-Za-z_][\w$]*)\s+(?:\\\S+|[\w$]+)\s*\(',netlist)
        instances=[cell for cell in instances if cell!='module']
        require(bool(instances) and set(instances)<=allowed, 'Tiny netlist includes unselected/unmapped cells')
        area=(args.mirror/'tiny_area.rpt').read_text()
        totals=re.findall(r'(?m)^\s*closure_ple_tiny\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$',area)
        require(len(totals)==1 and int(totals[0][0])==len(instances), 'Tiny reported cell count differs from actual mapped netlist')
        observations['tiny_mapped_cell_count']=len(instances)
        observations['tiny_cell_types']=sorted(set(instances))
    check('actual_fixture_stage_and_tiny_synthesis', tiny)
    def previous_consistency():
        if operation == 'r7_model_load_001': return
        from types import SimpleNamespace
        prior = 'r7_model_load_001' if operation == 'r7_model_load_002' else 'r7_model_load_002'
        mirror = ROOT / 'runs/remote' / prior
        previous = evaluate(SimpleNamespace(mirror=mirror,
            execution=ROOT/'runs/remote_control'/prior/'execution.json',
            wrapper_receipt=mirror/'candidate_execution.json',manifest=mirror/'native_manifest.json',
            plan=args.plan,expectations=args.expectations,deadline_utc=reader.deadline))
        require(not previous['findings'], 'Preceding actual probe does not validate: '+str(previous['findings']))
        for key in ('technology_input_sha256','model_setup_sha256'):
            require(previous[key] == identities[key], 'Independent probe identity differs: '+key)
        for key in ('source_native_model','site','PLE_metadata'):
            require(previous['observations'][key] == observations[key], 'Independent successful probe observation differs: '+key)
        reader.references.extend(previous['read_evidence'])
        observations['independent_preceding_probe']={'operation_id':prior,'execution':previous['execution'],
            'status':previous['status'],'consistent_full_model_geometry_site_and_PLE_metadata':True}
    check('independent_successful_probe_consistency', previous_consistency)
    valid_status = {'r7_model_load_001':'valid_for_repeat','r7_model_load_002':'valid_for_tiny','r7_model_tiny_001':'valid_tiny'}
    return {'schema': 'r7_raw_probe_diagnostic_v1', 'status': valid_status.get(operation) if not findings else 'diagnostic_unresolved_or_invalid',
        'purpose': 'repeat_stability_or_documented_invocation_repair', 'operation_id': operation, 'execution': executionref,
        'candidate_plan_sha256': planref['sha256'], **identities, 'findings': findings, 'observations': observations,
        'native_qualification': 'not_established', 'qualified': False, 'independent_numeric_RC_calibration': False,
        'full_v4_representation': plan['qualification_plan']['status'],
        'repeat_limit': 'Same source/setup only within predeclared budget; complete load+tiny receipt required before B3',
        'read_evidence': reader.references, 'wrapper_receipt': wrapperref,
        'evaluated_utc': datetime.now().astimezone().isoformat()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mirror', required=True, type=Path)
    parser.add_argument('--execution', required=True, type=Path)
    parser.add_argument('--wrapper-receipt', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--plan', type=Path, default=Path(__file__).with_name('native_plan.json'))
    parser.add_argument('--expectations', type=Path, default=Path(__file__).with_name('source_expectations.json'))
    parser.add_argument('--deadline-utc', type=float)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    try: result = evaluate(args)
    except Exception as error:
        result = {'schema': 'r7_raw_probe_diagnostic_v1', 'status': 'diagnostic_unresolved_or_invalid',
            'findings': [{'kind': 'missing_or_unreadable', 'check': 'evaluation_inputs', 'detail': str(error)}],
            'native_qualification': 'not_established', 'qualified': False}
    text = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    if args.out:
        with args.out.open('x', encoding='utf-8') as stream: stream.write(text)
    else: print(text, end='')
    return 0 if result['status'] in {'valid_for_repeat','valid_for_tiny','valid_tiny'} else 2


if __name__ == '__main__':
    raise SystemExit(main())
