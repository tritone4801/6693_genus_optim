"""Synchronous publisher return -> budgeted R0 -> live Random V2 capability.

No saved JSON, status flag or caller assertion can create a live capability.
Artifact consumers may inspect the child observation; execution additionally
requires the actual publisher/readiness calls in this coordinator process.
"""
from pathlib import Path, PurePosixPath
import copy
import hashlib
import json
import os
import sys
import time
import uuid

from .closure_budget import ClosureBudget, V3, clock_domain
from .ledger import atomic_json, canonical_json
from .cadpc_protocol import (RANDOM as CADPC_RANDOM, NATIVE as CADPC_NATIVE, is_random,
    validate_envelope, read_repair_owner_return)
from .deadlines import check_deadline, deadline_scope

_RETURNS = {}
_READY = {}

class _PublisherReturn:
    __slots__ = ('__weakref__',)

class _ReadyChild:
    __slots__ = ('__weakref__',)

def _process():
    domain=clock_domain()
    birth=None
    if os.name!='nt':
        text=Path('/proc/self/stat').read_text()
        birth=text.rsplit(')',1)[1].split()[19]
    return {'pid':os.getpid(),'birth':birth,'clock_domain':domain}

def _digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            check_deadline();h.update(chunk)
    return h.hexdigest()

def _reference(path):
    path=Path(path).resolve()
    return {'path':str(path),'sha256':_digest(path),'bytes':path.stat().st_size}

def _return(capability):
    row=_RETURNS.get(capability) if isinstance(capability,_PublisherReturn) else None
    if row is None or row['process']!=_process():
        raise ValueError('Actual in-process publisher return capability required')
    return row

def invoke_publisher(publisher, *, operation_id, **kwargs):
    """Call/await a synchronous publisher; only observed successful return is kept."""
    if not callable(publisher) or not isinstance(operation_id,str) or not operation_id:
        raise ValueError('Publisher callable and operation identity required')
    if any(row['operation_id']==operation_id for row in _RETURNS.values()):
        raise ValueError('Publisher operation already observed; no repeat handoff')
    call_id=uuid.uuid4().hex
    started_utc,started_mono=time.time(),time.monotonic()
    result=publisher(**kwargs)  # this call must actually return before R0 exists
    returned_utc,returned_mono=time.time(),time.monotonic()
    if not isinstance(result,dict) or result.get('status')!='published':
        raise ValueError('Publisher did not return a successful publication result')
    snapshot=json.loads(canonical_json(result))
    capability=_PublisherReturn()
    _RETURNS[capability]={'operation_id':operation_id,'call_id':call_id,
        'process':_process(),'call_started_utc':started_utc,'call_started_monotonic':started_mono,
        'observed_return_utc':returned_utc,'observed_return_monotonic':returned_mono,
        'actual_return_kind':'synchronous_function_return','actual_result':snapshot,
        'actual_result_sha256':hashlib.sha256(canonical_json(snapshot).encode()).hexdigest(),
        'child_started':False}
    return capability

def publisher_result(capability):
    return copy.deepcopy(_return(capability)['actual_result'])

def _readiness_subprocess(**kwargs):
    """Fresh interpreter, public CLI, same R0 deadline and owned cleanup."""
    from .process import run_owned
    budget=ClosureBudget(Path(kwargs['owner_envelope']).parent)
    phase=budget.active(kwargs['owner_phase'])
    remaining=budget.remaining(kwargs['owner_phase'])
    command=[sys.executable,'-m','genus_random','audit-export',
        '--bundle',str(kwargs['bundle']),'--input-format','exchange','--scope','readiness','--offline',
        '--required-claims',str(kwargs['required_claims']),'--owner-envelope',str(kwargs['owner_envelope']),
        '--owner-phase',kwargs['owner_phase'],'--technology-root',str(kwargs['technology_root']),
        '--out',str(kwargs['out'])]
    execution_dir=budget.root/'readiness_process'
    execution=run_owned(command,cwd=budget.root,phase_deadline=min(phase['original_deadline_utc'],time.time()+remaining),
        stage_cap_s=remaining,cores=2,lock_path=budget.root/'.readiness_process.lock',
        output_dir=execution_dir,cleanup_s=60,
        env={'PYTHONPATH':str(Path(__file__).resolve().parents[1]),'PYTHONUTF8':'1','PYTHONDONTWRITEBYTECODE':'1'})
    # This is controller parsing work; the subprocess performs zero SSH/EDA.
    budget.record('R0_freeze',dict(event='independent_readiness_process_return_observed',
        execution=_reference(execution_dir/'execution.json'),command=command,
        actual_exit_code=execution.get('exit_code'),remaining_owned=execution.get('remaining_owned'),
        actual_return_utc=time.time(),native_EDA_launches=0))
    if execution.get('exit_code')!=0 or execution.get('execution_status')!='completed' or execution.get('remaining_owned')!=[]:
        raise ValueError('Independent readiness process did not complete successfully')
    result=json.loads((Path(kwargs['out'])/'audit.json').read_text())
    result['audit_path']=str(Path(kwargs['out'])/'audit.json')
    return result

def start_child_readiness(capability, *, child_root, frozen_envelope, frozen_binding,
                          required_claims, technology_root,
                          authorized, fresh_resource_check=None, project_root=None, child_inputs=()):
    """Open R0 immediately after return, debit initialization, then independently check.

    frozen_binding contains task/proposal/model/plan identities selected before
    execution. Exact parent transport identities and charge are added from the
    observed publisher result/closed owner, never from a caller returned flag.
    A blocked parent returns None without creating a speculative child ledger.
    """
    observed=_return(capability)
    if observed['child_started']:
        raise ValueError('Publisher already handed off; R0 cannot reopen')
    result=observed['actual_result']
    if authorized is not True:
        raise ValueError('Executing user authorization required for conditional child')
    if result.get('readiness_eligible') is not True:
        return None
    deadline=result.get('tail_deadline_utc')
    if isinstance(deadline,bool) or not isinstance(deadline,(int,float)) or observed['observed_return_utc']>deadline:
        raise ValueError('Parent publisher returned after or without its tail deadline')
    owner=result.get('publication_owner',{})
    parent=ClosureBudget(owner['repair_root'])
    phases=parent.phases()
    if not phases or any(p['status']=='active' for p in phases.values()) or phases.get(owner.get('phase_id'),{}).get('status')!='sealed_for_publication':
        raise ValueError('Parent phase is still open or has no sealed publication')
    pending={r['operation_id'] for r in parent.events() if r.get('event') in ('native_admitted','mutation_admitted')}
    pending-={r['operation_id'] for r in parent.events() if r.get('event') in ('native_terminal','mutation_terminal') and r.get('terminal') is True}
    if pending:
        raise ValueError('Parent has unresolved owned operations')
    raw=Path(frozen_envelope).read_bytes(); envelope=json.loads(raw)
    if envelope.get('schema')!=V3 or not is_random(envelope.get('protocol_id')):
        raise ValueError('Exact separate Random V2 budget required')
    cadpc=envelope['protocol_id']==CADPC_RANDOM
    if cadpc:
        validate_envelope(envelope)
        if parent.envelope['protocol_id']!=CADPC_NATIVE:
            raise ValueError('Fixed-cadpc Random requires its exact B native publisher')
    if not parent.binding_sha256:
        raise ValueError('Frozen parent task and child budget binding required')
    parent_binding=json.loads(parent.binding_path.read_text())
    if parent_binding.get('child_budget_policy',{}).get('sha256')!=hashlib.sha256(raw).hexdigest():
        raise ValueError('Child envelope differs from parent-frozen task budget')
    for key in ('task_contract','proposal_precommit'):
        if not parent_binding.get(key,{}).get('sha256') or frozen_binding.get(key,{}).get('sha256')!=parent_binding[key]['sha256']:
            raise ValueError('Child lost frozen parent '+key+' identity')
    if cadpc:
        a_facts,a_raw=read_repair_owner_return(parent.root,parent_binding.get('repair_owner_return'))
    child=Path(child_root).resolve()
    project=Path(project_root).resolve() if project_root is not None else child
    if not child.is_relative_to(project):
        raise ValueError('Child budget must be inside its new project root')
    if project.exists():
        raise ValueError('New immutable child project root required')
    if child.exists():
        raise ValueError('New immutable child root required')
    if not project.parent.is_dir():
        raise ValueError('Existing controller project parent required')
    project.mkdir()
    if child!=project:child.mkdir(parents=True)
    (child/'envelope.json').write_bytes(raw)
    binding=copy.deepcopy(frozen_binding)
    # These are source bindings, not an imported qualification token. Their
    # actual bytes and semantics are checked after the R0 timer is active.
    binding.update(schema='execution_binding_v3',protocol_id=envelope['protocol_id'],
        aggregate_wall_cap_s=60600 if cadpc else 53100,
        parent_publisher_call_id=observed['call_id'],parent_publication_owner=owner,
        child_project_root=str(project),child_input_bindings=list(child_inputs),
        required_claims={'path':str(Path(required_claims).resolve()),'sha256':_digest(required_claims)},
        parent_delivery_paths={key:result[key] for key in ('transport','transport_commit','exchange')})
    if cadpc:
        with (child/'parent_A_return.json').open('xb') as stream:stream.write(a_raw)
        a_return={'path':'parent_A_return.json','sha256':a_facts['sha256'],'bytes':len(a_raw)}
        binding.update(parent_native_charged_s=sum(p['charged_s'] for p in phases.values()),
                       parent_repair_charged_s=a_facts['charged_s'],repair_owner_return=a_return,
                       source_contract_bindings=envelope['source_contract_bindings'])
    else:
        binding['parent_R3_charged_s']=sum(p['charged_s'] for p in phases.values())
    atomic_json(child/'binding.json',binding)
    budget=ClosureBudget(child)
    budget.start('R0_freeze',prestart_observed_utc=observed['observed_return_utc'])
    observed['child_started']=True
    record={k:copy.deepcopy(v) for k,v in observed.items() if k!='child_started'}
    record.update(event='parent_publisher_return_observed',parent_tail_deadline_utc=deadline,
        parent_protocol_id=parent.envelope['protocol_id'])
    budget.record('R0_freeze',record)
    try:
        references={key:_reference(result[key]) for key in ('transport','transport_commit','exchange')}
        budget.active('R0_freeze')
        commit=json.loads(Path(result['transport_commit']).read_text())
        if commit.get('transport',{}).get('sha256')!=references['transport']['sha256']:
            raise ValueError('New R3 commit does not bind exact transport')
        if commit.get('tail_deadline_utc')!=deadline:
            raise ValueError('Parent return and commit deadline differ')
        budget.record('R0_freeze',dict(event='parent_handoff_artifacts_observed',references=references,
            parent_return_call_id=observed['call_id'],parent_return_utc=observed['observed_return_utc']))
        if len(child_inputs)>2048:
            raise ValueError('Child source/input manifest is not bounded')
        copied_bytes=0
        for entry in child_inputs:
            budget.active('R0_freeze')
            rel=PurePosixPath(entry['relative_path'])
            if rel.is_absolute() or '..' in rel.parts or '\\' in str(rel):
                raise ValueError('Unsafe child input destination')
            destination=project/str(rel)
            if destination.exists():
                raise ValueError('Child input would overwrite initialized state')
            source=Path(entry['source']['path'])
            if source.stat().st_size>8*1024*1024:
                raise ValueError('Child text/source input exceeds 8 MiB')
            with source.open('rb') as stream:
                raw=stream.read(8*1024*1024+1)
            if len(raw)>8*1024*1024:
                raise ValueError('Child text/source input exceeds bounded read')
            copied_bytes+=len(raw)
            if copied_bytes>32*1024*1024 or hashlib.sha256(raw).hexdigest()!=entry['source']['sha256']:
                raise ValueError('Child frozen inputs changed or exceed declared bounded copy')
            destination.parent.mkdir(parents=True,exist_ok=True)
            with destination.open('xb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
        budget.record('R0_freeze',dict(event='child_inputs_frozen',manifest=binding['child_input_bindings'],
            files=len(child_inputs),bytes=copied_bytes,project_root=str(project)))
        if not callable(fresh_resource_check):
            raise ValueError('Fresh child resource observation required')
        resource=fresh_resource_check(budget)
        budget.active('R0_freeze')
        if not isinstance(resource,dict) or resource.get('admitted') is not True:
            raise ValueError('Fresh child resource admission failed')
        resource_ref=resource.get('receipt',{})
        if not resource_ref.get('path') or _digest(resource_ref['path'])!=resource_ref.get('sha256'):
            raise ValueError('Fresh child resource raw receipt binding required')
        if not any(e.get('event')=='readiness_fresh_resource_observed' and e.get('receipt')==resource_ref for e in budget.events()):
            budget.record('R0_freeze',dict(event='readiness_fresh_resource_observed',receipt=resource_ref))
        audit=_readiness_subprocess(bundle=result['exchange'],input_format='exchange',scope='readiness',
            offline=True,required_claims=required_claims,owner_envelope=child/'envelope.json',
            owner_phase='R0_freeze',technology_root=technology_root,out=child/'readiness')
        budget.active('R0_freeze')
        if not isinstance(audit,dict) or audit.get('artifact_closure_valid') is not True or audit.get('readiness_admitted') is not True:
            raise ValueError('Independent required readiness closure did not pass')
        ready_file=child/'readiness_handoff.json'
        audit_path=Path(audit['audit_path']) if audit.get('audit_path') else child/'readiness/audit.json'
        atomic_json(ready_file,{'schema':'actual_parent_handoff_v3','parent_observation':record,
            'references':references,'independent_readiness':_reference(audit_path),
            'fresh_resource':resource,'binding_sha256':budget.binding_sha256,
            'verified_utc':time.time(),'verified_monotonic':time.monotonic()})
        budget.record('R0_freeze',dict(event='parent_handoff_verified',receipt=_reference(ready_file),
            parent_return_call_id=observed['call_id'],references=references))
        budget.finish('R0_freeze','readiness_passed',{'receipt':_reference(ready_file)})
        ready=_ReadyChild()
        _READY[ready]={'child_root':child,'binding_sha256':budget.binding_sha256,
            'receipt':_reference(ready_file),'publisher_capability':capability,'claimed':False}
        return ready
    except Exception as error:
        phase=budget.phases().get('R0_freeze')
        if phase and phase['status']=='active':
            budget.finish('R0_freeze','blocked',{'reason':str(error),'parent_return_call_id':observed['call_id']})
        raise

def claim_child_execution(capability, budget_root):
    """One execution invocation, in this process, after actual independent R0."""
    row=_READY.get(capability) if isinstance(capability,_ReadyChild) else None
    if row is None or row['claimed'] or Path(budget_root).resolve()!=row['child_root']:
        raise ValueError('Unclaimed live readiness capability required')
    _return(row['publisher_capability'])
    budget=ClosureBudget(row['child_root'])
    if budget.binding_sha256!=row['binding_sha256'] or _digest(row['receipt']['path'])!=row['receipt']['sha256']:
        raise ValueError('Frozen child handoff changed')
    if budget.phases().get('R0_freeze',{}).get('status')!='readiness_passed':
        raise ValueError('Independent child readiness owner not complete')
    handoff=json.loads(Path(row['receipt']['path']).read_text())
    for reference in handoff['references'].values():
        if _digest(reference['path'])!=reference['sha256'] or Path(reference['path']).stat().st_size!=reference['bytes']:
            raise ValueError('Exact parent delivery changed after readiness')
    row['claimed']=True
    return {'budget_root':str(row['child_root']),'handoff_receipt':copy.deepcopy(row['receipt']),
            'parent_call_id':_return(row['publisher_capability'])['call_id']}


def publish_and_continue(parent_kwargs, child_spec, *, authorized):
    """One actual publisher, conditional R0, existing worker, existing R9 publisher.

    child_spec is frozen data, not callbacks: project_root, budget_root,
    frozen_envelope/binding, required_claims, technology_root, child_inputs,
    science_context, plan, environment, resource_context, retained_growth,
    software_status, output_dir and current_pointer. All child source paths
    refer to the new project; child_inputs supplies their exact bytes in R0.
    Blocked parents do not create a child project or allocate any child phase.
    """
    from .advance_publication import publish_advance
    from .native_admission import fresh_resource_check
    from .random_v2 import run_campaign, write_not_admitted, write_results
    from .advance_evidence import ref
    required={'project_root','budget_root','frozen_envelope','frozen_binding','required_claims',
        'technology_root','child_inputs','science_context','plan','environment','resource_context',
        'retained_growth','software_status','output_dir','current_pointer'}
    if authorized is not True:
        raise ValueError('Conditional campaign requires executing user authorization')
    if child_spec is not None and (not isinstance(child_spec,dict) or not required <= set(child_spec)):
        raise ValueError('Complete frozen conditional child specification required')
    cap=invoke_publisher(publish_advance,operation_id='R3_publish:'+str(Path(parent_kwargs['output_dir']).resolve()),
                         **parent_kwargs)
    parent=publisher_result(cap)
    if parent.get('readiness_eligible') is not True:
        return {'parent':parent,'child':{'status':'not_admitted','reason':'parent_readiness_not_eligible',
                                      'child_project_created':False,'R0_started':False}}
    if child_spec is None:
        raise ValueError('Eligible parent requires its predeclared conditional child specification')
    spec=copy.deepcopy(child_spec);project=Path(spec['project_root']).resolve()
    child=Path(spec['budget_root']).resolve();resource=None;failure=None;ready=None
    def observe(budget):
        nonlocal resource
        resource=fresh_resource_check(budget,spec['resource_context'],spec['retained_growth'],
                                      out=child/'resources/R0_fresh.json')
        return resource
    try:
        ready=start_child_readiness(cap,child_root=child,project_root=project,
            frozen_envelope=spec['frozen_envelope'],frozen_binding=spec['frozen_binding'],
            required_claims=spec['required_claims'],technology_root=spec['technology_root'],
            authorized=True,fresh_resource_check=observe,child_inputs=spec['child_inputs'])
    except (ValueError,OSError,KeyError) as error:
        if not (child/'ledger.jsonl').is_file():
            raise  # No R0 was actually allocated; never invent one for a report.
        failure='readiness_failed: '+str(error)
    budget=ClosureBudget(child)
    if ready is not None:
        try:
            campaign=run_campaign(project,spec['science_context'],spec['plan'],spec['environment'],
                                  child,capability=ready)
        except (ValueError,OSError,KeyError) as error:
            failure='campaign_interrupted: '+str(error)
    if failure:
        failure_path=child/'continuation_failure.json'
        atomic_json(failure_path,{'schema':'conditional_continuation_failure_v3','reason':failure,
            'observed_utc':time.time(),'phase_snapshot':budget.phases(),'native_retried':False})
        evidence=[ref(failure_path,project)]
        for phase in budget.envelope['phases']:
            pid=phase['phase_id']
            if phase['role'] not in {'search','confirmation'}:continue
            previous=budget.phases().get(pid)
            if previous is None:budget.skip(pid,failure,{'gate_evidence':evidence})
            elif previous['status']=='active':budget.finish(pid,'incomplete',{'reason':failure,'gate_evidence':evidence})
        if ready is None:
            campaign=write_not_admitted(project,spec['science_context'],spec['plan'],child,
                                         reason=failure,gate_evidence=evidence)
        else:
            inputs=write_results(project,spec['science_context'],spec['plan'],child)
            campaign={'status':'partial','publication_inputs':inputs,'native_stop_reason':failure}
    budget.start('R9_publish')
    # Inheritance records carry only exact parent evidence identity. The R9
    # consumer still replays that parent and derives model/fixed facts itself.
    parent_refs=parent['validated_status_documents'];model_id=parent['validated_model_id']
    status_paths={'software':spec['software_status'],**campaign['publication_inputs']['status_paths']}
    for key,schema in (('technology','sha256_inherited_model_v3'),('fixed','sha256_inherited_fixed_v3')):
        path=child/(key+'_inherited.json')
        atomic_json(path,{'schema':schema,'parent_exchange_sha256':_digest(parent['exchange']),
                          'original_receipt':parent_refs[key],'model_id':model_id})
        status_paths[key]=str(path)
    resource_path=child/'resource_assessment.json'
    if resource is not None:
        atomic_json(resource_path,{'schema':'sha256_resource_assessment_v3',
            **{key:resource[key] for key in ('request','decision','expected_context','policy')}})
    else:
        atomic_json(resource_path,{'schema':'sha256_resource_assessment_v3','status':'not_attempted',
            'reason':failure,'evidence':[ref(child/'continuation_failure.json',project)]})
    status_paths['resource']=str(resource_path)
    context=spec['science_context']
    context_path=(project/context['path']) if isinstance(context,dict) else Path(context)
    published=publish_advance(project,repair_root=child,parent_bundle=parent['exchange'],
        technology_root=spec['technology_root'],output_dir=spec['output_dir'],
        current_pointer=spec['current_pointer'],status_paths=status_paths,science_context=context_path)
    return {'parent':parent,'child':{'status':campaign['status'],'campaign':campaign,
                                    'publication':published,'R0_started':True}}
