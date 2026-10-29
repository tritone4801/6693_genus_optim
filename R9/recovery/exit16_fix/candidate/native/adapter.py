"""R9 native payload builder and raw-evidence consumer; no implicit launch.

The campaign owns admission, RemoteRunner, clock, ledger, and reconciliation.
`--dry-run` constructs a payload locally; it never accesses SSH or Cadence.
"""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

if __package__ in (None, ''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native.identity import (SOURCE_ORDER, CONTENT_KEYS, canonical, digest, file_ref,
    source_manifest, content_manifest, precheck_key, finite, require_digest)
from native.scientific import metrics, preservation_merge

ROOT=Path(__file__).resolve().parents[1]
R8=ROOT.parent/'R8'
NOMINAL_LOAD=2.5727120000000004e-15
PHASES={'baseline','screen_and_refine','confirmation','qualification'}

def load(path):
    return json.loads(Path(path).read_bytes())

def _text(path):
    return Path(path).read_bytes().decode('utf-8')

def _ref(path,raw):
    return {'path':path,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}

def _safe_remote(path):
    if not isinstance(path,str) or not path.startswith('/') or '..' in path.split('/') or any(c.isspace() or c in '\\{}[]$;"' for c in path):
        raise ValueError('Explicit canonical remote path required')
    return path

def producer_files():
    files={'worker.py':ROOT/'native/worker.py','identity.py':ROOT/'native/identity.py'}
    for path in sorted((ROOT/'native/scientific').glob('*.py')):
        files['scientific/'+path.name]=path
    files.update({'synthesize.tcl':R8/'flow/synthesize.tcl',
                  'flow/prove_template.do':R8/'flow/prove_sha_state_mapping.do'})
    return files

def producer_manifest():
    """All current R9 source/config producers plus unchanged historical Tcl."""
    paths={str(path.relative_to(ROOT)).replace('\\','/'):path for directory in
           ('native','rtl_tools','protocol','tools','runtime')
           for path in sorted((ROOT/directory).rglob('*'))
           if path.is_file() and path.suffix in ('.py','.tcl','.do') and '__pycache__' not in path.parts}
    for name,path in producer_files().items():
        if not path.is_relative_to(ROOT):
            paths['R8/'+str(path.relative_to(R8)).replace('\\','/')]=path
    return content_manifest([dict(file_ref(path),name=name) for name,path in sorted(paths.items())])

def technology_manifest(selected, preparation):
    rows=[]
    for i,row in enumerate(selected['inputs']):
        rows.append(dict(row,name='selected/%02d/%s'%(i,PurePosixPath(row['path']).name)))
    for name in ('loading_script','layer_map'):
        rows.append(dict(selected[name],name=name))
    identity=content_manifest(rows)
    body={'files':identity['files'],'gzip_derivations':[
        {'source_sha256':r['source']['sha256'],'decoded':{k:r['decoded'][k] for k in ('sha256','bytes')}}
        for r in preparation['gzip_derivations']],
        'model_setup_sha256':selected['model_setup_sha256'],
        'frozen_cell_policy_sha256':digest(preparation['frozen_policy'])}
    return dict(body,schema='r9_technology_content_v1',sha256=digest(body))

def recipe_configuration(recipe):
    expected={'MMM':('medium','medium','medium'),'MME':('medium','medium','extreme'),
              'HHE':('high','high','extreme')}
    name=recipe.get('recipe_id')
    if name not in expected:
        raise ValueError('Only predeclared main recipes MMM/MME/HHE are admitted')
    config=dict(zip(('syn_generic_effort','syn_map_effort','syn_opt_effort'),expected[name]))
    if any(recipe.get(k)!=v for k,v in config.items()):
        raise ValueError('Named recipe effort mismatch')
    raw=json.dumps({k:v for k,v in recipe.items() if k!='recipe_sha256'},sort_keys=True,separators=(',',':')).encode()
    if hashlib.sha256(raw).hexdigest()!=recipe.get('recipe_sha256'):
        raise ValueError('Recipe content changed')
    if recipe.get('retime') is not False or recipe.get('lp_insert_clock_gating') is not False or recipe.get('additional_incremental_passes')!=0:
        raise ValueError('Forbidden recipe transformation')
    return config

def build_payload(*,preparation,selected,run_id,recipe,golden_dir,candidate_dir,
                  remote_root,binding,execution_deadline,kind='trial',diagnostic_role=None):
    if not re.fullmatch(r'r9_[A-Za-z0-9_.-]{1,80}',run_id):
        raise ValueError('Unique R9 run identity required')
    if kind not in ('trial','qualification') or binding.get('phase') not in PHASES:
        raise ValueError('Explicit job kind and phase required')
    if (kind=='qualification') != (binding['phase']=='qualification'):
        raise ValueError('Qualification fixtures cannot be relabelled candidate trials')
    if kind=='qualification' and diagnostic_role not in ('positive_reference','negative_control'):
        raise ValueError('Predetermined diagnostic role required')
    for name in ('campaign_id','epoch_id','owner_id','role'):
        if not isinstance(binding.get(name),str) or not binding[name]:
            raise ValueError('Missing execution binding: '+name)
    for name in CONTENT_KEYS:
        require_digest(binding['content'][name],name)
    finite(execution_deadline,'execution_deadline')
    operation=run_id+('_trial' if kind=='trial' else '_fixture')
    directory=_safe_remote(remote_root).rstrip('/')+'/operations/'+operation
    pinned=load(ROOT/'config/source_provenance.json')['golden_source_order']
    golden=source_manifest(golden_dir,pinned=pinned)
    candidate=source_manifest(candidate_dir)
    config=recipe_configuration(recipe)
    if binding['candidate']['sources_sha256']!=candidate['sha256'] or any(binding['candidate'][k]!=recipe[k] for k in ('recipe_id','recipe_sha256')):
        raise ValueError('Candidate/recipe identity differs from frozen operation')
    tech=technology_manifest(selected,preparation)
    if tech['sha256']!=binding['content']['technology_sha256']:
        raise ValueError('Technology content changed under the model name')
    producer=producer_manifest()
    if producer['sha256']!=binding['content']['producer_sha256']:
        raise ValueError('Producer changed; qualification and contract must be refreshed')
    files={name:_text(path) for name,path in producer_files().items()}
    for role,path in (('golden',Path(golden_dir)),('candidate',Path(candidate_dir))):
        for name in SOURCE_ORDER:
            files[role+'/'+name]=_text(path/name)
    refs=[dict(r) for r in selected['inputs']]+[selected[k] for k in ('loading_script','layer_map')]+list(preparation['tools'])
    refs += [_ref(directory+'/'+name,body.encode()) for name,body in files.items()]
    if len({r['path'] for r in refs})!=len(refs):
        raise ValueError('Duplicate input binding')
    for row in refs:
        _safe_remote(row['path']); require_digest(row['sha256'],'input')
    sources=[directory+'/candidate/'+n for n in SOURCE_ORDER]
    goldens=[directory+'/golden/'+n for n in SOURCE_ORDER]
    job={'schema':'r9_native_job_v1','kind':kind,'operation_id':operation,'run_id':run_id,
         'operation_directory':directory,'binding':binding,'execution_deadline':execution_deadline,
         'diagnostic_role':diagnostic_role,'golden_manifest':golden,'candidate_manifest':candidate,
         'golden_sources':goldens,'candidate_sources':sources,'input_bindings':refs,
         'producer_manifest':producer,'technology_manifest':tech,'model_setup_sha256':selected['model_setup_sha256'],
         'selected_technology':selected,
         'gzip_derivations':preparation['gzip_derivations'],'lef_paths':[r['path'] for r in selected['inputs'][5:9]],
         'frozen_policy':preparation['frozen_policy'],'recipe':recipe,
         'synthesis_argv':['/tools/cadence/GENUS/21.16/bin/genus','-no_gui','-batch','-files',directory+'/synthesize.tcl'],
         'expected_identity':{'top':'sha256','configuration':config,'period_s':1e-9,
             'output_load_F':NOMINAL_LOAD,'ordered_sources':sources,'input_bindings':refs}}
    env={'SHA_ROOT':remote_root,'SHA_OUT':directory+'/native','SHA_TOP':'sha256','SHA_CLOCK':'clk',
         'SHA_RESET':'reset_n','SHA_RESET_KIND':'asynchronous_active_low','SHA_SOURCES':' '.join(sources),
         'SHA_PERIOD_S':'1e-9','SHA_LOAD_F':str(NOMINAL_LOAD),'SHA_GENERIC':config['syn_generic_effort'],
         'SHA_MAP':config['syn_map_effort'],'SHA_OPT':config['syn_opt_effort'],
         'SHA_LIBRARIES':' '.join(r['path'] for r in selected['inputs'][:5]),
         'SHA_LEFS':' '.join(r['path'] for r in selected['inputs'][5:9]),'SHA_QRC':selected['inputs'][9]['path'],
         'SHA_MODEL_SETUP_TCL':selected['loading_script']['path'],'SHA_MODEL_LAYER_MAP':selected['layer_map']['path'],
         'SHA_MODEL_SETUP_SHA256':selected['model_setup_sha256'],'SHA_INTERCONNECT_MODE':'ple'}
    files['job.json']=canonical(job).decode()
    return operation,files,env,job

def _timestamp(value):
    if isinstance(value,str):
        return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
    return finite(value,'timestamp')

def validate_observation(execution,job,control_dir):
    """Authenticate remote request, process birth, inputs, original deadline."""
    if execution.get('terminal') is not True:
        raise ValueError('Operation is unresolved; reconcile the same process, never restart')
    directory=Path(execution['output_dir'])
    state=load(directory/'state.json'); request=load(directory/'request.json')
    original=load(Path(control_dir)/'native_request.json')
    if request!=original or request['operation_id']!=job['operation_id']:
        raise ValueError('Authenticated operation request changed')
    if json.loads(request['input_text_files']['job.json'])!=job:
        raise ValueError('Actual job differs from frozen payload')
    expected_argv=[a.replace('{run_dir}',job['operation_directory']).replace('{root}',job['operation_directory'].split('/operations/')[0]) for a in request['argv']]
    if (execution.get('actual_host')!='cadpc12.ee.columbia.edu' or execution.get('actual_user')!='sh4801'
        or execution.get('remaining_owned')!=[] or state.get('remaining_owned_after_termination')!=[]
        or state.get('operation_id')!=job['operation_id'] or state.get('allocated_cpu_ids')!=list(range(8))
        or state.get('argv')!=expected_argv or execution.get('argv')!=expected_argv
        or not state.get('boot_id') or not state.get('native_process',{}).get('pid')
        or not state.get('native_process',{}).get('birth')):
        raise ValueError('Native host/process/CPU/cleanup binding differs')
    reported={k:v for k,v in execution.get('native_state',{}).items()
              if k not in {'manager_alive_now','native_leader_alive_now','owned_alive_now'}}
    if state!=reported:
        raise ValueError('Native terminal state differs from authenticated observation')
    for name,body in request['input_text_files'].items():
        if (directory/name).read_bytes()!=body.encode():
            raise ValueError('Downloaded input differs: '+name)
    if state.get('ended_utc') and _timestamp(state['ended_utc'])>request['deadline_utc']:
        raise ValueError('Native execution exceeded original deadline')
    before=load(directory/'input_before.json'); after=load(directory/'input_after.json')
    expected=[dict(r,actual_sha256=r['sha256'],actual_bytes=r['bytes']) for r in job['input_bindings']]
    if before!=expected or after!=expected:
        raise ValueError('Bound input bytes did not remain unchanged')
    return directory,state,request

def consume_trial(execution,job,control_dir):
    """Replay real source tables + raw reports; never trust worker PASS alone."""
    directory,state,request=validate_observation(execution,job,control_dir)
    result=load(directory/'worker_result.json')
    if result['operation_id']!=job['operation_id'] or result['binding']!=job['binding'] or not result.get('identity_before_after_equal'):
        raise ValueError('Worker identity/result mismatch')
    mappings={job['operation_directory']:str(directory),'/homes'+job['operation_directory']:str(directory)}
    facts=load(directory/'technology_facts.json')
    if facts['technology_manifest']!=job['technology_manifest']:
        raise ValueError('Source technology facts have a different content identity')
    derived=load(directory/'gzip_derivations.json')
    if derived!=facts['gzip_derivations'] or len(derived)!=len(job['gzip_derivations']):
        raise ValueError('Library derivation receipt differs')
    for actual,wanted in zip(derived,job['gzip_derivations']):
        if actual['source']!=wanted['source'] or any(actual['decoded'][k]!=wanted['decoded'][k] for k in ('sha256','bytes')):
            raise ValueError('Decoded source-library identity differs')
    external={r['decoded']['path']:r['decoded']['sha256'] for r in derived}
    tables={'liberty':{(r['library'],r['cell']):{k:v for k,v in r.items() if k not in ('library','cell')} for r in facts['liberty_areas']},
            'lef':{r['cell']:{k:v for k,v in r.items() if k!='cell'} for r in facts['lef_areas']}}
    for stage in result['stages']:
        if load(directory/(stage['name']+'.execution.json'))!=stage:
            raise ValueError('Stage execution receipt changed')
        if stage['ended_at']>stage['deadline'] or stage['deadline']>job['execution_deadline']:
            raise ValueError('Stage exceeded original execution allowance')
        if file_ref(directory/(stage['name']+'.stdout.log'))['sha256']!=stage['log_sha256']:
            raise ValueError('Stage raw log changed')
        if stage['name'] in ('precheck','final_proof'):
            binding=load(directory/stage['name']/'binding.json')
            if [r['sha256'] for r in binding['golden_sources']]!=[r['sha256'] for r in job['golden_manifest']['files']]:
                raise ValueError('Proof golden was replaced with candidate')
            if {r['path']:r['sha256'] for r in binding['libraries']}!=external:
                raise ValueError('Proof library set differs')
            proved=preservation_merge.parse_receipt(directory/(stage['name']+'.stdout.log'),binding,
                dict(stage,remaining_owned=[],committed_before_deadline=stage['ended_at']<=stage['deadline']),
                path_mappings=mappings,verified_external=external)
            old=result['proof_precheck'].get('validation') if stage['name']=='precheck' else result['final_proof']
            for key in ('qualified','preservation_status','evidence_status','public_output_bits','native_counts'):
                if proved.get(key)!=old.get(key):
                    raise ValueError('Independent proof replay differs: '+key)
            if stage['name']=='final_proof':
                actual=file_ref(directory/'native/final.v')['sha256']
                if binding['netlist']['sha256']!=actual or result['netlist']['sha256']!=actual:
                    raise ValueError('Stale final mapped netlist')
    if result.get('measurement') is not None:
        measured=metrics.parse_native_run(directory/'native',library_paths=['remote-bound'],lef_paths=['remote-bound'],source_tables=tables)
        policy=metrics.native_policy_facts(directory/'native',['remote-bound'],source_areas=tables['liberty'])
        if any(policy[k]!=job['frozen_policy'][k] for k in ('cells','dont_use_cells','scan_policy')):
            raise ValueError('Native effective cell policy changed')
        scalar=measured['native_evidence']['scalars']
        if (measured['configuration']!=job['expected_identity']['configuration'] or measured['top']!='sha256'
            or measured['tool_build']!='21.16-s062_1' or float(scalar['clock_period'])!=1000
            or float(scalar['clock_setup_uncertainty'])!=50 or float(scalar['nominal_output_load_F'])!=NOMINAL_LOAD
            or scalar['model_setup_identity']!=job['model_setup_sha256']
            or metrics._tcl_paths(scalar['ordered_sources'])!=job['candidate_sources']):
            raise ValueError('Actual synthesis identity/constraint/source contract changed')
        selected=job['selected_technology']
        for name,wanted in (('loaded_libraries',[r['path'] for r in selected['inputs'][:5]]),
                            ('loaded_lefs',[r['path'] for r in selected['inputs'][5:9]]),
                            ('loaded_qrc',[selected['inputs'][9]['path']])):
            if metrics._tcl_paths(scalar[name])!=wanted:
                raise ValueError('Actual technology load differs: '+name)
        for key in ('mapped_standard_cell_area','worst_setup_slack_s','setup_tns_s','setup_violations','leaf_area_comparison'):
            if measured[key]!=result['measurement'][key]:
                raise ValueError('Independent raw synthesis replay differs: '+key)
        measured['identity_verified']=True
        measured['ppa_feasible']=metrics.assess_ppa(measured)['ppa_feasible']
        result['measurement']=measured
        leaf_rows=[]
        for row in metrics._native_table(directory/'native/leaf_cells.tsv',['instance','lib_cell','native_area']):
            _,library,cell=row['lib_cell'].split('/')
            leaf_rows.append({'instance':row['instance'],'cell_type':cell,
                              'area_library_area':tables['liberty'][(library,cell)]['area']})
        if load(directory/'leaf_areas.json')!=leaf_rows:
            raise ValueError('Independent per-instance source area differs')
    result['raw_replay_validated']=True
    result['native_execution']=execution
    return result

def normalize_receipt(validated,job,contract,*,evidence_root=ROOT,complete_started_at=None,
                      complete_ended_at=None):
    """Publish only after raw replay. The owner supplies full trial boundaries.

    Remote native wall is nested; full wall also includes admission, transfer,
    local replay and cleanup. It is never computed by adding nested stage wall.
    """
    if validated.get('raw_replay_validated') is not True:
        raise ValueError('Actual raw replay is required before receipt publication')
    execution=validated['native_execution']; directory=Path(execution['output_dir']).resolve()
    root=Path(evidence_root).resolve(); directory.relative_to(root)
    state=load(directory/'state.json')
    start=_timestamp(state['started_utc']) if complete_started_at is None else finite(complete_started_at,'complete start')
    end=_timestamp(state['ended_utc']) if complete_ended_at is None else finite(complete_ended_at,'complete end')
    if start>_timestamp(state['started_utc']) or end<_timestamp(state['ended_utc']):
        raise ValueError('Complete trial interval excludes real native execution')
    base=contract['evidence_contract']; bind=job['binding']; candidate=bind['candidate']
    if bind['content']!=contract['content'] or any(bind[k]!=contract[k] for k in ('owner_id','campaign_id','epoch_id')):
        raise ValueError('Operation belongs to a different frozen contract')
    measured=validated.get('measurement'); proof=validated.get('final_proof')
    pre=dict(validated['proof_precheck']); pre.pop('validation',None)
    pre['status']={'mismatch':'fail','inconclusive':'unknown','not_run':'not_run'}.get(pre['status'],pre['status'])
    pre.setdefault('golden_sources_sha256',job['golden_manifest']['sha256'])
    pre.setdefault('candidate_sources_sha256',job['candidate_manifest']['sha256'])
    pre.setdefault('cache_key',precheck_key(job['golden_manifest'],job['candidate_manifest'],bind['content']))
    is_fixture=job['kind']=='qualification'
    if is_fixture:
        proof=validated['proof_precheck'].get('validation')
    netlist_path=directory/('candidate_full.v' if is_fixture else 'native/final.v')
    netlist_sha=file_ref(netlist_path)['sha256'] if netlist_path.is_file() else None
    normalized_proof={'status':'not_run'}
    if proof:
        normalized_proof={'status':'pass' if proof.get('qualified') else 'fail' if proof.get('preservation_status')=='mismatch' else 'unknown',
            'scope':'original_rtl_to_candidate_rtl' if is_fixture else 'original_rtl_to_final_netlist',
            'golden_sources_sha256':job['golden_manifest']['sha256'],'candidate_sources_sha256':candidate['sources_sha256'],
            'revised_netlist_sha256':netlist_sha,'assumptions_sha256':base['proof_assumptions_sha256'],
            'normal_completion':proof.get('normal_completion') is True}
        if is_fixture and proof.get('expected_negative_control') is True:
            normalized_proof.update(expected_negative_control=True,
                native_exit_code=proof.get('native_exit_code'),completion_basis=proof.get('completion_basis'))
        if proof.get('qualified'):
            normalized_proof.update(full_top=True,reset_contract_preserved=True,normal_completion=proof['normal_completion'],
                covered_public_output_bits=proof['public_output_bits'],blackboxes=proof['native_counts']['blackboxes'],
                cutpoints=0,unmapped_points=proof['native_counts']['unmapped'])
    measurement=None
    if measured is not None:
        rules=measured['electrical_rule_states']; applies={k:v!='no_applicable_constraint' for k,v in rules.items()}
        keys={'transition':'max_transition_violations','capacitance':'max_capacitance_violations','fanout':'fanout_violations'}
        measurement={'area_library_area':measured['mapped_standard_cell_area'],'area_basis':'source_liberty_leaf_sum',
            'area_consistency_pass':measured['leaf_area_crosschecked'],'setup_wns_s':measured['worst_setup_slack_s'],
            'setup_tns_s':measured['setup_tns_s'],'setup_violations':measured['setup_violations'],
            'setup_coverage_complete':measured['coverage_complete'],'electrical_coverage_complete':measured['electrical_inventory_complete'],
            'sdc_audit_pass':measured['settings_verified'] and measured['identity_verified'],
            'electrical_applicability':applies,'electrical_violations':{k:measured[keys[k]] if applies[k] else None for k in keys}}
    status=validated['execution_status']
    status='completed' if status=='completed' else 'timeout' if status in ('trial_timeout','budget_exhausted') else 'tool_error'
    # A real measured trial with a completed nonpassing final proof stays a
    # completed tool execution, and is classified separately by proof status.
    if any(s.get('execution_status')=='trial_timeout' for s in validated['stages']):
        status='timeout'
    elif (measured is not None and proof and proof.get('evidence_status')=='valid'
          and proof.get('normal_completion') is True
          and all(s.get('terminal') is True and s.get('execution_status')=='completed'
                  and s.get('exit_code')==0 for s in validated['stages'])):
        status='completed'
    stages=[]
    for raw in validated['stages']:
        stage=dict(raw); stage['process']=dict(raw['process'],host='cadpc12.ee.columbia.edu')
        stage['process']['start_ticks']=int(stage['process']['start_ticks'])
        stage['name']=raw['name']
        stage['log_path']=(directory/(raw['name']+'.stdout.log')).relative_to(root).as_posix()
        stage['netlist_sha256']=raw.get('input_identity',{}).get('netlist_sha256')
        stages.append(stage)
    native={'operation_id':job['operation_id'],'run_id':job['run_id'],
        **{k:bind[k] for k in ('owner_id','campaign_id','epoch_id','phase','role','content')},
        'started_at':start,'ended_at':end,'deadline':execution['phase_deadline'],
        'native_started_at':_timestamp(state['started_utc']),'native_ended_at':_timestamp(state['ended_utc']),
        'terminal':True,'cleanup_complete':execution.get('remaining_owned')==[],
        'process':{'host':'cadpc12.ee.columbia.edu','pid':state['native_process']['pid'],
                   'start_ticks':int(state['native_process']['birth']),'boot_id':state['boot_id']},
        'proof_precheck':pre,'stages':stages}
    if is_fixture:
        native['fixture_id']=bind['fixture_id']
    receipt={'schema':'auto_vlsi_r9_1_qualification_receipt_v1' if is_fixture else 'auto_vlsi_r9_receipt_v1','run_id':job['run_id'],'role':bind['role'],
        'synthetic':False,'fresh_execution':True,'candidate':candidate,'identity':base['identity'],
        'execution_status':status,'measurement':measurement,'proof':normalized_proof,'netlist_sha256':netlist_sha,
        'timing':{'complete_wall_s':end-start,'cost_final':True,'measured_cpu_s':execution.get('cpu_seconds'),
          'native_stage_wall_s':{'genus':sum(r['elapsed_s'] for r in validated['stages'] if r['name']=='synthesis'),
                                'proof':sum(r['elapsed_s'] for r in validated['stages'] if r['name']!='synthesis')}},
        'native':native,'diagnostics':validated.get('diagnostics',[])}
    parser_record={k:receipt[k] for k in ('run_id','candidate','identity','execution_status','measurement','proof')}
    parser_record.update(content=bind['content'],proof_precheck=pre,raw_replay_validated=True,
                         worker_result=file_ref(directory/'worker_result.json'))
    (directory/'native_validation.json').write_bytes(canonical(parser_record))
    (directory/'normalized_execution.json').write_bytes(canonical(native))
    artifacts=[]
    for kind,path in [('execution',directory/'normalized_execution.json'),('native_validation',directory/'native_validation.json'),
                      ('final_netlist',netlist_path),('synthesis_log',directory/'synthesis.stdout.log'),
                      ('final_proof_log',directory/'final_proof.stdout.log'),('precheck_log',directory/'precheck.stdout.log'),
                      ('leaf_areas',directory/'leaf_areas.json'),('source_request',directory/'request.json'),
                      ('critical_path',directory/'native/setup_worst.rpt'),
                      ('sdc',directory/'native/final.sdc'),
                      ('native_state',directory/'state.json'),('worker_result',directory/'worker_result.json')]:
        if path.is_file():
            artifacts.append({'kind':kind,'path':path.relative_to(root).as_posix(),'sha256':file_ref(path)['sha256']})
    native['artifacts']=artifacts
    receipt['audit']={'audited':True,'audit_id':'r9_raw_replay_v1',
                      'raw_evidence_sha256':digest(sorted([{'kind':a['kind'],'sha256':a['sha256']} for a in artifacts],key=lambda a:(a['kind'],a['sha256'])))}
    (directory/'receipt.json').write_bytes(canonical(receipt))
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',type=Path,metavar='REQUEST_JSON',required=True)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    operation,files,env,job=build_payload(**load(args.dry_run))
    value={'schema':'r9_offline_payload_preview_v1','native_EDA_launches':0,
           'operation_id':operation,'files':{k:_ref(k,v.encode()) for k,v in files.items()},
           'environment':env,'job':job}
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('xb') as stream:
            stream.write(canonical(value))
    print(json.dumps({'operation_id':operation,'native_EDA_launches':0,'payload_files':len(files)}))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
