"""Bundle only new public sources/code and exact qualification inputs."""
import argparse
import io
from pathlib import Path
import tarfile
from auto_vlsi.catalog import materialize
from auto_vlsi.common import canonical, file_ref, read_json, write_json
from auto_vlsi.contracts import AES_SOURCES, DesignSpec, snapshot_original
from auto_vlsi.frontend import ElaboratedDesign


def build(out, catalog_root, dependencies=None, software_qualification=None, native_environment=None, mapped_fixture=None, retained_native_cases=None):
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
    if dependencies:
        dependencies = Path(dependencies).resolve()
        for p in dependencies.rglob('*'):
            if p.is_file():
                files['dependency_inputs/'+p.relative_to(dependencies).as_posix()] = p
    if software_qualification:
        for name in ('execution.json','local_software_tests.xml','pytest.log'):
            files['software_qualification/'+name] = Path(software_qualification).resolve()/name
    if native_environment:
        files['native_environment_pointer.json'] = Path(native_environment).resolve()
    if mapped_fixture:
        files['mapped_fixture.json'] = Path(mapped_fixture).resolve()
    if retained_native_cases:
        files['retained_native_cases.json'] = Path(retained_native_cases).resolve()
    for directory in ('auto_vlsi/vendor','auto_vlsi_tests'):
        for p in (checkout/directory).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                files[p.relative_to(checkout).as_posix()] = p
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
    parser.add_argument("--dependencies")
    parser.add_argument("--software-qualification")
    parser.add_argument("--native-environment")
    parser.add_argument("--mapped-fixture")
    parser.add_argument("--retained-native-cases")
    args = parser.parse_args()
    build(args.out, args.catalog, args.dependencies, args.software_qualification, args.native_environment, args.mapped_fixture, args.retained_native_cases)
