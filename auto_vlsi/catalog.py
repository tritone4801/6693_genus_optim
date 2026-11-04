"""Static generic catalog and deterministic materialization from original bytes."""
from __future__ import annotations
from dataclasses import asdict, replace
from pathlib import Path
import hashlib
from .aes_functions import FUNCTIONS, FUNCTION_HASHES
from .common import ContractError, check_ref, durable_bytes, file_ref, identity, read_json, sha256, write_json
from .contracts import DesignSpec
from .frontend import ElaboratedDesign
from .leaf_check import check_byte_hdl
from .providers import canright_wrapper, emit_slp, explorer_representative, flatten_canright_matrices, project_canright_package

SELECTION_POLICY = {"version": "static_family_slots_v1", "ppa_input": False,
    "forward_slots": ["identity", "canright", "nist_low_depth", "nist_low_count", "explorer_poly", "explorer_normal"],
    "inverse_slots": ["identity", "canright", "nist_low_depth"],
    "explorer_rank": "expanded_binary_operator_count_then_dependency_count_then_canonical_name",
    "deduplicate": "exact_source_or_structure_not_function", "tie": "canonical_implementation_id"}


def verify_upstream_sources(vendor):
    vendor = Path(vendor)
    providers = read_json(vendor/"providers.json")
    for ref in providers["files"]:
        raw = (vendor/ref["local_path"]).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if blob != ref["git_blob_sha1"]:
            raise ContractError("Pinned provider bytes differ: " + ref["local_path"])
    return providers


def build_catalog(vendor, destination, compiler):
    """Generic library qualification; formal target C0/C1 is still mandatory."""
    vendor, out = Path(vendor).resolve(), Path(destination).resolve()
    provider_manifest = verify_upstream_sources(vendor)
    out.mkdir(parents=True, exist_ok=False)
    entries, rejected, seen = [], [], set()
    for direction in ("forward", "inverse"):
        entries.append({"implementation_id": direction + ":original", "direction": direction,
            "identity": True, "structural_family": "original_lookup", "static_anchor_rank": 0,
            "static_novelty_rank": 0, "function_hash": FUNCTION_HASHES[direction],
            "structure_hash": identity("auto_vlsi.original_lookup.v1", {"direction": direction}),
            "sources": [], "module": None, "qualification": "IDENTITY_DEFERRED_TO_ACTUAL_TARGET"})

    projected, projection = project_canright_package(vendor/"opentitan/upstream/aes_pkg.sv")
    projected, canright_pkg = flatten_canright_matrices(projected,
        (vendor/"opentitan/upstream/aes_sbox_canright_pkg.sv").read_bytes())
    projection["matrix_representation"] = "64bit_row_major_first_byte_index_zero_v1"
    public = {"ot_aes_pkg.sv": projected,
              "ot_canright_pkg.sv": canright_pkg,
              "ot_canright.sv": (vendor/"opentitan/upstream/aes_sbox_canright.sv").read_bytes()}
    candidates = []
    for d in ("forward", "inverse"):
        module, wrapper = canright_wrapper(d)
        candidates.append((d, "canright", "canright_normal_basis", 1, 1, module,
                           {**public, "wrapper.sv": wrapper}, {"projection": projection}))
    for d, family, filename, rank in (
        ("forward", "nist_low_depth", "aes-sbox-fwd-g128-a34-d16-ad4.slp", 2),
        ("forward", "nist_low_count", "aes-sbox-fwd-g113-a32-d27-ad6.slp", 3),
        ("inverse", "nist_low_depth", "aes-sbox-rev-g127-a34-d16-ad4.slp", 2)):
        module = "av_" + d + "_" + family
        source, descriptor = emit_slp(vendor/"nist"/filename, module)
        candidates.append((d, family, family, rank, rank, module, {"circuit.v": source}, descriptor))
    for family, prefix, path, rank in (
        ("explorer_poly", "AES_SBox_GF_2_4_PolyBasis_", "AES_SBox_GF_2_4_PolyBases/AES_SBox_GF_2_4_PolyBases.v", 4),
        ("explorer_normal", "AES_SBox_GF_2_2_2_", "AES_SBox_GF_2_2_2_PolyNormMixBases/AES_SBox_GF_2_2_2_PolyNormMixBases.v", 5)):
        module, source, descriptor = explorer_representative([vendor/"explorer/aes_sbox_modules.v", vendor/"explorer"/path], prefix)
        wrapper_name = "av_" + family
        wrapper = f"module {wrapper_name}(input wire [7:0] data_i, output wire [7:0] data_o);\n{module} leaf(.in(data_i), .out(data_o));\nendmodule\n".encode()
        candidates.append(("forward", family, family, rank, rank, wrapper_name,
                           {"circuit.v": source, "wrapper.v": wrapper}, descriptor))

    for direction, name, family, rank, novelty, module, contents, descriptor in candidates:
        identifier = direction + ":" + name
        directory = out/"implementations"/(direction + "_" + name)
        directory.mkdir(parents=True)
        sources = []
        for relative, raw in contents.items():
            target = directory/relative
            durable_bytes(target, raw)
            sources.append(file_ref(target, logical_path=target.relative_to(out).as_posix()))
        # A structural identity for explicit Boolean DAGs comes from that DAG.
        # Other providers bind typed elaboration below, retaining source-level
        # operation topology; it is deliberately separate from the truth table.
        source_id = identity("auto_vlsi.library_source.v1", sources)
        try:
            spec = DesignSpec(module, tuple(r["path"] for r in sources))
            elaborated = ElaboratedDesign(out, spec)  # Resolve every module/package before enumeration.
            structure = descriptor.get("structure_hash") or elaborated.structure_hash()
            check = check_byte_hdl([out/r["path"] for r in sources], module, FUNCTIONS[direction], directory/"c0", compiler)
            if check["status"] != "LEAF_CHECK_PASS":
                raise ContractError("Actual HDL did not pass complete generic C0")
            if (direction, source_id) in seen or (direction, structure) in seen:
                raise ContractError("Static exact-source/structure duplicate")
            seen.update(((direction, source_id), (direction, structure)))
            entries.append({"implementation_id": identifier, "direction": direction,
                "identity": False, "structural_family": family, "static_anchor_rank": rank,
                "static_novelty_rank": novelty, "function_hash": FUNCTION_HASHES[direction],
                "structure_hash": structure, "source_identity": source_id, "sources": sources,
                "module": module, "descriptor": descriptor,
                "qualification": file_ref(directory/"c0/receipt.json", logical_path=(directory/"c0/receipt.json").relative_to(out).as_posix()),
                "attribution": provider_manifest})
        except (ContractError, OSError, ValueError) as error:
            rejected.append({"implementation_id": identifier, "reason": str(error), "sources": sources})
    body = {"schema_version": "auto_vlsi.catalog.v1", "policy": SELECTION_POLICY,
            "policy_sha256": identity("auto_vlsi.static_catalog_policy.v1", SELECTION_POLICY),
            "provider_manifest": provider_manifest, "entries": entries, "rejected": rejected}
    manifest = dict(body, sha256=identity("auto_vlsi.catalog.v1", body))
    write_json(out/"catalog.json", manifest)
    return manifest


def plan_materialization(original_root, spec, inventory, catalog_root, catalog, forward_id, inverse_id):
    """Derive exact permitted bytes from R0 without trusting a worker manifest."""
    original_root, catalog_root = Path(original_root).resolve(), Path(catalog_root).resolve()
    if ElaboratedDesign(original_root, spec).inventory() != inventory:
        raise ContractError("Original elaboration changed after recognition")
    by_id = {e["implementation_id"]: e for e in catalog["entries"]}
    chosen = {"forward": by_id[forward_id], "inverse": by_id[inverse_id]}
    if any(e["direction"] != d for d, e in chosen.items()):
        raise ContractError("Forward/inverse catalog binding reversed")
    source_manifest = inventory["source_manifest"]
    original = {r["path"]: check_ref(original_root, r).read_bytes() for r in source_manifest["files"]}
    changes, helpers, bindings = {}, {}, []
    for region in inventory["regions"]:
        matches = [d for d, h in FUNCTION_HASHES.items() if h == region["function_hash"]]
        if not matches:
            continue
        d = matches[0]
        entry = chosen[d]
        if entry["identity"]:
            continue
        for ref in entry["sources"]:
            path = "auto_vlsi_lib/" + ref["path"]
            raw = check_ref(catalog_root, ref).read_bytes()
            if path in helpers and helpers[path] != raw:
                raise ContractError("Conflicting library dependency")
            helpers[path] = raw
        for i, site in enumerate(region["sites"]):
            span = site["assignment"]
            if sha256(original_root/span["path"]) != span["source_sha256"]:
                raise ContractError("Bound replacement source changed")
            instance_name = "av_byte_" + identity("auto_vlsi.use_site.v1", {"path": span["path"], "start": span["start"]})[:16]
            # Separate library paths can include the same Canright dependencies.
            # Reconcile those by exact module source content before emission.
            raw = (f"{entry['module']} {instance_name}(.data_i({site['input']['text']}), "
                   f".data_o({site['output']['text']}));").encode()
            location = (span["start"], span["end"])
            prior = changes.setdefault(span["path"], {}).get(location)
            if prior is not None and prior != raw:
                raise ContractError("One common definition has incompatible elaborated replacement bindings")
            changes[span["path"]][location] = raw
            bindings.append({"instance": region["instance"], "site": i, "implementation": entry["implementation_id"],
                             "source_span": span, "input_bits": site["input_bits"], "output_bits": site["output_bits"]})
    for direction, entry in chosen.items():
        if not entry["identity"] and not any(b["implementation"] == entry["implementation_id"] for b in bindings):
            raise ContractError("No supported use site for requested nonidentity implementation")
    # Identical public dependencies are shared by their exact bytes, retaining a
    # deterministic first path. Duplicate source module definitions are illegal.
    unique_helpers, helper_digests = {}, set()
    for path, raw in sorted(helpers.items()):
        h = hashlib.sha256(raw).hexdigest()
        if h not in helper_digests:
            unique_helpers[path] = raw
            helper_digests.add(h)
    helpers = unique_helpers
    contents = {}
    for path, raw in original.items():
        edits = sorted(changes.get(path, {}).items(), reverse=True)
        last = len(raw)
        for (start, end), replacement in edits:
            if not 0 <= start < end <= last:
                raise ContractError("Overlapping source replacements")
            raw = raw[:start] + replacement + raw[end:]
            last = start
        contents[path] = raw
    for path, raw in helpers.items():
        contents[path] = raw
    # Preserve dependency ordering inside each provider. Stable de-duplication
    # chooses exact-content dependencies once, before top-level original RTL.
    helper_order, hashes = [], set()
    for direction in ("forward", "inverse"):
        for ref in chosen[direction]["sources"]:
            raw_hash = ref["sha256"]
            if raw_hash not in hashes:
                matching = [p for p, raw in helpers.items() if hashlib.sha256(raw).hexdigest() == raw_hash]
                if matching:
                    helper_order.append(matching[0])
                    hashes.add(raw_hash)
    candidate_spec = replace(spec, sources=tuple(helper_order) + spec.sources)
    return {"contents": contents, "design_spec": candidate_spec, "bindings": bindings,
            "structure_hash": identity("auto_vlsi.target_structure.v1", {d: e["structure_hash"] for d, e in chosen.items()})}


def materialize(original_root, spec, inventory, catalog_root, catalog, forward_id, inverse_id, destination):
    """Every candidate starts from R0, with controlled, bound statement replacements."""
    plan = plan_materialization(original_root, spec, inventory, catalog_root, catalog, forward_id, inverse_id)
    out = Path(destination).resolve()
    out.mkdir(parents=True, exist_ok=False)
    for path, raw in plan["contents"].items():
        durable_bytes(out/path, raw)
    candidate_spec = plan["design_spec"]
    candidate_inventory = ElaboratedDesign(out, candidate_spec).inventory()
    candidate_manifest = candidate_inventory["source_manifest"]
    record = {"schema_version": "auto_vlsi.candidate.v1", "emitter": "bound_statement_replace_v1",
              "original_source_sha256": inventory["source_manifest"]["sha256"], "catalog_sha256": catalog["sha256"],
              "forward_id": forward_id, "inverse_id": inverse_id, "bindings": plan["bindings"],
              "design_spec": candidate_spec.record(), "source_manifest": candidate_manifest,
              "elaboration_key": candidate_inventory["elaboration_key"],
              "structure_hash": plan["structure_hash"]}
    write_json(out/"candidate.json", record)
    return record
