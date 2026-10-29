"""One-shot physical workspace setup; callers explicitly launch after freeze."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from . import config as cfg
from .context import build, observe, owner_binding
from .owner import load, project_path, reference, verify_binding, owner_window
from .stage_package import write_new
from genus_random import remote
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
from genus_random.native_admission import AdmissionDenied,validate_context


def live_context(path,budget):
    verify_binding(budget)
    ctx=load(path);phase=budget.active('setup');binding,_=owner_binding(budget)
    if (ctx.get('owner_phase_id')!='setup' or ctx.get('owner_phase_start')!=phase['started_utc']
        or ctx.get('owner_envelope_sha256')!=budget.envelope_sha256
        or ctx.get('owner_binding_reference')!=binding or ctx.get('canonical_root')!=cfg.NATIVE_ROOT):
        raise AdmissionDenied('Setup context differs from exact independent physical owner')
    window=owner_window(budget)
    ctx.update(owner_checked_utc=time.time(),physical_owner_clock=window['identity'],
        owner_deadline_utc=min(phase['original_deadline_utc'],time.time()+budget.remaining('setup'),window['identity']['deadline_utc']))
    validate_context(ctx)
    return ctx


def mutate(context_path,manifest_path,owner=None,*,bootstrap=False):
    budget=ClosureBudget(owner or cfg.OWNER);ctx=live_context(context_path,budget)
    manifest=load(manifest_path);kind='workspace_bootstrap' if bootstrap else 'bounded_deployment'
    if ctx['operation_class']!=kind:raise AdmissionDenied('Different physical mutation class')
    op=manifest['operation_id']
    prior=[e for e in budget.events() if e.get('event')=='mutation_admitted' and e.get('operation_id')==op]
    if prior:raise ValueError('Physical mutation already consumed; reconcile exact existing handle')
    guard=budget.admit_mutation('setup',kind,op,120,
        bindings={'manifest':reference(manifest_path),'owner_binding':ctx['owner_binding_reference']})
    ctx['owner_deadline_utc']=min(ctx['owner_deadline_utc'],guard['effective_deadline_utc'])
    transport=remote.SSHTransport(ctx)
    try:
        if bootstrap:receipt=transport.bootstrap_workspace(manifest)
        else:
            contents={}
            for row in manifest['files']:
                raw=project_path(row['source_path']).read_bytes()
                if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:
                    raise AdmissionDenied('Physical deployment source bytes changed')
                contents[row['path']]=raw.decode('utf-8')
            receipt=transport.deploy_bundle(manifest,contents)
    except remote.RemoteObservationPending as error:receipt=error.receipt
    except AdmissionDenied as error:
        receipt=dict(error.receipt,error=str(error));receipt.setdefault('terminal',True)
        receipt.setdefault('status','denied');receipt.setdefault('remote_writes',0)
    destination=budget.root/'resources'/kind/op/'receipt.json';atomic_json(destination,receipt)
    budget.record('setup',{'event':'mutation_terminal','operation_id':op,
        'terminal':receipt.get('terminal') is True,'status':receipt.get('status'),
        'remote_writes':receipt.get('remote_writes'),'native_executed':False,'native_EDA_launches':0,
        'receipt':str(destination.relative_to(budget.root))})
    return receipt


def setup(managed_roots=None):
    budget=ClosureBudget(cfg.OWNER);verify_binding(budget);budget.active('setup')
    names=('bootstrap_facts','bootstrap_context','deploy_facts','deploy_context')
    if any((cfg.OWNER/(name+'.json')).exists() for name in names):
        raise ValueError('Partial physical setup exists; reconcile without a new mutation')
    for action,kind in [('bootstrap','workspace_bootstrap'),('deploy','bounded_deployment')]:
        facts=observe(managed_roots or cfg.OWNER/'managed_roots.json')
        fact_path=cfg.OWNER/(action+'_facts.json');write_new(fact_path,facts)
        context=build(fact_path,cfg.OWNER/'allocation.json',cfg.OWNER,'setup',kind)
        context_path=cfg.OWNER/(action+'_context.json');write_new(context_path,context)
        result=mutate(context_path,cfg.OWNER/('bootstrap_manifest.json' if action=='bootstrap' else 'deployment_manifest.json'),bootstrap=action=='bootstrap')
        if result.get('terminal') is not True:
            raise remote.RemoteObservationPending(dict(result,reason=result.get('reason','Physical setup outcome remains unresolved; attach the same handle')))
        if result.get('status') not in {'complete','completed'}:
            budget.finish('setup','blocked',{'mutation':action,'receipt':result})
            return {'status':'blocked','mutation':action,'receipt':result}
    terminal=budget.finish('setup','complete',{'physical_workspace_ready':True,'native_EDA_launches':0})
    return {'status':'complete','context':str(cfg.OWNER/'deploy_context.json'),'phase':terminal}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--managed-roots',type=Path)
    args=parser.parse_args();print(json.dumps(setup(args.managed_roots)))


if __name__=='__main__':main()
