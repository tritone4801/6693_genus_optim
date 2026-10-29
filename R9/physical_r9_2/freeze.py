"""Freeze prepared physical inputs and producer, without starting an owner."""
from pathlib import Path
import argparse
import json
from identity import canonical,file_ref,source_manifest
from payload import bundle_inventory,verify_bundle

ROOT=Path(__file__).resolve().parent

def source_rows():
    paths=list(ROOT.glob('*.py'))
    for directory in ('adapter','proof','control_runtime','runtime/src/genus_random','runtime/tools'):
        paths.extend(p for p in (ROOT/directory).glob('*') if p.suffix in ('.py','.tcl','.do') and not p.name.startswith('test_'))
    paths.extend((ROOT/'config').glob('*.json'))
    return [dict(file_ref(p),name=p.relative_to(ROOT).as_posix(),path=p.relative_to(ROOT.parent).as_posix()) for p in sorted(set(paths))]

def freeze(baseline,winner,repeat,output):
    output=Path(output).resolve()
    if output != (ROOT/'control/frozen_contract.json').resolve():
        raise ValueError('Physical frozen contract must use physical_r9_2/control/frozen_contract.json')
    rows=[]
    for role,directory in [('baseline_pilot',baseline),('confirmed_winner',winner),('baseline_repeat',repeat)]:
        if directory is None:continue
        directory=Path(directory).resolve();plan=json.loads((directory/'bundle/plan.json').read_bytes())
        if not directory.is_relative_to(ROOT):raise ValueError('Physical input bundle must stay under physical_r9_2/')
        if plan['role']!=role:raise ValueError('Prepared input role differs')
        replay=json.loads((directory/'main_replay_inputs.json').read_bytes())
        if replay.get('schema')!='r9_physical_main_replay_inputs_v1':raise ValueError('Real main replay inputs required')
        from control_runtime.owner import verify_handoff
        href=replay['handoff'];actual=file_ref(href['path'])
        if any(actual[k]!=href[k] for k in ('sha256','bytes')):raise ValueError('Main quiescence handoff changed')
        verify_handoff(href['path'],{'main_contract':replay['main_contract'],'attempts':[{'role':role}]})
        for key in ('main_contract','baseline_lock','ledger'):
            ref=replay[key];actual=file_ref(ref['path'])
            if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Main replay input changed: '+key)
        from main_binding import selected_baseline,confirmed_winner
        selected=selected_baseline(replay['main_contract']['path'],replay['baseline_lock']['path'],
            replay['receipts_directory'],replay['ledger']['path'],replay['trial_control'])
        if role=='confirmed_winner':
            ref=replay['main_owner'];actual=file_ref(ref['path'])
            if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Main closed owner changed')
            selected=confirmed_winner(replay['main_contract']['path'],Path(replay['baseline_lock']['path']).parent,
                replay['receipts_directory'],replay['ledger']['path'],ref['path'],replay['trial_control'])
        if selected['receipt']['run_id']!=plan['main']['run_id'] or selected['receipt']['candidate']!=plan['main']['candidate']:
            raise ValueError('Prepared physical input differs from independently selected main evidence')
        authorities={'contract':replay['main_contract'],'receipt':file_ref(selected['source_receipt_path']),
                     'selection_lock':replay['baseline_lock']}
        for name,reference in authorities.items():
            if any(plan['main'][name][k]!=reference[k] for k in ('sha256','bytes')):
                raise ValueError('Prepared main authority differs: '+name)
            actual=file_ref(directory/'bundle/inputs'/('main_'+name))
            if any(actual[k]!=reference[k] for k in ('sha256','bytes')):
                raise ValueError('Bundled main authority differs: '+name)
        for role_name,artifact in [('mapped_netlist','final_netlist'),('emitted_sdc','sdc')]:
            actual=file_ref(selected['files'][artifact][0])
            if any(actual[k]!=plan['bundle_inputs'][role_name][k] for k in ('sha256','bytes')):
                raise ValueError('Physical '+role_name+' differs from qualified main artifact')
        rows.append({'role':role,'bundle_directory':str(directory/'bundle'),'plan':file_ref(directory/'bundle/plan.json'),
                     'layout_basis':file_ref(directory/'layout_basis.json'),
                     'environment':file_ref(directory/'environment.json'),'request':file_ref(directory/'request.json'),
                     'main_replay_inputs':file_ref(directory/'main_replay_inputs.json'),
                     'bundle_files':bundle_inventory(directory/'bundle')})
        verify_bundle(directory/'bundle',rows[-1])
    if not rows or rows[0]['role']!='baseline_pilot' or bool(winner)!=bool(repeat):
        raise ValueError('Baseline required; comparison requires both winner and repeat')
    first=json.loads(Path(rows[0]['plan']['path']).read_bytes())
    golden=source_manifest(ROOT.parent/'golden')
    main_contract=json.loads(Path(first['main']['contract']['path']).read_bytes())
    if any(golden[k]!=main_contract['golden_manifest'][k] for k in ('schema','files','sha256')):
        raise ValueError('Physical golden differs from independently pinned main original')
    if golden['sha256']!=main_contract['evidence_contract']['identity']['golden_sources_sha256']:
        raise ValueError('Main original golden aggregate differs')
    for row in rows[1:]:
        plan=json.loads(Path(row['plan']['path']).read_bytes())
        if plan['baseline_physical_plan_sha256']!=rows[0]['plan']['sha256']:raise ValueError('Comparison baseline binding differs')
    contract={'schema':'r9_physical_contract_v1','protocol_id':'SHA256_ASAP7_R9_2_PHYSICAL_20261029',
        'owner_id':'R9_2_PHYSICAL','campaign_id':'R9_2_PHYSICAL_20261029','native_started':False,'synthetic':False,
        'baseline_bundle':rows[0]['plan'],'baseline_main_receipt':first['main']['receipt'],
        'main_contract':first['main']['contract'],'main_baseline_lock':first['main']['selection_lock'],
        'golden_manifest':golden,'producer_sources':source_rows(),'attempts':rows,
        'preparation':dict(file_ref(ROOT.parent/'config/native_inputs/preparation.json'),path='config/native_inputs/preparation.json'),
        'limits':{'owner_seconds':21600,'attempts':3,'trial_seconds':7200,'owner_reserve_seconds':600,'automatic_retries':0},
        'qualification_scope':'original technology LVT/TT4x; RC qualified_revised and uncalibrated; no antenna/fill/signoff claim'}
    for required in ('worker.py','admission.py','execute.py','campaign.py','proof/prove_template.do','control_runtime/owner.py'):
        if required not in {r['name'] for r in contract['producer_sources']}:raise ValueError('Incomplete physical implementation: '+required)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as f:f.write(canonical(contract))
    return contract

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--winner',type=Path);p.add_argument('--repeat',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();freeze(a.baseline,a.winner,a.repeat,a.output);print('Frozen locally; no owner or native operation started.')
