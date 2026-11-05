"""Build a task-owned offline Python/Icarus environment under a held stage lease.

This helper is intended to run through NativeStageRunner. It performs no remote
downloads, system package installs, site modifications, or home-directory writes.
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import tarfile
import time
from auto_vlsi.common import ContractError, check_ref, file_ref, read_json, write_json


def install(inputs, destination):
    inputs, destination = Path(inputs).resolve(), Path(destination).resolve()
    manifest = read_json(inputs/"dependency_inputs.json")
    refs = [{k: r[k] for k in ("path", "bytes", "sha256")} for r in
            manifest["wheels"]+[manifest["icarus_source"], manifest["gperf_source"]]]
    for ref in refs:
        check_ref(inputs, ref)
    tools = {}
    for name in ("gcc", "g++", "make", "bison", "flex", "autoconf"):
        executable = shutil.which(name)
        if not executable:
            raise ContractError("Required native offline build tool is unavailable: "+name)
        tools[name] = file_ref(Path(executable).resolve())
    destination.mkdir(parents=True, exist_ok=False)
    report = {"schema_version": "auto_vlsi.native_dependency_install.v1", "inputs": file_ref(inputs/"dependency_inputs.json"),
              "host": platform.node(), "python": sys.version, "tools": tools, "started_utc": time.time(), "commands": []}
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1", PYTHONNOUSERSITE="1")

    def run(argv, name, cwd=destination):
        started = time.time()
        with (destination/(name+".log")).open("xb") as stream:
            done = subprocess.run([str(a) for a in argv], cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT, check=False)
        report["commands"].append({"argv": [str(a) for a in argv], "cwd": str(cwd), "exit_code": done.returncode,
                                   "started_utc": started, "ended_utc": time.time(), "stdout": file_ref(destination/(name+".log"))})
        if done.returncode:
            raise ContractError("Offline native setup failed at "+name+"; inspect its retained raw log")

    def extract(ref, target):
        target.mkdir()
        bare = {k: ref[k] for k in ("path", "bytes", "sha256")}
        with tarfile.open(check_ref(inputs, bare), "r:gz") as archive:
            for member in archive.getmembers():
                p = PurePosixPath(member.name)
                if p.is_absolute() or ".." in p.parts or not (member.isfile() or member.isdir()):
                    raise ContractError("Unsupported offline source archive member")
            archive.extractall(target)

    try:
        venv = destination/"venv"
        run([sys.executable, "-m", "venv", venv], "venv")
        py = venv/"bin/python"
        run([py, "-m", "pip", "install", "--no-index", "--find-links", inputs/"wheels", "--require-hashes",
             "--only-binary=:all:", "-r", inputs/"requirements.lock"], "offline_pip")
        gperf_base = destination/"gperf_source"
        extract(manifest["gperf_source"], gperf_base)
        gperf_source = gperf_base/("gperf-"+manifest["gperf_source"]["release"])
        gperf_prefix = destination/"gperf"
        run([str(gperf_source/"configure"), "--prefix="+str(gperf_prefix)], "gperf_configure", gperf_source)
        run(["make", "-j2"], "gperf_make", gperf_source)
        run(["make", "install"], "gperf_install", gperf_source)
        env["PATH"] = str(gperf_prefix/"bin")+os.pathsep+env["PATH"]
        source_base = destination/"source"
        extract(manifest["icarus_source"], source_base)
        source = source_base/("iverilog-"+manifest["icarus_source"]["commit"])
        prefix = destination/"icarus"
        run(["sh", "autoconf.sh"], "autoconf", source)
        run([str(source/"configure"), "--prefix="+str(prefix)], "configure", source)
        run(["make", "-j2"], "make", source)
        run(["make", "install"], "install", source)
        run([py, "-c", "import json,sys,pyslang,numpy,jsonschema,pytest; print(json.dumps({'python':sys.version,'pyslang':pyslang.__version__,'numpy':numpy.__version__,'pytest':pytest.__version__}))"], "python_versions")
        run([prefix/"bin/iverilog", "-V"], "iverilog_version")
        run([prefix/"bin/vvp", "-V"], "vvp_version")
        for ref in refs:
            check_ref(inputs, ref)
        report.update(status="INSTALLED_NOT_YET_NATIVE_C0_QUALIFIED", python_file=file_ref(py),
                      icarus={"executable": str(prefix/"bin/iverilog"), "vvp": str(prefix/"bin/vvp"),
                              "ivl_root": str(prefix/"lib/ivl")})
    except BaseException as error:
        report.update(status="FAILED", error=type(error).__name__+": "+str(error))
        raise
    finally:
        report["ended_utc"] = time.time()
        write_json(destination/"installation.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    install(args.inputs, args.out)
