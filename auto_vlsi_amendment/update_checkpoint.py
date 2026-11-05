"""Refresh local handoff pointers from one saved live observation."""
import json
from decimal import Decimal
from pathlib import Path
import sys
import subprocess

workspace = Path(__file__).parents[1]
observation = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
meta = observation['metadata']
amended = meta['clock']['budget_s'] == 28800
live = observation['controller_live']
updates = {'campaign_status': 'RUNNING_8H' if amended and live else 'BUDGET_AMENDMENT_HANDOFF',
    'formal_campaign_clock_started': True, 'native_qualification': 'FROZEN_QUALIFIED_NATIVE_15',
    'main_campaign_id': meta['campaign_id'], 'main_campaign_root': observation['dispatch']['campaign_root'],
    'original_started_utc': meta['clock']['started_utc'], 'requested_main_budget_s': 28800,
    'effective_budget_s': meta['clock']['budget_s'], 'requested_deadline_utc': meta['clock']['started_utc']+28800,
    'budget_amendment_status': 'APPLIED' if amended else 'WRITER_FENCED_NATIVE_ENTRY_RECHECK_PENDING',
    'latest_main_observation': str(Path(sys.argv[1]).resolve()),
    'native_constraints': 'One serial native lane 10,11; helper pool 10,11,12,13; nice at least 10; 12 GiB aggregate soft / 3 GiB MemAvailable reserve; stage bounds from the frozen native profile; shared host.',
    'next_work': 'Complete the same eight-hour campaign from its original start, then fresh locked 2x2 confirmation, native physical capability/confirmation and English delivery.'}
if meta.get('sealed'):
    updates.update(campaign_status=observation.get('sealed_result',{}).get('campaign_status','SEALED'),
        main_target=observation.get('sealed_result',{}).get('main_target','NOT_EVALUABLE'))
else:
    updates['main_target']='PENDING_SEAL'
eligible=[row for row in observation.get('trials',[]) if row.get('disposition')=='ELIGIBLE' and row.get('area_decimal')]
baseline=next((row for row in eligible if row['trial_id']=='trial_0001'),None)
if eligible and baseline:
    best=min(eligible,key=lambda row:(Decimal(row['area_decimal']),row['accepted_elapsed_s']))
    a0,astar=Decimal(baseline['area_decimal']),Decimal(best['area_decimal'])
    updates.update(current_best_trial_id=best['trial_id'],current_best_area_decimal=str(astar),
        current_gain_percent=str(100*(a0-astar)/a0),current_strict_3_percent_pass=100*astar<97*a0,
        accepted_trial_count=sum(row['state']=='ACCEPTED' for row in observation['trials']),
        eligible_trial_count=len(eligible),attempted_trial_count=len(observation['trials']),
        observed_campaign_elapsed_s=observation['elapsed_s'])
if observation.get('scoped_workflow'):
    updates['scoped_workflow']=observation['scoped_workflow']
contract_path=Path(sys.argv[1]).parent/'contract_description01.json'
if contract_path.exists():
    contract=json.loads(contract_path.read_text(encoding='utf-8-sig'))['protocol']
    updates['native_catalog_sha256']=contract['catalog']['sha256']
    updates['native_stage_stop_profiles']={name:{key:value[key] for key in ('cap_s','memory_bound_bytes')}
        for name,value in contract['resource_profile']['stage_profiles'].items()}
updates.update(qualified_native_base_revision='57d238d',runtime_supplement_revision='828d228',
    postlock_source_bundle_sha256='289646495769e851fe7fe272de2ab6b15d7ba054ed186e65743465a72a1e524e',
    code_revision=subprocess.check_output(['git','rev-parse','--short','HEAD'],cwd=workspace,text=True).strip())
pointer_path = Path('D:/Cadence_projects/6693_PROJECT/AUTO_VLSI_CURRENT.json')
pointer = json.loads(pointer_path.read_bytes()); pointer.update(updates)
pointer_path.write_text(json.dumps(pointer, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8',newline='\n')
state_path = workspace/'auto_vlsi/IMPLEMENTATION_STATE.json'
state = json.loads(state_path.read_bytes()); state.update(updates)
old_fields=('native_controlled_stage_stop_gib','native_launch_guard','native_mapped_qualification')
if any(name in state for name in old_fields):
    state.setdefault('historical_prequalification_fields',{}).update({name:state.pop(name) for name in old_fields if name in state})
sealed=meta.get('sealed') is True
remaining=['fresh_locked_confirmation','native_physical_capability_and_best_effort_matched_confirmation',
    'english_report_reproduction_and_package']
if not sealed:
    remaining.insert(0,'complete_single_original_start_28800_second_campaign')
state.update(entry_checker_status='QUALIFIED_NATIVE_15',
    serial_controller_status='NATIVE_MAIN_SEALED' if sealed else 'NATIVE_MAIN_RUNNING' if live and amended else 'BUDGET_HANDOFF',
    current_native_launch_guard='Qualified original campaign only; resume preserves its clock and refuses a live or sealed owner',
    native_attempt_scope='Qualification 15 is complete. The same original cold main '+('is sealed.' if sealed else 'is active.')+
        ' Accepted target evidence remains in that same main database.',
    required_work_remains=remaining)
state_path.write_text(json.dumps(state, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8',newline='\n')
print(json.dumps(updates, sort_keys=True))
