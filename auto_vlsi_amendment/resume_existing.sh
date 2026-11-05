#!/usr/bin/env bash
set -euo pipefail
amendment_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
amendment_b64=$(base64 -w0 "$amendment_root/resume_existing.py")
amendment_code="import base64;exec(compile(base64.b64decode(\"$amendment_b64\"),\"<same_campaign_eight_hour_recovery>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_06/native_environment/venv/bin/python -c '$amendment_code'"
