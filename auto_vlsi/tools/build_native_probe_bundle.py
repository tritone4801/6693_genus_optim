"""Bundle only new public sources/code and exact qualification inputs."""
import argparse
import io
from pathlib import Path
import tarfile
from auto_vlsi.catalog import materialize
from auto_vlsi.common import canonical, file_ref, read_json, write_json
from auto_vlsi.contracts import AES_SOURCES, DesignSpec, snapshot_original
from auto_vlsi.frontend import ElaboratedDesign


def build(out, catalog_root):
    checkout = Path(__file__).parents[2]
    out, catalog_root = Path(out).resolve(), Path(catalog_root).resolve()
    out.mkdir(parents=True, exist_ok=False)
    spec = DesignSpec("aes", AES_SOURCES)
    prepared = out/"qualification_inputs"
    snapshot_original(checkout/"auto_vlsi/vendor/secworks_aes", prepared/"original", spec)
    snapshot_original(checkout/"auto_vlsi/vendor/secworks_aes", prepared/"clone", spec)
    inventory = ElaboratedDesign(prepared/"original", spec).inventory()
    write_json(prepared/"original_inventory.json", inventory)
    catalog = read_json(catalog_root/"catalog.json")
    materialize(prepared/"original", spec, inventory, catalog_root, catalog, "forward:canright", "inverse:original", prepared/"canright")
    r0 = materialize(prepared/"original", spec, inventory, catalog_root, catalog, "forward:original", "inverse:original", out/"r0")
    write_json(prepared/"r0_candidate.json", r0)
    files = {p.relative_to(checkout).as_posix(): p for p in (checkout/"auto_vlsi").glob("*.py")}
    for sub, pattern in (("auto_vlsi/native", "*"), ("auto_vlsi/tools", "*.py"), ("R9/native/scientific", "*.py")):
        for p in (checkout/sub).glob(pattern):
            if p.is_file():
                files[p.relative_to(checkout).as_posix()] = p
    for p in prepared.rglob("*"):
        if p.is_file():
            files["qualification_inputs/"+p.relative_to(prepared).as_posix()] = p
    refs = [file_ref(p, logical_path=logical) for logical, p in sorted(files.items())]
    manifest = {"schema_version": "auto_vlsi.native_probe_deployment.v1", "files": refs,
        "scope": "public implementation and exact qualification inputs; no proprietary model copies"}
    write_json(out/"deployment_manifest.json", manifest)
    target = out/"native_probe.tar.gz"
    with tarfile.open(target, "w:gz") as archive:
        for logical, p in sorted(files.items()):
            info = tarfile.TarInfo(logical)
            raw = p.read_bytes()
            immutable_reference = logical.startswith(("qualification_inputs/original/src/", "qualification_inputs/clone/src/"))
            info.size, info.mode, info.mtime = len(raw), 0o444 if immutable_reference else 0o644, 0
            archive.addfile(info, io.BytesIO(raw))
        raw = canonical(manifest)
        info = tarfile.TarInfo("deployment_manifest.json")
        info.size, info.mode, info.mtime = len(raw), 0o644, 0
        archive.addfile(info, io.BytesIO(raw))
    result = file_ref(target)
    write_json(out/"bundle.json", result)
    print(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--catalog", required=True)
    args = parser.parse_args()
    build(args.out, args.catalog)
