"""R2 layered, offline export. Parent bytes and original receipt paths stay intact."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import time
import zipfile

from .ledger import atomic_json, Ledger
from .closure_budget import validate_budget_records, phase_spec

SCHEMA = 'recovery_evidence_manifest_v2'
PUBLICATION = 'recovery_publication_v2'
COMMIT = 'recovery_transport_commit_v2'
_CACHE = {}


def _helpers():
    from . import closure_export as legacy
    return legacy


def implementation_identity():
    root=Path(__file__).resolve().parents[2]
    files=list((root/'src/genus_random').glob('*.py'))+list((root/'tools').glob('*.py'))
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def _ref(path, root):
    legacy=_helpers();path=Path(path)
    return {'path':path.relative_to(root).as_posix(),'sha256':legacy.sha(path),'bytes':path.stat().st_size}


def _json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def prepare_recovery_export(root, staging_dir, *, repair_root, parent_bundle,
                            embed_parent=True, status_paths=None):
    """One immutable parent archive, current code, and only new R2 evidence."""
    legacy=_helpers();root=Path(root).resolve();repair=Path(repair_root).resolve();stage=Path(staging_dir).resolve()
    if not repair.is_relative_to(root):raise ValueError('Repair must be inside the new controller root')
    if stage.exists():raise ValueError('New staging directory required')
    contract_path=repair/'taskpack/config/task_contract.json';contract=_json(contract_path)
    parent=Path(parent_bundle).resolve();expected=contract['parent']
    if parent.stat().st_size!=expected['archive_bytes'] or legacy.sha(parent)!=expected['archive_sha256']:
        raise ValueError('Exact R1 parent archive required')
    repair_key=repair.relative_to(root).as_posix();files=set()
    for directory in ('src','tools','flow','config','docs','tests','verification','vendor/tutorial_genus/sources'):
        for path in (root/directory).rglob('*'):
            if path.is_file() and not any(part.startswith('.') or part=='__pycache__' for part in path.relative_to(root).parts):files.add(path)
    excluded={'publication_ledger.jsonl','transport_commit.json','current.json','publication_failure.json','publisher_promotion_observation.json'}
    for path in repair.rglob('*'):
        parts=path.relative_to(repair).parts
        if (path.is_file() and not any(p.startswith('.') or p=='__pycache__' for p in parts)
                and path.name not in excluded and not path.name.endswith('.lock')):files.add(path)
    for name in ('AGENTS.md','README.md','README_ZH.md','CLOSURE_README.md','REPRODUCE_FIXED.md','run.sh',
                 'baseline_receipt.json','experiment.lock.json','search_plan.lock.json'):
        if (root/name).is_file():files.add(root/name)
    old_manifest=root/'parents/R1_evidence_manifest.json'
    if old_manifest.is_file():files.add(old_manifest)
    paths=status_paths or {'storage':'storage/storage_recovery.json','software':'assessments/software_admission.json',
        'technology':'qualification/technology_qualification.json','fixed':'fixed/fixed_validation.json'}
    statuses={}
    for name,value in paths.items():
        path=Path(value);path=(root/path if (root/path).is_file() else repair/path) if not path.is_absolute() else path
        path=path.resolve()
        if not path.is_relative_to(repair):raise ValueError('Status evidence must be inside this repair')
        if path.is_file():files.add(path);statuses[name]=_ref(path,root)
        else:statuses[name]={'path':path.relative_to(root).as_posix(),'status':'missing'}
    stage.mkdir(parents=True)
    entries=[]
    for path in sorted(files):
        entry=_ref(path,root);entry.update(required=True,status='present_verified')
        target=stage/entry['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target);entries.append(entry)
    parent_key='parents/'+expected['archive_name']
    if embed_parent:
        target=stage/parent_key;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(parent,target)
        entries.append({'path':parent_key,'sha256':expected['archive_sha256'],'bytes':expected['archive_bytes'],'required':True,'status':'present_verified','kind':'exact_parent_archive'})
    manifest={'schema':SCHEMA,'task_id':contract['task_id'],'created_utc':time.time(),'repair_root':repair_key,
        'entries':entries,'parent':{**expected,'path':parent_key if embed_parent else None,'required_parent_bundle_argument':not embed_parent},
        'task_contract':_ref(contract_path,root),'status_documents':statuses,
        'required_scientific_phases':[pid for pid,spec in _json(repair/'envelope.json')['phase_specs'].items() if spec['role']!='publication'],
        'history_policy':'Original paths/hash/source/runtime maps live inside the unchanged parent. No old selection is regenerated.',
        'search_enabled':False,'manifest_lists_own_hash':False,'future_publication_not_payload_dependency':True}
    atomic_json(stage/legacy.MANIFEST,manifest)
    return {'staging':str(stage),'manifest':str(stage/legacy.MANIFEST),'manifest_sha256':legacy.sha(stage/legacy.MANIFEST),
        'parent_sha256':expected['archive_sha256'],'embedded_parent_copies':1 if embed_parent else 0}


def budget_report(envelope_path, scientific_ledger, publication_ledger=None, *, required=None):
    legacy=_helpers();envelope=_json(envelope_path);events=Ledger(scientific_ledger).events()
    if publication_ledger is not None:events+=Ledger(publication_ledger).events()
    phases=validate_budget_records(envelope,events,envelope_sha256=legacy.sha(envelope_path),require_terminal=True)
    if required and not set(required)<=set(phases):raise ValueError('Required phase absent; absence is not a skip')
    groups={key:0.0 for key in envelope['group_caps_s']}
    for pid,row in phases.items():
        group=phase_spec(envelope,pid)['budget_group'];groups[group]+=row['charged_s']
        if row['charged_s']>row['allowance_s'] or row.get('overrun_s',0)>0:raise ValueError('Phase budget exceeded: '+pid)
    if any(groups[g]>envelope['group_caps_s'][g] for g in groups) or sum(groups.values())>envelope['total_cap_s']:
        raise ValueError('Group/global budget exceeded')
    return {'status':'closed_verified','phases':phases,'groups_charged_s':groups,'charged_s':sum(groups.values()),
        'measured_elapsed_s':sum(p['measured_elapsed_s'] for p in phases.values()),
        'prestart_measured_charge_s':sum(p.get('prestart_measured_charge_s',0) for p in phases.values()),
        'conservative_tail_charge_s':sum(p.get('conservative_tail_charge_s',0) for p in phases.values())}


def _statuses(manifest, root, parent_report, budget, *, publication='candidate_verified', promotion='not_supplied'):
    def status(value,default='unknown'):
        return value.get('status',default) if isinstance(value,dict) else value if isinstance(value,str) else default
    def document(name):
        reference=manifest['status_documents'].get(name,{})
        return _json(root/reference['path']) if reference.get('sha256') else {}
    storage=document('storage');software=document('software');technology=document('technology');fixed=document('fixed')
    fixed_phase=budget.get('phases',{}).get('S4_fixed',{})
    baseline=status(fixed.get('baseline_admission'),'not_admitted')
    fixed_status=fixed.get('fixed_point_review_status',fixed.get('status','unknown'))
    if fixed_phase.get('status')=='skipped':
        if fixed_status not in {'skipped','not_admitted','skipped_resource_or_model_blocked'} or not fixed.get('reason'):
            raise ValueError('S4 skipped ledger requires an explicit justified fixed skip receipt')
        baseline=status(fixed.get('baseline_admission'),'not_admitted');fixed_status='skipped'
    scientific=(storage.get('resource_gate_status')=='ready' and software.get('software_admission_status',software.get('status'))=='passed'
        and technology.get('status') in {'qualified_equivalent','qualified_revised'} and baseline=='passed'
        and fixed_status in {'fixed_validation_complete','complete','reused_equivalent_evidence'})
    return {'storage_status':storage.get('storage_status','unknown'),'resource_gate_status':storage.get('resource_gate_status','unknown'),
        'software_admission_status':software.get('software_admission_status',software.get('status','unknown')),
        'technology_qualification_status':technology.get('status','unknown'),'baseline_admission':baseline,
        'fixed_point_review_status':fixed_status,'historical_study_status':parent_report.get('statuses',{}).get('historical_study_status','unknown'),
        'search_enabled':False,'budget_terminal_status':budget.get('status','unknown'),'delivery_status':publication,
        'publisher_promotion_status':promotion,'overall_status':'fixed_validation_complete' if scientific else 'evidence_incomplete',
        'old_random_measurements_requalified':False}


def _parent_path(root, manifest, parent_bundle):
    legacy=_helpers();parent=manifest['parent']
    if parent['path'] is not None:path=root/legacy.relative(parent['path'])
    elif parent_bundle is not None:path=Path(parent_bundle).resolve()
    else:raise FileNotFoundError('Delta requires explicit --parent-bundle; no offline network or old-root fallback')
    if path.stat().st_size!=parent['archive_bytes'] or legacy.sha(path)!=parent['archive_sha256']:
        raise ValueError('Wrong or changed exact parent bundle')
    return path


def _parent_semantics(parent, manifest, technology_root, out):
    legacy=_helpers();delivery=out/'parent_delivery';delivery.mkdir()
    legacy._extract(parent,delivery)
    inner=delivery/'evidence_payload.zip'
    if legacy.sha(inner)!=manifest['parent']['payload_sha256']:raise ValueError('Parent inner payload differs')
    with zipfile.ZipFile(inner) as archive:
        raw=archive.read(legacy.MANIFEST)
    if hashlib.sha256(raw).hexdigest()!=manifest['parent']['manifest_sha256']:raise ValueError('Parent manifest differs')
    parent_manifest=json.loads(raw)
    result=legacy._audit_export_v1(bundle=delivery,technology_root=technology_root,scope='delivery',offline=True,out=out/'parent_full_audit')
    if not result.get('artifact_closure_valid'):raise ValueError('Parent semantic evidence closure failed: '+str(result.get('missing'))+str(result.get('contradictions')))
    return result,parent_manifest


def _external_checks(parent_manifest, technology_root):
    legacy=_helpers()
    for row in parent_manifest['entries']:
        if row.get('status')!='external_dependency':continue
        if technology_root is None:raise FileNotFoundError('Explicit --technology-root needed for parent external inputs')
        path=Path(technology_root)/legacy.relative(row['external_relative_path'])
        if legacy.sha(path)!=row['sha256']:raise ValueError('External technology input changed: '+row['path'])


def payload_audit(source, manifest, *, technology_root, parent_bundle, out, validated_payload=None):
    legacy=_helpers();identity=implementation_identity();manifest_hash=legacy.sha(source/legacy.MANIFEST)
    missing=[];contradictions=[]
    entries={row['path']:row for row in manifest['entries']}
    if len(entries)!=len(manifest['entries']):contradictions.append('Duplicate manifest dependency')
    actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
    unexpected=actual-set(entries)-{legacy.MANIFEST}
    if unexpected:contradictions.append('Undeclared payload files: '+str(sorted(unexpected)[:5]))
    for row in manifest['entries']:
        try:
            key=legacy.relative(row['path'])
            if key==legacy.MANIFEST or Path(key).name in {'publication.json','publication_ledger.jsonl','transport_commit.json'}:
                raise ValueError('Future/self publication dependency in science payload')
            path=source/key
            if not path.is_file():raise FileNotFoundError(key)
            if legacy.sha(path)!=row['sha256'] or path.stat().st_size!=row['bytes']:raise ValueError('Changed dependency: '+key)
        except FileNotFoundError as error:missing.append(str(error))
        except (ValueError,KeyError) as error:contradictions.append(str(error))
    for name,reference in manifest.get('status_documents',{}).items():
        if not reference.get('sha256'):missing.append('Missing actual '+name+' receipt')
        elif reference['path'] not in entries or entries[reference['path']]['sha256']!=reference['sha256']:
            contradictions.append('Status receipt binding differs: '+name)
    report={'schema':'recovery_offline_validation_v2','observed_utc':time.time(),'scope':'payload',
        'artifact_closure_valid':False,'missing':missing,'contradictions':contradictions,'native_jobs':0,'network_access':False,
        'manifest_sha256':manifest_hash,'verification_implementation':identity}
    if missing or contradictions:return report
    parent=_parent_path(source,manifest,parent_bundle)
    trusted=_CACHE.get((validated_payload or {}).get('_process_validation_token'))
    reuse=bool(trusted and trusted['manifest_sha256']==manifest_hash and trusted['verification_implementation']==identity
        and trusted['parent_sha256']==manifest['parent']['archive_sha256'] and trusted['artifact_closure_valid'])
    if reuse:
        parent_report=deepcopy(trusted['parent_validation']);parent_manifest=trusted['_parent_manifest']
        _external_checks(parent_manifest,technology_root)
        report['semantic_validation_reused']=True
        report['semantic_cache_scope']='Same live process, exact manifest/parent/source identities; current files and external technology hashes freshly rechecked'
    else:
        parent_report,parent_manifest=_parent_semantics(parent,manifest,technology_root,out)
        report['full_parent_semantic_audit']=True
    repair=source/legacy.relative(manifest['repair_root'])
    budget=budget_report(repair/'envelope.json',repair/'ledger.jsonl',required=manifest['required_scientific_phases'])
    report.update(artifact_closure_valid=True,parent_sha256=manifest['parent']['archive_sha256'],
        parent_validation=parent_report,budget=budget,statuses=_statuses(manifest,source,parent_report,budget),
        validation_status='valid',_parent_manifest=parent_manifest)
    token=secrets.token_hex(24);report['_process_validation_token']=token;_CACHE[token]=deepcopy(report)
    return report


def validate_publication_candidate(directory, payload_report, manifest):
    """Closed S5 integrity, without pretending a future transport commit exists."""
    legacy=_helpers();directory=Path(directory);sidecar=_json(directory/'publication.json')
    if sidecar.get('schema')!=PUBLICATION:raise ValueError('R2 publication protocol required')
    if sidecar.get('status')!='candidate_verified' or sidecar.get('delivery_status')!='candidate_verified':
        raise ValueError('Inner sidecar must not claim a future transport publication')
    archive=directory/'evidence_payload.zip';ledger=directory/'publication_ledger.jsonl'
    for ref,path in ((sidecar['payload'],archive),(sidecar['publication_ledger'],ledger)):
        if legacy.sha(path)!=ref['sha256'] or path.stat().st_size!=ref['bytes']:raise ValueError('Publication binding changed')
    if sidecar['manifest_sha256']!=payload_report['manifest_sha256']:raise ValueError('Publication manifest mismatch')
    if sidecar['parent_sha256']!=manifest['parent']['archive_sha256']:raise ValueError('Publication parent differs')
    original_implementation=sidecar['validation']['verification_implementation']
    entries={row['path']:row for row in manifest['entries']}
    original_bound=bool(original_implementation) and all(entries.get(path,{}).get('sha256')==digest for path,digest in original_implementation.items())
    if (not sidecar['validation'].get('artifact_closure_valid') or sidecar['validation']['manifest_sha256']!=payload_report['manifest_sha256']
            or not (original_bound or original_implementation==payload_report['verification_implementation'])):
        raise ValueError('Historical publication validator is not bound to this payload source')
    source=Path(payload_report['_source_root']);repair=source/manifest['repair_root']
    if (sidecar['scientific_ledger']['path']!=manifest['repair_root']+'/ledger.jsonl'
            or legacy.sha(repair/'ledger.jsonl')!=sidecar['scientific_ledger']['sha256']):raise ValueError('Scientific ledger binding changed')
    budget=budget_report(repair/'envelope.json',repair/'ledger.jsonl',ledger,required=list(_json(repair/'envelope.json')['phase_specs']))
    publication=[(pid,row) for pid,row in budget['phases'].items() if phase_spec(_json(repair/'envelope.json'),pid)['role']=='publication']
    if len(publication)!=1:raise ValueError('Exactly one publication owner required')
    pid,row=publication[0];reserve=_json(repair/'envelope.json')['reserves_s']['S5_delivery_conservative_tail']
    if sidecar['phase_id']!=pid or row['conservative_tail_charge_s']!=reserve or reserve!=120 or row['status'] not in {'sealed_for_publication','sealed_for_final_commit'}:
        raise ValueError('Publication checkpoint/reserve invalid')
    if sidecar['checkpoint_utc']!=row['ended_utc'] or sidecar['tail_deadline_utc']!=min(row['ended_utc']+reserve,row['original_deadline_utc']):
        raise ValueError('Publication time bounds differ')
    cost=sidecar['cost']
    if cost!={key:row[key] for key in ('measured_elapsed_s','prestart_measured_charge_s','conservative_tail_charge_s','charged_s')}:
        raise ValueError('Publication measured/prestart/reserve cost differs')
    return {'status':'candidate_verified','budget':budget,'phase_id':pid,'sidecar':sidecar,
        'statuses':_statuses(manifest,source,payload_report['parent_validation'],budget)}


def audit_export_v2(*, bundle, technology_root=None, scope='delivery', offline=False, out,
                   validated_payload=None,parent_bundle=None,transport_commit=None,promotion_observation=None):
    legacy=_helpers();bundle=Path(bundle).resolve();out=Path(out).resolve()
    if not offline:raise ValueError('Explicit --offline required')
    if out.exists() or out==bundle or (bundle.is_dir() and out.is_relative_to(bundle)):raise ValueError('New separate audit output required')
    out.mkdir(parents=True);report=None
    try:
        directory=bundle
        if scope=='delivery' and bundle.is_file():
            directory=out/'transport';directory.mkdir();legacy._extract(bundle,directory)
        archive=(directory/'evidence_payload.zip') if scope=='delivery' else bundle if bundle.is_file() else None
        source=directory
        if archive:
            source=out/'payload';source.mkdir();legacy._extract(archive,source)
        manifest=_json(source/legacy.MANIFEST)
        if manifest.get('schema')!=SCHEMA:raise ValueError('R2 evidence manifest required')
        report=payload_audit(source,manifest,technology_root=technology_root,parent_bundle=parent_bundle,out=out,validated_payload=validated_payload)
        report['_source_root']=str(source)
        if archive:report['payload_sha256']=legacy.sha(archive)
        if scope=='delivery' and report['artifact_closure_valid']:
            candidate=validate_publication_candidate(directory,report,manifest)
            from .recovery_publication import validate_transport_commit
            commit=Path(transport_commit).resolve() if transport_commit else None
            if bundle.is_dir():raise ValueError('Portable R2 delivery audit requires final transport ZIP plus external commit')
            committed=validate_transport_commit(bundle,commit,candidate['sidecar'],promotion_observation=promotion_observation,
                                                expected_statuses=candidate['statuses'])
            report.update(transport_commit=committed,statuses=candidate['statuses'],delivery_status=committed['delivery_status'])
            report['statuses'].update(delivery_status=committed['delivery_status'],publisher_promotion_status=committed['publisher_promotion_status'])
        report['scope']=scope
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile) as error:
        report=report or {'schema':'recovery_offline_validation_v2','scope':scope,'missing':[],'contradictions':[],'native_jobs':0,'network_access':False}
        report['artifact_closure_valid']=False
        report['missing' if isinstance(error,FileNotFoundError) else 'contradictions'].append(str(error))
        report['validation_status']='incomplete' if isinstance(error,FileNotFoundError) else 'contradiction'
        if scope=='delivery':
            report['delivery_status']='publication_failed'
            if 'statuses' in report:report['statuses']['delivery_status']='publication_failed'
    report['exit_code']=3 if report['contradictions'] else 0 if report.get('statuses',{}).get('overall_status')=='fixed_validation_complete' and report.get('delivery_status')=='published' else 2
    public={key:value for key,value in report.items() if key not in {'_parent_manifest','_source_root'}}
    atomic_json(out/'audit.json',public)
    return report
