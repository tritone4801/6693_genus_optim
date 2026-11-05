#!/usr/bin/env bash
set -euo pipefail
auto_vlsi_checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
auto_vlsi_probe_pack=$1
auto_vlsi_remote_name=$2
auto_vlsi_entrypoint=${3:-auto_vlsi.tools.qualify_native_smoke}
case "$auto_vlsi_entrypoint" in
  auto_vlsi.tools.qualify_native_smoke|auto_vlsi.tools.setup_native_environment|auto_vlsi.tools.qualify_integration|auto_vlsi.tools.qualify_mapped_proof|auto_vlsi.tools.qualify_reentry) ;;
  *) exit 2 ;;
esac
if [[ ! "$auto_vlsi_remote_name" =~ ^AUTO_VLSI_NATIVE_[A-Za-z0-9_]+$ ]]; then
  exit 2
fi
auto_vlsi_payload_sha=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["sha256"])' "$auto_vlsi_probe_pack/bundle.json")
auto_vlsi_bootstrap_b64=$(base64 -w0 "$auto_vlsi_checkout/auto_vlsi/tools/bootstrap_native_probe.py")
auto_vlsi_native_code="import base64;exec(compile(base64.b64decode(\"$auto_vlsi_bootstrap_b64\"),\"<auto_vlsi_owned_bootstrap>\",\"exec\"))"
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 \
  cadence-eda "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '$auto_vlsi_native_code' '$auto_vlsi_remote_name' '$auto_vlsi_payload_sha' '$auto_vlsi_entrypoint'" \
  < "$auto_vlsi_probe_pack/native_probe.tar.gz"
