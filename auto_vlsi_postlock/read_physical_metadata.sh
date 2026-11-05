#!/usr/bin/env bash
set -euo pipefail
physical_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
physical_b64=$(base64 -w0 "$physical_root/read_physical_metadata.py")
physical_tracks_b64=$(python3 - "$physical_root/physical_plan.py" <<'PY'
import ast,base64,pathlib,sys
source=pathlib.Path(sys.argv[1]).read_text()
node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='uniform_pin_tracks')
print(base64.b64encode(ast.get_source_segment(source,node).encode()).decode())
PY
)
physical_code="import base64;exec(compile(base64.b64decode(\"$physical_b64\"),\"<read_only_selected_physical_geometry_facts>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$physical_code' '$physical_tracks_b64'"
