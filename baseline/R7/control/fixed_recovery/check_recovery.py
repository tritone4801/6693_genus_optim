"""Exact invocation equivalence and prospective owner check; never launch EDA."""
from pathlib import Path
import argparse
import ast
import json
import sys
import time

root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tools'),str(root/'src')]
import r7_fixed as original
import r7_fixed_recovery as repair
from genus_random.closure_budget import ClosureBudget,validate_budget_records
from genus_random.ledger import digest


def evidence():
    import tkinter
    request_path=root/'runs/remote/r7_fixed_MMM_1_syn/request.json'
    actual=repair.load(request_path)
    selected=repair.load(root/'model_candidate/input_binding_r7/selected_inputs.json')
    prior=repair.load(original.PREP/'preparation.json')
    _,old_files,old_env,_=original.payload(prior,selected,'r7_fixed_MMM_1','synthesis')
    _,new_files,new_env,_=repair.payload(prior,selected,'r7_repair_fixed_MMM_1','synthesis')
    expected={k:v.replace('r7_fixed_MMM_1','r7_repair_fixed_MMM_1') for k,v in old_env.items()}
    expected.update({k:new_env[k] for k in ('SHA_LIBRARIES','SHA_LEFS')})
    assert new_env==expected
    assert all(old_files[k]==new_files[k] for k in old_files if k!='job.json')
    probe_path=root/'runs/remote/r7_model_load_002/candidate_readbacks.tsv'
    rows={line.split('\t',2)[0]:line.split('\t',2)[2] for line in probe_path.read_text().splitlines() if line.count('\t')>=2}
    tcl=tkinter.Tcl();results=[]
    for key,attribute,count in (('SHA_LIBRARIES','library',5),('SHA_LEFS','lef_library',4)):
        assert actual['environment'][key]==old_env[key]
        tcl.setvar('old',actual['environment'][key]);tcl.setvar('new',new_env[key]);tcl.setvar('observed',rows[attribute])
        assert tcl.eval('expr {$old ne $observed}')=='1'
        assert tcl.eval('expr {$new eq $observed}')=='1'
        assert tcl.eval('expr {[lmap x $old {set x}] eq [lmap x $new {set x}]}')=='1'
        assert int(tcl.eval('llength $new'))==count
        results.append({'environment':key,'prior_actual_value':actual['environment'][key],'corrected_value':new_env[key],
            'successful_probe_readback':rows[attribute],'count':count,'same_ordered_elements':True,'corrected_string_equals_native':True})
    for bad in ('/tmp/a b','/tmp/a\tb','/tmp/a{b','/tmp/a}b','/tmp/a[b','/tmp/a]b','/tmp/a$b','/tmp/a;b','/tmp/a"b','/tmp/a\\b'):
        try:repair.canonical_bound_paths([bad])
        except ValueError:pass
        else:raise AssertionError('Special path was accepted')
    for source in (root/'tools/r7_fixed_recovery.py',root/'tools/r7_fixed_worker.py'):ast.parse(source.read_bytes())
    value={'schema':'r7_tcl_invocation_equivalence_v1','observed_utc':time.time(),'tcl_version':tcl.eval('info patchlevel'),
        'failed_request':repair.reference(request_path),'successful_probe_readback':repair.reference(probe_path),
        'frozen_original_adapter':repair.reference(root/'tools/r7_fixed.py'),
        'original_preparation':repair.reference(original.PREP/'preparation.json'),
        'repair_adapter':repair.reference(root/'tools/r7_fixed_recovery.py'),
        'authority':repair.reference(root/'INVOCATION_REPAIR_R7.md'),'lists':results,
        'both_environment_lists_equivalent':True,'special_character_rejection_checks':10,
        'all_other_environment_values_unchanged_except_new_operation_paths':True,
        'worker_flow_and_parser_payload_bytes_unchanged':True,'native_EDA_launches':0,'remote_calls':0}
    repair.atomic_json(repair.PREP/'tcl_equivalence.json',value)
    print(json.dumps({'equivalence':'pass','special_character_rejections':10,'native_EDA_launches':0}))


def budget_check():
    owner=root/'repair/native_20261026_r7';budget=ClosureBudget(owner)
    before=budget.ledger.path.read_bytes();events=budget.events();phase=repair.recovery_owner(budget)
    admissions=[r for r in events if r.get('event')=='native_admitted' and r.get('phase_id')=='B3_fixed']
    assert len(admissions)==1 and admissions[0]['operation_id']=='r7_fixed_MMM_1'
    assert budget.operation_policy('B3_fixed','fixed_sha_trial')['max_attempts']==5
    preparation=repair.load(repair.PREP/'preparation.json')
    for reference in preparation['code']+preparation['recovery_evidence']:repair.read_reference(reference)
    selected=repair.load(root/'model_candidate/input_binding_r7/selected_inputs.json')
    qualification=repair.load(root/'model_candidate/qualification_r7.json')
    context=repair.load(owner/'b2_tiny001_context.json')
    plan=repair.trial_plan(preparation,qualification,selected,'MMM_1',context,budget)
    assert plan['plan_sha256']==digest({k:v for k,v in plan.items() if k!='plan_sha256'})
    remaining,reserve=budget.remaining('B3_fixed'),budget.reserve_s('B3_fixed')
    now,mono=budget.clock(),budget.monotonic();effective=min(3000,remaining-reserve)
    candidate={'event':'native_admitted','kind':'fixed_sha_trial','operation_id':'r7_repair_fixed_MMM_1','stage_cap_s':3000,
        'original_phase_deadline_utc':phase['original_deadline_utc'],'owner_phase_started_utc':phase['started_utc'],
        'role':budget.spec('B3_fixed')['role'],'effective_deadline_utc':min(now+effective,phase['original_deadline_utc']-reserve),
        'effective_deadline_monotonic':min(mono+effective,phase['original_deadline_monotonic']-reserve),
        'launch_counts_even_if_observation_uncertain':True,'bindings':plan,'phase_id':'B3_fixed',
        'observed_utc':now,'observed_monotonic':mono,'clock_domain':budget.domain,'envelope_sha256':budget.envelope_sha256}
    validated=validate_budget_records(budget.envelope,events+[candidate],envelope_sha256=budget.envelope_sha256)
    assert validated['B3_fixed']['status']=='active' and budget.ledger.path.read_bytes()==before
    preview={'schema':'r7_recovery_admission_preview_v1','preview_only_not_admitted':True,'candidate':candidate,
        'validation_passed':True,'charged_predecessor_admissions':1,'maximum_remaining_admissions':4,'owner_ledger_unchanged':True}
    repair.atomic_json(repair.PREP/'admission_preview.json',preview)
    receipt={'schema':'r7_recovery_software_checks_v1','status':'pass','observed_utc':time.time(),
        'preparation':repair.reference(repair.PREP/'preparation.json'),
        'tcl_equivalence':repair.reference(repair.PREP/'tcl_equivalence.json'),
        'admission_preview':repair.reference(repair.PREP/'admission_preview.json'),
        'slots':list(repair.SLOTS),'maximum_remaining_admissions':4,'HME':'NOT_RUN','Random_C':'NOT_ADMITTED',
        'original_B3_started_utc':phase['started_utc'],'original_B3_deadline_utc':phase['original_deadline_utc'],
        'native_EDA_launches':0,'remote_calls':0,'owner_ledger_writes':0}
    repair.atomic_json(repair.PREP/'software_checks.json',receipt)
    print(json.dumps(receipt))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--evidence',action='store_true');parser.add_argument('--budget',action='store_true')
    args=parser.parse_args()
    if args.evidence:evidence()
    elif args.budget:budget_check()
    else:parser.error('Choose exactly one local check')
