"""Synthetic source-constraint contract tests; no EDA or calibration evidence."""
import copy
import csv
import io
import json
import time
from types import SimpleNamespace
import unittest
from unittest import mock

from genus_random.advance_evidence import ref, sha
from genus_random.ledger import atomic_json
from genus_random.model_validation import (
    LAYER_COLUMNS_V4, PLAN, RC_NUMERIC_COLUMNS_V4, SOURCE_EXPECTATION_MODE,
    SOURCE_LAYER_COLUMNS_V1, _expectation_mode, _validate_v4_layers,
    canonical_source_expectation, parse_native_ple_rc,
    validate_effective_model_equivalence, validate_model_qualification,
)
from tests import test_model_identity_v4 as fixtures


class SourceExpectationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ModelIdentityV4Tests(methodName='runTest')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root

    def expected(self):
        return {key: value for key, value in self.fixture.layer().items()
                if key in SOURCE_LAYER_COLUMNS_V1}

    def validate_layers(self, row=None, expected=None, native=None, mode=SOURCE_EXPECTATION_MODE):
        return _validate_v4_layers([row or self.fixture.layer()], [expected or self.expected()],
            native or parse_native_ple_rc(fixtures.PLE), expectation_mode=mode)

    def rewrite_plan(self, receipt, plan):
        # Fixture construction only: freeze the synthetic plan and its admission binding.
        path = self.root / receipt['plan']['path']
        atomic_json(path, plan)
        receipt['plan'] = ref(path, self.root)
        ledger = self.root / receipt['owner']['ledger_prefix']['path']
        events = [json.loads(line) for line in ledger.read_text().splitlines()]
        for event in events:
            if event.get('event') == 'native_admitted':
                event['bindings']['plan_sha256'] = receipt['plan']['sha256']
        ledger.write_text(''.join(json.dumps(event, sort_keys=True) + '\n' for event in events))
        receipt['owner']['ledger_prefix'].update(bytes=ledger.stat().st_size, sha256=sha(ledger))

    def qualification(self):
        receipt = self.exact_qualification()
        plan = json.loads((self.root / receipt['plan']['path']).read_text())
        plan.update(expectation_mode=SOURCE_EXPECTATION_MODE, layers=[self.expected()],
            routing_geometry_axes=[{'lef_layer': 'M1', 'pitch_x_um': '0.144', 'pitch_y_um': '0.144',
                'coordinate_basis': 'genus_tool_coordinates', 'source': plan['supported_sources'][0]}])
        self.rewrite_plan(receipt, plan)
        for probe in receipt['probes']:
            path = (self.root / probe['layers']['path']).with_name('geometry.tsv')
            path.write_text('name\tcode\tvalue\n' + ''.join('layer/layer:M1/' + key + '\t0\t' + value + '\n'
                for key, value in (('name', 'M1'), ('type', 'routing'), ('pitch_x', '0.144'), ('pitch_y', '0.144')))
                + 'END_RAW_TABLE\n')
            probe['native_geometry'] = ref(path, self.root)
        return receipt

    def exact_qualification(self):
        # The legacy fixture subtracts 100 seconds; a fresh WSL boot can be younger.
        # Keep this synthetic clock local to fixture creation, never production code.
        fixture_clock = SimpleNamespace(time=time.time, monotonic=lambda: 1000.0)
        with mock.patch.object(fixtures, 'time', fixture_clock):
            return self.fixture.qualification()

    def write_layers(self, probe, row):
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=LAYER_COLUMNS_V4, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerow(row)
        path = self.root / probe['layers']['path']
        path.write_text(output.getvalue())
        probe['layers'] = ref(path, self.root)

    def change_observation(self, probe, *, resistance='19.250000', capacitance='0.000061'):
        text = fixtures.PLE.replace('16.955556', resistance).replace('0.000054', capacitance)
        path = self.root / probe['native_ple']['path']
        path.write_text(text)
        probe['native_ple'] = ref(path, self.root)
        row = self.fixture.layer()
        row.update({key: value for key, value in parse_native_ple_rc(text)['M1'].items()
                    if not key.startswith('native_')})
        self.write_layers(probe, row)

    def test_consistent_source_mode_qualifies_without_calibration_claim(self):
        result = validate_model_qualification(self.root, self.qualification())
        self.assertTrue(result['qualified'])
        self.assertTrue(result['native_rc_observations_consistent'])
        self.assertFalse(result['independent_numeric_rc_calibration'])
        self.assertEqual(result['expectation_mode'], SOURCE_EXPECTATION_MODE)
        self.assertEqual(len(result['native_rc_observation_fingerprint']), 64)

    def test_numeric_observations_are_not_learned_into_frozen_expectations(self):
        receipt = self.qualification()
        frozen = copy.deepcopy(receipt['plan'])
        for probe in receipt['probes']:
            self.change_observation(probe)
        result = validate_model_qualification(self.root, receipt)
        self.assertTrue(result['qualified'])
        self.assertEqual(result['plan'], frozen)
        self.assertEqual(sha(self.root / frozen['path']), frozen['sha256'])

    def test_source_expectation_rejects_every_numeric_rc_field(self):
        for key in RC_NUMERIC_COLUMNS_V4:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'no numeric RC fields'):
                canonical_source_expectation(dict(self.expected(), **{key: '1'}))

    def test_source_expectation_requires_every_invariant(self):
        for key in SOURCE_LAYER_COLUMNS_V1:
            expected = self.expected()
            del expected[key]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'exact structural'):
                canonical_source_expectation(expected)

    def test_unknown_mode_rejected_by_qualification_and_layer_validator(self):
        receipt = self.qualification()
        plan = json.loads((self.root / receipt['plan']['path']).read_text())
        plan['expectation_mode'] = 'source_semantics_native_rc_v2'
        self.rewrite_plan(receipt, plan)
        with self.assertRaisesRegex(ValueError, 'Unknown or unsupported'):
            validate_model_qualification(self.root, receipt)
        with self.assertRaisesRegex(ValueError, 'Unknown or unsupported'):
            self.validate_layers(mode='allow_all')

    def test_new_mode_is_not_allowed_on_legacy_sheet_resistance_schema(self):
        with self.assertRaisesRegex(ValueError, 'Unknown or unsupported'):
            _expectation_mode({'schema': PLAN, 'expectation_mode': SOURCE_EXPECTATION_MODE})

    def test_qualified_equivalent_rejects_source_mode(self):
        receipt = self.qualification()
        receipt.update(status='qualified_equivalent', physical_status='qualified_equivalent')
        with self.assertRaisesRegex(ValueError, 'cannot establish qualified_equivalent'):
            validate_model_qualification(self.root, receipt)

    def test_direct_equivalence_consumer_rejects_source_mode(self):
        receipt = self.qualification()
        path = self.root / 'witness.json'
        atomic_json(path, {'schema': 'sha256_effective_model_equivalence_v2',
            'current_plan': receipt['plan'], 'current_exports': receipt['probes']})
        with self.assertRaisesRegex(ValueError, 'cannot establish qualified_equivalent'):
            validate_effective_model_equivalence(self.root, ref(path, self.root),
                current_plan=receipt['plan'], current_probes=receipt['probes'])

    def test_wrong_pf_to_f_conversion_rejected(self):
        receipt = self.qualification()
        row = self.fixture.layer()
        row['capacitance_F_per_um'] = row['capacitance_raw_value']
        self.write_layers(receipt['probes'][0], row)
        with self.assertRaisesRegex(ValueError, 'explicit raw per-length unit conversion'):
            validate_model_qualification(self.root, receipt)

    def test_substituted_numeric_report_rejected(self):
        receipt = self.qualification()
        probe = receipt['probes'][0]
        path = self.root / probe['native_ple']['path']
        path.write_text(fixtures.PLE.replace('16.955556', '17.000000'))
        probe['native_ple'] = ref(path, self.root)
        with self.assertRaisesRegex(ValueError, 'independently parsed actual native PLE'):
            validate_model_qualification(self.root, receipt)

    def test_wrong_mapping_role_direction_and_geometry_rejected(self):
        changes = {'lef_layer': 'M2', 'qrc_layer': 'M2', 'role': 'other',
            'direction': 'vertical', 'width_um': '0.073', 'pitch_um': '0.145', 'scale': '1'}
        for key, value in changes.items():
            row = dict(self.fixture.layer(), **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.validate_layers(row=row)

    def test_wrong_units_source_basis_and_participation_rejected(self):
        changes = {'resistance_raw_unit': 'ohm/square', 'capacitance_raw_unit': 'fF/micron',
            'resistance_source': 'different_getter', 'capacitance_source': 'different_getter',
            'coordinate_basis': 'physical_coordinates', 'participates': 'false', 'exclusion_reason': 'invented'}
        for key, value in changes.items():
            row = dict(self.fixture.layer(), **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.validate_layers(row=row)

    def test_participating_rc_must_be_positive_and_finite(self):
        for quantity, canonical in (('resistance', 'resistance_ohm_per_um'), ('capacitance', 'capacitance_F_per_um')):
            for value in ('0', '-1', 'NaN', 'Infinity'):
                row = self.fixture.layer()
                row[quantity + '_raw_value'] = row[canonical] = value
                with self.subTest(quantity=quantity, value=value), self.assertRaises(ValueError):
                    self.validate_layers(row=row)

    def test_matching_report_and_export_disagreement_between_probes_rejected(self):
        receipt = self.qualification()
        self.change_observation(receipt['probes'][1])
        with self.assertRaisesRegex(ValueError, 'disagree across load/tiny probes'):
            validate_model_qualification(self.root, receipt)

    def test_source_mode_preserves_complete_native_inventory(self):
        native = parse_native_ple_rc(fixtures.PLE)
        native['LISD'] = copy.deepcopy(native['M1'])
        with self.assertRaisesRegex(ValueError, 'inventories differ'):
            self.validate_layers(native=native)

    def test_source_mode_preserves_warning_rejection(self):
        receipt = self.qualification()
        probe = receipt['probes'][0]
        path = self.root / probe['native_log']['path']
        path.write_text(path.read_text() + 'PHYS-999\n')
        probe['native_log'] = ref(path, self.root)
        with self.assertRaisesRegex(ValueError, 'Undisposed native physical-model warning'):
            validate_model_qualification(self.root, receipt)

    def test_source_mode_preserves_actual_input_setup_binding(self):
        receipt = self.qualification()
        probe = receipt['probes'][0]
        path = self.root / probe['request']['path']
        request = json.loads(path.read_text())
        request['model_setup']['interconnect_mode'] = 'ple'
        atomic_json(path, request)
        probe['request'] = ref(path, self.root)
        with self.assertRaises(ValueError):
            validate_model_qualification(self.root, receipt)

    def test_missing_mode_preserves_exact_numeric_expectations(self):
        receipt = self.exact_qualification()
        result = validate_model_qualification(self.root, receipt)
        self.assertTrue(result['qualified'])
        self.assertNotIn('expectation_mode', result)
        for probe in receipt['probes']:
            self.change_observation(probe)
        with self.assertRaisesRegex(ValueError, 'differs from supported expectations'):
            validate_model_qualification(self.root, receipt)

    def test_missing_axis_expectations_fail_closed(self):
        receipt = self.qualification()
        plan = json.loads((self.root / receipt['plan']['path']).read_text())
        del plan['routing_geometry_axes']
        self.rewrite_plan(receipt, plan)
        with self.assertRaisesRegex(ValueError, 'source-bound routing geometry axes'):
            validate_model_qualification(self.root, receipt)

    def test_anisotropic_axes_remain_distinct(self):
        receipt = self.qualification()
        plan = json.loads((self.root / receipt['plan']['path']).read_text())
        plan['routing_geometry_axes'][0]['pitch_x_um'] = '0.180'
        self.rewrite_plan(receipt, plan)
        for probe in receipt['probes']:
            path = self.root / probe['native_geometry']['path']
            path.write_text(path.read_text().replace('pitch_x\t0\t0.144', 'pitch_x\t0\t0.180'))
            probe['native_geometry'] = ref(path, self.root)
        self.assertTrue(validate_model_qualification(self.root, receipt)['qualified'])

    def test_axes_require_exact_bound_source(self):
        receipt = self.qualification()
        plan = json.loads((self.root / receipt['plan']['path']).read_text())
        plan['routing_geometry_axes'][0]['source'] = {'path': 'unsupported.txt', 'sha256': '0' * 64}
        self.rewrite_plan(receipt, plan)
        with self.assertRaisesRegex(ValueError, 'exact source/coordinate association'):
            validate_model_qualification(self.root, receipt)

    def test_missing_raw_geometry_witness_fail_closed(self):
        receipt = self.qualification()
        del receipt['probes'][1]['native_geometry']
        with self.assertRaisesRegex(ValueError, 'bound raw native geometry axes'):
            validate_model_qualification(self.root, receipt)

    def test_each_axis_geometry_and_extra_routing_inventory_checked(self):
        receipt = self.qualification()
        probe = receipt['probes'][0]
        path = self.root / probe['native_geometry']['path']
        original = path.read_text()
        variants = [original.replace(key + '\t0\t0.144', key + '\t0\t0.180') for key in ('pitch_x', 'pitch_y')]
        variants.append(original.replace('END_RAW_TABLE',
            'layer/layer:Pad/name\t0\tPad\nlayer/layer:Pad/type\t0\trouting\n'
            'layer/layer:Pad/pitch_x\t0\t0.32\nlayer/layer:Pad/pitch_y\t0\t0.32\nEND_RAW_TABLE'))
        for text in variants:
            path.write_text(text)
            probe['native_geometry'] = ref(path, self.root)
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'geometry axes differ'):
                validate_model_qualification(self.root, receipt)

    def test_failed_and_missing_axis_getters_rejected(self):
        receipt = self.qualification()
        probe = receipt['probes'][0]
        path = self.root / probe['native_geometry']['path']
        original = path.read_text()
        for text in (original.replace('pitch_x\t0', 'pitch_x\t1'),
                     original.replace('layer/layer:M1/pitch_y\t0\t0.144\n', '')):
            path.write_text(text)
            probe['native_geometry'] = ref(path, self.root)
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'getter'):
                validate_model_qualification(self.root, receipt)


if __name__ == '__main__':
    unittest.main()
