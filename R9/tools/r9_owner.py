"""Prepare and operate a new, non-restartable R9 native budget owner.

prepare is local and does not start the native clock. keeper starts Q_resources
and holds the WSL clock domain live until close or the original deadline.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

from r9_config import (ROOT,OWNER,PROTOCOL,envelope_bytes,POLICY_FILE,AUTHORIZATION_FILE,
                       RECOVERY_LINEAGE,MANAGED_ROOTS,PRESTART_FACTS)
sys.path.insert(0,str(ROOT/'runtime/src'))
from genus_random.closure_budget import ClosureBudget,phase_specs,recovery_clock
from genus_random.ledger import atomic_json,FileLock


def reference(path):
    p=Path(path).resolve();raw=p.read_bytes()
    if not p.is_relative_to(ROOT):raise ValueError('Owner input must be in R9')
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def verify_recovery_lineage(contract,envelope):
    inherited=recovery_clock(envelope)
    if not inherited:return None
    lineage=json.loads(RECOVERY_LINEAGE.read_bytes())
    if contract.get('recovery_lineage')!=lineage:
        raise ValueError('Successor contract must bind the exact immutable recovery lineage')
    if lineage.get('schema')!='r9_1_recovery_lineage_v1':raise ValueError('Unknown recovery lineage')
    for key,value in inherited.items():
        if key!='schema' and lineage.get(key)!=value:raise ValueError('Inherited recovery field differs: '+key)
    for key in ('authorization','original_contract','original_disposition','original_keeper',
                'original_lifecycle','original_owner','original_receipts'):
        ref=lineage[key]
        if reference(ROOT/ref['path'])!=ref:raise ValueError('Recovery source changed: '+key)
    keeper=json.loads((ROOT/lineage['original_keeper']['path']).read_bytes())
    for source,target in (('started_utc','original_started_at'),('started_monotonic','original_started_monotonic'),
            ('deadline_utc','owner_deadline'),('deadline_monotonic','owner_deadline_monotonic'),('boot_id','boot_id')):
        if keeper[source]!=inherited[target]:raise ValueError('Recovery clock differs from original keeper')
    old=json.loads((ROOT/lineage['original_owner']['path']).read_bytes())
    if old.get('status')!='closed' or old.get('cost_final') is not True or old.get('unresolved_operations'):
        raise ValueError('Original owner is not actually closed and reconciled')
    if set(old.get('phase_windows',{}))!={'qualification'}:
        raise ValueError('Recovery may carry only the two prior Q attempts; no prior PPA')
    authorization=json.loads((ROOT/lineage['authorization']['path']).read_bytes())
    if (authorization.get('authorized') is not True or authorization.get('authorization_source')!='direct_user_message'
        or authorization.get('extra_qualification_attempts')!=2
        or authorization.get('original_deadline_utc')!=inherited['owner_deadline']
        or authorization.get('original_qualification_deadline_utc')!=inherited['qualification_deadline']):
        raise ValueError('Explicit bounded recovery authorization differs')
    if reference(AUTHORIZATION_FILE)!=authorization.get('authorization_record'):
        raise ValueError('Recovery authorization text changed')
    return lineage


def prepare(contract):
    if OWNER.exists():raise ValueError('Owner already prepared; cannot replace or reset it')
    contract=Path(contract).resolve()
    value=json.loads(contract.read_bytes())
    if value.get('native_started') is not False or value.get('synthetic') is not False:
        raise ValueError('Actual frozen pre-native contract required')
    raw=envelope_bytes();phase_specs(json.loads(raw))
    lineage=verify_recovery_lineage(value,json.loads(raw))
    (OWNER/'taskpack/config').mkdir(parents=True)
    (OWNER/'envelope.json').write_bytes(raw)
    (OWNER/'taskpack/config/recovery_budget.json').write_bytes(raw)
    old=ROOT.parent/'R8/control/owner_r8/taskpack/config/resource_policy.json'
    shutil.copyfile(old,OWNER/'taskpack/config/resource_policy.json')
    binding={'schema':'r9_1_owner_binding_v1','protocol_id':PROTOCOL,
             'created_utc':time.time(),'execution_policy':reference(POLICY_FILE),
             'contract':reference(contract),'user_authorization':reference(AUTHORIZATION_FILE),
             'historical_owners_reopened':False,'native_clock_started':False}
    if lineage:binding['recovery_lineage']=reference(RECOVERY_LINEAGE)
    atomic_json(OWNER/'binding.json',binding)
    shutil.copyfile(MANAGED_ROOTS,OWNER/'managed_roots.json')
    shutil.copyfile(PRESTART_FACTS,OWNER/'prestart_facts.json')
    return {'prepared':True,'owner_started':False,'owner':str(OWNER)}


def verify_binding(budget):
    if budget.envelope_path.read_bytes()!=envelope_bytes():raise ValueError('Budget differs from registered policy')
    binding=json.loads(budget.binding_path.read_bytes())
    for key in ('contract','execution_policy','user_authorization'):
        ref=binding[key]
        if reference(ROOT/ref['path'])!=ref:raise ValueError('Frozen owner input changed: '+key)
    if recovery_clock(budget.envelope):
        if reference(RECOVERY_LINEAGE)!=binding.get('recovery_lineage'):raise ValueError('Recovery lineage changed')
        verify_recovery_lineage(json.loads((ROOT/binding['contract']['path']).read_bytes()),budget.envelope)
    return binding


def make_keeper_identity(budget,now,mono,process):
    inherited=recovery_clock(budget.envelope)
    identity={'schema':'r9_1_keeper_identity_v1',**process,'started_utc':now,'started_monotonic':mono,
              'deadline_utc':now+28800,'deadline_monotonic':mono+28800,'envelope_sha256':budget.envelope_sha256}
    if inherited:
        if process['boot_id']!=inherited['boot_id']:raise ValueError('Original WSL boot changed; cannot inherit clock')
        if now>=inherited['qualification_deadline'] or mono>=inherited['qualification_deadline_monotonic']:
            raise ValueError('Original Q deadline exhausted; no successor start')
        if now<inherited['original_started_at'] or mono<inherited['original_started_monotonic']:
            raise ValueError('Inherited clock moved backwards')
        identity.update(started_utc=inherited['original_started_at'],started_monotonic=inherited['original_started_monotonic'],
            deadline_utc=inherited['owner_deadline'],deadline_monotonic=inherited['owner_deadline_monotonic'],
            process_started_utc=now,process_started_monotonic=mono,
            qualification_deadline_utc=inherited['qualification_deadline'],
            qualification_deadline_monotonic=inherited['qualification_deadline_monotonic'],
            recovery_lineage=reference(RECOVERY_LINEAGE))
    return identity


def owner_window(budget):
    identity=json.loads((OWNER/'keeper_identity.json').read_bytes())
    if identity['boot_id']!=Path('/proc/sys/kernel/random/boot_id').read_text().strip():
        raise ValueError('Owner WSL boot changed; reconciliation required')
    inherited=recovery_clock(budget.envelope)
    if inherited:
        for source,target in (('started_utc','original_started_at'),('started_monotonic','original_started_monotonic'),
            ('deadline_utc','owner_deadline'),('deadline_monotonic','owner_deadline_monotonic'),('boot_id','boot_id')):
            if identity.get(source)!=inherited[target]:raise ValueError('Successor keeper clock changed')
    # The budget cannot be renewed by starting another keeper process.
    return {'identity':identity,'remaining_s':max(0,min(
        identity['deadline_utc']-time.time(),identity['deadline_monotonic']-time.monotonic())),
        'execution_deadline_utc':identity['deadline_utc']-600,
        'execution_deadline_monotonic':identity['deadline_monotonic']-600}


def keeper():
    if sys.platform!='linux':raise ValueError('Use WSL boot-scoped monotonic clock')
    budget=ClosureBudget(OWNER);verify_binding(budget)
    with FileLock(OWNER/'.keeper.lock'):
        if budget.events() or (OWNER/'keeper_identity.json').exists():
            raise ValueError('Owner already started; never restart its clock')
        now,mono=time.time(),time.monotonic()
        stat=Path('/proc/self/stat').read_text()
        identity=make_keeper_identity(budget,now,mono,{'pid':os.getpid(),
          'birth':stat[stat.rfind(')')+2:].split()[19],
          'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()})
        atomic_json(OWNER/'keeper_identity.json',identity)
        budget.start('Q_resources',prestart_observed_utc=now)
    print(json.dumps({'owner_started':True,'identity':identity}),flush=True)
    while True:
        phases=budget.phases()
        active=[(p,s) for p,s in phases.items() if s['status']=='active']
        window=owner_window(budget)
        if active:
            p,s=active[0]
            expired=(time.time()>=s['original_deadline_utc'] or
                     time.monotonic()>=s['original_deadline_monotonic'] or window['remaining_s']<=0)
            if expired:
                result=budget.finish(p,'budget_exhausted',{'keeper_deadline_observed':True})
                atomic_json(OWNER/'keeper_deadline_return.json',result)
                atomic_json(OWNER/'keeper_return.json',{**identity,'ended_utc':time.time(),
                    'ended_monotonic':time.monotonic(),'status':'budget_exhausted',
                    'phases':budget.phases()})
                return
        if (OWNER/'close_keeper.json').exists():
            if active:raise ValueError('Cannot close an active phase')
            atomic_json(OWNER/'keeper_return.json',{**identity,'ended_utc':time.time(),
                'ended_monotonic':time.monotonic(),'status':'closed','phases':phases})
            return
        time.sleep(.25)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','keeper','status','start','finish','skip','close'])
    p.add_argument('--contract',type=Path);p.add_argument('--phase');p.add_argument('--status')
    p.add_argument('--details',type=Path)
    a=p.parse_args()
    if a.action=='prepare':
        if not a.contract:p.error('prepare requires --contract')
        print(json.dumps(prepare(a.contract)));return
    if a.action=='keeper':return keeper()
    b=ClosureBudget(OWNER);verify_binding(b)
    details=json.loads(a.details.read_bytes()) if a.details else {}
    if a.action=='status':result={'phases':b.phases(),'window':owner_window(b)}
    elif a.action=='start':
        if owner_window(b)['remaining_s']<=600:raise ValueError('Owner final reserve reached')
        result=b.start(a.phase)
    elif a.action=='finish':result=b.finish(a.phase,a.status,details)
    elif a.action=='skip':result=b.skip(a.phase,a.status,details)
    else:
        if any(s['status']=='active' for s in b.phases().values()):raise ValueError('Active phase remains')
        atomic_json(OWNER/'close_keeper.json',{'requested_utc':time.time()});result={'close_requested':True}
    print(json.dumps(result))


if __name__=='__main__':main()
