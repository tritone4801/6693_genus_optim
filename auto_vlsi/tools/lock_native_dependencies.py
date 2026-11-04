"""Pin downloaded native wheels/source bytes for an offline task-local setup."""
import argparse
from pathlib import Path
from packaging.utils import parse_wheel_filename
from auto_vlsi.common import ContractError, durable_bytes, file_ref, write_json


def lock(root):
    root = Path(root).resolve()
    wheels, requirements, names = [], [], set()
    for p in sorted((root/"wheels").glob("*.whl")):
        name, version, _, _ = parse_wheel_filename(p.name)
        if name in names:
            raise ContractError("Ambiguous offline package version")
        names.add(name)
        ref = file_ref(p, logical_path=p.relative_to(root).as_posix())
        wheels.append(dict(ref, package=name, version=str(version)))
        requirements.append(f"{name}=={version} --hash=sha256:{ref['sha256']}\n")
    required = {"pyslang", "numpy", "jsonschema", "pytest"}
    if not required <= names:
        raise ContractError("Missing required native Python package")
    source = root/"iverilog-4fd5291632232fbe1ba49b2c26bb6b2bf1c6c9cf.tar.gz"
    manifest = {"schema_version": "auto_vlsi.native_dependency_inputs.v1", "python": "3.11",
        "platform": "Linux x86_64, glibc 2.28 or compatible", "wheels": wheels,
        "icarus_source": dict(file_ref(source, logical_path=source.name),
            upstream="https://github.com/steveicarus/iverilog", release="v12_0",
            commit="4fd5291632232fbe1ba49b2c26bb6b2bf1c6c9cf",
            source_url="https://codeload.github.com/steveicarus/iverilog/tar.gz/4fd5291632232fbe1ba49b2c26bb6b2bf1c6c9cf"),
        "gperf_source": dict(file_ref(root/"gperf-3.1.tar.gz", logical_path="gperf-3.1.tar.gz"),
                             upstream="https://www.gnu.org/software/gperf/", release="3.1",
                             source_url="https://ftp.gnu.org/gnu/gperf/gperf-3.1.tar.gz"),
        "scope": "downloaded build/install inputs; native installation and qualification still required"}
    durable_bytes(root/"requirements.lock", "".join(requirements).encode())
    write_json(root/"dependency_inputs.json", manifest)
    print({"wheels": len(wheels), "source_bytes": manifest["icarus_source"]["bytes"], "manifest": file_ref(root/"dependency_inputs.json")})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--directory", required=True)
    args = p.parse_args()
    lock(args.directory)
