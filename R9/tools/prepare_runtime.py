"""Create a versioned R9 runtime from R8, without changing historical sources.

Development only: does not create an owner or contact an EDA host.
"""
from pathlib import Path
import hashlib
import json
import shutil
import argparse
from r9_config import PROTOCOL, POLICY_FILE, BUDGET_FILE, RECOVERY_LINEAGE, SEARCH_POLICY_FILE

ROOT = Path(__file__).resolve().parents[1]
R8 = ROOT.parent / 'R8'


def phase(name, role, seconds, group, depends=(), native=(), mutations=()):
    return dict(phase_id=name, role=role, wall_cap_s=seconds,
                budget_group=group, depends_on=list(depends), max_open_instances=1,
                native_operations=[dict(operation_class=k,max_attempts=n,wall_cap_s=s)
                                   for k,n,s in native],
                remote_mutation_operations=list(mutations), reserve_keys=[],
                native_pending_in_any_managed_root_blocks_new_native=True,
                dependency_semantics='controller_phase_terminal_not_scientific_pass',
                native_success_gates='content_proof_constraints_fresh_resources_operation_identity')


def build_envelope():
    old=json.loads((R8/'config/r8_budget.json').read_bytes())
    phases=[phase('Q_resources','resource_deployment',3600,'qualification',
                  mutations=('workspace_bootstrap','bounded_deployment')),
            phase('Q_proof','model_qualification',3600,'qualification',('Q_resources',),
                  (('r9_proof_fixture',2,900),)),
            phase('B','fixed_validation',5400,'baseline',('Q_proof',),
                  (('fixed_sha_trial',5,3000),)),
            phase('E','search',14400,'screen_and_refine',('B',),
                  (('random_sha_trial',18,3000),)),
            phase('C','confirmation',5400,'confirmation',('E',),
                  (('confirmation_sha_trial',4,3000),))]
    groups=[dict(group_id=g, phase_ids=ids,wall_cap_s=cap) for g,ids,cap in
            [('qualification',['Q_resources','Q_proof'],3600),('baseline',['B'],5400),
             ('screen_and_refine',['E'],14400),('confirmation',['C'],5400)]]
    value={k:old[k] for k in ('schema','native_trial','resource_profile',
             'active_phase_concurrency','closed_phase_reopen','cross_phase_borrowing',
             'automatic_retry_or_new_id_reset','native_attempts_include_failure_and_uncertain_admission',
             'bootstrap_cap_s','deployment_code_cap_s')}
    value.update(protocol_id=PROTOCOL,owner_id=('R9_2_EPOCH1' if PROTOCOL=='SHA256_ASAP7_R9_2_EPOCH1_20261029' else 'R9_1_EPOCH2'),total_wall_cap_s=28800,
                 phases=phases,groups=groups,reserve_by_role_s={},search_enabled=True,
                 owner_final_reserve_s=600,
                 clock='same_boot_monotonic_including_wait_transfer_parse_interphase',
                 source_contract_bindings={'execution_policy_sha256':hashlib.sha256(
                     POLICY_FILE.read_bytes()).hexdigest()},
                 q_fixtures={'positive':'original_identity','negative':'observable_public_output_bit_flip',
                             'predeclared':True,'optimization_candidates':False},
                 automatic_HME_diagnostic=False)
    if PROTOCOL=='SHA256_ASAP7_R9_2_EPOCH1_20261029':
        value['source_contract_bindings']['search_policy_sha256']=hashlib.sha256(SEARCH_POLICY_FILE.read_bytes()).hexdigest()
    if PROTOCOL=='SHA256_ASAP7_R9_1_EPOCH2_20261028':
        lineage=json.loads(RECOVERY_LINEAGE.read_bytes())
        fields=('original_started_at','original_started_monotonic','owner_deadline','owner_deadline_monotonic',
                'qualification_deadline','qualification_deadline_monotonic','boot_id','prior_qualification_attempts',
                'replacement_qualification_attempt_cap','total_qualification_attempt_cap','full_trial_caps')
        value['recovery_clock']={'schema':'r9_1_recovery_clock_v1',**{k:lineage[k] for k in fields}}
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--envelope-only',action='store_true',help='Create the new epoch budget without replacing runtime')
    args=parser.parse_args()
    if args.envelope_only:
        if BUDGET_FILE.exists():raise SystemExit('Budget already exists; no overwrite or reset')
        envelope=(json.dumps(build_envelope(),indent=2,sort_keys=True)+'\n').encode()
        BUDGET_FILE.write_bytes(envelope)
        print(json.dumps({'budget':str(BUDGET_FILE),'sha256':hashlib.sha256(envelope).hexdigest()}));return
    if PROTOCOL=='SHA256_ASAP7_R9_1_EPOCH2_20261028':
        raise SystemExit('Epoch2 runtime is the reviewed versioned source; regeneration from R8 is forbidden. Use --envelope-only before freeze.')
    runtime=ROOT/'runtime'
    if runtime.exists():
        raise SystemExit('Runtime already exists. Changes require explicit edits; no overwrite.')
    envelope=(json.dumps(build_envelope(),indent=2,sort_keys=True)+'\n').encode()
    digest=hashlib.sha256(envelope).hexdigest()
    shutil.copytree(R8/'src/genus_random',runtime/'src/genus_random',
                    ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    (runtime/'tools').mkdir(parents=True)
    shutil.copy2(R8/'tools/remote_operation.py',runtime/'tools/remote_operation.py')
    # Explicit R9-only registration; old policies, checks and limits stay intact.
    base=runtime/'src/genus_random'
    p=base/'native_admission.py'; s=p.read_text()
    s=s.replace('FIXED_OWNER_POLICIES = {',
                'FIXED_OWNER_POLICIES = {\n    '+repr(PROTOCOL)+': '+repr(digest)+',',1)
    s=s.replace("{'synthesis','proof','input_deployment'}", "{'synthesis','proof','r9_trial','input_deployment'}")
    s=s.replace("'resource_observation':25}", "'resource_observation':25,'r9_trial':3000,'r9_proof_fixture':900}")
    s=s.replace("expected_kind = 'proof' if kind == 'proof' else 'synthesis'",
                "expected_kind = 'trial' if kind == 'r9_trial' else 'proof' if kind == 'proof' else 'synthesis'")
    s=s.replace("{'synthesis', 'proof'}", "{'synthesis', 'proof', 'r9_trial'}")
    s=s.replace("{'synthesis','proof','model_load_probe','model_tiny_probe'}",
                "{'synthesis','proof','r9_trial','r9_proof_fixture','model_load_probe','model_tiny_probe'}")
    # New operation classes are valid only for the newly registered protocol.
    s=s.replace("kind = context.get('operation_class')\n    phase =",
                "kind = context.get('operation_class')\n    if kind in {'r9_trial','r9_proof_fixture'} and context['owner_protocol_id'] != "+repr(PROTOCOL)+":\n        raise AdmissionDenied('R9 operation requires the exact R9 policy')\n    phase =",1)
    p.write_text(s,newline='\n')
    for name in ('resource_sampler.py','resource_gate.py'):
        p=base/name; s=p.read_text().replace('FIXED_PROTOCOLS = {',
                 'FIXED_PROTOCOLS = {'+repr(PROTOCOL)+', ',1); p.write_text(s,newline='\n')
    p=base/'closure_budget.py'; s=p.read_text().replace('NATIVE_ROLES = {',
        "NATIVE_ROLES = {'r9_proof_fixture': 'model_qualification', ",1); p.write_text(s,newline='\n')
    p=base/'remote.py';s=p.read_text()
    anchor="                    operation_class = json.loads(input_text_files['job.json']).get('kind')"
    if anchor not in s:raise ValueError('RemoteRunner job dispatch template changed')
    s=s.replace(anchor,anchor+"\n                    if self.admission_context.get('owner_protocol_id') == "+repr(PROTOCOL)+":\n                        operation_class = {'trial': 'r9_trial', 'qualification': 'r9_proof_fixture'}.get(operation_class, operation_class)",1)
    p.write_text(s,newline='\n')
    BUDGET_FILE.write_bytes(envelope)
    print(json.dumps({'runtime':str(runtime),'protocol':PROTOCOL,'budget_sha256':digest,
                      'owner_started':False,'native_launched':False}))


if __name__=='__main__': main()
