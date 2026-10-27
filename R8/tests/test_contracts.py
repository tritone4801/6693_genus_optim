"""Software fixtures for contract publication; no simulator/EDA is invoked."""
from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from genus_random import contracts as c
from genus_random.ledger import atomic_json, digest
from genus_random.preservation import prepare_proof


PROJECT = Path(__file__).resolve().parents[1]


class ContractFixture:
    def __init__(self, root):
        self.root = root
        self.draft = json.loads((PROJECT / 'config/project_contract.json').read_text())
        for name in ('config/project_contract.json', 'config/search_space.json', 'config/budget_policy.json', 'config/reporting_runtime.json'):
            self.write(name, (PROJECT / name).read_text())
        for name in ('CODEX_TASK.md', 'docs/ACCEPTANCE.md', 'docs/CONSTRAINTS_AND_METRICS.md', 'docs/VERIFICATION.md'):
            self.write(name, 'isolated software fixture\n')
        self.write('flow/synthesize.tcl', '# fixture semantic constraints\n')
        self.write('flow/prove_template.do', '@NATIVE_LOG@\n@TOP@\n@READ_LIBRARIES@\n@READ_GOLDEN@\n@READ_REVISED@\n@GOLDEN_EXPORT@\n@REVISED_EXPORT@\n')
        self.write('flow/prove_sha_state_mapping.do', '@NATIVE_LOG@\n@TOP@\n@READ_LIBRARIES@\n@READ_GOLDEN@\n@READ_REVISED@\n@GOLDEN_EXPORT@\n@REVISED_EXPORT@\n')
        self.write('src/genus_random/preservation.py', (PROJECT / 'src/genus_random/preservation.py').read_bytes())
        source_names = self.draft['design']['rtl_paths'] + self.draft['technology']['default_paths'] + [self.draft['design']['smoke_design']['path']]
        locked = []
        for name in source_names:
            top = 'sha256' if name.endswith('/sha256.v') else 'gcd' if name.endswith('/gcd.v') else 'fixture'
            data = ('module ' + top + '(input clk, output q); assign q=clk; endmodule\n// ' + name + '\n').encode()
            self.write(name, data)
            locked.append({'local_path': name, 'sha256': hashlib.sha256(data).hexdigest(),
                'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
                'size_bytes': len(data), 'repository': 'fixture', 'commit': 'pinned'})
        atomic_json(root / 'sources/SOURCE_LOCK.json', {'files': locked})
        self.libs = [root / p for p in self.draft['technology']['default_paths'] if p.endswith('.lib')]
        self.lefs = [root / p for p in self.draft['technology']['default_paths'] if p.endswith('.lef')]
        self.qrc = [root / p for p in self.draft['technology']['default_paths'] if not p.endswith(('.lib', '.lef'))][0]
        self.profile = {'libraries': [{'library_name': 'lib' + str(i), 'path': str(p), 'sha256': c._sha(p),
                    'operating_conditions': {'voltage_V': .7, 'temperature_C': 25}} for i, p in enumerate(self.libs)],
            'reference_capacitance': {'reference_capacitance_F': 1e-15, 'resolved_load_per_output_F': 4e-15},
            'pdk_revision_identity': {'upstream_official_release': None, 'upstream_provenance_status': 'explicitly_unknown'}}
        self.execution = {'execution_status': 'completed', 'exit_code': 0, 'remaining_owned': [],
            'terminal': True, 'elapsed_seconds': 10, 'accepted_before_deadline': True, 'allocated_cpu_ids': list(range(8))}
        self.environment = {'host': 'native-fixture', 'user': 'fixture', 'relevant_environment': {'PATH': '/fixture'},
            'startup_fingerprints': {'.bashrc': {'sha256': 'a'*64, 'bytes': 1}}}
        self.context = dict(self.environment, executables={'genus': {'path': '/fixture/genus'}})
        atomic_json(root / 'runs/admission/native_context.json', self.context)
        self.function = self.functional()
        self.trials = {}
        for name, top in (('combinational', 'comb'), ('sequential', 'seq'), ('gcd', 'gcd')):
            self.trials[name] = self.trial(name, top)
        self.references = [self.trial('ref' + str(i), 'sha256', area=100+i*.01) for i in range(3)]
        policy = self.write('runs/effective.tsv', 'actual fixture readback\n')
        self.policy_facts = {'effective_settings': {'auto_ungroup': 'native-default'}, 'dont_use_cells': [], 'scan_policy': 'fixed source', 'cells': []}
        native_dir = Path(self.trials['gcd']['measurement']['native_evidence']['directory'])
        atomic_json(native_dir / 'dont_use_readbacks.tsv', self.policy_facts['dont_use_cells'])
        self.qualification = {'library_paths': list(map(str, self.libs)), 'lef_paths': list(map(str, self.lefs)),
            'path_mappings': {}, 'smokes': self.trials,
            'unit_manifest': {'schema': 'fixture units'},
            'checker_controls': {'positive': self.control('positive', 'positive_reference'),
                                 'negative': self.control('negative', 'negative_control')},
            'effective_settings': {'values': self.policy_facts['effective_settings'], 'evidence': c._bound(native_dir / 'effective_settings.tsv')},
            'dont_use_policy': {'values': {key: self.policy_facts[key] for key in ('dont_use_cells', 'scan_policy')}, 'evidence': c._bound(native_dir / 'dont_use_readbacks.tsv')},
            'capabilities': {'probes': self.probes(), 'aliases': {}}}

    def write(self, name, data):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data if isinstance(data, bytes) else data.encode())
        return file

    def functional(self):
        manifest = self.write('runs/function/manifest.json', json.dumps({'oracle': {'python': 'fixture', 'openssl': 'fixture'}}))
        prepared = {'manifest': c._bound(manifest), 'vector_file': c._bound(self.write('runs/function/vectors.hex', '00\n')),
            'negative_manifest': c._bound(manifest), 'negative_vector_file': c._bound(self.write('runs/function/bad.hex', '01\n')),
            'harness': c._bound(self.write('runs/function/harness.sv', '// harness\n')),
            'implementation': c._bound(self.write('runs/function/parser.py', '# parser\n')),
            'rtl': {name: c._bound(self.root / name) for name in self.draft['design']['rtl_paths']},
            'simulator': {'family': 'fixture', 'executable': '/fixture/tool', 'version': 'fixture', 'inputs': []}}
        prep = self.write('runs/function/prepared.json', json.dumps(prepared))
        positive = {'status': 'passed', 'functional_status': 'pass', 'prepared_inputs': prepared}
        negative = {'status': 'negative_control_detected', 'functional_status': 'expected_mismatch', 'prepared_inputs': prepared}
        p = self.write('runs/function/positive.json', json.dumps(positive))
        n = self.write('runs/function/negative.json', json.dumps(negative))
        return {'schema': 'sha256_public_functional_workflow_v1', 'status': 'passed', 'evidence_status': 'valid',
                'committed_before_deadline': True, 'prepared': c._bound(prep), 'built_prepared': c._bound(prep),
                'positive': c._bound(p), 'negative': c._bound(n)}

    def control(self, name, role, sources=None, top='seq', netlist=None):
        sources = sources or [self.write('runs/seq.v', 'module seq(input clk, output q); assign q=clk; endmodule\n')]
        netlist = netlist or self.write('runs/' + name + '_netlist.v', 'module seq; endmodule\n')
        binding = prepare_proof(self.root, self.root / 'runs/proof' / name, top, sources, netlist, self.libs, role)
        log = self.write('runs/proof/' + name + '/conformal.log', 'native log fixture\n')
        result = {'binding': binding, 'log': c._bound(log), 'execution': dict(self.execution, argv=binding['argv'])}
        return result

    def trial(self, name, top, area=100):
        sources = [self.root / p for p in self.draft['design']['rtl_paths']] if top == 'sha256' else [self.root / self.draft['design']['smoke_design']['path']] if top == 'gcd' else [self.write('runs/' + top + '.v', 'module ' + top + '(input clk, output q); assign q=clk; endmodule\n')]
        netlist = self.write('runs/native/' + name + '/final.v', 'module ' + top + '; endmodule\n')
        sdc = self.write('runs/native/' + name + '/final.sdc', '# exact derived constraints\n')
        scalars = {'ordered_sources': ' '.join(map(str, sources)), 'loaded_libraries': ' '.join(map(str, self.libs)),
            'loaded_lefs': ' '.join(map(str, self.lefs)), 'loaded_qrc': str(self.qrc), 'clock_period': '1000',
            'root_interconnect_mode': 'ple', 'root_wireload_mode': 'none', 'execution': 'completed',
            'change_cap_precision': 'true', 'capacitance_quantum_F': '1e-18', 'nominal_output_load_F': '4e-15'}
        measurement = {'schema': 'native_measurement_v1', 'evidence_status': 'valid', 'configuration': c.MEDIUM,
            'execution_status': 'completed', 'identity_verified': True, 'settings_verified': True,
            'top': top, 'tool_build': 'fixture-build', 'mapped_standard_cell_area': area,
            'worst_setup_slack_s': 1e-11, 'report_interconnect_label': 'global',
            'native_evidence': {'directory': str(netlist.parent), 'scalars': scalars, 'port_count': 1, 'units': {'lib'+str(i): {} for i in range(5)}},
            'artifacts': {'netlist': c._bound(netlist), 'sdc': c._bound(sdc)}}
        measurement['output_load_representation'] = c.representable_load('4e-15', ['4', '4'])
        self.write_native_load(measurement, '4e-15', '4')
        preservation = self.control(name, 'production', sources, top, netlist)
        syn = dict(self.execution, output_dir=str(self.root / 'runs/native' / name), native_output_dir='/native/' + name)
        atomic_json(netlist.parent / 'native_environment.json', self.environment)
        proof = dict(self.execution, argv=preservation['binding']['argv'], output_dir=str(self.root / 'runs/proof' / name), native_output_dir='/native/' + name + '_proof')
        atomic_json(self.root / 'runs/proof' / name / 'native_environment.json', self.environment)
        return {'run_id': name, 'measurement': measurement, 'preservation': preservation,
                'synthesis_execution': syn, 'proof_execution': proof, 'elapsed_seconds': 22}

    def write_native_load(self, measurement, nominal, actual_fF):
        directory = Path(measurement['native_evidence']['directory'])
        scalars = measurement['native_evidence']['scalars']
        scalars['nominal_output_load_F'] = str(nominal)
        (directory / 'scalars.tsv').write_text('key\tvalue\n' + ''.join(key+'\t'+value+'\n' for key,value in scalars.items()) + 'END_NATIVE_TABLE\n')
        (directory / 'ports.tsv').write_text('port\tdirection\tcategory\tinput_transition\toutput_load\nq\tout\toutput\tno_value\t'+str(actual_fF)+' '+str(actual_fF)+'\nEND_NATIVE_TABLE\n')
        (directory / 'effective_settings.tsv').write_text('stage\tscope\tattribute\tstatus\tvalue\n' +
            ''.join(stage+'\troot\tchange_cap_precision\t0\ttrue\n' for stage in ('syn_generic','syn_map','syn_opt')) + 'END_NATIVE_TABLE\n')
        (directory / 'native_complete.txt').write_text('SHA_NATIVE_MEASUREMENT_COMPLETE\n')

    def probes(self):
        probes = []
        for value in ('low', 'medium', 'high'):
            rows = ['kind\tname\tstatus\tvalue']
            for attr in c.EFFORTS:
                stage = attr.removesuffix('_effort')
                rows.extend(['attribute_help\t'+attr+'\tok\t',
                             'required\trequested_'+attr+'\tok\t1 '+value,
                             'requested_setting\t'+attr+'\tok\t'+value,
                             'required\tstage_start_'+stage+'\tok\t'+value,
                             'required\tstage_'+stage+'\tok\t0'])
            rows.append('completion\tdiscovery\tcomplete\t')
            path = self.write('runs/probes/' + value + '.tsv', '\n'.join(rows)+'\n')
            probes.extend({'attribute': attr, 'requested': value, 'actual': value, 'stage': attr.removesuffix('_effort'),
                           'execution': self.execution, 'evidence': c._bound(path)} for attr in c.EFFORTS)
        return probes

    def patches(self):
        def parse_measurement(directory, **kwargs):
            trial = next(t for t in [*self.trials.values(), *self.references] if Path(t['measurement']['native_evidence']['directory']) == Path(directory))
            expected = kwargs['expected_identity']
            if expected['top'] != trial['measurement']['top'] or expected['period_s'] != 1e-9:
                raise ValueError('Actual parser would reject changed top/period')
            if expected['output_load_F'] != self.profile['reference_capacitance']['resolved_load_per_output_F']:
                raise ValueError('Effective load must not replace the nominal command input')
            return deepcopy(trial['measurement'])
        def parse_proof(log, binding, execution, **kwargs):
            negative = binding['role'] == 'negative_control'
            return {'binding': binding, 'log': c._bound(log), 'evidence_status': 'valid', 'qualified': not negative,
                'artifact_sha256': binding['netlist']['sha256'], 'role': binding['role'],
                'status': 'mismatch' if negative else 'pass', 'preservation_status': 'mismatch' if negative else 'pass',
                'expected_negative_control': negative, 'failed_points': ['observable'] if negative else []}
        return [patch.object(c, 'resolve_tutorial_profile', return_value=self.profile),
                patch.object(c, 'native_policy_facts', return_value=self.policy_facts),
                patch.object(c, 'validate_unit_manifest', side_effect=lambda value: dict(value, validated=True)),
                patch.object(c, 'verify_functional_receipt', side_effect=lambda path, **kwargs: json.loads(Path(path).read_text())),
                patch.object(c, 'parse_native_run', side_effect=parse_measurement),
                patch.object(c, 'parse_preservation_receipt', side_effect=parse_proof),
                patch('genus_random.preservation_merge.parse_receipt', side_effect=parse_proof),
                patch.object(c, 'assess_ppa', return_value={'ppa_feasible': True, 'electrical_feasible': True, 'timing_feasible': True})]


class ContractsTests(unittest.TestCase):
    def setUp(self):
        temporary_root = PROJECT / 'runs/software_validation/contract_fixtures'
        temporary_root.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=temporary_root)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = ContractFixture(self.root)
        for patcher in self.fixture.patches():
            patcher.start()
            self.addCleanup(patcher.stop)

    def freeze(self):
        legal = [dict(zip(c.EFFORTS, v)) for v in itertools.product(('low', 'medium', 'high'), repeat=3)]
        return c.freeze(self.root, self.fixture.qualification,
            {'selected_period_s': 1e-9, 'attempts': [self.fixture.references[0]]}, self.fixture.references,
            legal, self.fixture.function, {'synthesis_timeout_s': 600, 'proof_timeout_s': 300})

    def test_complete_publication_resume_and_real_binding_drift(self):
        locks = self.freeze()
        self.assertEqual(locks, c.check_frozen(self.root))
        self.assertEqual(locks, self.freeze())
        self.assertEqual(12, locks['search_plan']['random_cap'])
        self.assertAlmostEqual(100.01, locks['baseline']['reference_median_area'])
        self.assertEqual('ref1', locks['baseline']['canonical_reference']['run_id'])
        self.fixture.write(self.fixture.draft['design']['rtl_paths'][0], 'changed original RTL\n')
        with self.assertRaises(c.ContractError):
            c.check_frozen(self.root)

    def test_results_and_timestamps_are_not_experiment_input_hash(self):
        first = self.freeze()
        inspection = c.inspect_contract(self.root)
        modified = deepcopy(first['experiment']['resolved_contract'])
        modified['verification']['resolved_rtl_receipt']['elapsed_seconds'] = 12345
        inputs = c._input_projection(inspection, modified, first['baseline']['functional'])
        self.assertEqual(first['experiment']['experiment_hash'], digest(inputs))
        self.assertNotIn('reference_median_area', json.dumps(inputs))

    def test_incomplete_alias_or_PPA_filtered_domain_cannot_freeze(self):
        legal = [dict(zip(c.EFFORTS, v)) for v in itertools.product(('low', 'medium', 'high'), repeat=3)]
        with self.assertRaises(c.ContractError):
            c._domain(self.root, self.fixture.qualification, legal[:-1])
        changed = deepcopy(self.fixture.qualification)
        changed['capabilities']['aliases'] = {'syn_map_effort': {'low': 'medium'}}
        with self.assertRaises(c.ContractError):
            c._domain(self.root, changed, legal)

    def test_actual_medium_reference_probe_shape_is_accepted_without_rewriting(self):
        probes = [p for p in self.fixture.qualification['capabilities']['probes'] if p['requested'] == 'medium']
        path = Path(probes[0]['evidence']['path'])
        text = path.read_text()
        for attr in c.EFFORTS:
            text = text.replace('required\trequested_'+attr+'\tok\t1 medium', 'required\treference_'+attr+'\tok\t1 medium')
            text = text.replace('requested_setting\t'+attr+'\tok\tmedium',
                'proposed_set\t'+attr+'=medium\tok\t1 medium\nproposed_readback\t'+attr+'=medium\tok\tmedium')
        path.write_text(text)
        for probe in probes:
            probe['evidence'] = c._bound(path)
        self.freeze()

    def test_missing_native_policy_or_late_reference_is_not_promoted(self):
        del self.fixture.qualification['effective_settings']
        with self.assertRaisesRegex(c.ContractError, 'effective_settings'):
            self.freeze()
        self.assertFalse((self.root / c.LOCKS[0]).exists())

    def test_native_getter_facts_override_self_reported_policy_values(self):
        self.fixture.qualification['effective_settings']['values'] = {'auto_ungroup': 'invented'}
        with self.assertRaisesRegex(c.ContractError, 'getter reduction'):
            self.freeze()
        self.assertFalse((self.root / c.LOCKS[0]).exists())

    def test_noninteger_native_grid_freezes_nominal_and_effective_separately(self):
        nominal = 2.572712e-15
        self.fixture.profile['reference_capacitance'].update(reference_capacitance_F=nominal/4,
            resolved_load_per_output_F=nominal)
        for trial in [*self.fixture.trials.values(), *self.fixture.references]:
            measurement = trial['measurement']
            self.fixture.write_native_load(measurement, nominal, '2.573')
            measurement['output_load_representation'] = c.representable_load(nominal, ['2.573','2.573'])
        locks = self.freeze()
        load = locks['experiment']['resolved_contract']['constraints']['output_load']
        self.assertEqual(nominal, load['nominal_output_load_F'])
        self.assertEqual(nominal, load['resolved_load_per_output_F'])
        self.assertEqual(2.573e-15, load['effective_output_load_F'])
        self.assertEqual(1e-18, load['numerical_representation']['quantum_F'])
        self.assertEqual(2.88e-19, load['numerical_representation']['signed_residual_F'])
        self.assertNotEqual(load['nominal_output_load_F'], load['effective_output_load_F'])
        self.assertEqual(locks, c.check_frozen(self.root))
        # Report bytes are evidence, not PPA outcomes fed into the input hash.
        projection = locks['experiment']['inputs']['resolved_fixed_contract']['constraints']['output_load']
        self.assertNotIn('quantization_provenance', projection)
        self.assertEqual(load['numerical_representation'], projection['numerical_representation'])

    def test_numeric_load_policy_rejects_coarse_or_self_reported_or_incomplete_evidence(self):
        measurement = self.fixture.trials['gcd']['measurement']
        directory = Path(measurement['native_evidence']['directory'])
        nominal = 2.572712e-15
        self.fixture.write_native_load(measurement, nominal, '2.6')
        measurement['output_load_representation'] = c.representable_load(nominal, ['2.573','2.573'])
        with self.assertRaisesRegex(c.ContractError, 'nearest representable'):
            c.validate_output_load_policy(self.root, measurement, nominal)
        self.fixture.write_native_load(measurement, nominal, '2.573')
        measurement['native_evidence']['scalars']['change_cap_precision'] = 'false'
        (directory / 'scalars.tsv').write_text((directory / 'scalars.tsv').read_text().replace('change_cap_precision\ttrue','change_cap_precision\tfalse'))
        with self.assertRaisesRegex(c.ContractError, 'fine 0.001fF'):
            c.validate_output_load_policy(self.root, measurement, nominal)
        self.fixture.write_native_load(measurement, nominal, '2.573')
        measurement['native_evidence']['scalars']['change_cap_precision'] = 'true'
        (directory / 'native_complete.txt').unlink()
        with self.assertRaises(c.ContractError):
            c.validate_output_load_policy(self.root, measurement, nominal)

    def test_missing_native_numeric_policy_still_blocks_freeze_without_budget_changes(self):
        measurement = self.fixture.trials['gcd']['measurement']
        del measurement['output_load_representation']
        before = (self.root / 'runs/ledger.jsonl').read_bytes() if (self.root / 'runs/ledger.jsonl').exists() else None
        with self.assertRaisesRegex(c.ContractError, 'Stored output load policy'):
            self.freeze()
        self.assertFalse((self.root / c.LOCKS[0]).exists())
        self.assertEqual(before, (self.root / 'runs/ledger.jsonl').read_bytes() if (self.root / 'runs/ledger.jsonl').exists() else None)

    def test_wrong_cap_and_duplicate_reference_block_without_locks(self):
        self.fixture.references[1]['run_id'] = self.fixture.references[0]['run_id']
        with self.assertRaisesRegex(c.ContractError, 'independent'):
            self.freeze()
        self.assertFalse((self.root / c.LOCKS[0]).exists())

    def test_observed_fixed_environment_drift_is_not_a_fresh_reference(self):
        directory = Path(self.fixture.references[2]['synthesis_execution']['output_dir'])
        changed = dict(self.fixture.environment, relevant_environment={'PATH': '/different'})
        atomic_json(directory / 'native_environment.json', changed)
        with self.assertRaisesRegex(c.ContractError, 'environment changed'):
            self.freeze()

    def test_reference_caps_are_recomputed_not_trusted(self):
        legal = [dict(zip(c.EFFORTS, v)) for v in itertools.product(('low', 'medium', 'high'), repeat=3)]
        with self.assertRaisesRegex(c.ContractError, 'caps differ'):
            c.freeze(self.root, self.fixture.qualification,
                {'selected_period_s': 1e-9, 'attempts': [self.fixture.references[0]]}, self.fixture.references,
                legal, self.fixture.function, {'synthesis_timeout_s': 1800, 'proof_timeout_s': 900})
        self.assertFalse((self.root / c.LOCKS[0]).exists())

    def test_modified_executed_dofile_is_rejected_even_with_new_self_hash(self):
        proof = self.fixture.references[0]['preservation']
        path = Path(proof['binding']['dofile']['path'])
        path.write_text(path.read_text() + 'add_pin_constraints 0 reset_n -both\n')
        proof['binding']['dofile'] = c._bound(path)
        with self.assertRaisesRegex(c.ContractError, 'dofile'):
            self.freeze()

    def test_missing_timely_execution_cannot_count_as_reference(self):
        del self.fixture.references[2]['synthesis_execution']['accepted_before_deadline']
        with self.assertRaisesRegex(c.ContractError, 'Late native'):
            self.freeze()


if __name__ == '__main__':
    unittest.main()
