"""Versioned identities and durable, exclusive artifact publication."""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import tempfile


class ContractError(ValueError):
    pass


def canonical(value) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def identity(domain: str, value) -> str:
    return hashlib.sha256(domain.encode() + b"\0" + canonical(value)).hexdigest()


def sha256(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def file_ref(path, *, logical_path=None) -> dict:
    p = Path(path)
    return {"path": str(p) if logical_path is None else logical_path,
            "sha256": sha256(p), "bytes": p.stat().st_size}


def check_ref(root, ref) -> Path:
    logical = PurePosixPath(ref["path"])
    if logical.is_absolute() or ".." in logical.parts or "\\" in ref["path"]:
        raise ContractError("Artifact path escapes its bound root")
    p = (Path(root) / logical).resolve()
    if not p.is_relative_to(Path(root).resolve()) or file_ref(p, logical_path=ref["path"]) != ref:
        raise ContractError("Artifact identity changed: " + ref["path"])
    return p


def durable_bytes(path, data: bytes, *, replace=False):
    """fsync file and parent; exclusive link prevents accidentally replacing evidence."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(temporary, path)
        elif os.name == "nt":
            # On Windows rename is exclusive and atomic; linking is denied by
            # some workspace sandboxes even when ordinary writes are allowed.
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
            os.unlink(temporary)
        if os.name != "nt":
            parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(parent_fd)
            finally:
                os.close(parent_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_json(path, value, *, replace=False):
    durable_bytes(path, canonical(value), replace=replace)


def read_json(path):
    return json.loads(Path(path).read_bytes())


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ContractError("Invalid finite numeric field: " + name)
    return value
