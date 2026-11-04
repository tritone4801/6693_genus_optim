"""Durable independent acceptance and post-commit deadline observation.

The authoritative point is the VALIDATED_ACCEPTANCE SQLite transaction, after
all raw evidence and the independent validation artifact have been fsynced.
Its post-commit clock observation is persisted separately. A missing observation
is unresolved after a crash, never a favorable reconstructed acceptance.
"""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
import re
from .common import ContractError, canonical, check_ref, file_ref, finite, identity, read_json, write_json


def evidence_disposition(record):
    """Keep proof, measurement validity, hard feasibility and eligibility apart."""
    try:
        if record.get("validation_reasons") or record.get("semantic_validation_complete", True) is not True:
            return "REJECTED"
        proofs, m = record["proofs"], record["measurement"]
        valid = (proofs["c1"]["status"] in ("PASS_IDENTITY", "PASS_PROVEN") and
                 proofs["c2"]["status"] == "PASS_PROVEN" and
                 proofs["c1"]["coverage_complete"] is True and proofs["c2"]["coverage_complete"] is True and
                 m["valid"] is True and m["timing_coverage_valid"] is True)
        if not valid:
            return "REJECTED"
        area = Decimal(m["area_decimal"])
        if not area.is_finite() or area <= 0 or type(m["area"]) not in (int, float) or float(area) != m["area"]:
            raise ContractError("Numeric/authoritative decimal area disagree or are invalid")
        slack, tns = finite(m["setup_wns_ps"], "setup WNS"), finite(m["setup_tns_ps"], "setup TNS")
        if tns > 0:
            raise ContractError("Positive setup TNS is inconsistent")
        for p in (proofs["c1"], proofs["c2"]):
            if not re.fullmatch(r"[0-9a-f]{64}", p["cache_key"]) or not p["certificate_refs"]:
                raise ContractError("A verified proof needs a complete key and actual evidence")
        if m["hard_constraints_pass"] is True and (slack < 0 or tns != 0):
            raise ContractError("Hard feasibility contradicts actual timing")
        if m["hard_constraints_pass"] is True and slack >= 0 and tns == 0:
            return "ELIGIBLE"
        return "VERIFIED_INFEASIBLE"
    except (KeyError, TypeError, InvalidOperation, ValueError) as error:
        raise ContractError("Malformed independently validated trial record") from error


def fsync_owned_evidence(root, refs):
    """Flush only owned evidence; protected source technology is not rewritten."""
    root = Path(root).resolve()
    directories = set()
    seen = set()
    for ref in refs:
        if ref["path"] in seen:
            raise ContractError("Duplicate evidence path")
        seen.add(ref["path"])
        path = check_ref(root, ref)
        # The Windows CRT requires a writable descriptor for _commit/fsync.
        # No bytes are changed; native Linux can flush a read-only descriptor.
        with path.open("r+b" if os.name == "nt" else "rb") as stream:
            os.fsync(stream.fileno())
        directories.add(path.parent)
        check_ref(root, ref)
    if os.name != "nt":
        for directory in sorted(directories):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)


class DeadlineCommitter:
    def __init__(self, store, *, independent_consumer_id):
        self.store = store
        self.consumer_id = independent_consumer_id

    def commit(self, trial_id, validated_record, artifact_refs):
        desired = evidence_disposition(validated_record)
        root = self.store.root
        fsync_owned_evidence(root, artifact_refs)
        parent = root/"acceptance"/trial_id
        if not parent.resolve().is_relative_to(root/"acceptance"):
            raise ContractError("Acceptance path escaped campaign evidence root")
        parent.mkdir(parents=True, exist_ok=True)
        # A crash before the transaction may leave immutable uncommitted work.
        # Preserve it, then revalidate in a distinct charged attempt if time
        # remains. A committed unresolved transaction is never retried here.
        directory = parent/f"{len(list(parent.iterdir()))+1:04d}"
        directory.mkdir(exist_ok=False)
        validation = {"schema_version": "auto_vlsi.independent_validation.v1", "trial_id": trial_id,
            "consumer_id": self.consumer_id, "record": validated_record, "artifacts": artifact_refs,
            "desired_disposition": desired, "validated_elapsed_s": self.store.clock.elapsed()}
        write_json(directory/"validation.json", validation)
        validation_ref = file_ref(directory/"validation.json", logical_path=(directory/"validation.json").relative_to(root).as_posix())
        with self.store.transaction() as db:
            row = db.execute("SELECT state FROM trials WHERE trial_id=?", (trial_id,)).fetchone()
            if row is None or row["state"] in ("ACCEPTED", "REJECTED", "LATE", "ACCEPTANCE_PENDING"):
                raise ContractError("Trial is absent or already consumed")
            pending = {"disposition": "UNRESOLVED", "eligible_for_incumbent": False,
                       "validation": validation_ref, "independent_consumer_id": self.consumer_id}
            db.execute("UPDATE trials SET state='ACCEPTANCE_PENDING',acceptance=? WHERE trial_id=?",
                       (canonical(pending).decode(), trial_id))
            sequence = self.store._event(db, "VALIDATED_ACCEPTANCE", {"trial_id": trial_id,
                "validation": validation_ref, "desired_disposition": desired, "consumer_id": self.consumer_id})
        # Never use a worker timestamp or a pre-commit timestamp as completion.
        observed = self.store.clock.elapsed()
        late = observed > self.store.clock.BUDGET
        disposition = "LATE" if late else desired
        acceptance = {"disposition": disposition, "eligible_for_incumbent": disposition == "ELIGIBLE",
            "independent_consumer_id": self.consumer_id, "accepted_elapsed_s": observed,
            "evidence_durable": True, "validation": validation_ref,
            "authoritative_acceptance_event_sequence": sequence,
            "observed_after_durable_commit": True, "clock": self.store.clock.checkpoint(),
            "reasons": ["AUTHORITATIVE_COMMIT_FINISHED_AFTER_DEADLINE"] if late else []}
        # This immutable observation witnesses an already complete validation
        # transaction. It performs no proof, parsing, evidence repair or promotion
        # based on later facts. If it is missing after a crash, recovery excludes
        # the unresolved transaction instead of inferring an in-budget commit.
        write_json(directory/"commit_observation.json", acceptance)
        observation_ref = file_ref(directory/"commit_observation.json", logical_path=(directory/"commit_observation.json").relative_to(root).as_posix())
        acceptance["acceptance_receipt_sha256"] = observation_ref["sha256"]
        acceptance["observation"] = observation_ref
        with self.store.transaction() as db:
            db.execute("UPDATE trials SET state=?,acceptance=? WHERE trial_id=?",
                       ("ACCEPTED" if disposition in ("ELIGIBLE", "VERIFIED_INFEASIBLE") else disposition,
                        canonical(acceptance).decode(), trial_id))
            self.store._event(db, "ACCEPTANCE_OBSERVED", {"trial_id": trial_id, "acceptance": acceptance})
        return acceptance

    def reconcile(self, trial_id):
        row = self.store.db.execute("SELECT acceptance FROM trials WHERE trial_id=?", (trial_id,)).fetchone()
        if row is None or not row["acceptance"]:
            raise ContractError("No acceptance transaction exists")
        import json
        current = json.loads(row["acceptance"])
        validation = read_json(check_ref(self.store.root, current["validation"]))
        if validation["consumer_id"] != self.consumer_id or validation["trial_id"] != trial_id:
            raise ContractError("Independent validation consumer/trial binding changed")
        for ref in validation["artifacts"]:
            check_ref(self.store.root, ref)
        observation_path = check_ref(self.store.root, current["validation"]).parent/"commit_observation.json"
        if not observation_path.is_file():
            return {"disposition": "UNRESOLVED", "eligible_for_incumbent": False,
                    "reasons": ["MISSING_POST_COMMIT_OBSERVATION"]}
        observation = read_json(observation_path)
        if observation["validation"] != current["validation"] or observation["independent_consumer_id"] != self.consumer_id:
            raise ContractError("Post-commit observation binding changed")
        sequence = observation["authoritative_acceptance_event_sequence"]
        event = self.store.db.execute("SELECT payload FROM events WHERE sequence=? AND kind='VALIDATED_ACCEPTANCE'", (sequence,)).fetchone()
        if event is None or json.loads(event["payload"])["validation"] != current["validation"]:
            raise ContractError("Observation lacks its original durable acceptance event")
        if observation["clock"]["started_utc"] != self.store.clock.anchor["started_utc"] or observation["clock"]["deadline_utc"] != self.store.clock.anchor["deadline_utc"]:
            raise ContractError("Acceptance observation belongs to another clock")
        wanted = evidence_disposition(validation["record"])
        if observation["accepted_elapsed_s"] > self.store.clock.BUDGET:
            wanted = "LATE"
        if observation["disposition"] != wanted or observation["eligible_for_incumbent"] != (wanted == "ELIGIBLE"):
            raise ContractError("Post-commit disposition is inconsistent")
        ref = file_ref(observation_path, logical_path=observation_path.relative_to(self.store.root).as_posix())
        if "observation" in current and current["observation"] != ref:
            raise ContractError("Durable acceptance observation was modified")
        return dict(observation, observation=ref, acceptance_receipt_sha256=ref["sha256"])
