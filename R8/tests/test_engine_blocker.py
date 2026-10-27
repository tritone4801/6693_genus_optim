"""Production adapter must not bypass a retained admission stop via direct API."""
from pathlib import Path
import tempfile,unittest
from unittest.mock import Mock
from genus_random.engine import Engine
from genus_random.ledger import atomic_json

PROJECT=Path(__file__).resolve().parents[1]

class NativeBlockerBoundary(unittest.TestCase):
    def test_direct_adapter_stops_before_phase_or_transport(self):
        with tempfile.TemporaryDirectory(dir=PROJECT/'tests',prefix='.engine_blocker_') as folder:
            root=Path(folder)
            atomic_json(root/'runs/admission/blocker.json',{'active':True,'reason':'native precision unqualified'})
            engine=Engine(root)
            engine.budget=Mock();engine.remote=Mock()
            with self.assertRaisesRegex(ValueError,'Native admission remains blocked'):
                engine._run('must_not_launch',{}, {},'missing_phase',600,True)
            engine.budget.phase.assert_not_called()
            engine.remote.run.assert_not_called()

if __name__=='__main__':unittest.main()
