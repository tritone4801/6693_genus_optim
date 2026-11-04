"""Synthetic clock/database faults; these are not native qualification."""
from pathlib import Path
import pytest
from auto_vlsi.common import ContractError, file_ref, write_json
from auto_vlsi.state import CampaignClock, StateStore


class FakeTime:
    def __init__(self):
        self.wall = 100000.
        self.tick = 500.
        self.boot = "test_boot_a"

    def clock(self, anchor=None):
        arguments = dict(wall=lambda: self.wall, boot_clock=lambda: self.tick, boot=lambda: self.boot)
        return CampaignClock(anchor, **arguments) if anchor else CampaignClock.start(**arguments)

    def advance(self, seconds):
        self.wall += seconds
        self.tick += seconds


def test_suspend_resume_and_cross_boot_do_not_renew_clock():
    t = FakeTime()
    c = t.clock()
    t.advance(1200)
    anchor = c.checkpoint()
    t.advance(1800)
    resumed = t.clock(anchor)
    assert resumed.elapsed() == 3000 and resumed.remaining() == 15000
    t.boot = "test_boot_b"
    t.tick = 10
    with pytest.raises(ContractError, match="Cross-boot"):
        t.clock(anchor).remaining()
    t.wall = anchor["started_utc"] + 100
    with pytest.raises(ContractError):
        t.clock(anchor).remaining()


def test_single_owner_stage_recovery_and_original_deadline(tmp_path):
    t = FakeTime()
    directory = tmp_path/"campaign"
    store = StateStore(directory, create=True, campaign_id="fixture", protocol_sha256="a"*64, clock=t.clock())
    with pytest.raises(ContractError, match="holds ownership"):
        StateStore(directory, clock=t.clock(store.metadata()["clock"]))
    store.register_trial("trial", "action", {"fixture": True}, {"reason": "fixture"})
    store.stage_intent("syn", "trial", "GENUS", "b"*64, {"fixture": True})
    store.stage_update("syn", "SUCCEEDED", receipt={"fixture": "actual_stage_artifact_would_be_checked_by_consumer"})
    t.advance(20)
    original = store.metadata()["clock"]["deadline_utc"]
    store.close()
    t.advance(200)
    with StateStore(directory, clock=t.clock(store_clock_anchor(directory))) as resumed:
        assert resumed.clock.anchor["deadline_utc"] == original
        assert resumed.clock.elapsed() == 220
        assert resumed.db.execute("SELECT state FROM stages WHERE stage_id='syn'").fetchone()[0] == "SUCCEEDED"
        resumed.stage_intent("c2", "trial", "C2", "c"*64, {"resume_from": "syn"})
        with pytest.raises(ContractError, match="terminal stage"):
            resumed.stage_update("syn", "RUNNING")
        assert resumed.db.execute("SELECT count(*) FROM stages WHERE kind='GENUS'").fetchone()[0] == 1


def store_clock_anchor(directory):
    import json, sqlite3
    db = sqlite3.connect(directory/"campaign.sqlite3")
    try:
        return json.loads(db.execute("SELECT value FROM metadata WHERE key='clock'").fetchone()[0])
    finally:
        db.close()


def test_single_flight_exact_cache_identity_and_cost_origin(tmp_path):
    t = FakeTime()
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="fixture", protocol_sha256="a"*64, clock=t.clock()) as store:
        one = store.proof_request("semantic_key", "trial1", "c1_1")
        two = store.proof_request("semantic_key", "trial2", "c1_2")
        assert one["disposition"] == "PRODUCER" and two["disposition"] == "WAIT"
        assert one["cost_origin_stage_id"] == two["cost_origin_stage_id"] == "c1_1"
        write_json(directory/"certificate.json", {"fixture": True, "not_a_native_certificate": True})
        ref = file_ref(directory/"certificate.json", logical_path="certificate.json")
        store.proof_complete("semantic_key", "c1_1", "PASS", ref)
        hit = store.proof_request("semantic_key", "trial3", "c1_3")
        assert hit["disposition"] == "CACHE_HIT"
        assert hit["cost_origin_stage_id"] == "c1_1"
        assert store.proof_request("changed_define_or_profile_key", "trial4", "c1_4")["disposition"] == "PRODUCER"
        (directory/"certificate.json").write_text("tampered")
        with pytest.raises(ContractError, match="changed"):
            store.proof_request("semantic_key", "trial5", "c1_5")


def test_sealed_state_and_replaced_deadline_are_rejected(tmp_path):
    t = FakeTime()
    directory = tmp_path/"campaign"
    with StateStore(directory, create=True, campaign_id="fixture", protocol_sha256="a"*64, clock=t.clock()) as store:
        store.append_event("FIXTURE", {"synthetic": True})
    t.advance(1)
    with pytest.raises(ContractError, match="original clock"):
        StateStore(directory, clock=t.clock())
    with StateStore(directory, clock=t.clock(store_clock_anchor(directory))) as store:
        store.seal({"outcome": "SYNTHETIC_TEST"})
    with pytest.raises(ContractError, match="sealed"):
        StateStore(directory, clock=t.clock(store_clock_anchor(directory)))
