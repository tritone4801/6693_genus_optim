"""Shared explicit v3 software fixture. No SSH or EDA evidence."""
from tests.fixture_paths import TASKPACK
import copy, hashlib, json, os, time
from pathlib import Path
from genus_random import native_admission as a
from genus_random import resource_sampler as sampler
ROOT=Path(__file__).resolve().parents[1]
TP=TASKPACK/'config'

def setup(folder,phase='P3_model',exists=True):
    root=folder/'SHA256_ASAP7_ADVANCE_20261025_R3';old=folder/'GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1'
    old.mkdir();(old/'operations').mkdir();(old/'.expensive_job.lock').touch()
    if exists:
        for name in ('operations','runs/deployment','transfer','tmp','tools','src/genus_random'):(root/name).mkdir(parents=True,exist_ok=True)
        (root/'.expensive_job.lock').touch()
    def identity(path):
        s=path.stat();return {k:getattr(s,'st_'+k) for k in ('dev','ino','uid','gid','mode')}
    def lock(path):
        s=path.stat();return {'path':str(path),'dev':s.st_dev,'ino':s.st_ino,'uid':s.st_uid}
    raw=(TP/'resource_policy.json').read_bytes().decode();budget=(TP/'recovery_budget.json').read_bytes().decode();now=time.time()
    mount={'mount_id':579,'parent_id':743,'major_minor':'0:57','target':'/homes','source':'fixture:/homes','fstype':'nfs4','fsroot':'/','options':'rw','super_options':'rw','optional_fields':[],'dev':folder.stat().st_dev}
    ctx={'schema':'native_resource_admission_v3','host':a.HOST,'user':a.USER,'uid':os.getuid(),
        'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'canonical_root':str(root),
        'mount_identity':mount,'mount_namespace':sampler.namespace_identity(),'quota_domain':mount['source'],
        'policy':json.loads(raw),'policy_source_utf8':raw,'policy_sha256':hashlib.sha256(raw.encode()).hexdigest(),
        **a.source_bindings(),'owner_protocol_id':'SHA256_ASAP7_ADVANCE_20261025_R3',
        'owner_budget_policy_source_utf8':budget,'owner_budget_policy_sha256':hashlib.sha256(budget.encode()).hexdigest(),
        'owner_phase_id':phase,'owner_role':{'P2_resources':'resource_deployment','P3_model':'model_qualification','P4_fixed':'fixed_validation'}[phase],
        'owner_phase_start':now-10,'owner_deadline_utc':now+600,'owner_checked_utc':now,'owner_envelope_sha256':'a'*64,'owner_status':'active',
        'model_id':'FIXTURE_MODEL','experiment_id':'FIXTURE_EXPERIMENT','managed_roots':[str(old),str(root)],'shared_lock':lock(old/'.expensive_job.lock'),
        'workspace_identity':identity(root) if exists else None,'prediction':{'bytes':8*1024**2,'inodes':100,'basis':'software fixture explicit bound'},
        'retained_growth':{'bytes':0,'inodes':0,'basis':'no future operations in fixture'},'tmp_root':str(root/'tmp'),
        'operation_class':'model_tiny_probe' if phase=='P3_model' else 'bounded_deployment',
        'workspace_authority':{'schema':'workspace_authority_v3','host':a.HOST,'uid':os.getuid(),'parent':str(folder),
            'parent_identity':identity(folder),'canonical_root':str(root),'quota_domain':mount['source'],
            'source':{'kind':'user_project_authorization','sha256':'f'*64,'path':'explicit_software_fixture_only'}},'quota_applicability':[]}
    if exists:ctx['workspace_lock']=lock(root/'.expensive_job.lock')
    return root,ctx

def facts(ctx):
    from genus_random.resource_sampler import process_view
    now=time.time();mono=time.monotonic()
    result={k:copy.deepcopy(ctx[k]) for k in ('host','user','uid','boot_id','canonical_root','mount_identity','mount_namespace','quota_domain')}
    result.update(observed_utc=now,earliest_observed_monotonic=mono,sampling_completed_monotonic=mono,
        sampling_completed_utc=now,observation_complete=True,errors=[],billing_gid=os.getgid(),
        allowed_cpu_ids=list(range(16)),allocated_cpu_ids=list(range(8)),cpu_topology=[{'cpu':i,'core':str(i),'package':'0'} for i in range(8)],
        workspace_exists=True,workspace_identity=copy.deepcopy(ctx['workspace_identity']),mem_available_bytes=32*1024**3,
        filesystem={'available_bytes':100*1024**3,'available_inodes':1000000},operation_observation_complete=True,pending_operations=[],
        quota_scope_completeness={k:True for k in ('user','group','project')})
    if ctx.get('resource_profile')=='cadpc12_fixed_user':
        result['resource_profile']='cadpc12_fixed_user'
    else:
        result['process_view']=process_view()
    result['quotas']=[]
    for scope,name,subject in [('user',a.USER,ctx['uid']),('group','fixture_group',os.getgid()),('project','fixture_project',5)]:
        result['quotas'].append({'scope':scope,'subject':name,'subject_id':subject,'filesystem':ctx['quota_domain'],'applicable':True,'status':'known',
            'used_bytes':1024**3,'byte_soft_limit':100*1024**3,'byte_hard_limit':150*1024**3,'used_inodes':1000,'inode_soft_limit':1000000,'inode_hard_limit':1500000,'zero_limits_confirmed_unlimited':False})
    if ctx.get('operation_class')=='workspace_bootstrap':
        result.update(workspace_exists=False,workspace_identity=None,anchor_identity=copy.deepcopy(ctx['bootstrap_manifest']['parent_identity']))
    else:result['anchor_identity']=copy.deepcopy(ctx['workspace_identity'])
    return result

def request(ctx,op='fixture_probe',kind=None):
    return a.bind_request({'operation_id':op,'argv':['/not/executed/fixture'],'input_text_files':{'probe.tcl':'exit\n'},
        'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':30,'deadline_utc':time.time()+120},ctx,kind or ctx['operation_class'])

def early(req):
    req=copy.deepcopy(req);req['resource_admission']['early_receipt']=a.evaluate_facts(req,facts(req['resource_admission']['context']));return req
