"""One durable writer, immutable clocks, stage registry and campaign C1 cache."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import socket
import sqlite3
import time
import uuid
from .common import ContractError, canonical, check_ref, identity, read_json, write_json


def boot_id():
    if os.name != "posix":
        raise ContractError("Native campaign clock requires qualified Linux boot identity")
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def boottime():
    if not hasattr(time, "CLOCK_BOOTTIME"):
        raise ContractError("Suspend-aware CLOCK_BOOTTIME is unavailable")
    return time.clock_gettime(time.CLOCK_BOOTTIME)


class CampaignClock:
    BUDGET = 18000

    def __init__(self, anchor, *, wall=time.time, boot_clock=boottime, boot=boot_id):
        self.anchor, self.wall, self.boot_clock, self.boot = anchor, wall, boot_clock, boot
        if anchor["budget_s"] != self.BUDGET or anchor["deadline_utc"] != anchor["started_utc"] + self.BUDGET:
            raise ContractError("Immutable campaign deadline differs from the five-hour contract")
        self.highwater = anchor.get("last_elapsed_s", 0)

    @classmethod
    def start(cls, *, wall=time.time, boot_clock=boottime, boot=boot_id):
        now, started_boot = wall(), boot_clock()
        return cls({"schema_version": "auto_vlsi.clock.v1", "budget_s": cls.BUDGET,
                    "started_utc": now, "deadline_utc": now+cls.BUDGET,
                    "started_boottime": started_boot, "boot_id": boot(),
                    "clock": "CLOCK_BOOTTIME_and_UTC_conservative_max", "last_elapsed_s": 0},
                   wall=wall, boot_clock=boot_clock, boot=boot)

    def elapsed(self):
        wall_elapsed = self.wall()-self.anchor["started_utc"]
        if self.boot() == self.anchor["boot_id"]:
            elapsed = max(wall_elapsed, self.boot_clock()-self.anchor["started_boottime"], self.highwater)
        else:
            # An apparently forward RTC does not prove elapsed time across a
            # reboot. Preserve the original deadline and require reconciliation
            # rather than granting an unverified interval to another process.
            raise ContractError("Cross-boot deadline continuity is not established; campaign interrupted")
        self.highwater = max(self.highwater, elapsed)
        return elapsed

    def remaining(self):
        return max(0., min(self.BUDGET-self.elapsed(), self.anchor["deadline_utc"]-self.wall()))

    def checkpoint(self):
        return dict(self.anchor, last_elapsed_s=self.elapsed())

    def native_cutoffs(self):
        return {"deadline_utc": self.anchor["deadline_utc"], "deadline_boottime": self.boot_clock()+self.remaining(),
                "execution_boot_id": self.boot()}


class BoundedExecutionClock(CampaignClock):
    """Separately declared qualification/confirmation envelope, never main search."""
    def __init__(self, anchor, *, wall=time.time, boot_clock=boottime, boot=boot_id):
        budget = anchor.get("budget_s")
        if not isinstance(budget, (int, float)) or isinstance(budget, bool) or not 0 < budget < 7*86400:
            raise ContractError("Execution envelope must have an explicit finite bound")
        self.BUDGET = budget
        super().__init__(anchor, wall=wall, boot_clock=boot_clock, boot=boot)

    @classmethod
    def start_bounded(cls, seconds, *, wall=time.time, boot_clock=boottime, boot=boot_id):
        now = wall()
        return cls({"schema_version": "auto_vlsi.bounded_execution_clock.v1", "budget_s": seconds,
                    "started_utc": now, "deadline_utc": now+seconds,
                    "started_boottime": boot_clock(), "boot_id": boot(),
                    "clock": "CLOCK_BOOTTIME_and_UTC_conservative_max", "last_elapsed_s": 0},
                   wall=wall, boot_clock=boot_clock, boot=boot)


def _local_filesystem(path):
    if os.name != "posix":
        return "windows_development_only"
    path = Path(path).resolve()
    candidates = []
    for line in Path("/proc/mounts").read_text().splitlines():
        fields = line.split()
        mount = Path(fields[1].replace("\\040", " ")).resolve()
        if path.is_relative_to(mount):
            candidates.append((len(mount.parts), fields[2], str(mount)))
    if not candidates:
        raise ContractError("Unable to establish database filesystem")
    _, filesystem, mount = max(candidates)
    if filesystem in ("nfs", "nfs4", "cifs", "smbfs", "fuse.sshfs"):
        raise ContractError("SQLite/WAL must not be placed on a network filesystem")
    return filesystem


class StateStore:
    """The owner holds a process lock; every transaction also fences generation."""
    def __init__(self, directory, *, campaign_id=None, protocol_sha256=None, clock=None, create=False, context_kind="MAIN"):
        if context_kind not in ("MAIN", "QUALIFICATION", "CONFIRMATION", "COMPARISON", "COMPARISON_CONFIRMATION"):
            raise ContractError("Unknown bounded execution context")
        if create and context_kind in ("MAIN", "COMPARISON") and type(clock) is not CampaignClock:
            raise ContractError("Formal search requires exactly the immutable five-hour clock")
        if create and context_kind == "COMPARISON_CONFIRMATION" and (
                type(clock) is not BoundedExecutionClock or clock.BUDGET != 7200):
            raise ContractError("Continuation attribution requires its immutable two-hour clock")
        self.root = Path(directory).resolve()
        if create:
            self.root.mkdir(parents=True, exist_ok=False)
        elif not (self.root/"campaign.sqlite3").is_file():
            raise ContractError("Resume requires the original campaign database")
        filesystem = _local_filesystem(self.root)
        self.lock = (self.root/"controller.lock").open("a+b")
        self._locked = False
        try:
            if os.name == "nt":
                import msvcrt
                if self.lock.tell() == 0:
                    self.lock.write(b"0"); self.lock.flush()
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._locked = True
        except OSError as error:
            self.lock.close()
            raise ContractError("Another campaign controller still holds ownership") from error
        self.db = sqlite3.connect(self.root/"campaign.sqlite3", isolation_level=None, timeout=5)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA foreign_keys=ON")
        if self.db.execute("PRAGMA synchronous").fetchone()[0] != 2:
            self.close()
            raise ContractError("Durable SQLite synchronous setting is not active")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(sequence INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL, elapsed_s REAL NOT NULL, observed_utc REAL NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS stages(stage_id TEXT PRIMARY KEY, trial_id TEXT NOT NULL,
            kind TEXT NOT NULL, state TEXT NOT NULL, input_key TEXT NOT NULL,
            specification TEXT NOT NULL, supervisor TEXT, receipt TEXT);
        CREATE TABLE IF NOT EXISTS proofs(proof_key TEXT PRIMARY KEY, state TEXT NOT NULL,
            producer_stage_id TEXT NOT NULL, waiters TEXT NOT NULL, certificate TEXT,
            cost_origin_stage_id TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS trials(trial_id TEXT PRIMARY KEY, action_id TEXT UNIQUE NOT NULL,
            specification TEXT NOT NULL, state TEXT NOT NULL, acceptance TEXT);
        """)
        self.generation = None
        if create:
            if clock is None or not campaign_id or not protocol_sha256:
                self.close()
                raise ContractError("New campaign needs clock, ID and protocol identity")
            self.clock = clock
            metadata = {"schema_version": "auto_vlsi.state.v1", "campaign_id": campaign_id,
                        "context_kind": context_kind,
                        "protocol_sha256": protocol_sha256, "clock": clock.checkpoint(),
                        "generation": 0, "sealed": False, "filesystem": filesystem,
                        "sqlite_version": sqlite3.sqlite_version}
            self.db.execute("BEGIN IMMEDIATE")
            try:
                for key, value in metadata.items():
                    self.db.execute("INSERT INTO metadata VALUES(?,?)", (key, canonical(value).decode()))
                self.db.execute("COMMIT")
            except BaseException:
                self.db.execute("ROLLBACK")
                self.close()
                raise
        else:
            metadata = self.metadata()
            if metadata["sealed"]:
                self.close()
                raise ContractError("A sealed campaign cannot be resumed or reopened")
            if protocol_sha256 and protocol_sha256 != metadata["protocol_sha256"]:
                self.close()
                raise ContractError("Resume protocol identity changed")
            self.clock = clock or (CampaignClock(metadata["clock"]) if metadata["context_kind"] in ("MAIN", "COMPARISON")
                                   else BoundedExecutionClock(metadata["clock"]))
            if self.clock.anchor["started_utc"] != metadata["clock"]["started_utc"] or self.clock.anchor["deadline_utc"] != metadata["clock"]["deadline_utc"]:
                self.close()
                raise ContractError("Resume attempted to replace the original clock")
        self.db.execute("BEGIN IMMEDIATE")
        prior = json.loads(self.db.execute("SELECT value FROM metadata WHERE key='generation'").fetchone()[0])
        self.generation = prior+1
        self.db.execute("UPDATE metadata SET value=? WHERE key='generation'", (canonical(self.generation).decode(),))
        self.db.execute("COMMIT")
        self.append_event("CONTROLLER_ACQUIRED", {"generation": self.generation, "pid": os.getpid()})

    def metadata(self):
        return {r["key"]: json.loads(r["value"]) for r in self.db.execute("SELECT * FROM metadata")}

    @contextmanager
    def transaction(self):
        if not self._locked:
            raise ContractError("Writer is no longer the campaign owner")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current = json.loads(self.db.execute("SELECT value FROM metadata WHERE key='generation'").fetchone()[0])
            sealed = json.loads(self.db.execute("SELECT value FROM metadata WHERE key='sealed'").fetchone()[0])
            if current != self.generation or sealed:
                raise ContractError("Stale controller generation or sealed campaign")
            yield self.db
            checkpoint = self.clock.checkpoint()
            self.db.execute("UPDATE metadata SET value=? WHERE key='clock'", (canonical(checkpoint).decode(),))
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def _event(self, db, kind, payload):
        cursor = db.execute("INSERT INTO events(kind,elapsed_s,observed_utc,payload) VALUES(?,?,?,?)",
            (kind, self.clock.elapsed(), self.clock.wall(), canonical(payload).decode()))
        return cursor.lastrowid

    def append_event(self, kind, payload):
        with self.transaction() as db:
            return self._event(db, kind, payload)

    def register_trial(self, trial_id, action_id, specification, decision):
        with self.transaction() as db:
            db.execute("INSERT INTO trials VALUES(?,?,?,?,NULL)",
                       (trial_id, action_id, canonical(specification).decode(), "RESERVED"))
            return self._event(db, "ACTION_RESERVED", {"trial_id": trial_id, "action_id": action_id, "decision": decision})

    def stage_intent(self, stage_id, trial_id, kind, input_key, specification):
        with self.transaction() as db:
            if self.clock.remaining() <= 0:
                raise ContractError("Campaign deadline has expired")
            db.execute("INSERT INTO stages VALUES(?,?,?,?,?,?,NULL,NULL)",
                       (stage_id, trial_id, kind, "LAUNCH_INTENT", input_key, canonical(specification).decode()))
            return self._event(db, "STAGE_LAUNCH_INTENT", {"stage_id": stage_id, "specification": specification})

    def stage_update(self, stage_id, state, *, supervisor=None, receipt=None):
        with self.transaction() as db:
            previous = db.execute("SELECT * FROM stages WHERE stage_id=?", (stage_id,)).fetchone()
            if previous is None:
                raise ContractError("Stage was not durably registered before launch")
            if previous["state"] in ("SUCCEEDED", "FAILED", "TIMEOUT", "CANCELLED", "NOT_RUN"):
                raise ContractError("A terminal stage cannot be relaunched or overwritten")
            db.execute("UPDATE stages SET state=?,supervisor=COALESCE(?,supervisor),receipt=COALESCE(?,receipt) WHERE stage_id=?",
                (state, canonical(supervisor).decode() if supervisor is not None else None,
                 canonical(receipt).decode() if receipt is not None else None, stage_id))
            return self._event(db, "STAGE_STATE", {"stage_id": stage_id, "state": state, "supervisor": supervisor, "receipt": receipt})

    def proof_request(self, key, trial_id, producer_stage_id):
        """Transactional single-flight; the shared work retains one cost origin."""
        with self.transaction() as db:
            row = db.execute("SELECT * FROM proofs WHERE proof_key=?", (key,)).fetchone()
            if row is None:
                db.execute("INSERT INTO proofs VALUES(?,?,?,?,NULL,?)", (key, "PENDING", producer_stage_id,
                            canonical([trial_id]).decode(), producer_stage_id))
                disposition = "PRODUCER"
                certificate = None
                origin = producer_stage_id
            else:
                waiters = json.loads(row["waiters"])
                if trial_id not in waiters:
                    waiters.append(trial_id)
                    db.execute("UPDATE proofs SET waiters=? WHERE proof_key=?", (canonical(waiters).decode(), key))
                disposition = "CACHE_HIT" if row["state"] == "PASS" else "WAIT" if row["state"] == "PENDING" else row["state"]
                certificate = json.loads(row["certificate"]) if row["certificate"] else None
                if certificate is not None:
                    check_ref(self.root, certificate)
                origin = row["cost_origin_stage_id"]
            self._event(db, "C1_DEPENDENCY", {"key": key, "trial_id": trial_id, "disposition": disposition,
                                             "cost_origin_stage_id": origin})
            return {"disposition": disposition, "certificate": certificate, "cost_origin_stage_id": origin}

    def proof_complete(self, key, producer_stage_id, status, certificate_ref):
        if status not in ("PASS", "NEQ", "UNKNOWN", "TIMEOUT", "INFRA_ERROR"):
            raise ContractError("Unknown C1 completion state")
        check_ref(self.root, certificate_ref)
        with self.transaction() as db:
            row = db.execute("SELECT * FROM proofs WHERE proof_key=?", (key,)).fetchone()
            if row is None or row["producer_stage_id"] != producer_stage_id or row["state"] != "PENDING":
                raise ContractError("C1 producer or pending-state identity differs")
            db.execute("UPDATE proofs SET state=?,certificate=? WHERE proof_key=?", (status, canonical(certificate_ref).decode(), key))
            return self._event(db, "C1_COMPLETE", {"key": key, "status": status, "certificate": certificate_ref,
                                                  "cost_origin_stage_id": producer_stage_id})

    def events(self):
        return [{"sequence": r["sequence"], "kind": r["kind"], "elapsed_s": r["elapsed_s"],
                 "observed_utc": r["observed_utc"], "payload": json.loads(r["payload"])}
                for r in self.db.execute("SELECT * FROM events ORDER BY sequence")]

    def export_events(self, destination):
        # JSONL is a deterministic export, never another mutable history.
        from .common import durable_bytes
        durable_bytes(destination, b"".join(canonical(e) for e in self.events()))

    def seal(self, outcome):
        with self.transaction() as db:
            self._event(db, "CAMPAIGN_SEALED", outcome)
            db.execute("UPDATE metadata SET value='true' WHERE key='sealed'")

    def close(self):
        if getattr(self, "db", None) is not None:
            self.db.close()
            self.db = None
        if getattr(self, "lock", None) is not None and self._locked:
            if os.name == "nt":
                import msvcrt
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock, fcntl.LOCK_UN)
            self._locked = False
        if getattr(self, "lock", None) is not None:
            self.lock.close()
            self.lock = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
