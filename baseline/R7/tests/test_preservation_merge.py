"""Synthetic native-format boundary tests; no EDA invocation."""
import unittest
from tests.test_preservation import PreservationTests
from genus_random import preservation_merge as p


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.fixture=PreservationTests();self.fixture.setUp()
    def tearDown(self):self.fixture.tearDown()
    def text(self):
        text=self.fixture.text()
        text=text.replace('  (R) + 1 DFF /o_reg','     (G) + 2 DFF /alias_reg\n  (R) + 1 DFF /o_reg')
        extra=('Compared points are: Equivalent (reachable)\n'
               '  (G) + 1 DFF /o_reg\n  (G) + 2 DFF /alias_reg\n\n'
               '1 compared point(s) reported\n'
               'Compare results of instance/output/pin equivalences and/or sequential merge\n'
               'Compared points DFF Total\nEquivalent 1 1\n')
        return text.replace('SHA_LEC_REPORT_END comparison',extra+'SHA_LEC_REPORT_END comparison').replace('Number of EQ compare points: 2','Number of EQ compare points: 3')
    def parse(self,text):
        path=self.fixture.root/'native.log';path.write_text(text)
        return p.parse_receipt(path,self.fixture.binding,self.fixture.execution)
    def test_cross_and_independent_same_side_merge_accounting(self):
        result=self.parse(self.text())
        self.assertTrue(result['qualified'],result['diagnostics'])
        self.assertEqual((result['cross_compare_points'],result['merge_points'],result['compare_points']),(2,1,3))
        self.assertEqual(result['state_points'],1)
        self.assertIn('parser_implementation',result)
    def test_heading_missing_rejects_same_side_obligation(self):
        result=self.parse(self.text().replace('Compare results of instance/output/pin equivalences and/or sequential merge','Unknown report'))
        self.assertFalse(result['qualified']);self.assertIn('merge proof heading',str(result['diagnostics']))
    def test_alias_not_in_independent_merge_is_rejected(self):
        result=self.parse(self.text().replace('     (G) + 2 DFF /alias_reg','     (G) + 3 DFF /foreign_reg'))
        self.assertFalse(result['qualified']);self.assertIn('alias lacks',str(result['diagnostics']))
    def test_merge_failure_is_not_qualified(self):
        text=self.text().replace('Compared points are: Equivalent (reachable)\n  (G) + 1 DFF /o_reg\n  (G) + 2','Compared points are: Non-equivalent (reachable)\n  (G) + 1 DFF /o_reg\n  (G) + 2')
        result=self.parse(text);self.assertFalse(result['qualified']);self.assertTrue(result['credible_counterexample'])

if __name__=='__main__':unittest.main()
