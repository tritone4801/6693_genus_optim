"""Export recorded R7 attempts only; no EDA, validation replay or report edits.

Reads exactly the original failed result and the four recovery result paths.
An absent result stays NO_RESULT_RECORDED. HME is NOT_RUN and C NOT_ADMITTED.
"""
from pathlib import Path
import argparse
import csv
import json
import math
import statistics

ROOT = Path(__file__).resolve().parents[1]
SLOTS = ('MMM_1', 'MMM_2', 'MMM_3', 'HHH')
AREA_LIMIT = 0.001
SLACK_LIMIT_S = 5e-12
METRICS = ('setup_violations', 'max_transition_violations', 'max_capacitance_violations',
    'fanout_violations', 'coverage_complete', 'unclassified_functional_endpoints',
    'electrical_inventory_complete', 'unresolved_cells', 'unintended_latches',
    'identity_verified', 'settings_verified')


def number(value):
    return value if type(value) in (int, float) and math.isfinite(value) else None


def native_value(execution, field):
    if not execution:
        return 0
    if execution.get('started') is False:
        return 0
    return number(execution.get(field))


def total(values):
    return sum(values) if all(v is not None for v in values) else None


def completed(execution):
    return (execution.get('terminal') is True and execution.get('execution_status') == 'completed'
        and execution.get('exit_code') == 0 and execution.get('accepted_before_deadline') is True)


def read_attempt(root, relative, role, slot):
    path = root/relative
    row = {'row_kind': 'attempt', 'role': role, 'slot': slot, 'run_id': path.parent.name,
           'source_result': relative, 'result_present': path.is_file(), 'area_unit': 'library_area'}
    if not path.is_file():
        return dict(row, status='NO_RESULT_RECORDED', valid_measured_and_proved=False), None
    value = json.loads(path.read_bytes())
    measurement = value.get('measurement') or {}
    proof = value.get('preservation') or {}
    synthesis = value.get('synthesis_execution') or {}
    lec = value.get('proof_execution') or {}
    if measurement and measurement.get('area_unit') != 'library_area':
        raise ValueError('Unexpected area unit in '+relative)
    area = number(measurement.get('mapped_standard_cell_area'))
    slack = number(measurement.get('worst_setup_slack_s'))
    evidence_valid = bool(value.get('evidence_status') == 'valid' and measurement.get('evidence_status') == 'valid'
        and measurement.get('identity_verified') is True and measurement.get('settings_verified') is True
        and measurement.get('coverage_complete') is True and measurement.get('electrical_inventory_complete') is True
        and area is not None and area > 0 and slack is not None
        and proof.get('evidence_status') == 'valid' and proof.get('qualified') is True
        and value.get('preservation_status') == 'pass' and proof.get('preservation_status') == 'pass'
        and completed(synthesis) and completed(lec))
    if evidence_valid:
        status = 'VALID_FEASIBLE' if measurement.get('ppa_feasible') is True and value.get('eligible') is True else 'VALID_INFEASIBLE'
    else:
        status = 'INVALID_OR_INCOMPLETE'
    row.update(run_id=value.get('run_id', row['run_id']), status=status,
        evidence_status=value.get('evidence_status'), valid_measured_and_proved=evidence_valid,
        eligible=value.get('eligible'), ppa_feasible=measurement.get('ppa_feasible'),
        area_library_area=area, worst_setup_slack_s=slack,
        worst_setup_slack_ps=slack*1e12 if slack is not None else None,
        setup_tns_s=number(measurement.get('setup_tns_s')),
        complete_wall_s=number(value.get('elapsed_seconds')),
        native_wall_s=total([native_value(synthesis,'elapsed_s'), native_value(lec,'elapsed_s')]),
        native_cpu_s=total([native_value(synthesis,'cpu_seconds'), native_value(lec,'cpu_seconds')]),
        synthesis_status=synthesis.get('execution_status'), synthesis_exit_code=synthesis.get('exit_code'),
        synthesis_wall_s=native_value(synthesis,'elapsed_s'), synthesis_cpu_s=native_value(synthesis,'cpu_seconds'),
        synthesis_peak_rss_bytes=number(synthesis.get('peak_memory_bytes')),
        proof_execution_status=lec.get('execution_status', 'not_run'), proof_exit_code=lec.get('exit_code'),
        proof_wall_s=native_value(lec,'elapsed_s'), proof_cpu_s=native_value(lec,'cpu_seconds'),
        proof_peak_rss_bytes=number(lec.get('peak_memory_bytes')),
        lec_status=value.get('preservation_status'), lec_qualified=proof.get('qualified'),
        lec_compare_points=proof.get('compare_points'), lec_state_points=proof.get('state_points'),
        lec_public_output_bits=proof.get('public_output_bits'),
        diagnostics=' | '.join(str(x) for x in value.get('diagnostics', [])))
    row.update({key: measurement.get(key) for key in METRICS})
    counts=proof.get('native_counts') or {}
    row.update(lec_unmapped=counts.get('unmapped'), lec_blackboxes=counts.get('blackboxes'),
               lec_failed=counts.get('failed'), lec_aborted=counts.get('aborted'))
    return row, value


def export(root, csv_path, summary_path):
    rows = []
    original = 'control/fixed_preparation/r7_fixed_MMM_1/result.json'
    row, _ = read_attempt(root, original, 'original_failed_invocation', 'MMM_1_original')
    rows.append(row)
    recovery = {}
    for slot in SLOTS:
        relative = f'control/fixed_recovery/r7_repair_fixed_{slot}/result.json'
        row, _ = read_attempt(root, relative, 'bounded_invocation_recovery', slot)
        rows.append(row); recovery[slot] = row
    for slot, status, reason in (
        ('HME', 'NOT_RUN', 'Original maximum five complete-trial admissions includes the failed predecessor; four recovery admissions remain.'),
        ('Random_C', 'NOT_ADMITTED', 'Original five-slot fixed milestone remains incomplete.')):
        rows.append({'row_kind':'scope_not_run','role':'excluded_from_current_recovery','slot':slot,'run_id':'',
            'status':status,'result_present':False,'area_unit':'library_area','native_wall_s':0,'native_cpu_s':0,
            'complete_wall_s':0,'diagnostics':reason})
    mmm = [recovery[name] for name in SLOTS[:3]]
    valid_mmm = [r for r in mmm if r.get('valid_measured_and_proved') and r.get('ppa_feasible') is True and r.get('eligible') is True]
    repeats = {'status':'NOT_EVALUATED','valid_feasible_MMM_count':len(valid_mmm),
        'required_MMM_count':3,'area_unit':'library_area','area_relative_spread_limit':AREA_LIMIT,
        'setup_slack_spread_limit_s':SLACK_LIMIT_S,
        'reason':'Three actual valid, feasible, fully proved MMM results are required.'}
    if len(valid_mmm)==3:
        areas=[r['area_library_area'] for r in mmm]; slacks=[r['worst_setup_slack_s'] for r in mmm]
        median=statistics.median(areas)
        area_spread=(max(areas)-min(areas))/median
        slack_spread=max(slacks)-min(slacks)
        repeats.update(status='PASS' if area_spread<=AREA_LIMIT and slack_spread<=SLACK_LIMIT_S else 'FAIL',
            reason='Computed from the three recorded recovery MMM measurements and full-top proofs.',
            median_area_library_area=median, minimum_area_library_area=min(areas),maximum_area_library_area=max(areas),
            area_relative_spread=area_spread, area_relative_spread_percent=area_spread*100,
            median_setup_slack_s=statistics.median(slacks), setup_slack_spread_s=slack_spread,
            setup_slack_spread_ps=slack_spread*1e12)
    comparison={'status':'NOT_EVALUATED','area_unit':'library_area',
        'reason':'Requires the passing MMM repeat set and an actual valid full-top-proved HHH result.'}
    hhh=recovery['HHH']
    if repeats['status']=='PASS' and hhh.get('valid_measured_and_proved'):
        baseline=repeats['median_area_library_area']; delta=hhh['area_library_area']-baseline
        comparison.update(status='COMPUTED', reason='Signed change relative to MMM median; negative means smaller area.',
            MMM_median_area_library_area=baseline, HHH_area_library_area=hhh['area_library_area'],
            HHH_minus_MMM_median_library_area=delta, relative_change=delta/baseline, percent_change=100*delta/baseline,
            HHH_ppa_feasible=hhh.get('ppa_feasible'), HHH_eligible=hhh.get('eligible'))
    present=[r for r in rows if r['row_kind']=='attempt' and r['result_present']]
    timing={}
    for field in ('native_wall_s','native_cpu_s','complete_wall_s'):
        known=[r[field] for r in present if r.get(field) is not None]
        timing['known_'+field]=sum(known)
        timing[field+'_complete_for_all_five_recorded_attempts']=len(present)==5 and len(known)==5
    summary={'schema':'r7_recorded_fixed_results_summary_v1','area_unit':'library_area',
        'scope':'Recorded attempt results only; no rerun, new qualification or owner-budget recomputation.',
        'attempts':rows[:5],'not_run':rows[5:],'MMM_repeatability':repeats,'HHH_vs_MMM_median':comparison,
        'timing':timing,'present_attempt_result_count':len(present),'expected_attempt_result_count':5,
        'original_failed_attempt_preserved':rows[0]['result_present'],'HME':'NOT_RUN','Random_C':'NOT_ADMITTED',
        'original_complete_five_slot_milestone':False,'native_EDA_launches_by_export':0}
    columns=['row_kind','role','slot','run_id','status','result_present','source_result','evidence_status',
        'valid_measured_and_proved','eligible','ppa_feasible','area_library_area','area_unit',
        'worst_setup_slack_s','worst_setup_slack_ps','setup_tns_s',*METRICS,
        'lec_status','lec_qualified','lec_compare_points','lec_state_points','lec_public_output_bits',
        'lec_unmapped','lec_blackboxes','lec_failed','lec_aborted',
        'native_wall_s','native_cpu_s','complete_wall_s','synthesis_status','synthesis_exit_code',
        'synthesis_wall_s','synthesis_cpu_s','synthesis_peak_rss_bytes','proof_execution_status','proof_exit_code',
        'proof_wall_s','proof_cpu_s','proof_peak_rss_bytes','diagnostics']
    csv_path.parent.mkdir(parents=True,exist_ok=True);summary_path.parent.mkdir(parents=True,exist_ok=True)
    with csv_path.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader();writer.writerows(rows)
    summary_path.write_text(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'csv':str(csv_path),'summary':str(summary_path),'recorded_attempts':len(present),
        'MMM_repeatability':repeats['status'],'HME':'NOT_RUN','Random_C':'NOT_ADMITTED'}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--summary',type=Path)
    args=parser.parse_args();base=args.root.resolve()
    export(base,args.csv or base/'FIXED_RESULTS.csv',args.summary or base/'control/fixed_results_summary.json')
