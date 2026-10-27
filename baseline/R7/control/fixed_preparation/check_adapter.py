"""Focused software checks, using retained real raw reports; no native launch."""
from pathlib import Path
import ast
import json
import sys
import time
import types

root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tools'),str(root/'src')]
import r7_fixed as adapter
from genus_random import metrics, preservation_merge as proof, technology

started=time.time()
preparation=json.loads((adapter.PREP/'preparation.json').read_bytes())
selected=json.loads(adapter.read_reference(preparation['selected_manifest']))
checks=[]
for reference in preparation['code']:
    raw=adapter.read_reference(reference)
    if reference['path'].endswith('.py'): ast.parse(raw)
for slot in adapter.SLOTS:
    operation,files,environment,job=adapter.payload(preparation,selected,'r7_fixed_'+slot,'synthesis')
    assert job['expected_identity']['configuration']==adapter.configuration(slot)
    assert environment['SHA_PERIOD_S']=='1e-9' and environment['SHA_LOAD_F']==str(adapter.NOMINAL_LOAD)
    assert len(job['input_bindings'])==25
    for name,body in files.items():
        if name.endswith('.py'):ast.parse(body)
checks.append({'check':'five_payloads_exact_order_caps_RTL_nominal_load_and_syntax','status':'pass'})
parent,functional=adapter.verify_functional()
policy=preparation['frozen_policy']
assert len(policy['cells'])==202 and policy['dont_use_cells']==[]
assert all(not c['dont_use'] and not c['avoid'] and c['usable'] and c['is_usable'] for c in policy['cells'])
checks.append({'check':'retained_native_functional_positive_negative_and_exact_202_cell_policy','status':'pass','receipts':functional})

old=root.parent/'GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1'
syn=old/'runs/remote/seed_47_random_10_syn/native'
libraries=sorted((old/'vendor/tutorial_genus/lib').glob('*.lib'))
lef_paths=sorted((old/'vendor/tutorial_genus/lef/scaled').glob('*.lef'))
areas=technology.liberty_cell_areas(libraries);lefs=technology.lef_cell_areas(lef_paths)
scope=dict(metrics.__dict__,liberty_cell_areas=lambda _:areas,lef_cell_areas=lambda _:lefs)
replay=types.FunctionType(metrics.parse_native_run.__code__,scope,argdefs=metrics.parse_native_run.__defaults__)
replay.__kwdefaults__=metrics.parse_native_run.__kwdefaults__
original=metrics.parse_native_run(syn,library_paths=libraries,lef_paths=lef_paths)
reduced=replay(syn,library_paths=['remote_verified'],lef_paths=['remote_verified'])
assert original==reduced
checks.append({'check':'existing_real_native_report_replay_full_parity_with_compact_source_tables','status':'pass',
    'historical_evidence_only':True,'source':str(syn),'area':original['mapped_standard_cell_area'],
    'worst_setup_slack_s':original['worst_setup_slack_s']})
operation='seed_47_random_10_lec';folder=old/'runs/remote'/operation
binding=json.loads((folder/'proof/binding.json').read_bytes())
execution=json.loads((old/'runs/remote_control'/operation/'execution.json').read_bytes())
native='/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1'
mappings={native+'/operations':str(old/'runs/remote'),'/homes'+native+'/operations':str(old/'runs/remote'),
          native:str(old),'/homes'+native:str(old)}
if sys.platform=='win32':mappings['/mnt/d/']='D:/'
execution['argv']=json.loads((folder/'actual_command.json').read_bytes())['argv']
execution['committed_before_deadline']=execution['accepted_before_deadline']
original=proof.parse_receipt(folder/'stdout.log',binding,execution,path_mappings=mappings)
allowed={r['path']:r['sha256'] for r in binding['libraries']}
def check_reference(reference,unused=None):
    if reference['path'] in allowed:
        assert reference['sha256']==allowed[reference['path']]
        return Path(reference['path'])
    return proof._check(reference,mappings)
replay=types.FunctionType(proof.parse_receipt.__code__,dict(proof.__dict__,_check=check_reference),argdefs=proof.parse_receipt.__defaults__)
replay.__kwdefaults__=proof.parse_receipt.__kwdefaults__
reduced=replay(folder/'stdout.log',binding,execution,path_mappings=mappings)
assert original==reduced and original['status']=='pass' and original['qualified']
checks.append({'check':'existing_real_full_top_LEC_raw_parser_parity_with_remote_library_identity','status':'pass',
    'historical_evidence_only':True,'source':str(folder),'compare_points':original['compare_points'],
    'public_output_bits':original['public_output_bits'],'state_points':original['state_points']})
receipt={'schema':'r7_fixed_software_checks_v1','started_utc':started,'ended_utc':time.time(),
    'checks':checks,'native_EDA_launches':0,'remote_writes':0,'PDK_copies':0,
    'R7_model_qualified_by_these_checks':False,'R7_SHA_result_produced':False,
    'preparation':adapter.reference(adapter.PREP/'preparation.json')}
adapter.atomic_json(adapter.PREP/'software_checks.json',receipt)
print(json.dumps({'status':'pass','checks':len(checks),'native_EDA_launches':0,'receipt':str(adapter.PREP/'software_checks.json')}))
