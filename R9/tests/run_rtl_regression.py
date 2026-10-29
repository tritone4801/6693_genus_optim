#!/usr/bin/env python3
"""Run bounded full-wrapper RTL regressions with independent hashlib known answers.

This establishes simulation evidence only. It does not run Conformal or Cadence
PPA tools, and is not a substitute for formal or physical validation.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import itertools
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
module_spec = importlib.util.spec_from_file_location("r9_generator", ROOT / "rtl_tools" / "generate.py")
gen = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(gen)


def padded_blocks(message: bytes) -> list[bytes]:
    padded = message + b"\x80"
    padded += b"\x00" * ((56 - len(padded)) % 64)
    padded += (len(message) * 8).to_bytes(8, "big")
    return [padded[i:i+64] for i in range(0, len(padded), 64)]


def kat_driver() -> tuple[str, list[dict]]:
    rng = random.Random(9071)
    messages = [
        ("empty", b""), ("abc", b"abc"),
        ("nist_56", b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
        ("boundary_64", bytes(range(64))),
        ("multi_129", bytes((i * 29 + 3) % 256 for i in range(129))),
        ("random_255", bytes(rng.getrandbits(8) for _ in range(255))),
    ]
    calls, records = [], []
    for mode, algorithm in [(1, "sha256"), (0, "sha224")]:
        for name, message in messages:
            blocks = padded_blocks(message)
            digest = hashlib.new(algorithm, message).hexdigest()
            expected = digest if mode else digest + "00000000"
            calls.append(f"    // {algorithm}: {name}; {len(message)} message bytes.")
            calls.append(f"    load_block(512'h{blocks[0].hex()});")
            for n, block in enumerate(blocks):
                calls.append(f"    start_block(1'b{mode}, 1'b{int(n == 0)});")
                if n + 1 < len(blocks):
                    calls.append(f"    load_block(512'h{blocks[n+1].hex()}); // preload while busy")
                calls.append("    check_snapshot;")
                calls.append("    finish_block;")
            calls.append(f"    check_digest(1'b{mode}, 256'h{expected});")
            records.append({"algorithm": algorithm, "name": name,
                            "bytes": len(message), "blocks": len(blocks),
                            "message_sha256": hashlib.sha256(message).hexdigest(),
                            "expected_digest": digest})
    return "\n".join(calls) + "\n", records


def legal_specs() -> list[dict]:
    specs = []
    for t1, w, boolean, read in itertools.product(
            ["native", "balanced"], ["native", "balanced"],
            ["native", "factored"], ["indexed", "decoded"]):
        transforms = {"t1_add": t1, "w_add": w, "boolean": boolean, "w_read": read,
                      "w_schedule": "original"}
        bits = f"{int(t1 == 'balanced')}{int(w == 'balanced')}{int(boolean == 'factored')}{int(read == 'decoded')}"
        specs.append({"candidate_id": f"same_state_{bits}", "transforms": transforms})
    for t1, w, boolean in itertools.product(
            ["native", "balanced"], ["native", "balanced"], ["native", "factored"]):
        bits = f"{int(t1 == 'balanced')}{int(w == 'balanced')}{int(boolean == 'factored')}"
        specs.append({"candidate_id": f"queue_{bits}", "transforms": {
            "t1_add": t1, "w_add": w, "boolean": boolean, "w_read": "head", "w_schedule": "queue"}})
    for t1, w, boolean in itertools.product(
            ["native", "balanced"], ["native", "balanced"], ["native", "factored"]):
        bits = f"{int(t1 == 'balanced')}{int(w == 'balanced')}{int(boolean == 'factored')}"
        specs.append({"candidate_id": f"rotate16_{bits}", "transforms": {
            "t1_add": t1, "w_add": w, "boolean": boolean, "w_read": "head", "w_schedule": "rotate16"}})
    return specs


def renamed(text: str, prefix: str) -> str:
    names = "|".join(re.escape(Path(f).stem) for f in sorted(gen.SOURCE_HASHES, key=len, reverse=True))
    return re.sub(r"\b(" + names + r")\b", lambda m: prefix + m.group(1), text)


def command(args: list[str], timeout: int = 45) -> dict:
    start = time.monotonic()
    try:
        run = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, timeout=timeout)
        return {"returncode": run.returncode, "elapsed_s": time.monotonic()-start,
                "output": run.stdout}
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or b""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        return {"returncode": 124, "elapsed_s": time.monotonic()-start,
                "output": stdout + "\nTIMEOUT"}


def compile_and_run(args, build: Path, original: dict[str, str], candidate: dict[str, str], testbench: Path | None = None) -> dict:
    build.mkdir()
    source_files = []
    for role, texts in [("golden_", original), ("candidate_", candidate)]:
        for name, text in texts.items():
            path = build / (role + name)
            path.write_text(renamed(text, role))
            source_files.append(str(path))
    driver, _ = kat_driver()
    (build / "kat_calls.vh").write_text(driver)
    compile_args = [args.iverilog_bin]
    if args.iverilog_base:
        compile_args.extend(["-B", args.iverilog_base])
    compile_args.extend(["-g2012", "-I", str(build), "-s", "tb_sha256_differential",
                         "-o", str(build / "simulation.vvp"),
                         str(testbench or ROOT / "tests" / "tb_sha256_differential.v"), *source_files])
    compiled = command(compile_args)
    if compiled["returncode"] != 0:
        return {"status": "compile_failed", "compile": compiled}
    vvp_args = [args.vvp_bin]
    if args.iverilog_base:
        vvp_args.extend(["-M", args.iverilog_base])
    executed = command(vvp_args + [str(build / "simulation.vvp")])
    passed = executed["returncode"] == 0 and "REGRESSION_PASS" in executed["output"]
    return {"status": "pass" if passed else "simulation_failed",
            "compile": compiled, "simulation": executed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=gen.BUNDLED_GOLDEN)
    parser.add_argument("--iverilog-bin", default="iverilog")
    parser.add_argument("--iverilog-base")
    parser.add_argument("--vvp-bin", default="vvp")
    parser.add_argument("--spec", type=Path, help="Test one candidate instead of the full legal portfolio")
    parser.add_argument("--quick", action="store_true", help="Debug smoke only: identity, combined, queue-combined, rotate16-combined")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        parser.error("report already exists; use a fresh output path")
    original = gen.load_golden(args.source_dir)
    specs = [json.loads(args.spec.read_text())] if args.spec else legal_specs()
    if args.quick and not args.spec:
        specs = [specs[0], specs[15], specs[23], specs[-1]]
    _, vectors = kat_driver()
    version_args = [args.iverilog_bin]
    if args.iverilog_base:
        version_args.extend(["-B", args.iverilog_base])
    version = command(version_args + ["-V"])
    report = {
        "schema": "auto_vlsi.r9_1.rtl_simulation.v2", "status": "running",
        "simulator": "Icarus Verilog", "version": version["output"].splitlines()[:3],
        "invocation": sys.argv, "source_sha256": gen.SOURCE_HASHES,
        "testbench_sha256": gen.sha256((ROOT / "tests" / "tb_sha256_differential.v").read_bytes()),
        "generator_sha256": gen.sha256((ROOT / "rtl_tools" / "generate.py").read_bytes()),
        "identity_producer_sha256": gen.sha256(gen.IDENTITY_PATH.read_bytes()),
        "vectors": vectors,
        "scope": ["all wrapper outputs cycle compared", "SHA224 and SHA256 hashlib answers",
                  "multi-block with next-block preload while busy", "old digest snapshot while busy",
                  "all 256 addresses", "six active-compression async reset offsets",
                  "overlapping init and next", "mode writes and block writes while busy",
                  "2500 fixed-seed randomized bus cycles with three resets", "recovery known answer"],
        "formal_status": "not_run", "native_ppa_status": "not_run", "results": [],
    }
    with tempfile.TemporaryDirectory(prefix="r9_rtl_regression_") as temp:
        work = Path(temp)
        for spec in specs:
            spec = gen.normalize_spec(spec)
            trial = work / spec["candidate_id"]
            manifest = gen.generate(args.source_dir, trial, spec)
            gen.verify_manifest(trial, args.source_dir)
            candidate = {name: (trial / "sources" / name).read_text() for name in gen.SOURCE_HASHES}
            result = compile_and_run(args, work / (spec["candidate_id"] + "_build"), original, candidate)
            result.update({"candidate_id": spec["candidate_id"], "spec": spec,
                           "candidate_sha256": {r["file"]: r["sha256"] for r in manifest["candidate"]["files"]},
                           "proof_scope": manifest["proof_scope"]})
            report["results"].append(result)
            print(spec["candidate_id"], result["status"], flush=True)
            if result["status"] != "pass":
                print(json.dumps(result, indent=2), flush=True)
                break
        # Functional negative control: a changed SHA constant must be detected.
        # Kept outside generator outputs; it is deliberately invalid RTL behavior.
        corrupt = dict(original)
        filename = "sha256_k_constants.v"
        corrupt[filename], replacements = re.subn(r"32'h428a2f98", "32'h428a2f99", corrupt[filename], count=1)
        if replacements != 1:
            raise ValueError("Missing expected negative-control anchor")
        negative = compile_and_run(args, work / "negative_control", original, corrupt)
        negative["expected"] = "simulation_failed with DIFF_FAIL"
        negative["detected"] = (negative["status"] == "simulation_failed" and
                                  "DIFF_FAIL" in negative.get("simulation", {}).get("output", ""))
        report["negative_control"] = negative
    report["status"] = "pass" if (
        len(report["results"]) == len(specs) and
        all(r["status"] == "pass" for r in report["results"]) and
        report["negative_control"]["detected"]) else "failed"
    report["tested_candidates"] = len(report["results"])
    report["groups"] = {schedule: {
        "tested": sum(r["spec"]["transforms"]["w_schedule"] == schedule for r in report["results"]),
        "passed": sum(r["spec"]["transforms"]["w_schedule"] == schedule and r["status"] == "pass" for r in report["results"]),
    } for schedule in ("original", "queue", "rotate16")}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "tested_candidates": report["tested_candidates"],
                      "negative_control_detected": report["negative_control"]["detected"],
                      "report": str(args.report)}))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
