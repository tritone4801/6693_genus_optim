#!/usr/bin/env bash
# Read-only transfer of bounded amendment files, with no technology contents.
set -euo pipefail
set -o noclobber
amendment_output=$1
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda \
  'tar -czf - -C /workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15 budget_amendment_8h_R1/runtime_patch.py budget_amendment_8h_R1/sitecustomize.py budget_amendment_8h_R1/test_budget.py budget_amendment_8h_R1/resident_worker.py budget_amendment_8h_R1/source_manifest.json budget_amendment_8h_R1/amendment.json budget_amendment_8h_R1/runtime_manifest.json budget_amendment_8h_R1/qualification_receipt.json budget_amendment_8h_R1/software_tests.xml budget_amendment_8h_R1/software_tests.log budget_amendment_8h_R1/native_entry_recheck/entry_receipt.json budget_amendment_8h_R1/dispatch.json budget_amendment_8h_R1/invocation.json AUTO_VLSI_MAIN_20261104_01/budget_amendment_8h_request.json AUTO_VLSI_MAIN_20261104_01/controller_usage_0001.json main_resident_dispatch_8h.json' \
  > "$amendment_output"
