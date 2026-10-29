"""Bounded descriptor-relative workspace mutations shared by every v3 writer."""
from __future__ import annotations
import hashlib
import json
import os
import re
from pathlib import PurePosixPath
import stat
import time
from .native_admission import (AdmissionDenied, canonical, existing_project_locks,
    sample_and_evaluate, validate_request)
from .resource_sampler import open_directory, directory_identity, observe_mount, namespace_identity


def _relative(value):
    p=PurePosixPath(value)
    if not isinstance(value,str) or not value or p.is_absolute() or any(x in ('','.', '..') for x in value.split('/')) or '\\' in value:
        raise AdmissionDenied('Manifest paths must be canonical relative components')
    return p.parts


def bundle_sha256(manifest):
    rows=[{k:r[k] for k in ('path','bytes','sha256')} for r in manifest['files']]
    return hashlib.sha256(canonical(rows).encode()).hexdigest()


def validate_manifest(request):
    validate_request(request,require_early=True)
    ctx=request['resource_admission']['context'];kind=ctx['operation_class']
    manifest=request.get('workspace_manifest')
    if not isinstance(manifest,dict) or manifest.get('operation_id')!=request['operation_id']:
        raise AdmissionDenied('Missing immutable workspace manifest')
    if kind not in {'workspace_bootstrap','bounded_deployment','input_deployment'}:
        raise AdmissionDenied('Native authority cannot be reused as a free write operation')
    if manifest.get('canonical_root')!=ctx['canonical_root']:
        raise AdmissionDenied('Manifest root changed')
    directories=manifest.get('directories',[]);files=manifest.get('files',[])
    if not re.fullmatch('[0-9a-f]{64}',str(manifest.get('bundle_sha256',''))):raise AdmissionDenied('Manifest must bind planned code/payload bundle')
    if not isinstance(directories,list) or not isinstance(files,list):raise AdmissionDenied('Malformed manifest')
    names=[];known=set()
    for name in directories:
        parts=_relative(name)
        if len(parts)>1 and '/'.join(parts[:-1]) not in known:raise AdmissionDenied('Manifest parent directory not declared first')
        known.add(name);names.append(name)
    total=0
    for row in files:
        _relative(row['path']);names.append(row['path'])
        if type(row.get('bytes')) is not int or row['bytes']<0 or row['bytes']>8*1024*1024:
            raise AdmissionDenied('Text payload exceeds per-file cap')
        total+=row['bytes']
    if len(names)!=len(set(names)):raise AdmissionDenied('Duplicate manifest path')
    if kind=='workspace_bootstrap':
        if files or directories!=ctx['bootstrap_manifest']['directories']:
            raise AdmissionDenied('Bootstrap cannot deploy payload; declared minimal directories only')
        boot=ctx['bootstrap_manifest']
        if manifest.get('parent')!=boot['parent'] or manifest.get('basename')!=boot['basename'] or '/' in boot['basename'] or boot['basename'] in ('','.','..'):
            raise AdmissionDenied('Bootstrap parent/basename mismatch')
        if boot['parent'].rstrip('/')+'/'+boot['basename']!=ctx['canonical_root']:
            raise AdmissionDenied('Bootstrap may create one leaf only')
        if boot['parent']!=ctx['workspace_authority']['parent'] or boot['parent_identity']!=ctx['workspace_authority'].get('parent_identity'):
            raise AdmissionDenied('Bootstrap parent identity not authorized')
    elif directories:
        raise AdmissionDenied('Deployment requires existing declared parent directories')
    if kind!='workspace_bootstrap' and bundle_sha256(manifest)!=manifest['bundle_sha256']:
        raise AdmissionDenied('Manifest bundle hash differs from declared payload')
    if any(type(manifest.get(k)) is not int or manifest[k]<0 for k in ('max_bytes','max_inodes')):
        raise AdmissionDenied('Manifest allocation bounds unknown')
    # Include bounded intent/receipt and directory allocation, not just contents.
    required_bytes=total+4096*(len(directories)+len(files)+3)+65536
    required_inodes=len(directories)+len(files)+(4 if kind=='workspace_bootstrap' else 1)
    if manifest['max_bytes']<required_bytes or manifest['max_inodes']<required_inodes:
        raise AdmissionDenied('Manifest omits directory/control allocation')
    if ctx['prediction']['bytes']<manifest['max_bytes'] or ctx['prediction']['inodes']<manifest['max_inodes']:
        raise AdmissionDenied('Prediction does not cover complete bounded mutation')
    return manifest


def _open_parent(rootfd,path):
    parts=_relative(path);fd=os.dup(rootfd)
    try:
        for component in parts[:-1]:
            child=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd);fd=child
        return fd,parts[-1]
    except BaseException:
        os.close(fd);raise


def _write_exclusive(rootfd,path,data):
    fd,name=_open_parent(rootfd,path)
    try:
        out=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
        try:
            with os.fdopen(out,'wb',closefd=False) as stream:
                stream.write(data);stream.flush();os.fsync(out)
        finally:os.close(out)
    finally:os.close(fd)


def _read(rootfd,path):
    fd,name=_open_parent(rootfd,path)
    try:
        inp=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
        try:
            st=os.fstat(inp)
            if not stat.S_ISREG(st.st_mode) or st.st_size>8*1024*1024:raise AdmissionDenied('Readback is not bounded regular text')
            with os.fdopen(inp,'rb',closefd=False) as stream:return stream.read()
        finally:os.close(inp)
    finally:os.close(fd)


def _anchor_still_bound(fd,path,identity,ctx,deadline):
    now=os.lstat(path)
    if directory_identity(fd)!=identity or (now.st_dev,now.st_ino)!=(identity['dev'],identity['ino']):
        raise AdmissionDenied('Anchor replaced before mutation')
    mount,ns,_=observe_mount(fd,path,deadline=deadline,
        **({'context':ctx} if ctx.get('resource_profile') == 'cadpc12_fixed_user' else {}))
    if mount!=ctx['mount_identity'] or ns!=ctx['mount_namespace']:
        raise AdmissionDenied('Anchor mount/namespace changed before mutation')


def execute(request):
    """No remote files until early validation, shared lock and fresh final gate."""
    manifest=validate_manifest(request);ctx=request['resource_admission']['context'];kind=ctx['operation_class']
    files=request.get('input_text_files',{})
    expected={row['path']:row for row in manifest['files']}
    if set(files)!=set(expected):raise AdmissionDenied('Deployment manifest/content set differs')
    for path,text in files.items():
        data=text.encode('utf-8')
        if len(data)!=expected[path]['bytes'] or hashlib.sha256(data).hexdigest()!=expected[path]['sha256']:
            raise AdmissionDenied('Deployment payload differs from frozen manifest')
    result={'schema':'workspace_mutation_receipt_v3','operation_id':request['operation_id'],
        'request_sha256':ctx['request_sha256'],'bundle_sha256':manifest['bundle_sha256'],'operation_class':kind,'canonical_root':ctx['canonical_root'],
        'status':'not_started','terminal':True,'remote_writes':0,'native_EDA_launches':0,
        'completed_items':[],'files':{},'started_utc':time.time()}
    rootfd=None;anchorfd=None
    try:
        with existing_project_locks(ctx) as locks:
            facts,decision=sample_and_evaluate(request,lock=locks['shared'],gate='final',require_early=True)
            result['resource_admission']=decision
            anchor=manifest['parent'] if kind=='workspace_bootstrap' else ctx['canonical_root']
            anchorfd,identity=open_directory(anchor)
            expected_identity=ctx['bootstrap_manifest']['parent_identity'] if kind=='workspace_bootstrap' else ctx['workspace_identity']
            if identity!=expected_identity:raise AdmissionDenied('Opened anchor identity mismatch')
            deadline=time.monotonic()+min(120,request['deadline_utc']-time.time())
            _anchor_still_bound(anchorfd,anchor,identity,ctx,deadline)
            if time.time()>=request['deadline_utc']:raise AdmissionDenied('Mutation owner expired before first write')
            if kind=='workspace_bootstrap':
                os.mkdir(manifest['basename'],0o700,dir_fd=anchorfd)
                result['remote_writes']+=1;result['completed_items'].append('.')
                rootfd=os.open(manifest['basename'],os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=anchorfd)
                result['workspace_identity']=directory_identity(rootfd)
                intent={'operation_id':request['operation_id'],'request_sha256':ctx['request_sha256'],'workspace_identity':result['workspace_identity']}
                _write_exclusive(rootfd,'.bootstrap_intent.json',(canonical(intent)+'\n').encode());result['remote_writes']+=1
                for name in manifest['directories']:
                    if time.time()>=request['deadline_utc']:raise TimeoutError('bootstrap deadline')
                    fd,leaf=_open_parent(rootfd,name)
                    try:os.mkdir(leaf,0o700,dir_fd=fd)
                    finally:os.close(fd)
                    result['completed_items'].append(name);result['remote_writes']+=1
                # New workspace's own lock is declared in bootstrap's fixed
                # control model; old stable locks are never manufactured.
                _write_exclusive(rootfd,'.expensive_job.lock',b'');result['remote_writes']+=1
                st=os.stat('.expensive_job.lock',dir_fd=rootfd,follow_symlinks=False)
                result['workspace_lock']={'path':ctx['canonical_root']+'/.expensive_job.lock','dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid}
            else:
                rootfd=os.dup(anchorfd);result['workspace_identity']=directory_identity(rootfd)
                if kind=='bounded_deployment':
                    try:bootstrap=json.loads(_read(rootfd,'.bootstrap_receipt.json'))
                    except FileNotFoundError:bootstrap=None
                    if bootstrap is not None and bootstrap.get('bundle_sha256')!=manifest['bundle_sha256']:
                        raise AdmissionDenied('Deployment is not the bundle frozen before bootstrap')
                # Validate every actual writable parent before the first write,
                # including same-device nested mounts.
                for path in files:
                    pfd,_=_open_parent(rootfd,path)
                    try:
                        parent_path=str(PurePosixPath(ctx['canonical_root'])/PurePosixPath(path).parent)
                        _anchor_still_bound(pfd,parent_path,directory_identity(pfd),ctx,deadline)
                    finally:os.close(pfd)
                for path,text in files.items():
                    if time.time()>=request['deadline_utc']:raise TimeoutError('deployment deadline')
                    _write_exclusive(rootfd,path,text.encode('utf-8'));result['remote_writes']+=1
                    raw=_read(rootfd,path);digest=hashlib.sha256(raw).hexdigest()
                    if digest!=expected[path]['sha256']:raise IOError('deployment readback changed')
                    result['files'][path]={'sha256':digest,'bytes':len(raw)};result['completed_items'].append(path)
            result.update(status='complete',admitted=True,ended_utc=time.time())
            receipt='.bootstrap_receipt.json' if kind=='workspace_bootstrap' else '.deployment_'+request['operation_id']+'.json'
            result['receipt_path']=receipt
            persisted={k:v for k,v in result.items() if k!='resource_admission'}
            persisted['remote_writes']=result['remote_writes']+1
            receipt_bytes=(canonical(persisted)+'\n').encode()
            if len(receipt_bytes)>65536:raise ValueError('Receipt exceeded frozen 64 KiB bound')
            _write_exclusive(rootfd,receipt,receipt_bytes);result['remote_writes']+=1
            os.fsync(rootfd)
            return result
    except AdmissionDenied as error:
        result.update(status='denied' if result['remote_writes']==0 else 'partial_failure',admitted=False,error=str(error),decision=error.receipt)
    except (OSError,ValueError,TimeoutError) as error:
        result.update(status='partial_failure' if result['remote_writes'] else 'denied',admitted=False,error=repr(error))
    finally:
        if rootfd is not None:
            residuals=[];seen=set()
            for name in ['.']+manifest['directories']+[r['path'] for r in manifest['files']]+['.bootstrap_intent.json','.bootstrap_receipt.json','.expensive_job.lock','.deployment_'+request['operation_id']+'.json']:
                try:
                    st=os.fstat(rootfd) if name=='.' else os.stat(name,dir_fd=rootfd,follow_symlinks=False)
                    key=(st.st_dev,st.st_ino)
                    if key in seen:continue
                    seen.add(key);residuals.append({'path':name,'dev':st.st_dev,'ino':st.st_ino,'bytes':st.st_size,'allocated_bytes':st.st_blocks*512})
                except OSError:pass
            result['manifest_residuals']=residuals
            result['observed_manifest_allocated_bytes']=sum(r['allocated_bytes'] for r in residuals)
            result['observed_manifest_inodes']=len(residuals)
            result['residual_scope']='Declared paths observed; ownership or eligibility for deletion is not inferred.'
            os.close(rootfd)
        if anchorfd is not None:os.close(anchorfd)
    result['ended_utc']=time.time()
    return result


def reconcile(request):
    """Read only. Never resumes partial writes or infers EEXIST means success."""
    ctx=request['resource_admission']['context'];root=ctx['canonical_root']
    result={'schema':'workspace_reconciliation_v3','operation_id':request['operation_id'],'status':'pending','terminal':False,'remote_writes':0,'native_EDA_launches':0,'retry_allowed':False}
    fd=None
    try:
        fd,identity=open_directory(root)
        name='.bootstrap_receipt.json' if ctx['operation_class']=='workspace_bootstrap' else '.deployment_'+request['operation_id']+'.json'
        receipt=json.loads(_read(fd,name))
        if (receipt['operation_id']!=request['operation_id'] or receipt['request_sha256']!=ctx['request_sha256'] or receipt['workspace_identity']!=identity or receipt['status']!='complete'):
            raise ValueError('Original completed identity does not match')
        for path,binding in receipt.get('files',{}).items():
            if hashlib.sha256(_read(fd,path)).hexdigest()!=binding['sha256']:raise ValueError('Deployed content changed')
        result.update(status='complete',terminal=True,original_receipt=receipt)
    except (OSError,ValueError,KeyError) as error:result['reason']=str(error)
    finally:
        if fd is not None:os.close(fd)
    return result
