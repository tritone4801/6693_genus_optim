"""One bounded full-scope replay of the retained SHA netlist, with native state mapping."""
from pathlib import Path
import json,time
from genus_random.budget import Budget
from genus_random.engine import Engine,WORKER,load
from genus_random.ledger import atomic_json,canonical_json
from genus_random.remote import RemoteRunner,NATIVE_PYTHON
from genus_random.preservation import parse_receipt

ROOT=Path(__file__).resolve().parents[1]
OP='asap7_sha_state_mapping_diagnosis_001'

def main():
    diagnosis=load(ROOT/'runs/admission/sha_preservation_diagnosis_004.json')
    deadline=diagnosis['deadline_utc']
    if time.time()>=deadline:raise ValueError('Original SHA proof diagnosis has expired')
    old=ROOT/'runs/remote/asap7_qualify_calibration_0_001_lec'
    job=load(old/'job.json')
    original=(ROOT/'flow/prove_template.do').read_text()
    if original.count('set_system_mode lec\nadd_compared_points -all')!=1:
        raise ValueError('Exact original full-scope proof template changed')
    insertion='''# Native phase/state merging; no state forcing, constraints or cuts.
set_mapping_method -phase -sensitive
set_flatten_model -hier_seq_merge
set_system_mode lec
analyze_setup -phase_mapping -modify_map -report_map -seq_merge -noseq_constant -nodelete_unreachable -nocut
add_compared_points -all'''
    template=original.replace('set_system_mode lec\nadd_compared_points -all',insertion)
    template=template.replace('report_unmapped_points -summary -Golden',
        'report_unmapped_points -summary -Golden\nreport_unmapped_points -notmapped -Golden')
    template=template.replace('report_unmapped_points -summary -Revised',
        'report_unmapped_points -summary -Revised\nreport_unmapped_points -notmapped -Revised')
    # Every original RTL/library/netlist binding and the full compare list stay
    # fixed. No synthesis, input/reset ties, sequential-X setting or user cut.
    atomic_json(ROOT/'runs/admission/sha_state_mapping_replay_request_004.json',{
        'operation_id':OP,'diagnosis_deadline_utc':deadline,'native_jobs':1,
        'source_operation':'asap7_qualify_calibration_0_001_lec',
        'job':job,'template':template,'new_synthesis':False,'automatic_retry':False})
    budget=Budget(ROOT);budget.heartbeat(diagnosis['phase_id'],owner=OP)
    result=RemoteRunner(ROOT).run(OP,[NATIVE_PYTHON,'{run_dir}/worker.py','{run_dir}'],
        {'job.json':canonical_json(job),'worker.py':WORKER,
         'preservation.py':(ROOT/'src/genus_random/preservation.py').read_text(),
         'flow/prove_template.do':template},{},
        min(budget.phase(diagnosis['phase_id'])['deadline_utc'],deadline+60),
        min(240,deadline-time.time()),False)
    directory=Path(result['output_dir'])
    before=load(directory/'input_before.json');after=load(directory/'input_after.json')
    if before!=after or any(row['sha256']!=row['actual_sha256'] for row in after):
        raise ValueError('Retained source/library/netlist bytes changed')
    execution=dict(result,argv=load(directory/'actual_command.json')['argv'],
        committed_before_deadline=time.time()<=deadline)
    receipt=parse_receipt(directory/'stdout.log',directory/'proof/binding.json',execution,
        path_mappings=Engine(ROOT).mappings)
    completed=time.time()
    summary={'schema':'sha256_state_mapping_diagnostic_replay_v1',
        'operation_id':OP,'diagnosis_deadline_utc':deadline,'parsed_utc':completed,
        'execution':result,'preservation':receipt,
        'resolved':receipt.get('qualified') is True and receipt.get('preservation_status')=='pass' and completed<=deadline,
        'original_failed_trial_unchanged':True,'new_synthesis':False}
    atomic_json(ROOT/'runs/admission/sha_state_mapping_replay_004.json',summary)
    budget.heartbeat(diagnosis['phase_id'],owner=OP+'_terminal')
    print(json.dumps({'operation_id':OP,'resolved':summary['resolved'],
        'preservation_status':receipt['preservation_status'],'qualified':receipt['qualified'],
        'diagnostics':receipt['diagnostics'],'parsed_utc':completed,'deadline_utc':deadline}),flush=True)

if __name__=='__main__':main()
