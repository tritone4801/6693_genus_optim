"""Check the exported manifest, input provenance and in-budget final-state bindings."""
import hashlib
import json
from contextlib import closing
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory


def demand(condition, description):
    if not condition:
        raise ValueError(description)


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def child(root, name):
    name = PurePosixPath(name)
    demand(bool(name.parts) and not name.is_absolute() and ".." not in name.parts and
           "\\" not in str(name) and not any(":" in part for part in name.parts), f"Invalid export path {name}")
    return root.joinpath(*name.parts)


def read(path):
    return json.loads(path.read_bytes())


def verify_database_seal(directory, expected):
    # Rebuild any WAL index only in a temporary copy, preserving the exported SQLite files.
    with TemporaryDirectory(prefix="aes_context_readback_") as tmp:
        copy=Path(tmp)/"campaign.sqlite3"
        shutil.copyfile(directory/copy.name,copy)
        wal=directory/"campaign.sqlite3-wal"
        if wal.is_file():
            shutil.copyfile(wal,copy.parent/wal.name)
        with closing(sqlite3.connect(copy,timeout=2)) as connection:
            connection.execute("PRAGMA query_only=ON")
            metadata=connection.execute("SELECT value FROM metadata WHERE key='sealed'").fetchall()
            events=connection.execute("SELECT payload FROM events WHERE kind='CAMPAIGN_SEALED'").fetchall()
        demand(len(metadata)==1 and json.loads(metadata[0][0]) is True and
               len(events)==1 and json.loads(events[0][0])==expected,
               "The portable final result differs from the committed SQLite seal")


def main(root):
    root=root.resolve()
    prefix="\\\\?\\"
    if os.name=="nt" and not str(root).startswith(prefix):
        absolute=str(root)
        root=Path(prefix+"UNC\\"+absolute[2:] if absolute.startswith("\\\\") else prefix+absolute)
    manifest = {}
    for line in (root / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ",1)
        demand(name not in manifest and len(expected) == 64, f"Invalid manifest entry {name}")
        path = child(root, name)
        demand(path.is_file() and not path.is_symlink() and digest(path) == expected, f"Digest mismatch {name}")
        manifest[name] = expected

    def bound(name, ref):
        candidate = child(root, name)
        demand(manifest.get(name) == ref["sha256"] and candidate.stat().st_size == ref["bytes"],
               f"Identity mismatch for {name}")

    relocation = read(root/"RELOCATION.json")
    for row in relocation["included_files"]:
        bound(row["export_path"], row)
    lock = read(root/"WINNER_INPUT_LOCK.json")
    protocol = read(root/"PHYSICAL_PROTOCOL.json")
    result = read(root/"FINAL_PHYSICAL_RESULT.json")
    verify_database_seal(root/"final",result)
    for name in ("FINAL_PHYSICAL_RESULT.json","PHYSICAL_PROTOCOL.json","FINAL_RC_EVIDENCE.json","CONSTRAINT_PARITY.json"):
        demand(manifest[name] == manifest["final/"+name], "Changed root copy of "+name)
    demand(result["parent_campaign"] == lock["parent_campaign"] and
           result["winner_trial_id"] == lock["winner_trial_id"] == "trial_0016" and
           result["recipe_code"] == lock["recipe_code"] == "MHE" and
           protocol["implementation_revision"] == lock["implementation_revision"] and
           result["original_physical_run"] == "NOT_REQUESTED" and result["postroute_gain_vs_original_percent"] is None,
           "The final context and winner lock differ")
    demand(result["input_netlist_sha256"] == lock["locked_files"]["mapped_netlist.v"]["sha256"] ==
           "8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81",
           "The physical input differs from the accepted winner")
    for name, ref in lock["locked_files"].items():
        bound("synthesis/locked_guided_winner/"+name, ref)
    output = "final/winner/output/"
    state = result["final_state"]
    excluded = {r["path"]:r for r in read(root/"final/EXPORT_SCOPE.json")["omitted_native_or_external_members"]}
    for name, ref in state["files"].items():
        entry = output+name
        if entry in manifest:
            bound(entry, ref)
        else:
            remote = excluded.get("winner/output/"+name, {})
            demand(name.startswith("postroute.db/") and remote.get("sha256") == ref["sha256"] and
                   remote.get("bytes") == ref["bytes"], "Unaccounted final-state component "+name)
    bound(output+"final_state.tcllist", state["marker"])
    bound(output+"postroute.v", read(root/"FINAL_RC_EVIDENCE.json")["final_netlist"])
    demand(manifest[output+"postroute.v"] == result["final_netlist_sha256"],"Wrong routed netlist")
    certificate = read(root/"final/final_proof/consumed_certificate.json")
    bound(output+"postroute.v", certificate["actual_netlist"])
    demand(certificate["status"] == result["gates"]["function"]["status"],"Wrong final proof verdict")
    if certificate["status"] == "PASS_PROVEN":
        counts = certificate["diagnostic"]["counts"]
        demand(certificate["coverage_complete"] and certificate["diagnostic"]["inventory_complete"] and
               counts["eq"] > 0 and all(counts[k] == 0 for k in ("aborted","neq","uncompared")),
               "Unresolved formal obligations")
    acceptance = result["acceptance"]
    for key in ("validation","observation"):
        ref = acceptance[key]
        bound("final/"+ref["path"],ref)
    observation = read(child(root/"final",acceptance["observation"]["path"]))
    demand(acceptance["within_cutoff"] and observation["elapsed_after_durable_commit_s"] <=
           min(observation["cutoff_s"],protocol["limits"]["context_s"]),"Final acceptance clock mismatch")
    for name, stage in result["stages"].items():
        ref = stage["receipt_ref"]
        path = "final/stages/"+name+"/receipt.json"
        bound(path, ref)
        demand(not read(child(root,path))["remaining_owned"],"Unresolved process ownership for "+name)
    print(json.dumps({"manifest_files_checked":len(manifest),"winner_trial_id":result["winner_trial_id"],
        "flow_status":result["flow_status"],"validation_status":result["validation_status"],
        "final_netlist_sha256":result["final_netlist_sha256"], "evidence_identity":"VERIFIED"},indent=2))


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent)
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(str(exc))
