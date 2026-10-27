"""Conditional ready fixture; no native/SSH launch and no real RC qualification claim.

Actual archived RTL/metrics/LEC parsers run without mocks. Only model/resource
premises below are explicitly synthetic local native-format evidence.
"""
from tests.fixture_paths import TASKPACK
from datetime import datetime, timezone
import copy
import json
from pathlib import Path
import shutil
import time

from genus_random.advance_evidence import ref,sha
from genus_random.ledger import atomic_json,digest
from genus_random import native_admission as admission,resource_gate
from tests import test_advance_delivery as delivery
from tests.parent_scope_dependencies import materialize_scope
from tests.parent_raw_science_fixture import build_parent_raw_fixture
from tests.model_equivalence_fixture import build_equivalence_witness
from tests import resource_v3_support as resource_fixture
from genus_random.cadpc_protocol import NATIVE as CADPC_NATIVE, RANDOM as CADPC_RANDOM, SOURCE_CONTRACTS


def _fixed_context(ctx,budget,phase_id):
    """Synthetic fixed-user facts only; no claim about the local fixture UID."""
    raw=budget.envelope_path.read_text(); phase=budget.active(phase_id)
    ctx.update(resource_profile='cadpc12_fixed_user',uid=35234,
        mount_namespace={'fixed_host_profile':'cadpc12_fixed_user','namespace_attestation':'not_required'},
        owner_protocol_id=budget.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=budget.envelope_sha256,owner_envelope_sha256=budget.envelope_sha256,
        owner_phase_id=phase_id,owner_role=budget.spec(phase_id)['role'],owner_phase_start=phase['started_utc'],
        owner_deadline_utc=phase['original_deadline_utc'])
    for value in (ctx['shared_lock'],ctx.get('workspace_lock'),ctx.get('workspace_identity'),
                  ctx['workspace_authority'],ctx['workspace_authority'].get('parent_identity')):
        if value is not None:value['uid']=35234
    return ctx


def build_ready_fixture(parent_root,*,protocol=None,persistent_root=None):
    case=delivery.AdvanceDeliveryTests();case.prepare_model=True;case.protocol=protocol
    case.persistent_root=persistent_root;case.setUp()
    cadpc=protocol==CADPC_NATIVE
    model_phase='B2_model' if cadpc else 'P3_model'
    root,repair=case.root,case.repair
    ancestor=repair/'conditional_ancestor'
    restored=materialize_scope(parent_root,ancestor)
    raw=build_parent_raw_fixture(root,ancestor)
    context=json.loads((root/'science_context.json').read_text())
    if cadpc:
        context.update(protocol_id=CADPC_NATIVE,source_contract_bindings=copy.deepcopy(SOURCE_CONTRACTS))
        context['fixed_policy_contract']=ref(ancestor/'experiment.lock.json',root)
    context['path_mappings'].update(restored['path_mappings'])
    baseline=repair/'taskpack/config/baseline_contract.json'
    baseline.write_bytes((TASKPACK/'config/baseline_contract.json').read_bytes())
    context['baseline_contract']=ref(baseline,root)
    physical=json.loads((root/'physical.json').read_text());qfile=repair/'technology.json'
    physical['qualification']=ref(qfile,root)  # refreshed after native-format model premise below
    support=repair/'synthetic_model_support.txt';support.write_text('SOFTWARE CONDITIONAL MODEL PREMISE ONLY. Historical RC is unresolved. No EDA executed.\n')
    script=repair/'synthetic_model_export.tcl';script.write_text('# explicit software fixture only; never launched\n')
    support_ref=ref(support,root)
    columns=('lef_layer','qrc_layer','role','direction','width_um','pitch_um','scale','resistance_ohm_per_square','capacitance_F_per_um','participates','exclusion_reason')
    layers=[dict(zip(columns,('M1','M1','routing','horizontal','0.1','0.2','1','1','1e-16','true','')))]
    scalars={'tool_build':'21.16-s062_1','model_id':physical['model_id'],'time_unit_s':'1e-12','capacitance_unit_F':'1e-15','length_unit_um':'1','rc_model':'SOFTWARE_CONDITIONAL_MODEL'}
    plan={'schema':'sha256_model_qualification_plan_v3','route':'documented_matched_collateral','model_id':physical['model_id'],
          'tool_build':scalars['tool_build'],'supported_sources':[support_ref],'inputs':physical['inputs'],'native_script':ref(script,root),
          'supported_semantics':{k:{'meaning':'Explicit conditional software premise; not historical physical qualification','source':support_ref} for k in
                ('mapping_grammar','unmatched_LISD','unmatched_Pad','layer_order','geometry_scale','rc_units')},
          'scalars':scalars,'layers':layers,'warning_dispositions':{}}
    atomic_json(repair/'model_plan.json',plan);plan_ref=ref(repair/'model_plan.json',root)
    resource_folder=repair/'resource_fixture';resource_folder.mkdir()
    _,ctx=resource_fixture.setup(resource_folder)
    budget=case.model_budget;phase=budget.active(model_phase)
    if cadpc:_fixed_context(ctx,budget,model_phase)
    ctx.update(owner_phase_start=phase['started_utc'],owner_deadline_utc=phase['original_deadline_utc'],
               owner_envelope_sha256=budget.envelope_sha256,model_id=physical['model_id'])
    probes=[];resource_document=None
    for i,kind in enumerate(('model_load_probe','model_tiny_probe')):
        op='conditional_model_'+str(i);directory=repair/op;directory.mkdir()
        native_start=case.model_clock[0];admitted=budget.admit_native(model_phase,kind,op,30,bindings={'model_id':physical['model_id'],'plan_sha256':plan_ref['sha256']})
        request=admission.bind_request({'operation_id':op,'argv':['/not/executed/SOFTWARE_FIXTURE'],
            'input_text_files':{'probe.tcl':script.read_text()},'input_refs':plan['inputs']+[plan['native_script']],
            'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':30,'deadline_utc':admitted['effective_deadline_utc']},ctx,kind)
        expected=admission.validate_request(request)
        facts=resource_fixture.facts(request['resource_admission']['context'])
        decision=resource_gate.evaluate(ctx['policy'],facts,request['resource_admission']['context'],expected_context=expected)
        if not decision['admitted']:raise ValueError('Conditional resource fixture malformed: '+repr(decision['reason_codes']))
        iso=lambda n:datetime.fromtimestamp(n,timezone.utc).isoformat()
        state={'status':'complete','operation_id':op,'boot_id':'CONDITIONAL_NATIVE_FORMAT_ONLY','manager_pid':90000+i,'manager_birth':str(i+1),
               'native_process':{'pid':91000+i,'birth':str(i+1)},'started_utc':iso(native_start),'ended_utc':iso(native_start+1),
               'returncode':0,'remaining_owned_after_termination':[],'argv':request['argv']}
        execution={'operation_id':op,'terminal':True,'execution_status':'completed','exit_code':0,'started':True,
                   'accepted_before_deadline':True,'remaining_owned':[],'argv':request['argv'],'native_state':state}
        for name,value in (('state',state),('request',request),('execution',execution),('decision',decision),('expected_context',expected)):
            atomic_json(directory/(name+'.json'),value)
        (directory/'policy.json').write_bytes(ctx['policy_source_utf8'].encode())
        (directory/'native.log').write_text('SOFTWARE CONDITIONAL MODEL FORMAT ONLY\n21.16-s062_1\nMODEL_EXPORT_COMPLETE\n')
        (directory/'scalars.tsv').write_text('name\tvalue\n'+''.join(k+'\t'+v+'\n' for k,v in scalars.items()))
        (directory/'layers.tsv').write_text('\t'.join(columns)+'\n'+'\t'.join(layers[0][k] for k in columns)+'\n')
        probes.append({'kind':kind,**{key:ref(directory/name,root) for key,name in
                      (('execution','execution.json'),('state','state.json'),('request','request.json'),('native_log','native.log'),('scalars','scalars.tsv'),('layers','layers.tsv'))}})
        case.model_clock[0]+=1;case.model_monotonic[0]+=1
        budget.record(model_phase,{'event':'native_terminal','operation_id':op,'terminal':True,'native_executed':True,'native_elapsed_s':1,'cpu_user_plus_system_s':0})
        resource_document={'schema':'sha256_resource_assessment_v3','request':request,
                           **{name:ref(directory/(name+'.json'),root) for name in ('decision','expected_context','policy')}}
    ledger=repair/'ledger.jsonl';prefix=ledger.read_bytes()
    obligations=json.loads((root/'obligations.json').read_text())
    witness=build_equivalence_witness(root,plan_ref,probes,obligations['MMM']+[obligations['HHH'],obligations['HME']],path_mappings=context['path_mappings'])
    obligations['model_equivalence_evidence']=witness
    atomic_json(root/'obligations.json',obligations)
    sequence=json.loads((root/'sequence.json').read_text())
    sequence['equivalent_obligations']=ref(root/'obligations.json',root)
    atomic_json(root/'sequence.json',sequence);context['plan_lock']=ref(root/'sequence.json',root)
    qualification={'schema':'sha256_model_qualification_v3','status':'qualified_equivalent','physical_status':'qualified_equivalent',
                   'model_id':physical['model_id'],'input_set_sha256':json.loads((root/'synthetic_model_qualification.json').read_text())['input_set_sha256'],
                   'plan':plan_ref,'probes':probes,'equivalence_obligations':witness,
                   'owner':{'envelope':ref(repair/'envelope.json',root),'phase_id':model_phase,'ledger_prefix':{'path':ledger.relative_to(root).as_posix(),'bytes':len(prefix),'sha256':sha(ledger)}},
                   'scope':'Native-format parser fixture; see bound independent fixture provenance'}
    atomic_json(repair/'FIXTURE_PROVENANCE.json',{'software_fixture_only':True,'actual_historical_technology_status':'unresolved',
        'scope':'Only conditional software parser/integration testing; no SSH, EDA or real model qualification'})
    atomic_json(qfile,qualification)
    provenance=json.loads((repair/'FIXTURE_PROVENANCE.json').read_text());provenance['model_qualification']=ref(qfile,root)
    atomic_json(repair/'FIXTURE_PROVENANCE.json',provenance)
    physical['qualification']=ref(qfile,root);atomic_json(root/'physical.json',physical)
    context['physical_contract']=ref(root/'physical.json',root);atomic_json(root/'science_context.json',context)
    atomic_json(repair/'resource.json',resource_document)
    atomic_json(repair/'fixed.json',{'status':'complete','obligations':ref(root/'obligations.json',root),
                                   'sequence':ref(root/'sequence.json',root),'receipts':[],'software_fixture_only':True})
    budget.finish(model_phase,'fixture_model_premise')
    fixed_phase='B3_fixed' if cadpc else 'P4_fixed'
    budget.start(fixed_phase);case.model_clock[0]+=1;case.model_monotonic[0]+=1;budget.finish(fixed_phase,'fixture_equivalent_obligations')
    budget.start('B4_publish' if cadpc else 'P5_publish')
    case.science_context=root/'science_context.json';case.ancestor=ancestor
    case.resource_context=ctx
    return case


def add_readiness_claims(case):
    """Freeze the finite current evidence closure, never a future commit hash."""
    root,repair=case.root,case.repair
    from genus_random.bounded_workspace import bundle_sha256
    ctx=case.resource_context
    file=ref(root/'tools/remote_operation.py',root)
    manifest={'operation_id':'CONDITIONAL_DEPLOYMENT_FORMAT','files':[{'path':'tools/remote_operation.py','sha256':file['sha256'],'bytes':file['bytes']}]}
    manifest['bundle_sha256']=bundle_sha256(manifest)
    locks={r['path']:r for r in [ctx['shared_lock'],ctx['workspace_lock']]}
    lock={'result':'passed','before':locks,'after':locks,'while_held':{'acquired':False},'after_release':{'acquired':True},
          'production_source_sha256':ctx['admission_implementation_sha256'],'new_inodes':0,'content_writes':0,'native_EDA_launches':0}
    receipt={'status':'complete','operation_id':manifest['operation_id'],'canonical_root':ctx['canonical_root'],
             'bundle_sha256':manifest['bundle_sha256'],'files':{'tools/remote_operation.py':{'sha256':file['sha256'],'bytes':file['bytes']}},
             'workspace_identity':ctx['workspace_identity']}
    for name,value in (('deployment_context',ctx),('deployment_manifest',manifest),('deployment_receipt',receipt),('deployment_lock',lock)):
        atomic_json(repair/(name+'.json'),value)
    physical=json.loads((root/'physical.json').read_text())
    deploy={'schema':'sha256_deployment_evidence_v3','model_id':physical['model_id'],'software_fixture_only':True,
            **{key:ref(repair/(name+'.json'),root) for key,name in (('context','deployment_context'),('manifest','deployment_manifest'),('receipt','deployment_receipt'),('lock_probe','deployment_lock'))},
            'worker_inputs':physical['inputs']}
    atomic_json(repair/'deployment.json',deploy)
    proposal=repair/'taskpack/config/random_proposals.lock.json'
    proposal.write_bytes((TASKPACK/'config/random_proposals.lock.json').read_bytes())
    atomic_json(repair/'proposal_precommit.json',{'event':'proposal_precommitted','proposal_sha256':sha(proposal),'observed_utc':time.time()})
    atomic_json(repair/'readiness_plan.json',{'model_id':physical['model_id'],'frozen_inputs':[ref(root/'sequence.json',root)],
        'proposal_lock':ref(proposal,root),'proposal_precommit_event':ref(repair/'proposal_precommit.json',root),'software_fixture_only':True})
    atomic_json(repair/'readiness_budget.json',{'envelope':ref(repair/'envelope.json',root),'scientific_ledger':ref(repair/'ledger.jsonl',root)})
    paths=set()
    for directory in ('src','tools','config','flow','vendor','tests','synthetic_effective_model',repair.relative_to(root).as_posix()):
        for path in (root/directory).rglob('*'):
            if path.is_file() and path.name!='publication_ledger.jsonl' and not path.name.endswith('.lock') and not any(p.startswith('.') or p=='__pycache__' for p in path.relative_to(root).parts):paths.add(path)
    paths.update(root/name for name in ('physical.json','science_context.json','sequence.json','obligations.json','functional.json','equivalence_source.json','instrumentation_source.json'))
    dependencies=[]
    for i,path in enumerate(sorted(paths)):
        if not path.is_file():continue
        row=ref(path,root);dependencies.append({'id':'d%04d'%i,**row,'original_path':str(path)})
    keys=[r['id'] for r in dependencies]
    claims={key:list(keys) for key in ('task_contract','model','fixed','functional','budget','deployment','plan','resource')}
    base={'schema':'sha256_readiness_claims_v3','required_claim_ids':list(claims),'dependencies':dependencies,'claims':claims,
          'science_context':ref(root/'science_context.json',root),'model':ref(repair/'technology.json',root),
          'fixed':ref(repair/'fixed.json',root),'software':ref(repair/'software.json',root),'deployment':ref(repair/'deployment.json',root),
          'plan':ref(repair/'readiness_plan.json',root),'budget':ref(repair/'readiness_budget.json',root),
          'fresh_resource_scope':{'policy_sha256':ctx['policy_sha256'],'implementation_sha256':ctx['implementation_sha256']}}
    path=repair/'readiness_claims_base.json';atomic_json(path,base)
    return path,base


def start_readiness_owner(case,result,base_path,base,*,name='R0_positive',mutation=None):
    """Actual local v3 owner and pure synthetic fresh facts; never SSH/EDA."""
    from genus_random.closure_budget import ClosureBudget
    from genus_random.advance_export import budget_report
    requested={**copy.deepcopy(base),'parent_claim_set_sha256':sha(base_path)}
    if mutation:mutation(requested)
    folder=case.root/name;folder.mkdir();claims=folder/'claims.json';atomic_json(claims,requested)
    cadpc=getattr(case,'protocol',None)==CADPC_NATIVE
    policy=delivery.ROOT/'config/cadpc_r5/random_budget.json' if cadpc else TASKPACK/'config/random_budget.json'
    (folder/'envelope.json').write_bytes(policy.read_bytes())
    budget_info=budget_report(case.repair/'envelope.json',case.repair/'ledger.jsonl',case.repair/'publication_ledger.jsonl')
    binding={'schema':'execution_binding_v3','protocol_id':CADPC_RANDOM if cadpc else 'GENUS_ASAP7_SHA256_RANDOM_V2',
        'required_claims':ref(claims,folder),'aggregate_wall_cap_s':60600 if cadpc else 53100,
        'parent_publisher_call_id':'CONDITIONAL_SOFTWARE_RETURN_CALL'}
    if cadpc:
        from genus_random.cadpc_protocol import read_repair_owner_return
        parent_binding=json.loads((case.repair/'binding.json').read_text())
        a_facts,a_raw=read_repair_owner_return(case.repair,parent_binding['repair_owner_return'])
        (folder/'parent_A_return.json').write_bytes(a_raw)
        binding.update(parent_native_charged_s=budget_info['charged_s'],parent_repair_charged_s=a_facts['charged_s'],
                       repair_owner_return=ref(folder/'parent_A_return.json',folder),
                       source_contract_bindings=copy.deepcopy(SOURCE_CONTRACTS),software_fixture_only=True)
    else:binding['parent_R3_charged_s']=budget_info['charged_s']
    atomic_json(folder/'binding.json',binding)
    budget=ClosureBudget(folder);phase=budget.start('R0_freeze')
    budget.record('R0_freeze',{'event':'parent_handoff_artifacts_observed','parent_return_call_id':'CONDITIONAL_SOFTWARE_RETURN_CALL',
        'references':{key:{'path':result[key],'sha256':sha(result[key]),'bytes':Path(result[key]).stat().st_size} for key in ('transport','transport_commit','exchange')}})
    observe=folder/'synthetic_resource';observe.mkdir();_,ctx=resource_fixture.setup(observe)
    if cadpc:_fixed_context(ctx,budget,'R0_freeze')
    raw=policy.read_text();ctx.update(owner_protocol_id=budget.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
        owner_budget_policy_sha256=budget.envelope_sha256,owner_phase_id='R0_freeze',owner_role='readiness',
        owner_phase_start=phase['started_utc'],owner_deadline_utc=phase['original_deadline_utc'],owner_envelope_sha256=budget.envelope_sha256,
        owner_checked_utc=time.time(),operation_class='resource_observation')
    request=admission.bind_request({'operation_id':'CONDITIONAL_R0_RESOURCE','argv':[],'input_text_files':{},
        'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':25,'deadline_utc':time.time()+25},ctx,'resource_observation')
    expected=admission.validate_request(request);facts=resource_fixture.facts(request['resource_admission']['context'])
    decision=resource_gate.evaluate(ctx['policy'],facts,request['resource_admission']['context'],expected_context=expected)
    if not decision['admitted']:raise ValueError('Conditional R0 facts malformed: '+repr(decision['reason_codes']))
    for key,value in (('decision',decision),('expected_context',expected)):atomic_json(folder/(key+'.json'),value)
    (folder/'policy.json').write_bytes(ctx['policy_source_utf8'].encode())
    observed={'schema':'resource_readiness_observation_v3','owner_phase_id':'R0_freeze','request':request,
        **{key:ref(folder/(key+'.json'),folder) for key in ('decision','expected_context','policy')}}
    atomic_json(folder/'fresh.json',observed)
    budget.record('R0_freeze',{'event':'readiness_fresh_resource_observed','receipt':ref(folder/'fresh.json',folder)})
    return budget,claims
