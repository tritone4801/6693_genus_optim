"""Cooperatively revoke a qualification authority before any EDA launch.

The original authority bytes are retained. The next launch check fails closed
and lets the owner seal its failed context; no process signal or lock bypass
is used. This control is never a way to relax an active trial's frozen profile.
"""
import json
from pathlib import Path
import sys
import time

root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected qualification authority root')
sys.path.insert(0,str(root))
from auto_vlsi.common import ContractError,durable_bytes,file_ref,read_json,write_json
from auto_vlsi.runtime import group_members,same_process
dispatch=read_json(root/'dispatch.json')
context=Path(read_json(root/'observation_context.json')['campaign_root']).resolve()
if not context.is_relative_to(root):
    raise ContractError('Qualification context escaped its owner')
status=read_json(context/'status.json')
if (not same_process(dispatch['controller']) or status['status']!='RUNNING' or status['current_state']!='ADMISSION_WAIT' or
        status['native_eda_attempts']!=0 or status['pending_stage']!='native_settings'):
    raise ContractError('This control only revokes the observed unlaunched qualification wait')
stages=list((context/'stages').glob('*/specification.json'))
if len(stages)!=1 or stages[0].parent.name!='guard':
    raise ContractError('Another stage may already be launching; no authority changed')
for path in stages:
    receipt=read_json(path.parent/'receipt.json')
    if receipt['state']!='SUCCEEDED' or receipt['remaining_owned'] or same_process(receipt['supervisor']) or group_members(receipt['leader']['pgid']):
        raise ContractError('A prior qualification stage is unresolved; no authority changed')
authority_path=context/'execution_authority.json'
before=file_ref(authority_path)
authority=read_json(authority_path)
if authority['context_kind']!='QUALIFICATION' or authority['main_campaign_permission'] is not False:
    raise ContractError('Never revoke a formal experiment through this helper')
durable_bytes(context/'execution_authority.original.json',authority_path.read_bytes())
revocation={'schema_version':'auto_vlsi.qualification_authority_revocation.v1','observed_utc':time.time(),
    'original':before,'controller':dispatch['controller'],'context_id':authority['campaign_id'],
    'reason':'No EDA launched; live memory admission cannot support the initial 8GiB controlled stage envelope. Requalify a new 6GiB controlled envelope with unchanged 6GiB system reserve.',
    'process_signals_sent':0,'main_campaign_started':False}
write_json(context/'authority_revocation.json',revocation)
write_json(authority_path,dict(authority,revoked=revocation),replace=True)
print(json.dumps({'status':'AUTHORITY_REVOKED_WAITING_FOR_OWNER_TERMINAL','original':before,'process_signals_sent':0}))
