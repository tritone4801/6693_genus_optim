#!/usr/bin/env python3
"""Generate bounded SHA256 RTL variants from one independently pinned golden.

Generation is not an equivalence or PPA result. Use the immutable golden for
both original-to-candidate and original-to-final-netlist formal checks.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import tempfile
from pathlib import Path

SCHEMA = "auto_vlsi.r9.rtl_variant.v1"
SOURCE_HASHES = {
    "sha256.v": "0d0117e4138841edecdf646c7e13945f1966adad2f3c4ff4514ea63d2c276dcc",
    "sha256_core.v": "9ba35b47ab8c367c6a986a8e57390905343465e2992135fcb875e354b019f07e",
    "sha256_k_constants.v": "edf472bf0d3d28189fbe9d93342d7564f48c50b9241d0aca074a0138fb3c64f4",
    "sha256_w_mem.v": "bb752173d17a2602cf512ea55ea94dcb967aa1c344521496782876b2c52c93d8",
}
DEFAULTS = {
    "t1_add": "native", "w_add": "native", "boolean": "native",
    "w_read": "indexed", "w_schedule": "original",
    "round_impl": "native", "wrapper_impl": "native",
}
OPTIONS = {
    "t1_add": {"native", "balanced"},
    "w_add": {"native", "balanced"},
    "boolean": {"native", "factored"},
    "w_read": {"indexed", "decoded", "head"},
    "w_schedule": {"original", "queue", "rotate16"},
    "round_impl": {"native", "csa_t1", "csa_fused"},
    "wrapper_impl": {"native", "flat", "banked", "onehot"},
}
BUNDLED_GOLDEN = Path(__file__).resolve().parent / "golden"
IDENTITY_PATH = Path(__file__).resolve().parents[1] / "native" / "identity.py"
_identity_spec = importlib.util.spec_from_file_location("r9_source_identity", IDENTITY_PATH)
_identity = importlib.util.module_from_spec(_identity_spec)
_identity_spec.loader.exec_module(_identity)
R9_2_TRANSFORMS_PATH = Path(__file__).resolve().with_name("r9_2_transforms.py")
_r9_2_spec = importlib.util.spec_from_file_location("r9_2_transforms", R9_2_TRANSFORMS_PATH)
_r9_2 = importlib.util.module_from_spec(_r9_2_spec)
_r9_2_spec.loader.exec_module(_r9_2)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(data: object) -> bytes:
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()


def normalize_spec(spec: dict) -> dict:
    if not isinstance(spec, dict) or set(spec) - {"candidate_id", "transforms"}:
        raise ValueError("Spec must contain only candidate_id and transforms")
    name = spec.get("candidate_id")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", name):
        raise ValueError("candidate_id must match [a-z][a-z0-9_]{0,63}")
    supplied = spec.get("transforms", {})
    if not isinstance(supplied, dict) or set(supplied) - set(DEFAULTS):
        raise ValueError("Unknown transform key")
    opts = {**DEFAULTS, **supplied}
    for key, value in opts.items():
        if not isinstance(value, str) or value not in OPTIONS[key]:
            raise ValueError(f"Unsupported transform {key}={value!r}")
    if (opts["w_schedule"] in {"queue", "rotate16"}) != (opts["w_read"] == "head"):
        raise ValueError("queue/rotate16 schedule and head read must be selected together")
    if opts["round_impl"] != "native" and opts["t1_add"] == "balanced":
        raise ValueError("round_impl conflicts with t1_add=balanced")
    return {"candidate_id": name, "transforms": opts}


def load_golden(source_dir: Path) -> dict[str, str]:
    source_dir = source_dir.resolve(strict=True)
    actual = {p.name for p in source_dir.iterdir()
              if p.suffix.lower() in {".v", ".sv", ".vh", ".svh"}}
    if actual != set(SOURCE_HASHES):
        raise ValueError("Golden source set differs from the pinned four files")
    sources = {}
    for filename, expected in SOURCE_HASHES.items():
        data = (source_dir / filename).read_bytes()
        if sha256(data) != expected:
            raise ValueError(f"Golden SHA256 mismatch: {filename}")
        sources[filename] = data.decode("utf-8")
    return sources


def replace_once(text: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"Expected exactly one transform anchor, found {count}: {old[:70]}")
    return text.replace(old, new, 1)


def transform(sources: dict[str, str], opts: dict[str, str]) -> dict[str, str]:
    result = dict(sources)
    core = result["sha256_core.v"]
    wmem = result["sha256_w_mem.v"]
    if opts["t1_add"] == "balanced":
        core = replace_once(core,
            "t1 = h_reg + sum1 + ch + w_data + k_data;",
            "// R9: exact unsigned 32-bit modular reassociation; no state change.\n"
            "      t1 = (h_reg + sum1) + (ch + w_data) + k_data;")
    if opts["w_add"] == "balanced":
        wmem = replace_once(wmem,
            "w_new = d1 + w_9 + d0 + w_0;",
            "// R9: exact unsigned 32-bit modular reassociation.\n"
            "      w_new = (d1 + w_9) + (d0 + w_0);")
    if opts["boolean"] == "factored":
        core = replace_once(core,
            "ch = (e_reg & f_reg) ^ ((~e_reg) & g_reg);",
            "ch = g_reg ^ (e_reg & (f_reg ^ g_reg));")
        core = replace_once(core,
            "maj = (a_reg & b_reg) ^ (a_reg & c_reg) ^ (b_reg & c_reg);",
            "maj = (a_reg & b_reg) | (c_reg & (a_reg | b_reg));")
    select = """      if (w_ctr_reg < 16)
        w_tmp = w_mem[w_ctr_reg[3 : 0]];
      else
        w_tmp = w_new;"""
    if opts["w_read"] == "decoded":
        terms = [f"({{32{{w_ctr_reg[3 : 0] == 4'd{i}}}}} & w_mem[{i:02d}])"
                 for i in range(16)]
        decoded = ("      // R9: complete binary decode; no don't-care assumptions.\n"
                   "      if (w_ctr_reg < 16)\n"
                   "        w_tmp = " + " |\n                ".join(terms) + ";\n"
                   "      else\n        w_tmp = w_new;")
        wmem = replace_once(wmem, select, decoded)
    if opts["w_schedule"] == "queue":
        wmem = replace_once(wmem, select,
            "      // R9 experimental: changed W state relation; FULL TOP proof required.\n"
            "      // Consumed words always leave the oldest end of the queue.\n"
            "      w_tmp = w_mem[0];")
        wmem = replace_once(wmem, "if (next && (w_ctr_reg > 15))",
            "// R9: generate W(t+16) and advance on every core round.\n"
            "      // The complete core never asserts init and next simultaneously.\n"
            "      // This is not claimed equivalent for arbitrary standalone W inputs.\n"
            "      if (next)")
    if opts["w_schedule"] == "rotate16":
        # Identical three-anchor transformation to the reviewed prototype.
        # This changes the W state relation, so only complete-top sequential
        # equivalence can admit it; a same-name state comparison is unsound.
        wmem = replace_once(wmem, "w_tmp = w_mem[w_ctr_reg[3 : 0]];",
            "w_tmp = w_mem[0]; // Experimental cyclic head during first 16 rounds")
        wmem = replace_once(wmem, "if (next && (w_ctr_reg > 15))", "if (next)")
        wmem = replace_once(wmem, "w_mem15_new = w_new;",
            "w_mem15_new = (w_ctr_reg < 16) ? w_mem[0] : w_new;")
    result["sha256_core.v"] = core
    result["sha256_w_mem.v"] = wmem
    return _r9_2.apply(result, opts)


def generate(source_dir: Path, output_dir: Path, spec: dict) -> dict:
    spec = normalize_spec(spec)
    source_dir = source_dir.resolve(strict=True)
    output_dir = output_dir.absolute()
    if output_dir.exists():
        raise ValueError("Output directory already exists; never overwrite trial inputs")
    golden = load_golden(source_dir)
    result = transform(golden, spec["transforms"])
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".r9_generate_", dir=output_dir.parent))
    try:
        (temporary / "sources").mkdir()
        for filename, data in result.items():
            (temporary / "sources" / filename).write_bytes(data.encode("utf-8"))
        source_records = [{"file": name, "sha256": SOURCE_HASHES[name]}
                          for name in SOURCE_HASHES]
        candidate_records = [{"file": f"sources/{name}",
                              "sha256": sha256(result[name].encode())}
                             for name in SOURCE_HASHES]
        changed_state = spec["transforms"]["w_schedule"] != "original"
        manifest = {
            "schema": SCHEMA, "candidate_id": spec["candidate_id"],
            "spec": spec, "spec_sha256": sha256(canonical(spec)),
            "generator_sha256": sha256(Path(__file__).read_bytes()),
            "r9_2_transforms_sha256": sha256(R9_2_TRANSFORMS_PATH.read_bytes()),
            "identity_producer_sha256": sha256(IDENTITY_PATH.read_bytes()),
            "golden": {"role": "immutable_original", "top": "sha256",
                       "source_dir": str(source_dir), "files": source_records,
                       "native_sources_sha256": _identity.source_manifest(source_dir)["sha256"]},
            "candidate": {"role": "synthesis_input", "top": "sha256",
                          "files": candidate_records,
                          "native_sources_sha256": _identity.source_manifest(temporary / "sources")["sha256"]},
            "changed_files": [name for name in SOURCE_HASHES if result[name] != golden[name]],
            "proof_scope": "full_top_sequential" if changed_state else "same_state",
            "required_formal_checks": ["immutable_original_to_candidate_rtl",
                                       "immutable_original_to_final_netlist"],
            "standalone_w_equivalence_claimed": not changed_state,
            "formal_status": "not_run", "native_ppa_status": "not_run",
            "simulation_semantics": "binary inputs after reset; four-state X equivalence not claimed",
            "warning": "Candidate-to-its-own-netlist LEC alone does not validate an RTL transformation.",
        }
        (temporary / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (temporary / "spec.json").write_bytes(canonical(spec))
        temporary.rename(output_dir)
        return manifest
    except BaseException:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def verify_manifest(output_dir: Path, golden_dir: Path | None = None) -> dict:
    output_dir = output_dir.resolve(strict=True)
    manifest = json.loads((output_dir / "manifest.json").read_text())
    if manifest.get("schema") != SCHEMA:
        raise ValueError("Unsupported manifest schema")
    spec = normalize_spec(manifest["spec"])
    if sha256(canonical(spec)) != manifest["spec_sha256"]:
        raise ValueError("Spec hash mismatch")
    if (output_dir / "spec.json").read_bytes() != canonical(spec):
        raise ValueError("Persisted spec.json differs from the canonical manifest specification")
    if manifest.get("candidate_id") != spec["candidate_id"]:
        raise ValueError("Candidate identity mismatch")
    if manifest.get("generator_sha256") != sha256(Path(__file__).read_bytes()):
        raise ValueError("Generator implementation has changed since generation")
    if manifest.get("r9_2_transforms_sha256") != sha256(R9_2_TRANSFORMS_PATH.read_bytes()):
        raise ValueError("R9.2 transform implementation has changed since generation")
    if manifest.get("identity_producer_sha256") != sha256(IDENTITY_PATH.read_bytes()):
        raise ValueError("Source identity producer has changed since generation")
    changed_state = spec["transforms"]["w_schedule"] != "original"
    if manifest.get("proof_scope") != ("full_top_sequential" if changed_state else "same_state"):
        raise ValueError("Invalid proof scope for declared transform")
    if manifest.get("standalone_w_equivalence_claimed") != (not changed_state):
        raise ValueError("Invalid standalone equivalence claim")
    if manifest["golden"].get("role") != "immutable_original" or manifest["candidate"].get("role") != "synthesis_input":
        raise ValueError("Golden/candidate role substitution")
    if manifest["golden"].get("top") != "sha256" or manifest["candidate"].get("top") != "sha256":
        raise ValueError("Full wrapper top must remain sha256")
    if manifest.get("required_formal_checks") != ["immutable_original_to_candidate_rtl", "immutable_original_to_final_netlist"]:
        raise ValueError("Required independent original-golden proof bindings were altered")
    golden_dir = golden_dir or Path(manifest["golden"]["source_dir"])
    golden = load_golden(golden_dir)
    if manifest["golden"].get("native_sources_sha256") != _identity.source_manifest(golden_dir)["sha256"]:
        raise ValueError("Native golden source identity mismatch")
    expected = transform(golden, spec["transforms"])
    for record in manifest["candidate"]["files"]:
        rel = Path(record["file"])
        if len(rel.parts) != 2 or rel.parts[0] != "sources" or rel.name not in SOURCE_HASHES:
            raise ValueError("Invalid candidate path")
        actual = (output_dir / rel).read_bytes()
        if sha256(actual) != record["sha256"] or actual != expected[rel.name].encode():
            raise ValueError(f"Candidate bytes do not match declared transformation: {rel}")
    expected_paths = {f"sources/{name}" for name in SOURCE_HASHES}
    if len(manifest["candidate"]["files"]) != 4 or {r["file"] for r in manifest["candidate"]["files"]} != expected_paths:
        raise ValueError("Incomplete candidate file set")
    if {p.name for p in (output_dir / "sources").iterdir()} != set(SOURCE_HASHES):
        raise ValueError("Unexpected candidate source file set")
    if manifest["golden"]["files"] != [{"file": n, "sha256": h} for n, h in SOURCE_HASHES.items()]:
        raise ValueError("Golden identity mismatch")
    if manifest["candidate"].get("native_sources_sha256") != _identity.source_manifest(output_dir / "sources")["sha256"]:
        raise ValueError("Native candidate source identity mismatch")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=BUNDLED_GOLDEN)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text())
        result = generate(args.source_dir, args.output_dir, spec)
        verify_manifest(args.output_dir, args.source_dir)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Generation refused: {exc}\n")
    print(json.dumps({"candidate_id": result["candidate_id"],
                      "output_dir": str(args.output_dir.absolute()),
                      "proof_scope": result["proof_scope"],
                      "formal_status": "not_run", "native_ppa_status": "not_run"}))


if __name__ == "__main__":
    main()
