"""Refresh local handoff pointers from one saved live observation."""
import json
from pathlib import Path
import sys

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
pointer_path = Path('D:/Cadence_projects/6693_PROJECT/AUTO_VLSI_CURRENT.json')
pointer = json.loads(pointer_path.read_bytes()); pointer.update(updates)
pointer_path.write_text(json.dumps(pointer, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8')
state_path = workspace/'auto_vlsi/IMPLEMENTATION_STATE.json'
state = json.loads(state_path.read_bytes()); state.update(updates)
state.update(entry_checker_status='QUALIFIED_NATIVE_15', serial_controller_status='NATIVE_MAIN_RUNNING' if live and amended else 'BUDGET_HANDOFF',
    native_attempt_scope='Qualification 15 is complete. One cold main is active; accepted target evidence remains in that same main database.',
    required_work_remains=['complete_single_original_start_28800_second_campaign', 'fresh_locked_confirmation',
        'native_physical_capability_and_best_effort_matched_confirmation', 'english_report_reproduction_and_package'])
state_path.write_text(json.dumps(state, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8')
print(json.dumps(updates, sort_keys=True))
