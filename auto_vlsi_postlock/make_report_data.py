"""Export sealed evidence and exact statistics without rerunning any EDA."""
import argparse
from collections import Counter
import csv
import hashlib
import inspect
import os
import stat
from pathlib import Path
from auto_vlsi import report as core
from auto_vlsi.common import file_ref, read_json, write_json
from .analysis_ledger import analyze


def export(parent, destination):
    parent, destination = Path(parent).resolve(), Path(destination).resolve()
    metadata, events, result = core.read_sealed(parent)
    protocol = read_json(parent/'protocol.json')
    os.sched_setaffinity(0, protocol['resource_profile']['cpu_pool'])
    os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
    if destination == parent or destination.is_relative_to(parent):
        raise ValueError('Reporting must leave the sealed parent unchanged')
    destination.mkdir(parents=True, exist_ok=False)
    references = [file_ref(parent/name) for name in ('campaign.sqlite3', 'protocol.json', 'sealed_result.json')]
    source = inspect.getsource(core.report)
    original = 'Recovery uses `python -m auto_vlsi resume --campaign {root}` and retains the original deadline.'
    replacement = ('This eight-hour campaign is recovered only through '
        '`auto_vlsi_amendment/resume_existing.sh`, which preserves the original explicitly amended '
        'deadline and refuses to reopen a sealed parent.')
    if source.count(original) != 1:
        raise ValueError('Core report recovery-prose anchor changed')
    amended = source.replace(original, replacement) if metadata['context_kind'] == 'MAIN' else source
    namespace = dict(core.report.__globals__)
    exec(compile(amended, str(Path(__file__))+'::report_prose_only', 'exec'), namespace)
    namespace['report'](parent, destination/'core', plots=False)
    write_json(destination/'report_derivation.json', {'schema_version': 'auto_vlsi.report_prose_derivation.v1',
        'base_file': file_ref(core.__file__), 'base_function_source_sha256': hashlib.sha256(source.encode()).hexdigest(),
        'derived_function_source_sha256': hashlib.sha256(amended.encode()).hexdigest(),
        'sole_change': 'Correct the recovery command for the explicitly amended eight-hour main' if amended != source else None,
        'metrics_acceptance_or_parent_history_changed': False})
    write_json(destination/'metadata.json', metadata)
    write_json(destination/'sealed_result.json', result)
    write_json(destination/'events.json', events)
    statistics = analyze(result, events)
    receipts = [read_json(path) for path in sorted((parent/'stages').glob('*/receipt.json'))]
    statistics['actual_started_native_processes'] = dict(Counter(receipt['kind'] for receipt in receipts
        if receipt.get('native_started_utc') is not None))
    statistics['registered_stage_terminal_states'] = dict(Counter(receipt['state'] for receipt in receipts))
    statistics['in_budget_verified_measurements'] = sum(1 for trial in result['trials']
        if trial['acceptance']['disposition'] in ('ELIGIBLE', 'VERIFIED_INFEASIBLE'))
    write_json(destination/'anytime_statistics.json', statistics)
    with (destination/'core/trials.csv').open(newline='', encoding='utf-8') as stream:
        trial_rows = list(csv.DictReader(stream))
    reserved = {event['payload']['trial_id']: event['elapsed_s'] for event in events if event['kind'] == 'ACTION_RESERVED'}
    result_trials = {trial['trial_id']: trial for trial in result['trials']}
    for row in trial_rows:
        owned = [receipt for receipt in receipts if receipt['trial_id'] == row['trial_id']]
        trial = result_trials[row['trial_id']]
        for name in ('service_wall_s', 'native_process_wall_s', 'cpu_seconds', 'supervisor_cpu_seconds', 'reserved_core_seconds'):
            row['owned_stage_'+name] = sum(receipt.get(name, 0) for receipt in owned)
        row['owned_stage_peak_sampled_rss_sum_bytes'] = max((receipt['memory_peak_sampled_rss_sum_bytes'] for receipt in owned), default=0)
        row['actual_native_process_starts'] = sum(receipt.get('native_started_utc') is not None for receipt in owned)
        row['c1_native_process_starts'] = sum(receipt['kind'] == 'C1' and receipt.get('native_started_utc') is not None for receipt in owned)
        row['c1_reused'] = trial['record']['proofs']['c1'].get('reused') if trial['record'] else None
        finish = trial['acceptance'].get('accepted_elapsed_s', result['clock']['last_elapsed_s'])
        if finish is None:
            finish = result['clock']['last_elapsed_s']
        row['elapsed_from_reservation_to_acceptance_or_seal_s'] = finish-reserved[row['trial_id']]
    if trial_rows:
        with (destination/'trials.csv').open('x', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(trial_rows[0])); writer.writeheader(); writer.writerows(trial_rows)
    footprint={'scope':'retained regular-file footprint of the unique sealed campaign tree; unique inodes; not a shared-filesystem free-space delta',
        'regular_files':0,'unique_regular_inodes':0,'logical_bytes':0,'allocated_bytes':0,'symlinks_not_followed':0}
    seen=set()
    for directory,folders,names in os.walk(parent,followlinks=False):
        for name in folders+names:
            value=os.stat(Path(directory)/name,follow_symlinks=False)
            if stat.S_ISLNK(value.st_mode):
                footprint['symlinks_not_followed']+=1
            if not stat.S_ISREG(value.st_mode):
                continue
            footprint['regular_files']+=1
            key=(value.st_dev,value.st_ino)
            if key not in seen:
                seen.add(key);footprint['unique_regular_inodes']+=1
                footprint['logical_bytes']+=value.st_size
                footprint['allocated_bytes']+=getattr(value,'st_blocks',0)*512
    write_json(destination/'storage_footprint.json',footprint)
    if references != [file_ref(ref['path']) for ref in references]:
        raise ValueError('A sealed parent changed while reporting')
    write_json(destination/'data_manifest.json', {'schema_version': 'auto_vlsi.report_data.v1',
        'parent_references': references, 'outputs': [file_ref(path, logical_path=str(path.relative_to(destination)))
            for path in sorted(destination.rglob('*')) if path.is_file()],
        'proof_or_acceptance_repaired_after_deadline': False})
    return result['main_target']


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--campaign', required=True); parser.add_argument('--out', required=True)
    arguments = parser.parse_args()
    print(export(arguments.campaign, arguments.out))
