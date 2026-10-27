"""Read-only native identity and executable discovery; no EDA job is started."""
from pathlib import Path
import getpass
import hashlib
import json
import os
import shutil
import socket
import ssl
import sys
import time

root=Path('/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1')
paths={
    'genus':'/tools/cadence/GENUS/21.16/bin/genus',
    'conformal':'/tools/cadence/CONFRML/21.20/bin/lec',
    'course_python':'/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python',
}
executables={name:{'path':path,'exists':Path(path).is_file(),'executable':os.access(path,os.X_OK)} for name,path in paths.items()}
for name in ('iverilog','vvp','verilator','git','tar','python3'):
    executables[name]={'path':shutil.which(name)}
startup={}
for name in ('.bashrc','.bash_profile','.profile','.cshrc','.synthesis_setup','.synopsys_dc.setup','.genusrc'):
    path=Path.home()/name
    if path.is_file():startup[str(path)]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
environment={name:os.environ[name] for name in ('PATH','LD_LIBRARY_PATH','CDS_INST_DIR','CDS_LIC_FILE','LM_LICENSE_FILE','GENUS_HOME','CDS_LOG_DIR') if name in os.environ}
print(json.dumps({'host':socket.getfqdn(),'user':getpass.getuser(),'observed_utc':time.time(),
 'python':sys.executable,'python_version':sys.version,'crypto_provider':ssl.OPENSSL_VERSION,
 'available_cpu_ids':sorted(os.sched_getaffinity(0)),'executables':executables,
 'startup_fingerprints':startup,'relevant_environment':environment,
 'prospective_root':str(root),'prospective_root_exists':root.exists(),
 'mode':'RTL_Genus_Conformal_CLI','virtuoso_required':False,'spectre_required':False},sort_keys=True))
