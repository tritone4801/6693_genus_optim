"""Finite dependency selector/materializer for the conditional raw R1 fixture.

This copies only the five declared trials, functional workflow and their
recorded dependencies. It does not validate RC/model qualification or run EDA.
Archive members are consumed directly; external technology inputs must match
their archived manifest hashes. No fallback to the old root is installed.
"""
import hashlib,json,shutil,zipfile
from pathlib import Path,PurePosixPath

TRIALS=('seed_11_reference_medium','seed_29_reference_medium','seed_47_reference_medium','seed_11_strong_high','seed_11_random_07')
REPAIR='repair/closure_20261024_r1/'
DEPS=REPAIR+'assessments/historical_dependencies.json'
OVERLAY=REPAIR+'assessments/functional_tool_external_overlay_C2.json'
QUALIFICATION=REPAIR+'qualification/technology_qualification.json'

def select_scope(manifest,dependencies,overlay,qualification):
    """Pure selector using explicit recorded claim edges, not suffix scanning."""
    claims={r['claim_id']:r['required_paths'] for r in dependencies['claims']}
    paths={DEPS,OVERLAY,QUALIFICATION,'baseline_receipt.json','experiment.lock.json',
        'runs/admission/preservation_resolution.json','runs/admission/sha_preservation_diagnosis_resolution_004.json'}
    for name in TRIALS:paths.update(claims['trial:'+name])
    paths.update(claims['original_rtl_functional']);paths.update(claims['original_pinned_rtl'])
    paths.update(row['path'] for row in overlay['entries'])
    paths.update(row['path'] for row in qualification['input_hashes_and_load_order'])
    # The fixture reads only baseline_receipt.functional.workflow. Expanding
    # every other baseline claim would pull unrelated calibration/smoke/DSE
    # evidence; those claims are not made by this conditional fixture.
    done=set();pending=list(paths)
    while pending:
        path=pending.pop()
        if path in done:continue
        done.add(path)
        if path=='baseline_receipt.json':continue
        for dependency in claims.get('hash_binding:'+path,[]):
            if dependency not in paths:paths.add(dependency);pending.append(dependency)
    source_map=dependencies['historical_source_path_map']
    # Parent fixture hashes these exact loaded source/control files directly.
    for path in ('config/project_contract.json','src/genus_random/preservation.py','src/genus_random/functional.py',
                 'flow/prove_template.do','flow/prove_sha_state_mapping.do','flow/synthesize.tcl','verification/tb_sha256_public.sv'):
        paths.add(path)
        if path in source_map:paths.add(source_map[path])
    entries={r['path']:r for r in manifest['entries']}
    missing=sorted(paths-set(entries))
    if missing:raise ValueError('Scoped dependency absent from exact R1 manifest: '+repr(missing))
    aliases={}
    for prefix in dependencies['original_path_prefixes']:
        prefix=prefix.replace('\\','/').rstrip('/')
        aliases[prefix]='.'
        if prefix.startswith('/user/') or prefix.startswith('/homes/user/'):aliases[prefix+'/operations']='runs/remote'
        for old,snapshot in source_map.items():
            if snapshot in paths:aliases[prefix+'/'+old]=snapshot
    for row in overlay['entries']:
        aliases[row['original_path'].replace('\\','/')]=row['path']
        aliases[row['source_path'].replace('\\','/')]=row['path']
    return {'schema':'conditional_parent_raw_scope_v3','scope':'Five historical raw trials and original functional workflow; model equivalence is synthetic fixture-only',
        'trials':list(TRIALS),'entries':[entries[path] for path in sorted(paths)],'aliases_relative_to_ancestor':aliases,
        'baseline_scope':'functional.workflow only; unrelated baseline claims deliberately excluded',
        'bytes':sum(entries[path]['bytes'] for path in paths if isinstance(entries[path].get('bytes'),int)),
        'actual_model_qualification':'unresolved_not_promoted'}

def read_scope(parent_root):
    parent=Path(parent_root)
    with zipfile.ZipFile(parent/'delivery/evidence_payload.zip') as archive:
        read=lambda name:json.loads(archive.read(name))
        return select_scope(read('evidence_manifest.json'),read(DEPS),read(OVERLAY),read(QUALIFICATION))

def materialize_scope(parent_root,ancestor):
    """Copy exact archive/external bytes into one new fixture ancestor tree."""
    parent=Path(parent_root).resolve();target=Path(ancestor).resolve();plan=read_scope(parent)
    if target.exists():raise ValueError('Ancestor destination must be new; never overwrite')
    target.mkdir(parents=True)
    with zipfile.ZipFile(parent/'delivery/evidence_payload.zip') as archive:
        members=set(archive.namelist())
        for row in plan['entries']:
            path=row['path'];parts=PurePosixPath(path)
            if parts.is_absolute() or '..' in parts.parts:raise ValueError('Invalid manifest path')
            destination=target/path;destination.parent.mkdir(parents=True,exist_ok=True)
            source=archive.open(path) if path in members else (parent/path).open('rb')
            h=hashlib.sha256();size=0
            with source,destination.open('xb') as output:
                while True:
                    chunk=source.read(1024*1024)
                    if not chunk:break
                    h.update(chunk);size+=len(chunk);output.write(chunk)
            if h.hexdigest()!=row['sha256'] or (row.get('bytes') is not None and size!=row['bytes']):
                raise ValueError('Original scope member differs: '+path)
    mappings={old:str(target/relative) if relative!='.' else str(target) for old,relative in plan['aliases_relative_to_ancestor'].items()}
    # If the original parser bound an R1 absolute path itself, relocate it too.
    mappings[str(parent)]=str(target)
    (target/'scope_materialization.json').write_text(json.dumps(plan,indent=2)+'\n')
    return {'ancestor':target,'path_mappings':mappings,'plan':plan}
