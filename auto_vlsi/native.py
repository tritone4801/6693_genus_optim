"""Deterministic native producer contracts; no tool execution on import."""
from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
import re
from .common import ContractError, file_ref, identity, read_json, sha256, write_json
from .contracts import Recipe


def unique_refs(refs):
    result, paths = [], {}
    for ref in refs:
        path = str(Path(ref["path"]).resolve())
        if path in paths:
            if paths[path] != ref:
                raise ContractError("Conflicting complete input identities")
            continue
        if file_ref(ref["path"]) != ref:
            raise ContractError("Frozen native input changed: " + ref["path"])
        paths[path] = ref
        result.append(ref)
    return result


def tcl_list(paths):
    result = []
    for path in paths:
        if any(c in str(path) for c in "{}\r\n"):
            raise ContractError("Unsafe literal native input path")
        # The existing source-bound loader also compares Tcl list readbacks as
        # strings. Preserve Tcl's canonical bare form for ordinary Unix paths.
        # Gratuitous braces would compare unequal despite identical elements.
        result.append(str(path) if re.fullmatch(r"[A-Za-z0-9_./:+-]+", str(path)) else "{"+str(path)+"}")
    return " ".join(result)


def platform_refs(platform):
    refs = platform["libraries"] + platform["lefs"] + [platform["qrc"], platform["model_loader"], platform["layer_map"]]
    if len(platform["libraries"]) != 5 or len(platform["lefs"]) != 4:
        raise ContractError("Exact selected ASAP7 profile required")
    if any("SLVT" in Path(r["path"]).name or "LVT_TT" not in Path(r["path"]).name for r in platform["libraries"]):
        raise ContractError("The selected timing models must be LVT TT only")
    return unique_refs(refs)


def synthesis_binding(directory, *, campaign_id, candidate_root, candidate, recipe, protocol):
    """The consumer invokes this again, independently of worker summaries."""
    recipe = Recipe(**recipe) if isinstance(recipe, dict) else recipe
    domain = protocol.get("qualification_probe_recipes", []) if protocol.get("configuration_state") == "CONTROLLED_QUALIFICATION" else protocol["qualified_recipes"]
    if recipe.code not in domain:
        raise ContractError("Recipe is not in the frozen qualified domain")
    root = Path(directory).resolve()
    output = root/"native"
    platform = protocol["platform"]
    technology = platform_refs(platform)
    sources = [file_ref(Path(candidate_root)/r["path"]) for r in candidate["source_manifest"]["files"]]
    ordered = [str(Path(candidate_root).resolve()/p) for p in candidate["design_spec"]["sources"]]
    profile = protocol["genus_profile"]
    script = file_ref(Path(__file__).parent/"native/synthesize.tcl")
    if script != profile["producer"]:
        raise ContractError("Genus producer differs from the frozen profile")
    tool = profile["tool"]
    tool_ref = file_ref(tool["executable"])
    if tool_ref != tool["file"]:
        raise ContractError("Genus executable identity changed")
    spec = candidate["design_spec"]
    if spec["defines"] or spec["parameters"] or spec["include_dirs"] or spec["compilation_unit_policy"] != "single_unit":
        raise ContractError("Native elaboration profile does not support these preprocessing fields")
    environment = {"AV_ROOT": str(Path(__file__).parents[1]), "AV_OUT": str(output),
        "AV_PERIOD_S": str(protocol["timing"]["period_s"]), "AV_LOAD_F": str(protocol["timing"]["output_load_F"]),
        "AV_TOP": spec["top"], "AV_CLOCK": spec["clock"], "AV_RESET": spec["reset"], "AV_RESET_KIND": spec["reset_kind"],
        "AV_SOURCES": tcl_list(ordered), "AV_GENERIC": recipe.generic, "AV_MAP": recipe.map, "AV_OPT": recipe.opt,
        "AV_LIBRARIES": tcl_list(r["path"] for r in platform["libraries"]),
        "AV_LEFS": tcl_list(r["path"] for r in platform["lefs"]), "AV_QRC": platform["qrc"]["path"],
        "AV_MODEL_SETUP_TCL": platform["model_loader"]["path"], "AV_MODEL_SETUP_SHA256": platform["model_loader"]["sha256"],
        "AV_MODEL_LAYER_MAP": platform["layer_map"]["path"], "AV_INTERCONNECT_MODE": "ple",
        # The byte-pinned historical loader uses this one compatibility name.
        "SHA_MODEL_LAYER_MAP": platform["layer_map"]["path"]}
    inputs = unique_refs(sources + technology + [script, tool_ref])
    key = identity("auto_vlsi.native_qor.v1", {"campaign_id": campaign_id,
        "candidate_elaboration": candidate["elaboration_key"], "source_manifest": candidate["source_manifest"],
        "recipe": asdict(recipe), "profile": profile, "platform": platform, "timing": protocol["timing"],
        "resource_profile": protocol["resource_profile"], "adapter_sha256": sha256(__file__),
        "metrics_sha256": sha256(Path(__file__).parents[1]/"R9/native/scientific/metrics.py"),
        "technology_adapter_sha256": sha256(Path(__file__).parent/"technology_store.py")})
    return {"schema_version": "auto_vlsi.synthesis_binding.v1", "campaign_id": campaign_id,
        "candidate_elaboration": candidate["elaboration_key"], "recipe": asdict(recipe), "input_key": key,
        "argv": [tool["executable"], "-no_gui", "-batch", "-files", script["path"]],
        "cwd": str(output), "environment": environment, "inputs": inputs,
        "output_directory": str(output), "actual_netlist_path": str(output/"final.v"),
        "expected_identity": {"top": spec["top"], "configuration": {
            "syn_generic_effort": recipe.generic, "syn_map_effort": recipe.map, "syn_opt_effort": recipe.opt},
            "period_s": float(protocol["timing"]["period_s"]), "output_load_F": float(protocol["timing"]["output_load_F"]),
            "ordered_sources": ordered, "input_bindings": inputs}}


def prepare_synthesis(directory, **arguments):
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=False)
    binding = synthesis_binding(root, **arguments)
    (root/"native").mkdir()
    write_json(root/"binding.json", binding)
    return binding


def validate_synthesis_binding(path, **expected):
    derived = synthesis_binding(Path(path).parent, **expected)
    if read_json(path) != derived:
        raise ContractError("Synthesis binding differs from complete independent derivation")
    return derived
