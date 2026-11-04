#!/usr/bin/env bash
set -euo pipefail
# Read-only diagnosis through the existing strict OpenSSH profile. MobaXterm
# remains the human-facing login; cadpc12 is the task's explicit compute host.
ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf \
  -o HostName=cadpc12.ee.columbia.edu -o User=sh4801 \
  -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts \
  -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 \
  cadence-eda 'python3 -' <<'PY'
import getpass, glob, json, os, pathlib, shutil, socket, subprocess, time
def run(argv):
    r = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, timeout=15)
    return {'exit_code': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
owned = []
for p in pathlib.Path('/proc').iterdir():
    if p.name.isdigit():
        try:
            if p.stat().st_uid == os.getuid():
                name = (p/'comm').read_text().strip()
                if any(x in name.lower() for x in ('genus','lec','innovus','python')):
                    owned.append({'pid': int(p.name), 'name': name})
        except (OSError, ValueError):
            pass
print(json.dumps({'schema_version':'auto_vlsi.native_discovery.v1',
  'observed_utc':time.time(), 'host':socket.getfqdn(), 'user':getpass.getuser(),
  'affinity':sorted(os.sched_getaffinity(0)), 'topology':run(['lscpu','-p=CPU,CORE,SOCKET,ONLINE']),
  'memory':pathlib.Path('/proc/meminfo').read_text(),
  'storage':run(['df','-P','-B1','/workdir']), 'inodes':run(['df','-Pi','/workdir']),
  'mount':run(['findmnt','-no','FSTYPE,OPTIONS','/workdir']),
  'tools':{p:os.access(p,os.X_OK) for p in ['/tools/cadence/GENUS/21.16/bin/genus','/tools/cadence/CONFRML/21.20/bin/lec','/tools/cadence/INNOVUS/21.16/bin/innovus']},
  'native_python':run(['/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python','--version']),
  'kernel':run(['uname','-a']),
  'local_compilers':{n:shutil.which(n) for n in ['gcc','g++','make','bison','flex','iverilog','vvp','verilator','lmutil']},
  'pidfd_capability':run(['/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python','-c',
      'import os,signal,ctypes; print("pidfd_open",hasattr(os,"pidfd_open"),"pidfd_signal",hasattr(signal,"pidfd_send_signal")); c=ctypes.CDLL(None,use_errno=True); c.syscall.restype=ctypes.c_long; fd=c.syscall(434,os.getpid(),0); print("raw_pidfd_open",fd,"errno",ctypes.get_errno()); print("raw_pidfd_signal_zero",c.syscall(424,fd,0,ctypes.c_void_p(),0) if fd>=0 else "NOT_RUN"); os.close(fd) if fd>=0 else None']),
  'quota_observation':run(['quota','-v']),
  'libraries':glob.glob('/courses/ee6693/tech/asap7/asap7sc7p5t_28/LIB/NLDM/*LVT_TT*'),
  'owned_relevant_processes':owned, 'remote_workload_writes':0, 'native_started':False}, sort_keys=True))
PY
