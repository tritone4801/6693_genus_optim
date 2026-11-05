#!/usr/bin/env bash
set -euo pipefail
auto_vlsi_postlock=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
auto_vlsi_pack=$1
auto_vlsi_checkout=$2
auto_vlsi_post_name=$3
[[ "$auto_vlsi_checkout" =~ ^AUTO_VLSI_NATIVE_[A-Za-z0-9_]+$ ]]
[[ "$auto_vlsi_post_name" =~ ^AUTO_VLSI_POSTLOCK_[A-Za-z0-9_]+$ ]]
auto_vlsi_sha=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$auto_vlsi_pack/bundle.json")
auto_vlsi_b64=$(base64 -w0 "$auto_vlsi_postlock/bootstrap.py")
auto_vlsi_code="import base64;exec(compile(base64.b64decode(\"$auto_vlsi_b64\"),\"<owned_postlock_deployment>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$auto_vlsi_code' '$auto_vlsi_checkout' '$auto_vlsi_post_name' '$auto_vlsi_sha'" < "$auto_vlsi_pack/postlock_source.tar.gz"
