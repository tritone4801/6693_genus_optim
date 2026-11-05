#!/usr/bin/env bash
set -euo pipefail
auto_vlsi_postlock=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
auto_vlsi_root=$1
auto_vlsi_phase=$2
[[ "$auto_vlsi_root" =~ ^AUTO_VLSI_POSTLOCK_[A-Za-z0-9_]+$ ]]
[[ "$auto_vlsi_phase" =~ ^(confirmation|physical|physical_recovery_[0-9]+)$ ]]
auto_vlsi_b64=$(base64 -w0 "$auto_vlsi_postlock/poll.py")
auto_vlsi_code="import base64;exec(compile(base64.b64decode(\"$auto_vlsi_b64\"),\"<read_only_postlock_observation>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$auto_vlsi_code' '$auto_vlsi_root' '$auto_vlsi_phase'"
