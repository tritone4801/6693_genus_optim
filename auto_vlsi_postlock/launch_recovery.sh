#!/usr/bin/env bash
set -euo pipefail
recovery_package=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
recovery_root=$1
recovery_tag=$2
recovery_bundle=$3
recovery_sha=$4
[[ "$recovery_root" =~ ^AUTO_VLSI_POSTLOCK_[A-Za-z0-9_]+$ ]]
[[ "$recovery_tag" =~ ^physical_recovery_[0-9]+$ ]]
[[ "$recovery_sha" =~ ^[a-f0-9]{64}$ ]]
recovery_b64=$(base64 -w0 "$recovery_package/launch_recovery.py")
recovery_code="import base64;exec(compile(base64.b64decode(\"$recovery_b64\"),\"<original_deadline_physical_recovery>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$recovery_code' '$recovery_root' '$recovery_tag' '$recovery_sha'" < "$recovery_bundle"
