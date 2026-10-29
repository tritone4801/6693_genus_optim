"""The one explicitly approved numeric continuation; no launch/budget writes.

write_resolution(root, execution_path=None, approval_path=None,
                 *, path_mappings=None, clock=time.time) -> immutable receipt.
validate_resolution(root, *, path_mappings=None) -> reparsed receipt or ValueError.
parse_precision_result(root, execution_path, approval_path, *, parsed_utc,
                       path_mappings=None) -> receipt without publishing.

Success permits ordinary M1 work to resume; it is not a complete measurement,
SHA qualification, freeze or search certificate. The original blocker remains
byte-for-byte intact. Later validation uses the original persisted parse time.
"""
from __future__ import annotations
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import time

from .ledger import FileLock, Ledger, PROTOCOL, atomic_json, digest
from .metrics import _native_table, representable_load
from .remote import HOST, USER, NATIVE_ROOT

OPERATION = 'asap7_precision_continuation_001'
APPROVAL = 'runs/admission/precision_continuation_approval_004.json'
EXECUTION = 'runs/admission/precision_continuation_execution_004.json'
RESOLUTION = 'runs/admission/precision_resolution.json'
MARKER = 'SHA_PRECISION_READBACK_COMPLETE_DIAGNOSTIC_ONLY'
PORTS = {name+'['+str(i)+']' for name in ('q','comb') for i in range(4)}


def _require(condition, message):
    if not condition:
        raise ValueError('Precision continuation: '+message)


def _number(value):
    _require(not isinstance(value,bool), 'invalid numeric value')
    result=float(value)
    _require(math.isfinite(result), 'nonfinite numeric value')
    return result


def _utc(value):
    return _number(value) if isinstance(value,(int,float)) else datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()


def _path(root, value, mappings=None):
    text=str(value).replace('\\','/')
    direct=Path(text)
    if direct.is_absolute():
        try:
            direct.resolve().relative_to(root)
            return direct.resolve()
        except ValueError:
            pass
    aliases={NATIVE_ROOT+'/operations':str(root/'runs/remote'), '/homes'+NATIVE_ROOT+'/operations':str(root/'runs/remote'),
             NATIVE_ROOT:str(root), '/homes'+NATIVE_ROOT:str(root),
             '/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(root),
             'D:/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(root)}
    aliases.update(mappings or {})
    for old,new in sorted(aliases.items(),key=lambda item:-len(item[0])):
        old=old.replace('\\','/').rstrip('/')
        if text==old or text.startswith(old+'/'):
            return (Path(new)/text[len(old):].lstrip('/')).resolve()
    path=Path(text)
    return (path if path.is_absolute() else root/path).resolve()


def _bound(root,path):
    path=Path(path).resolve()
    try:label=path.relative_to(root).as_posix()
    except ValueError:label=str(path)
    return {'path':label,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def _ref(root,value,mappings=None):
    if isinstance(value,dict):
        _require('path' in value and 'sha256' in value,'unbound evidence reference')
        path=_path(root,value['path'],mappings)
        _require(_bound(root,path)['sha256']==value['sha256'],'changed evidence: '+str(path))
        return path
    return _path(root,value,mappings)


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _words(value):
    return [a or b for a,b in re.findall(r'\{([^{}]*)\}|([^\s{}]+)',value)]


def _expanded(value,directory):
    return value.replace('{run_dir}',directory).replace('{root}',NATIVE_ROOT)


def parse_precision_result(root, execution_path, approval_path, *, parsed_utc, path_mappings=None):
    root=Path(root).resolve(); parsed=_number(parsed_utc)
    ep=_ref(root,execution_path,path_mappings); ap=_ref(root,approval_path,path_mappings)
    execution=_load(ep); approval=_load(ap)
    _require(approval.get('schema')=='sha256_precision_continuation_approval_v1' and approval.get('protocol')==PROTOCOL,'wrong approval schema/protocol')
    _require(approval.get('approved') is True and approval.get('operation_id')==OPERATION,'one explicit approval is required')
    _require(approval.get('max_native_jobs')==1 and approval.get('max_native_seconds')==120,'approval caps changed')
    _require(approval.get('automatic_retry_allowed') is False and approval.get('reset_used_costs') is False,'retry/budget reset is prohibited')
    approved=_number(approval['approved_utc']); deadline=_number(approval['deadline_utc'])
    _require(approved<deadline<=approved+120 and approved<=parsed<=deadline,'parse outside original 120-second approval window')
    blocker_path=_ref(root,approval['blocker'],path_mappings)
    _require(blocker_path==(root/'runs/admission/blocker.json').resolve(),'foreign original blocker')
    blocker=_load(blocker_path)
    _require(blocker.get('active') is True and blocker.get('bounded_diagnosis_expired') is True
             and blocker.get('classification')=='native_precision_not_qualified_within_bounded_diagnosis','unrelated blocker cannot be resolved')
    _require(approval.get('old_diagnosis_deadline_utc')==blocker['diagnosis_deadline_utc'],'original cutoff changed')
    scope_path=_ref(root,approval['scope'],path_mappings); scope=_load(scope_path)
    _require(scope.get('schema')=='sha256_precision_continuation_scope_v1' and scope.get('protocol')==PROTOCOL,'wrong approval scope')
    for key in ('session_id','operation_id','approved','max_native_jobs','max_native_seconds','automatic_retry_allowed','old_diagnosis_deadline_utc','reset_used_costs'):
        _require(scope.get(key)==approval.get(key),'approval/scope mismatch: '+key)
    _require(bool(scope.get('human_answer')) and _number(scope['authorization_observed_utc'])<=approved,'human authorization is missing/late')
    events=Ledger(root/'runs/ledger.jsonl').events()
    phases=[row for row in events if row.get('event')=='phase_started' and row.get('phase_id',row.get('session_id'))==approval['session_id']]
    _require(len(phases)==1 and phases[0].get('phase')=='admission','approval must use its existing cumulative admission session')
    _require(phases[0]['started_utc']<=approved and deadline<=phases[0]['deadline_utc']-60
             and scope['phase_deadline_utc']==phases[0]['deadline_utc'],'admission deadline/start changed')
    authorizations=[row for row in events if row.get('event')=='protocol_continuation_authorized' and row.get('operation_id')==OPERATION]
    _require(len(authorizations)==1 and all(authorizations[0].get(k)==v for k,v in scope.items()),'approval scope does not match unique durable human authorization')
    bound=[row for row in events if row.get('event')=='precision_continuation_deadline_bound' and row.get('operation_id')==OPERATION]
    _require(len(bound)==1 and all(bound[0].get(k)==v for k,v in approval.items()),'original one-shot deadline binding is absent/changed')
    proposal_path=_ref(root,approval['proposal'],path_mappings); proposal=_load(proposal_path)
    _require(scope['proposal']==approval['proposal'] and proposal.get('operation_id')==OPERATION,'foreign proposal')
    _require(proposal.get('max_wall_seconds')==120 and proposal.get('max_allocated_cores')==8
             and proposal.get('concurrent_native_jobs')==1 and proposal.get('synthesis_launch') is False,'proposal action scope changed')
    script_path=_ref(root,approval['script'],path_mappings); fixture_path=_ref(root,approval['fixture'],path_mappings)
    files=proposal['input_text_files']
    _require(len(files)==1 and next(iter(files.values()))==script_path.read_text(),'approved script/proposal differ')
    directory=root/'runs/remote'/OPERATION; native_dir=NATIVE_ROOT+'/operations/'+OPERATION
    request=_load(directory/'request.json'); raw_state=_load(directory/'state.json'); state=execution['native_state']
    _require(request.get('operation_id')==execution.get('operation_id')==state.get('operation_id')==OPERATION,'foreign operation evidence')
    _require(request.get('protocol')==execution.get('protocol')==PROTOCOL,'foreign execution protocol')
    _require(request.get('timeout_seconds')==120 and request.get('cores_max')==8 and request.get('expensive_jobs_max')==1
             and request.get('synthesis_launch') is False,'actual request exceeds approved action')
    _require(request['input_text_files']==files and request['argv']==proposal['argv'],'actual native command/input differs from approved proposal')
    expected_env={k:_expanded(v,native_dir) for k,v in proposal['environment'].items()}
    _require(request['environment']==expected_env,'actual native environment differs from approved proposal')
    _require(request['deadline_utc']==execution['operation_deadline']==deadline,'native deadline changed')
    _require(approved<=request['client_created_utc']<=deadline and request['client_spec_hash']==execution['client_spec_hash'],'native request identity/timestamp differs')
    argv=[_expanded(value,native_dir) for value in proposal['argv']]
    _require(execution['argv']==state['argv']==argv and argv[0]==blocker['tool']['executable'],'actual native argv/tool differs')
    _require(execution.get('terminal') is True and execution.get('started') is True
             and execution.get('execution_status')=='completed' and execution.get('exit_code')==0,'native job did not complete normally')
    _require(execution.get('actual_host')==HOST and execution.get('actual_user')==USER and state.get('host')==HOST,'wrong actual host/user')
    _require(execution.get('remaining_owned')==[] and state.get('remaining_owned_after_termination')==[]
             and state.get('manager_alive_now') is False and state.get('native_leader_alive_now') is False
             and state.get('owned_alive_now')==[],'owned manager/leader/descendants are not terminal')
    _require(state.get('status')=='complete' and state.get('returncode')==0,'raw native state is not complete')
    _require({k:v for k,v in state.items() if k not in {'manager_alive_now','native_leader_alive_now','owned_alive_now'}}==raw_state,'downloaded native state differs from terminal observation')
    cpu=execution.get('allocated_cpu_ids')
    _require(isinstance(cpu,list) and 1<=len(cpu)<=8 and len(set(cpu))==len(cpu) and cpu==state.get('allocated_cpu_ids'),'actual core allocation is absent/over cap')
    start=_utc(state['started_utc']); end=_utc(state['ended_utc']); received=_number(execution['received_utc'])
    _require(approved<=start<=end<=received<=parsed<=deadline,'native/receipt/parse timestamps exceed approval')
    _require(0<_number(execution['elapsed_seconds'])<=120 and execution['elapsed_seconds']==state['elapsed_seconds'],'actual stage elapsed is absent/over cap')
    _require(execution.get('accepted_before_deadline') is True and execution.get('artifacts_received_before_phase_deadline') is True,'native evidence arrived late')
    local_out=_path(root,expected_env['SHA_OUT'],path_mappings)
    local_out.relative_to(directory.resolve())
    _require(_path(root,expected_env['SHA_FIXTURE'],path_mappings)==fixture_path,'foreign fixture input')
    native_script=directory/next(iter(files))
    _require(native_script.read_bytes()==script_path.read_bytes(),'executed script bytes differ from approved input')
    rows=_native_table(local_out/'precision_context.tsv',['key','value']); context={row['key']:row['value'] for row in rows}
    _require(len(context)==len(rows),'duplicate context keys')
    expected_context={'role':'proposed_readonly_tiny_numeric_diagnostic_not_SHA_measurement',
        'tool_build':blocker['tool']['build'],'allocated_tool_cores':'8',
        'change_cap_precision_before_library':'true','change_cap_precision_after_library':'true',
        'input_capacitance_unit':'pF','native_getter_capacitance_unit':'fF',
        'unchanged_nominal_command_pF':'0.002572712','nearest_representable_command_pF':'0.002573',
        'required_actual_each_rise_fall_fF':'2.573','official_fine_quantum_fF':'0.001',
        'nominal_to_grid_residual_fF':'0.000288','status':'diagnostic_complete_not_measurement_qualified',
        'case_nominal_requested':'pass_all_8_output_rise_fall_pairs_exact_2.573fF',
        'case_representable_requested':'pass_all_8_output_rise_fall_pairs_exact_2.573fF'}
    _require(all(context.get(k)==v for k,v in expected_context.items()),'incomplete/failed precision context')
    _require(_path(root,context['fixture'],path_mappings)==fixture_path,'context fixture differs')
    _require(math.floor(start)<=int(context['started_utc'])<=int(context['completed_utc'])<=math.floor(end),'context completion is outside native execution')
    _require(set(_words(context['output_ports']))==PORTS and len(_words(context['output_ports']))==8,'context does not cover exact eight tiny output bits')
    draft=_load(root/'config/project_contract.json')
    selected=draft['technology']['default_paths']
    for key,suffix in (('loaded_libraries','.lib'),('loaded_lefs','.lef'),('loaded_qrc',None)):
        wanted=[(root/p).resolve() for p in selected if (p.endswith(suffix) if suffix else not p.endswith(('.lib','.lef')))]
        actual=[_path(root,p,path_mappings) for p in _words(context[key])]
        _require(actual==wanted,'wrong actual selected technology paths: '+key)
    case_rows={}; actual_values=[]
    columns=['case','requested_command_pF','port','raw_external_capacitance_max_fF','rise_fF','fall_fF','status']
    for name,command in (('nominal_requested','0.002572712'),('representable_requested','0.002573')):
        rows=_native_table(local_out/('precision_'+name+'.tsv'),columns)
        _require(len(rows)==8 and {row['port'] for row in rows}==PORTS,'missing/duplicate/foreign output bit in '+name)
        for row in rows:
            _require(row['case']==name and Decimal(row['requested_command_pF'])==Decimal(command) and row['status']=='pass','wrong actual nominal/representable setter or failed output')
            raw=row['raw_external_capacitance_max_fF'].split()
            _require(len(raw)==2 and all(Decimal(value)==Decimal('2.573') for value in raw+[row['rise_fF'],row['fall_fF']]),'actual output rise/fall is not exact 2.573 fF')
            actual_values.extend(raw)
        case_rows[name]=rows
    _require((local_out/'precision_readback_complete.txt').read_text().strip()==MARKER,'native completion file missing')
    stdout=(directory/'stdout.log').read_text(); stderr=(directory/'stderr.log').read_text()
    _require(len(re.findall(r'(?m)^'+MARKER+r'\s*$',stdout))==1,'stdout completion marker missing/duplicated')
    # Genus echoes Tcl source as @file(...)/@genus lines, including branches
    # which were never taken. Only actual diagnostic output is an error.
    _require(not re.search(r'(?mi)^SHA_PRECISION_READBACK_FAILED\b|^\s*(?:Error|Fatal)\s*:|^\s*\*[EF],',stdout+'\n'+stderr),'native tool/script error remains')
    representation=representable_load('2.572712e-15',actual_values)
    raw_files=[directory/'request.json',directory/'state.json',directory/'stdout.log',directory/'stderr.log',native_script,
               local_out/'precision_context.tsv',local_out/'precision_nominal_requested.tsv',
               local_out/'precision_representable_requested.tsv',local_out/'precision_readback_complete.txt']
    result={'schema':'sha256_precision_resolution_v1','protocol':PROTOCOL,'status':'passed',
        'operation_id':OPERATION,'session_id':approval['session_id'],'parsed_utc':parsed,'deadline_utc':deadline,
        'numerical_readback_qualified':True,'allows_M1_measurement_resume':True,'full_M1_qualified':False,
        'search_admission_qualified':False,'original_blocker_unchanged':True,
        'approval':_bound(root,ap),'execution':_bound(root,ep),'blocker':_bound(root,blocker_path),
        'scope':_bound(root,scope_path),'proposal':_bound(root,proposal_path),'script':_bound(root,script_path),
        'fixture':_bound(root,fixture_path),'output_load_representation':representation,
        'observed_output_pairs':16,'raw_evidence':[_bound(root,p) for p in raw_files]}
    result['resolution_hash']=digest(result)
    return result


def write_resolution(root, execution_path=None, approval_path=None, *, path_mappings=None, clock=time.time):
    root=Path(root).resolve()
    with FileLock(root/'runs/.precision_resolution.lock'):
        if (root/RESOLUTION).exists():
            return validate_resolution(root,path_mappings=path_mappings)
        result=parse_precision_result(root,execution_path or root/EXECUTION,approval_path or root/APPROVAL,
                                      parsed_utc=clock(),path_mappings=path_mappings)
        finished=_number(clock())
        _require(result['parsed_utc']<=finished<=result['deadline_utc'],'actual parse finished after approval deadline')
        result['parsed_utc']=finished
        result['resolution_hash']=digest({k:v for k,v in result.items() if k!='resolution_hash'})
        atomic_json(root/RESOLUTION,result)
        if _number(clock())>result['deadline_utc']:
            # This call alone created the unpublished result under its lock.
            # A late durable write must not leave a gate-opening receipt.
            (root/RESOLUTION).unlink()
            raise ValueError('Precision continuation: durable resolution write exceeded approval deadline')
        return result


def validate_resolution(root, *, path_mappings=None):
    root=Path(root).resolve(); stored=_load(root/RESOLUTION)
    _require(stored.get('schema')=='sha256_precision_resolution_v1','unknown resolution schema')
    _require(stored.get('resolution_hash')==digest({k:v for k,v in stored.items() if k!='resolution_hash'}),'resolution identity changed')
    actual=parse_precision_result(root,stored['execution'],stored['approval'],parsed_utc=stored['parsed_utc'],path_mappings=path_mappings)
    _require(actual==stored,'stored resolution differs from independent native reparse')
    return actual
