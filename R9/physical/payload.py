"""Bound physical payload and authenticated returned-artifact replay."""
from pathlib import Path
import json
import time
from identity import canonical,file_ref,check_references,verify_manifest

ROOT=Path(__file__).resolve().parent

def load(p):return json.loads(Path(p).read_bytes())

def bundle_inventory(bundle):
    bundle=Path(bundle).resolve();result=[]
    for p in sorted(bundle.rglob('*')):
        if p.is_symlink():raise ValueError('Prepared bundle cannot contain symlinks')
        if p.is_file():result.append(dict(file_ref(p),path=p.relative_to(bundle).as_posix()))
    return result

def verify_bundle(bundle,attempt):
    bundle=Path(bundle).resolve()
    if bundle!=Path(attempt['bundle_directory']).resolve():raise ValueError('Prepared bundle directory differs')
    if bundle_inventory(bundle)!=attempt['bundle_files']:raise ValueError('Frozen bundle set or bytes changed')
    actual=file_ref(bundle/'plan.json')
    if any(actual[k]!=attempt['plan'][k] for k in ('sha256','bytes')):raise ValueError('Frozen attempt plan differs')
    plan=load(bundle/'plan.json')
    for name,ref in plan['adapter_sources'].items():
        source=ROOT/'adapter'/name
        for target in ([source] if name=='build_plan.py' else [source,bundle/name]):
            actual=file_ref(target)
            if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Adapter source or bundle copy changed: '+name)
    return plan

def make_payload(bundle,environment,contract,operation_id,remote_root,deadline):
    bundle=Path(bundle).resolve();plan=load(bundle/'plan.json');directory=remote_root+'/operations/'+operation_id
    if plan['role'] not in ('baseline_pilot','confirmed_winner','baseline_repeat'):raise ValueError('Unknown physical role')
    attempts=[a for a in contract['attempts'] if a['role']==plan['role']]
    if len(attempts)!=1:raise ValueError('Physical role not frozen exactly once')
    verify_bundle(bundle,attempts[0])
    reference=attempts[0]['environment'];actual=file_ref(reference['path'])
    if any(actual[k]!=reference[k] for k in ('sha256','bytes')) or load(reference['path'])!=environment:
        raise ValueError('Actual tool/startup observation differs from frozen physical environment')
    if (environment.get('schema')!='r9_physical_environment_sources_v1' or
        [r['path'] for r in environment['tools']]!=['/tools/cadence/INNOVUS/21.16/bin/innovus','/tools/cadence/CONFRML/21.20/bin/lec']):
        raise ValueError('Bind exact executed tool entry paths, including symlink target bytes')
    files={}
    for p in sorted(bundle.rglob('*')):
        if p.is_file():files['bundle/'+p.relative_to(bundle).as_posix()]=p.read_bytes().decode('utf-8')
    # Every executed or parsing source is frozen by the physical owner contract.
    required=['worker.py','identity.py','admission.py','settings_readback.py','proof/__init__.py','proof/preservation_merge.py','proof/technology.py']
    refs={r['name']:r for r in contract['producer_sources']}
    for name in required:
        if name not in refs:raise ValueError('Producer source not frozen: '+name)
        p=ROOT/name;actual=file_ref(p)
        if any(actual[k]!=refs[name][k] for k in ('sha256','bytes')):raise ValueError('Physical producer changed: '+name)
        files[name]=p.read_bytes().decode('utf-8')
    files['flow/prove_template.do']=(ROOT/'proof/prove_template.do').read_bytes().decode('utf-8')
    verify_manifest(contract['golden_manifest'],ROOT.parent/'golden')
    for row in contract['golden_manifest']['files']:
        files['golden/'+row['name']]=(ROOT.parent/'golden'/row['name']).read_bytes().decode('utf-8')
    inputs=[dict(path=directory+'/'+name,sha256=file_hash(raw.encode()),bytes=len(raw.encode())) for name,raw in files.items()]
    inputs.extend({k:r[k] for k in ('path','sha256','bytes')} for r in plan['technology'])
    inputs.extend(environment['tools'])
    inputs.extend({k:r[k] for k in ('path','sha256','bytes')} for r in environment['startup_files'] if r['exists'])
    ref=contract['preparation'];actual=file_ref(ROOT.parent/ref['path'])
    if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Frozen library derivation source changed')
    preparation=load(ROOT.parent/ref['path'])
    libs={r['path']:{k:r[k] for k in ('path','sha256','bytes')} for r in plan['technology'] if r['technology_role'].startswith('liberty_')}
    if len(preparation['gzip_derivations'])!=5 or {r['source']['path']:r['source'] for r in preparation['gzip_derivations']}!=libs:
        raise ValueError('Decoded library derivations differ from the five selected inputs')
    job={'schema':'r9_physical_job_v1','kind':'physical_trial','operation_directory':directory,
       'operation_id':operation_id,'owner_id':contract['owner_id'],'execution_deadline':deadline,
       'bundle_directory':'bundle','plan':plan,'plan_sha256':file_ref(bundle/'plan.json')['sha256'],
       'golden_manifest':contract['golden_manifest'],'golden_sources':[directory+'/golden/'+r['name'] for r in contract['golden_manifest']['files']],
       'input_bindings':inputs,'gzip_derivations':preparation['gzip_derivations'],
       'startup_files':environment['startup_files']+[{'path':directory+'/enc.tcl','exists':False},{'path':directory+'/innovus_startup.tcl','exists':False}]}
    files['job.json']=canonical(job).decode()
    return files,{},job

def file_hash(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()

def consume(execution,job,control_dir):
    if execution.get('terminal') is not True:raise ValueError('Exact operation still pending')
    if execution.get('started') is not True:raise ValueError('Physical operation was not started')
    directory=Path(execution['output_dir']);state=load(directory/'state.json');request=load(directory/'request.json')
    if request!=load(Path(control_dir)/'native_request.json') or json.loads(request['input_text_files']['job.json'])!=job:
        raise ValueError('Authenticated physical request changed')
    expected_argv=[a.replace('{run_dir}',job['operation_directory']).replace('{root}',job['operation_directory'].split('/operations/')[0]) for a in request['argv']]
    if (execution.get('actual_host')!='cadpc12.ee.columbia.edu' or execution.get('actual_user')!='sh4801'
        or execution.get('remaining_owned')!=[] or state.get('remaining_owned_after_termination')!=[]
        or state.get('allocated_cpu_ids')!=list(range(8)) or state.get('operation_id')!=job['operation_id']
        or state.get('argv')!=expected_argv or execution.get('argv')!=expected_argv
        or not state.get('boot_id') or not state.get('native_process',{}).get('birth')):
        raise ValueError('Physical host, ownership, CPU or command differs')
    if state!={k:v for k,v in execution['native_state'].items() if k not in {'manager_alive_now','native_leader_alive_now','owned_alive_now'}}:
        raise ValueError('Physical terminal state changed')
    if execution.get('accepted_before_deadline') is not True:raise ValueError('Physical return missed original deadline')
    for name,body in request['input_text_files'].items():
        if (directory/name).read_bytes()!=body.encode():raise ValueError('Returned source changed: '+name)
    worker=load(directory/'worker_result.json')
    if worker.get('operation_id')!=job['operation_id'] or worker.get('plan_sha256')!=job['plan_sha256']:
        raise ValueError('Worker binding differs')
    if worker.get('identity_before_after_equal') is not True:raise ValueError('Input mutation detected')
    expected=[dict(r,actual_sha256=r['sha256'],actual_bytes=r['bytes']) for r in job['input_bindings']]
    if load(directory/'input_before.json')!=expected or load(directory/'input_after.json')!=expected:raise ValueError('Input observations differ')
    for ref in worker['artifacts']:
        relative=Path(ref['path']).relative_to(job['operation_directory']);p=directory/relative
        actual=file_ref(p)
        if any(actual[k]!=ref[k] for k in ('sha256','bytes')):raise ValueError('Worker artifact changed: '+str(relative))
    facts=load(directory/'source_facts.json')
    from admission import parse_physical
    admission=parse_physical(directory,job['plan'],facts)
    if worker.get('admission') is not None and admission.get('qualified')!=worker['admission'].get('qualified'):
        raise ValueError('Independent raw physical replay differs')
    return {'schema':'r9_physical_receipt_v1','operation_id':job['operation_id'],'role':job['plan']['role'],
       'synthetic':False,
       'plan_sha256':job['plan_sha256'],'main':job['plan']['main'],'terminal':True,'cost_final':True,
       'execution_status':worker['execution_status'],'qualified':admission.get('qualified') is True,
       'raw_replay_validated':True,'admission':admission,'worker_result':file_ref(directory/'worker_result.json'),
       'execution':execution,'native_wall_s':execution.get('elapsed_seconds'),'native_cpu_s':execution.get('cpu_seconds')}
