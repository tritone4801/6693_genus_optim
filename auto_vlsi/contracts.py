"""Immutable design, elaboration, and synthesis-action contracts."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from itertools import product
from pathlib import Path
import re
from .common import ContractError, check_ref, durable_bytes, file_ref, identity, write_json


@dataclass(frozen=True, order=True)
class Recipe:
    generic: str
    map: str
    opt: str

    def __post_init__(self):
        if self.generic not in ("medium", "high") or self.map not in ("medium", "high") or self.opt not in ("medium", "high", "extreme"):
            raise ContractError("Unsupported effort recipe")

    @property
    def code(self):
        return "".join({"medium": "M", "high": "H", "extreme": "E"}[x] for x in (self.generic, self.map, self.opt))

    @property
    def key(self):
        return identity("auto_vlsi.recipe.v1", asdict(self))


G0 = Recipe("medium", "high", "high")
G1 = Recipe("high", "high", "high")
RECIPES = tuple(Recipe(*p) for p in product(("medium", "high"), ("medium", "high"), ("medium", "high", "extreme")))


@dataclass(frozen=True)
class DesignSpec:
    top: str
    sources: tuple[str, ...]
    include_dirs: tuple[str, ...] = ()
    defines: tuple[str, ...] = ()
    parameters: tuple[str, ...] = ()
    compilation_unit_policy: str = "single_unit"
    language: str = "1800-2017"
    clock: str = "clk"
    reset: str = "reset_n"
    reset_kind: str = "asynchronous_active_low"
    observation: dict = field(default_factory=lambda: {
        "all_outputs_every_cycle": True, "added_input_assumptions": [],
        "initial_state": "native_sequential_correspondence_no_forced_state"})

    def __post_init__(self):
        for name in ("sources", "include_dirs", "defines", "parameters"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", self.top):
            raise ContractError("Invalid top identifier")
        if not self.sources or len(set(self.sources)) != len(self.sources):
            raise ContractError("The ordered source set must be nonempty and unique")
        if self.compilation_unit_policy not in ("single_unit", "separate_units"):
            raise ContractError("Unknown compilation-unit policy")
        if self.observation.get("all_outputs_every_cycle") is not True or self.observation.get("added_input_assumptions") != []:
            raise ContractError("The initial flow preserves every observable cycle without new assumptions")

    def record(self):
        return asdict(self)

    def source_manifest(self, root, dependencies=(), dependency_edges=()):
        paths = self.sources + tuple(x for x in dependencies if x not in self.sources)
        refs = []
        for path in paths:
            ref = file_ref(Path(root)/path, logical_path=path)
            check_ref(root, ref)
            refs.append(ref)
        body = {"schema_version": "auto_vlsi.source_bundle.v1", "ordered_sources": list(self.sources),
                "files": refs, "dependency_edges": list(dependency_edges)}
        return dict(body, sha256=identity("auto_vlsi.source_bundle.v1", body))

    def elaboration_key(self, manifest, frontend, external_models=(), relevant_environment=None):
        return identity("auto_vlsi.elaboration.v1", {"sources": manifest["sha256"],
            "design": self.record(), "frontend": frontend, "external_models": list(external_models),
            "relevant_environment": relevant_environment or {}})


def snapshot_original(root, destination, spec, *, dependencies=(), dependency_edges=()):
    """Copy original bytes, never pretty-print, concatenate, or re-emit the baseline."""
    manifest = spec.source_manifest(root, dependencies, dependency_edges)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    for ref in manifest["files"]:
        source = check_ref(root, ref)
        durable_bytes(destination/ref["path"], source.read_bytes())
        check_ref(destination, ref)
    # Read-only mode is defense in depth; all consumers still check raw identities.
    for ref in manifest["files"]:
        (destination/ref["path"]).chmod(0o444)
    write_json(destination/"source_manifest.json", manifest)
    return manifest


AES_SOURCES = tuple("src/rtl/" + x for x in (
    "aes_sbox.v", "aes_inv_sbox.v", "aes_key_mem.v", "aes_encipher_block.v",
    "aes_decipher_block.v", "aes_core.v", "aes.v"))
AES_PORTS = {"clk": ("in", 1), "reset_n": ("in", 1), "cs": ("in", 1),
             "we": ("in", 1), "address": ("in", 8), "write_data": ("in", 32),
             "read_data": ("out", 32)}
