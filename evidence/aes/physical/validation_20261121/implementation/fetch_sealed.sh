#!/usr/bin/env bash
set -euo pipefail
umask 077
ctx=$1
[[ "$ctx" =~ ^[A-Za-z][A-Za-z0-9_]*$ ]] || exit 2
here="$(cd -- "$(dirname -- "$0")" && pwd -P)"
root=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_AES_WINNER_PHYSICAL_20261109_R1
out="$here/receipts/$ctx.tar.gz"
partial="$out.partial"
receipt="$here/receipts/$ctx.export.log"
test ! -e "$out"
test ! -e "$partial"
test ! -e "$receipt"
set -C
timeout 600s ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  "exec taskset -c 12,13 nice -n 10 timeout 530s /usr/bin/time -f 'AV_EXPORT_PROCESS user_s=%U kernel_s=%S elapsed_s=%e max_rss_kib=%M' bash -s '$root' '$ctx'" \
  >"$partial" 2>"$receipt" <<'REMOTE'
set -euo pipefail
cd -- "$1"
ctx=$2
entry="contexts/$ctx""_entry.json"
test "$(hostname -s)" = cadpc12
test "$(id -un)" = sh4801
test -s "contexts/$ctx/FINAL_PHYSICAL_RESULT.json"
test -s "$entry"
printf 'AV_EXPORT_CONTEXT %s\n' "$ctx" >&2
taskset -pc $$ >&2
ps -o ni= -p $$ >&2
tar -czf - --exclude='*/runtime_home' --exclude='*/tmp' -- "contexts/$ctx" "$entry" "dispatch_$ctx" |
  /usr/bin/python3 -c '
import hashlib, sys
value = hashlib.sha256()
for data in iter(lambda: sys.stdin.buffer.read(1024*1024), b""):
    sys.stdout.buffer.write(data)
    value.update(data)
sys.stdout.buffer.flush()
print("AV_EXPORT_SHA256",value.hexdigest(),file=sys.stderr)
'
REMOTE
native_sha="$(awk '$1=="AV_EXPORT_SHA256"{print $2}' "$receipt")"
local_sha="$(sha256sum -- "$partial" | cut -d ' ' -f1)"
[[ "$native_sha" =~ ^[0-9a-f]{64}$ && "$local_sha" = "$native_sha" ]]
mv -nT -- "$partial" "$out"
test ! -e "$partial"
printf '%s  %s\n' "$native_sha" "$out"
