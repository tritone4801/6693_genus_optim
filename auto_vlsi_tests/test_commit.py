"""Synthetic storage/deadline fixtures; not native proof or PPA evidence."""
from contextlib import contextmanager
import copy
import errno
from pathlib import Path
import pytest
from auto_vlsi.common import ContractError, file_ref
from auto_vlsi.commit import DeadlineCommitter, evidence_disposition
from auto_vlsi.state import StateStore
from auto_vlsi_tests.test_state import FakeTime


def record():
    return {"synthetic_fixture": True,
        "proofs": {k: {"status": "PASS_PROVEN", "coverage_complete": True, "cache_key": k.encode().hex().ljust(64, "0"),
                        "certificate_refs": ["synthetic_certificate_not_native"]} for k in ("c1", "c2")},
        "measurement": {"valid": True, "timing_coverage_valid": True, "area": 100., "area_decimal": "100.00000",
                        "setup_wns_ps": 0., "setup_tns_ps": 0., "hard_constraints_pass": True}}


def registered(tmp_path, t, store_class=StateStore):
    store = store_class(tmp_path/"campaign", create=True, campaign_id="fixture", protocol_sha256="a"*64, clock=t.clock())
    store.register_trial("trial", "action", {"synthetic_fixture": True}, {})
    (store.root/"evidence.txt").write_text("synthetic complete evidence\n")
    return store, file_ref(store.root/"evidence.txt", logical_path="evidence.txt")


def test_in_budget_durable_acceptance_and_unchanged_observation_recovery(tmp_path):
    t = FakeTime()
    store, ref = registered(tmp_path, t)
    try:
        consumer = DeadlineCommitter(store, independent_consumer_id="synthetic_consumer")
        result = consumer.commit("trial", record(), [ref])
        assert result["disposition"] == "ELIGIBLE" and result["eligible_for_incumbent"]
        assert consumer.reconcile("trial")["acceptance_receipt_sha256"] == result["acceptance_receipt_sha256"]
        (store.root/"evidence.txt").write_text("modified after acceptance")
        with pytest.raises(ContractError, match="changed"):
            consumer.reconcile("trial")
    finally:
        store.close()


def test_authoritative_commit_overrun_is_late_and_cannot_publish_winner(tmp_path):
    t = FakeTime()
    class DelayedStore(StateStore):
        delay = False
        @contextmanager
        def transaction(self):
            with super().transaction() as db:
                yield db
            if self.delay:
                self.delay = False
                t.advance(18001)
    store, ref = registered(tmp_path, t, DelayedStore)
    try:
        store.delay = True
        consumer = DeadlineCommitter(store, independent_consumer_id="synthetic_consumer")
        result = consumer.commit("trial", record(), [ref])
        assert result["disposition"] == "LATE" and not result["eligible_for_incumbent"]
        assert consumer.reconcile("trial")["disposition"] == "LATE"
    finally:
        store.close()


def test_crash_after_acceptance_transaction_without_time_observation_stays_unresolved(tmp_path, monkeypatch):
    t = FakeTime()
    store, ref = registered(tmp_path, t)
    try:
        from auto_vlsi import commit as module
        original = module.write_json
        def crash(path, value, **kwargs):
            if Path(path).name == "commit_observation.json":
                raise OSError(errno.ENOSPC, "synthetic disk-full interruption")
            return original(path, value, **kwargs)
        monkeypatch.setattr(module, "write_json", crash)
        consumer = DeadlineCommitter(store, independent_consumer_id="synthetic_consumer")
        with pytest.raises(OSError):
            consumer.commit("trial", record(), [ref])
        assert consumer.reconcile("trial")["disposition"] == "UNRESOLVED"
        assert store.db.execute("SELECT state FROM trials").fetchone()[0] == "ACCEPTANCE_PENDING"
    finally:
        store.close()


def test_proven_timing_miss_is_valid_but_unknown_proof_is_not_a_quality_label():
    r = record()
    r["measurement"].update(setup_wns_ps=-1, setup_tns_ps=-10, hard_constraints_pass=False)
    assert evidence_disposition(r) == "VERIFIED_INFEASIBLE"
    r["proofs"]["c2"]["status"] = "UNKNOWN"
    assert evidence_disposition(r) == "REJECTED"
    r = record()
    r["measurement"]["area_decimal"] = "99.99999"
    with pytest.raises(ContractError):
        evidence_disposition(r)


def test_independent_semantic_failure_cannot_be_overruled_by_positive_summaries():
    r = record()
    r["validation_reasons"] = ["C2 source/netlist composition changed"]
    assert evidence_disposition(r) == "REJECTED"
    r.pop("validation_reasons")
    r["semantic_validation_complete"] = False
    assert evidence_disposition(r) == "REJECTED"
