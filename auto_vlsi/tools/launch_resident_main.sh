#!/usr/bin/env bash
set -euo pipefail
auto_vlsi_checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
auto_vlsi_remote=$1
auto_vlsi_main_name=$2
auto_vlsi_main_id=$3
[[ "$auto_vlsi_remote" =~ ^AUTO_VLSI_NATIVE_[A-Za-z0-9_]+$ ]]
[[ "$auto_vlsi_main_name" =~ ^AUTO_VLSI_MAIN_[A-Za-z0-9_]+$ ]]
[[ "$auto_vlsi_main_id" =~ ^[A-Za-z0-9_]+$ ]]
auto_vlsi_b64=$(base64 -w0 "$auto_vlsi_checkout/auto_vlsi/tools/launch_resident_main.py")
auto_vlsi_code="import base64;exec(compile(base64.b64decode(\"$auto_vlsi_b64\"),\"<owned_resident_main_launcher>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$auto_vlsi_code' '$auto_vlsi_remote' '$auto_vlsi_main_name' '$auto_vlsi_main_id'"
