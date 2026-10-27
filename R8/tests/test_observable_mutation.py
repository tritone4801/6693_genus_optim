"""The checker-control wrapper changes one public bit and no inner design."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('mutate_observable',ROOT/'verification/mutate_observable.py')
mutation=importlib.util.module_from_spec(spec);spec.loader.exec_module(mutation)


class ObservableMutationTests(unittest.TestCase):
    def test_actual_nonansi_sha32_interface_and_exact_inner_body(self):
        # Use the exact locked public declaration without changing original RTL.
        source=(ROOT/'vendor/tutorial_genus/sources/sha256.v').read_bytes().decode()
        ports,span=mutation.public_ports(source,'sha256')
        text,metadata=mutation.mutation_text(source,'sha256','read_data[0]')
        copied=source[:span[0]]+'sha256__negative_inner'+source[span[1]:]
        self.assertTrue(text.startswith(copied))
        wrapper=text[len(copied):]
        self.assertEqual(wrapper.count('~'),1)
        self.assertIn('assign read_data[0] = ~negative_raw_read_data[0];',wrapper)
        self.assertEqual(len([line for line in wrapper.splitlines() if 'assign read_data[' in line]),32)
        self.assertIn('.reset_n(reset_n)',wrapper);self.assertIn('.error(error)',wrapper)
        self.assertEqual([row['name'] for row in ports],['clk','reset_n','cs','we','address','write_data','read_data','error'])
        self.assertEqual(metadata['mutation']['expected_failed_po'],'/read_data[0]')

    def test_actual_tiny_mapped_nonansi_and_ansi_equivalent_ports(self):
        mapped=(ROOT/'runs/remote/asap7_discovery_002/native/discovery_final.v').read_text()
        original=(ROOT/'runs/remote/asap7_discovery_002/native/discovery_fixture.v').read_text()
        ports,_=mutation.public_ports(mapped,'sha_discovery');ansi,_=mutation.public_ports(original,'sha_discovery')
        self.assertEqual(ports,ansi)
        text,_=mutation.mutation_text(mapped,'sha_discovery','comb[0]')
        self.assertEqual(text.count('~'),1)
        self.assertIn('.q(q)',text)

    def test_scalar_and_ascending_vectors(self):
        text='module t(input c,input [0:3] a,output x,output [0:3] q);assign x=c;assign q=a;endmodule\r\n'
        copied,_=mutation.mutation_text(text,'t','q[2]')
        self.assertIn('assign q[2] = ~negative_raw_q[2];',copied)
        self.assertIn('output [0:3] q;',copied)
        scalar,_=mutation.mutation_text(text,'t','x')
        self.assertIn('assign x = ~negative_raw_x;',scalar)
        for selected in ('c','a[0]','q','q[4]','x[0]'):
            with self.subTest(selected=selected):
                with self.assertRaises(ValueError):mutation.mutation_text(text,'t',selected)

    def test_actual_preparation_is_immutable_and_rechecks_bytes(self):
        temp_root=ROOT/'runs/software_test_tmp';temp_root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=temp_root) as directory:
            directory=Path(directory);original=directory/'original.v';original.write_bytes(b'module t(input d,output q);assign q=d;endmodule\r\n')
            before=original.read_bytes();output=directory/'negative.v'
            receipt=mutation.prepare(original,output,'t','q')
            self.assertEqual(original.read_bytes(),before)
            self.assertEqual(mutation.verify_mutation(receipt),receipt)
            self.assertTrue(output.read_bytes().startswith(before.replace(b'module t(',b'module t__negative_inner(')))
            with self.assertRaises(FileExistsError):mutation.prepare(original,output,'t','q')
            with self.assertRaises(ValueError):mutation.prepare(original,original,'t','q')
            output.write_bytes(output.read_bytes()+b'// extra change\n')
            with self.assertRaises(ValueError):mutation.verify_mutation(receipt)


if __name__=='__main__':unittest.main()
