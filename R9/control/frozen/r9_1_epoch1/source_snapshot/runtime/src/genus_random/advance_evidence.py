"""Bound local evidence paths for v3 consumers; no implicit original-root fallback."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import math
import re
from .deadlines import check_deadline

HASH = re.compile(r"[0-9a-f]{64}")


def relative(value):
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError("Artifact path must be a POSIX relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(p in {"..", "."} for p in value.split("/")):
        raise ValueError("Unsafe artifact path: " + value)
    return path.as_posix()


def sha(path):
    check_deadline()
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            check_deadline()
            h.update(data)
    check_deadline()
    return h.hexdigest()


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class EvidenceResolver:
    def __init__(self, root, path_mappings=None, *, external_roots=()):
        self.root = Path(root).resolve()
        self.allowed = (self.root,) + tuple(Path(p).resolve() for p in external_roots)
        self.mappings = dict(path_mappings or {})

    def path(self, value):
        if not isinstance(value, str):
            raise ValueError("Evidence path missing")
        key = value.replace("\\", "/")
        found = None
        for source in sorted(self.mappings, key=len, reverse=True):
            prefix = source.replace("\\", "/").rstrip("/")
            if key == prefix or key.startswith(prefix + "/"):
                found = Path(self.mappings[source]) / key[len(prefix):].lstrip("/")
                break
        if found is None:
            found = self.root / relative(key)
        elif not found.is_absolute():
            found = self.root / found
        actual = found.resolve()
        if not any(actual.is_relative_to(parent) for parent in self.allowed):
            raise ValueError("Evidence mapping escapes declared roots: " + value)
        if not actual.is_file():
            raise FileNotFoundError(value)
        return actual

    def bound(self, reference):
        if not isinstance(reference, dict) or not HASH.fullmatch(str(reference.get("sha256", ""))):
            raise ValueError("Exact path/SHA256 bound reference required")
        path = self.path(reference["path"])
        if sha(path) != reference["sha256"] or ("bytes" in reference and path.stat().st_size != reference["bytes"]):
            raise ValueError("Evidence bytes changed: " + reference["path"])
        return path

    def load(self, reference):
        return json.loads(self.bound(reference).read_text(encoding="utf-8"))


def ref(path, root):
    path = Path(path).resolve()
    return {"path": path.relative_to(Path(root).resolve()).as_posix(), "sha256": sha(path), "bytes": path.stat().st_size}
