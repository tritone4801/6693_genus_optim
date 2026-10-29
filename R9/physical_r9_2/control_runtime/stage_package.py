"""Prepare explicit text-only physical deployment manifests; no remote calls."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from . import config as cfg
from .owner import load, project_path, verify_binding
from genus_random.bounded_workspace import bundle_sha256
from genus_random.closure_budget import ClosureBudget

CORE=['tools/remote_operation.py']+[f'src/genus_random/{name}.py' for name in
    ('__init__','ledger','technology_identity','resource_gate','resource_sampler','native_admission','bounded_workspace')]


def write_new(path, value):
    with Path(path).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write('\n')


def prepare(mappings=None, facts_path=None):
    budget=ClosureBudget(cfg.OWNER);verify_binding(budget)
    if budget.events():raise ValueError('Prepare the deployment before the physical owner starts')
    selected={p:'physical_r9_2/runtime/'+p for p in CORE}
    mappings=[] if mappings is None else load(mappings) if isinstance(mappings,(str,Path)) else mappings
    if isinstance(mappings,dict):mappings=mappings['files']
    for row in mappings:
        target,source=row['path'],row['source_path']
        if target in selected and selected[target]!=source:raise ValueError('Conflicting deployment destination')
        selected[target]=source
    files=[];directories={'operations','tmp'}
    for target,source in sorted(selected.items()):
        target_path=PurePosixPath(target)
        if target_path.is_absolute() or '..' in target_path.parts or '\\' in target or ':' in target:
            raise ValueError('Unsafe deployment destination')
        raw=project_path(source).read_bytes()
        if len(raw)>8*1024*1024:raise ValueError('Text payload exceeds bounded deployment')
        raw.decode('utf-8')
        files.append({'path':target,'source_path':source,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        for parent in target_path.parents:
            if str(parent)!='.':directories.add(str(parent))
    directories=sorted(directories,key=lambda x:(x.count('/'),x))
    deployment={'operation_id':'physical_r9_2_deploy_001','canonical_root':cfg.NATIVE_ROOT,'directories':[],
        'files':files,'max_bytes':sum(r['bytes'] for r in files)+4096*(len(files)+3)+65536,
        'max_inodes':len(files)+1}
    deployment['bundle_sha256']=bundle_sha256(deployment)
    facts=load(facts_path or cfg.OWNER/'prestart_facts.json')
    if facts.get('canonical_root')!=cfg.NATIVE_ROOT or facts.get('workspace_exists') is not False:
        raise ValueError('Prestart facts must show this exact new leaf absent')
    bootstrap={'operation_id':'physical_r9_2_bootstrap_001','canonical_root':cfg.NATIVE_ROOT,
        'parent':cfg.PARENT,'parent_identity':facts['parent_identity'],
        'basename':PurePosixPath(cfg.NATIVE_ROOT).name,'directories':directories,'files':[],
        'bundle_sha256':deployment['bundle_sha256'],
        'max_bytes':4096*(len(directories)+3)+65536,'max_inodes':len(directories)+4}
    staging_bytes=bootstrap['max_bytes']+deployment['max_bytes']
    staging_inodes=bootstrap['max_inodes']+deployment['max_inodes']
    allocation={'model_id':'ASAP7_LVT_TT_PHYSICAL_R9_2','experiment_id':cfg.PROTOCOL,
        'resource_policy_path':'physical_r9_2/config/resource_policy.json',
        'prediction':{'bytes':staging_bytes+2*2**30,'inodes':staging_inodes+12000,
            'basis':'Exact runtime/control staging plus conservative 2GiB/12000-inode physical work allowance; no observed peak claimed'},
        'staging':{'bytes':staging_bytes,'inodes':staging_inodes,'complete':True,
            'basis':'Exact bounded bootstrap/deployment text; read-only course PDK remains in place'},
        'retained_growth':{'bytes':3*2*2**30+512*2**20,'inodes':40000,
            'basis':'At most three physical operations, 2GiB retained bound each plus 512MiB controls/failures; no automatic output deletion'}}
    for name,value in [('bootstrap_manifest',bootstrap),('deployment_manifest',deployment),('allocation',allocation)]:
        write_new(cfg.OWNER/(name+'.json'),value)
    return {'files':len(files),'directories':len(directories),'deployment_bytes':deployment['max_bytes'],
        'bootstrap_bytes':bootstrap['max_bytes'],'native_EDA_launches':0,'remote_writes':0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mappings',type=Path);parser.add_argument('--facts',type=Path)
    args=parser.parse_args();print(json.dumps(prepare(args.mappings,args.facts)))


if __name__=='__main__':main()
