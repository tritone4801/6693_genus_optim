"""Reuse exact immutable technology interpretation, never native measurements."""
from __future__ import annotations
from contextlib import contextmanager
import gzip
import os
from pathlib import Path
import time
from decimal import Decimal
from R9.native.scientific import metrics, technology
from .common import ContractError, file_ref, identity, read_json, sha256, write_json, durable_bytes


@contextmanager
def exclusive_lock(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if stream.tell() == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


class TechnologyStore:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.memory = {}

    def resolve(self, library_paths, lef_paths, units_and_policy):
        """All identities are recomputed; paths/timestamps never authorize reuse."""
        library_paths = [Path(p).resolve() for p in library_paths]
        lef_paths = [Path(p).resolve() for p in lef_paths]
        bound = {"libraries": [{"name": p.name, "sha256": sha256(p), "bytes": p.stat().st_size} for p in library_paths],
                 "lefs": [{"name": p.name, "sha256": sha256(p), "bytes": p.stat().st_size} for p in lef_paths],
                 "parser_sha256": sha256(technology.__file__), "units_and_policy": units_and_policy,
                 "schema_version": "auto_vlsi.technology_store.v1"}
        key = identity("auto_vlsi.technology_store.v1", bound)
        root = self.directory/key
        with exclusive_lock(self.directory/(key + ".lock")):
            if (root/"manifest.json").exists():
                manifest = read_json(root/"manifest.json")
                if manifest["input"] != bound:
                    raise ContractError("Technology cache input identity differs")
                if sha256(root/"tables.json") != manifest["tables_sha256"]:
                    raise ContractError("Technology interpretation artifact changed")
                for row in manifest["decoded"]:
                    p = root/row["path"]
                    if sha256(p) != row["sha256"] or p.stat().st_size != row["bytes"]:
                        raise ContractError("Decoded Liberty artifact changed")
                if key not in self.memory:
                    data = read_json(root/"tables.json")
                    self.memory[key] = {"liberty": {(r["library"], r["cell"]): r["value"] for r in data["liberty"]},
                                        "lef": {r["cell"]: r["value"] for r in data["lef"]}}
                tables = self.memory[key]
                hit = True
            else:
                root.mkdir(parents=True, exist_ok=False)
                decoded = []
                for i, p in enumerate(library_paths):
                    raw = gzip.open(p, "rb").read() if p.suffix == ".gz" else p.read_bytes()
                    target = root/f"{i:02d}_{p.name.removesuffix('.gz')}"
                    durable_bytes(target, raw)
                    decoded.append(file_ref(target, logical_path=target.name))
                tables = {"liberty": technology.liberty_cell_areas([root/r["path"] for r in decoded]),
                          "lef": technology.lef_cell_areas(lef_paths)}
                data = {"liberty": [{"library": k[0], "cell": k[1], "value": v} for k, v in sorted(tables["liberty"].items())],
                        "lef": [{"cell": k, "value": v} for k, v in sorted(tables["lef"].items())]}
                write_json(root/"tables.json", data)
                manifest = {"key": key, "input": bound, "decoded": decoded,
                            "tables_sha256": sha256(root/"tables.json"), "created_utc": time.time()}
                write_json(root/"manifest.json", manifest)
                self.memory[key] = tables
                hit = False
        # Detect mutation during decompression/parsing too.
        if ([sha256(p) for p in library_paths] != [r["sha256"] for r in bound["libraries"]] or
            [sha256(p) for p in lef_paths] != [r["sha256"] for r in bound["lefs"]]):
            raise ContractError("Technology inputs changed during interpretation")
        return {"key": key, "tables": tables, "libraries": [str(root/r["path"]) for r in manifest["decoded"]],
                "lef_paths": [str(p) for p in lef_paths], "manifest": manifest, "cache_hit": hit}


def consume_native_measurement(directory, expected_identity, resolved):
    """Pass the already content-verified source tables through both existing APIs."""
    measured = metrics.parse_native_run(directory, expected_identity=expected_identity,
        library_paths=resolved["libraries"], lef_paths=resolved["lef_paths"], source_tables=resolved["tables"])
    policy = metrics.native_policy_facts(directory, resolved["libraries"], source_areas=resolved["tables"]["liberty"])
    exact = Decimal(0)
    for row in metrics._native_table(Path(directory)/"leaf_cells.tsv", ["instance", "lib_cell", "native_area"]):
        _, library, cell = row["lib_cell"].split("/")
        exact += Decimal(resolved["tables"]["liberty"][(library, cell)]["raw_area"])
    if exact <= 0 or float(exact) != measured["mapped_standard_cell_area"]:
        raise ContractError("Authoritative decimal and numeric area views disagree")
    measured["area_decimal"] = str(exact)
    return measured, policy
