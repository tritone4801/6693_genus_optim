#!/usr/bin/env bash
set -euo pipefail
umask 077
root=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1
rel="$root/releases/579efd5c701ecd5d7b29de654d5c99eadb667fc5"
ctxdir="$root/contexts"
python=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_06/native_environment/venv/bin/python
basis="$ctxdir/route_observe_20261121_03/FINAL_PHYSICAL_RESULT.json"
test "$(hostname -s)" = cadpc12
test "$(id -un)" = sh4801
cd "$rel/source"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
test -f "$rel/NATIVE_GUARD_TESTS.xml"
test -f "$rel/LIVE_REPORT_TESTS.xml"
run_phase() {
    local phase="$1" id="$2" expected="$3" outer_limit="$4" qualifier="$5"
    local ctx="$ctxdir/$id" dispatch="$root/dispatch_$id"
    local args=()
    if [[ -n "$qualifier" ]]; then args+=(--qualification "$ctxdir/$qualifier/FINAL_PHYSICAL_RESULT.json"); fi
    test ! -e "$ctx"
    mkdir "$dispatch"
    echo "$(date -u +%FT%TZ) $phase $id started"
    timeout --foreground "$outer_limit" "$python" -B -m auto_vlsi_postlock.validate_winner create \
        --root "$ctx" --staged "$rel" --phase "$phase" --innovus-release 21.18 \
        --track-policy "$rel/TRACK_POLICY.json" --pad-nominal-pitch-override --trim-power-ends \
        --live-after "$basis" "${args[@]}" > "$dispatch/controller.log" 2>&1
    "$python" -B - "$ctx" "$expected" <<'PY'
from pathlib import Path
import sys
from auto_vlsi_postlock.winner_owner import sealed_result
v=sealed_result(Path(sys.argv[1]))
if not v:
    raise ValueError("Missing native seal")
print(v["context_id"],v["flow_status"],v["validation_status"],v.get("cause"),flush=True)
if v["flow_status"] != sys.argv[2] or "reserved_resources" in v:
    raise ValueError("Phase did not satisfy its advancement condition")
PY
}
run_phase pdn pdn_live_map_20261121_01 PDN_QUALIFIED 1770s ''
run_phase qualify qualify_live_map_20261121_01 CTS_QUALIFIED 5370s pdn_live_map_20261121_01
run_phase final route_live_map_20261121_01 ROUTED 16270s qualify_live_map_20261121_01
