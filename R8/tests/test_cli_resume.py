"""A frozen campaign must resume without reopening closed admission."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from genus_random.__main__ import main
from genus_random.contracts import LOCKS


class CampaignResumeTests(unittest.TestCase):
    def exercise(self, frozen):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            if frozen:
                for name in LOCKS:(root/name).write_text('{}')
            with patch('genus_random.campaign.Campaign') as campaign, \
                    patch('genus_random.qualification.qualify') as qualify, \
                    patch('genus_random.qualification.freeze') as freeze, \
                    contextlib.redirect_stdout(io.StringIO()):
                campaign.return_value.finalize.return_value={'confirmed':True}
                self.assertEqual(main(['--root',str(root),'run-all']),0)
                self.assertEqual(qualify.call_count,0 if frozen else 1)
                self.assertEqual(freeze.call_count,0 if frozen else 1)
                self.assertEqual(campaign.return_value.frozen.call_count,1 if frozen else 0)
                self.assertEqual([call.args[0] for call in campaign.return_value.search.call_args_list],[11,29,47])

    def test_frozen_resume_keeps_closed_admission_closed(self):self.exercise(True)
    def test_unfrozen_run_still_requires_admission(self):self.exercise(False)


if __name__=='__main__':unittest.main()
