"""Read-only native replay with an explicitly identified next reader source.

Used before a new qualification deployment; no EDA, cache publication or remote
code mutation occurs. The existing frozen proof reader reparses the raw logs.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected read-only qualification reader root')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
sys.path.insert(0,str(root))
from auto_vlsi.common import file_ref,read_json
from auto_vlsi.proof import consume_native_proof
retained=read_json(root/'retained_native_cases.json')
report=read_json(retained['report']['path'])
protocol=read_json(retained['resolved_protocol']['path'])
original=read_json(retained['original_inventory']['path'])
source=base64.b64decode(sys.argv[2])
namespace={'__package__':'auto_vlsi','__name__':'auto_vlsi._next_qualification_reader'}
exec(compile(source,'<explicit_next_read_only_qualification_reader>','exec'),namespace)
results=[]
for case in report['native_proofs']:
    replay=namespace['verify_case_binding'](case['binding']['path'],case=case['case_id'],original_inventory=original,protocol=protocol)
    binding=read_json(case['binding']['path'])
    receipt=read_json(case['receipt']['path'])
    result=consume_native_proof(case['binding']['path'],receipt,receipt['stdout']['path'],campaign_id=binding['campaign_id'])
    results.append({'case':case['case_id'],'status':result['status'],'reasons':result['reasons'],'command_rederived':replay['native_script_rederived']})
print(json.dumps({'reader_source_sha256':hashlib.sha256(source).hexdigest(),'frozen_proof_reader':file_ref(root/'auto_vlsi/proof.py'),
    'results':results,'eda_starts':0,'remote_inputs_or_code_modified':False},sort_keys=True))
