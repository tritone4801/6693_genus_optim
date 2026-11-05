#!/usr/bin/env bash
# Run only after the finite native workflow is complete and its owners exited.
set -euo pipefail
set -o noclobber
delivery_output=$1
delivery_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
delivery_b64=$(base64 -w0 "$delivery_root/export_remote.py")
delivery_code="import base64;exec(compile(base64.b64decode(\"$delivery_b64\"),\"<completed_native_evidence_export>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$delivery_code'" > "$delivery_output"
