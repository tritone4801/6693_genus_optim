"""Exact dispatch for the three fixed-cadpc owners; historical protocols stay frozen.

The planning JSON is never an executable budget. Conversion verifies the declared
scientific source bytes and produces a v3 envelope whose complete operational
shape is checked again by every budget consumer.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path, PurePosixPath

REPAIR = 'SHA256_ASAP7_UNBLOCK_CADPC_R5'
NATIVE = 'SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5'
RANDOM = 'GENUS_ASAP7_SHA256_RANDOM_V2_CADPC_R1'
PROTOCOLS = {REPAIR, NATIVE, RANDOM}
PLANNING_SOURCE = {'bytes': 7867, 'schema': 'sha256_asap7_cadpc_unblock_plan_v1',
    'sha256': '52b6fe8706b6a4cce115a895699e5e02f01bfe031739918ab3a22a43d2ad6613'}
LEGACY_RANDOM = 'GENUS_ASAP7_SHA256_RANDOM_V2'
RANDOM_PROTOCOLS = {LEGACY_RANDOM, RANDOM}
LEGACY_PUBLICATIONS = {'SHA256_ASAP7_ADVANCE_20261025_R3',
                       'SHA256_ASAP7_CONTINUE_20261025_R4', LEGACY_RANDOM}
SOURCE_CONTRACTS = {
    'baseline_contract': {'file': 'baseline_contract.json', 'bytes': 7225,
        'sha256': 'cef0d17336e6d4e1e3e43d70abba8214ba6c34ce44f125e95e9f2497ec8720b6',
        'source_schema': 'sha256_baseline_constraints_v3'},
    'proposal_precommit': {'file': 'random_proposals.lock.json', 'bytes': 18041,
        'sha256': 'e87810413a52b2f5a7bcaacddeff707dca1fad65fe0730361c8312ae1fafb022',
        'source_schema': 'precommitted_random_orders_v1', 'source_protocol_id': LEGACY_RANDOM}}

TRIAL = {'synthesis_cap_s': 1800, 'proof_cap_s': 900, 'complete_child_cap_s': 3000,
    'child_cleanup_reserve_s': 60, 'minimum_child_execution_allowance_s': 1200,
    'fixed_or_confirm_owner_reserve_s': 660, 'random_search_owner_reserve_s': 300,
    'fixed_or_confirm_min_owner_remaining_s': 1920, 'random_min_owner_remaining_s': 1560,
    'effective_child_cap_formula': 'min(3000, owner_remaining_s - owner_reserve_s)',
    'allowance_check': 'effective_child_cap_s - 60 >= 1200',
    'synthesis_and_proof_caps_are_subcaps_not_extra_time': True,
    'force_proof_when_completed_synthesis_can_be_fully_evaluated': True}
RESERVES = {'model_qualification_cleanup': 60, 'fixed_final_checks': 600,
    'fixed_cleanup': 60, 'search_final_and_cleanup': 300, 'confirmation_final_checks': 600,
    'confirmation_cleanup': 60, 'publication_conservative_tail': 300}

def is_random(protocol):
    return protocol in RANDOM_PROTOCOLS

def _phase(pid, role, cap, group, dependencies=(), operations=(), reserves=(), mutations=()):
    return dict(phase_id=pid, role=role, wall_cap_s=cap, budget_group=group,
        max_open_instances=1, depends_on=list(dependencies),
        dependency_semantics='controller_phase_terminal_not_scientific_pass',
        native_operations=[dict(operation_class=k, max_attempts=n, wall_cap_s=s) for k,n,s in operations],
        reserve_keys=list(reserves), remote_mutation_operations=list(mutations),
        native_success_gates='task_contract_and_current_science_and_fresh_resource_and_operation_identity',
        native_pending_in_any_managed_root_blocks_new_native=True)

def operational_envelope(protocol):
    if protocol not in PROTOCOLS:
        raise ValueError('Unknown fixed-cadpc execution protocol')
    if protocol == REPAIR:
        phases = [_phase('A_repair', 'software', 7200, 'A')]
        groups = [dict(group_id='A', phase_ids=['A_repair'], wall_cap_s=7200)]
        total, owner = 7200, 'A'
    elif protocol == NATIVE:
        phases = [
            _phase('B1_resources', 'resource_deployment', 1200, 'B1',
                   mutations=('workspace_bootstrap','bounded_deployment')),
            _phase('B2_model', 'model_qualification', 1800, 'B2', ('B1_resources',),
                   (('model_load_probe',2,300),('model_tiny_probe',1,600)), ('model_qualification_cleanup',)),
            _phase('B3_fixed', 'fixed_validation', 16200, 'B3', ('B2_model',),
                   (('fixed_sha_trial',5,3000),), ('fixed_final_checks','fixed_cleanup')),
            _phase('B4_publish', 'publication', 2400, 'B4', ('B1_resources','B2_model','B3_fixed'),
                   reserves=('publication_conservative_tail',))]
        groups = [dict(group_id=p['budget_group'], phase_ids=[p['phase_id']], wall_cap_s=p['wall_cap_s']) for p in phases]
        total, owner = 21600, 'B'
    else:
        phases = [_phase('R0_freeze','readiness',600,'readiness')]
        groups = [dict(group_id='readiness',phase_ids=['R0_freeze'],wall_cap_s=600)]
        previous = 'R0_freeze'
        for seed in (11,29,47):
            search, confirm, group = f'R{seed}_search', f'R{seed}_confirm', f'seed_{seed}'
            phases += [_phase(search,'search',5700,group,(previous,),
                       (('fresh_control_sha_trial',2,3000),('random_sha_trial',12,3000)),('search_final_and_cleanup',)),
                       _phase(confirm,'confirmation',3900,group,(search,),
                       (('confirmation_sha_trial',1,3000),),('confirmation_final_checks','confirmation_cleanup'))]
            groups.append(dict(group_id=group,phase_ids=[search,confirm],wall_cap_s=9600))
            previous=confirm
        phases.append(_phase('R9_publish','publication',2400,'publication',
                            tuple(p['phase_id'] for p in phases),reserves=('publication_conservative_tail',)))
        groups.append(dict(group_id='publication',phase_ids=['R9_publish'],wall_cap_s=2400))
        total, owner = 31800, 'C'
    return dict(schema='sha256_execution_budget_v3', protocol_id=protocol, owner_id=owner,
        search_enabled=protocol==RANDOM, total_wall_cap_s=total,
        clock='monotonic_owner_elapsed_including_active_edit_test_wait_transport_parse_cleanup',
        phases=phases, groups=groups, native_trial=deepcopy(TRIAL), reserve_by_role_s=deepcopy(RESERVES),
        source_contract_bindings=deepcopy(SOURCE_CONTRACTS), resource_profile='cadpc12_fixed_user',
        active_phase_concurrency=1, closed_phase_reopen=False, cross_phase_borrowing=False,
        automatic_retry_or_new_id_reset=False, native_attempts_include_failure_and_uncertain_admission=True,
        remote_mutation_class_is_not_EDA_permission=True, unknown_role_or_operation_class='reject',
        external_wait_policy='close_blocked_checkpoint_no_polling_loop',
        publication_reserve_is_inside_phase=True, tail_must_return_before_child_handoff=True,
        bootstrap_cap_s=120, deployment_code_cap_s=120,
        owner_admission_before_internal_readiness=True if protocol==RANDOM else False,
        maximum_publication_preseal_s=2100 if protocol!=REPAIR else None)

def validate_envelope(envelope):
    """Reject any changed operational value for a new protocol, not just its label."""
    expected=operational_envelope(envelope.get('protocol_id'))
    if set(envelope) != set(expected) | {'planning_source'}:
        raise ValueError('Fixed-cadpc envelope field set differs from exact conversion')
    for key,value in expected.items():
        if envelope.get(key)!=value:
            raise ValueError('Fixed-cadpc frozen envelope differs: '+key)
    source=envelope['planning_source']
    if source != PLANNING_SOURCE:
        raise ValueError('Exact planning-source byte binding required')
    return envelope

def validate_source_contracts(bindings):
    if bindings != SOURCE_CONTRACTS:
        raise ValueError('Immutable baseline/proposal source bindings differ')
    return deepcopy(bindings)

def repair_owner_charge(document):
    """Recompute A's charge from its archived same-boot monotonic return."""
    if (document.get('schema')!='r5_A_observed_clock_v1' or document.get('protocol')!=REPAIR
            or document.get('owner')!='A' or not isinstance(document.get('status'),str)
            or not document['status'] or document['status']=='active'
            or document.get('native_EDA_allowed') is not False or document.get('wall_cap_s')!=7200
            or not document.get('boot') or not document.get('birth')
            or not isinstance(document.get('pid'),int) or document['pid']<=0):
        raise ValueError('Actual terminal A owner clock return required')
    keys=('goal_observed_start_utc','started_utc','started_monotonic','prestart_measured_charge_s',
          'deadline_utc','deadline_monotonic','ended_utc','ended_monotonic','charged_s','unused_s')
    for key in keys:
        value=document.get(key)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
            raise ValueError('Nonfinite or missing A owner clock: '+key)
    pre=document['started_utc']-document['goal_observed_start_utc']
    elapsed=document['ended_monotonic']-document['started_monotonic']
    charge=pre+elapsed
    if pre<0 or elapsed<0 or charge>7200:
        raise ValueError('A actual elapsed cost exceeds its original owner')
    expected={'prestart_measured_charge_s':pre,'charged_s':charge,'unused_s':7200-charge,
        'deadline_utc':document['goal_observed_start_utc']+7200,
        'deadline_monotonic':document['started_monotonic']+7200-pre}
    if any(not math.isclose(document[k],v,rel_tol=0,abs_tol=1e-6) for k,v in expected.items()):
        raise ValueError('A reported cost/deadline differs from original observed clocks')
    return charge

def read_repair_owner_return(owner_root, reference):
    """The raw A return is a local, immutable dependency of each B/C owner."""
    if not isinstance(reference,dict) or not isinstance(reference.get('path'),str):
        raise ValueError('Bound archived A return dependency missing')
    relative=PurePosixPath(reference['path'])
    if relative.is_absolute() or '..' in relative.parts or '\\' in str(relative) or ':' in str(relative):
        raise ValueError('A return must use an owner-relative archived path')
    root=Path(owner_root).resolve();path=(root/str(relative)).resolve()
    if not path.is_relative_to(root) or path.stat().st_size>65536:
        raise ValueError('A return dependency is outside owner or oversized')
    raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    if digest!=reference.get('sha256') or len(raw)!=reference.get('bytes'):
        raise ValueError('Archived A return byte identity changed')
    return {'charged_s':repair_owner_charge(json.loads(raw)),'sha256':digest,'bytes':len(raw)},raw

def repair_cost_binding(owner_root, binding, *, expected=None):
    facts,raw=read_repair_owner_return(owner_root,binding.get('repair_owner_return'))
    if binding.get('protocol_id')==RANDOM and 'parent_repair_charged_s' not in binding:
        raise ValueError('C saved A cost binding missing')
    if 'parent_repair_charged_s' in binding and binding['parent_repair_charged_s']!=facts['charged_s']:
        raise ValueError('Saved A cost differs from archived observed return')
    if expected is not None and facts!=expected:
        raise ValueError('Child A return differs from independently replayed B source')
    return facts

def publication_tail(envelope):
    protocol=envelope.get('protocol_id')
    if protocol in PROTOCOLS:
        validate_envelope(envelope)
        if protocol==REPAIR:raise ValueError('A checkpoint is not a canonical publication owner')
        expected=300
    elif protocol in LEGACY_PUBLICATIONS:
        expected=120
    else:
        raise ValueError('No declared publication protocol')
    if envelope.get('reserve_by_role_s',{}).get('publication_conservative_tail')!=expected:
        raise ValueError('Publication tail differs from exact protocol')
    return expected

def convert_plan(plan_root, protocol):
    root=Path(plan_root); raw=(root/'config/plan_budget.json').read_bytes(); plan=json.loads(raw)
    if len(raw)!=PLANNING_SOURCE['bytes'] or hashlib.sha256(raw).hexdigest()!=PLANNING_SOURCE['sha256']:
        raise ValueError('Planning source differs from the exact authorized package')
    if plan.get('schema')!='sha256_asap7_cadpc_unblock_plan_v1':raise ValueError('Unknown planning schema')
    if plan.get('recommended_protocols')!={'repair':REPAIR,'native':NATIVE,'random':RANDOM}:
        raise ValueError('Planning protocols differ')
    owners={o['id']:o for o in plan['owners']}
    if set(owners)!={'A','B','C'} or [owners[x]['wall_cap_s'] for x in ('A','B','C')]!=[7200,21600,31800]:
        raise ValueError('Planning owner caps differ')
    if owners['A']['native_EDA_allowed'] is not False or owners['A']['full_ready_integration_max_attempts']!=1:
        raise ValueError('A native/integration scope differs')
    if [(p['id'],p['wall_cap_s']) for p in owners['B']['phases']]!=[
            ('B1_resources',1200),('B2_model',1800),('B3_fixed',16200),('B4_publish',2400)]:
        raise ValueError('B phase allocation differs')
    b1,b2,b3,b4=owners['B']['phases']
    if (b1['bootstrap_cap_s'],b1['deployment_code_cap_s'],b2['max_candidates'],b2['max_load_probes'],
        b2['load_cap_s'],b2['max_tiny_probes'],b2['tiny_cap_s'],b2['cleanup_reserve_s'],
        b3['max_full_trials'],b3['complete_trial_cap_s'],b3['owner_final_cleanup_reserve_s'],
        b4['tail_reserve_s'],b4['maximum_preseal_s']) != (120,120,1,2,300,1,600,60,5,3000,660,300,2100):
        raise ValueError('B native/publication limits differ')
    if b3['sequence']!=['MMM_1','MMM_2','MMM_3','HHH','HME'] or b3['extra_full_SHA_profile_run'] is not False:
        raise ValueError('Frozen fixed sequence differs')
    c=owners['C']; seed=c['per_seed']
    if (c['readiness_cap_s'],c['seeds'],seed['wall_cap_s'],seed['search_cap_s'],seed['confirmation_cap_s'],
        seed['max_random_attempts'],seed['max_confirmation_attempts'],c['publication_cap_s'],
        c['publication_tail_s'],c['R0_is_charged_inside_C'])!=(600,[11,29,47],9600,5700,3900,12,1,2400,300,True):
        raise ValueError('C allocation or admission order differs')
    if plan['fixed_environment']['host']!='cadpc12.ee.columbia.edu' or plan['fixed_environment']['uid']!=35234:
        raise ValueError('Fixed cadpc identity differs')
    for role, source in SOURCE_CONTRACTS.items():
        data=(root/'frozen'/source['file']).read_bytes()
        if len(data)!=source['bytes'] or hashlib.sha256(data).hexdigest()!=source['sha256']:
            raise ValueError('Immutable science/proposal bytes changed: '+role)
    result=operational_envelope(protocol)
    result['planning_source']={'schema':plan['schema'],'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    return validate_envelope(result)


def main(argv=None):
    """Small explicit conversion command; it neither opens an owner nor launches EDA."""
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--protocol',choices=sorted(PROTOCOLS),required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(argv)
    value=convert_plan(args.plan,args.protocol)
    data=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    if args.out.exists():raise FileExistsError('Use a new immutable envelope path')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('xb') as stream:stream.write(data)
    print(json.dumps({'protocol_id':args.protocol,'path':str(args.out),
        'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'owner_started':False}))


if __name__=='__main__':main()
