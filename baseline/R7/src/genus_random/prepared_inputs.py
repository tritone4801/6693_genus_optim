"""Bounded read-only input inspection and offline full-worker admission.

Only an explicit input list is read. No directories, output files, subprocesses
or EDA are created by inspect_inputs; the controller retains stdout/execution.
"""
from pathlib import Path
import hashlib,json,os,socket,time
from .technology_identity import technology_input_identity, model_setup_identity, verified_content


def inspect_inputs(spec):
    import pwd
    version4 = spec.get('schema') == 'sha256_readonly_inputs_spec_v4'
    deadline = spec.get('deadline_utc')
    def observe(row):
        path=Path(row['path']);before=path.stat()
        actual=verified_content(row,resolve=lambda r:Path(r['path']),deadline=deadline)['sha256']
        after=path.stat()
        if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):
            raise ValueError('Declared input changed during read-only observation')
        return dict(row,actual_sha256=actual,bytes=after.st_size,dev=after.st_dev,ino=after.st_ino,
                    resolved_path=str(path.resolve()))
    if len(spec.get('inputs',[]))!=14 or len(spec.get('tools',[]))!=3:
        raise ValueError('Exactly four RTL/ten technology and three tool inputs required')
    started=time.time()
    result={'schema':'sha256_readonly_inputs_snapshot_v4' if version4 else 'sha256_readonly_inputs_snapshot_v3','observed_utc':started,
        'host':socket.getfqdn(),'user':pwd.getpwuid(os.getuid()).pw_name,'uid':os.getuid(),
        'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        'inputs':[observe(row) for row in spec['inputs']],'tools':[observe(row) for row in spec['tools']],
        'status':'complete','EDA_started':False,'writes':0,'elapsed_seconds':time.time()-started}
    if any(r['sha256']!=r['actual_sha256'] for r in result['inputs']+result['tools']):
        raise ValueError('Declared native input/tool differs')
    if version4:
        tech=technology_input_identity(spec['inputs'],resolve=lambda r:Path(r['path']),
            load_order=spec['technology_load_order'],deadline=deadline)
        setup=model_setup_identity(spec['model_setup'],resolve=lambda r:Path(r['path']),
            technology_input_sha256=tech['technology_input_sha256'],deadline=deadline)
        result.update(**{k:v for k,v in tech.items() if k!='schema'},**setup,model_setup_manifest=spec['model_setup'])
        result['elapsed_seconds']=time.time()-started
    return result


def native_input_rows(inputs,environment):
    external=environment.get('external_inputs',{})
    rows=[]
    for row in inputs:
        if not row['target'].startswith('vendor/'):continue
        remote=external.get(row['target'])
        if not isinstance(remote,dict) or remote.get('sha256')!=row['sha256']:
            raise ValueError('Full worker needs an exact external readonly mapping: '+row['target'])
        path=remote.get('path')
        if not isinstance(path,str) or not path.startswith('/') or any(x in path for x in ('{','}','\n','\r')) or '..' in path.split('/'):
            raise ValueError('Canonical native readonly input path required')
        rows.append({'target':row['target'],'path':path,'sha256':row['sha256'],
            **({'technology_role':row['technology_role']} if 'technology_role' in row else {})})
    if len(rows)!=14 or len({r['target'] for r in rows})!=14:
        raise ValueError('Exact fourteen scientific input mappings required')
    return rows


def validate_prepared_inputs(root,environment,inputs,tools,*,path_mappings=None,deadline=None):
    """Minimal deployment is insufficient; reject before consuming a trial."""
    from . import contracts as c
    rows=native_input_rows(inputs,environment)
    prepared=c._load(environment['prepared_environment'],root,path_mappings)
    if not prepared.get('native_input_verification'):
        raise ValueError('Resource-only deployment has no complete readonly worker input verification')
    verification=c._load(prepared['native_input_verification'],root,path_mappings)
    version4=verification.get('schema')=='sha256_readonly_input_verification_v4'
    if verification.get('schema') not in {'sha256_readonly_input_verification_v3','sha256_readonly_input_verification_v4'}:
        raise ValueError('Actual readonly full-worker input verification required')
    raw_path=c._ref(verification['raw_stdout'],root,path_mappings)
    execution=c._load(verification['execution'],root,path_mappings)
    if (execution.get('execution_status')!='completed' or execution.get('exit_code')!=0
            or execution.get('terminal') is not True or execution.get('remaining_owned')!=[]
            or execution.get('accepted_before_deadline') is not True
            or execution.get('stdout_sha256')!=c._sha(raw_path)):
        raise ValueError('Readonly native input observation execution is incomplete/unbound')
    raw=json.loads(raw_path.read_text())
    expected_tools=[{'role':name,'path':row['executable'],'sha256':row['sha256']} for name,row in tools.items()]
    context=environment['resource_admission_context']
    if (raw.get('schema')!=('sha256_readonly_inputs_snapshot_v4' if version4 else 'sha256_readonly_inputs_snapshot_v3') or raw.get('status')!='complete'
            or raw.get('writes')!=0 or raw.get('EDA_started') is not False
            or any(raw.get(k)!=context.get(k) for k in ('host','user','uid','boot_id'))):
        raise ValueError('Readonly input source authority differs')
    for key,expected in [('inputs',rows),('tools',expected_tools)]:
        actual=raw.get(key)
        if not isinstance(actual,list) or len(actual)!=len(expected):raise ValueError('Incomplete actual native '+key)
        for measured,wanted in zip(actual,expected):
            if any(measured.get(k)!=v for k,v in wanted.items()) or measured.get('actual_sha256')!=wanted['sha256']:
                raise ValueError('Actual native '+key+' identity differs')
    identity={}
    if version4:
        resolve=lambda r:c._path(r['path'],root,path_mappings)
        technology=technology_input_identity(inputs,resolve=resolve,
            load_order=environment['technology_load_order'],deadline=deadline)
        setup=model_setup_identity(environment['model_setup'],resolve=resolve,
            technology_input_sha256=technology['technology_input_sha256'],deadline=deadline)
        # Snapshot input hashes were checked against each expected native row
        # above; recompute the expected projection from current local bytes.
        if (raw.get('technology_inputs')!=technology['technology_inputs']
                or raw.get('technology_load_order')!=technology['technology_load_order']
                or raw.get('technology_input_sha256')!=technology['technology_input_sha256']
                or raw.get('model_setup')!=setup['model_setup']
                or raw.get('model_setup_sha256')!=setup['model_setup_sha256']):
            raise ValueError('Prepared actual technology/setup identity differs')
        # Recompute the observation's setup semantics using explicitly mapped
        # content copies. A native deployment path is not scientific identity.
        manifest=raw.get('model_setup_manifest',{})
        expected=environment['model_setup']
        refs=[expected['loading_script']]+([expected['layer_map']] if expected['layer_map'] else [])
        known={r['sha256']:r for r in refs}
        def resolve_setup(row):
            if row.get('sha256') not in known:raise ValueError('Unbound actual prepared setup dependency')
            return resolve(known[row['sha256']])
        observed=model_setup_identity(manifest,resolve=resolve_setup,
            technology_input_sha256=technology['technology_input_sha256'],deadline=deadline)
        if observed!=setup:raise ValueError('Prepared setup manifest differs from actual bound model setup')
        identity={**technology,**setup}
    return {'native_rows':rows,'raw_stdout':verification['raw_stdout'],'execution':verification['execution'],**identity}


if __name__=='__main__':
    import sys
    specification=json.loads(sys.argv[1] if len(sys.argv)>1 else sys.stdin.read())
    print(json.dumps(inspect_inputs(specification),sort_keys=True))
