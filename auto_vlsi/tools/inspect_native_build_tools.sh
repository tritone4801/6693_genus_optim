#!/usr/bin/env bash
set -euo pipefail
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 \
  cadence-eda '/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python -c '\''import json,shutil,platform; print(json.dumps({"host":platform.node(),"tools":{n:shutil.which(n) for n in ("gcc","g++","make","bison","flex","gperf","autoconf")}}))'\'''
