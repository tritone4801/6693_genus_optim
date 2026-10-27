"""Local software-only Tcl/control tests; no remote or native EDA commands."""
import json
from pathlib import Path
import tempfile
import tkinter
import unittest

from render_binding import ROLES, SETTINGS, render, quote

HERE = Path(__file__).resolve().parent


def manifest():
    def bound(name):
        return {'path': '/selected/' + name, 'sha256': 'a' * 64, 'bytes': 1}
    return {'schema': 'asap7_candidate_selected_inputs_v2', 'stage': 'first_load',
            'tool_build': '21.16-s062_1', 'settings': SETTINGS.copy(),
            'technology_input_sha256': 'b' * 64, 'model_setup_sha256': 'c' * 64,
            'inputs': [dict(technology_role=r, **bound(r)) for r in ROLES],
            'tiny_source': bound('fixture.v'), 'tiny_top': 'closure_ple_tiny',
            **{key: bound(key) for key in ('loading_script', 'layer_map', 'native_script', 'context')}}


class CandidateChecks(unittest.TestCase):
    def test_render_roundtrip(self):
        value = manifest()
        value['inputs'][0]['path'] = '/selected/file with $[]" special'
        tcl = tkinter.Tcl()
        tcl.eval(render(value))
        self.assertEqual(tcl.eval('lindex [dict get $::model_candidate_binding libraries] 0'),
                         value['inputs'][0]['path'])
        self.assertEqual(int(tcl.eval('llength [dict get $::model_candidate_binding lefs]')), 4)

    def test_missing_reordered_and_duplicate_rejected(self):
        for kind in ('missing', 'reordered', 'duplicate'):
            value = manifest()
            if kind == 'missing': value['inputs'].pop()
            if kind == 'reordered': value['inputs'][0:2] = reversed(value['inputs'][0:2])
            if kind == 'duplicate': value['inputs'][1]['path'] = value['inputs'][0]['path']
            with self.subTest(kind=kind), self.assertRaises(ValueError): render(value)

    def test_fixture_must_be_bound_and_have_exact_top(self):
        value = manifest()
        del value['tiny_source']
        with self.assertRaises(ValueError): render(value)
        value = manifest(); value['tiny_top'] = 'another_design'
        with self.assertRaises(ValueError): render(value)

    def probe(self, failure=None):
        with tempfile.TemporaryDirectory(prefix='probe_order_', dir=HERE) as folder:
            folder = Path(folder)
            loader = folder / 'loader.tcl'; loader.write_text('# Software mock only\n')
            fixture = folder / 'fixture.v'; fixture.write_text('SOFTWARE MOCK ONLY\n')
            binding = folder / 'binding.tcl'
            value = manifest()
            binding.write_text(render(value) +
                '\n# Software test only: native filesystem paths on this local OS.\n' +
                'dict set ::model_candidate_binding loading_script ' + quote(loader.as_posix()) + '\n' +
                'dict set ::model_candidate_binding tiny_source ' + quote(fixture.as_posix()) + '\n')
            if failure == 'missing_fixture': fixture.unlink()
            tcl = tkinter.Tcl()
            tcl.call('cd', folder.as_posix())
            tcl.call('set', 'env(SHA_MODEL_CANDIDATE_BINDING)', binding.as_posix())
            tcl.call('set', 'software_failure', failure or '')
            tcl.eval('''
                set sequence {}; set has_hdl 0; set has_design 0; set software_exit -1
                proc set_db {args} {return}
                proc unsuppress_msg {args} {return}
                proc get_db {args} {
                    set key [lindex $args end]
                    switch -- $key {
                        program_version {return 21.16-s062_1}
                        max_cpus_per_server {return 8}
                        current_design {if {!$::has_design} {return no_value}; return design:closure_ple_tiny}
                        layers {return layer:M1}
                        sites {return site:asap7sc7p5t}
                        .name {return M1}
                        .type {return routing}
                        default {return SOFTWARE_MOCK_VALUE}
                    }
                }
                proc read_hdl {path} {
                    lappend ::sequence read_hdl
                    if {$::software_failure eq "read_hdl"} {error "MOCK_READ_ERROR"}
                    set ::has_hdl 1
                }
                proc elaborate {top} {
                    lappend ::sequence elaborate
                    if {!$::has_hdl || $::software_failure eq "elaborate"} {error "MOCK_ELAB_ERROR"}
                    set ::has_design 1
                }
                proc report_ple {args} {
                    lappend ::sequence report_ple
                    if {!$::has_design} {error "MOCK_TUI_10"}
                    set f [open current_ple.rpt w]; puts $f SOFTWARE_MOCK_REPORT; close $f
                }
                proc exit {code} {set ::software_exit $code; error "SOFTWARE_EXIT_$code"}
            ''')
            try: tcl.call('source', (HERE / 'probe_load_raw.tcl').as_posix())
            except tkinter.TclError: pass
            finally: tcl.call('cd', HERE.as_posix())
            return int(tcl.eval('set software_exit')), tcl.eval('join $sequence ,'), (folder / 'raw_complete.txt').exists()

    def test_actual_probe_orders_design_before_ple(self):
        code, sequence, marker = self.probe()
        self.assertEqual((code, sequence, marker), (0, 'read_hdl,elaborate,report_ple', True))

    def test_read_or_elaboration_failure_never_reaches_report(self):
        for failure in ('read_hdl', 'elaborate', 'missing_fixture'):
            code, sequence, marker = self.probe(failure)
            with self.subTest(failure=failure):
                self.assertEqual(code, 2)
                self.assertNotIn('report_ple', sequence)
                self.assertFalse(marker)

    def test_repeat_requires_independent_admission_and_same_identity(self):
        value = manifest()
        value['stage'] = 'repeat_stability'
        with self.assertRaises(ValueError): render(value)
        value['first_validation'] = {
            'status': 'invalid', 'purpose': 'repeat_stability_only', 'first_operation_id': 'first',
            'technology_input_sha256': value['technology_input_sha256'],
            'model_setup_sha256': value['model_setup_sha256'],
            'reference': {'path': '/selected/decision', 'sha256': 'd' * 64, 'bytes': 1}}
        with self.assertRaises(ValueError): render(value)
        value['first_validation']['status'] = 'valid_for_repeat'
        render(value)
        value['first_validation']['model_setup_sha256'] = 'e' * 64
        with self.assertRaises(ValueError): render(value)

    def test_tcl_scripts_complete(self):
        tcl = tkinter.Tcl()
        for name in ('loader.tcl', 'probe_load_raw.tcl'):
            with self.subTest(name=name):
                self.assertEqual(int(tcl.call('info', 'complete', (HERE / name).read_text())), 1)

    def test_loader_native_order_and_fresh_process(self):
        with tempfile.TemporaryDirectory(prefix='candidate_tcl_', dir=HERE) as folder:
            files = []
            for i in range(11):
                p = Path(folder) / str(i)
                p.write_text('SOFTWARE_MOCK_ONLY', encoding='utf-8')
                files.append(p.as_posix())
            tcl = tkinter.Tcl()
            tcl.call('set', 'libs', tuple(files[:5]))
            tcl.call('set', 'lefs', tuple(files[5:9]))
            tcl.call('set', 'qrc', files[9])
            tcl.call('set', 'env(SHA_MODEL_LAYER_MAP)', files[10])
            tcl.eval('''
                set mock_calls {}
                array set mock_db {qrc_tech_file no_value interconnect_mode ple shrink_factor no_value
                    scale_of_cap_per_unit_length 1.0 scale_of_res_per_unit_length 1.0}
                proc get_db {key} {return $::mock_db($key)}
                proc set_db {args} {
                    if {[lindex $args 0] eq "/"} {set key library} else {set key [lindex $args 0]}
                    set ::mock_db($key) [lindex $args end]
                    lappend ::mock_calls $key
                }
            ''')
            tcl.call('source', (HERE / 'loader.tcl').as_posix())
            self.assertEqual(tcl.eval('join $mock_calls ,'),
                             'library,lef_library,extract_rc_lef_tech_file_map,qrc_tech_file')
            with self.assertRaisesRegex(tkinter.TclError, 'Fresh process'):
                tcl.call('source', (HERE / 'loader.tcl').as_posix())
            tcl.eval('set mock_db(qrc_tech_file) no_value; set mock_db(shrink_factor) 4.0')
            with self.assertRaisesRegex(tkinter.TclError, 'shrink_factor'):
                tcl.call('source', (HERE / 'loader.tcl').as_posix())

    def test_map_and_context_preserve_source_scope(self):
        text = (HERE / 'asap7_identity_none.ccl').read_text()
        body = ' '.join(line.rstrip('\\').strip() for line in text.splitlines()
                        if not line.startswith('#'))
        words = body.split()
        self.assertEqual(words[:2], ['extraction_setup', '-technology_layer_map'])
        pairs = list(zip(words[2::2], words[3::2]))
        self.assertEqual(len(pairs), 20)
        mapping = dict(pairs)
        self.assertEqual(len(mapping), len(pairs))
        self.assertTrue(all(mapping['M'+str(i)] == 'M'+str(i) for i in range(1, 10)))
        self.assertNotIn('LISD', mapping)
        self.assertEqual((mapping['V0'], mapping['V9'], mapping['Pad']), ('V0', 'none', 'none'))
        context = json.loads((HERE / 'context.json').read_text())
        self.assertIsNone(context['numerical_RC_expected_values'])
        self.assertEqual(context['second_load']['purpose'], 'repeat_stability_only')
        self.assertEqual(context['raw_LEF_geometry_tool_microns']['M2']['pitch'], ['0.180', '0.144'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
