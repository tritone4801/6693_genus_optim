#!/usr/bin/env bash
set -euo pipefail
umask 077
root=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1
here="$(cd -- "$(dirname -- "$0")" && pwd -P)"
action="$1"
name="$2"
if [[ "$action" == regressions ]]; then
    [[ "$name" =~ ^[0-9a-f]{40}$ ]] || exit 2
else
    [[ "$name" =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
fi
ssh_args=(-F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda)
mkdir -p "$here/receipts"
set -C
case "$action" in
  regressions)
    output="$here/receipts/REGRESSIONS_$name.tar.gz"
    timeout 75s ssh "${ssh_args[@]}" "exec taskset -c 12,13 nice -n 10 timeout 35s tar -C '$root/releases/$name' -czf - -- NATIVE_GUARD_TESTS.xml LIVE_REPORT_TESTS.xml" > "$output"
    sha256sum "$output"
    ;;
  readback)
    timeout 75s ssh "${ssh_args[@]}" "exec taskset -c 12,13 nice -n 10 timeout 35s cat '$root/dispatch_$name/prior_routed_readback.json'" > "$here/receipts/prior_routed_readback.json"
    sha256sum "$here/receipts/prior_routed_readback.json"
    ;;
  diagnostics)
    output="$here/receipts/$name.tar.gz"
    timeout 240s ssh "${ssh_args[@]}" "exec taskset -c 12,13 nice -n 10 timeout 180s bash -s '$root' '$name'" > "$output" <<'REMOTE'
set -euo pipefail
root=$1
n=$2
cd "$root"
parts=("dispatch_$n" "contexts/${n}_entry.json")
if [[ -d "contexts/$n" ]]; then
  test -s "contexts/$n/FINAL_PHYSICAL_RESULT.json"
  parts+=("contexts/$n")
fi
if [[ -f "contexts/${n}_prelaunch_rejected.json" ]]; then parts+=("contexts/${n}_prelaunch_rejected.json"); fi
exec tar -czf - --exclude='*/runtime_home' --exclude='*/tmp' -- "${parts[@]}"
REMOTE
    sha256sum "$output"
    ;;
  *) exit 2 ;;
esac
