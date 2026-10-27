"""Claim-driven closure export and offline verification. Never starts EDA.

Historical receipts stay byte-identical. Old source paths resolve to C0 source
snapshots; explicit external roots are the only way to supply technology.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import time
import secrets
import zipfile

from .ledger import atomic_json
from .closure_status import derive_status, derive_selection

REPAIR = 'repair/closure_20261024_r1'
MANIFEST = 'evidence_manifest.json'
INVALIDS = {'seed_11_random_09', 'seed_29_random_02', 'seed_29_random_06', 'seed_47_random_01'}
_VERIFIED_CACHE = {}


def implementation_identity():
    base = Path(__file__).parent
    return {name: sha(base / name) for name in ('closure_export.py', 'closure_status.py', 'metrics.py',
        'preservation.py', 'preservation_merge.py', 'functional.py', 'technology.py', 'ledger.py',
        'contracts.py', 'packaging.py', 'closure_budget.py')}


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''): digest.update(block)
    return digest.hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def relative(value):
    value = str(value).replace('\\', '/')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or not path.parts or ':' in path.parts[0]:
        raise ValueError('Unsafe artifact-relative path: ' + value)
    return path.as_posix()


def _field(value, name):
    for part in name.split('.'):
        value = value[part]
    return value


class Resolver:
    def __init__(self, root, manifest, technology_root=None):
        self.root = Path(root).resolve(); self.manifest = manifest
        self.technology_root = Path(technology_root).resolve() if technology_root else None
        self.entries = {row['path']: row for row in manifest['entries']}
        self.aliases = manifest.get('original_path_prefixes', [])
        self.sources = manifest.get('historical_source_path_map', {})
        self.runtime = manifest.get('runtime_path_map', {})
        self.hashes = {}
        self._mapping_cache = None

    def key(self, value):
        original = str(value); value = original.replace('\\', '/')
        historical = False
        runtime = {key.replace('\\', '/'): target for key, target in self.runtime.items()}
        if value in runtime: return relative(runtime[value])
        own = str(self.root).replace('\\', '/').rstrip('/')
        if value == own or value.startswith(own + '/'):
            value = value[len(own):].lstrip('/')
        else:
            matched = False
            for prefix in sorted(self.aliases, key=len, reverse=True):
                prefix = prefix.replace('\\', '/').rstrip('/')
                if value == prefix or value.startswith(prefix + '/'):
                    value = value[len(prefix):].lstrip('/'); matched = True; historical = True; break
            if not matched and (value.startswith('/') or re.match(r'^[A-Za-z]:', value)):
                raise ValueError('Undeclared absolute provenance path: ' + original)
        if value.startswith('operations/'): value = 'runs/remote/' + value[len('operations/'):]
        if historical: value = self.sources.get(value, value)
        return relative(value)

    def path(self, value):
        key = self.key(value)
        row = self.entries.get(key)
        if row is None: raise ValueError('Dependency not declared in manifest: ' + key)
        if row.get('status') == 'external_dependency':
            if self.technology_root is None: raise FileNotFoundError('Prepare --technology-root for ' + key)
            path = self.technology_root / relative(row['external_relative_path'])
        else:
            path = self.root / key
        path = path.resolve()
        base = self.technology_root if row.get('status') == 'external_dependency' else self.root
        if not path.is_relative_to(base): raise ValueError('Resolved dependency escapes its declared root')
        return path

    def check(self, reference):
        key = self.key(reference['path']); path = self.path(reference['path'])
        if not path.is_file(): raise FileNotFoundError(key)
        stat = path.stat(); cache = (str(path), stat.st_size, stat.st_mtime_ns)
        actual = self.hashes.setdefault(cache, sha(path)) if cache not in self.hashes else self.hashes[cache]
        expected = self.entries[key].get('sha256')
        if not expected or actual != expected or actual != reference['sha256']:
            raise ValueError('Dependency hash/binding mismatch: ' + key)
        return path

    def mappings(self):
        if self._mapping_cache is not None: return self._mapping_cache
        result = {}
        for prefix in self.aliases:
            result[prefix] = str(self.root)
            result[prefix.rstrip('/\\') + '/operations'] = str(self.root / 'runs/remote')
        for key, row in self.entries.items():
            try: path = str(self.path(key))
            except FileNotFoundError: continue
            result[str(self.root / key)] = path
            for prefix in self.aliases:
                result[prefix.rstrip('/\\') + '/' + key] = path
                if key.startswith('runs/remote/'):
                    result[prefix.rstrip('/\\') + '/operations/' + key[len('runs/remote/'):]] = path
        for old, target in self.sources.items():
            path = str(self.path(target))
            for prefix in self.aliases: result[prefix.rstrip('/\\') + '/' + old] = path
        for old, target in self.runtime.items(): result[old] = str(self.path(target))
        self._mapping_cache = result
        return result


def _local_provenance(value):
    if os.name == 'nt' and re.match(r'^/mnt/[a-zA-Z]/', value):
        return Path(value[5].upper() + ':/' + value[7:])
    return Path(value)


def collect_dependencies(root, inventory_path=None, claim_requirements_path=None, *, claim_ids=None):
    root = Path(root).resolve(); repair = root / REPAIR
    inventory = load(inventory_path or repair / 'evidence_inventory.json')
    deps = load(claim_requirements_path or repair / 'assessments/historical_dependencies.json')
    claims = [row for row in deps['claims'] if claim_ids is None or row['claim_id'] in claim_ids]
    wanted = {path for row in claims for path in row['required_paths']}
    entries = {}
    source_map = dict(deps['historical_source_path_map'])
    mutable_overlay = repair / 'assessments/historical_mutable_paths_C2.json'
    overlay = load(mutable_overlay) if mutable_overlay.is_file() else {}
    source_map.update(overlay.get('historical_path_map', {}))
    def add(path, *, expected=None, status='present_verified', provenance=None, external=False, claim='closure_implementation'):
        key = relative(path)
        if external:
            digest = expected
            size = None
        else:
            file = root / key
            if not file.is_file():
                entries[key] = {'path': key, 'sha256': expected, 'status': 'missing', 'required': True, 'claim_ids': [claim]}
                return
            digest = sha(file); size = file.stat().st_size
            if expected and digest != expected: status = 'contradiction'
        row = {'evidence_id': key, 'path': key, 'sha256': digest, 'bytes': size, 'status': status,
               'required': True, 'claim_ids': [claim], 'provenance': provenance}
        if external:
            row['external_dependency_id'] = 'tutorial_asap7'; row['external_relative_path'] = key.removeprefix('vendor/tutorial_genus/')
        if key in entries:
            row['claim_ids'] = sorted(set(entries[key]['claim_ids'] + [claim]))
        entries[key] = row
    for item in inventory['entries']:
        original = item['path']; target = source_map.get(original, original)
        if claim_ids is not None and original not in wanted and target not in wanted: continue
        add(target, expected=item.get('sha256'), status=item['status'], provenance=item.get('original_path'),
            external=item['status'] == 'external_dependency', claim=','.join(item.get('claim_ids', [])) or 'historical')
    for original in overlay.get('historical_path_map', {}):
        add(original, claim='current_runtime_pointer_separate_from_historical_dependency')
    # Open-source functional runtime bytes are exact declared replay inputs.
    # They live in a C2 overlay, never the C0 inventory or old receipts.
    runtime_map = {}
    for reference in deps.get('external_dependencies', []):
        origin = reference.get('path_provenance', '')
        if 'verilator' not in origin.lower() or not reference.get('sha256'): continue
        source = _local_provenance(origin)
        key = REPAIR + '/external/functional_tools/' + reference['sha256'][:16] + '/' + source.name
        destination = root / key
        if source.is_file() and sha(source) == reference['sha256']:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.exists(): shutil.copy2(source, destination)
            runtime_map[origin] = key
            add(key, expected=reference['sha256'], status='recovered_verified', provenance=origin, claim='historical_functional_inputs')
            if source.parent.name in {'bin', 'include'}:
                for name in ('LICENSE', 'COPYING', 'LICENSE.spdx'):
                    license_file = source.parent.parent / name
                    if license_file.is_file():
                        license_key = REPAIR + '/external/functional_tools/licenses/' + name
                        destination = root / license_key; destination.parent.mkdir(parents=True, exist_ok=True)
                        if not destination.exists(): shutil.copy2(license_file, destination)
                        add(license_key, provenance=str(license_file), claim='open_source_runtime_license')
        else:
            runtime_map[origin] = key
            add(key, expected=reference['sha256'], status='missing', provenance=origin, claim='historical_functional_inputs')
    # Explicit public implementation/evidence roots; evidence importance never
    # depends on a suffix. Avoid the output directory and active publication.
    for name in ('src', 'flow', 'tools', 'tests', 'verification', 'config', 'docs'):
        for path in (root / name).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and not any(p.startswith('.tmp') for p in path.parts):
                add(path.relative_to(root).as_posix())
    for name in ('assessments', 'qualification', 'taskpack', 'tests', 'external', 'docs', 'results', 'diff'):
        for path in (repair / name).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                add(path.relative_to(root).as_posix(), claim='closure_evidence')
    for name in ('envelope.json', 'ledger.jsonl', 'evidence_inventory.json', 'parent.json'):
        add(REPAIR + '/' + name, claim='closure_budget_and_history')
    for name in ('AGENTS.md', 'CLOSURE_README.md', 'README_ZH.md', 'README.md', 'run.sh', 'CODEX_TASK.md', 'MIGRATION.md',
                 'baseline_receipt.json', 'experiment.lock.json', 'search_plan.lock.json'):
        if (root / name).is_file(): add(name, claim='closure_execution_documentation')
    technology = load(repair / 'qualification/technology_qualification.json')
    for operation in technology.get('attempt_statuses', []):
        for parent in ('runs/remote', 'runs/remote_control'):
            for file in (root / parent / operation['operation_id']).rglob('*'):
                if file.is_file() and not any(part.endswith('.db') for part in file.parts):
                    add(file.relative_to(root).as_posix(), claim='current_physical_model_qualification')
    checks = []
    for trial in deps['trial_dependencies']:
        key = 'results/trials/' + trial['run_id'] + '.json'
        if key in entries:
            checks.append({'kind': 'trial', 'path': key, 'historical_eligible': trial.get('eligible') is True,
                           'recovery_required': trial['run_id'] in INVALIDS})
    baseline = load(root / 'baseline_receipt.json')
    for index in range(len(baseline['references'])):
        checks.append({'kind': 'reference', 'container': 'baseline_receipt.json', 'index': index})
    for seed in (11, 29, 47):
        checks.append({'kind': 'proof', 'container': f'results/seeds/{seed}.json', 'field': 'proof_replay'})
    for path in sorted(entries):
        if path.endswith('/preservation.json') and entries[path]['status'] != 'external_dependency':
            receipt = load(root / path)
            if receipt.get('binding', {}).get('role') == 'negative_control':
                checks.append({'kind': 'proof_file', 'path': path})
    for directory in ('runs/functional_001', 'runs/final_functional_47'):
        for role in ('positive', 'negative'):
            key = directory + '/' + role + '/receipt.json'
            if key in entries: checks.append({'kind': 'functional', 'path': key})
    manifest = {'schema': 'closure_evidence_manifest_v1', 'created_utc': time.time(),
        'parent': load(repair / 'envelope.json')['parent'], 'entries': sorted(entries.values(), key=lambda row: row['path']),
        'claims': claims, 'historical_source_path_map': source_map,
        'original_path_prefixes': deps['original_path_prefixes'], 'runtime_path_map': runtime_map,
        'native_checks': checks, 'repair_root': REPAIR, 'required_scientific_phases': ['C0', 'C1', 'C2', 'C3'],
        'manifest_lists_own_hash': False, 'future_publication_dependencies_required': False}
    return manifest


def stage_payload(root, manifest, staging_dir):
    root, staging = Path(root).resolve(), Path(staging_dir).resolve()
    if staging.exists() and any(staging.iterdir()): raise ValueError('Use a new empty payload staging directory')
    staging.mkdir(parents=True, exist_ok=True)
    for row in manifest['entries']:
        if row['status'] in {'external_dependency', 'missing'}: continue
        key = relative(row['path'])
        if key.rsplit('/', 1)[-1] in {'publication_ledger.jsonl', 'publication.json'}:
            raise ValueError('Publication layer cannot be embedded in scientific payload')
        source = root / key
        target = staging / key; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    atomic_json(staging / MANIFEST, manifest)
    return {'staging': str(staging), 'manifest': str(staging / MANIFEST), 'manifest_sha256': sha(staging / MANIFEST)}


def prepare_export(root, staging_dir, *, inventory_path=None, claim_requirements_path=None, claim_ids=None):
    manifest = collect_dependencies(root, inventory_path, claim_requirements_path, claim_ids=claim_ids)
    write_repaired_selections(root, manifest)
    manifest = collect_dependencies(root, inventory_path, claim_requirements_path, claim_ids=claim_ids)
    return stage_payload(root, manifest, staging_dir)


def write_repaired_selections(root, manifest, technology_root=None):
    """Materialize bound certification separately; never rewrite historical best."""
    root = Path(root).resolve()
    resolver = Resolver(root, manifest, technology_root or root / 'vendor/tutorial_genus')
    technology = load(resolver.path(REPAIR + '/qualification/technology_qualification.json'))
    selections = []
    for seed in (11, 29, 47):
        state_key = f'results/seeds/{seed}.json'; state = load(resolver.path(state_key))
        if state.get('confirmed') is not True: raise ValueError('Selected seed is not confirmed: ' + str(seed))
        key = 'results/trials/' + state['selected_run_id'] + '.json'
        trial = load(resolver.path(key)); actual = _trial_check(trial, resolver, required=True)
        replay = _proof_check(state['proof_replay'], resolver)
        if replay['artifact_sha256'] != actual['artifact_sha256']:
            raise ValueError('Selected replay does not bind the exact winning netlist')
        if (actual['area'] != trial['measurement']['mapped_standard_cell_area']
                or actual['worst_setup_slack_s'] != trial['measurement']['worst_setup_slack_s']):
            raise ValueError('Historical selected metrics differ from actual native reparse')
        bound = {'path': key, 'sha256': manifest_entry(manifest, key)['sha256']}
        selection = derive_selection(trial, {**bound, 'field': 'preservation'},
            model_id=technology.get('physical_model_id'), experiment_id=trial['experiment_hash'],
            historical_receipt_ref=bound)
        selection.update(seed=seed, original_replay={'path': state_key,
            'sha256': manifest_entry(manifest, state_key)['sha256'], 'field': 'proof_replay'},
            physical_model_qualification=technology.get('status', 'unknown'),
            overall_study_qualified=False)
        selections.append(selection)
    output = root / REPAIR / 'results'; output.mkdir(parents=True, exist_ok=True)
    atomic_json(output / 'certified_selections.json', {'schema': 'closure_certified_selections_v1',
        'selections': selections, 'historical_results_unchanged': True})
    best = min(selections, key=lambda value: (value['measurement']['mapped_standard_cell_area'], value['seed']))
    atomic_json(output / 'best.json', best)
    return {'selections': str(output / 'certified_selections.json'), 'best': str(output / 'best.json')}


def manifest_entry(manifest, key):
    return next(row for row in manifest['entries'] if row['path'] == key)


def _proof_check(receipt, resolver):
    binding = receipt['binding']; mappings = resolver.mappings()
    assumptions = binding['semantics']
    for name, wanted in (('input_constraints', []), ('reset_case_analysis', False), ('seq_constant_x_to', False),
                         ('undriven_to_zero', False), ('functional_blackboxes', False), ('hierarchical_cuts', False)):
        if assumptions.get(name) != wanted: raise ValueError('Weakened proof assumption: ' + name)
    for reference in [*binding['golden_sources'], *binding['libraries'], binding['netlist'],
                      binding['template'], binding['implementation'], binding['dofile']]: resolver.check(reference)
    log = resolver.check(receipt['log'])
    execution = deepcopy(receipt.get('execution') or {})
    directory = execution.get('output_dir')
    if directory:
        try:
            command = resolver.path(str(directory).rstrip('/\\') + '/actual_command.json')
        except (FileNotFoundError, KeyError, ValueError): command = None
        if command is not None:
            actual_command = load(command)['argv']
            if actual_command != binding['argv']: raise ValueError('Actual LEC child argv differs from binding')
            execution['argv'] = actual_command
    if execution.get('argv') != binding['argv']: raise ValueError('Proof has no exact actual native command')
    from .preservation import _quote
    original_out = str(binding['dofile']['path']).replace('\\', '/').rsplit('/', 1)[0]
    expected = resolver.check(binding['template']).read_text()
    substitutions = {'@NATIVE_LOG@': _quote(original_out + '/conformal.log'), '@TOP@': _quote(binding['top']),
        '@READ_LIBRARIES@': 'read_library ' + ' '.join(_quote(ref['path']) for ref in binding['libraries']) + ' -liberty -both',
        '@READ_GOLDEN@': 'read_design ' + ' '.join(_quote(ref['path']) for ref in binding['golden_sources']) + ' -sv09 -noelaborate -Golden',
        '@READ_REVISED@': 'read_design ' + _quote(binding['netlist']['path']) + ' -verilog95 -noelaborate -Revised',
        '@GOLDEN_EXPORT@': _quote(binding['generated_evidence']['golden_export']),
        '@REVISED_EXPORT@': _quote(binding['generated_evidence']['revised_export'])}
    for key, value in substitutions.items(): expected = expected.replace(key, value)
    if expected != resolver.check(binding['dofile']).read_text(): raise ValueError('Executed dofile is not the exact bound generation')
    if binding['top'] == 'sha256':
        from .preservation_merge import parse_receipt
    else:
        from .preservation import parse_receipt
    actual = parse_receipt(log, binding, execution, path_mappings=mappings)
    if actual.get('evidence_status') != 'valid': raise ValueError('Native proof reparse failed: ' + str(actual.get('diagnostics')))
    if actual.get('qualified') is not True or actual.get('preservation_status') != 'pass':
        if binding.get('role') != 'negative_control' or actual.get('preservation_status') != 'mismatch':
            raise ValueError('Required artifact proof did not pass')
    return actual


def _trial_check(raw, resolver, *, required=False, recovery_required=False):
    from .metrics import parse_native_run, _tcl_paths
    stored = raw.get('measurement')
    if not stored and recovery_required:
        overlay = load(resolver.path(REPAIR + '/assessments/' + raw['run_id'] + '.json'))
        stored = overlay['measurement']
    if not stored:
        if required or recovery_required: raise ValueError('Required native measurement is missing')
        return {'run_id': raw.get('run_id'), 'status': 'preserved_historical_invalid', 'historical_eligible_unchanged': True}
    directory = resolver.path(stored['native_evidence']['directory'] + '/scalars.tsv').parent
    scalars = stored['native_evidence']['scalars']
    loaded = _tcl_paths(scalars['ordered_sources']) + _tcl_paths(scalars['loaded_libraries']) + _tcl_paths(scalars['loaded_lefs']) + _tcl_paths(scalars['loaded_qrc'])
    inputs = [{'path': path, 'sha256': resolver.entries[resolver.key(path)]['sha256']} for path in loaded]
    expected = {'top': stored['top'], 'configuration': raw.get('configuration', stored['configuration']),
        'period_s': float(scalars['clock_period']) * 1e-12, 'output_load_F': float(scalars['nominal_output_load_F']),
        'ordered_sources': _tcl_paths(scalars['ordered_sources']), 'input_bindings': inputs,
        'artifact_sha256': stored['artifacts']['netlist']['sha256']}
    actual = parse_native_run(directory, expected_identity=expected,
        library_paths=[resolver.path(path) for path in _tcl_paths(scalars['loaded_libraries'])],
        lef_paths=[resolver.path(path) for path in _tcl_paths(scalars['loaded_lefs'])], path_mappings=resolver.mappings())
    proof = None
    if required:
        proof = _proof_check(raw['preservation'], resolver)
        if proof['artifact_sha256'] != actual['artifacts']['netlist']['sha256']:
            raise ValueError('Actual proof does not bind the measured exact netlist')
        if actual.get('ppa_feasible') is not True: raise ValueError('Originally eligible trial no longer has valid feasible PPA')
    return {'run_id': raw['run_id'], 'status': 'valid_feasible' if actual.get('ppa_feasible') else 'valid_infeasible',
        'area': actual['mapped_standard_cell_area'], 'worst_setup_slack_s': actual['worst_setup_slack_s'],
        'max_transition_violations': actual['max_transition_violations'], 'historical_eligible_unchanged': True,
        'artifact_sha256': actual['artifacts']['netlist']['sha256'], 'proof_status': (proof or {}).get('preservation_status', 'not_required')}


def _closed_ledger(path, required_phases=None):
    phases = {}; errors = []
    for line in path.read_text(encoding='utf-8').splitlines():
        row = json.loads(line); batch = [row.get('finished'), row.get('started')] if row.get('event') == 'phase_transition' else [row]
        for event in batch:
            if not event: continue
            kind = event.get('event'); key = event.get('phase_id', event.get('session_id'))
            if kind == 'phase_started':
                if key in phases: errors.append('reopened ' + str(key))
                start = event.get('started_utc'); deadline = event.get('original_deadline_utc', event.get('deadline_utc'))
                allowance = event.get('allowance_s')
                if (not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
                            for value in (start, deadline, allowance)) or allowance <= 0 or abs(deadline-start-allowance) > 1e-5):
                    errors.append('invalid original phase interval ' + str(key))
                phases[key] = event
            elif kind == 'phase_finished':
                if key not in phases or 'ended_utc' in phases[key]: errors.append('unmatched terminal ' + str(key))
                else:
                    if event['ended_utc'] < phases[key]['started_utc']: errors.append('negative phase interval')
                    phases[key] = {**phases[key], **event}
                    phase = phases[key]
                    measured = event.get('measured_elapsed_s', event['ended_utc'] - phase['started_utc'])
                    reserve = event.get('conservative_tail_charge_s', 0)
                    charge = event.get('charged_s', measured)
                    if (not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
                                for value in (measured, reserve, charge)) or min(measured, reserve, charge) < 0
                            or abs(measured-(event['ended_utc']-phase['started_utc'])) > 1e-5
                            or charge != measured+reserve or charge > phase['allowance_s']
                            or event.get('status') == 'active'):
                        errors.append('invalid phase cost or undisclosed overrun ' + str(key))
                    phase['verified_charge_s'] = charge
    if required_phases and not set(required_phases) <= set(phases): errors.append('required scientific phases missing')
    if not phases or any('ended_utc' not in row for row in phases.values()): errors.append('ledger is not terminal')
    return {'status': 'closed_verified' if not errors else 'unknown', 'errors': errors, 'phases': phases}


def _envelope_check(envelope, scientific, publication=None):
    phases = dict(scientific.get('phases', {}))
    if publication:
        if set(phases) & set(publication.get('phases', {})): return False
        phases.update(publication.get('phases', {}))
    allocated = envelope.get('phase_allocations_s', {})
    if any(key not in allocated or row.get('allowance_s') != allocated[key] for key, row in phases.items()): return False
    repair = sum(row.get('verified_charge_s', 0) for key, row in phases.items() if key.startswith('C'))
    campaign = sum(row.get('verified_charge_s', 0) for key, row in phases.items() if not key.startswith('C'))
    return (repair <= envelope.get('repair_cap_s', 0) and campaign <= envelope.get('conditional_campaign_cap_s', 0)
            and repair+campaign <= envelope.get('total_cap_s', 0))


def _payload_report(root, manifest, technology_root, *, semantic=True):
    resolver = Resolver(root, manifest, technology_root)
    missing, contradictions, checks, unexpected_missing = [], [], [], []
    for row in manifest['entries']:
        try:
            if row.get('status') in {'missing', 'contradiction'}:
                (missing if row['status'] == 'missing' else contradictions).append(row['path']); continue
            resolver.check(row)
        except FileNotFoundError as error:
            missing.append({'path': row['path'], 'reason': str(error), 'claims': row.get('claim_ids')})
            unexpected_missing.append(row['path'])
        except (ValueError, KeyError) as error: contradictions.append({'path': row['path'], 'reason': str(error)})
    if semantic and not missing and not contradictions:
        for spec in manifest.get('native_checks', []):
            try:
                if spec['kind'] == 'trial':
                    check = _trial_check(load(resolver.path(spec['path'])), resolver,
                        required=spec.get('historical_eligible', False), recovery_required=spec.get('recovery_required', False))
                elif spec['kind'] == 'reference':
                    raw = load(resolver.path(spec['container']))['references'][spec['index']]
                    check = _trial_check(raw, resolver, required=True)
                elif spec['kind'] == 'proof':
                    actual = _proof_check(_field(load(resolver.path(spec['container'])), spec['field']), resolver)
                    check = {'status': actual['preservation_status'], 'artifact_sha256': actual['artifact_sha256']}
                elif spec['kind'] == 'proof_file':
                    actual = _proof_check(load(resolver.path(spec['path'])), resolver)
                    check = {'status': actual['preservation_status'], 'expected_negative_control': actual.get('expected_negative_control')}
                elif spec['kind'] == 'functional':
                    from .functional import verify_receipt
                    actual = verify_receipt(resolver.path(spec['path']), path_mappings=resolver.mappings())
                    check = {'status': actual['status'], 'executed_blocks': actual.get('executed_blocks')}
                else: raise ValueError('Unknown required native verification kind')
                checks.append({'spec': spec, **check})
            except (ValueError, OSError, KeyError, TypeError) as error:
                missing.append({'spec': spec, 'reason': str(error)}); checks.append({'spec': spec, 'status': 'incomplete', 'reason': str(error)})
    repair = manifest.get('repair_root', REPAIR)
    def document(path):
        try: return load(resolver.path(path))
        except (OSError, ValueError): return {}
    technology = document(repair + '/qualification/technology_qualification.json')
    original_summary = document('results/summary.json')
    final_workflow = document('runs/final_functional_47/functional.json')
    original_workflow = document('runs/functional_001/functional.json')
    seed_confirmed = {str(row.get('seed')): row.get('confirmed') is True for row in original_summary.get('seeds', [])}
    terminal = []
    for key, required in (('runs/ledger.jsonl', None), (repair + '/ledger.jsonl', manifest.get('required_scientific_phases'))):
        try: terminal.append(_closed_ledger(resolver.path(key), required))
        except (OSError, ValueError, KeyError) as error: terminal.append({'status': 'unknown', 'errors': [str(error)]})
    envelope = document(repair + '/envelope.json')
    envelope_ok = bool(envelope and _envelope_check(envelope, terminal[-1]))
    functional_ok = lambda prefix: all(any(c.get('spec', {}).get('path', '').startswith(prefix + '/' + role + '/') and c.get('status') == wanted for c in checks)
        for role, wanted in (('positive', 'passed'), ('negative', 'negative_control_detected')))
    proofs = [c for c in checks if c.get('spec', {}).get('kind') in {'proof', 'reference'} or c.get('spec', {}).get('historical_eligible')]
    gates = {'campaign_execution': {'status': 'completed' if len(seed_confirmed) == 3 and all(seed_confirmed.values()) else 'partial'},
        'seed_winner_confirmed': seed_confirmed, 'technology_qualification': technology or {'status': 'unknown'},
        'original_rtl_validation': {'status': 'passed' if original_workflow.get('status') == 'passed' and functional_ok('runs/functional_001') else 'unknown'},
        'selected_artifact_preservation': {'status': 'passed' if proofs and all(c.get('status') not in {'incomplete'} for c in proofs) else 'unknown'},
        'required_final_checks': {'status': 'passed' if final_workflow.get('status') == 'passed' and functional_ok('runs/final_functional_47') else 'failed' if final_workflow.get('status') not in {None, 'passed'} else 'unknown'},
        'evidence_closure': {'status': 'complete' if not missing and not contradictions else 'evidence_incomplete'},
        'budget_terminal': {'status': 'closed_verified' if envelope_ok and all(row['status'] == 'closed_verified' for row in terminal) else 'unknown', 'ledgers': terminal, 'closure_envelope_valid': envelope_ok},
        'archive_validation': {'status': 'passed' if not missing and not contradictions else 'incomplete'}}
    status = derive_status(gates, study_id=manifest.get('parent', {}).get('protocol', 'unknown'),
        physical_model_id=technology.get('physical_model_id', technology.get('model_id')), repair_status='completed_with_documented_blockers' if not contradictions else 'incomplete')
    artifact_valid = not missing and not contradictions
    return {'schema': 'closure_offline_validation_v1', 'scope': 'payload', 'observed_utc': time.time(),
        'artifact_closure_valid': artifact_valid, 'validation_status': 'contradiction' if contradictions else 'valid' if artifact_valid else 'incomplete',
        'artifact_integrity_valid': not contradictions and not unexpected_missing, 'unexpected_missing': unexpected_missing,
        'missing': missing, 'contradictions': contradictions, 'native_checks': checks, 'statuses': status,
        'gate_results': gates, 'manifest_sha256': sha(Path(root) / MANIFEST), 'native_jobs': 0, 'network_access': False}


def _extract(archive, destination):
    with zipfile.ZipFile(archive) as stream:
        if stream.testzip() is not None: raise ValueError('Archive CRC failure')
        names = stream.namelist()
        if len(names) != len(set(names)): raise ValueError('Duplicate archive member')
        for info in stream.infolist():
            relative(info.filename.rstrip('/'))
            if (info.external_attr >> 16) & 0o170000 == 0o120000: raise ValueError('Symlink archive member is forbidden')
        stream.extractall(destination)


def _audit_export_v1(*, bundle, technology_root=None, scope='delivery', offline=False, out, validated_payload=None):
    if not offline: raise ValueError('audit-export requires explicit --offline')
    if scope not in {'payload', 'delivery'}: raise ValueError('Unknown export audit scope')
    bundle, out = Path(bundle).resolve(), Path(out).resolve()
    if out.exists(): raise ValueError('Use a new output directory; audit inputs are read-only')
    if out == bundle or bundle.is_dir() and out.is_relative_to(bundle): raise ValueError('Audit output must not alter the input collection')
    out.mkdir(parents=True)
    report = None; archive = None
    try:
        source = bundle
        if scope == 'delivery':
            archive = bundle / 'evidence_payload.zip'
        elif bundle.is_file(): archive = bundle
        if archive:
            extracted = out / 'unpacked'; extracted.mkdir()
            _extract(archive, extracted); source = extracted
        manifest = load(source / MANIFEST)
        if manifest.get('schema') != 'closure_evidence_manifest_v1': raise ValueError('Unknown evidence manifest')
        if any(row['path'] == MANIFEST or row['path'].rsplit('/', 1)[-1] in {'publication.json', 'publication_ledger.jsonl'} for row in manifest['entries']):
            raise ValueError('Manifest/payload includes a forbidden self/publication dependency')
        implementation = implementation_identity()
        trusted = _VERIFIED_CACHE.get((validated_payload or {}).get('_process_validation_token'))
        reuse = bool(trusted and trusted.get('verification_implementation') == implementation
                     and trusted.get('manifest_sha256') == sha(source / MANIFEST)
                     and trusted.get('artifact_closure_valid') is True
                     and (not trusted.get('payload_sha256') or archive and trusted['payload_sha256'] == sha(archive)))
        report = _payload_report(source, manifest, technology_root, semantic=not reuse)
        if reuse and report['artifact_closure_valid']:
            report.update(native_checks=deepcopy(trusted['native_checks']), gate_results=deepcopy(trusted['gate_results']),
                          statuses=deepcopy(trusted['statuses']), semantic_validation_reused_after_all_hashes=True)
        report['verification_implementation'] = implementation
        if archive: report['payload_sha256'] = sha(archive); report['payload_bytes'] = archive.stat().st_size
        if scope == 'delivery':
            sidecar = load(bundle / 'publication.json'); publication_ledger = bundle / 'publication_ledger.jsonl'
            failed_publication = (bundle / 'publication_failure.json').is_file()
            if failed_publication:
                failure = load(bundle / 'publication_failure.json')
                if failure.get('status') != 'publication_failed': raise ValueError('Unknown publication failure record')
                report['publication_failure'] = failure
            if (sidecar['payload']['sha256'] != report['payload_sha256'] or sidecar['payload']['bytes'] != archive.stat().st_size
                    or sidecar['manifest_sha256'] != report['manifest_sha256']
                    or sidecar['publication_ledger']['sha256'] != sha(publication_ledger)):
                raise ValueError('Publication sidecar payload/manifest/ledger binding differs')
            resolver = Resolver(source, manifest, technology_root)
            scientific = sidecar['scientific_ledger']
            scientific_path = resolver.check(scientific)
            scientific_terminal = _closed_ledger(scientific_path, manifest.get('required_scientific_phases'))
            envelope = load(resolver.path(manifest.get('repair_root', REPAIR) + '/envelope.json'))
            terminal = _closed_ledger(publication_ledger, ['C4'])
            c4 = terminal['phases'].get('C4', {})
            measured = c4.get('measured_elapsed_s'); reserve = c4.get('conservative_tail_charge_s'); charge = c4.get('charged_s')
            if (terminal['status'] != 'closed_verified' or reserve != 60 or not isinstance(measured, (int, float))
                    or charge != measured + 60 or charge > c4.get('allowance_s', 0)
                    or not _envelope_check(envelope, scientific_terminal, terminal)
                    or scientific_terminal['status'] != 'closed_verified'):
                raise ValueError('C4 terminal/reserve accounting is invalid')
            report['publication_ledger_terminal'] = terminal
            report['statuses'] = derive_status(report['gate_results'], study_id=report['statuses']['study_id'],
                physical_model_id=report['statuses']['physical_model_id'], repair_status=report['statuses']['repair_task_status'],
                publication_result={'status': 'published' if report['artifact_integrity_valid'] and not failed_publication else 'publication_failed'})
            report['delivery_status'] = report['statuses']['delivery_status']
            declared = sidecar['statuses']
            for key in ('study_id', 'physical_model_id', 'historical_study_status', 'overall_status', 'delivery_status',
                        'technology_qualification_status', 'required_final_checks_status', 'evidence_closure_status',
                        'budget_terminal_status', 'archive_validation_status', 'original_rtl_validation_status',
                        'selected_artifact_preservation_status', 'campaign_execution_status'):
                if declared.get(key) != report['statuses'].get(key): raise ValueError('Published status differs from actual required gates: ' + key)
            validation = sidecar['validation']
            historical_implementation = validation.get('verification_implementation')
            declared_entries={row['path']:row for row in manifest['entries']}
            historical_bound=bool(historical_implementation) and all(
                declared_entries.get('src/genus_random/'+name,{}).get('sha256')==digest
                for name,digest in historical_implementation.items())
            if (validation.get('artifact_closure_valid') != report['artifact_closure_valid']
                    or validation.get('validation_status') != report['validation_status']
                    or not (historical_bound or historical_implementation == implementation)
                    or len(validation.get('missing', [])) != len(report['missing'])
                    or validation.get('contradictions') != report['contradictions']):
                raise ValueError('Publication validation does not describe this payload/source revision')
            report['historical_verification_implementation']=historical_implementation
            report['historical_verification_source_bound_in_payload']=historical_bound
            if sidecar.get('delivery_status') != report['delivery_status']:
                raise ValueError('Publication headline delivery status is inconsistent')
            cost = sidecar['cost']
            if (cost.get('charged_s') != charge or cost.get('measured_through_validation_s') != measured
                    or cost.get('reserved_final_commit_charge_s') != 60 or cost.get('allowance_s') != c4['allowance_s']):
                raise ValueError('Publication cost fields differ from sealed ledger')
        report['scope'] = scope
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as error:
        report = report or {'schema': 'closure_offline_validation_v1', 'scope': scope, 'missing': [], 'contradictions': [], 'native_jobs': 0, 'network_access': False}
        report['artifact_closure_valid'] = False
        (report['missing'] if isinstance(error, FileNotFoundError) else report['contradictions']).append(str(error))
        report['validation_status'] = 'incomplete' if isinstance(error, FileNotFoundError) else 'contradiction'
        if scope == 'delivery':
            report['delivery_status'] = 'publication_failed'
            if report.get('statuses'):
                previous = report['statuses']
                report['statuses'] = derive_status(report.get('gate_results', {}), study_id=previous['study_id'],
                    physical_model_id=previous.get('physical_model_id'), repair_status=previous.get('repair_task_status', 'incomplete'),
                    publication_result={'status': 'publication_failed'})
    report['exit_code'] = 3 if report['contradictions'] else 0 if report.get('statuses', {}).get('overall_status') == 'complete' else 2
    report['exit_code_scope'] = 'Required scientific qualification unknown yields 2 even when artifact closure is valid; a truthful blocking report may still be published.'
    if report.get('artifact_closure_valid'):
        token = secrets.token_hex(16); report['_process_validation_token'] = token
        _VERIFIED_CACHE[token] = deepcopy(report)
    atomic_json(out / 'audit.json', report)
    (out / 'REPORT.md').write_text('# Offline export validation\n\nScope: ' + scope + '. Status: ' + report['validation_status'] +
        '. Exit: ' + str(report['exit_code']) + '.\n\nMissing: ' + str(len(report['missing'])) + '; contradictions: ' + str(len(report['contradictions'])) +
        '. No EDA/network execution.\n', encoding='utf-8')
    return report


def prepare_recovery_export(root, staging_dir, *, repair_root, parent_bundle, embed_parent=True, status_paths=None):
    from .recovery_export import prepare_recovery_export as prepare
    return prepare(root,staging_dir,repair_root=repair_root,parent_bundle=parent_bundle,
                   embed_parent=embed_parent,status_paths=status_paths)


def audit_export(*, bundle, technology_root=None, scope='delivery', offline=False, out, validated_payload=None,
                 parent_bundle=None, transport_commit=None, promotion_observation=None,
                 input_format='auto', required_claims=None, owner_envelope=None, owner_phase=None):
    """Version-dispatched consumer. Legacy bytes never acquire R2 authority."""
    source=Path(bundle);schema=None
    try:
        if source.is_dir():
            target=source/(MANIFEST if scope=='payload' else 'publication.json')
            if target.is_file():schema=load(target).get('schema')
        elif source.is_file():
            with zipfile.ZipFile(source) as archive:
                name=MANIFEST if scope=='payload' else 'publication.json'
                if 'transport_commit.json' in archive.namelist():schema='advance_exchange_v3'
                if name in archive.namelist():schema=json.loads(archive.read(name)).get('schema')
    except (OSError,ValueError,zipfile.BadZipFile):pass
    if schema in {'advance_evidence_manifest_v3','advance_publication_v3','advance_exchange_v3'} or scope=='readiness' or input_format=='exchange':
        from .advance_export import audit_export_v3
        return audit_export_v3(bundle=bundle,technology_root=technology_root,scope=scope,offline=offline,out=out,
            validated_payload=validated_payload,parent_bundle=parent_bundle,transport_commit=transport_commit,
            promotion_observation=promotion_observation,input_format=input_format,required_claims=required_claims,
            owner_envelope=owner_envelope,owner_phase=owner_phase)
    if input_format not in {'auto','transport','payload'} or required_claims is not None or owner_envelope is not None or owner_phase is not None:
        raise ValueError('v3-only consumer arguments cannot grant legacy execution/readiness authority')
    if schema in {'recovery_evidence_manifest_v2','recovery_publication_v2'}:
        from .recovery_export import audit_export_v2
        return audit_export_v2(bundle=bundle,technology_root=technology_root,scope=scope,offline=offline,out=out,
            validated_payload=validated_payload,parent_bundle=parent_bundle,transport_commit=transport_commit,
            promotion_observation=promotion_observation)
    if schema=='closure_publication_v1' and scope=='delivery' and source.is_file():
        if not offline:raise ValueError('Explicit --offline required')
        target=Path(out).resolve()
        if target.exists():raise ValueError('New output directory required')
        target.mkdir(parents=True);expanded=target/'legacy_delivery';expanded.mkdir()
        try:
            _extract(source,expanded)
            result=_audit_export_v1(bundle=expanded,technology_root=technology_root,scope=scope,offline=True,
                                    out=target/'validation',validated_payload=validated_payload)
        except (OSError,ValueError,zipfile.BadZipFile) as error:
            result={'schema':'closure_offline_validation_v1','scope':scope,'artifact_closure_valid':False,
                'missing':[],'contradictions':[str(error)],'exit_code':3,'native_jobs':0,'network_access':False}
        atomic_json(target/'audit.json',result);return result
    return _audit_export_v1(bundle=bundle,technology_root=technology_root,scope=scope,offline=offline,out=out,
                            validated_payload=validated_payload)
