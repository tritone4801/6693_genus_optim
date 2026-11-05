"""Controller recovery fixtures; no synthetic evidence qualifies native entry."""
import pytest
pytest.importorskip("resource", reason="Linux-native controller recovery")
from auto_vlsi.controller import Session
from auto_vlsi.state import CampaignClock, StateStore


def test_completed_synthesis_recovery_never_launches_another_genus(tmp_path):
    class Recovered:
        def __init__(self):
            self.reconciled = []
        def launch(self, *args, **kwargs):
            raise AssertionError("Completed native synthesis was relaunched")
        def reconcile(self, stage):
            self.reconciled.append(stage)
            return {"state": "SUCCEEDED", "receipt": {"fixture": "completed_exact_netlist"}}
    with StateStore(tmp_path/"campaign", create=True, campaign_id="recovery_fixture", protocol_sha256="a"*64, clock=CampaignClock.start()) as store:
        store.stage_intent("original_genus", "trial", "GENUS", "b"*64, {"fixture": True})
        store.stage_update("original_genus", "SUCCEEDED", receipt={"fixture": True})
        session = Session.__new__(Session)
        session.store, session.root, session.runner = store, store.root, Recovered()
        assert session.execute("original_genus", "trial", "GENUS", {}, remaining_path=1) == {"fixture": "completed_exact_netlist"}
        assert session.runner.reconciled == ["original_genus"]
        assert store.db.execute("SELECT count(*) FROM stages WHERE kind='GENUS'").fetchone()[0] == 1
