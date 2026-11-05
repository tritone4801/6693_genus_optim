"""Stop only a known unqualified integration after a native parser defect.

The existing supervised cancellation controls drain the owned current stage.
Revoking its authority prevents any subsequent launch. Completed native-case
inputs and evidence in qualification_checks remain unchanged.
"""
import json
import os
from pathlib import Path
import sys
import time

root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected qualification root')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
sys.path.insert(0,str(root))
from auto_vlsi.common import ContractError,durable_bytes,file_ref,read_json,write_json
from auto_vlsi.runtime import NativeStageRunner,same_process
dispatch=read_json(root/'dispatch.json')
context=Path(read_json(root/'observation_context.json')['campaign_root']).resolve()
registry=read_json(root.parent/'AUTO_VLSI_HOST_REGISTRY_20261104.json')
if (context!=root/'qualification' or not same_process(dispatch['controller']) or
        registry['main_campaign_id'] is not None or registry['active_context']['campaign_root']!=str(context) or
        registry['active_context']['context_kind']!='QUALIFICATION'):
    raise ContractError('Only the current unqualified pre-main integration can be revoked')
for case in ('wrong_leaf_bit','swapped_byte'):
    result=read_json(root/'qualification_checks/jobs'/case/'independent_proof.json')
    if result['status']!='UNKNOWN' or result['reasons']!=['Native final counterexample verdict is absent']:
        raise ContractError('The exact parser-format defect is no longer present')
status=read_json(context/'status.json')
if status['state']!='STAGE_RUNNING':
    raise ContractError('A supervised current-stage handle is required')
stage=context/'stages'/status['stage_id']
spec=read_json(stage/'specification.json')
authority_path=Path(spec['execution_authority']['path'])
authority=read_json(authority_path)
if (file_ref(authority_path)!=spec['execution_authority'] or authority['context_kind']!='QUALIFICATION' or
        authority['scope']!='CONTROLLED_QUALIFICATION_ONLY' or authority['main_campaign_permission'] is not False):
    raise ContractError('Never revoke a formal or changed execution authority')
durable_bytes(context/'execution_authority.original_before_parser_fix.json',authority_path.read_bytes())
record={'schema_version':'auto_vlsi.entry_integration_revocation.v1','observed_utc':time.time(),
        'original_authority':spec['execution_authority'],'controller':dispatch['controller'],'stage_id':spec['stage_id'],
        'reason':'Numbered native FAIL:NONEQ report needs the corrected independent parser; no further target synthesis is useful under the old entry checker.',
        'native_case_inputs_modified':False,'direct_process_signals_sent':0,'main_campaign_started':False}
if not (stage/'receipt.json').is_file():
    NativeStageRunner(context,None).cancel(spec['stage_id'],'UNQUALIFIED_ENTRY_NUMBERED_VERDICT_PARSER_REPAIR')
write_json(context/'entry_integration_revocation.json',record)
write_json(authority_path,dict(authority,revoked=record),replace=True)
print(json.dumps(record,sort_keys=True))
