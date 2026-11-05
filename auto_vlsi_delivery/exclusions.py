"""Summarize actual rejected native attempts without changing their verdicts."""
import argparse
import json
from pathlib import Path
import re
from auto_vlsi.common import file_ref


def create(context,out):
    context=Path(context).resolve()
    sealed=json.loads((context/'sealed_result.json').read_text())
    rows=[]
    for trial in sealed['trials']:
        if trial['acceptance']['disposition'] in ('ELIGIBLE','VERIFIED_INFEASIBLE'):
            continue
        trial_id=trial['trial_id']
        certificate=context/f'consumption/{trial_id}/0001/c2.json'
        stage=context/'stages'/trial['request']['c2_stage_id']
        proof=json.loads(certificate.read_text())
        receipt=json.loads((stage/'receipt.json').read_text())
        raw=(stage/'stdout.log').read_text()
        lines=[line.strip() for line in raw.splitlines() if re.search(
            r'^(?:\s*(?:Equivalent|Non-equivalent|Abort)\s+\d|\s*\d+\.\s*Compare Results:|\s*Number of Aborted compare points:)',line)]
        lines=list(dict.fromkeys(lines))
        reason='; '.join(proof.get('reasons',[]))
        reason+=f"; native {receipt['state']}, exit {receipt['exit_code']}"
        if lines:
            reason+='; '+'; '.join(lines)
        rows.append({'trial_id':trial_id,'disposition':trial['acceptance']['disposition'],
            'c2_status':proof['status'],'reason_text':reason,'native_summary_lines':lines,
            'certificate':file_ref(certificate),'receipt':file_ref(stage/'receipt.json'),
            'stdout':file_ref(stage/'stdout.log')})
    result={'schema_version':'auto_vlsi.exclusion_diagnostics.v1','campaign_id':sealed['campaign_id'],
        'sealed_result':file_ref(context/'sealed_result.json'),'rows':rows,
        'new_eda_started':False,'scientific_history_modified':False,
        'scope':'Read-only presentation of retained certificates, native receipts and native summary lines'}
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    return {'rows':len(rows),'output':str(out)}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--context',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args();print(json.dumps(create(args.context,args.out),sort_keys=True))
