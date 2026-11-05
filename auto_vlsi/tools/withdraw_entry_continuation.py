"""Withdraw an unstarted qualification continuation without process signals.

Reserve its still-unused destination with an explicit withdrawal record. The
immutable owner finishes its native matrix; Session's existing no-overwrite
guard then refuses the withdrawn continuation. No active input is modified.
"""
import json
import os
from pathlib import Path
import re
import sys
import time

root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected qualification root')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
sys.path.insert(0,str(root))
from auto_vlsi.common import ContractError,read_json,write_json
from auto_vlsi.runtime import same_process
dispatch=read_json(root/'dispatch.json')
context=Path(read_json(root/'observation_context.json')['campaign_root']).resolve()
registry=read_json(root.parent/'AUTO_VLSI_HOST_REGISTRY_20261104.json')
if (context!=root/'qualification_checks' or not same_process(dispatch['controller']) or
        registry['active_context']['campaign_root']!=str(context) or registry['active_context']['context_kind']!='QUALIFICATION'):
    raise ContractError('The owned pre-integration qualification is no longer current')
for case in ('wrong_leaf_bit','swapped_byte'):
    result=read_json(context/'jobs'/case/'independent_proof.json')
    log=(context/'stages'/case/'stdout.log').read_text()
    if (result['status']!='UNKNOWN' or result['reasons']!=['Native final counterexample verdict is absent'] or
            not re.search(r'(?m)^6\. Compare Results:\s+FAIL:NONEQ\s*$',log)):
        raise ContractError('The exact independently diagnosed parser-format condition is absent')
destination=root/'qualification'
destination.mkdir(exist_ok=False)
record={'schema_version':'auto_vlsi.qualification_continuation_withdrawal.v1','controller':dispatch['controller'],
        'native_context':str(context),'withdrawn_destination':str(destination),'observed_utc':time.time(),
        'reason':'Retain the complete native matrix and requalify its immutable reports with the corrected numbered-verdict parser before any additional integrated synthesis.',
        'main_campaign_started':False,'active_inputs_modified':False,'process_signals_sent':0}
write_json(destination/'continuation_withdrawn.json',record)
print(json.dumps(record,sort_keys=True))
