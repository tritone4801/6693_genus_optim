"""Actual-target C0 job with a deterministic, campaign-local input contract."""
from __future__ import annotations
import argparse
from pathlib import Path
from . import combinational, emitted_check, frontend
from .common import ContractError, check_ref, file_ref, identity, read_json, sha256, write_json
from .contracts import DesignSpec
from .leaf_check import Icarus
from .native import unique_refs


def c0_binding(directory, *, campaign_root, protocol_ref, context_ref, candidate_root, candidate):
    root, campaign_root = Path(directory).resolve(), Path(campaign_root).resolve()
    protocol_path, context_path = check_ref(campaign_root, protocol_ref), check_ref(campaign_root, context_ref)
    protocol, context = read_json(protocol_path), read_json(context_path)
    original_root = campaign_root/context["original_root"]
    original = read_json(check_ref(campaign_root, context["original_inventory"]))
    catalog = read_json(protocol["catalog"]["manifest"]["path"])
    compiler = Icarus(**protocol["icarus"])
    key = identity("auto_vlsi.target_c0_key.v1", {"campaign_id": context["campaign_id"],
        "original_elaboration": original["elaboration_key"], "candidate_elaboration": candidate["elaboration_key"],
        "catalog_sha256": catalog["sha256"], "compiler": compiler.fingerprint(),
        "checker_sha256": sha256(emitted_check.__file__), "purity_sha256": sha256(combinational.__file__),
        "frontend_sha256": sha256(frontend.__file__), "adapter_sha256": sha256(__file__)})
    code = [file_ref(p) for p in (__file__, emitted_check.__file__, combinational.__file__, frontend.__file__)]
    source_refs = [file_ref(original_root/r["path"]) for r in original["source_manifest"]["files"]]
    source_refs += [file_ref(Path(candidate_root)/r["path"]) for r in candidate["source_manifest"]["files"]]
    source_refs += [file_ref(Path(protocol["catalog"]["root"])/r["path"]) for e in catalog["entries"] for r in e["sources"]]
    inputs = unique_refs(source_refs+code+[file_ref(protocol_path), file_ref(context_path),
        file_ref(check_ref(campaign_root, context["original_inventory"])), file_ref(Path(candidate_root)/"candidate.json"),
        protocol["catalog"]["manifest"], protocol["python"]["file"]]+compiler.fingerprint()["files"])
    return {"schema_version": "auto_vlsi.target_c0_binding.v1", "campaign_id": context["campaign_id"], "input_key": key,
        "campaign_root": str(campaign_root), "protocol": protocol_ref, "context": context_ref,
        "candidate_root": str(Path(candidate_root).resolve()), "candidate_source_sha256": candidate["source_manifest"]["sha256"],
        "output_directory": str(root/"check"), "inputs": inputs,
        "argv": [protocol["python"]["file"]["path"], "-m", "auto_vlsi.c0_job", str(root/"binding.json")],
        "cwd": str(Path(__file__).parents[1])}


def prepare_c0(directory, **expected):
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=False)
    binding = c0_binding(root, **expected)
    write_json(root/"binding.json", binding)
    return binding


def validate_c0_binding(path, **expected):
    binding = c0_binding(Path(path).parent, **expected)
    if read_json(path) != binding:
        raise ContractError("Actual-target C0 binding differs from independent derivation")
    return binding


def execute(path):
    binding = read_json(path)
    unique_refs(binding["inputs"])
    root = Path(binding["campaign_root"])
    protocol, context = read_json(check_ref(root, binding["protocol"])), read_json(check_ref(root, binding["context"]))
    candidate_root = Path(binding["candidate_root"])
    candidate = read_json(candidate_root/"candidate.json")
    validate_c0_binding(path, campaign_root=root, protocol_ref=binding["protocol"], context_ref=binding["context"],
        candidate_root=candidate_root, candidate=candidate)
    inventory = read_json(check_ref(root, context["original_inventory"]))
    result = emitted_check.check_emitted_target(root/context["original_root"], DesignSpec(**protocol["design_spec"]),
        inventory, candidate_root, candidate, read_json(protocol["catalog"]["manifest"]["path"]),
        binding["output_directory"], Icarus(**protocol["icarus"]), campaign_id=context["campaign_id"],
        deadline=context["clock"]["deadline_utc"])
    unique_refs(binding["inputs"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binding")
    args = parser.parse_args()
    result = execute(args.binding)
    raise SystemExit(0 if result["status"] in ("LEAF_CHECK_PASS", "NOT_APPLICABLE_IDENTITY_ONLY") else 1)
