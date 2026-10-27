"""Seal the existing R7 local checkpoint after native work ends. No EDA.

Only an explicit --seal operates. It never starts/finishes B1-B3, reopens a
phase, promotes a model, changes a report, or creates a checksum inventory.
"""
import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT/'repair/native_20261026_r7'
sys.path.insert(0, str(ROOT/'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json


def load(path):
    return json.loads(path.read_bytes())


def nested(rows, key):
    values = [row.get(key) for row in rows if row.get('native_executed') is not False]
    return None if any(value is None for value in values) else sum(values)


def costs_markdown(costs):
    """Describe recorded costs only; no feasibility or qualification conclusion."""
    def number(value):
        return '未记录' if value is None else str(value)
    def stage_sum(rows, key):
        if not rows or any(row.get(key) is None for row in rows): return None
        return sum((Decimal(str(row[key])) for row in rows), Decimal('0'))
    lines = ['# R7 费用与计时说明', '',
        '本表来自收尾时实际终态的 [owner_costs.json](repair/native_20261026_r7/owner_costs.json)。'
        '精确原始数值及阶段起止时间以该 JSON 的 `B_phases` 和原生执行收据为准；本文不作科学结果判断。', '',
        '| 阶段 | allowance_s（秒） | charged_s（秒） | unused_s（秒） |',
        '| --- | ---: | ---: | ---: |']
    for name in ('B1_resources','B2_model','B3_fixed','B4_publish'):
        phase = costs['B_phases'][name]
        unused = max(Decimal('0'), Decimal(str(phase['allowance_s']))-Decimal(str(phase['charged_s'])))
        lines.append(f"| {name} | {number(phase['allowance_s'])} | {number(phase['charged_s'])} | {unused} |")
    tail = costs['B_phases']['B4_publish']['conservative_tail_charge_s']
    lines += ['', f"B 合计 charged_s：**{number(costs['B_charged_s'])} 秒**。"
        'unused_s 仅为 max(allowance_s − charged_s, 0)，不退款、不转移到其他阶段，也不延长原截止。', '',
        f'B4 已计入原有 **{number(tail)} 秒保守尾部**，用于最终组装、keeper 返回和交付。'
        '它包含在 B4 charged_s 和 B 合计中；不是额外执行时长，也不会重新开启计时。', '',
        f"B 原生 wall 合计（嵌套项）：{number(costs['B_native_elapsed_nested_s'])} 秒；"
        f"原生 user+system CPU 合计：{number(costs['B_native_cpu_seconds'])} 秒。"
        '这些数值已经嵌套在阶段费用中，**不能再与 B charged_s 相加**。CPU 与 wall 也不是同一种计量。', '',
        '实际 trial 与阶段费用不同：下表 trial elapsed_seconds 来自各完整试验的本地控制记录，'
        '原生 wall/CPU 列来自其实际子阶段收据。B3 charged_s 还包含该阶段内的准备、等待、解析和其他控制工作。'
        '失败前驱仍保留其实际费用。', '',
        '| 实际 trial | trial elapsed_seconds | 原生 wall（秒） | 原生 CPU（秒） |',
        '| --- | ---: | ---: | ---: |']
    for row in costs['fixed_results']:
        stages = [stage for stage in costs['native_stage_receipts']
                  if stage['operation_id'].startswith(row['run_id']+'_')]
        lines.append(f"| {row['run_id']} | {number(row['elapsed_seconds'])} | "
                     f"{number(stage_sum(stages,'elapsed_seconds'))} | {number(stage_sum(stages,'cpu_seconds'))} |")
    lines += ['', '各行原始数值见 JSON 的 `fixed_results`、`native_stage_receipts`；'
        'trial 与其子阶段互相嵌套，不能把表中各列再次累加成阶段费用。未运行项见同一 JSON 的 `not_run`。', '',
        f"历史 A charged_s：{number(costs['prior_A_charged_s'])} 秒，"
        '依据 [parent_A_return.json](repair/native_20261026_r7/parent_A_return.json)。', '',
        f"历史 R6 B charged_s：{number(costs['prior_R6_B_charged_s'])} 秒，"
        '依据 [parent_R6_costs.json](repair/native_20261026_r7/parent_R6_costs.json)。'
        'A/R6 单独保留，不退款，不从本轮 B 扣除，也未混入上述本轮 B 合计。', '',
        '**B1 之前的准备工作不由这份 B 账本数字表示。** '
        'B 阶段仅包含其实际记录的 measured_elapsed_s、明确记录的 prestart_measured_charge_s 和保守尾部；'
        '不得由本表推算或宣称更早研究、资料读取及软件准备的完整耗时。', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seal', action='store_true', help='Explicitly finish B4 if active, close keeper, and create local ZIP')
    parser.add_argument('--details', type=Path, help='Root-authored B4 phase details; required if B4 is active')
    parser.add_argument('--status', choices=('completed','incomplete'), default='incomplete', help='B4 publication operation status, not scientific promotion')
    parser.add_argument('--report', default='REPORT_ZH.md')
    parser.add_argument('--output', type=Path, default=ROOT.parent/'6693_PROJECT/SHA256_ASAP7_MODEL_R7_CHECKPOINT_20261026.zip')
    args = parser.parse_args()
    if not args.seal:
        parser.error('No implicit action; --seal is only for the final terminal checkpoint')
    if sys.platform != 'linux':
        raise ValueError('Run in the existing WSL owner clock domain')
    budget = ClosureBudget(OWNER)
    phases = budget.phases()
    names = {row['phase_id'] for row in budget.envelope['phases']}
    if set(phases) != names or any(phases[name]['status']=='active' for name in names-{'B4_publish'}):
        raise ValueError('B1-B3 must already be terminal; this helper never closes native phases')
    events = budget.events()
    admitted = {row['operation_id'] for row in events if row.get('event')=='native_admitted'}
    terminal = {row['operation_id']:row for row in events if row.get('event')=='native_terminal'}
    if admitted != set(terminal) or any(row.get('terminal') is not True for row in terminal.values()):
        raise ValueError('Unresolved native admission: cannot close or deliver')
    report = (ROOT/args.report).resolve()
    if not report.is_relative_to(ROOT) or not report.is_file():
        raise ValueError('Existing root-authored R7 report is required')
    output = args.output.resolve()
    partial = output.with_name(output.name+'.partial')
    if output.exists() or partial.exists() or (OWNER/'checkpoint_return.json').exists():
        raise ValueError('Fresh checkpoint destination required; existing evidence is preserved')
    stages = []
    for path in sorted((ROOT/'runs/remote_control').glob('r7_*/execution.json')):
        row = load(path)
        if row.get('terminal') is not True or row.get('remaining_owned') != []:
            raise ValueError('Actual stage is unresolved: '+str(path))
        stages.append({key:row.get(key) for key in ('operation_id','execution_status','exit_code','started','terminal',
            'elapsed_seconds','cpu_seconds','cpu_user_seconds','cpu_system_seconds','remaining_owned')})
    fixed = []
    for directory in ('fixed_preparation','fixed_recovery'):
        for path in sorted((ROOT/'control'/directory).glob('r7_*/result.json')):
            row = load(path)
            fixed.append({'source':path.relative_to(ROOT).as_posix(), **{key:row.get(key) for key in
                ('run_id','slot','evidence_status','preservation_status','eligible','measurement','diagnostics','elapsed_seconds')}})
    if not any(row['run_id']=='r7_fixed_MMM_1' and row['evidence_status']=='invalid' for row in fixed):
        raise ValueError('Original failed MMM1 must remain represented')
    completed_recovery = {row['slot'] for row in fixed if row['run_id'].startswith('r7_repair_fixed_')}
    not_run = {slot:'NOT_RUN_no_terminal_result' for slot in ('MMM_1','MMM_2','MMM_3','HHH') if slot not in completed_recovery}
    fixed_admissions=sum(row.get('event')=='native_admitted' and row.get('phase_id')=='B3_fixed' for row in events)
    not_run.update(HME=('NOT_RUN_remaining_admission_cap_exhausted' if fixed_admissions==5
                       else 'NOT_RUN_excluded_from_bounded_recovery_plan'), Random_C='NOT_ADMITTED')
    b4 = phases['B4_publish']
    if b4['status']=='active':
        if args.details is None: raise ValueError('Explicit root-authored B4 details required')
        details = load(args.details)
        details.update(publication_type='local_R7_checkpoint', canonical_promotion=False,
            tail_policy='Original 300-second conservative publication tail; no new owner or deadline')
        b4 = budget.finish('B4_publish', args.status, details, publication_commit=True)
    phases = budget.phases()
    if any(row['status']=='active' for row in phases.values()) or b4.get('conservative_tail_charge_s')!=300:
        raise ValueError('All B phases must be terminal with the original 300-second B4 tail charged')
    tail_deadline = b4['ended_monotonic']+b4['conservative_tail_charge_s']
    def within_tail():
        if time.monotonic() >= tail_deadline: raise TimeoutError('Original B4 publication tail expired; no seal')
    within_tail()
    costs = {'schema':'r7_local_checkpoint_costs_v1', 'B_phases':phases,
        'B_charged_s':sum(row['charged_s'] for row in phases.values()),
        'B_native_elapsed_nested_s':nested(terminal.values(),'native_elapsed_s'),
        'B_native_cpu_seconds':nested(terminal.values(),'cpu_user_plus_system_s'),
        'native_costs_already_nested_not_added_to_B_charge':True,
        'native_admission_count':len(admitted), 'native_stage_receipts':stages,
        'fixed_results':fixed, 'not_run':not_run, 'C_started':False,
        'all_owner_phases_terminal':True, 'canonical_publication':False,
        'prior_A_charged_s':load(OWNER/'parent_A_return.json')['charged_s'],
        'prior_R6_B_charged_s':load(OWNER/'parent_R6_costs.json')['B_charged_s'],
        'previous_round_costs_are_preserved_separately':True,
        'model_qualification_receipt':'model_candidate/qualification_r7.json',
        'report':report.relative_to(ROOT).as_posix()}
    atomic_json(OWNER/'owner_costs.json',costs)
    (ROOT/'COSTS_ZH.md').write_text(costs_markdown(load(OWNER/'owner_costs.json')),encoding='utf-8')
    atomic_json(OWNER/'checkpoint_report_data.json',{'schema':'r7_checkpoint_report_data_v1',
        'costs':costs,'scientific_conclusions':'Use root-authored report; this helper does not infer promotion or feasibility'})
    atomic_json(OWNER/'close_keeper.json',{'requested_utc':time.time()})
    wait_deadline=min(tail_deadline,time.monotonic()+10)
    while not (OWNER/'keeper_return.json').is_file() and time.monotonic()<wait_deadline:
        time.sleep(.1)
    if not (OWNER/'keeper_return.json').is_file(): raise ValueError('Actual keeper return absent; no seal')
    keeper, identity = load(OWNER/'keeper_return.json'),load(OWNER/'keeper_identity.json')
    if keeper.get('status')!='closed' or any(keeper[key]!=identity[key] for key in ('pid','birth','boot','envelope_sha256')):
        raise ValueError('Actual keeper return differs from original owner identity')
    if keeper['phases']!=phases: raise ValueError('Keeper did not return the actual terminal B phase states')
    def keeper_running():
        try: fields=Path('/proc/'+str(identity['pid'])+'/stat').read_text().rsplit(')',1)[1].split()
        except FileNotFoundError: return False
        return fields[19]==str(identity['birth']) and fields[0]!='Z'
    while keeper_running() and time.monotonic()<wait_deadline:
        time.sleep(.1)
    if keeper_running(): raise ValueError('Keeper return exists but original process has not exited; no seal')
    within_tail()
    required = [report,ROOT/'COSTS_ZH.md',ROOT/'FIXED_RESULTS.csv',ROOT/'control/fixed_results_summary.json',
                ROOT/'model_candidate/qualification_r7.json',OWNER/'owner_costs.json',OWNER/'keeper_return.json',
                ROOT/'runs/remote_control/r7_fixed_MMM_1_syn/execution.json']
    files = set(required)
    files.update(ROOT.glob('*.md'))
    for relative in ('src','tools','config','flow','verification','tests','model_candidate','control',
                     'repair/native_20261026_r7','runs','vendor/tutorial_genus/sources'):
        for path in (ROOT/relative).rglob('*'):
            if path.is_file() and not path.is_symlink() and '__pycache__' not in path.parts and not path.name.endswith(('.pyc','.lock')):
                files.add(path)
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
        for path in sorted(files):
            within_tail()
            archive.write(path,'R7/'+path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(partial) as archive:
        for path in required:
            within_tail()
            if archive.read('R7/'+path.relative_to(ROOT).as_posix())!=path.read_bytes():
                raise ValueError('Key checkpoint deliverable readback differs')
        entries=len(archive.namelist())
    returned={'schema':'r7_local_checkpoint_return_v1','status':'checkpoint_written',
        'archive':str(output),'snapshot_utc':time.time(),'entries_before_return':entries,
        'keeper_actual_return_observed':True,'all_B_phases_terminal':True,'within_original_charged_tail':True,
        'canonical_publication':False,'C_started':False,'native_reruns_by_helper':0}
    with zipfile.ZipFile(partial,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
        archive.writestr('R7/repair/native_20261026_r7/checkpoint_return.json',json.dumps(returned,indent=2)+'\n')
    within_tail()
    # Same-directory atomic no-clobber publication; an existing destination
    # makes link() fail instead of replacing a previously delivered archive.
    os.link(partial,output)
    partial.unlink()
    atomic_json(OWNER/'checkpoint_return.json',returned)
    print(json.dumps({**returned,'archive_bytes':output.stat().st_size,'B_charged_s':costs['B_charged_s']}))


if __name__=='__main__': main()
