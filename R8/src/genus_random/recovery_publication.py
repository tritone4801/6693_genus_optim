"""One-process R2 publication and ZIP-external transport commit.

No SSH/EDA. Scientific ledgers close once; failed candidates never promote.
"""
from pathlib import Path
import io
import json
import math
import os
import shutil
import sys
import tempfile
import time
import zipfile

from .ledger import atomic_json,FileLock,_sync_directory
from .closure_budget import ClosureBudget
from .closure_export import sha,load,MANIFEST
from .recovery_export import (COMMIT,PUBLICATION,prepare_recovery_export,audit_export_v2,
    validate_publication_candidate,implementation_identity)
from .packaging import build_payload,write_recovery_publication


def _guard(deadline,clock=time.time,margin=0):
    if not isinstance(deadline,(int,float)) or not math.isfinite(deadline) or clock()+margin>=deadline:
        raise ValueError('Original publication tail deadline exhausted')


def _public(value):
    if isinstance(value,dict):return {k:_public(v) for k,v in value.items() if not k.startswith('_')}
    if isinstance(value,list):return [_public(v) for v in value]
    return value


def _atomic_bytes(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path);_sync_directory(path.parent)
    finally:
        if os.path.exists(name):os.unlink(name)


def _write_transport(directory,members,name,deadline,clock):
    directory=Path(directory);target=directory/name;temporary=directory/(name+'.candidate')
    if target.exists() or temporary.exists():raise ValueError('Unique immutable transport name required')
    _guard(deadline,clock)
    with temporary.open('xb') as stream:
        with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED) as archive:
            for arcname,path in members.items():
                _guard(deadline,clock);archive.write(path,arcname,compress_type=zipfile.ZIP_STORED)
        stream.flush();os.fsync(stream.fileno())
    closed=clock();_guard(deadline,clock)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None:raise ValueError('Final transport CRC failed')
    crc=clock();_guard(deadline,clock);digest=sha(temporary);hashed=clock();_guard(deadline,clock)
    temporary.replace(target);_sync_directory(target.parent);_guard(deadline,clock)
    return target,{'closed_utc':closed,'crc_completed_utc':crc,'sha256_completed_utc':hashed,
        'sha256':digest,'bytes':target.stat().st_size}


def _controller_capacity(root,parent):
    """Controller-only peak estimate; never substitutes for remote quota admission."""
    parent=Path(parent)
    with zipfile.ZipFile(parent) as outer:
        with zipfile.ZipFile(io.BytesIO(outer.read('evidence_payload.zip'))) as inner:
            expanded=sum(info.file_size for info in inner.infolist())
    new_bytes=sum(p.stat().st_size for name in ('src','tools','flow','config','docs','tests','verification','repair')
        for p in (Path(root)/name).rglob('*') if p.is_file() and not any(x.startswith('.') or x=='__pycache__' for x in p.relative_to(root).parts))
    required=2*expanded+8*parent.stat().st_size+4*new_bytes+1073741824
    available=shutil.disk_usage(root).free
    if available<required:raise ValueError('Controller filesystem free bytes below bounded payload/restore peak plus1GiB reserve')
    return {'filesystem_free_bytes':available,'planned_peak_with_reserve_bytes':required,
        'parent_uncompressed_bytes':expanded,'new_source_evidence_bytes':new_bytes,
        'controller_quota_status':'not established; actual writes/readbacks still required',
        'scope':'Controller assembly only; does not authorize remote EDA, backup eligibility or pruning'}


def validate_transport_commit(transport,commit_path,sidecar,*,promotion_observation=None,expected_statuses=None):
    transport=Path(transport)
    if commit_path is None:raise FileNotFoundError('External transport_commit.json is required; a verified candidate is not published')
    commit=load(commit_path)
    if commit.get('schema')!=COMMIT or commit.get('status')!='committed':raise ValueError('Completed R2 transport commit required')
    reference=commit['transport']
    if reference.get('path')!=transport.name or reference.get('sha256')!=sha(transport) or reference.get('bytes')!=transport.stat().st_size:
        raise ValueError('Transport ZIP changed or paired commit is wrong')
    with zipfile.ZipFile(transport) as archive:
        if archive.testzip() is not None:raise ValueError('Transport CRC failed')
        for key in ('final_audit','full_payload_audit','publication_ledger','publication'):
            ref=commit[key];raw=archive.read(ref['member'])
            import hashlib
            if hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('Commit member binding differs: '+key)
        publication=json.loads(archive.read(commit['publication']['member']))
        audit=json.loads(archive.read(commit['final_audit']['member']))
        if publication!=sidecar or audit.get('status')!='candidate_verified' or audit.get('artifact_closure_valid') is not True:
            raise ValueError('Candidate audit/publication disagreement')
        if (audit.get('manifest_sha256')!=sidecar['manifest_sha256'] or audit.get('payload_sha256')!=sidecar['payload']['sha256']
                or (expected_statuses is not None and audit.get('statuses')!=expected_statuses)):
            raise ValueError('Final audit describes a different payload or required status')
    if (commit['payload_sha256']!=sidecar['payload']['sha256'] or commit['manifest_sha256']!=sidecar['manifest_sha256']
            or commit['publication_ledger']['sha256']!=sidecar['publication_ledger']['sha256']
            or commit['checkpoint_utc']!=sidecar['checkpoint_utc'] or commit['tail_deadline_utc']!=sidecar['tail_deadline_utc']):
        raise ValueError('Commit checkpoint/payload/publication binding differs')
    observations=commit['transport_observations']
    times=[commit['checkpoint_utc'],observations['closed_utc'],observations['crc_completed_utc'],
        observations['sha256_completed_utc'],commit['commit_prepared_utc'],commit['tail_deadline_utc']]
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in times) or times!=sorted(times):
        raise ValueError('Transport completion observations exceed or contradict the original tail')
    result={'status':'committed','delivery_status':'transport_committed','publisher_promotion_status':'not_supplied',
        'transport_sha256':reference['sha256'],'own_commit_write_time_not_invented':True}
    if promotion_observation is not None:
        observation_path=Path(promotion_observation);promotion=load(observation_path)
        if (observation_path.parent/'publication_failure.json').is_file():raise ValueError('Publisher recorded a failed promotion')
        if (promotion.get('status')!='published' or promotion.get('transport_sha256')!=reference['sha256']
                or promotion.get('commit_sha256')!=sha(commit_path)
                or not commit['commit_prepared_utc']<=promotion['commit_persisted_observed_utc']<=promotion['pointer_observed_utc']<=promotion['observation_prepared_utc']<=commit['tail_deadline_utc']):
            raise ValueError('Missing, late or inconsistent publisher promotion observation')
        result.update(delivery_status='published',publisher_promotion_status='observed_timely')
    return result


def _promote(pointer,commit_path,transport,transport_hash,commit_observed,output,deadline,clock):
    pointer=Path(pointer);output=Path(output);pointer.parent.mkdir(parents=True,exist_ok=True)
    with FileLock(pointer.with_name('.'+pointer.name+'.lock')):
        previous=pointer.read_bytes() if pointer.exists() else None
        replaced=False
        try:
            _guard(deadline,clock,margin=1)
            value={'schema':'recovery_current_v2','transport':{'path':str(transport),'sha256':transport_hash},
                'transport_commit':{'path':str(commit_path),'sha256':sha(commit_path)},'status':'published',
                'prepared_utc':clock(),'promotion_observation':str(output/'publisher_promotion_observation.json')}
            atomic_json(pointer,value);replaced=True;observed=clock();_guard(deadline,clock)
            observation={'schema':'recovery_promotion_observation_v2','status':'published',
                'transport_sha256':transport_hash,'commit_sha256':sha(commit_path),'pointer_sha256':sha(pointer),
                'commit_persisted_observed_utc':commit_observed,'pointer_observed_utc':observed,
                'observation_prepared_utc':clock(),'tail_deadline_utc':deadline,
                'durability_boundary':'OS accepted file fsync + atomic replace; directory fsync on POSIX. No power-loss/reboot test claimed.'}
            atomic_json(output/'publisher_promotion_observation.json',observation);_guard(deadline,clock)
            return observation
        except Exception:
            if replaced:
                if previous is None:
                    pointer.unlink();_sync_directory(pointer.parent)
                else:_atomic_bytes(pointer,previous)
            raise


def publish_recovery(root,*,repair_root,parent_bundle,technology_root,output_dir,current_pointer,
                     status_paths=None,clock=time.time):
    """Actual S5 only. S2 tests use an isolated fixture owner, never the live ledger."""
    root=Path(root).resolve();repair=Path(repair_root).resolve();output=Path(output_dir).resolve()
    if not output.is_relative_to(root) or output.exists():raise ValueError('New controller-local output directory required')
    budget=ClosureBudget(repair,clock=clock)
    if budget.envelope.get('schema')!='recovery_budget_envelope_v2':raise ValueError('Legacy publication is read-only')
    owners=[pid for pid,spec in budget.envelope['phase_specs'].items() if spec['role']=='publication']
    if len(owners)!=1:raise ValueError('Exactly one publication role required')
    pid=owners[0];phase=budget.active(pid);reserve=budget.envelope['reserves_s']['S5_delivery_conservative_tail']
    if reserve!=120 or budget.remaining(pid)<=reserve:raise ValueError('Frozen publication reserve unavailable')
    capacity=_controller_capacity(root,parent_bundle)
    output.mkdir(parents=True);work=output/'work';work.mkdir();sealed=False
    try:
        atomic_json(output/'controller_capacity_observation.json',capacity)
        predeadline=min(phase['original_deadline_utc'],clock()+budget.remaining(pid))-reserve
        prepare_recovery_export(root,work/'payload',repair_root=repair,parent_bundle=parent_bundle,status_paths=status_paths)
        payload=build_payload(work/'payload',output/'evidence_payload.zip',deadline_utc=predeadline)
        t=clock();validation=audit_export_v2(bundle=payload['path'],scope='payload',offline=True,
            technology_root=technology_root,out=work/'full_payload_audit');full_elapsed=clock()-t
        if not validation['artifact_closure_valid']:raise ValueError('Full offline scientific dependency audit failed')
        frozen_identity=validation['verification_implementation']
        t=clock();probe=audit_export_v2(bundle=payload['path'],scope='payload',offline=True,technology_root=technology_root,
            out=work/'live_cache_probe',validated_payload=validation);probe_elapsed=clock()-t
        if (not probe['artifact_closure_valid'] or not probe.get('semantic_validation_reused')
                or probe_elapsed>=reserve-30 or implementation_identity()!=frozen_identity):
            raise ValueError('Live cache/source identity or conservative tail margin unavailable; owner remains open')
        _guard(predeadline,clock)
        budget.record(pid,{'event':'payload_semantically_verified','payload_sha256':payload['sha256'],
            'manifest_sha256':payload['manifest_sha256'],'full_semantic_elapsed_s':full_elapsed,
            'cached_integrity_probe_elapsed_s':probe_elapsed,'single_process_cache':True})
        terminal=budget.finish(pid,'sealed_for_publication',{'payload_sha256':payload['sha256']},publication_commit=True);sealed=True
        deadline=min(terminal['ended_utc']+reserve,terminal['original_deadline_utc'])
        sidecar=write_recovery_publication(output,payload,repair_root=repair,validation=validation,deadline_utc=deadline)
        current=audit_export_v2(bundle=payload['path'],scope='payload',offline=True,technology_root=technology_root,
            out=work/'sealed_payload_integrity',validated_payload=probe)
        if not current['artifact_closure_valid'] or not current.get('semantic_validation_reused'):
            raise ValueError('Final integrity check cannot import a disk token or replay semantics after seal')
        manifest=load(Path(current['_source_root'])/MANIFEST)
        candidate=validate_publication_candidate(output,current,manifest)
        audit={'schema':'recovery_final_candidate_audit_v2','status':'candidate_verified','artifact_closure_valid':True,
            'observed_utc':clock(),'full_semantic_elapsed_s':full_elapsed,'cached_integrity_probe_elapsed_s':probe_elapsed,
            'semantic_cache_reused_after_seal':True,'verification_implementation':frozen_identity,
            'manifest_sha256':payload['manifest_sha256'],'payload_sha256':payload['sha256'],
            'statuses':candidate['statuses'],'budget':candidate['budget'],'parent_validation':_public(validation['parent_validation'])}
        atomic_json(output/'final_delivery_audit.json',audit)
        shutil.copy2(work/'full_payload_audit/audit.json',output/'full_payload_audit.json')
        (output/'README_ZH.md').write_text('# SHA256 / ASAP7 R2\n\n读取 payload 内修复报告和原始回执。父R1 ZIP原字节仅包含一次。\n'
            '科学结果与存储、软件、模型、基线、固定点、预算、交付状态分别报告；search_enabled=false。\n'
            'ZIP必须与外部transport_commit.json配对；publisher promotion观察单独提供。\n',encoding='utf-8')
        _guard(deadline,clock)
        members={'evidence_payload.zip':output/'evidence_payload.zip','publication.json':output/'publication.json',
            'publication_ledger.jsonl':output/'publication_ledger.jsonl','audit/final_delivery_audit.json':output/'final_delivery_audit.json',
            'audit/full_payload_audit.json':output/'full_payload_audit.json','README_ZH.md':output/'README_ZH.md',
            'controller_capacity_observation.json':output/'controller_capacity_observation.json'}
        transport,observations=_write_transport(output,members,'SHA256_ASAP7_RECOVERY_20261024_R2.zip',deadline,clock)
        commit={'schema':COMMIT,'status':'committed','transport':{'path':transport.name,'sha256':observations['sha256'],'bytes':observations['bytes']},
            'payload_sha256':payload['sha256'],'manifest_sha256':payload['manifest_sha256'],
            'checkpoint_utc':terminal['ended_utc'],'tail_deadline_utc':deadline,'transport_observations':observations,
            'commit_prepared_utc':clock(),'completion_observation':'Final ZIP closed, fsync accepted, CRC checked and SHA/size read back. This is not a claim about this receipt future write.',
            **{key:{'member':name,'sha256':sha(members[name])} for key,name in [('final_audit','audit/final_delivery_audit.json'),
                ('full_payload_audit','audit/full_payload_audit.json'),('publication_ledger','publication_ledger.jsonl'),('publication','publication.json')]}}
        _guard(deadline,clock);commit_path=output/'transport_commit.json'
        if commit_path.exists():raise ValueError('Immutable commit name already exists')
        atomic_json(commit_path,commit);commit_observed=clock();_guard(deadline,clock)
        validate_transport_commit(transport,commit_path,sidecar,expected_statuses=candidate['statuses'])
        observation=_promote(current_pointer,commit_path,transport,observations['sha256'],commit_observed,output,deadline,clock)
        return {'status':'published','transport':str(transport),'transport_bytes':observations['bytes'],
            'transport_commit':str(commit_path),'promotion_observation':str(output/'publisher_promotion_observation.json'),
            'statuses':{**candidate['statuses'],'delivery_status':'published','publisher_promotion_status':'observed_timely'},
            'full_semantic_elapsed_s':full_elapsed,'tail_actual_observed_s':observation['observation_prepared_utc']-terminal['ended_utc'],
            'conservative_tail_charge_s':reserve,'sealed_ledger_not_reopened':True}
    except Exception as error:
        atomic_json(output/'publication_failure.json',{'status':'publication_failed','observed_utc':clock(),
            'reason':str(error),'error_type':type(error).__name__,'publication_checkpoint_closed':sealed,
            'scientific_ledger_unchanged':True,'old_current_pointer_not_promoted':True,
            'candidate_files_retained':True,'no_phase_reopen':True})
        raise
