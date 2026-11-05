"""Run one source-bound, read-only policy-history reproduction."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import resource
import sys
import time
checkout=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
sys.path.insert(0,str(checkout))
from auto_vlsi.common import file_ref,write_json
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
if not re.fullmatch('[A-Za-z0-9_]+',sys.argv[2]):
    raise RuntimeError('Unexpected unique replay tag')
raw=sys.stdin.buffer.read(256*1024+1)
if len(raw)>256*1024 or hashlib.sha256(raw).hexdigest()!=sys.argv[1]:
    raise RuntimeError('Policy replay source changed')
root=checkout/('policy_replay_'+sys.argv[2]);root.mkdir(exist_ok=False)
source=root/'implementation.py';source.write_bytes(raw);source.chmod(0o444)
started=time.time();cpu=resource.getrusage(resource.RUSAGE_SELF)
spec=importlib.util.spec_from_file_location('source_bound_policy_replay',source)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
result=module.replay(checkout/'AUTO_VLSI_MAIN_20261104_01',root/'result.json')
ended=resource.getrusage(resource.RUSAGE_SELF)
execution={'schema_version':'auto_vlsi.policy_replay_execution.v1','source':file_ref(source),'result':file_ref(root/'result.json'),
    'wall_s':time.time()-started,'cpu_seconds':ended.ru_utime+ended.ru_stime-cpu.ru_utime-cpu.ru_stime,
    'peak_rusage_rss_bytes':ended.ru_maxrss*1024,'new_eda_started':False,'main_history_modified':False}
write_json(root/'execution.json',execution)
print(json.dumps({'execution':execution,'status':result['status'],'matched_proposal_count':result['matched_proposal_count'],
    'through_event_sequence':result['through_event_sequence'],'replayed_observations':result['replayed_observations']},sort_keys=True))
