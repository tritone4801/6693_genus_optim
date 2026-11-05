"""Stdin bundle receiver: existing exclusion held before task-owned writes.

Invoked only with the configured native Python over the existing strict SSH
profile. No original project, home, site, PDK or license file is modified.
"""
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import socket
import stat
import subprocess
import sys
import tarfile

parent = Path("/workdir/sh4801_codex_EECS6693_DA1_20261016_R2")
root = parent/sys.argv[1]
entrypoint = sys.argv[3] if len(sys.argv)>3 else 'auto_vlsi.tools.qualify_native_smoke'
if entrypoint not in ('auto_vlsi.tools.qualify_native_smoke','auto_vlsi.tools.setup_native_environment','auto_vlsi.tools.qualify_integration','auto_vlsi.tools.qualify_mapped_proof','auto_vlsi.tools.qualify_reentry'):
    raise RuntimeError('Unregistered native controller entrypoint')
if (socket.getfqdn() != "cadpc12.ee.columbia.edu" or os.getuid() != 35234 or
        not sys.argv[1].startswith("AUTO_VLSI_NATIVE_") or "/" in sys.argv[1] or ".." in sys.argv[1] or
        parent.resolve() != parent or not parent.is_dir() or parent.stat().st_uid != os.getuid()):
    raise RuntimeError("Native host/user/unique write-root identity differs")
pool = {0,1,2,3} if entrypoint.endswith('qualify_native_smoke') else {10,11,12,13}
os.sched_setaffinity(0,pool)
lock_path = Path("/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock")
before = lock_path.lstat()
if not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid():
    raise RuntimeError("The existing shared exclusion file differs")
fd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
after = os.fstat(fd)
if (after.st_dev, after.st_ino, after.st_uid) != (before.st_dev, before.st_ino, before.st_uid):
    raise RuntimeError("The existing exclusion inode changed during open")
fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
mount = subprocess.run(["findmnt", "-n", "-o", "FSTYPE,OPTIONS", "--target", str(parent)], stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, text=True, timeout=10)
if mount.returncode or "xfs" not in mount.stdout or "noquota" not in mount.stdout:
    raise RuntimeError("Native local XFS/noquota write domain is not proven")
vfs = os.statvfs(parent)
available = next(int(x.split()[1])*1024 for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:"))
bootstrap_reserve_gib = 3 if entrypoint.endswith(('qualify_integration','qualify_mapped_proof','qualify_reentry')) else 6
if vfs.f_bavail*vfs.f_frsize < 5*1024**3 or vfs.f_favail < 10000 or available < bootstrap_reserve_gib*1024**3+256*1024**2:
    raise RuntimeError("Native bootstrap storage or amended bounded-helper memory admission failed")
raw = sys.stdin.buffer.read(32*1024**2+1)
if len(raw) > 32*1024**2 or hashlib.sha256(raw).hexdigest() != sys.argv[2]:
    raise RuntimeError("Probe bundle identity/size differs")
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
    members = archive.getmembers()
    if sum(m.size for m in members) > 128*1024**2:
        raise RuntimeError("Probe uncompressed bound exceeded")
    for m in members:
        path = PurePosixPath(m.name)
        if path.is_absolute() or ".." in path.parts or "\\" in m.name or not (m.isfile() or m.isdir()):
            raise RuntimeError("Unsafe probe member")
    root.mkdir(exist_ok=False)
    for m in members:
        path = root.joinpath(*PurePosixPath(m.name).parts)
        if m.isdir():
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(m) as source, path.open("xb") as destination:
                destination.write(source.read())
            path.chmod(m.mode & 0o666)
    manifest = json.loads((root/"deployment_manifest.json").read_text())
    for ref in manifest["files"]:
        path = root/ref["path"]
        if path.stat().st_size != ref["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != ref["sha256"]:
            raise RuntimeError("Deployed public code/source identity differs")
with (root/"received_bundle.tar.gz").open("xb") as stream:
    stream.write(raw)
for path in (root/"runtime_home", root/"runtime_tmp"):
    path.mkdir()
environment = dict(os.environ, HOME=str(root/"runtime_home"), TMPDIR=str(root/"runtime_tmp"),
    OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONPATH=str(root))
native_python = sys.executable
if entrypoint.endswith(('qualify_integration','qualify_mapped_proof','qualify_reentry')):
    pointer = json.loads((root/'native_environment_pointer.json').read_text())
    reference = pointer['installation']
    installed_path = Path(reference['path'])
    if (not installed_path.resolve().is_relative_to(parent) or not installed_path.parent.name=='native_environment' or
            installed_path.stat().st_size!=reference['bytes'] or hashlib.sha256(installed_path.read_bytes()).hexdigest()!=reference['sha256']):
        raise RuntimeError('The task-owned offline environment pointer changed')
    installed = json.loads(installed_path.read_text())
    native_python = installed['python_file']['path']
    if (Path(native_python).stat().st_size!=installed['python_file']['bytes'] or
            hashlib.sha256(Path(native_python).read_bytes()).hexdigest()!=installed['python_file']['sha256']):
        raise RuntimeError('The qualified offline interpreter identity changed')
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
with (root/"controller.log").open("xb") as output:
    child = subprocess.Popen([native_python, "-m", entrypoint, "--root", str(root/"qualification"),
        "--inherited-lock-fd", str(fd)], cwd=root, env=environment, stdout=output, stderr=subprocess.STDOUT,
        start_new_session=True, pass_fds=(fd,))
sys.path.insert(0, str(root))
from auto_vlsi.runtime import process_identity
started = {"schema_version": "auto_vlsi.native_probe_dispatch.v1", "root": str(root), "controller": process_identity(child.pid),
    "bundle_sha256": sys.argv[2], "observed_available_memory_bytes": available,
    "scope": "controlled serial native qualification, not formal search", "main_campaign_started": False}
(root/"dispatch.json").write_text(json.dumps(started, sort_keys=True)+"\n")
print(json.dumps(started, sort_keys=True), flush=True)
os.close(fd)
