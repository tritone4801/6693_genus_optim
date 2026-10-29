"""Offline preparation rejection cases; these are not native qualification."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
try:
    import tkinter
except ImportError:
    tkinter = None

import build_plan as b


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.scratch = Path(__file__).resolve().parent/'.test_tmp'
        self.scratch.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=self.scratch)
        self.root = Path(self.tmp.name)
        self.request = b.template()
        self.request['main'].update(run_id='r9_fixture', candidate={
            'variant_id': 'original', 'sources_sha256': 'a'*64,
            'recipe_id': 'MMM', 'recipe_sha256': 'b'*64})
        self.request['expected_innovus_version'] = '21.16-s078_1'
        for name in ('contract','receipt','selection_lock'):
            self.request['main'][name] = self.file(name, b'{"synthetic_fixture":true}\n')
        self.request['mapped_netlist'] = self.file('netlist', b'module sha256(); endmodule\n')
        self.request['emitted_sdc'] = self.file('sdc', b'create_clock -period 1000 [get_ports clk]\n')
        self.request['power_grid_def'] = self.file('power', b'VERSION 5.8 ;\nDESIGN sha256 ;\nUNITS DISTANCE MICRONS 4000 ;\nSPECIALNETS 2 ;\n- DVDD + USE POWER ;\n- DVSS + USE GROUND ;\nEND SPECIALNETS\nEND DESIGN\n')
        self.request['geometry'] = dict(die_box=[0,0,100,100],io_box=[0,0,100,100],core_box=[4,4,96,96],site='asap7sc7p5t')
        self.request['pins'] = [dict(name=n,layer='M2',x=0,y=i+1) for i,n in enumerate(b.PORTS)]

    def tearDown(self):
        assert self.root.resolve().is_relative_to(self.scratch.resolve())
        self.tmp.cleanup()

    def file(self, name, raw):
        (self.root/name).write_bytes(raw)
        return dict(path=name,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))

    def build(self, name='bundle'):
        return b.prepare(self.request, self.root, self.root/name)

    def test_preparation_never_admits_synthetic_evidence(self):
        plan = self.build()
        self.assertFalse(plan['execution_admitted'])
        self.assertTrue(plan['final_lec']['runner_integrated'])
        self.assertFalse(plan['execution_admitted'])
        self.assertEqual(len(plan['pins']),77)
        self.assertEqual(len([x for x in plan['technology'] if x['technology_role'].startswith('liberty_')]),5)
        self.assertEqual((self.root/'bundle/inputs/emitted_sdc').read_bytes(),(self.root/'sdc').read_bytes())
        with self.assertRaises(FileExistsError): self.build()

    def test_netlist_changed_after_reference_rejected_before_output(self):
        (self.root/'netlist').write_bytes(b'module wrong; endmodule')
        with self.assertRaisesRegex(ValueError,'changed'): self.build()
        self.assertFalse((self.root/'bundle').exists())

    def test_missing_or_duplicate_pin_rejected(self):
        self.request['pins'][-1] = self.request['pins'][0].copy()
        with self.assertRaisesRegex(ValueError,'77'): self.build()

    def test_nonfinite_and_off_grid_geometry_rejected(self):
        for val in (float('nan'),True,99.999):
            with self.subTest(val=val):
                self.request['geometry']['die_box'][2] = val
                with self.assertRaises(ValueError): self.build()

    def test_power_def_cannot_change_die_or_pinplan(self):
        raw=(self.root/'power').read_bytes()+b' DIEAREA (0 0) (1 1) ;\n'
        self.request['power_grid_def']=self.file('power_bad',raw)
        with self.assertRaisesRegex(ValueError,'alter geometry'): self.build()

    def test_baseline_cannot_be_candidate(self):
        self.request['main']['candidate']['variant_id']='rotate16'
        with self.assertRaisesRegex(ValueError,'selected original'): self.build()

    def test_winner_fixed_geometry_enforced(self):
        self.build('baseline')
        self.request['role']='confirmed_winner'
        self.request['main']['candidate']['variant_id']='rotate16'
        self.request['baseline_physical_plan']=self.file('baseline_plan',(self.root/'baseline/plan.json').read_bytes())
        self.build('winner')
        self.request['geometry']['core_box'][2]=92
        with self.assertRaisesRegex(ValueError,'geometry'): self.build('drifted')

    def test_tcl_data_cannot_escape_braced_word(self):
        with self.assertRaises(ValueError): b.word('x} ; exit ; {')
        self.assertEqual(b.word('read_data[0]'),'{'+'read_data[0]'+'}')

    @unittest.skipUnless(shutil.which('tclsh') or tkinter, 'Tcl interpreter not available')
    def test_tcl_syntax_and_missing_owner_fail_before_tool_calls(self):
        self.build()
        if tkinter:
            interpreter=tkinter.Tcl()
            for file in ('run.tcl','inputs.tcl','mmmc.tcl'):
                self.assertEqual(interpreter.call('info','complete',(self.root/'bundle'/file).read_text()),1)
            interpreter.eval('proc exit {code} {set ::test_exit_code $code; return -code error test_exit}')
            interpreter.eval('rename puts original_puts; proc puts {args} {}')
            with self.assertRaises(tkinter.TclError):
                interpreter.call('source',(self.root/'bundle/run.tcl').as_posix())
            self.assertEqual(int(interpreter.getvar('test_exit_code')),1)
            self.assertIn('runtime/admission integration missing',interpreter.getvar('message'))
            self.assertFalse((self.root/'bundle/output').exists())
            return
        for file in ('run.tcl','inputs.tcl','mmmc.tcl'):
            script='set f [open {'+str(self.root/'bundle'/file)+'}]; set s [read $f]; close $f; puts [info complete $s]\n'
            result=subprocess.run(['tclsh'],input=script,text=True,capture_output=True,check=True)
            self.assertEqual(result.stdout.strip(),'1')
        result=subprocess.run(['tclsh',str(self.root/'bundle/run.tcl')],text=True,capture_output=True)
        self.assertEqual(result.returncode,1)
        self.assertIn('runtime/admission integration missing',result.stderr)
        self.assertFalse((self.root/'bundle/output').exists())


if __name__=='__main__': unittest.main()
