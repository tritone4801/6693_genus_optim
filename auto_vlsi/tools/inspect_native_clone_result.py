"""Retain public-design proof stdout and narrow scope diagnostics only."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
if root.parent != Path("/workdir/sh4801_codex_EECS6693_DA1_20261016_R2") or not root.name.startswith("AUTO_VLSI_NATIVE_"):
    raise RuntimeError("Unexpected native result root")
os.sched_setaffinity(0, {0, 1, 2, 3})
stage = root/"qualification/stages/c1_original_clone"
job = root/"qualification/jobs/c1_original_clone"
raw = (stage/"stdout.log").read_bytes()
if len(raw) > 32*1024**2:
    raise RuntimeError("Unexpected proof stdout size")
lines = raw.decode().splitlines()
indices = set()
for n, line in enumerate(lines):
    if re.search(r"disabled|multiple clock|direct feedback|F13|unmapped key points|X assignment|clocks in", line, re.I):
        indices.update(range(max(0, n-2), min(len(lines), n+4)))
native_exports = []
for name in ("golden_native.v", "revised_native.v"):
    path = job/name
    text = path.read_text()
    export_lines = text.splitlines()
    selected = set()
    for n, line in enumerate(export_lines):
        if re.search(r"reg_update[._/].*i\b|\bi_reg\b|\bi\s*\[|\binteger\s+i\b", line):
            selected.update(range(max(0, n-3), min(len(export_lines), n+5)))
    native_exports.append({"path": str(path), "bytes": path.stat().st_size,
        "scope_excerpt": [{"line": n+1, "text": export_lines[n]} for n in sorted(selected)[:180]]})
data = {"schema_version": "auto_vlsi.native_clone_diagnostic.v1", "root": str(root),
    "stdout": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "base64": base64.b64encode(raw).decode()},
    "proof_binding": json.loads((job/"binding.json").read_text()), "script": (job/"proof.do").read_text(),
    "independent_result": json.loads((job/"independent_proof.json").read_text()),
    "stage_receipt": json.loads((stage/"receipt.json").read_text()),
    "diagnostic_lines": [{"line": n+1, "text": lines[n]} for n in sorted(indices)[:200]],
    "native_export_excerpts": native_exports}
print(json.dumps(data, sort_keys=True))
