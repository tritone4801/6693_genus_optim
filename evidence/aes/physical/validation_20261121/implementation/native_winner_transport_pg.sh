#!/usr/bin/env bash
# Use the project's MobaXterm launcher before this headless cadpc12 transport.
set -euo pipefail
root=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1
python=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_06/native_environment/venv/bin/python
local_prefix=(taskset -c 0,1 nice -n 10)
ssh_command=(
    "${local_prefix[@]}" ssh
    -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf
    -o HostName=cadpc12.ee.columbia.edu -o User=sh4801
    -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts
    -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda
)
native="exec taskset -c 10,11,12,13 nice -n 10"
reader="exec taskset -c 12,13 nice -n 10"
action=$1
revision=$2
[[ $revision =~ ^[0-9a-f]{40}$ ]] || exit 2
release=$root/releases/$revision
case "$action" in
    stage)
        out=$(realpath "$3")
        locked=$(realpath "$4")
        expected=$("${local_prefix[@]}" sha256sum "$out/native_source.tar" | cut -d ' ' -f 1)
        names=(native_source.tar WINNER_INPUT_LOCK.json)
        if [[ -f $out/TRACK_POLICY.json ]]; then names+=(TRACK_POLICY.json); fi
        "${local_prefix[@]}" tar -cf - -C "$out" "${names[@]}" -C "$locked" \
            WINNER.json mapped_netlist.v final.sdc c1_certificate.json c2_certificate.json |
            "${ssh_command[@]}" "$native bash -c 'set -eu; umask 077; mkdir $release; tar -xf - -C $release'"
        "${ssh_command[@]}" "$native $python - '$release' '$expected' '$revision'" <<'PY'
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tarfile

root = Path(sys.argv[1])
source = root/"source"
archive = root/"native_source.tar"
actual = hashlib.sha256(archive.read_bytes()).hexdigest()
if actual != sys.argv[2]:
    raise ValueError("Transported source archive changed")
with tarfile.open(archive) as tar:
    members = tar.getmembers()
    if tar.pax_headers.get("comment") != sys.argv[3]:
        raise ValueError("Transported Git commit differs")
    for member in members:
        path = PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts or not (member.isfile() or member.isdir()):
            raise ValueError("Unsafe source archive member")
    source.mkdir()
    tar.extractall(source)
files = []
for path in sorted(source.rglob("*")):
    if path.is_file():
        files.append({"path": path.relative_to(source).as_posix(), "bytes": path.stat().st_size,
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
record = {"revision": sys.argv[3], "archive_sha256": actual, "files": files}
with (source/"IMPLEMENTATION_SOURCES.json").open("x") as out:
    json.dump(record, out, sort_keys=True)
    out.write("\n")
    out.flush()
    os.fsync(out.fileno())
print(json.dumps({"release": str(root), "revision": sys.argv[3], "source_archive_sha256": actual,
                  "source_files": len(files), "cpus": sorted(os.sched_getaffinity(0))}))
PY
        ;;
    guard-test)
        "${ssh_command[@]}" "$native bash -s" <<REMOTE
set -euo pipefail
cd '$release/source'
export PYTHONPATH="\$PWD" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
test ! -e '$release/guard_fixture'
exec timeout 100s '$python' -B -m pytest -q -p no:cacheprovider --basetemp='$release/guard_fixture' --junitxml='$release/NATIVE_GUARD_TESTS.xml' auto_vlsi_postlock/tests/test_winner_runtime.py
REMOTE
        ;;
    create|resume|status|fetch|reconsume)
        attempt=$3
        [[ $attempt =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
        context=$root/contexts/$attempt
        dispatch=$root/dispatch_$attempt
        case "$action" in
            create)
                phase=$4
                case "$phase" in geometry|pdn|qualify|final) ;; *) exit 2 ;; esac
                qualification=${5:-}
                [[ -z $qualification || $qualification =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
                innovus_release=${6:-21.16}
                case "$innovus_release" in 21.16|21.18|19.10) ;; *) exit 2 ;; esac
                grid_context=${7:-}
                [[ -z $grid_context || $grid_context =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
                policy=
                if [[ $phase != geometry ]]; then policy="--track-policy $release/TRACK_POLICY.json"; fi
                prior=
                if [[ -n $qualification ]]; then prior="--qualification $root/contexts/$qualification/FINAL_PHYSICAL_RESULT.json"; fi
                grid=
                if [[ -n $grid_context ]]; then grid="--power-grid-from $root/contexts/$grid_context"; fi
                nominal=
                case "${8:-}" in
                    '') ;;
                    nominal_pad_pitch) nominal=--pad-nominal-pitch-override ;;
                    *) exit 2 ;;
                esac
                trim=
                case "${9:-}" in
                    '') ;;
                    trim_m1) trim=--trim-power-ends ;;
                    *) exit 2 ;;
                esac
                retry_context=${10:-}
                [[ -z $retry_context || $retry_context =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
                retry=
                if [[ -n $retry_context ]]; then retry="--retry-from $root/contexts/$retry_context"; fi
                "${ssh_command[@]}" "$native bash -s" <<REMOTE
set -euo pipefail
umask 077
cd '$release/source'
export PYTHONPATH="\$PWD" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
test -f '$release/NATIVE_GUARD_TESTS.xml'
test ! -e '$context'
mkdir '$dispatch'
nohup '$python' -B -m auto_vlsi_postlock.validate_winner create --root '$context' --staged '$release' --phase '$phase' --innovus-release '$innovus_release' $policy $prior $grid $nominal $trim $retry </dev/null >'$dispatch/controller.log' 2>&1 &
pid=\$!
'$python' -B -c 'import json,sys; from auto_vlsi.runtime import process_identity; print(json.dumps(process_identity(int(sys.argv[1]))))' "\$pid"
REMOTE
                ;;
            resume)
                "${ssh_command[@]}" "$native bash -s" <<REMOTE
set -euo pipefail
cd '$release/source'
export PYTHONPATH="\$PWD" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
exec '$python' -B -m auto_vlsi_postlock.validate_winner resume --root '$context'
REMOTE
                ;;
            reconsume)
                source_attempt=$4
                [[ $source_attempt =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
                resume_arg=
                case "${5:-}" in
                    '') ;;
                    resume) resume_arg=--resume ;;
                    *) exit 2 ;;
                esac
                "${ssh_command[@]}" "$native bash -s" <<REMOTE
set -euo pipefail
cd '$release/source'
export PYTHONPATH="\$PWD" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
exec '$python' -B -m auto_vlsi_postlock.validate_winner reconsume-qualification --root '$context' --source '$root/contexts/$source_attempt' --staged '$release' $resume_arg
REMOTE
                ;;
            status)
                "${ssh_command[@]}" "$reader bash -s" <<REMOTE
set -euo pipefail
cd '$release/source'
export PYTHONPATH="\$PWD" PYTHONDONTWRITEBYTECODE=1
if test -f '$context/status.json'; then
  '$python' -B -m auto_vlsi_postlock.validate_winner readback --root '$context'
fi
tail -n 6 '$dispatch/controller.log' | cut -c1-1200
REMOTE
                ;;
            fetch)
                destination=$4
                (
                    set -o noclobber
                    "${ssh_command[@]}" "$reader bash -s" > "$destination" <<REMOTE
set -euo pipefail
test -f '$context/FINAL_PHYSICAL_RESULT.json'
cd '$root'
set -- 'contexts/$attempt' 'releases/$revision/NATIVE_GUARD_TESTS.xml'
if test -d 'dispatch_$attempt'; then set -- "\$@" 'dispatch_$attempt'; fi
tar -czf - --exclude='*/runtime_home' --exclude='*/tmp' -- \
    "\$@"
REMOTE
                )
                ;;
        esac
        ;;
    *) echo 'Use stage, guard-test, create, resume, status, fetch or reconsume' >&2; exit 2 ;;
esac
