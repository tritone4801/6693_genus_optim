"""Only the explicitly authorized R4 protocol is added; no gate is bypassed."""
from pathlib import Path
import tempfile
import unittest

from tests.science_fixture import ScienceFixture
from genus_random import science_validation as science


class R4ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='r4_protocol_software_')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.fixture=ScienceFixture(self.root,protocol='SHA256_ASAP7_CONTINUE_20261025_R4')

    def test_authorized_R4_context_is_accepted_but_actual_owner_remains_required(self):
        resolved=science._context(self.root,self.fixture.context)
        self.assertEqual(resolved[1]['protocol_id'],'SHA256_ASAP7_CONTINUE_20261025_R4')
        self.assertEqual(resolved[2]['technology_status'],'qualified_revised')
        self.assertEqual(resolved[3]['clock']['period_s'],1e-9)
        with self.assertRaisesRegex(ValueError,'actual v3 budget root required'):
            science.validate_fixed_evidence(self.root,self.fixture.context,self.fixture.sequence,[])

    def test_unknown_protocol_still_rejected_before_scientific_admission(self):
        self.fixture.context['protocol_id']='SHA256_ASAP7_UNKNOWN_PROTOCOL'
        with self.assertRaisesRegex(ValueError,'context required'):
            science.validate_fixed_evidence(self.root,self.fixture.context,self.fixture.sequence,[])
