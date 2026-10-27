"""All three scientific parsers are real; exact R1 bytes are read-only.

The physical-model premise is explicitly synthetic/conditional. Passing these
tests is not actual R3 model/readiness qualification or a new PPA observation.
"""
from pathlib import Path
import os,tempfile,unittest
from tests.parent_raw_science_fixture import build_parent_raw_fixture,PROJECT
from genus_random import science_validation as s


class RawScientificParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent=os.environ.get('SHA256_R1_FIXTURE_ROOT')
        if not parent:raise RuntimeError('Explicit SHA256_R1_FIXTURE_ROOT required; no implicit parent/PDK fallback')
        cls.temp=tempfile.TemporaryDirectory(prefix='r3_raw_science_software_')
        # The current runtime is a scoped fixture input, not an external
        # working-directory fallback accepted by the model evidence resolver.
        runtime=Path(cls.temp.name)/'tools/remote_operation.py'
        runtime.parent.mkdir(parents=True,exist_ok=True)
        runtime.write_bytes((PROJECT/'tools/remote_operation.py').read_bytes())
        cls.fixture=build_parent_raw_fixture(cls.temp.name,parent)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_unmocked_functional_metrics_LEC_and_equivalent_baseline_full_path(self):
        f=self.fixture
        result=s.validate_fixed_evidence(f['root'],f['context'],f['sequence'],[])
        self.assertEqual(result['baseline_admission'],'passed')
        self.assertEqual(result['fixed_validation_status'],'complete')
        self.assertTrue(result['repeatability']['passed'])
        self.assertEqual(len(result['trials']),5)
        self.assertTrue(all(x['measurement']['coverage_complete'] for x in result['trials']))
        self.assertTrue(all(x['preservation']['qualified'] for x in result['trials']))
        self.assertEqual(result['repeatability']['meaning'],'repeatability admission thresholds; not statistical confidence')


if __name__=='__main__':unittest.main()
