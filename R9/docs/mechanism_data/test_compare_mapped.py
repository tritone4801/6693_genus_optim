"""Synthetic regression for complete named-port extraction; no native evidence."""
from pathlib import Path
import tempfile
import unittest

from compare_mapped import native_modules


class NamedPortExtraction(unittest.TestCase):
    def read(self,instance):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temporary:
            p=Path(temporary)/'fixture.v'
            p.write_text('module top(a,y);\n'+instance+'\nendmodule\n')
            return native_modules(p,1)['top']['instances']

    def test_first_port_without_space_before_parenthesis_is_preserved(self):
        r=self.read('AO22x1_ASAP7_75t_L g1(.A1 (a), .A2 (b), .B1(c), .B2(d), .Y (y));')
        self.assertEqual(list(r),['g1'])
        self.assertEqual(r['g1']['ports'],dict(A1='a',A2='b',B1='c',B2='d',Y='y'))

    def test_unparsed_or_duplicate_port_refused(self):
        for raw in ('INVx1_ASAP7_75t_L g1(.A(a), .Y(y), unexpected);',
                    'INVx1_ASAP7_75t_L g1(.A(a), .A(b), .Y(y));'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.read(raw)


if __name__=='__main__':unittest.main()
