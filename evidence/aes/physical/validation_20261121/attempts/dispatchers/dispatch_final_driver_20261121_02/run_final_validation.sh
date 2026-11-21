#!/usr/bin/env bash
set -euo pipefail
umask 077
revision=$1
qualification=$2
[[ "$revision" =~ ^[0-9a-f]{40}$ && "$qualification" =~ ^qualify_live_map_20261121_[A-Za-z0-9_]+$ ]] || exit 2
root=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1
release="$root/releases/$revision"
id=route_live_map_20261121_02
context="$root/contexts/$id"
dispatch="$root/dispatch_$id"
python=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_06/native_environment/venv/bin/python
cd "$release/source"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
test "$(hostname -s)" = cadpc12
test "$(id -un)" = sh4801
test -s "$release/NATIVE_GUARD_TESTS.xml"
test -s "$release/LIVE_REPORT_TESTS.xml"
test ! -e "$context"
test ! -e "$root/contexts/route_live_map_20261121_01"
timeout 65s "$python" -B - "$root" "$qualification" "$revision" <<'PY'
import hashlib, json, os, sys
from pathlib import Path
from auto_vlsi_postlock.winner_owner import sealed_result
root=Path(sys.argv[1])
qual=sealed_result(root/"contexts"/sys.argv[2])
assert qual and qual["flow_status"]=="CTS_QUALIFIED" and "reserved_resources" not in qual
assert sorted(os.sched_getaffinity(0))==[10,11,12,13] and os.getpriority(os.PRIO_PROCESS,0)>=10
pre=root/"dispatch_route_live_map_20261121_01/SUPERSEDED_BEFORE_LAUNCH.json"
assert hashlib.sha256(pre.read_bytes()).hexdigest()=="6f60d9a979a14df940c8718b624c9f1d29269b1574f84346bd57fd46a3e44c1d"
lock=json.loads((root/"releases"/sys.argv[3]/"WINNER_INPUT_LOCK.json").read_bytes())
assert lock["implementation_revision"]==sys.argv[3]
print("QUALIFIED_INPUT",qual["context_id"],lock["locked_files"]["mapped_netlist.v"]["sha256"],flush=True)
PY
mkdir "$dispatch"
printf '%s %s final create\n' "$(date -u +%FT%TZ)" "$id"
timeout --foreground 16270s "$python" -B -m auto_vlsi_postlock.validate_winner create \
  --root "$context" --staged "$release" --phase final --innovus-release 21.18 \
  --track-policy "$release/TRACK_POLICY.json" --pad-nominal-pitch-override --trim-power-ends \
  --live-after "$root/contexts/route_observe_20261121_03/FINAL_PHYSICAL_RESULT.json" \
  --qualification "$root/contexts/$qualification/FINAL_PHYSICAL_RESULT.json" \
  >"$dispatch/controller.log" 2>&1
timeout 65s "$python" -B - "$context" <<'PY'
from pathlib import Path
import sys
from auto_vlsi_postlock.winner_owner import sealed_result
r=sealed_result(Path(sys.argv[1]))
if not r:
    raise ValueError("Missing committed final seal")
print(r["context_id"],r["flow_status"],r["validation_status"],r.get("cause"),r.get("failed_gates"),r.get("unresolved_gates"),flush=True)
if "reserved_resources" in r:
    raise ValueError("Ownership reservation remains unresolved")
PY
