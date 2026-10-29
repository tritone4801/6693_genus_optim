"""Validate an explicitly authorized replacement-Q lineage without relabeling it.

Old Q evidence remains a blocked epoch. Only newly executed replacement Q and
fresh B/E/C receipts belong to the new scientific cohort.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from protocol.completion import (GateError, check_execution, check_ledger, check_owner,
                                 digest_file, number, process_key, read_json, require,
                                 validate_contract)


def read_bound(ref, root):
    require(isinstance(ref, dict), 'recovery lineage reference missing')
    root = Path(root).resolve()
    path = (root/ref['path']).resolve()
    require(path.is_relative_to(root) and path.is_file(), 'recovery lineage path escapes evidence root or is absent')
    require(type(ref.get('bytes')) is int and ref['bytes'] == path.stat().st_size,
            'recovery lineage reference size differs')
    require(digest_file(path) == ref.get('sha256'), 'recovery lineage reference bytes changed')
    return path


def bound_json(ref, root):
    return read_json(read_bound(ref, root))


def bound_jsonl(ref, root):
    return [json.loads(line) for line in read_bound(ref, root).read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def validate_recovery_lineage(contract, root):
    lineage = contract.get('recovery_lineage')
    if lineage is None:
        return None
    require(lineage.get('schema') == 'r9_1_recovery_lineage_v1', 'unknown recovery lineage schema')
    old = bound_json(lineage['original_contract'], root)
    validate_contract(old)
    require(old.get('recovery_lineage') is None, 'nested recovery amendment is not authorized')
    require(contract['epoch_id'] != old['epoch_id'] and contract['owner_id'] != old['owner_id'],
            'recovery must use a distinct scientific epoch and owner identity')
    require(contract['content']['producer_sha256'] != old['content']['producer_sha256'],
            'recovery correction lacks a distinct producer identity')
    for field in ('technology_sha256','sdc_sha256','catalog_sha256','toolchain_sha256'):
        require(contract['content'][field] == old['content'][field], 'recovery changed an unauthorized scientific input: '+field)
    for field in ('variants','recipes','baseline_recipes','expected_output_bits','target_gain_min','target_gain_stretch'):
        require(contract['evidence_contract'].get(field) == old['evidence_contract'].get(field),
                'recovery changed the scientific candidate/control/goal contract: '+field)
    require(contract['evidence_contract']['identity']['golden_sources_sha256'] ==
            old['evidence_contract']['identity']['golden_sources_sha256'], 'recovery changed original golden')
    require(contract['qualification_fixtures'] == old['qualification_fixtures'], 'replacement Q fixtures changed')
    require(lineage.get('prior_qualification_attempts') == 2
            and lineage.get('replacement_qualification_attempt_cap') == 2
            and lineage.get('total_qualification_attempt_cap') == 4,
            'recovery Q allowance differs from explicit two-attempt amendment')
    owner = bound_json(lineage['original_owner'], root)
    start, end, deadline, windows = check_owner(old, owner)
    require(set(windows) == {'qualification'}, 'recovery lineage already entered scientific PPA phases')
    require(end <= contract['frozen_at'], 'new producer was frozen before the old owner terminated')
    keeper = bound_json(lineage['original_keeper'], root)
    pairs = {'original_started_at':'started_utc', 'owner_deadline':'deadline_utc',
             'original_started_monotonic':'started_monotonic',
             'owner_deadline_monotonic':'deadline_monotonic', 'boot_id':'boot_id'}
    for field, keeper_field in pairs.items():
        require(lineage.get(field) == keeper.get(keeper_field), 'recovery changed original keeper anchor: '+field)
    require(start == lineage['original_started_at'] and deadline == lineage['owner_deadline'],
            'original normalized owner disagrees with keeper anchors')
    q_deadline = number(lineage.get('qualification_deadline'), 'original Q deadline')
    q_mono = number(lineage.get('qualification_deadline_monotonic'), 'original Q monotonic deadline')
    require(q_deadline <= windows['qualification']['deadline']
            and q_deadline <= start+3600 and q_mono <= keeper['started_monotonic']+3600,
            'recovery increased original Q deadline')
    require(math.isclose(q_deadline-start, q_mono-keeper['started_monotonic'], abs_tol=.05),
            'recovery Q wall/monotonic anchors disagree')
    require(math.isclose(deadline-start, keeper['deadline_monotonic']-keeper['started_monotonic'], abs_tol=.05),
            'recovery owner wall/monotonic anchors disagree')
    disposition = bound_json(lineage['original_disposition'], root)
    for field, value in {'status':'blocked_qualification','owner_id':old['owner_id'],
                         'epoch_id':old['epoch_id'],'contract_sha256':lineage['original_contract']['sha256']}.items():
        require(disposition.get(field) == value, 'original epoch disposition was replaced or not blocked')
    authorization = bound_json(lineage['authorization'], root)
    expected_auth = {'schema':'r9_1_recovery_authorization_v1','authorized':True,
        'authorization_source':'direct_user_message','original_epoch_id':old['epoch_id'],
        'new_epoch_id':contract['epoch_id'],'extra_qualification_attempts':2,
        'original_deadline_utc':deadline,'original_qualification_deadline_utc':q_deadline,
        'full_trial_caps':{'baseline':5,'screen_and_refine':18,'confirmation':4}}
    for field, value in expected_auth.items():
        require(authorization.get(field) == value, 'recovery authorization missing or bounds changed: '+field)
    require(isinstance(authorization.get('authorization_text'), str) and authorization['authorization_text'].strip(),
            'exact recovery authorization text missing')
    receipts = bound_jsonl(lineage['original_receipts'], root)
    ledger = bound_jsonl(lineage['original_lifecycle'], root)
    require(len(receipts) == 2, 'original two consumed Q attempts were omitted or expanded')
    check_ledger(receipts, ledger)
    fixture_ids, operations, runs, processes, stage_processes, intervals, costs = set(), set(), set(), set(), set(), [], []
    negative_failed = False
    for receipt in receipts:
        require(receipt.get('synthetic') is False and receipt.get('role') == 'diagnostic',
                'old Q lineage is not actual diagnostic evidence')
        native, files = check_execution(receipt, old, root)
        require(native['phase'] == 'qualification', 'old PPA receipt cannot enter recovery lineage')
        require(native['fixture_id'] in old['qualification_fixtures'], 'old Q fixture was not predeclared')
        fixture_ids.add(native['fixture_id']); operations.add(native['operation_id']); runs.add(receipt['run_id'])
        require(start <= native['started_at'] <= native['ended_at'] <= end
                and native['deadline'] <= q_deadline, 'old Q exceeded its actual owner interval/deadline')
        require(receipt['timing'].get('cost_final') is True, 'old Q cost remains unresolved')
        costs.append(number(receipt['timing']['complete_wall_s'], 'old Q complete wall'))
        intervals.append((native['started_at'],native['ended_at']))
        key = process_key(native['process'],native['process']['host'])
        require(key not in processes, 'old Q process identity replay'); processes.add(key)
        stages = native['stages']
        require(len(stages)==1 and stages[0]['name']=='precheck' and stages[0].get('terminal') is True,
                'old Q lacks a terminal actual proof process')
        stage=stages[0]
        stage_key=process_key(stage['process'],native['process']['host'])
        require(stage_key not in stage_processes, 'old Q proof process identity replay')
        stage_processes.add(stage_key)
        require(stage.get('remaining_stage_owned')==[] and stage['ended_at']<=stage['deadline']<=native['deadline'],
                'old Q proof cleanup/deadline unresolved')
        require(stage['log_sha256']==files['precheck_log'][1], 'old Q proof log receipt differs')
        if native['fixture_id']=='negative_control':
            negative_failed=(receipt['execution_status']=='tool_error' and receipt['proof']['normal_completion'] is False
                and receipt['proof']['status']=='fail' and stage['exit_code']==16 and stage['execution_status']=='tool_error')
    require(fixture_ids==set(old['qualification_fixtures']) and len(operations)==len(runs)==2,
            'old Q identities were repeated or omitted')
    require(negative_failed, 'original failed exit-16 qualification was relabeled')
    intervals.sort()
    require(intervals[0][1] <= intervals[1][0], 'old Q native attempts overlapped')
    return {'original_epoch_id':old['epoch_id'],'original_owner_id':old['owner_id'],
        'original_started_at':start,'original_ended_at':end,'owner_deadline':deadline,
        'qualification_deadline':q_deadline,'prior_qualification_attempts':2,
        'replacement_qualification_attempt_cap':2,'total_qualification_attempt_cap':4,
        'prior_qualification_trial_wall_sum_s':math.fsum(costs),'prior_owner_elapsed_s':end-start,
        'original_operation_ids':sorted(operations),'original_run_ids':sorted(runs),
        'original_process_identities':sorted(processes),'original_stage_process_identities':sorted(stage_processes),
        'old_epoch_status':'blocked_qualification','old_evidence_reclassified':False}
