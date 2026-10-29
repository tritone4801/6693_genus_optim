"""Durable standard-library storage, independent of all previous experiments.

API: canonical_json(value)->str; digest(value)->str; atomic_json(path,value);
FileLock(path); Ledger(path).events(), .append(event), .append_many(events).
Only a torn final JSONL suffix is ignored; append preserves it before repair.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import tempfile

PROTOCOL = "GENUS_ASAP7_SHA256_RANDOM_V1"


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _sync_directory(path):
    if os.name != "nt":
        descriptor = os.open(str(path), os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (canonical_json(value) + "\n").encode("utf-8")
    descriptor, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _sync_directory(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class FileLock:
    """Nonblocking OS lock; process death releases ownership automatically."""
    def __init__(self, path):
        self.path, self.stream = Path(path), None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open("a+b")
        self.stream.seek(0)
        self.stream.write(b"0")
        self.stream.flush()
        self.stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            self.stream.close()
            self.stream = None
            raise RuntimeError("Another owner holds " + str(self.path)) from error
        return self

    def __exit__(self, *_):
        if self.stream is not None:
            if os.name == "nt":
                import msvcrt
                self.stream.seek(0)
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_UN)
            self.stream.close()
            self.stream = None


class Ledger:
    def __init__(self, path):
        self.path = Path(path)

    def events(self):
        if not self.path.exists():
            return []
        rows = self.path.read_bytes().splitlines(keepends=True)
        result = []
        for index, row in enumerate(rows):
            if not row.endswith(b"\n"):
                if index == len(rows)-1:
                    break
                raise ValueError("Interior torn ledger record")
            event = json.loads(row)
            if not isinstance(event, dict):
                raise ValueError("A ledger record must be an object")
            result.append(event)
        return result

    def append(self, event):
        self.append_many([event])

    def append_many(self, events):
        events = list(events)
        if not events:
            return
        if any(not isinstance(row, dict) for row in events):
            raise ValueError("A ledger record must be an object")
        data = "".join(canonical_json(row) + "\n" for row in events).encode("utf-8")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(self.path.with_name(self.path.name + ".lock")):
            if self.path.exists():
                raw = self.path.read_bytes()
                if raw and not raw.endswith(b"\n"):
                    boundary = raw.rfind(b"\n") + 1
                    suffix = raw[boundary:]
                    recovery = self.path.with_name(self.path.name + ".torn." + hashlib.sha256(suffix).hexdigest()[:16])
                    if not recovery.exists():
                        with recovery.open("xb") as stream:
                            stream.write(suffix)
                            stream.flush()
                            os.fsync(stream.fileno())
                    with self.path.open("r+b") as stream:
                        stream.truncate(boundary)
                        stream.flush()
                        os.fsync(stream.fileno())
            with self.path.open("ab") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            _sync_directory(self.path.parent)
