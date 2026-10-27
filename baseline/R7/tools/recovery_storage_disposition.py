"""S1 bounded zero-prune disposition when entire authorized scope cannot suffice."""
import hashlib, json, sys, time, shlex
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport, NATIVE_PYTHON
from genus_random.ledger import atomic_json
REPAIR=ROOT/'repair/storage_mapping_20261024_r2'
SOURCE=r'''import os,json,subprocess,time,socket,pwd
from pathlib import Path
assert socket.getfqdn()=='cadpc12.ee.columbia.edu' and pwd.getpwuid(os.getuid()).pw_name=='sh4801'
os.sched_setaffinity(0,{0,1})
started=time.time()
q=subprocess.run(['quota','-v','-w','-p','-u','sh4801'],capture_output=True,text=True,timeout=10)
root=Path('/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1').resolve()
s=os.statvfs(root)
print(json.dumps({'observed_utc':time.time(),'host':socket.getfqdn(),'uid':os.getuid(),
'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'canonical_root':str(root),
'quota':{'argv':q.args,'returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr},
'filesystem':{'available_bytes':s.f_bavail*s.f_frsize,'available_inodes':s.f_favail},
'remote_mutations':0,'EDA_launches':0,'elapsed_s':time.time()-started}))
'''
def main():
    inventory_path=REPAIR/'assessments/fresh_remote_inventory.json'
    raw=inventory_path.read_bytes(); inv=json.loads(raw)
    if not inv.get('complete') or any(r['errors'] or r['skipped'] for r in inv['roots']):
        raise ValueError('Complete bounded scope inventory is required for upper-bound disposition')
    cmd=shlex.join(['env','PYTHONDONTWRITEBYTECODE=1','LC_ALL=C',NATIVE_PYTHON,'-c',SOURCE])
    after=json.loads(SSHTransport()._exec(cmd,timeout=25))
    if after['boot_id']!=inv['identity']['boot_id'] or after['uid']!=inv['identity']['uid']:
        raise ValueError('Inventory identity changed; preserve sources and re-establish facts')
    atomic_json(REPAIR/'storage/quota_after_no_mutation.json',after)
    q=after['quota']
    lines=[line.split() for line in q['stdout'].splitlines() if line.startswith('kamino.ee.columbia.edu:/userHome ')]
    if q['returncode'] not in (0,1) or q['stderr'] or len(lines)!=1 or len(lines[0])!=9:
        raise ValueError('Fresh exact user quota is unknown; retain all sources')
    vals=[int(v.rstrip('*')) for v in lines[0][1:]]
    used,soft,hard,grace,files,fsoft,fhard,fgrace=vals
    if min(soft,hard,fsoft,fhard)<=0:raise ValueError('Positive normal quota boundaries required')
    headroom_b=(min(soft,hard)-used)*1024;headroom_i=min(fsoft,fhard)-files
    deficit_b=max(0,5368709120-headroom_b);deficit_i=max(0,10000-headroom_i)
    total_b=sum(r['totals']['allocated_unique_inode_bytes'] for r in inv['roots'])
    total_i=sum(r['totals']['unique_inode_count'] for r in inv['roots'])
    if total_b>=deficit_b and total_i>=deficit_i:
        raise ValueError('Insufficiency bound no longer established; do not use zero-prune disposition automatically')
    plan={'schema':'recovery_cleanup_plan_v2','generated_utc':time.time(),'executable':False,
      'status':'insufficient_eligible_reclaim','authorization':'Executing user authorized project recovery; limited to the two named project roots.',
      'allowed_roots':[r['canonical_root'] for r in inv['roots']], 'entries':[],
      'source_manifest':str(inventory_path.relative_to(ROOT)), 'source_manifest_sha256':hashlib.sha256(raw).hexdigest(),
      'explanation':'Even deleting every inode in both roots, including protected dependencies and locks (which is forbidden), cannot meet the minimum byte and inode reserve. No scientific replica relocation or deletion is scheduled.',
      'entire_scope_allocated_byte_upper_bound':total_b,'entire_scope_inode_upper_bound':total_i,
      'normal_user_byte_headroom':headroom_b,'normal_user_inode_headroom':headroom_i,
      'minimum_byte_recovery_deficit':deficit_b,'minimum_inode_recovery_deficit':deficit_i,
      'residual_after_forbidden_entire_scope_upper_bound_bytes':max(0,deficit_b-total_b),
      'residual_after_forbidden_entire_scope_upper_bound_inodes':max(0,deficit_i-total_i),
      'selected_expected_reclaim_bytes':0,'selected_expected_reclaim_inodes':0}
    atomic_json(REPAIR/'storage/cleanup_plan.json',plan)
    atomic_json(REPAIR/'storage/archive_plan.json',{'schema':'recovery_archive_plan_v1','executable':False,
      'status':'not_scheduled_insufficient_scope','source_candidates':'assessments/parent_operation_batch_recommendation.json',
      'destination':'archives/','destination_observation':'assessments/local_archive_destination.json',
      'destination_quota_observation':'assessments/local_archive_quota_observation.json',
      'new_archives':[],'transferred_bytes':0,'archive_verified':False,
      'parent_archive_preserved':'parents/SHA256_ASAP7_CLOSURE_DECISION_20261024_R1.zip'})
    status={'schema':'storage_recovery_disposition_v2','recorded_utc':time.time(),
      'storage_status':'insufficient_eligible_reclaim','resource_gate_status':'blocked',
      'secondary_blockers':['group_quota_unresolved','project_quota_applicability_unresolved','destination_quota_unresolved'],
      'cleanup_plan':'storage/cleanup_plan.json','quota_before':'assessments/fresh_remote_inventory.json',
      'quota_after':'storage/quota_after_no_mutation.json','deleted_files':0,'deleted_directories':0,
      'reclaimed_bytes':0,'reclaimed_inodes':0,'native_EDA_launches':0,'source_files_retained':True,
      'protection':'No lock acquisition/prune transaction was needed because the selected mutation set is empty.',
      'search_enabled':False,'full_stage_projection':'No next EDA stage admitted; minimum-floor insufficiency is conclusive regardless of any larger projection.'}
    atomic_json(REPAIR/'storage/storage_recovery.json',status)
    target_kb=used+5368709120//1024;target_files=files+10000
    text=f'''# 配额支持问题草稿（未发送）\n\n当前 cadpc12 上 sh4801（UID 35234）NFS quota 域 kamino.ee.columbia.edu:/userHome：已用 {used} KiB / {files} inode，正常软限额 {soft} KiB / {fsoft} inode。项目需要至少 5 GiB / 10,000 inode 正常余量。\n\n请确认这个账号适用的 user/group/project quota，及是否能提供至少 {target_kb} KiB / {target_files} inode 的正常用户边界（实际后续预测更大时仍需重新检查）。当前授权的两个项目根全部仅 {total_b} allocated bytes / {total_i} inode，无法弥补 {deficit_b} bytes / {deficit_i} inode 的最低缺口；其中还包含不可删除的当前输入与控制对象。\n\n没有扫描其他课程或个人目录，没有修改配额、权限或站点设置，没有发送该草稿。\n'''
    (REPAIR/'storage/support_quota_question_ZH.md').write_text(text,encoding='utf-8')
    print(json.dumps(status))
if __name__=='__main__':main()
