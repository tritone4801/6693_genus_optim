"""Report the final sealed physical attempt with all separately charged costs."""
import argparse
import json
from pathlib import Path
from auto_vlsi.common import file_ref


def create(evidence,out):
    evidence=Path(evidence).resolve()
    manifest=json.loads((evidence/'export_manifest.json').read_text())
    records={r['original_path']:r for r in manifest['files']}
    post=evidence/'remote/AUTO_VLSI_POSTLOCK_20261104_01'
    paths=[post/'physical/physical_result.json']+sorted(post.glob('physical_recovery_[0-9]*_run/physical_result.json'))
    rows=[]
    originals=[]
    for path in paths:
        logical=str(path.relative_to(evidence)).replace('\\','/')
        record=next(r for r in manifest['files'] if r['path']==logical)
        actual=file_ref(path)
        if (actual['sha256'],actual['bytes'])!=(record['sha256'],record['bytes']):
            raise ValueError('Collected physical result differs from its native export')
        value=json.loads(path.read_text())
        originals.append(value)
        rows.append({'context':path.parent.name,'status':value['status'],'cause':value.get('cause'),
            'original_result':{'path':record['original_path'],'sha256':record['sha256'],'bytes':record['bytes']},
            'clock':value['clock'],'accounting':value['accounting'],'stages':value['stages']})
    if not rows:
        raise ValueError('No sealed physical outcome was exported')
    first=rows[0]['clock']
    for row in rows:
        if any(row['clock'][key]!=first[key] for key in
                ('started_utc','started_boottime','deadline_utc','budget_s','boot_id')):
            raise ValueError('Physical recovery renewed or replaced its original clock')
    counters=('service_wall_s','native_process_wall_s','cpu_seconds','supervisor_cpu_seconds',
              'reserved_core_seconds','controller_cpu_seconds')
    totals={key:sum(row['accounting'][key] for row in rows) for key in counters}
    totals.update(stage_peak_sampled_rss_sum_bytes=max(row['accounting']['stage_peak_sampled_rss_sum_bytes'] for row in rows),
        scope='Sum of unique native/supervisor stages and resident CPU across initial physical and recorded recoveries; elapsed clocks are never summed')
    stages=[stage['receipt']['path'] for row in rows for stage in row['stages']]
    if len(stages)!=len(set(stages)):
        raise ValueError('Physical cost origins are duplicated')
    for original in originals:
        for stage in original['stages']:
            ref=stage['receipt'];record=records.get(ref['path'])
            if record is None or (record['sha256'],record['bytes'])!=(ref['sha256'],ref['bytes']):
                raise ValueError('A physical stage receipt is missing from collected evidence')
    result=dict(originals[-1],accounting=totals,physical_attempts=rows,
        delivery_derivation={'schema_version':'auto_vlsi.physical_outcome_derivation.v1',
            'final_scientific_verdict_unchanged':True,'all_original_sealed_results_retained':True,
            'clock_renewed':False,'new_eda_started':False,'source_export_manifest':file_ref(evidence/'export_manifest.json')})
    if result['status']=='UNAVAILABLE' and result.get('native_failure',{}).get('stdout'):
        reference=result['native_failure']['stdout']
        record=records[reference['path']]
        path=evidence/record['path']
        if (file_ref(path)['sha256'],path.stat().st_size)!=(reference['sha256'],reference['bytes']):
            raise ValueError('Final physical stdout differs from its original native receipt')
        raw=path.read_text()
        from R9.physical.admission import clean_report
        try:
            clean_report(raw,'actual matched physical baseline stdout')
        except ValueError as error:
            errors=[line for line in raw.splitlines() if line.startswith('**ERROR:')]
            result['native_profile_qualification']={'status':'UNQUALIFIED_ACTUAL_NATIVE_ERROR',
                'consumer_error':str(error),'actual_error_lines':errors,'stdout':reference,
                'scope':'Read-only application of the unchanged clean-report gate; no new EDA or scientific history changes',
                'prepared_cts_getter_repair':'Software checked, not native executed or qualified'}
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'physical_outcome.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (out/'physical_attempts.json').write_text(json.dumps({'attempts':rows,'totals':totals},indent=2)+'\n',encoding='utf-8')
    return {'status':result['status'],'attempts':len(rows),'out':str(out),'cause':result.get('cause')}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--evidence',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args()
    print(json.dumps(create(args.evidence,args.out),sort_keys=True))
