"""Read the two small task-owned model-loading inputs, not technology files."""
import hashlib
import json
import os
from pathlib import Path


PARENT=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
SOURCE=PARENT/'SHA256_ASAP7_MODEL_R7/model_candidate'
protocol=json.loads((PARENT/'AUTO_VLSI_NATIVE_20261104_15/AUTO_VLSI_MAIN_20261104_01/protocol.json').read_bytes())
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
files=[]
for key,name in (('model_loader','loader.tcl'),('layer_map','asap7_identity_none.ccl')):
    reference=protocol['platform'][key]
    path=Path(reference['path'])
    if path!=SOURCE/name or path.is_symlink() or path.stat().st_uid!=os.getuid() or reference['bytes']>16384:
        raise RuntimeError('Unexpected shared task-owned model-loading input')
    raw=path.read_bytes()
    if len(raw)!=reference['bytes'] or hashlib.sha256(raw).hexdigest()!=reference['sha256']:
        raise RuntimeError('Shared model-loading input differs from the frozen native contract')
    files.append({'role':key,'reference':reference,'text':raw.decode('utf-8')})
print(json.dumps({'schema_version':'auto_vlsi.auxiliary_model_loading_inputs.v1',
    'scope':'Two task-owned loader/identity-map inputs; no protected Liberty, LEF, extraction model or license contents',
    'files':files},sort_keys=True))
