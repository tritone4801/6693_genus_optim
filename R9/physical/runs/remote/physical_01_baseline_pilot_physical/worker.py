"""One physical attempt, launched only by the authenticated serial supervisor.

Innovus and fresh original-to-final Conformal proof share one finite deadline.
No synthesis, retry, owner creation, transport, or process-name termination.
"""
from __future__ import annotations
import gzip
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from identity import canonical, file_ref, check_references, verify_manifest
from proof import preservation_merge, technology

INNOVUS='/tools/cadence/INNOVUS/21.16/bin/innovus'

def dump(path,value):
    Path(path).write_bytes(canonical(value))

def process_identity(pid):
    return {'pid':pid,'start_ticks':Path('/proc/%d/stat'%pid).read_text().rsplit(')',1)[1].split()[19],
            'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

def same_process(identity):
    try:return process_identity(identity['pid'])==identity
    except (FileNotFoundError,ProcessLookupError):return False

def group_processes(pgid):
    result=[]
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():continue
        try:
            tail=(entry/'stat').read_text().rsplit(')',1)[1].split()
            if int(tail[2])==pgid and tail[0]!='Z':result.append(process_identity(int(entry.name)))
        except (FileNotFoundError,ProcessLookupError,PermissionError):pass
    return result

def run_stage(operation,name,argv,deadline,env=None):
    import resource
    started=time.time(); began=time.monotonic();allowance=deadline-started
    if allowance<=0 or allowance>7140:raise ValueError('Invalid finite stage allowance')
    logpath=operation/(name+'.stdout.log');before=resource.getrusage(resource.RUSAGE_CHILDREN)
    with logpath.open('xb') as log:
        child=subprocess.Popen(argv,cwd=operation,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        identity=process_identity(child.pid)
        row={'name':name,'argv':argv,'started_at':started,'deadline':deadline,'process':identity,
             'stdout':str(logpath),'terminal':False,'execution_status':'running'}
        dump(operation/(name+'.execution.json'),row)
        timed_out=False
        while child.poll() is None:
            if time.time()>=deadline or time.monotonic()-began>=allowance:
                timed_out=True
                if same_process(identity):os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    if same_process(identity):os.killpg(child.pid,signal.SIGKILL)
                    child.wait(timeout=10)
                break
            time.sleep(.25)
    remaining=group_processes(child.pid);after=resource.getrusage(resource.RUSAGE_CHILDREN);ended=time.time()
    row.update(ended_at=ended,elapsed_s=time.monotonic()-began,exit_code=child.returncode,
       terminal=not remaining,remaining_owned=remaining,committed_before_deadline=ended<=deadline,
       execution_status='ownership_pending' if remaining else 'trial_timeout' if timed_out else 'completed' if child.returncode==0 else 'tool_error',
       cpu_seconds=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,log_sha256=file_ref(logpath)['sha256'])
    dump(operation/(name+'.execution.json'),row)
    return row

def lef_metadata(paths):
    vias={};classes={}
    for path in paths:
        text=Path(path).read_text().replace('\r\n','\n')
        for match in re.finditer(r'(?ms)^VIA\s+(\S+)(?:\s+DEFAULT)?\s*\n(.*?)^END\s+\1\s*$',text):
            layers=re.findall(r'(?m)^\s*LAYER\s+(\S+)\s*;',match[2])
            if len(layers)!=3:raise ValueError('Unknown source VIA layer structure: '+match[1])
            if match[1] in vias and vias[match[1]]!=layers:raise ValueError('Conflicting source VIA')
            vias[match[1]]=layers
        for match in re.finditer(r'(?ms)^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$',text):
            values=re.findall(r'(?m)^\s*CLASS\s+([^;]+);',match[2])
            if len(values)!=1:raise ValueError('Unknown macro class '+match[1])
            classes[match[1]]=values[0].strip()
    return vias,classes

def source_facts(operation,job,plan):
    from admission import derive_electrical_applicability
    directory=operation/'decoded_libraries';directory.mkdir(exist_ok=False)
    derived=[]
    for row in job['gzip_derivations']:
        check_references([row['source']]);target=directory/Path(row['source']['path']).name.removesuffix('.gz')
        with gzip.open(row['source']['path'],'rb') as stream:raw=stream.read()
        with target.open('xb') as stream:stream.write(raw)
        actual=file_ref(target)
        if any(actual[k]!=row['decoded'][k] for k in ('sha256','bytes')):raise ValueError('Decoded Liberty changed')
        derived.append({'source':row['source'],'decoded':actual,'transform':'gzip_decompress'})
    libs=[r['decoded']['path'] for r in derived]
    lefs=[r['path'] for r in plan['technology'] if 'LEF' in r['technology_role']]
    lib_areas={}
    for (_,cell),value in technology.liberty_cell_areas(libs).items():
        if cell in lib_areas:raise ValueError('Ambiguous Liberty cell area')
        lib_areas[cell]=value['area']
    lef_areas={cell:value['area'] for cell,value in technology.lef_cell_areas(lefs).items()}
    vias,classes=lef_metadata(lefs)
    facts={'schema':'r9_physical_source_facts_v1','technology':plan['technology'],
       'gzip_derivations':derived,'liberty_areas':lib_areas,'lef_areas':lef_areas,
       'via_layers':vias,'lef_classes':classes,'golden_manifest':job['golden_manifest'],
       'electrical_applicability':derive_electrical_applicability(libs,operation/'bundle/inputs/emitted_sdc')}
    dump(operation/'source_facts.json',facts)
    return libs,facts

def check_startup(job,operation):
    """The installed launcher has no no-init switch; bind actual startup inputs."""
    paths=[Path('/tools/cadence/INNOVUS/21.16/etc/innovus/enc.tcl'),Path.home()/'enc.tcl',
           operation/'enc.tcl',operation/'innovus_startup.tcl']
    observed=[dict(file_ref(p),exists=True) if p.is_file() else {'path':str(p),'exists':False} for p in paths]
    expected=job['startup_files']
    if observed!=expected:raise ValueError('Installed/user/operation startup sources differ')
    dump(operation/'startup_readback.json',observed)

def execute(operation):
    operation=Path(operation).resolve();os.chdir(operation)
    job=json.loads((operation/'job.json').read_bytes())
    if (job.get('schema')!='r9_physical_job_v1' or job.get('kind')!='physical_trial'
        or str(operation)!=job['operation_directory'] or operation.name!=job['operation_id']):raise ValueError('Wrong authenticated physical job')
    if (operation/'worker_result.json').exists():raise ValueError('Attempt exists; reconcile original handle')
    started=time.time();mono=time.monotonic();deadline=job['execution_deadline']
    if not 1200<=deadline-started<=7140:raise ValueError('Physical execution window invalid')
    bundle=operation/job['bundle_directory'];plan=json.loads((bundle/'plan.json').read_bytes())
    result={'schema':'r9_physical_worker_result_v1','operation_id':job['operation_id'],
       'plan_sha256':file_ref(bundle/'plan.json')['sha256'],'role':plan['role'],'started_at':started,
       'worker_process':process_identity(os.getpid()),'stages':[],'execution_status':'invalid',
       'diagnostics':[],'admission':None,'final_proof':None}
    before=None
    try:
        before=check_references(job['input_bindings']);dump(operation/'input_before.json',before)
        if result['plan_sha256']!=job['plan_sha256']:raise ValueError('Plan identity mismatch')
        verify_manifest(job['golden_manifest'],operation/'golden');check_startup(job,operation)
        libraries,facts=source_facts(operation,job,plan)
        env=dict(os.environ,R9_PHYSICAL_RUNTIME_READY='1',R9_PHYSICAL_OWNER_ID=job['owner_id'],
            R9_PHYSICAL_PLAN_SHA256=job['plan_sha256'],R9_PHYSICAL_EXECUTION_DEADLINE=str(int(deadline-900)))
        argv=[INNOVUS,'-stylus','-no_gui','-batch','-abort_on_error','-wait','0',
              '-files',str(bundle/'run.tcl'),'-log',str(operation/'innovus')]
        stage=run_stage(operation,'innovus',argv,deadline-900,env);result['stages'].append(stage)
        if stage['execution_status']!='completed' or not stage['committed_before_deadline']:
            result['execution_status']=stage['execution_status'];return result
        final=bundle/'output/sha256.postroute.v';result['netlist']=file_ref(final)
        binding=preservation_merge.prepare_proof(operation,operation/'final_proof','sha256',job['golden_sources'],final,libraries,'production')
        stage=run_stage(operation,'final_proof',binding['argv'],min(deadline,time.time()+900));result['stages'].append(stage)
        verdict=preservation_merge.parse_receipt(operation/'final_proof.stdout.log',binding,stage)
        dump(operation/'final_proof.validation.json',verdict);result['final_proof']=verdict
        if file_ref(final)!=result['netlist']:raise ValueError('Final netlist mutated during proof')
        from admission import parse_physical
        result['admission']=parse_physical(operation,plan,facts)
        result['execution_status']='completed' if result['admission'].get('qualified') else 'physical_unqualified'
    except (ValueError,OSError,KeyError,TimeoutError) as error:result['diagnostics'].append(str(error))
    finally:
        try:
            after=check_references(job['input_bindings']);dump(operation/'input_after.json',after)
            result['identity_before_after_equal']=before==after
            if before!=after:result['execution_status']='invalid';result['diagnostics'].append('Bound source changed')
        except (ValueError,OSError,KeyError) as error:
            result['identity_before_after_equal']=False;result['diagnostics'].append(str(error));result['execution_status']='invalid'
        result.update(ended_at=time.time(),complete_worker_wall_s=time.monotonic()-mono)
        if result['ended_at']>deadline:result['execution_status']='budget_exhausted'
        # The outer supervisor continues writing its state after this worker
        # returns. Bind only our completed inputs/tool outputs here.
        paths={operation/'job.json'}
        for row in job['input_bindings']:
            p=Path(row['path'])
            if p.is_relative_to(operation) and p.is_file():paths.add(p)
        for name in ('bundle/output','final_proof'):
            paths.update(p for p in (operation/name).rglob('*') if p.is_file())
        for name in ('input_before.json','input_after.json','startup_readback.json','source_facts.json',
                     'innovus.execution.json','innovus.stdout.log','final_proof.execution.json',
                     'final_proof.stdout.log','final_proof.validation.json'):
            if (operation/name).is_file():paths.add(operation/name)
        result['artifacts']=[dict(file_ref(p),kind=p.name) for p in sorted(paths)]
        dump(operation/'worker_result.json',result)
    return result

if __name__=='__main__':
    result=execute(sys.argv[1]);print(json.dumps({'operation_id':result['operation_id'],'execution_status':result['execution_status']}))
    sys.exit(0 if result['execution_status']=='completed' else 1)
