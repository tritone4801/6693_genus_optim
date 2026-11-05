#!/usr/bin/env bash
set -euo pipefail
amendment_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
replay_source="$amendment_root/../auto_vlsi_postlock/replay_policy.py"
replay_tag=$1
[[ "$replay_tag" =~ ^[A-Za-z0-9_]+$ ]]
replay_sha=$(sha256sum "$replay_source" | cut -d' ' -f1)
replay_b64=$(base64 -w0 "$amendment_root/run_policy_replay.py")
replay_code="import base64;exec(compile(base64.b64decode(\"$replay_b64\"),\"<read_only_recorded_policy_reproduction>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_06/native_environment/venv/bin/python -c '$replay_code' '$replay_sha' '$replay_tag'" < "$replay_source"
