"""Read actual R8 evidence and write an inspectable, explicitly partial delivery.

No owner/phase, native process, evaluator or receipt is modified or launched.
The default creates reports only. Archiving requires explicit --package NEW.zip.
Existing scientific classifications are consumed, never re-qualified here.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import statistics
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
METHODS = ('random', 'bo', 'cost_aware')
PARAMETERS = ('syn_generic_effort', 'syn_map_effort', 'syn_opt_effort')
CSV_FIELDS = ('round', 'run_id', 'method', 'role', 'slot', 'seed', 'index',
    *PARAMETERS, 'terminal', 'execution_status', 'evidence_status',
    'preservation_status', 'lec_qualified', 'ppa_feasible', 'eligible',
    'classification', 'area_library_area', 'area_unit', 'worst_setup_slack_s',
    'complete_wall_s', 'native_wall_s', 'native_cpu_s', 'owner_phase_id',
    'owner_phase_elapsed_s', 'cumulative_search_elapsed_s', 'confirmation_elapsed_s',
    'source_result')


def local_path(value):
    value = str(value)
    if sys.platform == 'linux' and value.startswith('D:/'):
        return Path('/mnt/d/'+value[3:])
    if sys.platform == 'win32' and value.startswith('/mnt/d/'):
        return Path('D:/'+value[7:])
    return Path(value)


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def reject_constant(value):
    raise ValueError('Nonfinite JSON number: '+value)


def load(path, diagnostics, required=True):
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8-sig'), parse_constant=reject_constant)
        if not isinstance(value, dict):
            raise ValueError('JSON object required')
        return value
    except (OSError, ValueError) as exc:
        if required or Path(path).exists():
            diagnostics.append(f'{path}: {type(exc).__name__}: {exc}')
        return {}


def jsonl(path, diagnostics):
    if not Path(path).exists():
        return []
    rows = []
    for line_no, line in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, parse_constant=reject_constant)
            if not isinstance(row, dict):
                raise ValueError('JSON object required')
            rows.append(row)
        except ValueError as exc:
            diagnostics.append(f'{path}:{line_no}: {exc}')
    return rows


def native_cost(stages, key):
    if not stages:
        return None
    values = [0 if s.get('started') is False else s.get(key) for s in stages]
    return sum(values) if all(number(v) and v >= 0 for v in values) else None


def trial_row(raw, source, round_name='R8', overlay=None):
    """Flatten recorded results. Missing proof or pending is never eligibility."""
    m = raw.get('measurement') or {}
    proof = raw.get('preservation') or {}
    stages = [raw[k] for k in ('synthesis_execution', 'proof_execution') if isinstance(raw.get(k), dict)]
    row = {key: raw.get(key) for key in CSV_FIELDS}
    row.update(round=round_name, configuration=raw.get('configuration') or m.get('configuration') or {},
        source_result=str(source), area_unit=raw.get('area_unit') or m.get('area_unit') or 'library_area',
        area_library_area=raw.get('area_library_area', m.get('mapped_standard_cell_area')),
        worst_setup_slack_s=raw.get('worst_setup_slack_s', m.get('worst_setup_slack_s')),
        complete_wall_s=raw.get('complete_wall_s', raw.get('elapsed_seconds')),
        native_wall_s=raw.get('native_wall_s', native_cost(stages, 'elapsed_s')),
        native_cpu_s=raw.get('native_cpu_s', native_cost(stages, 'cpu_seconds')),
        ppa_feasible=raw.get('ppa_feasible', m.get('ppa_feasible')),
        lec_qualified=raw.get('lec_qualified', proof.get('qualified')))
    # R7 fixed exports predate the normalized terminal field; their original
    # stage receipts provide terminal disposition, without fabricating a rerun.
    if row['terminal'] is None and stages:
        row['terminal'] = all(s.get('terminal') is True for s in stages)
    if row['execution_status'] is None:
        row['execution_status'] = m.get('execution_status')
    row['eligible'] = (raw.get('eligible') is True and row.get('evidence_status') == 'valid'
        and row.get('preservation_status') == 'pass' and row['ppa_feasible'] is True
        and row['terminal'] is True and row['execution_status'] == 'completed'
        and number(row['area_library_area']) and row['area_library_area'] > 0
        and number(row['worst_setup_slack_s']) and row['worst_setup_slack_s'] >= 0)
    if not row.get('classification'):
        row['classification'] = ('valid_feasible' if row['eligible'] else
            'observation_pending' if row['terminal'] is not True else
            'valid_infeasible' if row.get('evidence_status') == 'valid' and row['ppa_feasible'] is False else
            'evidence_invalid')
    for key, val in (raw.get('campaign_timing') or {}).items():
        row[key] = val
    if overlay:
        # Only timing/selection labels come from the campaign. Actual result
        # evidence and scientific values stay authoritative.
        for key in ('method', 'role', 'slot', 'seed', 'index', 'owner_phase_id',
                    'owner_phase_elapsed_s', 'cumulative_search_elapsed_s', 'confirmation_elapsed_s'):
            if overlay.get(key) is not None:
                row[key] = overlay[key]
    for key in PARAMETERS:
        row[key] = row['configuration'].get(key)
    return row


def rows_from_campaign(summary):
    rows = []
    for method in METHODS:
        state = (summary.get('methods') or {}).get(method) or {}
        for row in state.get('controls', []) + state.get('random_trials', []):
            if isinstance(row, dict):
                rows.append(row)
        if isinstance(state.get('confirmation_attempt'), dict):
            rows.append(state['confirmation_attempt'])
    return rows


def collect_trials(root, summary, diagnostics):
    overlays = {r.get('run_id'): r for r in rows_from_campaign(summary) if r.get('run_id')}
    # A summary can be absent after interruption. Recorded outcomes still count.
    for event in jsonl(root/'results/r8_campaign/events.jsonl', diagnostics):
        result = event.get('result') or event.get('row')
        if event.get('event') == 'trial_result' and isinstance(result, dict) and result.get('run_id'):
            overlays.setdefault(result['run_id'], result)
    rows = {}
    for path in sorted((root/'results/trials').glob('*.json')):
        raw = load(path, diagnostics)
        if raw.get('run_id'):
            rows[raw['run_id']] = trial_row(raw, path, overlay=overlays.get(raw['run_id']))
    for run_id, overlay in overlays.items():
        if run_id in rows:
            row = rows[run_id]
            for key in ('configuration', 'area_library_area', 'worst_setup_slack_s', 'eligible'):
                if key in overlay and overlay[key] != row.get(key):
                    diagnostics.append(f'{run_id}: campaign / actual result disagreement: {key}')
                    row['eligible'] = False
                    row['classification'] = 'report_source_disagreement'
            continue
        source = local_path(overlay.get('source_result', root/'results/trials'/(run_id+'.json')))
        raw = load(source, diagnostics)
        if raw:
            rows[run_id] = trial_row(raw, source, overlay=overlay)
        else:
            # Keep the consumed summary outcome visible, but never promote it
            # to a returned artifact without its referenced actual result.
            row = trial_row(overlay, source, overlay=overlay)
            row.update(eligible=False, classification='actual_result_unavailable')
            rows[run_id] = row
    return list(rows.values())


def historical_trials(r7, diagnostics):
    costs = load(r7/'repair/native_20261026_r7/owner_costs.json', diagnostics)
    summary = load(r7/'control/fixed_results_summary.json', diagnostics)
    rows = []
    for item in costs.get('fixed_results', []):
        source = r7/item.get('source', '')
        raw = load(source, diagnostics) if item.get('source') else {}
        if raw:
            row = trial_row(raw, source, 'R7')
            row['method'] = 'historical_fixed'
            rows.append(row)
    baseline = [r for r in rows if r['eligible'] and r.get('slot', '').startswith('MMM')]
    return rows, {'source':str(r7/'control/fixed_results_summary.json'),
        'recorded_summary':summary,
        'MMM_area_median_library_area':statistics.median(r['area_library_area'] for r in baseline) if baseline else None,
        'MMM_run_ids':[r['run_id'] for r in baseline],
        'separate_historical_round':True}, costs


def coverage(values):
    known = [v for v in values if number(v) and v >= 0]
    return {'known_sum':sum(known), 'known_count':len(known), 'record_count':len(values),
        'unknown_count':len(values)-len(known),
        'total':sum(known) if len(known) == len(values) else None}


def cost_summary(owner, trial_rows, r7_costs, diagnostics):
    envelope = load(owner/'envelope.json', diagnostics)
    events = jsonl(owner/'ledger.jsonl', diagnostics) + jsonl(owner/'publication_ledger.jsonl', diagnostics)
    starts = {}; finishes = {}; admissions = {}; terminals = {}
    for e in events:
        event = e.get('event')
        if event == 'phase_started': starts[e['phase_id']] = e
        elif event == 'phase_finished': finishes[e['phase_id']] = e
        elif event == 'native_admitted': admissions[e['operation_id']] = e
        elif event == 'native_terminal': terminals[e['operation_id']] = e
    phases = []
    for spec in envelope.get('phases', []):
        pid = spec['phase_id']; start = starts.get(pid, {}); end = finishes.get(pid, {})
        cap = start.get('allowance_s', spec.get('wall_cap_s'))
        charge = end.get('charged_s')
        phases.append({'phase_id':pid, 'name':pid, 'role':spec.get('role'), 'allowance_s':cap,
            'status':end.get('status', 'active' if start else 'not_started'),
            'charged_s':charge, 'unused_s':max(0, cap-charge) if number(cap) and number(charge) else None,
            'measured_elapsed_s':end.get('measured_elapsed_s'),
            'prestart_measured_charge_s':end.get('prestart_measured_charge_s', start.get('prestart_measured_charge_s')),
            'conservative_tail_charge_s':end.get('conservative_tail_charge_s'),
            'native_elapsed_nested_s':end.get('native_elapsed_nested_s'),
            'cpu_user_plus_system_s':end.get('cpu_user_plus_system_s'),
            'native_pending_count':end.get('native_pending_count'),
            'started_utc':start.get('started_utc'), 'ended_utc':end.get('ended_utc')})
    native_rows = []
    for op, admission in admissions.items():
        end = terminals.get(op, {})
        native_rows.append({'operation_id':op,'phase_id':admission.get('phase_id'),
            'status':end.get('status','pending'), 'terminal':end.get('terminal') is True,
            'native_wall_s':end.get('native_elapsed_s'), 'native_cpu_s':end.get('cpu_user_plus_system_s')})
    failed = [r for r in trial_rows if not r['eligible']]
    r6 = load(owner/'parent_R6_costs.json', diagnostics)
    a = load(owner/'parent_A_return.json', diagnostics)
    history = {
        'R7_B':{'charged_s':r7_costs.get('B_charged_s'), 'native_elapsed_nested_s':r7_costs.get('B_native_elapsed_nested_s'),
            'native_cpu_s':r7_costs.get('B_native_cpu_seconds'), 'source':'R7/repair/native_20261026_r7/owner_costs.json'},
        'R6_B':{'charged_s':r6.get('B_charged_s'), 'native_elapsed_nested_s':r6.get('B_native_elapsed_nested_s'),
            'native_cpu_s':r6.get('B_native_cpu_seconds'), 'source':str(owner/'parent_R6_costs.json')},
        'A':{'charged_s':a.get('charged_s'), 'native_elapsed_nested_s':None, 'native_cpu_s':None,
            'source':str(owner/'parent_A_return.json')}}
    closed = [p for p in phases if number(p['charged_s'])]
    return {'schema':'r8_delivery_costs_v1','source':str(owner/'ledger.jsonl'), 'phases':phases,
        'owner_all_phases_terminal':bool(phases) and len(closed) == len(phases),
        'closed_phase_count':len(closed),'declared_phase_count':len(phases),
        'R8_closed_phase_charge_s':sum(p['charged_s'] for p in closed),
        'R8_owner_charge_is_final':bool(phases) and len(closed) == len(phases),
        'R8_closed_phase_prestart_charge_s':sum(p['prestart_measured_charge_s'] or 0 for p in closed),
        'R8_closed_phase_conservative_tail_charge_s':sum(p['conservative_tail_charge_s'] or 0 for p in closed),
        'native_operations':native_rows,
        'native_wall':coverage([r['native_wall_s'] for r in native_rows]),
        'native_cpu':coverage([r['native_cpu_s'] for r in native_rows]),
        'trial_full_wall':coverage([r['complete_wall_s'] for r in trial_rows]),
        'failed_or_ineligible_trials':{'count':len(failed), 'run_ids':[r['run_id'] for r in failed],
            'full_wall':coverage([r['complete_wall_s'] for r in failed]),
            'native_wall':coverage([r['native_wall_s'] for r in failed]),
            'native_cpu':coverage([r['native_cpu_s'] for r in failed])},
        'history':history, 'native_costs_nested_not_added_to_owner_wall':True,
        'controller_cpu_profiled':False,'pre_owner_research_and_software_effort_measured':False,
        'notes':['已关闭阶段计费时长包含其已记录 prestart 与保守尾段；阶段之间空档可被下一阶段 prestart 计费。',
                 '首个 owner 开始之前的研究和软件准备未计量；这些计费时长不等于项目总工时。',
                 'native wall、native CPU、full-trial wall 是嵌套或不同维度，不能再加到 owner wall。',
                 '活动/未启动阶段 charged_s=null；缺失 CPU 保留 null，known_sum 仅为已知覆盖。']}


def improvement(value, baseline):
    return 100*(baseline-value)/baseline if number(value) and number(baseline) and baseline > 0 else None


def first_best_observation(search_rows, baseline_area):
    """Earliest actual search completion at the snapshot's exact best area."""
    eligible=[r for r in search_rows if r.get('role') in ('fresh_control','random')
              and r.get('eligible') is True and number(r.get('area_library_area'))]
    if not eligible:
        return {'first_best_search_elapsed_s':None,'first_best_search_run_id':None,
                'first_best_is_control':None,'best_improves_fresh_MMM':None}
    best=min(r['area_library_area'] for r in eligible)
    matches=[r for r in eligible if r['area_library_area']==best]
    # Missing timing on a tied best observation prevents establishing which
    # occurred first; never use summed trial time or confirmation completion.
    first=(min(matches,key=lambda r:r['cumulative_search_elapsed_s'])
           if all(number(r.get('cumulative_search_elapsed_s')) for r in matches) else None)
    return {'first_best_search_elapsed_s':first['cumulative_search_elapsed_s'] if first else None,
        'first_best_search_run_id':first['run_id'] if first else None,
        'first_best_is_control':first['role']=='fresh_control' if first else None,
        'best_improves_fresh_MMM':best<baseline_area if number(baseline_area) else None}


def proposal_code(configuration):
    letters={'low':'L','medium':'M','high':'H','extreme':'E'}
    return ''.join(letters.get(configuration.get(k),'?') for k in PARAMETERS)


def observed_comparison(methods):
    notes=[]
    bests=[(methods.get(m,{}).get('observed_best') or {}).get('area_library_area') for m in METHODS]
    if all(number(v) for v in bests) and len(set(bests))==1:
        notes.append(f'三个方法已记录的最优搜索面积相同，均为 {bests[0]:.5f} library_area；确认结果另列，不把观测最优自动当作确认成功。')
    random=methods.get('random',{});bo=methods.get('bo',{});cost=methods.get('cost_aware',{})
    rt=random.get('first_best_search_elapsed_s');bt=bo.get('first_best_search_elapsed_s');ct=cost.get('first_best_search_elapsed_s')
    if number(rt) and number(bt) and bests[0]==bests[1] and bt<rt:
        notes.append(f'本次 BO 首次观测到相同最优面积的时间为 {bt:.3f} s，Random 为 {rt:.3f} s；BO 的该次观测早 {rt-bt:.3f} s。')
    bp=bo.get('proposal_codes',[]);cp=cost.get('proposal_codes',[])
    if bp and bp==cp:
        notes.append(f'BO 与成本感知 BO 已执行的 {len(bp)} 个提案顺序完全相同：'+', '.join(bp)+'。')
    if number(bt) and number(ct) and bests[1]==bests[2] and ct>=bt:
        notes.append(f'成本感知 BO 的首次最优观测为 {ct:.3f} s。在本次最优面积及首次达到该面积的时间上，未观察到它相对 BO 的额外优势。')
    if notes:
        notes.append('以上是单 seed、固定方法顺序、共享服务器上的观测，不能据此建立因果归因或多次试验的统计优势。')
    return notes


def delivery_summary(root, r7, owner, diagnostics):
    campaign = load(root/'results/r8_campaign/summary.json', diagnostics)
    rows = collect_trials(root, campaign, diagnostics)
    old_rows, historical, r7_costs = historical_trials(r7, diagnostics)
    qualification = load(r7/'model_candidate/qualification_r7.json', diagnostics)
    costs = cost_summary(owner, rows, r7_costs, diagnostics)
    methods = {}
    by_id = {r['run_id']:r for r in rows}
    for method in METHODS:
        state = (campaign.get('methods') or {}).get(method) or {}
        current = [r for r in rows if r.get('method') == method]
        fresh_mmm = next((r for r in current if r.get('role') == 'fresh_control'
            and all(r['configuration'].get(k) == 'medium' for k in PARAMETERS)), None)
        reported = state.get('confirmed_selection') or {}
        champion = by_id.get(reported.get('run_id'))
        if champion and (not champion['eligible'] or champion.get('role') != 'confirmation'):
            diagnostics.append(f'{method}: reported confirmed selection lacks an eligible actual confirmation result')
            champion = None
        complete = state.get('status') == 'complete' and champion is not None and state.get('random_attempts',0) >= 1
        search_rows=[r for r in current if r.get('role') in ('fresh_control','random')]
        observed = [r for r in search_rows if r['eligible']]
        observed_best = min(observed,key=lambda r:r['area_library_area']) if observed else None
        baseline = fresh_mmm['area_library_area'] if fresh_mmm and fresh_mmm['eligible'] else None
        proposals=sorted((r for r in search_rows if r.get('role')=='random'),
                         key=lambda r:r['index'] if type(r.get('index')) is int else float('inf'))
        best = None; curve=[]
        for row in sorted((r for r in current if number(r.get('cumulative_search_elapsed_s'))),
                          key=lambda r:r['cumulative_search_elapsed_s']):
            if row['eligible']:
                best = min(best,row['area_library_area']) if best is not None else row['area_library_area']
            curve.append({'run_id':row['run_id'],'cumulative_search_elapsed_s':row['cumulative_search_elapsed_s'],
                'best_feasible_area_library_area':best,'actual_observation':True,'classification':row['classification']})
        methods[method] = {'status':'complete' if complete else 'partial_or_not_run',
            'recorded_campaign_status':state.get('status','unavailable'), 'stop_reason':state.get('stop_reason'),
            'trial_count':len(current), 'proposal_count':sum(r.get('role') == 'random' for r in current),
            'search_trial_count':len(search_rows),'valid_feasible_search_trial_count':len(observed),
            'proposal_codes':[proposal_code(r['configuration']) for r in proposals],
            'proposal_configurations':[r['configuration'] for r in proposals],
            'fresh_MMM':fresh_mmm, 'observed_best':observed_best, 'confirmed_selection':champion,
            **first_best_observation(search_rows,baseline),
            'improvement_vs_own_MMM_percent':improvement(champion['area_library_area'],baseline) if champion else None,
            'improvement_vs_historical_MMM_percent':improvement(champion['area_library_area'],historical['MMM_area_median_library_area']) if champion else None,
            'search_work_budget_s':5400,'search_phase_allowance_s':5700,'search_tail_s':300,
            'confirmation_allowance_s':3900,'actual_search_curve':curve,
            'last_search_observation_elapsed_s':curve[-1]['cumulative_search_elapsed_s'] if curve else None,
            'curve_x_axis':'actual owner cumulative_search_elapsed_s, includes selection/transport/parse; never sum trial durations'}
    summary = {'schema':'r8_delivery_summary_v1','generated_utc':datetime.now(timezone.utc).isoformat(),
        'status':'complete' if campaign.get('status') == 'complete' and all(s['status']=='complete' for s in methods.values()) and not diagnostics else 'partial',
        'recorded_campaign_status':campaign.get('status','unavailable'),
        'protocol_id':'SHA256_ASAP7_THREE_METHOD_PILOT_R8','seed':11,'methods':methods,
        'observed_search_comparison':observed_comparison(methods),
        'model':{k:qualification.get(k) for k in ('model_id','status','physical_status','qualified','qualified_equivalent','independent_numeric_RC_calibration','tool_build')},
        'historical_R7':historical, 'trials':rows, 'historical_trials':old_rows,
        'LEC':{'R8_pass':sum(r.get('preservation_status')=='pass' for r in rows),
            'R8_other_or_not_run':sum(r.get('preservation_status')!='pass' for r in rows),
            'R7_pass':sum(r.get('preservation_status')=='pass' for r in old_rows)},
        'zero_slack_eligible_R8_count':sum(r['eligible'] and r['worst_setup_slack_s']==0 for r in rows),
        'unresolved_intents':campaign.get('unresolved_intents',[]), 'diagnostics':diagnostics,
        'original_conditional_C_complete':False,'multiseed_statistical_advantage_established':False,
        'physical_or_silicon_signoff':False,'fully_standalone_replay':False,
        'source_campaign_summary':str(root/'results/r8_campaign/summary.json')}
    return summary, costs


def fmt(value, digits=3):
    return f'{value:.{digits}f}' if number(value) else '未获得'


def cfg(row):
    return '/'.join(str((row or {}).get('configuration',{}).get(k,'?')) for k in PARAMETERS)


def table(headers, records):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+
        ['| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in row)+' |' for row in records])


def write_reports(root, summary, costs):
    reports=root/'reports'; reports.mkdir(parents=True,exist_ok=True)
    for path, value in ((reports/'delivery_summary.json',summary),(reports/'costs_summary.json',costs)):
        path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    with (root/'TRIALS.csv').open('w',newline='',encoding='utf-8-sig') as stream:
        writer=csv.DictWriter(stream,fieldnames=CSV_FIELDS,extrasaction='ignore')
        writer.writeheader();writer.writerows(summary['trials']+summary['historical_trials'])
    methods=[]
    for method,state in summary['methods'].items():
        champion=state['confirmed_selection'] or {}; own=state['fresh_MMM'] or {}; best=state['observed_best'] or {}
        methods.append([method,state['status'],state['proposal_count'],fmt(own.get('area_library_area'),5),
            fmt(best.get('area_library_area'),5),fmt(state['first_best_search_elapsed_s']),cfg(champion) if champion else '未确认',
            fmt(champion.get('area_library_area'),5),fmt(state['improvement_vs_own_MMM_percent']),
            fmt(state['improvement_vs_historical_MMM_percent'])])
    trial_table=table(['轮次','运行','角色','证据 / LEC','可行','area (library_area)','WNS (s)','full trial (s)'],[
        [r['round'],r['run_id'],r.get('role') or r.get('slot'),str(r['evidence_status'])+' / '+str(r['preservation_status']),
         r['eligible'],fmt(r['area_library_area'],5),str(r['worst_setup_slack_s']),fmt(r['complete_wall_s'])]
        for r in summary['trials']+summary['historical_trials']])
    text=f'''# SHA256 ASAP7 三方法 R8 项目报告

交付状态：**{summary['status']}**；原始 campaign 状态：{summary['recorded_campaign_status']}。本文件直接汇总已保存结果，不重新执行综合或 LEC。快照时间 {summary['generated_utc']}。

## 任务与方法

本轮是 seed 11 的三方法试验：Random、固定超参数 GP-EI、成本感知 GP-EI/E[T]。统一使用 SHA256 RTL、36 种综合 effort 组合、1 ns 时钟与相同模型。每种方法独立运行新 MMM、HHH；控制试验消耗各自搜索预算。Random 使用预提交的 seed 11 顺序；BO 只学习本方法本轮数据。R7 历史数据不进入训练。

每种方法搜索工作预算 5400 s，另留同阶段 300 s 尾段，最多 12 个提案；唯一胜者另有 3900 s 确认阶段。失败及不确定启动均消耗次数和真实成本。确认失败不重新排序、不替换为其他结果。运行顺序固定为 random、bo、cost_aware；共享服务器随时间变化可能产生混杂。

BO 使用纯 Python 小规模 GP，分类 RBF 核 exp(-0.5 × Hamming 距离)、固定幅值/长度尺度及 1e-6 噪声。面积标准化最小尺度为观测均值的 1%，slack 为 5 ps，log-time 为 0.1。两种 BO 共用 EI(area) × P(slack≥0)，成本方法再除以 log-time GP 的 E[T]=exp(mu+variance/2)。零 slack 观测的可行概率可能为 0.5，这只是未校准的采集函数估计；实际可行性仍由证据、时序、电气与 LEC 结果决定。超时、截尾及证据无效结果不作为已完成运行时间训练值，其成本照常保留。

该实现是简化固定核基线。EI 来源见 [Snoek 等，2012](https://proceedings.neurips.cc/paper/2012/file/05311655a15b75fab86956663e1819cd-Paper.pdf)；本文 EI/E[T] 与其 EI×E[1/T] 不同。约束采集函数的独立模型动机见 [Gelbart 等，2014](https://arxiv.org/pdf/1403.5607)。

## 模型、单位与结论边界

模型 `{summary['model'].get('model_id')}`，现有资格记录为 `{summary['model'].get('status')}`，工具版本 `{summary['model'].get('tool_build')}`。qualified_revised 仅表示修订模型通过对应已记录资格流程；qualified_equivalent={summary['model'].get('qualified_equivalent')}，独立数值 RC 校准={summary['model'].get('independent_numeric_RC_calibration')}。不声称与原模型等效、布局布线签核或硅验证。

面积统一报告 `library_area`，不能直接称为物理 μm²。符合现有门槛的 R8 结果中有 {summary['zero_slack_eligible_R8_count']} 个报告 WNS=0；这表示在输出精度下达到非负门槛，不能据此声称正时序裕量。R8 LEC pass {summary['LEC']['R8_pass']} 个，其余/未运行 {summary['LEC']['R8_other_or_not_run']} 个；历史 R7 LEC pass {summary['LEC']['R7_pass']} 个。模型前后读取、原始报告及最终网表见各 trial source_result 与 runs/remote。

## 实际方法结果

{table(['方法','状态','提案数','本轮 MMM','观测最优','首次最优观测 s','确认配置 G/M/O','确认面积','对本轮 MMM 改善 %','对历史 MMM 改善 %'],methods)}

正改善表示面积下降。历史 R7 MMM 中位面积为 {fmt(summary['historical_R7']['MMM_area_median_library_area'],5)} library_area，仅用作独立历史参照；不代替每个方法的新 MMM。表中的确认面积取实际确认运行，观测最优列取搜索阶段的可行结果。没有实际确认结果时保持“未确认”。HME 是 R8 单独固定检查，不属于三个方法的 warm start。

“首次最优观测”是在本快照的控制试验与提案中，首次完成恰好等于该方法最小合格面积的试验时，所记录的实际累计搜索阶段时间。它排除 HME、确认运行及曲线延长线；若没有严格优于 MMM 的结果，可以是 MMM 控制自身完成的时间，不能称作获得改进的时间。缺失时保持未获得，不用 trial wall 相加代替。

{chr(10).join('- '+note for note in summary['observed_search_comparison']) or '搜索结果尚不足以形成三方法比较。'}

实际提案顺序（按 G/M/O，L=low、M=medium、H=high、E=extreme）：

{table(['方法','实际提案顺序','可行搜索试验 / 已记录搜索试验','最后搜索观测 s'],[[method,', '.join(state['proposal_codes']) or '尚无',str(state['valid_feasible_search_trial_count'])+' / '+str(state['search_trial_count']),fmt(state['last_search_observation_elapsed_s'])] for method,state in summary['methods'].items()])}

比较曲线使用每条记录的 `cumulative_search_elapsed_s`，包括选择、传输、解析及阶段内开销；确认时间使用 `confirmation_elapsed_s` 单列。`reports/delivery_summary.json` 保存实际观测点，`TRIALS.csv` 保存完整行。若英文图把最后已观测 incumbent 延伸到 5400 s，应以虚线表示持有值，不能当作新实验。不同方法共享的是预算上限，实际已消耗时间以 COSTS_ZH.md 为准。

## 全部已记录试验

{trial_table}

## 保留失败、未完成内容与交付范围

R7 原始失败尝试及其后修复结果都保留；原 R7 的五槽里 HME 未运行、条件 Random C 未启动。R8 是另行授权的续作；即使本轮三种方法完成，也不把原条件 C 标记为完成。这里只支持单 seed 探索性比较，不支持多 seed 统计优势、全局最优或方法普遍优越结论。

当前未解决 intent：`{json.dumps(summary['unresolved_intents'],ensure_ascii=False)}`。来源缺失或矛盾：

{chr(10).join('- '+x for x in summary['diagnostics']) or '- 无新增来源缺失记录。'}

成本记录见 [COSTS_ZH.md](COSTS_ZH.md)，工程入口与依赖见 [README.md](README.md)。英文 PDF 和 PPTX 由独立报告入口生成，只能描述本快照已有数据。
'''
    (root/'REPORT_ZH.md').write_text(text,encoding='utf-8')
    phase_table=table(['阶段','状态','上限 s','已计费 s','未使用 s','prestart s','native wall s','native CPU s'],[
        [p['phase_id'],p['status'],fmt(p['allowance_s']),fmt(p['charged_s']),fmt(p['unused_s']),
         fmt(p['prestart_measured_charge_s']),fmt(p['native_elapsed_nested_s']),fmt(p['cpu_user_plus_system_s'])] for p in costs['phases']])
    history_table=table(['独立历史轮次','owner charge s','nested native wall s','native CPU s'],[
        [name,fmt(row['charged_s']),fmt(row['native_elapsed_nested_s']),fmt(row['native_cpu_s'])] for name,row in costs['history'].items()])
    failures=costs['failed_or_ineligible_trials']
    (root/'COSTS_ZH.md').write_text(f'''# R8 与历史成本

本表读取已保存 owner ledger，未重新启动或修改任何预算。R8 已关闭 {costs['closed_phase_count']}/{costs['declared_phase_count']} 个声明阶段，已关闭阶段计费时长合计 {fmt(costs['R8_closed_phase_charge_s'])} s；成本结算是否完整：{costs['R8_owner_charge_is_final']}。活动及未启动阶段不伪造结束时间或剩余预算。

{phase_table}

计费包含阶段内的准备、等待、选择、传输、解析和清理，以及已记录 prestart。阶段间空档可进入下一阶段的 prestart；首个 owner 启动前的研究和软件准备没有计量。因此记录成本不等于整个项目总工时。保守尾段合计 {fmt(costs['R8_closed_phase_conservative_tail_charge_s'])} s，已包含在阶段计费时长内。

owner 已准入完整试验请求 {len(costs['native_operations'])} 项，按试验级 `native_admitted` 记录计数，涵盖固定、控制、提案和确认试验；综合与 LEC 子阶段不另计入该请求数。每项请求成本已汇总其实际 native 子阶段。native wall 已知合计 {fmt(costs['native_wall']['known_sum'])} s，未知项 {costs['native_wall']['unknown_count']}；native CPU 已知合计 {fmt(costs['native_cpu']['known_sum'])} s，未知项 {costs['native_cpu']['unknown_count']}。CPU 是工具 user+system 时间，控制器 CPU 未剖析。缺失值保持 null，绝不当零。

失败或不可选试验 {failures['count']} 个，full-trial wall 已知合计 {fmt(failures['full_wall']['known_sum'])} s、native wall {fmt(failures['native_wall']['known_sum'])} s、native CPU {fmt(failures['native_cpu']['known_sum'])} s；各自未知项数分别为 {failures['full_wall']['unknown_count']}/{failures['native_wall']['unknown_count']}/{failures['native_cpu']['unknown_count']}。不可选项也可能是已完成但时序不可行，不等同工具崩溃。

owner wall、full-trial wall 和 native wall 是包含关系；native CPU 是另一计量维度。不能将三者相加形成“总成本”。R8 和下列历史轮次分开列出，R6 中的 A 字段也没有重复相加。

{history_table}

完整结构在 `reports/costs_summary.json`，试验逐项成本在 `TRIALS.csv`。历史失败时间不退款，也不当作本轮 BO 的免费训练数据。
''',encoding='utf-8')
    (root/'README.md').write_text('''# SHA256 ASAP7 R8 三方法试验工程

先读 `REPORT_ZH.md`、`COSTS_ZH.md` 和 `TRIALS.csv`。英文交付位于 `reports/output/PROJECT_REPORT_EN.pdf` 与 `PROJECT_PRESENTATION_EN.pptx`（仅在实际生成后存在）。`reports/delivery_summary.json` 是报告快照，真正的 campaign 记录在 `results/r8_campaign/summary.json` 与 `events.jsonl`，逐项原始结果在 `results/trials/`，工具输出在 `runs/remote/`。

## 代码与数据

- `tools/r8_campaign.py`：三方法调度、预算准入与唯一胜者确认；`config/r8_campaign.json`：固定 seed 11、36 配置和预算。
- `src/genus_random/r8_bo.py`：纯 Python 固定核 GP、EI 和 EI/E[T]。
- `tools/r8_trial.py`：真实综合+LEC 试验适配；`flow/`、`vendor/tutorial_genus/sources/`、`verification/`：流程、RTL 与证明输入。
- `control/owner_r8/`：原始阶段和准入记录；`control/trial_preparation/`：输入及资格依赖；`research/`：补全资料及方法依据。
- `tools/r8_finalize.py`：只读取结果生成本交付。默认不打包；`--package NEW.zip` 显式创建新归档，拒绝覆盖。`--package-only` 只打包已有快照，`--deadline-utc` 可传入原预留尾段的绝对截止时间。`--owner` 指现有 owner，脚本不会修改它。

## 运行与复现边界

本工程是可检查的实际代码和证据交付，**不是跨机器完全独立、无需环境配置即可重跑的包**。真实 EDA 依赖 Columbia VPN/MobaXterm SSH 入口、当前授权 host/user、Cadence Genus 21.16 与 Conformal 21.20、相应许可证、课程远程环境和授权 ASAP7 PDK。PDK、许可证与工具安装没有复制到工程包；`.lib.gz` 的远程显式来源及生成关系保留在输入记录中。

工程的冻结资格、baseline、proposal 与验证器依赖 R7。归档显式携带原始 `dependencies/SHA256_ASAP7_MODEL_R7_CHECKPOINT_20261026.zip`。展开后的 `R7/` 是历史证据，不可覆盖或重开其 owner。原功能试验父工程 `GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1` 的 experiment.lock.json、正负 receipt、functional_001 输入/日志、测试平台、原功能解析器、四份 RTL、NIST 向量归档及 secworks 九块测试来源，以 `dependencies/functional_parent/` 保存（若源缺失会明确记录）。收据中保留原绝对路径；移机需要显式路径适配和重新建立当时外部依赖，不可仅改文本就声称原证据仍可直接执行。

精确重放原功能收据还会读取 `6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050` 下绑定的 Verilator 5.050 二进制及 include 文件；这些外部工具安装没有随包复制。原功能仿真的已编译测试二进制、执行记录和正负日志仍保留在 functional_001 中，不能把保留日志误称为本轮重新运行该测试。

在原工作区可运行 `python tools/r8_campaign.py --describe` 查看冻结参数；实际 `--run` 仅适用于已经声明、准入和连接的现有 R8 owner。历史 owner 关闭后不能通过重跑命令恢复或重置预算。默认报告命令：`python tools/r8_finalize.py`。该命令不调用 Cadence、不重新判定模型资格、不写审计或额外校验清单。

新 R8 是单 seed 探索性 pilot；原条件 C、多 seed 统计优势、独立 RC 标定、物理/硅签核均未声称完成。未知或未运行内容保持原状。
''',encoding='utf-8')


EXCLUDED_DIRS = {'.git','__pycache__','.pytest_cache','node_modules','decoded_libraries','pdk','.venv'}
EXCLUDED_SUFFIXES = ('.lib','.lib.gz','.lef','.qrc','.tch','.db','.pyc','.pyo')


def package_allowed(relative):
    return (tuple(p.lower() for p in relative.parts[:2]) != ('reports','build')
        and not any(p.lower() in EXCLUDED_DIRS for p in relative.parts)
        and not relative.name.lower().endswith(EXCLUDED_SUFFIXES)
        and relative.suffix.lower() not in ('.zip','.tar','.tgz','.7z')
        and not relative.name.endswith(('.lock','.tmp')))


def check_deadline(deadline_utc):
    if deadline_utc is not None and time.time() >= deadline_utc:
        raise TimeoutError('Declared publication tail deadline expired; no completed delivery claim')


FUNCTIONAL_PARENT_SOURCES = ('experiment.lock.json', 'runs/functional_001',
    'verification/tb_sha256_public.sv', 'src/genus_random/functional.py',
    'vendor/tutorial_genus/sources/sha256_k_constants.v',
    'vendor/tutorial_genus/sources/sha256_w_mem.v',
    'vendor/tutorial_genus/sources/sha256_core.v',
    'vendor/tutorial_genus/sources/sha256.v',
    'references/nist/shabytetestvectors.zip', 'references/secworks/tb_sha256.v')


def functional_package_allowed(relative):
    # The exact publicly sourced NIST test-vector archive is a functional
    # input, not another generated project archive or a PDK distribution.
    return relative.as_posix() == 'references/nist/shabytetestvectors.zip' or package_allowed(relative)


def package_project(root, output, r7_archive, preparation, diagnostics, deadline_utc=None):
    """Only an explicit caller requests this. Source bytes/owners stay untouched."""
    output=Path(output).resolve();r7_archive=Path(r7_archive).resolve()
    check_deadline(deadline_utc)
    if output.exists(): raise FileExistsError(f'Archive already exists: {output}')
    if not r7_archive.is_file(): raise FileNotFoundError(f'Immutable R7 dependency archive missing: {r7_archive}')
    # Check member names to avoid unintentionally redistributing protected PDK
    # input bytes inside a pre-existing nested archive. No checksum inventory.
    with zipfile.ZipFile(r7_archive) as archive:
        blocked=[n for n in archive.namelist() if n.lower().endswith(EXCLUDED_SUFFIXES)
                 or any(p.lower() in ('pdk','decoded_libraries') for p in Path(n).parts)]
        if blocked: raise ValueError('R7 dependency archive contains excluded PDK material: '+str(blocked[:3]))
    references=preparation.get('functional_receipts',[])
    parents=set()
    for reference in references:
        path=local_path(reference.get('path',''))
        if path.name=='receipt.json' and path.parent.name in ('positive','negative') and path.parent.parent.name=='functional_001':
            parents.add(path.parent.parent.parent.parent)
    excluded=0; entries=0; missing=[]
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in sorted(root.rglob('*')):
            check_deadline(deadline_utc)
            if not path.is_file() or path.is_symlink() or path.resolve()==output:continue
            relative=path.relative_to(root)
            if not package_allowed(relative):excluded+=1;continue
            archive.write(path,'R8/'+relative.as_posix());entries+=1
        archive.write(r7_archive,'dependencies/'+r7_archive.name);entries+=1
        for parent in sorted(parents):
            for base in (parent/name for name in FUNCTIONAL_PARENT_SOURCES):
                check_deadline(deadline_utc)
                if not base.exists():missing.append(str(base));continue
                files=[base] if base.is_file() else sorted(base.rglob('*'))
                for path in files:
                    check_deadline(deadline_utc)
                    if not path.is_file() or path.is_symlink():continue
                    relative=path.relative_to(parent)
                    if not functional_package_allowed(relative):excluded+=1;continue
                    archive.write(path,'dependencies/functional_parent/'+relative.as_posix());entries+=1
        if not parents:missing.append('Functional parent references unavailable in preparation.json')
        manifest={'schema':'r8_delivery_package_v1','created_utc':datetime.now(timezone.utc).isoformat(),
            'R8_entries_and_dependency_entries':entries,'excluded_file_count':excluded,
            'R7_dependency_archive':r7_archive.name,'functional_parent_sources':[str(p) for p in sorted(parents)],
            'missing_dependencies':missing,'report_diagnostics':diagnostics,
            'protected_PDK_and_tool_installations_included':False,'fully_standalone_replay':False,
            'external_requirements':['Columbia access and current remote authority','Cadence tools and licenses',
                'Authorized remote ASAP7 PDK inputs','Original absolute-path receipt bindings need explicit porting',
                'Exact functional receipt replay also verifies external Verilator 5.050 binaries/includes under '
                '6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050; these tool-installation bytes are not bundled']}
        archive.writestr('PACKAGE_README.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    check_deadline(deadline_utc)
    return {'path':str(output),'bytes':output.stat().st_size,'entries':entries+1,'missing_dependencies':missing}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--owner',type=Path)
    parser.add_argument('--r7-root',type=Path)
    parser.add_argument('--package',type=Path,help='Explicit NEW archive; omission writes reports only')
    parser.add_argument('--package-only',action='store_true',help='Package existing report snapshots without rewriting them; requires --package')
    parser.add_argument('--deadline-utc',type=float,help='Original reserved-tail deadline; abort before/after report writes and each archive file if expired')
    parser.add_argument('--r7-archive',type=Path)
    args=parser.parse_args();root=args.root.resolve()
    if args.package_only and not args.package:parser.error('--package-only requires --package')
    check_deadline(args.deadline_utc)
    owner=(args.owner or root/'control/owner_r8').resolve()
    r7=(args.r7_root or root.parent/'SHA256_ASAP7_UNBLOCK_20261026_R7').resolve()
    diagnostics=[]
    if args.package_only:
        summary=load(root/'reports/delivery_summary.json',diagnostics)
        if summary.get('schema')!='r8_delivery_summary_v1':raise ValueError('An existing actual delivery summary is required')
        diagnostics+=summary.get('diagnostics',[])
    else:
        summary,costs=delivery_summary(root,r7,owner,diagnostics)
        check_deadline(args.deadline_utc)
        write_reports(root,summary,costs)
        check_deadline(args.deadline_utc)
    result={'status':summary['status'],'reports':[str(root/x) for x in ('REPORT_ZH.md','README.md','TRIALS.csv','COSTS_ZH.md')],
        'R8_trials':len(summary['trials']),'diagnostic_count':len(diagnostics),'owner_mutated':False,'native_launched':False}
    if args.package:
        archive=args.r7_archive or root.parent/'6693_PROJECT/SHA256_ASAP7_MODEL_R7_CHECKPOINT_20261026.zip'
        preparation=load(root/'control/trial_preparation/preparation.json',diagnostics)
        result['package']=package_project(root,args.package,archive,preparation,diagnostics,args.deadline_utc)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
