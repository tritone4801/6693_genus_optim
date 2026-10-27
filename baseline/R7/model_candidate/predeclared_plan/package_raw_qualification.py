"""Package and freshly replay actual R7 probes. Never starts native work."""
import argparse
import importlib.util
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.model_validation import validate_raw_model_qualification

def ref(path):
    raw=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner',type=Path,default=ROOT/'repair/native_20261026_r7')
    parser.add_argument('--out',type=Path,default=ROOT/'model_candidate/qualification_r7.json')
    parser.add_argument('--invocation-repair',type=Path)
    args=parser.parse_args()
    if args.out.exists(): raise ValueError('Fresh qualification destination required')
    planpath=Path(__file__).with_name('native_plan.json')
    plan=json.loads(planpath.read_bytes())
    spec=importlib.util.spec_from_file_location('_r7_package_raw',Path(__file__).with_name('evaluate_first_raw.py'))
    evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
    selected=json.loads((ROOT/plan['selected_manifest']['path']).read_bytes())
    budget=ClosureBudget(args.owner)
    operations=[x['operation_id'] for x in budget.events() if x.get('phase_id')=='B2_model' and x.get('event')=='native_admitted']
    receipt={'schema':'sha256_raw_model_qualification_v1','plan':ref(planpath),
        'evaluator':ref(Path(__file__).with_name('evaluate_first_raw.py')),
        'validator':ref(ROOT/'src/genus_random/model_validation.py'),
        'owner_root':args.owner.relative_to(ROOT).as_posix(), 'owner_envelope':ref(args.owner/'envelope.json'),
        'selected_manifest':plan['selected_manifest'],'model_id':plan['candidate_id'],'tool_build':plan['tool_build'],
        'technology_input_sha256':selected['technology_input_sha256'],'model_setup_sha256':selected['model_setup_sha256'],
        'attempts':[],'independent_numeric_RC_calibration':False,'qualified_equivalent':False}
    if args.invocation_repair: receipt['invocation_repair']=ref(args.invocation_repair)
    for operation in operations:
        mirror=ROOT/'runs/remote'/operation
        probe_args=SimpleNamespace(mirror=mirror,execution=ROOT/'runs/remote_control'/operation/'execution.json',
            wrapper_receipt=mirror/'candidate_execution.json',manifest=mirror/'native_manifest.json',
            plan=planpath,expectations=ROOT/plan['source_expectations']['path'],deadline_utc=None)
        result=evaluator.evaluate(probe_args)
        refs={x['path']:x for x in result['read_evidence']}
        receipt['attempts'].append({'operation_id':operation,'mirror':mirror.relative_to(ROOT).as_posix(),
            'execution':ref(probe_args.execution),'wrapper_receipt':ref(probe_args.wrapper_receipt),
            'manifest':ref(probe_args.manifest),'evidence':[refs[k] for k in sorted(refs)]})
    verified=validate_raw_model_qualification(ROOT,receipt)
    receipt.update({key:verified[key] for key in ('qualified','physical_status','status','actual_observation_sha256',
        'successful_native_probes','retained_failed_attempts','input_references','before_after_receipts','source_expectations')})
    args.out.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'receipt':ref(args.out),'fresh_validation':verified},indent=2))

if __name__=='__main__':main()
