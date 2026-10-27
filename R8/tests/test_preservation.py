"""Explicit synthetic native-format fixtures; no Conformal is executed."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from genus_random import preservation as p

ROOT=Path(__file__).resolve().parents[1]


class PreservationTests(unittest.TestCase):
    def setUp(self):
        base=ROOT/'runs/software_test_tmp';base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base);self.root=Path(self.temp.name)
        (self.root/'flow').mkdir();(self.root/'flow/prove_template.do').write_bytes((ROOT/'flow/prove_template.do').read_bytes())
        self.rtl=self.root/'golden.v';self.rtl.write_text('module tiny(input clk,input reset_n,input d,output reg o); always @(posedge clk or negedge reset_n) if(!reset_n)o<=0;else o<=d; endmodule\n')
        self.netlist=self.root/'final.v';self.netlist.write_text('module tiny(input clk,input reset_n,input d,output o); DFF u(.D(d),.Q(o),.RN(reset_n),.CK(clk)); endmodule\n')
        self.libs=[]
        for i in range(5):
            lib=self.root/f'library{i}.lib';lib.write_text(f'library(fake{i}) {{}}\n');self.libs.append(lib)
        self.binding=p.prepare_proof(self.root,self.root/'proof','tiny',[self.rtl],self.netlist,self.libs,'production')
        self.execution={'execution_status':'completed','exit_code':0,'remaining_owned':[],
                        'elapsed_seconds':1,'argv':self.binding['argv']}
    def tearDown(self):self.temp.cleanup()

    def text(self,*,failure=False,omit=None):
        equivalent='Non-equivalent' if failure else 'Equivalent (reachable)'
        pair=lambda kind,name,status:f'Compared points are: {status}\n  (G) + 1 {kind} /{name}\n  (R) + 1 {kind} /{name}\n\n'
        contents={'setup_design':'Golden/Revised top tiny\n','outputs_golden':'PO /o\n','outputs_revised':'PO /o\n',
            'blackboxes_golden':'0 blackboxes\n','blackboxes_revised':'0 blackboxes\n','floating':'No undriven signals\n',
            'mapped_golden':'DFF /o_reg\n','mapped_revised':'DFF /o_reg\n',
            'unmapped_golden':'0 unmapped points\n','unmapped_revised':'0 unmapped points\n',
            'comparison':pair('PO','o',equivalent)+pair('DFF','o_reg','Equivalent (reachable)')+'2 compared point(s) reported\n',
            'verification':('1. Non-standard modeling options used: 0\n2. Incomplete verification: 0\n'
                '3. User modification to design: 0\n4. Clock domain crossing checks recommended: 0\n5. Design ambiguity: 0\n'
                'All primary outputs are mapped: yes\nAll mapped points are added as compare points: yes\nAll compared points are compared: yes\n'
                '6. Compare Results: '+('FAIL:NONEQ' if failure else 'PASS')+'\nNumber of EQ compare points: 2\n'
                'Number of NON-EQ compare points: 0\nNumber of Aborted compare points: 0\nNumber of Uncompared compare points : 0\n')}
        lines=['// LEC version 21.20-s200 (native-format SOFTWARE FIXTURE)','SHA_LEC_BEGIN']
        for name,content in contents.items():
            if name==omit:continue
            lines+=['SHA_LEC_REPORT_BEGIN '+name,content.rstrip(),'SHA_LEC_REPORT_END '+name]
        lines+=['SHA_LEC_PROOF_COMPLETE']
        return '\n'.join(lines)+'\n'

    def parse(self,text=None,execution=None,binding=None):
        log=self.root/'native_fixture.log';log.write_text(self.text() if text is None else text)
        return p.parse_receipt(log,binding or self.binding,execution or self.execution)

    def test_exact_flat_preparation_no_implicit_scope_changes(self):
        text=Path(self.binding['dofile']['path']).read_text()
        # The native tool starts in VPX mode: '#' is not a comment until Tcl
        # mode has actually been entered (actual tiny proof001 failed here).
        self.assertEqual(text.splitlines()[0],'tclmode')
        self.assertEqual(text.count('compare -threads 1,8'),1)
        self.assertIn('read_library ',text);self.assertIn('-liberty -both',text)
        self.assertIn('-sv09 -noelaborate -Golden',text);self.assertIn('-verilog95 -noelaborate -Revised',text)
        self.assertIn('report_mapped_points -summary',text)
        self.assertNotIn('report_mapped_points -class full -long',text)
        for forbidden in ('set flatten model','add pin constraint','write_hier_compare','read_sdc','set_case_analysis'):
            self.assertNotIn(forbidden,text)
        self.assertEqual(self.binding['expected_output_bits'],['o'])
        self.assertEqual(p.output_bits([ROOT/'vendor/tutorial_genus/sources/sha256.v'],'sha256'),
                         [f'read_data[{i}]' for i in range(31,-1,-1)]+['error'])

    def test_complete_native_scope_required(self):
        result=self.parse();self.assertEqual(result['status'],'pass',result['diagnostics'])
        self.assertEqual(result['state_points'],1);self.assertEqual(result['public_output_bits'],1)
        for omitted in ('comparison','verification','blackboxes_revised','unmapped_golden'):
            with self.subTest(omitted=omitted):self.assertEqual(self.parse(self.text(omit=omitted))['status'],'inconclusive')
        self.assertEqual(self.parse(self.text(omit='comparison'))['preservation_status'],'inconclusive')
        self.assertEqual(self.parse(self.text().replace('2 compared point(s)','3 compared point(s)'))['status'],'inconclusive')

    def test_failed_bound_production_point_survives_timeout_or_nonzero(self):
        for execution in ({**self.execution,'execution_status':'timeout','exit_code':-15},
                          {**self.execution,'execution_status':'tool_error','exit_code':16},
                          {**self.execution,'committed_before_deadline':False}):
            text=self.text(failure=True).split('SHA_LEC_REPORT_END comparison')[0]
            text+='Compared points are: Equivalent (reachable)\n (G) + 9 DFF /partial\n'
            result=self.parse(text,execution)
            self.assertEqual(result['status'],'mismatch',result['diagnostics'])
            self.assertTrue(result['credible_counterexample'])

    def test_negative_role_is_diagnostic_and_unexpected_pass_rejected(self):
        binding=copy.deepcopy(self.binding);binding['role']='negative_control'
        result=self.parse(self.text(failure=True),{**self.execution,'execution_status':'tool_error','exit_code':16},binding)
        self.assertEqual(result['status'],'mismatch');self.assertFalse(result['credible_counterexample'])
        self.assertTrue(result['expected_negative_control']);self.assertFalse(result['qualified'])
        self.assertEqual(self.parse(binding=binding)['status'],'inconclusive')

    def test_no_blackbox_unexplained_state_or_output_omission_pass(self):
        for text in (self.text().replace('0 blackboxes','1 blackboxes'),
                     self.text().replace('0 unmapped points','1 unmapped points'),
                     self.text().replace('PO /o','PO /unrelated'),
                     self.text().replace('2 compared point(s)','0 compared point(s)')):
            self.assertEqual(self.parse(text)['status'],'inconclusive')

    def test_changed_input_and_tool_binding_cannot_be_credible_failure(self):
        self.netlist.write_text(self.netlist.read_text()+'// changed\n')
        result=self.parse(self.text(failure=True));self.assertEqual(result['status'],'inconclusive')
        self.assertFalse(result['credible_counterexample'])
        self.assertIn('bytes changed',result['diagnostics'][0])

    def test_constant_output_needs_both_actual_native_exports(self):
        binding=copy.deepcopy(self.binding);binding['known_constant_outputs']={'o':0}
        text=self.text().replace('PO /o','PO /extra')
        # Keep a proved state point and omit PO o; o can enter scope only through
        # two exact native unconditional constant assignments.
        text=self.text().replace('PO /o','DFF /o_alias')
        golden=self.root/'proof/golden_native.v';revised=self.root/'proof/revised_native.v'
        golden.write_text("module tiny(output o);assign o=1'b0;endmodule\n")
        self.assertEqual(self.parse(text,binding=binding)['status'],'inconclusive')
        revised.write_text("module tiny(output o);assign o=1'b0;endmodule\n")
        self.assertEqual(self.parse(text,binding=binding)['status'],'pass')
        revised.write_text("module tiny(output o);assign o=1'b1;endmodule\n")
        self.assertEqual(self.parse(text,binding=binding)['status'],'inconclusive')

    def test_observed_native_empty_blackbox_inventory_is_exact(self):
        text=self.text()
        for side in ('Golden','Revised'):
            text=text.replace('0 blackboxes','// Command: report_black_box -detail -class full -'+side+'\n0',1)
        text=text.replace('SHA_LEC_REPORT_END blackboxes_golden','// Command: puts "SHA_LEC_REPORT_END blackboxes_golden"\nSHA_LEC_REPORT_END blackboxes_golden')
        self.assertEqual(self.parse(text)['status'],'pass')
        self.assertEqual(self.parse(text.replace('-class full -Golden','-class user -Golden'))['status'],'inconclusive')
        self.assertEqual(self.parse(text.replace('full -Golden\n0','full -Golden\n 1 BBOX /unresolved\n0'))['status'],'inconclusive')

    def test_combinational_only_native_and_source_scope(self):
        self.rtl.write_text('module tiny(input d,output o);assign o=d;endmodule\n')
        self.netlist.write_text('module tiny(input d,output o);assign o=d;endmodule\n')
        binding=p.prepare_proof(self.root,self.root/'comb_proof','tiny',[self.rtl],self.netlist,self.libs,'production')
        text=self.text().replace('Golden/Revised top tiny','Primitives      Golden    Revised\nINPUT 1 1\nOUTPUT 1 1')
        text=text.replace('Compared points are: Equivalent (reachable)\n  (G) + 1 DFF /o_reg\n  (R) + 1 DFF /o_reg\n\n','')
        text=text.replace('2 compared point(s)','1 compared point(s)')
        text=text.replace('Number of EQ compare points: 2','Number of EQ compare points: 1')
        execution={**self.execution,'argv':binding['argv']}
        result=self.parse(text,execution,binding)
        self.assertEqual(result['status'],'pass',result['diagnostics']);self.assertEqual(result['state_points'],0)
        self.assertEqual(self.parse(text.replace('OUTPUT 1 1','OUTPUT 1 1\nDFF 1 1'),execution,binding)['status'],'inconclusive')


if __name__=='__main__':unittest.main()
