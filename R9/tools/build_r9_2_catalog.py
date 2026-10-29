#!/usr/bin/env python3
"""Consume retained local simulation evidence, without granting native proof."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path,PurePosixPath
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
import run_r9_2_regression as regression


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()
def sha(value):return hashlib.sha256(value).hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def portable(value):
    value=str(value).replace('\\','/')
    if re.match(r'^[A-Za-z]:/',value):value='/mnt/'+value[0].lower()+value[2:]
    return PurePosixPath(value)


def resolve_recorded(root,value,workspace_root=None):
    root=Path(root).resolve();p=portable(value)
    if not p.is_absolute():result=(root/Path(*p.parts)).resolve()
    else:
        for base in (root,workspace_root):
            if base is None:continue
            try:relative=p.relative_to(portable(base))
            except ValueError:continue
            result=(root/Path(*relative.parts)).resolve();break
        else:raise ValueError('Evidence source outside recorded workspace: '+str(value))
    if not result.is_relative_to(root):raise ValueError('Evidence source escapes workspace: '+str(value))
    return result


def read_bound(root,reference,workspace_root=None):
    if not isinstance(reference,dict) or set(reference)!={'path','bytes','sha256'}:
        raise ValueError('Exact source reference is required')
    path=resolve_recorded(root,reference['path'],workspace_root);raw=path.read_bytes()
    if type(reference['bytes']) is not int or len(raw)!=reference['bytes'] or sha(raw)!=reference['sha256']:
        raise ValueError('Bound source bytes changed: '+reference['path'])
    return raw,path


def _source_identity(gen,texts):
    rows=[{'name':n,'sha256':sha(texts[n].encode()),'bytes':len(texts[n].encode())} for n in gen._identity.SOURCE_ORDER]
    value={'schema':'r9_ordered_sources_v1','files':rows}
    return gen._identity.digest(value)


def _base_catalog(root):
    root=Path(root).resolve();gen=regression.generator(root);original=gen.load_golden(root/'golden')
    directory=root/'config/r9_2_candidates'
    if {p.stem for p in directory.glob('*.json')}!=set(regression.CANDIDATES):
        raise ValueError('R9.2 requires exactly nine registered candidate specifications')
    recipes=load(root/'config/recipes.json')['recipes']
    if len(recipes)!=3 or {r['recipe_id'] for r in recipes}!={'MMM','MME','HHE'}:raise ValueError('Fixed recipes changed')
    for recipe in recipes:
        if sha(canonical({k:v for k,v in recipe.items() if k!='recipe_sha256'}))!=recipe['recipe_sha256']:
            raise ValueError('Recipe content changed without matching identity')
    variants=[]
    for name in regression.CANDIDATES:
        spec=gen.normalize_spec(load(directory/(name+'.json')))
        if spec['candidate_id']!=name or spec['transforms']['w_schedule']!='original':raise ValueError('Invalid production candidate')
        transforms=spec['transforms'];texts=gen.transform(original,transforms)
        features=[int(transforms['t1_add']=='balanced'),int(transforms['w_add']=='balanced'),
          int(transforms['boolean']=='factored'),int(transforms['w_read']=='decoded'),
          ['native','csa_t1','csa_fused'].index(transforms['round_impl']),
          ['native','flat','banked','onehot'].index(transforms['wrapper_impl'])]
        family=('original' if name=='original' else 'reference' if name=='combo_t1_w0_b1_d1'
                else 'combined' if name.startswith('round_fused_wrapper') else 'round' if name.startswith('round_') else 'wrapper')
        variants.append({'candidate_id':name,'transforms':transforms,'features':features,'mechanism_class':family,
          'spec_sha256':gen.sha256(gen.canonical(spec)),'sources_sha256':_source_identity(gen,texts),
          'candidate_sha256':{'sources/'+n:sha(t.encode()) for n,t in texts.items()},'proof_scope':'same_state',
          'qualification':{'described':True,'locally_checked':False,'native_proof_qualified':False,'admitted':False}})
    value={'schema':'r9_2_action_catalog_v1','native_authorization':False,
      'generator_sha256':sha((root/'rtl_tools/generate.py').read_bytes()),
      'r9_2_transforms_sha256':sha((root/'rtl_tools/r9_2_transforms.py').read_bytes()),
      'source_identity_producer_sha256':sha(gen.IDENTITY_PATH.read_bytes()),
      'golden_sources_sha256':gen._identity.source_manifest(root/'golden')['sha256'],
      'variants':variants,'actions':[{'action_id':v['candidate_id']+'__'+r['recipe_id'],
         'variant_id':v['candidate_id'],'recipe_id':r['recipe_id'],'recipe_sha256':r['recipe_sha256'],
         'features':v['features'],'proof_scope':v['proof_scope']} for v in variants for r in recipes],
      'shared_initial_actions':['original__MMM','original__MME','original__HHE'],
      'screen_order':list(regression.PILOTS),'minimum_required_pilots':list(regression.PILOTS[:6]),
      'structural_lane':{'enabled':False,'production_candidates':[]},
      'feature_semantics':['t1_balanced','w_balanced','boolean_factored','w_decoded','round_native_0_csa_t1_1_fused_2','wrapper_native_0_flat_1_banked_2_onehot_3'],
      'nominal_total_actions':27,'qualification_table_sha256':None}
    return value,gen,original


def _execution(root,report,result,original,candidate,kind,negative=False,structural=None):
    raw,_=read_bound(root,result['execution'],report['workspace_root']);stored=json.loads(raw)
    if stored!={key:result.get(key) for key in stored}:raise ValueError('Execution record differs from reported result')
    if stored['kind']!=kind or stored['negative_control'] is not negative or stored['structural_diagnostic']!=structural:
        raise ValueError('Execution role substitution')
    if stored['compile']['returncode']!=0:raise ValueError('Compilation failure cannot qualify simulation or mutation detection')
    diagnostic='-DR9_2_DIAGNOSTIC' in stored['compile']['argv']
    if diagnostic!=bool(negative or structural):raise ValueError('Diagnostic/state-check disabling define is forbidden for production positives')
    defines=[a for a in stored['compile']['argv'] if a.startswith('-D')]
    allowed=(['-DR9_2_DIAGNOSTIC'] if diagnostic else [])+(['-DR9_2_T1_ONLY'] if kind=='arithmetic' and candidate.get('sha256_core.v','').count('a_new  = t1 + t2;')==1 else [])
    if defines!=allowed:raise ValueError('Unexpected compile-time verification boundary')
    read_bound(root,stored['compile']['output'],report['workspace_root'])
    _,artifact_path=read_bound(root,stored['artifact'],report['workspace_root'])
    compiled_paths=[read_bound(root,ref,report['workspace_root'])[1] for ref in stored['compiled_sources']]
    probe=report['simulator_probe']['iverilog']['argv']
    if probe[-1]!='-V':raise ValueError('Compiler probe did not request its version')
    prefix=probe[:-1]
    expected_argv=prefix+['-g2012','-I',str(artifact_path.parent),'-s',
      'tb_sha256_r9_2' if kind=='top' else 'tb_sha256_r9_2_arithmetic','-o',str(artifact_path)]+defines+[str(p) for p in compiled_paths]
    def argument(value):
        if portable(value).is_absolute():
            try:return str(resolve_recorded(root,value,report['workspace_root']))
            except ValueError:return str(portable(value))
        return value
    if list(map(argument,stored['compile']['argv']))!=list(map(argument,expected_argv)):
        raise ValueError('Compile argv does not bind the declared source/bench/driver/artifact')
    simulation=stored['simulation']
    if simulation is None:raise ValueError('Simulator did not execute')
    simulator=report['simulator_probe']['vvp']['argv']
    if simulator[-1]!='-V':raise ValueError('Simulator probe did not request its version')
    base=prefix[prefix.index('-B')+1] if '-B' in prefix else None
    expected_run=simulator[:-1]+(['-M',base] if base else [])+[str(artifact_path)]
    if list(map(argument,simulation['argv']))!=list(map(argument,expected_run)):
        raise ValueError('Simulation argv does not execute the bound simulator artifact')
    output,_=read_bound(root,simulation['output'],report['workspace_root']);output=output.decode('utf-8')
    expected_marker='DIFF_FAIL' if kind=='top' else 'ARITH_MISMATCH'
    if negative:
        if simulation['returncode']!=1 or expected_marker not in output or result.get('detected') is not True:
            raise ValueError('Negative control did not produce an actual mismatch exit')
    else:
        coverage=regression.parse_coverage(output,kind)
        if simulation['returncode']!=0 or stored['status']!='pass' or not coverage or coverage!=stored['coverage']:
            raise ValueError('Simulation status/coverage differs from actual raw output')
        minimum=({'cycles':2500,'known_answers':23,'state_samples':2500,'reset_boundaries':6,
          'mode_reentries':4,'directed_wrapper':272,'random_cycles':2500} if kind=='top'
          else {'samples':6678,'random':6000,'directed':678})
        if any(coverage.get(k,-1)<v for k,v in minimum.items()):raise ValueError('Missing required local coverage')
    compiled={Path(r['path']).name:read_bound(root,r,report['workspace_root'])[0] for r in stored['compiled_sources']}
    bench_name='tb_sha256_r9_2.v' if kind=='top' else 'tb_sha256_r9_2_arithmetic.v'
    # The runner's text read applies universal-newline normalization before
    # saving the compilation copy; the raw source asset is separately bound.
    bench=(Path(root)/'tests'/bench_name).read_text(encoding='utf-8-sig').encode()
    if structural:bench=bench.decode().replace('endmodule',regression.structural_monitor(structural)+'\nendmodule').encode()
    expected={bench_name:bench}
    for role,texts in (('golden_',original),('candidate_',candidate)):
        if kind=='arithmetic' and role=='golden_':continue
        expected.update({role+n:regression.renamed(t,role).encode() for n,t in texts.items()})
    if compiled!=expected or len(stored['compiled_sources'])!=len(expected):raise ValueError('Compiled sources differ from independent golden/candidate/bench bytes')
    actual_bench,_=read_bound(root,stored['testbench'],report['workspace_root'])
    if actual_bench!=bench:raise ValueError('Bench source binding mismatch')
    driver,_=read_bound(root,stored['driver'],report['workspace_root'])
    expected_driver=regression.kat_driver()[0] if kind=='top' else regression.arithmetic_vectors()
    if driver!=expected_driver.encode():raise ValueError('Independent KAT or arithmetic vectors differ')


def build_local_qualification_table(root,report_path):
    root=Path(root).resolve();report_path=Path(report_path).resolve()
    if not report_path.is_relative_to(root):raise ValueError('Regression report must be in the current workspace')
    report=load(report_path);catalog,gen,original=_base_catalog(root)
    if (report.get('schema')!='r9_2_local_rtl_regression_v1' or report.get('status')!='pass'
        or report.get('native_proof_qualified') is not False or report.get('admitted') is not False
        or report.get('formal_status')!='not_run' or report.get('native_ppa_status')!='not_run'
        or report.get('native_tools_launched')!=0):raise ValueError('Local evidence cannot claim native qualification')
    for report_key,catalog_key in [('generator_sha256','generator_sha256'),('r9_2_transforms_sha256','r9_2_transforms_sha256'),('identity_producer_sha256','source_identity_producer_sha256')]:
        if report.get(report_key)!=catalog[catalog_key]:raise ValueError('Producer changed after local regression')
    assets=['tests/run_r9_2_regression.py','tests/tb_sha256_r9_2.v','tests/tb_sha256_r9_2_arithmetic.v',
            'rtl_tools/generate.py','rtl_tools/r9_2_transforms.py','native/identity.py']
    if len(report.get('source_assets',[]))!=len(assets) or report['source_assets']!=report.get('source_assets_after'):
        raise ValueError('Missing or changed regression source assets')
    actual_assets=[]
    for ref in report['source_assets']:
        _,path=read_bound(root,ref,report['workspace_root']);actual_assets.append(path.relative_to(root).as_posix())
    if set(actual_assets)!=set(assets):raise ValueError('Regression source asset set differs')
    if report.get('golden_sources_sha256')!=gen.SOURCE_HASHES or report.get('vectors')!=regression.kat_driver()[1]:
        raise ValueError('Golden or independent known-answer inputs differ')
    if set(report.get('simulator_probe',{}))!={'iverilog','vvp'}:raise ValueError('Both exact simulator probes are required')
    for probe in report['simulator_probe'].values():
        if probe['returncode']!=0:raise ValueError('Simulator version probe failed')
        read_bound(root,probe['output'],report['workspace_root'])
    rows=report['results']
    if len(rows)!=9 or {r['candidate_id'] for r in rows}!=set(regression.CANDIDATES) or report['tested_candidates']!=9:
        raise ValueError('Incomplete or duplicate registered candidate results')
    qualifications=[]
    for variant in catalog['variants']:
        row=next(r for r in rows if r['candidate_id']==variant['candidate_id'])
        spec=gen.normalize_spec({'candidate_id':variant['candidate_id'],'transforms':variant['transforms']})
        if row.get('status')!='pass' or row.get('spec')!=spec or row.get('native_proof_qualified') is not False or row.get('admitted') is not False:
            raise ValueError('Candidate result/specification or native claim mismatch')
        spec_raw,_=read_bound(root,row['spec_file'],report['workspace_root'])
        if gen.normalize_spec(json.loads(spec_raw))!=spec:raise ValueError('Candidate spec source differs')
        directory=resolve_recorded(root,row['generated_directory'],report['workspace_root'])
        manifest=gen.verify_manifest(directory,root/'golden');manifest_raw,path=read_bound(root,row['manifest'],report['workspace_root'])
        if json.loads(manifest_raw)!=manifest or path!=directory/'manifest.json':raise ValueError('Generated manifest substitution')
        if row['candidate_sha256']!=variant['candidate_sha256']:raise ValueError('Generated source identity mismatch')
        candidate=gen.transform(original,variant['transforms'])
        _execution(root,report,row['top'],original,candidate,'top')
        if variant['candidate_id'] in regression.CSA:
            if row.get('arithmetic') is None:raise ValueError('Missing actual generated-RTL arithmetic regression')
            _execution(root,report,row['arithmetic'],original,candidate,'arithmetic')
        elif row.get('arithmetic') is not None:raise ValueError('Unexpected arithmetic role')
        qualifications.append({'candidate_id':variant['candidate_id'],'spec_sha256':variant['spec_sha256'],
          'sources_sha256':variant['sources_sha256'],'described':True,'locally_checked':True,
          'native_proof_qualified':False,'admitted':False})
    mutant=gen.transform(original,next(v['transforms'] for v in catalog['variants'] if v['candidate_id']=='round_csa_fused'))
    anchor="assign round_t1_carry = {round_t1_majority[30 : 0], 1'b0};"
    if mutant['sha256_core.v'].count(anchor)!=1:raise ValueError('Negative mutation anchor changed')
    mutant['sha256_core.v']=mutant['sha256_core.v'].replace(anchor,"assign round_t1_carry = {round_t1_majority[29 : 0], 2'b00};")
    negative=report.get('negative_control') or {}
    if negative.get('native_proof_qualified') is not False:raise ValueError('Invalid negative-control native claim')
    for kind in ('top','arithmetic'):_execution(root,report,negative[kind],original,mutant,kind,negative=True)
    return {'schema':'r9_2_local_qualification_table_v1','generator_sha256':catalog['generator_sha256'],
      'r9_2_transforms_sha256':catalog['r9_2_transforms_sha256'],'identity_producer_sha256':catalog['source_identity_producer_sha256'],
      'reports':[dict(regression.file_ref(report_path,root),role='full_regression')],
      'candidates':qualifications,'formal_status':'not_run','native_ppa_status':'not_run',
      'native_proof_qualified':False,'admitted':False}


def build_r9_2_catalog(root=ROOT,qualification_table=None):
    root=Path(root).resolve();value,_,_=_base_catalog(root)
    if qualification_table is not None:
        if qualification_table.get('schema')!='r9_2_local_qualification_table_v1':raise ValueError('Unsupported R9.2 qualification schema')
        refs=qualification_table.get('reports') or []
        if len(refs)!=1 or refs[0].get('role')!='full_regression':raise ValueError('Exactly one current complete regression is required')
        ref={k:v for k,v in refs[0].items() if k!='role'};_,path=read_bound(root,ref)
        if build_local_qualification_table(root,path)!=qualification_table:raise ValueError('Qualification table differs from actual current evidence')
        for variant in value['variants']:variant['qualification']['locally_checked']=True
        value['qualification_table_sha256']=sha(canonical(qualification_table))
    value['catalog_sha256']=sha(canonical(value));return value


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,required=True)
    p.add_argument('--qualification-output',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    q=build_local_qualification_table(ROOT,args.report);catalog=build_r9_2_catalog(ROOT,q)
    for path,value in ((args.qualification_output,q),(args.output,catalog)):
        path=path.resolve()
        if not path.is_relative_to(ROOT):p.error('Output must remain in this workspace')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2);f.write('\n')
    print(json.dumps({'variants':len(catalog['variants']),'actions':len(catalog['actions']),'locally_checked':9,'native_proof_qualified':False,'native_tools_launched':0}))


if __name__=='__main__':main()
