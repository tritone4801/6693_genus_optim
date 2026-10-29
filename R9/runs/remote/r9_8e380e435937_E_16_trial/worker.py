"""Single operation R9 native worker. Only a registered RemoteRunner launches it.

No retry, owner creation, remote transfer, policy repair, or parallel EDA.
All descendants are also owned by the outer authenticated native supervisor.
"""
from __future__ import annotations
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

try:
    from .identity import canonical, check_references, digest, file_ref, precheck_key, verify_manifest
    from .scientific import metrics, preservation_merge, technology
except ImportError:
    from identity import canonical, check_references, digest, file_ref, precheck_key, verify_manifest
    from scientific import metrics, preservation_merge, technology

def dump(path, value):
    Path(path).write_bytes(canonical(value))

def process_identity(pid):
    return {'pid': pid, 'start_ticks': Path('/proc/%d/stat'%pid).read_text().rsplit(')',1)[1].split()[19],
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

def same_process(identity):
    try:
        return process_identity(identity['pid']) == identity
    except (FileNotFoundError, ProcessLookupError):
        return False

def group_processes(pgid):
    """Observe a stage's process group; do not kill by names or broad patterns."""
    members=[]
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            tail=(entry/'stat').read_text().rsplit(')',1)[1].split()
            if int(tail[2])==pgid and tail[0]!='Z':
                members.append(process_identity(int(entry.name)))
        except (FileNotFoundError,ProcessLookupError,PermissionError):
            continue
    return members

def run_stage(operation, name, argv, deadline, input_identity=None):
    """Monotonic + UTC cutoff. Termination targets only our still-identical child."""
    started = time.time(); began = time.monotonic()
    allowance = min(deadline - started, 1800 if name == 'synthesis' else 900)
    if allowance <= 0:
        raise TimeoutError('No remaining stage execution allowance')
    stdout = operation/(name+'.stdout.log')
    before_cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    with stdout.open('xb') as log:
        child = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        identity = process_identity(child.pid)
        row = {'name':name, 'argv':argv, 'started_at':started, 'deadline':deadline,
               'process':identity, 'stdout':str(stdout), 'terminal':False,
               'input_identity':input_identity or {}}
        dump(operation/(name+'.execution.json'),row)
        timeout = False
        while child.poll() is None:
            if time.monotonic()-began >= allowance or time.time() >= deadline:
                timeout = True
                if same_process(identity):
                    os.killpg(child.pid,signal.SIGTERM)
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    if same_process(identity):
                        os.killpg(child.pid,signal.SIGKILL)
                    child.wait(timeout=10)
                break
            time.sleep(min(.25, max(.01, allowance-(time.monotonic()-began))))
    after_cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    remaining=group_processes(child.pid)
    row.update(ended_at=time.time(),elapsed_s=time.monotonic()-began,exit_code=child.returncode,
               terminal=not remaining,remaining_stage_owned=remaining,
               execution_status='ownership_pending' if remaining else 'trial_timeout' if timeout else 'completed' if child.returncode==0 else 'tool_error',
               cpu_seconds=after_cpu.ru_utime+after_cpu.ru_stime-before_cpu.ru_utime-before_cpu.ru_stime,
               log_sha256=file_ref(stdout)['sha256'])
    dump(operation/(name+'.execution.json'),row)
    return row

def decode_libraries(operation, job):
    directory = operation/'decoded_libraries'; directory.mkdir(exist_ok=False)
    derived=[]
    for row in job['gzip_derivations']:
        check_references([row['source']])
        target=directory/Path(row['source']['path']).name.removesuffix('.gz')
        with gzip.open(row['source']['path'],'rb') as stream:
            raw=stream.read()
        if hashlib.sha256(raw).hexdigest()!=row['decoded']['sha256'] or len(raw)!=row['decoded']['bytes']:
            raise ValueError('Lossless source-library derivation identity changed')
        with target.open('xb') as stream:
            stream.write(raw)
        derived.append({'source':row['source'],'decoded':file_ref(target),'transform':'gzip_decompress'})
    dump(operation/'gzip_derivations.json',derived)
    libraries=[r['decoded']['path'] for r in derived]
    areas=technology.liberty_cell_areas(libraries)
    lefs=technology.lef_cell_areas(job['lef_paths'])
    dump(operation/'technology_facts.json',{
        'schema':'r9_remote_technology_facts_v1','technology_manifest':job['technology_manifest'],
        'gzip_derivations':derived,
        'liberty_areas':[dict(v,library=k[0],cell=k[1]) for k,v in sorted(areas.items())],
        'lef_areas':[dict(v,cell=k) for k,v in sorted(lefs.items())]})
    return libraries,areas

def prepare_rtl_precheck(operation,job,libraries):
    """Concatenation preserves source bytes and order; no logic transformation."""
    merged=operation/'candidate_full.v'
    with merged.open('xb') as stream:
        for source in job['candidate_sources']:
            stream.write(Path(source).read_bytes()+b'\n')
    binding=preservation_merge.prepare_proof(operation,operation/'precheck','sha256',
        job['golden_sources'],merged,libraries,job.get('diagnostic_role') or 'production')
    # RTL is read in the same SV09 language on both sides. Final mapped-netlist
    # proof retains the original Verilog95 revised policy.
    dofile=Path(binding['dofile']['path'])
    raw=dofile.read_text().replace(' -verilog95 -noelaborate -Revised',' -sv09 -noelaborate -Revised')
    dofile.write_bytes(raw.encode())
    binding['dofile']=preservation_merge.bound(dofile)
    binding['revised_source_manifest']=job['candidate_manifest']
    binding['semantics']['revised_language']='sv09 (candidate RTL)'
    dump(operation/'precheck/binding.json',binding)
    return binding

def proof_stage(operation,name,binding,deadline):
    execution=run_stage(operation,name,binding['argv'],deadline,{
        'golden_source_hashes':[r['sha256'] for r in binding['golden_sources']],
        'netlist_sha256':binding['netlist']['sha256'],'dofile_sha256':binding['dofile']['sha256']})
    verdict=preservation_merge.parse_receipt(operation/(name+'.stdout.log'),binding,
        dict(execution,remaining_owned=[],committed_before_deadline=execution['ended_at']<=deadline))
    dump(operation/(name+'.validation.json'),verdict)
    return execution,verdict

def qualification_satisfied(role,precheck,stages):
    """A partial counterexample is retained, but cannot qualify the toolchain."""
    verdict=precheck.get('validation',{})
    expected=(precheck.get('status')=='pass' if role=='positive_reference'
              else role=='negative_control' and verdict.get('expected_negative_control') is True)
    if not (expected and verdict.get('normal_completion') is True and len(stages)==1
            and stages[0]['name']=='precheck' and stages[0].get('terminal') is True):
        return False
    stage=stages[0]
    if role=='negative_control':
        return bool(verdict.get('completion_basis')=='declared_error_output_noneq_only_exit16_full_reports_v1'
            and verdict.get('native_exit_code')==16 and verdict.get('public_output_bits')==33
            and stage.get('execution_status')=='tool_error' and stage.get('exit_code')==16)
    return stage.get('execution_status')=='completed' and stage.get('exit_code')==0


def execute(operation):
    operation=Path(operation).resolve(); os.chdir(operation)
    job=json.loads((operation/'job.json').read_bytes())
    if job.get('schema')!='r9_native_job_v1' or job.get('kind') not in ('trial','qualification'):
        raise ValueError('Explicit R9 native job required')
    # One-shot worker is bound to the operation directory by authenticated job.
    if str(operation)!=job['operation_directory'] or operation.name!=job['operation_id']:
        raise ValueError('Operation path/identity mismatch')
    if (operation/'worker_result.json').exists():
        raise ValueError('Worker result already exists; reconcile original operation, never retry')
    started=time.time(); began=time.monotonic()
    result={'schema':'r9_native_worker_result_v1','operation_id':job['operation_id'],
        'binding':job['binding'],'started_at':started,'stages':[],
        'execution_status':'invalid','proof_precheck':{'status':'not_run'},
        'final_proof':None,'measurement':None,'diagnostics':[],
        'worker_process':process_identity(os.getpid())}
    execution_deadline=min(job['execution_deadline'],started+2940)
    proof_remaining=900.0
    before=None
    try:
        before=check_references(job['input_bindings']); dump(operation/'input_before.json',before)
        verify_manifest(job['golden_manifest'],operation/'golden')
        verify_manifest(job['candidate_manifest'],operation/'candidate')
        libraries,areas=decode_libraries(operation,job)
        key=precheck_key(job['golden_manifest'],job['candidate_manifest'],job['binding']['content'])
        precheck={'golden_sources_sha256':job['golden_manifest']['sha256'],
                  'candidate_sources_sha256':job['candidate_manifest']['sha256'],'cache_key':key}
        if job['kind']=='trial' and job['golden_manifest']['sha256']==job['candidate_manifest']['sha256']:
            precheck.update(status='identity',evidence='independently pinned exact ordered bytes')
        else:
            binding=prepare_rtl_precheck(operation,job,libraries)
            stage,verdict=proof_stage(operation,'precheck',binding,min(execution_deadline,time.time()+proof_remaining))
            result['stages'].append(stage); proof_remaining-=stage['elapsed_s']
            precheck.update(status='pass' if verdict.get('qualified') else verdict['preservation_status'],validation=verdict)
        result['proof_precheck']=precheck
        if job['kind']=='qualification':
            result['qualification_pass']=qualification_satisfied(job['diagnostic_role'],precheck,result['stages'])
            result['execution_status']='completed' if result['qualification_pass'] else 'invalid'
            return result
        if precheck['status'] not in ('pass','identity'):
            result['execution_status']='precheck_failed' if precheck['status']=='mismatch' else 'proof_unknown'
            return result
        if any(not s['terminal'] for s in result['stages']):
            result['execution_status']='ownership_pending'; return result
        stage=run_stage(operation,'synthesis',job['synthesis_argv'],min(execution_deadline,time.time()+1800),{
            'candidate_sources_sha256':job['candidate_manifest']['sha256'],
            'technology_sha256':job['technology_manifest']['sha256']})
        result['stages'].append(stage)
        if stage['execution_status']!='completed':
            result['execution_status']=stage['execution_status']; return result
        final=operation/'native/final.v'
        if not final.is_file() or (operation/'native/native_complete.txt').read_text().strip()!='SHA_NATIVE_MEASUREMENT_COMPLETE':
            raise ValueError('Genus did not produce a completed final mapped netlist')
        result['netlist']=file_ref(final)
        # A parser error is preserved but cannot suppress the final proof.
        try:
            measurement=metrics.parse_native_run(operation/'native',expected_identity=job['expected_identity'],
                library_paths=libraries,lef_paths=job['lef_paths'])
            policy=metrics.native_policy_facts(operation/'native',libraries)
            if any(policy[k]!=job['frozen_policy'][k] for k in ('cells','dont_use_cells','scan_policy')):
                raise ValueError('Frozen dont-use/transform policy differs')
            result['measurement']=measurement; result['policy']=policy
            leaves=metrics._native_table(operation/'native/leaf_cells.tsv',['instance','lib_cell','native_area'])
            rows=[]
            for leaf in leaves:
                _,lib,cell=leaf['lib_cell'].split('/')
                rows.append({'instance':leaf['instance'],'cell_type':cell,
                             'area_library_area':areas[(lib,cell)]['area']})
            dump(operation/'leaf_areas.json',rows)
        except (ValueError,OSError,KeyError) as error:
            result['diagnostics'].append('measurement: '+str(error))
        if proof_remaining<=0:
            result['execution_status']='proof_unknown'; return result
        binding=preservation_merge.prepare_proof(operation,operation/'final_proof','sha256',
            job['golden_sources'],final,libraries,'production')
        stage,verdict=proof_stage(operation,'final_proof',binding,min(execution_deadline,time.time()+proof_remaining))
        result['stages'].append(stage); result['final_proof']=verdict
        if file_ref(final)!=result['netlist']:
            raise ValueError('Final netlist changed during proof')
        result['execution_status']='completed' if result['measurement'] is not None and verdict.get('qualified') else 'invalid'
        return result
    except (ValueError,OSError,KeyError,TimeoutError) as error:
        result['diagnostics'].append(str(error))
        return result
    finally:
        try:
            after=check_references(job['input_bindings']); dump(operation/'input_after.json',after)
            result['identity_before_after_equal']=before==after
            if before!=after:
                result['execution_status']='invalid'; result['diagnostics'].append('Input identity changed during operation')
            verify_manifest(job['golden_manifest'],operation/'golden')
            verify_manifest(job['candidate_manifest'],operation/'candidate')
        except (ValueError,OSError,KeyError) as error:
            result['identity_before_after_equal']=False; result['execution_status']='invalid'
            result['diagnostics'].append(str(error))
        result.update(ended_at=time.time(),complete_worker_wall_s=time.monotonic()-began,
            proof_wall_s=sum(r['elapsed_s'] for r in result['stages'] if r['name']!='synthesis'))
        if result['proof_wall_s']>900 or result['ended_at']>job['execution_deadline']:
            result['execution_status']='budget_exhausted'
        dump(operation/'worker_result.json',result)

def main():
    result=execute(sys.argv[1])
    return 0 if result['execution_status']=='completed' else 2

if __name__=='__main__':
    raise SystemExit(main())
