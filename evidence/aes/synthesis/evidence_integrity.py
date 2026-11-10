"""Record, check, or safely unpack the durable continuation evidence."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import tarfile


MANIFEST = "FINAL_EVIDENCE.sha256"


def relative_path(name):
    path = PurePosixPath(name)
    if (not path.parts or path.is_absolute() or "\\" in name
            or any(ord(c) < 32 or c in ':*?"<>|' for c in name)
            or any(part == ".." or part.endswith((".", " ")) or PureWindowsPath(part).is_reserved()
                   for part in path.parts)):
        raise ValueError(f"Unsafe evidence path {name!r}")
    return path


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_manifest(root):
    rows = {}
    for line in (root/MANIFEST).read_text(encoding="utf-8").splitlines():
        sha, separator, name = line.partition("  ")
        path = relative_path(name).as_posix()
        if not separator or not re.fullmatch(r"[0-9a-f]{64}", sha) or path in rows:
            raise ValueError(f"Invalid manifest row for {name!r}")
        rows[path] = sha
    if not rows:
        raise ValueError("Empty evidence manifest")
    return rows


def bound_path(root, name):
    path = root/relative_path(name)
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
        raise ValueError(f"Evidence file is unavailable or outside the delivery root: {name}")
    return path


def record(root):
    rows = []
    for p in sorted(root.rglob("*")):
        name = p.relative_to(root).as_posix()
        if p.is_symlink():
            raise ValueError(f"Expanded evidence has a symbolic link: {name}")
        if not p.is_file() or name == MANIFEST:
            continue
        if p.name.endswith(".sqlite3-wal"):
            if p.stat().st_size:
                raise ValueError(f"Sealed database has uncheckpointed WAL data: {name}")
            continue
        if p.name.endswith(".sqlite3-shm") or "__pycache__" in p.parts:
            continue
        rows.append(f"{digest(bound_path(root, name))}  {name}\n")
    with (root/MANIFEST).open("x", encoding="utf-8", newline="\n") as f:
        f.writelines(rows)
    print(f"Bound {len(rows)} durable evidence files")


def check(root, rows):
    for name, sha in rows.items():
        if digest(bound_path(root, name)) != sha:
            raise ValueError(f"Checksum mismatch: {name}")
    print(f"Verified {len(rows)} durable evidence files")


def extract(root, rows, name, out):
    name = relative_path(name).as_posix()
    archive = bound_path(root, name)
    if name not in rows or out.is_relative_to(root) or out.exists():
        raise ValueError("Extraction requires a bound archive and a fresh destination outside the delivery")
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != rows[name]:
            raise ValueError(f"Archive checksum mismatch: {name}")
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:*") as tar:
            members, seen, links = [], set(), []
            for member in tar.getmembers():
                if member.isdir() and member.name in {".", "./"}:
                    continue
                member_path = relative_path(member.name)
                key = member_path.as_posix().casefold()
                if key in seen or key == "external_archive_links.json":
                    raise ValueError(f"Duplicate or reserved member: {member.name}")
                seen.add(key)
                if member.issym():
                    links.append({"path": member_path.as_posix(), "target": member.linkname})
                elif member.isdir() or member.isreg():
                    members.append((member, member_path))
                else:
                    raise ValueError(f"Unsupported archive member: {member.name}")
            out.mkdir(parents=True, exist_ok=False)
            for member, member_path in members:
                target = out/member_path
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with tar.extractfile(member) as src, target.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
            if links:
                (out/"EXTERNAL_ARCHIVE_LINKS.json").write_text(json.dumps(links, indent=2)+"\n", encoding="utf-8")
    print(f"Extracted {len(members)} file/directory entries and recorded {len(links)} link targets as metadata")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("delivery", type=Path)
    sub = p.add_subparsers(dest="operation", required=True)
    sub.add_parser("record")
    sub.add_parser("check")
    unpack = sub.add_parser("extract")
    unpack.add_argument("archive")
    unpack.add_argument("destination", type=Path)
    a = p.parse_args()
    root = a.delivery.resolve()
    if a.operation == "record":
        record(root)
    elif a.operation == "check":
        check(root, read_manifest(root))
    else:
        extract(root, read_manifest(root), a.archive, a.destination.resolve())


if __name__ == "__main__":
    main()
