import copy
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from settings_readback import expected_settings,check_settings
try:import tkinter
except ImportError:tkinter=None

class SettingTests(unittest.TestCase):
    def setUp(self):
        self.script=ROOT/'adapter/run.tcl'
        self.plan={'power_grid_mode':'original_rules_ring_stripe_core_pin_v1',
          'settings':{'cts_buffers':['BUF1','BUF2'],'cts_inverters':['INV1','INV2']}}
        self.rows=expected_settings(self.script,self.plan)
        self.log='\n'.join('R9_SETTING {%s} requested {%s} actual {%s}'%(a,v,v) for a,v in self.rows)
    def test_all_actual_settings_match_frozen_program(self):
        result=check_settings(self.log,self.script,self.plan)
        self.assertGreater(result['count'],45);self.assertEqual(result['count'],len(self.rows))
    def test_units_and_boolean_readback_equivalence(self):
        log=self.log.replace('requested {100ps} actual {100ps}','requested {100ps} actual {0.1ns}')
        log=log.replace('requested {false} actual {false}','requested {false} actual {0}')
        self.assertTrue(check_settings(log,self.script,self.plan)['complete'])
    def test_missing_extra_changed_and_reordered_cell_list_fail(self):
        for log in ('\n'.join(self.log.splitlines()[1:]),self.log+'\n'+self.log.splitlines()[0],
                    self.log.replace('actual {BUF1 BUF2}','actual {BUF2 BUF1}'),
                    self.log.replace('actual {100ps}','actual {200ps}')):
            with self.assertRaises(ValueError):check_settings(log,self.script,self.plan)
    @unittest.skipUnless(tkinter,'Tcl interpreter required')
    def test_tcl_rejects_actual_mismatch_before_tool_stage_continues(self):
        t=tkinter.Tcl();source=self.script.read_text();t.eval(source[source.index('proc r9_require'):source.index('proc r9_flat')])
        t.eval('proc set_db {a v} {}; proc get_db {a} {return $::fake_actual}; proc puts {args} {}')
        for attr,wanted,actual in [('cts_target_skew','100ps','0.1ns'),('opt_useful_skew','false','0'),('cts_buffer_cells','BUF1 BUF2','BUF1 BUF2')]:
            t.setvar('fake_actual',actual);t.call('r9_set',attr,wanted)
        t.setvar('fake_actual','true')
        with self.assertRaises(tkinter.TclError):t.call('r9_set','opt_useful_skew','false')
        t.setvar('fake_actual','200ps')
        with self.assertRaises(tkinter.TclError):t.call('r9_set','cts_target_skew','100ps')

if __name__=='__main__':unittest.main()
