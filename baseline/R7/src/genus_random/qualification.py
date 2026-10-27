"""Ordered admission orchestration; the existing Engine owns every native job.

qualify(root) persists runs/admission/qualification.json. freeze(root) publishes
the three locks through the shared contracts verifier. No cached PPA boolean
is an admission certificate; actual native reports are reparsed at each gate.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import statistics
import time

from . import contracts as contract
from .budget import Budget,resolved_stage_caps
from .engine import Engine,MEDIUM,sha,load
from .ledger import FileLock,PROTOCOL,atomic_json,digest
from .metrics import native_policy_facts,validate_unit_manifest
from .technology import resolve_tutorial_profile


class QualificationError(ValueError):pass


COMB_TOP='sha_comb_smoke'
COMB_TEXT='''// Independent combinational technology smoke; clock/reset ports are unused.
module sha_comb_smoke(input clk,input reset_n,input [7:0] a,input [7:0] b,output [7:0] y);
assign y=(a ^ b)+8'h01;
endmodule
'''


def _bound(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def _time(value):return float(value) if isinstance(value,(int,float)) else datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
def _blocker(root):
    from .preservation_hold import assert_no_preservation_hold
    try:assert_no_preservation_hold(root)
    except (ValueError,OSError,KeyError,TypeError) as error:raise QualificationError(str(error)) from error
    path=Path(root)/'runs/admission/blocker.json'
    if path.is_file():
        value=load(path)
        if value.get('active') is True:
            try:
                # This shared verifier re-reads the exact original blocker,
                # explicit one-operation approval and actual numerical probe.
                # The historical blocker itself is never cleared here.
                from .precision_continuation import validate_resolution
                resolution=validate_resolution(root)
                if not isinstance(resolution,dict) or not resolution:
                    raise ValueError('Missing verified precision resolution')
                return resolution
            except (ImportError,ValueError,OSError,KeyError,TypeError) as error:
                raise QualificationError('Active bounded admission blocker: '+str(value.get('stage','unknown'))+
                    ': '+str(value.get('reason','unresolved native qualification'))+' ['+str(path)+']; '+str(error)) from error
def _save(root,state):
    state['updated_utc']=time.time();atomic_json(Path(root)/'runs/admission/qualification.json',state)


def _phase(root):
    budget=Budget(root)
    active=[row for row in budget.snapshot()['phases'].values()
            if row.get('phase')=='admission' and row.get('status')=='active']
    if len(active)!=1:
        raise QualificationError('Exactly one actual active admission session is required')
    session=active[0]['phase_id'];phase=budget.attach_admission(session)
    if budget.remaining(session)<=60:
        raise QualificationError('Original active admission cleanup reserve is exhausted')
    return session,phase


def _probe_execution(root,operation,phase,mappings):
    labels={'asap7_effort_low_001':'low','asap7_effort_high_001':'high','asap7_effort_extreme_001':'extreme'}
    path=Path(root)/'runs/admission'/('effort_'+labels.get(operation,'')+'.json')
    if operation in labels and path.is_file():
        execution=load(path);contract._execution(execution,'capability '+operation);return execution
    # The original medium discovery predates the common client adapter. Retain
    # its real terminal manager receipt and actual collection time, not a fake
    # process launch or a manufactured native row.
    path=Path(root)/'runs/remote'/operation/'state.json';state=load(path)
    now=time.time();end=_time(state['ended_utc'])
    if state.get('status')!='complete' or state.get('returncode')!=0 or state.get('remaining_owned_after_termination')!=[]:
        raise QualificationError('Capability native operation is not complete: '+operation)
    if max(end,now)>=phase['deadline_utc']:
        raise QualificationError('Capability evidence was not collected inside original admission')
    execution={'execution_status':'completed','exit_code':0,'remaining_owned':[],
        'terminal':True,'elapsed_seconds':state['elapsed_seconds'],'accepted_before_deadline':True,
        'started_utc':_time(state['started_utc']),'ended_utc':end,'artifacts_rechecked_utc':now,
        'allocated_cpu_ids':state['allocated_cpu_ids'],'native_state':state,
        'native_state_evidence':_bound(path),'output_dir':str(path.parent)}
    contract._execution(execution,'capability '+operation);return execution


def _domain(root,qualification,phase):
    path=Path(root)/'config/capability_domain.lock.json';domain=load(path)
    if domain.get('domain_hash')!=digest({key:value for key,value in domain.items() if key!='domain_hash'}):
        raise QualificationError('The pre-SHA capability domain is absent or changed')
    probes=[]
    for raw in domain['probes']:
        probe=deepcopy(raw)
        probe['execution']=_probe_execution(root,probe['native_operation'],phase,qualification['path_mappings'])
        probes.append(probe)
    qualification['capabilities']={'probes':probes,'aliases':domain.get('aliases',{}),'domain_lock':_bound(path)}
    legal,_,_=contract._domain(root,qualification,domain['legal_configurations'])
    return legal


def _fresh_id(root,label):
    prefix='asap7_qualify_'+label+'_'
    for index in range(1,10000):
        value=prefix+f'{index:03d}'
        paths=[Path(root)/'results/trials'/(value+'.json'),Path(root)/'runs/evaluations'/value]
        paths.extend(Path(root)/'runs/remote'/(value+suffix) for suffix in ('','_syn','_lec'))
        if not any(path.exists() for path in paths):return value
    raise QualificationError('Unique admission operation ID range exhausted')


def _current_flow(root,trial,qualification):
    execution=trial['synthesis_execution'];directory=contract._path(execution['output_dir'],root,qualification['path_mappings'])
    if sha(directory/'synthesize.tcl')!=sha(Path(root)/'flow/synthesize.tcl'):
        raise QualificationError('Reusable trial used a different synthesis producer')


def _trial(root,raw,qualification,*,top,period=None,feasible=True):
    actual=contract._trial(root,raw,qualification,top=top,period=period,required_feasible=feasible)
    _current_flow(root,actual,qualification)
    return actual


def _stage(root,state,key,engine,phase,qualification,*,top,sources,period=1e-9,
           reset='reset_n',reset_kind='asynchronous_active_low',role='technology_discovery'):
    _blocker(root)
    if key not in state['stage_ids']:
        state['stage_ids'][key]=_fresh_id(root,key);_save(root,state)
    return engine.evaluate(state['stage_ids'][key],MEDIUM,phase,period,qualification['output_load_F'],
        top=top,sources=sources,reset=reset,reset_kind=reset_kind,force_proof=True,role=role,
        synthesis_cap=1800,proof_cap=900)


def _smoke(root,state,name,top,sources,reset,reset_kind,engine,phase,qualification):
    # Reuse only a genuinely eligible, current-producer receipt whose measured
    # sources and own exact proof can be independently reproduced.
    for path in sorted((Path(root)/'results/trials').glob('*.json')):
        raw=load(path)
        if raw.get('eligible') is not True or (raw.get('measurement') or {}).get('top')!=top:continue
        try:
            actual=_trial(root,raw,qualification,top=top,period=1e-9)
            if [ref['sha256'] for ref in actual['preservation']['binding']['golden_sources']]!=[sha(path) for path in sources]:continue
            return raw
        except (ValueError,OSError,KeyError,TypeError):continue
    raw=_stage(root,state,'smoke_'+name,engine,phase,qualification,top=top,sources=sources,
               reset=reset,reset_kind=reset_kind)
    _trial(root,raw,qualification,top=top,period=1e-9)
    return raw


def _mutation_module(root):
    path=Path(root)/'verification/mutate_observable.py'
    spec=importlib.util.spec_from_file_location('sha_qualification_observable_mutation',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def _checker(root,state,qualification,references,engine,phase):
    _blocker(root)
    reference=_trial(root,references[0],qualification,top='sha256',period=state['calibration']['selected_period_s'])
    positive=reference['preservation']
    if contract._proof(root,positive,reference['proof_execution'],qualification['path_mappings']).get('role')!='positive_reference':
        raise QualificationError('Main SHA reference must supply the actual unchanged-positive checker control')
    mutation_module=_mutation_module(root)
    source=contract._path(reference['measurement']['artifacts']['netlist']['path'],root,qualification['path_mappings'])
    output=Path(root)/'runs/deployment/sha256_checker_negative_001.v'
    mutation=mutation_module.verify_mutation(str(output)+'.mutation.json') if output.exists() else mutation_module.prepare(source,output,'sha256','read_data[0]')
    if mutation['source']['sha256']!=sha(source):raise QualificationError('Existing diagnostic copy belongs to a different reference')
    engine.deploy_text(output)
    if 'sha_checker_negative' not in state['stage_ids']:
        state['stage_ids']['sha_checker_negative']=_fresh_id(root,'sha_checker_negative');_save(root,state)
    _blocker(root)
    proof,execution=engine.prove(state['stage_ids']['sha_checker_negative'],phase,'sha256',engine.sources,output,900,'negative_control')
    negative=mutation_module.validate_negative_receipt(proof,mutation,path_mappings=qualification['path_mappings'])
    qualification['checker_controls']={'positive':positive,'negative':proof}
    qualification['checker_control_mutation']={'mutation':mutation,'validation':negative,'execution':execution,
        'claim':'main SHA full-top checker, one isolated public read_data[0] inversion; diagnostic only'}


def qualify(root,*,engine=None):
    """Run M1/M2/M3 in order; stop on the first unresolved required gate."""
    root=Path(root).resolve();_blocker(root);engine=engine or Engine(root)
    with FileLock(root/'runs/.qualification.lock'):
        phase,phase_data=_phase(root)
        path=root/'runs/admission/qualification.json'
        state=load(path) if path.exists() else {'schema':'sha256_qualification_v1','protocol':PROTOCOL,
            'started_utc':time.time(),'stage_ids':{},'calibration':{'attempts':[],'selected_period_s':None},'references':[]}
        if state.get('protocol')!=PROTOCOL:raise QualificationError('Foreign qualification state')
        state.update(status='incomplete',current_stage='preconditions',diagnostics=[],
            admission_phase_id=phase,admission_original_deadline_utc=phase_data['deadline_utc'])
        mappings=dict(engine.mappings)
        mappings['/mnt/d/Cadence_projects/'+root.name]=str(root)
        qualification={'library_paths':list(map(str,engine.libraries)),'lef_paths':list(map(str,engine.lefs)),
            'path_mappings':mappings,'native_context':str(root/'runs/admission/native_context.json')}
        try:
            profile=resolve_tutorial_profile(root)
            qualification.update(technology_profile=profile,
                unit_manifest=validate_unit_manifest(load(root/'runs/admission/unit_manifest.json')),
                # This is the nominal set_load command, not a claim about its
                # actual native numeric representation.
                output_load_F=profile['reference_capacitance']['resolved_load_per_output_F'],
                nominal_output_load_F=profile['reference_capacitance']['resolved_load_per_output_F'])
            legal=_domain(root,qualification,phase_data)
            functional=_bound(root/'runs/functional_001/functional.json')
            contract._functional(root,functional,mappings)
            state.update(legal_configs=legal,functional_receipt=functional,qualification=qualification)
            _save(root,state)
            state['current_stage']='M1_smokes'
            fixture=root/'runs/deployment/sha_comb_smoke_001.v'
            if fixture.exists() and fixture.read_text()!=COMB_TEXT:raise QualificationError('Existing independent combinational fixture changed')
            if not fixture.exists():fixture.parent.mkdir(parents=True,exist_ok=True);fixture.write_text(COMB_TEXT)
            engine.deploy_text(fixture)
            smoke_specs=[('combinational',COMB_TOP,[fixture],'reset_n','synchronous'),
                ('sequential','sha_discovery',[root/'runs/remote/asap7_discovery_002/native/discovery_fixture.v'],'reset_n','asynchronous_active_low'),
                ('gcd','gcd',[root/'vendor/orfs_smoke/gcd.v'],'reset','synchronous')]
            qualification['smokes']={}
            for name,top,sources,reset,kind in smoke_specs:
                qualification['smokes'][name]=_smoke(root,state,name,top,sources,reset,kind,engine,phase,qualification)
                _save(root,state)
            gcd=_trial(root,qualification['smokes']['gcd'],qualification,top='gcd',period=1e-9)
            qualification['output_load_policy']=contract.validate_output_load_policy(
                root,gcd['measurement'],qualification['nominal_output_load_F'],path_mappings=mappings)
            native=contract._path(gcd['measurement']['native_evidence']['directory'],root,mappings)
            facts=native_policy_facts(native,engine.libraries)
            qualification['effective_settings']={'values':facts['effective_settings'],'evidence':_bound(native/'effective_settings.tsv')}
            qualification['dont_use_policy']={'values':{key:facts[key] for key in ('dont_use_cells','scan_policy','cells')},
                'evidence':_bound(native/'dont_use_readbacks.tsv')}
            # The complete native capability domain is fixed before the first
            # SHA calibration. No measured PPA can remove an admitted setting.
            _domain(root,qualification,phase_data)
            state['current_stage']='M3_calibration';draft=load(root/'config/project_contract.json')
            mandatory=draft['clock_calibration']['mandatory_course_period_ps']
            ladder=[mandatory*1e-12] if mandatory is not None else [value*1e-12 for value in draft['clock_calibration']['period_ladder_ps']]
            attempts=state['calibration']['attempts'];selected=None
            for index,period in enumerate(ladder):
                if index<len(attempts):raw=attempts[index]
                else:
                    raw=_stage(root,state,'calibration_'+str(index),engine,phase,qualification,top='sha256',sources=engine.sources,
                               period=period,role='positive_reference')
                    attempts.append(raw);_save(root,state)
                actual=_trial(root,raw,qualification,top='sha256',period=period,feasible=False)
                assessment=actual['assessment']
                if assessment.get('ppa_feasible') is True:selected=period;break
                if not (assessment.get('electrical_feasible') is True and assessment.get('timing_feasible') is False):
                    raise QualificationError('Clock ladder may advance only on isolated valid setup infeasibility')
            if selected is None:raise QualificationError('No predeclared clock-ladder period fully qualifies')
            if len(attempts)!=index+1:raise QualificationError('Calibration history extends beyond the first fully passing period')
            state['calibration']['selected_period_s']=selected
            state['current_stage']='M3_three_references'
            references=state['references']
            # A selected calibration counts only after the same strict current
            # input/producer and own artifact proof checks as a clean reference.
            if not references:
                _trial(root,attempts[-1],qualification,top='sha256',period=selected)
                references.append(attempts[-1]);_save(root,state)
            for raw in references:_trial(root,raw,qualification,top='sha256',period=selected)
            while len(references)<3:
                raw=_stage(root,state,'reference_'+str(len(references)),engine,phase,qualification,top='sha256',sources=engine.sources,
                           period=selected,role='positive_reference')
                _trial(root,raw,qualification,top='sha256',period=selected)
                references.append(raw);_save(root,state)
            if len(references)!=3:raise QualificationError('Expected exactly three reference trials')
            state['current_stage']='M3_reference_repeatability'
            strict=[_trial(root,raw,qualification,top='sha256',period=selected) for raw in references]
            areas=[row['measurement']['mapped_standard_cell_area'] for row in strict]
            slacks=[row['measurement']['worst_setup_slack_s'] for row in strict]
            area_spread=(max(areas)-min(areas))/statistics.median(areas)
            slack_spread=max(slacks)-min(slacks)
            if area_spread>.001 or slack_spread>5e-12:
                raise QualificationError('Three-reference spread requires bounded investigation before freeze')
            state['reference_spread']={'area_fraction':area_spread,'worst_setup_slack_s':slack_spread}
            state['caps']=resolved_stage_caps([{'synthesis_s':row['synthesis_s'],'proof_s':row['proof_s']} for row in strict])
            state['current_stage']='M3_main_SHA_checker_controls'
            _checker(root,state,qualification,references,engine,phase)
            # Resolve every required native field now. Publication below uses
            # the same common verifier and independently checks repeats/spread.
            contract.resolve_contract(root,qualification,selected,functional)
            state.update(status='qualified',current_stage='ready_for_freeze',completed_utc=time.time(),diagnostics=[])
            _save(root,state);return state
        except (ValueError,OSError,KeyError,TypeError,RuntimeError) as error:
            state['diagnostics']=[type(error).__name__+': '+str(error)];_save(root,state)
            raise QualificationError(state['current_stage']+': '+str(error)) from error


def freeze(root):
    """Publish only a fully qualified actual workflow; this starts no job."""
    root=Path(root).resolve();_blocker(root);path=root/'runs/admission/qualification.json'
    if all((root/name).is_file() for name in contract.LOCKS):return contract.check_frozen(root)
    state=load(path)
    if state.get('protocol')!=PROTOCOL or state.get('status')!='qualified':raise QualificationError('Run qualification to completion before freeze')
    return contract.freeze(root,state['qualification'],state['calibration'],state['references'],
        state['legal_configs'],state['functional_receipt'],state['caps'])
