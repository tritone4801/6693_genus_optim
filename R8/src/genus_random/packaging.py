"""C4 dependency payload plus external sidecar; no historical phase reopening."""
from pathlib import Path
import json
import shutil
import time
import zipfile
from .closure_export import MANIFEST, load, sha, relative, _closed_ledger
from .closure_status import derive_status
from .ledger import atomic_json


def _guard(deadline_utc):
    if not isinstance(deadline_utc, (int, float)) or time.time() >= deadline_utc:
        raise ValueError('Existing publication deadline expired')


def build_payload(staging_dir, destination, *, deadline_utc):
    """Root must complete payload preflight before this C4 operation."""
    _guard(deadline_utc)
    staging, destination = Path(staging_dir).resolve(), Path(destination).resolve()
    manifest = load(staging / MANIFEST)
    if manifest.get('schema') not in {'closure_evidence_manifest_v1','recovery_evidence_manifest_v2','advance_evidence_manifest_v3'}:
        raise ValueError('Required claim dependency manifest missing')
    if destination.exists(): raise ValueError('Immutable payload already exists')
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name('.' + destination.name + '.tmp')
    names = [MANIFEST]
    for row in manifest['entries']:
        if row['status'] in {'external_dependency', 'missing', 'contradiction'}: continue
        name = relative(row['path'])
        if name.rsplit('/', 1)[-1] in {'publication.json', 'publication_ledger.jsonl'}:
            raise ValueError('Publication layer cannot be embedded in scientific payload')
        path = staging / name
        if not path.is_file() or sha(path) != row['sha256']:
            raise ValueError('Staged dependency changed: ' + name)
        names.append(name)
    stored={row['path'] for row in manifest['entries'] if row.get('kind')=='exact_parent_archive'}
    with zipfile.ZipFile(temporary, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in sorted(set(names)):
            _guard(deadline_utc); archive.write(staging / name, name,compress_type=zipfile.ZIP_STORED if name in stored else zipfile.ZIP_DEFLATED)
    with temporary.open('r+b') as stream:
        import os
        os.fsync(stream.fileno())
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None: raise ValueError('Payload CRC failed')
    _guard(deadline_utc); digest = sha(temporary)
    _guard(deadline_utc); temporary.replace(destination)
    return {'path': str(destination), 'bytes': destination.stat().st_size, 'sha256': digest,
        'manifest_schema':manifest['schema'],
        'manifest_sha256': sha(staging / MANIFEST), 'created_utc': time.time(),
        'scope': 'immutable scientific payload; excludes its own hash and publication layer'}


def write_publication(bundle_dir, payload, *, work_ledger, publication_ledger, validation, deadline_utc):
    """After root seals C4 measured+60; readonly delivery check still follows."""
    _guard(deadline_utc)
    bundle = Path(bundle_dir).resolve(); bundle.mkdir(parents=True, exist_ok=True)
    archive = Path(payload['path']).resolve()
    if archive.parent != bundle: raise ValueError('Payload must already be in delivery directory')
    if sha(archive) != payload['sha256'] or archive.stat().st_size != payload['bytes']:
        raise ValueError('Stable payload changed before final commit')
    terminal = _closed_ledger(Path(publication_ledger), ['C4'])
    c4 = terminal['phases'].get('C4', {})
    measured = c4.get('measured_elapsed_s'); reserve = c4.get('conservative_tail_charge_s')
    if (terminal['status'] != 'closed_verified' or reserve != 60 or not isinstance(measured, (int, float))
            or c4.get('charged_s') != measured + reserve or c4['charged_s'] > c4.get('allowance_s', 0)):
        raise ValueError('C4 must be closed with measured + declared 60-second charge')
    if validation.get('contradictions'): raise ValueError('Contradictory payload cannot be published')
    target = bundle / 'publication_ledger.jsonl'
    if Path(publication_ledger).resolve() != target:
        if target.exists():
            if sha(target) != sha(publication_ledger): raise ValueError('Different publication ledger already present')
        else: shutil.copy2(publication_ledger, target)
    with zipfile.ZipFile(archive) as stream: manifest = json.loads(stream.read(MANIFEST))
    work_digest = sha(work_ledger)
    matches = [row for row in manifest['entries'] if row['path'].endswith('/ledger.jsonl') and row['sha256'] == work_digest]
    if len(matches) != 1: raise ValueError('Sealed scientific ledger not exactly bound in payload')
    statuses = derive_status(validation['gate_results'], study_id=validation['statuses']['study_id'],
        physical_model_id=validation['statuses']['physical_model_id'],
        repair_status=validation['statuses']['repair_task_status'], publication_result={'status': 'published'})
    sidecar = {'schema': 'closure_publication_v1', 'created_utc': time.time(),
        'payload': {'path': archive.name, 'bytes': payload['bytes'], 'sha256': payload['sha256']},
        'manifest_sha256': payload['manifest_sha256'],
        'scientific_ledger': {'path': matches[0]['path'], 'sha256': work_digest},
        'publication_ledger': {'path': 'publication_ledger.jsonl', 'sha256': sha(target)},
        'validation': {'artifact_closure_valid': validation.get('artifact_closure_valid'),
            'validation_status': validation.get('validation_status'), 'missing': validation.get('missing', []),
            'contradictions': validation.get('contradictions', []),
            'verification_implementation': validation.get('verification_implementation')},
        'statuses': statuses, 'delivery_status': 'published',
        'cost': {'phase_id': 'C4', 'allowance_s': c4['allowance_s'],
            'measured_through_validation_s': measured, 'reserved_final_commit_charge_s': 60,
            'charged_s': c4['charged_s'], 'accounting_basis': 'measured_work_plus_predeclared_conservative_tail'},
        'final_commit_deadline_utc': deadline_utc,
        'tail_audit': 'Full readonly delivery check follows in same reserve; no ledger mutation/repack'}
    path = bundle / 'publication.json'
    if path.exists(): raise ValueError('Publication sidecar already exists')
    _guard(deadline_utc); atomic_json(path, sidecar); _guard(deadline_utc)
    return sidecar


def build(root, *, staging_dir=None, destination=None, deadline_utc=None):
    """Explicit C4 adapter; old seed-finalization publication is forbidden."""
    if staging_dir is None or destination is None or deadline_utc is None:
        raise ValueError('Use C4 dependency export with explicit owner deadline; never reopen old finalize_47')
    return build_payload(staging_dir, destination, deadline_utc=deadline_utc)


def write_recovery_publication(bundle_dir,payload,*,repair_root,validation,deadline_utc):
    """R2 checkpoint sidecar is a verified candidate, never a future publish claim."""
    from .recovery_export import PUBLICATION,budget_report
    _guard(deadline_utc);bundle=Path(bundle_dir).resolve();repair=Path(repair_root).resolve()
    archive=Path(payload['path']).resolve()
    if archive.parent!=bundle or sha(archive)!=payload['sha256']:raise ValueError('Exact stable R2 payload required')
    with zipfile.ZipFile(archive) as stream:manifest=json.loads(stream.read(MANIFEST))
    if manifest.get('schema')!='recovery_evidence_manifest_v2':raise ValueError('R2 payload required')
    budget=budget_report(repair/'envelope.json',repair/'ledger.jsonl',repair/'publication_ledger.jsonl',
                         required=list(load(repair/'envelope.json')['phase_specs']))
    from .closure_budget import phase_spec
    phases=[(pid,row) for pid,row in budget['phases'].items() if phase_spec(load(repair/'envelope.json'),pid)['role']=='publication']
    if len(phases)!=1:raise ValueError('One publication role required')
    pid,phase=phases[0];reserve=load(repair/'envelope.json')['reserves_s']['S5_delivery_conservative_tail']
    if reserve!=120 or phase['conservative_tail_charge_s']!=reserve or phase['status'] not in {'sealed_for_publication','sealed_for_final_commit'}:
        raise ValueError('S5 checkpoint with frozen120s charge required')
    target=bundle/'publication_ledger.jsonl'
    if target.exists():raise ValueError('Immutable publication ledger target already exists')
    shutil.copy2(repair/'publication_ledger.jsonl',target)
    scientific=sha(repair/'ledger.jsonl')
    rows=[r for r in manifest['entries'] if r['path']==manifest['repair_root']+'/ledger.jsonl' and r['sha256']==scientific]
    if len(rows)!=1:raise ValueError('Scientific ledger changed after payload freeze')
    sidecar={'schema':PUBLICATION,'status':'candidate_verified','delivery_status':'candidate_verified','phase_id':pid,
        'payload':{'path':archive.name,'sha256':payload['sha256'],'bytes':payload['bytes']},
        'manifest_sha256':payload['manifest_sha256'],'parent_sha256':manifest['parent']['archive_sha256'],
        'scientific_ledger':{'path':rows[0]['path'],'sha256':scientific},
        'publication_ledger':{'path':target.name,'sha256':sha(target),'bytes':target.stat().st_size},
        'checkpoint_utc':phase['ended_utc'],'tail_deadline_utc':min(phase['ended_utc']+reserve,phase['original_deadline_utc']),
        'cost':{key:phase[key] for key in ('measured_elapsed_s','prestart_measured_charge_s','conservative_tail_charge_s','charged_s')},
        'validation':{'manifest_sha256':validation['manifest_sha256'],'verification_implementation':validation['verification_implementation'],
                      'artifact_closure_valid':validation['artifact_closure_valid']},
        'created_utc':time.time(),'requires_external_transport_commit':True}
    if (bundle/'publication.json').exists():raise ValueError('Immutable candidate sidecar already exists')
    _guard(deadline_utc);atomic_json(bundle/'publication.json',sidecar);_guard(deadline_utc)
    return sidecar
